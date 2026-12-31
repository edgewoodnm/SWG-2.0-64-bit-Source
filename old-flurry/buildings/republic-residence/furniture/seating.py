"""Convert the six Republic seats in an unseated native export, producing a separate resource delta."""
from pathlib import Path
from math import sqrt, isclose, isfinite
import struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import native_forms as nf

# Positions in native meters. The chair playback script aligns the actor's feet,
# not the hip joint. A yaw of 180 degrees points away from the backs at +Z.
# Each placed object has one seat. Use the foot end of the bed.
# item: (local foot Y, local foot Z)
SEATS={2:(.010,-.220),5:(.040,-1.380),8:(0.,-.500),
       9:(.005,-.600),12:(0.,-.410),16:(.055,-.570)}
STOOL_HEIGHT=.45

def pack(nodes):
    output=bytearray()
    for tag,data in nodes:
        if isinstance(data,list):
            data=tag.encode('ascii')+pack(data)
            tag='FORM'
        output+=struct.pack('>4sI',tag.encode('ascii'),len(data))+data
    return bytes(output)

def unpack(raw,kind,version):
    tree=nf.blocks(raw)
    assert pack(tree)==raw
    return tree,nf.take(nf.take(tree,kind),version)

def anchor(index):
    y,z=SEATS[index]
    return struct.pack('<12f',-1,0,0,0, 0,1,0,y, 0,0,-1,z)+b'foot\0'

def stool_bounds(appr):
    bounds=nf.take(nf.payload(appr[0],'EXBX'),'0001')
    sphere=nf.take(nf.payload(bounds[0],'EXSP'),'0001')
    before=struct.unpack('<6f',nf.payload(bounds[1],'BOX '))
    assert all(abs(a-b)<1e-6 for a,b in zip(before,(.26,.76,.26,-.26,0,-.26)))
    radius=sqrt(.26**2*2+(STOOL_HEIGHT/2)**2)
    sphere[:]=[('SPHR',struct.pack('<4f',0,STOOL_HEIGHT/2,0,radius))]
    bounds[1]=('BOX ',struct.pack('<6f',.26,STOOL_HEIGHT,.26,-.26,0,-.26))

def seat_lod(raw,index):
    nf.lod(raw)
    tree,body=unpack(raw,'DTLA','0008')
    ap=nf.take(nf.payload(body[0],'APPR'),'0003')
    points=nf.payload(ap[2],'HPTS')
    assert points==[], 'Apply once to an unseated export'
    points.append(('HPNT',anchor(index)))
    if index==12:
        stool_bounds(ap)
        cyl=nf.take(nf.payload(ap[1],'XCYL'),'0000')
        x,y,z,r,h=struct.unpack('<5f',nf.take(cyl,'CYLN'))
        assert x==y==z==0 and isclose(r,.24024,abs_tol=1e-6) and isclose(h,.76,abs_tol=1e-6)
        cyl[:]=[('CYLN',struct.pack('<5f',x,y,z,r,STOOL_HEIGHT))]
    result=pack(tree)
    assert nf.lod(result)==nf.lod(raw)
    return result

def lower(y):
    # Keep the foot plate and cushion thickness. Shorten only lengths in the stem.
    if y<=.056:return y
    if y>=.631:return y-(.76-STOOL_HEIGHT)
    if .225<=y<=.235:return y-.095
    if y<.225:return .056+(y-.056)*(.130-.056)/(.225-.056)
    return .140+(y-.235)*(.631-(.76-STOOL_HEIGHT)-.140)/(.631-.235)

def vertices(data,indices):
    old=list(struct.iter_unpack('<8f',data))
    result=bytearray(data)
    links=[set() for _ in old]
    for tri in struct.iter_unpack('<HHH',indices[4:]):
        for i in tri:links[i].update(tri)
    for i,(x,y,z,nx,ny,nz,u,v) in enumerate(old):
        heights=[old[j][1] for j in links[i]]
        lo,hi=min(heights),max(heights)
        scale=(lower(hi)-lower(lo))/(hi-lo) if hi-lo>1e-6 else 1.
        assert scale>0
        ny/=scale
        length=sqrt(nx*nx+ny*ny+nz*nz)
        assert isfinite(length) and length>0
        struct.pack_into('<f',result,32*i+4,lower(y))
        struct.pack_into('<3f',result,32*i+12,nx/length,ny/length,nz/length)
    return bytes(result)

def stool_mesh(raw):
    nf.mesh(raw)
    tree,(ap,parts)=unpack(raw,'MESH','0005')
    stool_bounds(nf.take(nf.payload(ap,'APPR'),'0003'))
    channels=nf.take(nf.payload(parts,'SPS '),'0001')[1:]
    for _,channel in channels:
        _,vtx,idx=nf.payload(channel[2],'0001')
        body=nf.take(nf.payload(vtx,'VTXA'),'0003')
        body[1]=('DATA',vertices(nf.payload(body[1],'DATA'),nf.payload(idx,'INDX')))
    result=pack(tree)
    nf.mesh(result)
    return result

def build(root):
    assert __debug__
    changes={}
    for index in SEATS:
        path=f'appearance/lod/of_republic_f{index:02d}.lod'
        changes[path]=seat_lod((root/path).read_bytes(),index)
    for level in range(4):
        path=f'appearance/mesh/of_republic_f12_l{level}.msh'
        changes[path]=stool_mesh((root/path).read_bytes())
    return changes

def write(root,destination):
    paths=build(root)
    assert root.resolve()!=destination.resolve()
    for name,data in paths.items():
        target=destination/name
        assert destination.resolve() in target.resolve().parents
        target.parent.mkdir(parents=True,exist_ok=True)
        if not target.exists():
            with target.open('xb') as stream:stream.write(data)
        assert target.read_bytes()==data
    print('Wrote six seat definitions and four matching stool details.')

if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=3:raise SystemExit('Use python seating.py INPUT_ROOT NEW_OUTPUT_ROOT with checks enabled')
    write(Path(sys.argv[1]),Path(sys.argv[2]))
