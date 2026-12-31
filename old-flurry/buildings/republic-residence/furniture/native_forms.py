"""Strict native IFF checks for the exact exporter dialect, independent of the addon."""
from pathlib import Path
import struct

def blocks(raw):
    at=0
    result=[]
    while at<len(raw):
        tag,size=struct.unpack_from('>4sI',raw,at)
        at+=8
        assert at+size<=len(raw)
        data=raw[at:at+size]
        at+=size
        if tag==b'FORM':
            assert size>=4
            tag,data=data[:4],blocks(data[4:])
        result.append((tag.decode('ascii'),data))
    assert at==len(raw)
    return result

def payload(node,tag):
    assert node[0]==tag,(tag,node[0])
    return node[1]

def take(nodes,tag):
    node,=nodes
    return payload(node,tag)

OFF='appearance/of_republic_decor_off.apt'
NO_RENDER='appearance/no_render.iff'

def redirect_target(raw):
    data=take(take(take(blocks(raw),'APT '),'0000'),'NAME')
    assert data.endswith(b'\0') and data.count(b'\0')==1 and 1<len(data)<260
    path=data[:-1].decode('ascii')
    assert path.startswith('appearance/') and '.apt' not in path.lower()
    assert '..' not in path and '\\' not in path
    return path

def off_appearance():
    # The native loader dispatches .apt paths as redirects before reading the tag.
    def record(tag,data):
        return tag+struct.pack('>I',len(data))+data
    ref=record(b'NAME',NO_RENDER.encode('ascii')+b'\0')
    return record(b'FORM',b'APT '+record(b'FORM',b'0000'+ref))

def check_redirects(root):
    paths=list((root/'appearance').glob('*.apt'))
    assert len(paths)==18
    for path in paths:
        target=redirect_target(path.read_bytes())
        if path.relative_to(root).as_posix()==OFF:
            assert target==NO_RENDER
        else:
            assert target=='appearance/lod/'+path.stem+'.lod'
            assert (root/target).is_file()
    assert (root/OFF).read_bytes()==off_appearance()

def box(node):
    sphere,limits=take(payload(node,'EXBX'),'0001')
    value=take(take(payload(sphere,'EXSP'),'0001'),'SPHR')
    assert len(value)==16 and struct.unpack('<4f',value)[3]>0
    ext=struct.unpack('<6f',payload(limits,'BOX '))
    assert all(ext[i]>ext[i+3] for i in range(3))

def appearance(node):
    # AppearanceTemplate::load_0003: two ExtentList::fetch calls, HPTS, FLOR.
    bounds,collision,hardpoints,floor=take(payload(node,'APPR'),'0003')
    box(bounds)
    tag,extent=collision
    if tag=='CMPT':
        # ComponentExtent::load_0000 calls CompositeExtent::load. CPST is
        # never itself registered with ExtentList::install.
        children=take(take(take(extent,'0000'),'CPST'),'0000')
        assert len(children) in (2,3,4)
        for child in children:box(child)
    elif tag=='NULL':assert extent==[]
    elif tag=='EXBX':box(collision)
    elif tag=='XCYL':
        cyl=struct.unpack('<5f',take(take(extent,'0000'),'CYLN'))
        assert cyl[3]>0 and cyl[4]>0
    else:raise ValueError('Unregistered or unsupported top-level collision form '+tag)
    names=set()
    for hp in payload(hardpoints,'HPTS'):
        record=payload(hp,'HPNT')
        name=record[48:]
        assert name in (b'hp_lens\0',b'foot\0') and name not in names
        names.add(name)
        if name==b'foot\0':
            m=struct.unpack('<12f',record[:48])
            assert m[:3]==(-1.,0.,0.) and m[4:7]==(0.,1.,0.) and m[8:11]==(0.,0.,-1.)
            assert m[3]==0 and 0<=m[7]<.2 and -1.8<m[11]<0
    assert take(payload(floor,'FLOR'),'DATA')==b'\0'
    return tag

def lod(raw):
    body=take(take(blocks(raw),'DTLA'),'0008')
    ap,pivot,info,children,*shapes=body
    tag=appearance(ap)
    assert payload(pivot,'PIVT')==b'\0'
    ranges=list(struct.iter_unpack('<iff',payload(info,'INFO')))
    leaves=payload(children,'DATA')
    assert len(leaves)==len(ranges) in (3,4)
    dist=0.
    for i,((index,lo,hi),child) in enumerate(zip(ranges,leaves)):
        assert i==index and lo==dist and lo<hi
        dist=hi
        name=payload(child,'CHLD')
        assert name[:4]==struct.pack('<i',i) and name.endswith((b'.msh\0',b'.apt\0'))
    assert dist==10000
    assert shapes==[(k,[('INFO',bytes(4))]) for k in ('RADR','TEST','WRIT')]
    return tag

def mesh(raw):
    ap,prims=take(take(blocks(raw),'MESH'),'0005')
    assert appearance(ap)=='NULL'
    count,*channels=take(payload(prims,'SPS '),'0001')
    assert struct.unpack('<I',payload(count,'CNT '))[0]==len(channels)>0
    for i,channel in enumerate(channels,1):
        name,info,sps=payload(channel,f'{i:04}')
        assert payload(name,'NAME').endswith(b'.sht\0') and payload(info,'INFO')==struct.pack('<I',1)
        flags,vtx,indices=payload(sps,'0001')
        assert payload(flags,'INFO')==struct.pack('<IBB',9,1,0)
        fmt,vertices=take(payload(vtx,'VTXA'),'0003')
        bits,n=struct.unpack('<II',payload(fmt,'INFO'))
        assert bits==4357 and len(payload(vertices,'DATA'))==32*n and n>0
        data=payload(indices,'INDX')
        nidx=struct.unpack_from('<I',data)[0]
        assert nidx>0 and nidx%3==0 and len(data)==4+2*nidx
        assert max(struct.unpack_from(f'<{nidx}H',data,4))<n

def check(root):
    check_redirects(root)
    paths=list(root.glob('appearance/lod/*.lod'))
    meshes=list(root.glob('appearance/mesh/*.msh'))
    assert len(paths)==17 and len(meshes)==65
    compound={p.name for p in paths if lod(p.read_bytes())=='CMPT'}
    assert compound=={f'of_republic_f{i:02}.lod' for i in (2,4,5,6,7,8,9,16)}
    chairs={p.name for p in paths if b'foot\0' in p.read_bytes()}
    if chairs:
        assert chairs=={f'of_republic_f{i:02}.lod' for i in (2,5,8,9,12,16)}
    for p in meshes:mesh(p.read_bytes())
    print('Native structure PASS: 17 DTLA, 8 CMPT, 65 MESH')

if __name__=='__main__':check(Path(__file__).resolve().parent/'client')
