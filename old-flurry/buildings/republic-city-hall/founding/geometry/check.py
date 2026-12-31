"""Verify native geometry independently of Blender. Usage: python -I -B check.py client"""
from pathlib import Path
from struct import unpack,unpack_from,iter_unpack,pack
from math import ceil,dist
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import cells as c


def chunks(data):
    pos=0
    while pos<len(data):
        tag,n=unpack_from('>4sI',data,pos)
        block=data[pos+8:pos+n+8]
        assert len(block)==n
        if tag==b'FORM':
            yield '/'+block[:4].decode(),block[4:]
        else:
            yield tag.decode(),block
        pos+=8+n
    assert pos==len(data)


def form(data,*path):
    for key in path:
        (tag,data),=chunks(data)
        assert tag=='/'+key
    return data


def vec(block,fmt):
    size,=unpack_from('<i',block)
    items=list(iter_unpack('<'+fmt,block[4:]))
    assert size==len(items)
    return items


def connected(size,edges):
    visited={0}
    while True:
        more={b for a,b in edges if a in visited}-visited
        if not more:
            break
        visited.update(more)
    assert visited==set(range(size)),(size,visited)
    assert {(b,a) for a,b in edges}==set(edges)


def graph(data):
    fields=dict(chunks(form(data,'0001')))
    nodes=vec(fields['PNOD'],'4i4f')
    links=vec(fields['PEDG'],'2i2f')
    connected(len(nodes),[(a,b) for a,b,_,_ in links])
    offset=0
    for i,((first,),(count,)) in enumerate(zip(vec(fields['ESTR'],'i'),vec(fields['ECNT'],'i'),strict=True)):
        assert first==offset and count>0 and nodes[i][0]==i
        assert all(a==i for a,b,_,_ in links[first:first+count])
        offset+=count
    assert offset==len(links)
    return nodes,links


def on_surface(pt,faces):
    x,y,z=pt
    for (a,p,b),(u,q,v),(s,r,t) in faces:
        det=(u-a)*(t-b)-(s-a)*(v-b)
        assert det<0
        i=((x-a)*(t-b)-(s-a)*(z-b))/det
        j=((u-a)*(z-b)-(x-a)*(v-b))/det
        if min(i,j,1-i-j)>-1e-5 and abs((1-i-j)*p+i*q+j*r-y)<1e-4:
            return True
    return False


def clear(pt,boxes,radius=.25):
    x,y,z=pt
    return not any(a-radius<x<b+radius and p<y+2 and q>y+.02 and s-radius<z<t+radius
                   for a,p,s,b,q,t in boxes)


def floor(root,name,source,openings,boxes):
    data=dict(chunks(form((root/source).read_bytes(),'FLOR','0006')))
    vertices=vec(data['VERT'],'3f')
    triangles=vec(data['TRIS'],'7i3f4B4i')
    faces=[[vertices[j] for j in row[:3]] for row in triangles]
    walk,links=graph(data['/PGRF'])
    expected,edges=c.routes(name)
    assert len(walk)==len(expected)
    assert [(a,b) for a,b,_,_ in links]==sorted(edges+[(b,a) for a,b in edges])
    for n,(kind,key,p) in zip(walk,expected):
        assert n[2:4]==(key,kind) and dist(p,n[4:7])<1e-4
    assert [n[2] for n in walk if n[3]==0]==openings
    boundary,adjacent,matched=[],[],{}
    for i,t in enumerate(triangles):
        assert i==t[3] and t[8]<-.915
        for j,adj in enumerate(t[4:7]):
            a,b=faces[i][j],faces[i][(j+1)%3]
            k=t[15+j]
            if adj!=-1:
                assert 0<=adj<len(triangles) and i in triangles[adj][4:7]
                assert a in faces[adj] and b in faces[adj] and t[10+j]==1 and k==-1
                adjacent.append((i,adj))
            else:
                boundary.append((i,j,t[10+j]))
            if k!=-1:
                assert t[10+j]==1 and adj==-1 and k not in matched
                matched[k]=c.edge(a,b)
    connected(len(faces),adjacent)
    assert boundary==vec(data['BEDG'],'iiB')
    assert sorted(matched)==list(range(len(openings)))
    for i,pid in enumerate(openings):
        p=c.PASSAGES[pid]
        assert matched[i]==c.edge(*c.portal_vertices(p,False)[:2])
    samples=0
    for a,b,_,_ in links:
        if b<a:
            continue
        p,q=walk[a][4:7],walk[b][4:7]
        steps=ceil(dist(p,q)*10)
        for j in range(steps+1):
            pt=tuple(u+(v-u)*j/steps for u,v in zip(p,q))
            assert on_surface(pt,faces),(name,'surface gap',a,b,pt)
            assert clear(pt,boxes),(name,'collision',a,b,pt)
            samples+=1
    if name in c.TERMINALS:
        x,y,z=c.TERMINALS[name]
        assert on_surface((x,y,z),faces) and clear((x,y,z),boxes)
        side=-1 if name=='grandhall' else 1
        assert any(dist(n[4:7],(x,y,z+side*1.1))<.01 for n in walk)
    if name=='overlook':
        assert not clear((0,8,7),boxes)
    if name=='grandhall':
        assert not clear((0,2,-5),boxes)
    return samples,len(triangles)


