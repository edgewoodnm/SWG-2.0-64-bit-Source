"""Byte-level checks following native Iff consumption, independent of the Blender reader."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import iter_unpack, unpack, unpack_from

HERE=Path(__file__).resolve().parent
ROOT=HERE/'client'
SERVER=HERE/'server/data/sku.0/sys.shared/compiled/game'
DOOR=b'door_nboo_emp_s02_x2'
CELLS=['r0','salon','holonet','workshop','bedroom','bath']
BASE='appearance/of_republic_residence'
SEEN=set()


def chunks(data):
    off=0
    while off<len(data):
        name,size=unpack_from('>4sI',data,off)
        off+=8
        body=data[off:off+size]
        assert len(body)==size
        if name==b'FORM':
            assert len(body)>=4
            yield '/'+body[:4].decode('ascii'),body[4:]
        else:
            yield name.decode('ascii'),body
        off+=size
    assert off==len(data)


def sequence(buf,*tags):
    records=list(chunks(buf))
    assert [k for k,v in records]==list(tags),([k for k,v in records],tags)
    return [v for k,v in records]


def form(buf,*tags):
    for tag in tags:
        buf,=sequence(buf,'/'+tag)
    return buf


def cstr(buf):
    name,end=buf.split(b'\0',1)
    assert name and not end
    return name.decode('ascii')


def read(name):
    SEEN.add(name)
    return (ROOT/name).read_bytes()


def array(data,fmt):
    count,=unpack_from('<i',data)
    result=list(iter_unpack('<'+fmt,data[4:]))
    assert count==len(result)>0
    return result


def box(buf):
    sphere,bounds=sequence(form(buf,'0001'),'/EXSP','BOX ')
    data,=sequence(form(sphere,'0001'),'SPHR')
    assert unpack('<4f',data)[3]>0
    x,y,z,u,v,w=unpack('<6f',bounds)
    assert u<x and v<y and w<z


def collision(buf):
    # ExtentList dispatches CMPT, and ComponentExtent calls CompositeExtent::load.
    # A CPST at the outer level will not be recognized by that factory.
    parts=list(chunks(form(buf,'CMPT','0000','CPST','0000')))
    assert parts
    for kind,node in parts:
        assert kind=='/EXBX'
        box(node)
    return len(parts)


def appearance(appr,solid=None):
    bounds,extent,points,floor=sequence(form(appr,'0003'),'/EXBX','/CMPT' if solid else '/NULL','/HPTS','/FLOR')
    box(bounds)
    if solid:
        assert extent==form(solid,'CMPT')
        collision(solid)
    else:
        assert extent==b''
    assert points==b'' and sequence(floor,'DATA')==[b'\0']


def mesh(name):
    appr,sps=sequence(form(read(name),'MESH','0005'),'/APPR','/SPS ')
    appearance(appr)
    sps=list(chunks(form(sps,'0001')))
    assert sps[0][0]=='CNT ' and unpack('<i',sps[0][1])==(len(sps)-1,) and len(sps)>1
    tris=0
    for k,(version,chunk) in enumerate(sps[1:],1):
        assert version==f'/{k:04}'
        shader,info,prim=sequence(chunk,'NAME','INFO','/0001')
        assert cstr(shader).startswith('shader/') and unpack('<i',info)==(1,)
        flags,vtx,idx=sequence(prim,'INFO','/VTXA','INDX')
        assert unpack('<iBB',flags)==(9,1,0)
        layout,verts=sequence(form(vtx,'0003'),'INFO','DATA')
        fmt,n=unpack('<ii',layout)
        assert fmt==0x1105 and n*32==len(verts) and 0<n<65536
        indices=array(idx,'H')
        assert len(indices)%3==0 and max(indices)[0]<n
        tris+=len(indices)//3
    return tris


def lod(name,solid):
    tags=('/APPR','PIVT','INFO','/DATA','/RADR','/TEST','/WRIT')
    appr,pivot,info,data,*shapes=sequence(form(read(name),'DTLA','0008'),*tags)
    appearance(appr,solid)
    assert pivot==b'\0'
    assert list(iter_unpack('<iff',info))==[(0,0.,36.),(1,36.,80.),(2,80.,155.),(3,155.,10000.)]
    for shape in shapes:
        assert sequence(shape,'INFO')==[bytes(4)]
    counts=[]
    for i,child in enumerate(sequence(data,*(['CHLD']*4))):
        assert unpack_from('<i',child)==(i,)
        counts.append(mesh('appearance/'+cstr(child[4:])))
    return counts


def graph(buf,expected):
    meta,nodes,edges,counts,starts=sequence(form(buf,'0001'),'META','PNOD','PEDG','ECNT','ESTR')
    assert unpack('<i',meta)==(3,)
    nodes=array(nodes,'4i4f')
    edges=array(edges,'2i2f')
    counts=array(counts,'i')
    starts=array(starts,'i')
    assert len(nodes)==len(counts)==len(starts)
    # SimplePathGraph::read restores graph type from the first node.
    assert nodes[0][3]==expected
    pos=0
    for i,node in enumerate(nodes):
        assert node[0]==i and starts[i]==(pos,) and counts[i][0]>0
        for _ in range(counts[i][0]):
            a,b,_,_=edges[pos]
            assert a==i and 0<=b<len(nodes)
            pos+=1
    assert pos==len(edges)
    return [node[2] for node in nodes if node[3]==0]


def floor(name,portals):
    buf=form(read(name),'FLOR','0006')
    kinds=[key for key,_ in chunks(buf)]
    tags=['VERT','TRIS']+(['/BTRE'] if '/BTRE' in kinds else [])+['BEDG','/PGRF']
    points,tris,*tree,edges,g=sequence(buf,*tags)
    points=array(points,'3f')
    tris=array(tris,'7i3f4B4i')
    assert graph(g,0)==portals
    if tree:
        nodes,=sequence(form(tree[0],'0000'),'NODS')
        nodes=array(nodes,'6f4i')
        leaves=[]
        for j,node in enumerate(nodes):
            index,uid,a,b=node[-4:]
            assert index==j
            if a==b==-1:
                leaves.append(uid)
            else:
                assert j<a<len(nodes) and j<b<len(nodes)
        assert sorted(leaves)==list(range(len(tris)))
    boundary=[]
    local=[]
    for i,t in enumerate(tris):
        assert t[3]==i and all(0<=p<len(points) for p in t[:3])
        for j,adj in enumerate(t[4:7]):
            if adj==-1:
                boundary.append((i,j,t[10+j]))
            else:
                assert 0<=adj<len(tris) and i in tris[adj][4:7]
            k=t[15+j]
            if k!=-1:
                assert adj==-1 and t[10+j]==1
                local.append(k)
    assert sorted(local)==list(range(len(portals)))
    assert boundary==array(edges,'iiB')
    return len(tris)


def audit():
    link=cstr(sequence(form(read(BASE+'_exterior.apt'),'APT ','0000'),'NAME')[0])
    head,geoms,cells,g,crc=sequence(form(read(BASE+'.pob'),'PRTO','0004'),'DATA','/PRTS','/CELS','/PGRF','CRC ')
    assert unpack('<2i',head)==(16,6) and unpack('<i',crc)==(-1210059823,)
    graph(g,3)
    for portal in sequence(geoms,*(['/IDTL']*16)):
        verts,index=sequence(form(portal,'0000'),'VERT','INDX')
        assert len(verts)%12==len(index)%12==0 and min(len(verts),len(index))>0
        assert all(0<=i<len(verts)//12 for i, in iter_unpack('<i',index))
    owners=Counter()
    counts={}
    for i,cell in enumerate(sequence(cells,*(['/CELL']*6))):
        buf=form(cell,'0005')
        chunk=list(chunks(buf))
        n,see=unpack_from('<iB',chunk[0][1])
        data,_,*ports,lights=sequence(buf,'DATA','/CMPT',*(['/PRTL']*n),'LGHT')
        assert see==1
        name,art,flr=data[5:].split(b'\0',2)
        assert name.decode()==CELLS[i] and flr[0]==1
        if i==0:
            assert art.decode()==link
        arr=array(lights,'B23f')
        assert len(arr)==(2 if i==0 else 7 if i==1 else 3)
        solid=b'FORM'+len(b'CMPT'+chunk[1][1]).to_bytes(4,'big')+b'CMPT'+chunk[1][1]
        active=[]
        for p in ports:
            raw,=sequence(p,'0005')
            disabled,pas,pid,cw,dest=unpack_from('<BBiBi',raw)
            assert disabled==0 and pas==(pid<5) and 0<=dest<6 and dest!=i
            owners[pid,cw,i,dest]+=1
            if pas:active.append(pid)
            style,xform=raw[11:].split(b'\0',1)
            assert style==(DOOR if pid==0 else b'')
            has,*x=unpack('<B12f',xform)
            assert has==(pid==0)
            if has:
                assert [round(v,3) for v in x]==[1,0,0,0,0,1,0,.52,0,0,1,-5.82]
        counts[CELLS[i]]=dict(boxes=collision(solid),lods=lod(art.decode(),solid),
                             floor_triangles=floor(cstr(flr[1:]),active),portals=len(ports))
    assert len(owners)==32 and {x[0] for x in owners}==set(range(16))
    for (pid,cw,i,dest),amount in owners.items():
        assert amount==owners[pid,1-cw,dest,i]==1
    return counts


def main():
    assert __debug__
    keyset=json.loads((HERE/'manifest.json').read_bytes())['assets']
    for key,digest in keyset.items():
        assert sha256(read(key)).hexdigest()==digest
        assert sha256((SERVER/key).read_bytes()).hexdigest()==digest
    SEEN.clear()
    report=audit()
    assert SEEN=={s for s in keyset if s.startswith('appearance/')}
    # Negative controls for malformed collision roots and missing FLOR.
    path=next(ROOT.rglob('*.lod'))
    appr=list(chunks(form(path.read_bytes(),'DTLA','0008')))[0][1]
    solid=form(appr,'0003')
    fields=list(chunks(solid))
    inner=fields[1][1]
    wrapped=b'FORM'+(4+len(inner)).to_bytes(4,'big')+b'CMPT'+inner
    appearance(appr,wrapped)
    assert len(solid)>21 and solid[-21:-9]==b'FORM\0\0\0\rFLOR'
    missing=b'FORM'+(len(appr)-8-21).to_bytes(4,'big')+appr[8:-21]
    for fn,args in ((collision,(form(inner,'0000'),)),(appearance,(missing,wrapped))):
        try:
            fn(*args)
        except AssertionError:
            continue
        raise AssertionError('invalid IFF fixture accepted')
    evidence=dict(cells=report,files=len(SEEN),trees='identical',negative_controls=2,
                  note='Offline raw IFF structure and payload checks, no server started.')
    (HERE/'audit-native.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print('PASS',evidence)


if __name__=='__main__':
    main()
