"""Verify native layout, placement geometry and seat/aisle access. Standard Python."""
import math
import runpy
import struct
import sys
from collections import Counter
from pathlib import Path

HERE=Path(__file__).resolve().parent
src=runpy.run_path(str(HERE/'create.py'))
geo=runpy.run_path(str(HERE.parent/'geometry/cells.py'))
NAMES={v:k for k,v in src['PATHS'].items()}
# Native foot hardpoints in local X/Z. Seat top heights at the model pivot,
# measured from the highest triangle intersecting a vertical line through it.
SEATING={'seat':(0,.6032,.4896),'settee':(0,.6032,.4657),'bench':(-.0013,.4891,.5)}
SUPPORTS={'desk':1.151,'coffee':.791,'board':1.0}


def parse(data):
    def head(start,tag):
        t,size=struct.unpack_from('>4sI',data,start)
        assert t==tag and start+8+size<=len(data)
        return start+8+size
    assert head(0,b'FORM')==head(12,b'FORM')==len(data)
    assert data[8:12]==b'INLY' and data[20:24]==b'0000'
    pos=24
    while pos<len(data):
        end=head(pos,b'NODE')
        path,cell,body=data[pos+8:end].split(b'\0',2)
        m=struct.unpack('<12f',body)
        assert all(map(math.isfinite,m))
        assert (m[1],m[4],m[5],m[6],m[9])==(0,0,1,0,0)
        assert m[0]==m[10] and m[2]==-m[8] and abs(m[0]**2+m[2]**2-1)<1.e-6
        yield cell.decode('ascii'),NAMES[path.decode('ascii')],m
        pos=end


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]


class Piece:
    def __init__(self,part,m):
        self.key=part
        self.y=m[7]
        self.u,self.v=(m[0],m[8]),(m[2],m[10])
        _,self.a,self.b,self.pivot=src['PARTS'][part]
        self.x,self.z=m[3],m[11]
        self.x,self.z=self.world(0,self.pivot)

    def __repr__(self):
        return f'{self.key}({self.x:.2f},{self.z:.2f})'

    def world(self,a,b):
        return (self.x+self.u[0]*a+self.v[0]*b,self.z+self.u[1]*a+self.v[1]*b)

    def clearance(self,x,z):
        d=(x-self.x,z-self.z)
        return math.hypot(max(0,abs(dot(d,self.u))-self.a),max(0,abs(dot(d,self.v))-self.b))

    def extent(self,axis):
        return self.a*abs(dot(self.u,axis))+self.b*abs(dot(self.v,axis))

    def overlaps(self,t):
        d=(self.x-t.x,self.z-t.z)
        return all(abs(dot(d,axis))<self.extent(axis)+t.extent(axis)+.015 for axis in (self.u,self.v,t.u,t.v))


def route(name):
    nodes,edges=geo['routes'](name)
    for a,b in edges:
        x,_,z=nodes[a][2]
        X,_,Z=nodes[b][2]
        n=math.ceil(math.hypot(X-x,Z-z)/.1)
        for k in range(n+1):
            yield x+(X-x)*k/n,z+(Z-z)*k/n


def thresholds(name):
    # Keep the entire width clear for 1.5 m inside every passable doorway.
    for port in geo['PASSAGES']:
        if name not in port[:2]:
            continue
        _,_,x,z,_,width,_,_=port
        nx,nz=geo['normal'](name,port)
        yield x+nx*.75,z+nz*.75,nx,nz,width/2


def audit(name,rows):
    pieces=[Piece(part,m) for room,part,m in rows if room==name]
    if not pieces:
        yield 'missing decor'
        return
    l,r,h,f=geo['inset'](name)
    y=geo['PLAN'][name][4]
    aisle=list(route(name))
    entries=list(thresholds(name))
    for j,p in enumerate(pieces):
        hits=[q for q in pieces if p!=q and p.overlaps(q)]
        if p.key=='lamp':
            if len(hits)!=1 or hits[0].key not in SUPPORTS or abs(p.y-y-SUPPORTS[hits[0].key])>.001:
                yield 'lamp support',p,hits
            else:
                table=hits[0]
                distance=p.x-table.x,p.z-table.z
                if abs(dot(distance,table.u))+p.a>table.a or abs(dot(distance,table.v))+p.b>table.b:
                    yield 'lamp edge',p,table
            continue
        if p.y!=y:
            yield 'floor',p,p.y
        for q in hits:
            if q.key!='lamp' and q in pieces[:j]:
                yield 'overlap',p,q
        for x,z in [p.world(i*p.a,k*p.b) for i in (-1,1) for k in (-1,1)]:
            if min(x-l,h-x,z-r,f-z)<.12:
                yield 'wall',p
                break
        gap=min(p.clearance(*pt) for pt in aisle)
        if gap<.55:
            yield 'path',p,round(gap,2)
        for x,z,nx,nz,w in entries:
            d=p.x-x,p.z-z
            if all(abs(dot(d,axis))<p.extent(axis)+.75*abs(dot((nx,nz),axis))
                   +w*abs(dot((-nz,nx),axis))+.15 for axis in ((1,0),(0,1),p.u,p.v)):
                yield 'threshold',p,(x,z)
        if name=='grandhall' and p.clearance(0,-5)<3.5:
            yield 'dais',p
        if name in geo['TERMINALS']:
            x,_,z=geo['TERMINALS'][name]
            if p.clearance(x,z)<1.4:
                yield 'terminal',p
        if p.key in SEATING:
            a,b,height=SEATING[p.key]
            assert .4<height<=.5
            x,z=p.world(a,b)
            for q in pieces:
                if q!=p and q.key!='lamp' and q.clearance(x,z)<.27:
                    yield 'feet',p,q,round(q.clearance(x,z),2)
                if q!=p and q.key in SEATING and math.hypot(q.x-p.x,q.z-p.z)<1.39:
                    yield 'seat spacing',p,q
            if p.key=='seat' and name in ('grandhall','senate'):
                center_z=-5 if name=='grandhall' else -19.5
                d=(-p.x,center_z-p.z)
                if dot(d,p.v)/math.hypot(*d)<.99999:
                    yield 'facing',p


def verify(client):
    b=(Path(client)/src['TARGET']).read_bytes()
    rows=list(parse(b))
    assert len(rows)==len(set(rows)) and b==src['encode'](src['plan']())
    assert set(p for _,p,_ in rows)==set(src['PARTS'])
    rooms=set(geo['PLAN'])-set(geo['STAIRS'])
    assert set(n for n,_,_ in rows)==rooms
    seats=Counter(n for n,k,_ in rows if k in SEATING)
    assert len(rows)==234 and set(seats)==rooms and sum(seats.values())==95
    assert seats['grandhall']==16 and seats['senate']==10
    assert Counter(k for _,k,_ in rows if k in SEATING)=={'seat':64,'settee':16,'bench':15}
    print(len(rows),'placements,',sum(seats.values()),'seats',dict(seats))
    errors=[(room,item) for room in sorted(rooms) for item in audit(room,rows)]
    for problem in errors:
        print(*problem)
    assert not errors,len(errors)
    return len(rows)


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run checks without Python optimization.')
    verify(Path(sys.argv[1]) if len(sys.argv)>1 else src['CLIENT'])