def verify(root):
    ports=[*c.PASSAGES,c.LOOKOUT,*c.windows()]
    fields=dict(chunks(form((root/f'appearance/{c.BASE}.pob').read_bytes(),'PRTO','0004')))
    assert unpack('<2i',fields['DATA'])==(len(ports),16)
    nodes,links=graph(fields['/PGRF'])
    assert [n[3] for n in nodes]==[3]+[5]*18+[4]*16
    assert {tuple(sorted((a,b))) for a,b,_,_ in links}=={
        (i,19+c.ROOMS.index(n)) for i,p in enumerate(c.PASSAGES) for n in p[:2]}
    prisms=list(chunks(fields['/PRTS']))
    assert len(prisms)==len(ports)
    for i,(tag,b) in enumerate(prisms):
        assert tag=='/IDTL'
        block=dict(chunks(form(b,'0000')))
        assert list(iter_unpack('<3i',block['INDX']))==[(0,1,2),(0,2,3)]
        verts=c.portal_vertices(ports[i],i<19)
        assert block['VERT']==b''.join(pack('<3f',*v) for v in verts)
    amounts=[0,0]
    cells=list(chunks(fields['/CELS']))
    assert len(cells)==16
    for i,(kind,b) in enumerate(cells):
        assert kind=='/CELL'
        ((_,d),(shape,solid),*connections,(lg,lighting))=list(chunks(form(b,'0005')))
        assert shape=='/CMPT' and lg=='LGHT' and len(vec(lighting,'B23f'))>=2
        total,see=unpack_from('<iB',d)
        name,art,flr=d[5:].split(b'\0',2)
        name=name.decode()
        assert name==c.ROOMS[i] and see and flr[0]==1 and flr[-1]==0
        assert art.decode()==(f'appearance/mesh/{c.BASE}_{name}.msh' if i else f'appearance/lod/{c.BASE}_entry.lod')
        assert total==len(connections)
        boxes=[]
        for tag,shape in chunks(form(solid,'0000','CPST','0000')):
            assert tag=='/EXBX'
            bounds=dict(chunks(form(shape,'0001')))['BOX ']
            u,v,w,x,y,z=unpack('<6f',bounds)
            boxes.append((x,y,z,u,v,w))
        assert len(boxes)==len(c.boxes(name))
        assert all(dist(a,b)<1e-4 for a,b in zip(boxes,c.boxes(name)))
        ids=[j for j,p in enumerate(ports) if name in p[:2]]
        assert len(ids)==len(connections)
        for j,(tag,record) in zip(ids,connections):
            assert tag=='/PRTL'
            row=dict(chunks(record))['0005']
            first=ports[j][0]==name
            dest=c.ROOMS.index(ports[j][1 if first else 0])
            assert unpack_from('<BBiBi',row)==(0,j<19,j,first,dest)
            style,t=row[11:].split(b'\0',1)
            assert style==(c.DOOR.encode() if not j else b'') and t[0]==(j==0)
            if not j:
                assert unpack('<12f',t[1:])==(-1,0,0,0,0,1,0,2,0,0,-1,17.75)
        n,t=floor(root,name,flr[1:-1].decode(),[j for j in ids if j<19],boxes)
        amounts[0]+=n
        amounts[1]+=t
    print('PASS',len(cells),'cells,',len(ports),'reciprocal ports, 19 walkable,',
          amounts[1],'floor triangles,',amounts[0],'walk samples, three terminal approaches')


if __name__=='__main__':
    assert __debug__ and len(sys.argv)==2
    verify(Path(sys.argv[1]))
