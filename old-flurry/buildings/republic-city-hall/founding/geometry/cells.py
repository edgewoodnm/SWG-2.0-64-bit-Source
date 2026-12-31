"""Native Republic City Hall floors, access, sight lines, collision and path graphs.
Use Blender 3.6 with io_scene_swg. World coordinates are X, Y up, +Z front in metres.
"""
from pathlib import Path
from hashlib import sha256
from math import sqrt
import json
import runpy
import sys

HERE = Path(__file__).resolve().parent
BASE = 'of_republic_cityhall'
CLIENT = HERE / 'client'
SERVER = HERE / 'server/data/sku.0/sys.shared/compiled/game'

# Room rectangles are left, rear, right, front, floor, ceiling. An exterior wall
# gets 0.5 m on the inside and a shared wall 0.1 m. Both flights occupy one cell.
PLAN = {
    'hall1':       (-7,7,7,18,2,7.8),
    'grandhall':   (-12,-17,12,7,2,13.5),
    'library':     (-31,-22,-17,7,2,7.8),
    'mayoroffice': (17,-22,31,7,2,7.8),
    'services':    (-26,7,-7,16,2,7.8),
    'tribunal':    (7,7,26,16,2,7.8),
    'gallery':     (-12,-28,12,-17,2,7.8),
    'hall2':       (-17,-22,-12,7,2,13.5),
    'eaststair':   (12,-22,17,7,2,13.5),
    'senate':      (-12,-28,12,-17,8,13.5),
    'diplomatic':  (-31,-22,-17,-5,8,13.5),
    'admin':       (17,-22,31,-5,8,13.5),
    'meeting':     (-31,-5,-17,7,8,13.5),
    'briefing':    (17,-5,31,7,8,13.5),
    'overlook':    (-26,7,26,16,8,13.5)
}
ROOMS = ('r0', *PLAN)
STAIRS = ('hall2', 'eaststair')
# Side numbers: west, rear, east, front.
OUTER = {'hall1':[3], 'grandhall':[], 'library':[0,1], 'mayoroffice':[1,2],
         'services':[0,3], 'tribunal':[2,3], 'gallery':[0,1,2],
         'hall2':[1], 'eaststair':[1], 'senate':[0,1,2], 'diplomatic':[0,1],
         'admin':[1,2], 'meeting':[0], 'briefing':[2], 'overlook':[0,2,3]}
TERMINALS = {'grandhall':(-4.8,2,4), 'library':(-19,2,1), 'mayoroffice':(19,2,1)}
# The 6 x 4 arch is fitted with the tested Residence door and its own frame.
DOOR='door_nboo_emp_s02_x2'
# Cell A, cell B, X, Z, axis along the opening, width, height, sill.
PASSAGES = (
    ('r0','hall1',0,17.75,'X',3.6,3.3,2),
    ('hall1','grandhall',0,7,'X',6,4,2),
    ('grandhall','gallery',0,-17,'X',5,4,2),
    ('grandhall','hall2',-12,5,'D',3,3.2,2),
    ('grandhall','eaststair',12,5,'D',3,3.2,2),
    ('hall2','library',-17,5,'D',3,3.2,2),
    ('eaststair','mayoroffice',17,5,'D',3,3.2,2),
    ('hall1','services',-7,11.5,'D',3,3.2,2),
    ('hall1','tribunal',7,11.5,'D',3,3.2,2),
    ('library','services',-21,7,'X',3,3.2,2),
    ('mayoroffice','tribunal',21,7,'X',3,3.2,2),
    ('hall2','senate',-12,-19.5,'D',3,3.2,8),
    ('eaststair','senate',12,-19.5,'D',3,3.2,8),
    ('hall2','diplomatic',-17,-19.5,'D',3,3.2,8),
    ('eaststair','admin',17,-19.5,'D',3,3.2,8),
    ('diplomatic','meeting',-24,-5,'X',3,3.2,8),
    ('admin','briefing',24,-5,'X',3,3.2,8),
    ('meeting','overlook',-21,7,'X',3,3.2,8),
    ('briefing','overlook',21,7,'X',3,3.2,8)
)
LOOKOUT = ('overlook','grandhall',0,7,'X',18,4.3,9.2)


def windows():
    rows = runpy.run_path(str(HERE.parent / 'windows.py'))['WINDOWS']
    return [('r0',name,x,z,axis,w,height,y) for name,x,z,axis,w,y,height in rows]


def wall(name, link):
    _,_,x,z,axis,_,_,_ = link
    l,r,h,f = PLAN[name][:4]
    if name=='hall1' and link==PASSAGES[0]:
        return 3
    if axis == 'X':
        assert z in (r,f)
        return 1 if z == r else 3
    assert axis == 'D' and x in (l,h)
    return 0 if x == l else 2


def margin(name,k):
    return .5 if k in OUTER[name] else .1


def inset(name):
    return tuple(v + margin(name,k) * (1 if k<2 else -1)
                 for k,v in enumerate(PLAN[name][:4]))


def holes(name,k):
    result = []
    for link in PASSAGES:
        if name in link[:2] and wall(name,link)==k:
            _,_,x,z,_,w,h,y = link
            a = x if k%2 else z
            result.append((a-w/2,a+w/2,y,y+h))
    return sorted(result)


def center(port):
    return port[2],port[7],port[3]


def normal(name,port):
    # Towards the named owner. The winding of the first owner is clockwise.
    if name=='r0':
        x,z = normal(port[1],port)
        return -x,-z
    return ((1,0),(0,1),(-1,0),(0,-1))[wall(name,port)]


def portal_vertices(port,walk):
    x,y,z = center(port)
    nx,nz = normal(port[0],port)
    assert normal(port[1],port)==(-nx,-nz)
    w,Y = port[5]/2,y+port[6]
    y -= .11 if walk else 0
    return [(x+u*nz,h,z-u*nx) for u,h in [(-w,y),(w,y),(w,Y),(-w,Y)]]


def quad(a,b,c,d):
    yield [a,b,c]
    yield [a,c,d]


def panel(l,r,h,f,Y,F=None):
    if F is None:
        F=Y
    assert l<h and r<f
    yield from quad((l,Y,r),(h,Y,r),(h,F,f),(l,F,f))


def room(name, rect, y, cuts=()):
    # A convex fan keeps each portal sill a single edge. The four sides may
    # have different split positions, including the two stair landings.
    l,r,h,f = rect
    mid = ((l+h)/2,y,(r+f)/2)
    for k in range(4):
        at = rect[k]
        low,high = (l,h) if k%2 else (r,f)
        split = {low,high}
        for s,vals in cuts:
            if k==s:
                split.update(vals)
        def point(u,v=at):
            return (u,y,v) if k%2 else (v,y,u)
        for a,b,level,_ in holes(name,k):
            if y==level and at==inset(name)[k]:
                assert low<=a<b<=high,(name,k,low,a,b,high)
                split.update((a,b))
                face=17.75 if name=='hall1' and k==3 else PLAN[name][k]
                yield from quad(point(a),point(b),point(b,face),point(a,face))
        split = sorted(split)
        for a,b in zip(split,split[1:]):
            yield [point(a),point(b),mid]


def surfaces(name):
    if name=='r0':
        back = (-12,-1.8,1.8,12)
        front = (-12,-11,-7,-6,6,7,11,12)
        for z,coords in [(18,back),(20,front)]:
            for a,b in zip(coords,coords[1:]):
                yield [(a,2,z),(b,2,z),(0,2,19)]
        for x in (-12,12):
            yield [(x,2,18),(x,2,20),(0,2,19)]
        yield from panel(-1.8,17.75,1.8,18,2)
        yield from panel(-6,20,6,24.8,2,0)
        yield from panel(-6,24.8,6,32,0)
        for x in (-9,9):
            yield from panel(x-2,20,x+2,32,2,0)
    elif name=='hall1':
        # The upper two metres of the lobby plan project past the side rooms.
        yield from room(name,(-6.9,7.1,6.9,16),2,[(3,(-6.5,6.5))])
        yield from room(name,(-6.5,16,6.5,17.5),2)
    elif name in STAIRS:
        l,r,h,f = inset(name)
        x=(l+h)/2
        pair=(x-2,x+2)
        yield from room(name,(l,3,h,f),2,[(1,pair)])
        yield from panel(x-2,-4,x+2,3,5,2)
        yield from panel(x-2,-6,x+2,-4,5)
        yield from panel(x-2,-13,x+2,-6,8,5)
        yield from room(name,(l,r,h,-13),8,[(3,pair)])
    else:
        yield from room(name,inset(name),PLAN[name][4])


def edge(a,b):
    return tuple(sorted(tuple(round(v,4) for v in point) for point in (a,b)))


def boxes(name):
    # Return (left, bottom, rear, right, top, front) vanes in native axes.
    result=[]
    def box(x,X,z,Z,y,Y):
        assert x<X and z<Z and y<Y
        result.append((x,y,z,X,Y,Z))
    def slab(k,n,N,l,h,y,Y):
        if l<h:
            box(*((l,h,n,N) if k%2 else (n,N,l,h)),y,Y)
    if name=='r0':
        # Arch cut and protected jambs. Site envelope follows the offset wings.
        for s in (-1,1):
            span=lambda a,b:sorted([a*s,b*s])
            box(*span(1.8,7),17.5,18.08,-4,7.8)
            box(*span(6.5,7.05),16,18,-4,7.8)
            box(*span(7,26),15.5,16.05,-4,13.65)
            box(*span(25.5,26.05),6.9,16,-4,13.65)
            box(*span(26,31),6.5,7.05,-4,13.65)
            box(*span(30.5,31.05),-22,7,-4,13.65)
            box(*span(12,31),-22.05,-21.5,-4,13.65)
            box(*span(11.5,12.05),-28,-22,-4,13.65)
            # The sloped FLR carries the feet. These narrow boxes sit wholly
            # outside the clear width of the two ramps and central stairs.
            for i in range(6):
                z=20+2*i
                for a,b in ((6.75,7),(11,11.25)):
                    box(*span(a,b),z,z+2,-1,2.5-i/3)
                box(*span(6.08,6.7),20+.8*i,20+.8*(i+1),-1,2.55-i/3)
            for x,z in ((5.8,27),(11.5,32)):
                box(*span(x-.26,x+.26),z-.26,z+.26,-.2,1.44)
        box(-1.8,1.8,17.5,18.08,5.3,7.8)
        box(-12,12,-28.05,-27.5,-4,13.65)
        box(-12,12,18,20,-4,1.78)
        box(-12,12,-28,-22,-4,1.75)
        box(-31,31,-22,7,-4,1.75)
        box(-26,26,7,16,-4,1.75)
        box(-7,7,16,18,-4,1.75)
        box(-31,31,-22,7,13.5,13.8)
        box(-12,12,-28,-22,13.5,13.8)
        box(-26,26,7,16,13.5,13.8)
        return result
    l,r,h,f,y,Y=PLAN[name]
    for k,at in enumerate((l,r,h,f)):
        low,high=(l,h) if k%2 else (r,f)
        left,right=sorted((at,inset(name)[k]))
        left-=.025
        right+=.025
        for a,b,bottom,top in holes(name,k):
            assert low<=a<b<=high
            slab(k,left,right,low,a,y-.15,Y)
            if bottom>y:
                slab(k,left,right,a,b,y-.15,bottom-.15)
            slab(k,left,right,a,b,top,Y)
            low=b
        # Full invisible barrier at the upper gallery. Sight passes through
        # the POB opening independently of collision and the FLR boundary.
        slab(k,left,right,low,high,y-.15,Y)
    box(l,h,r,f,Y,Y+.18)
    if name=='hall1':
        box(-7,-6.5,16,18,y-.15,Y)
        box(6.5,7,16,18,y-.15,Y)
    if name in STAIRS:
        x=(l+h)/2
        for s in (-1,1):
            a,b=sorted((x+s*2,x+s*2.22))
            for start,deck in ((3,2),(-6,5)):
                for i in range(5):
                    z=start-i*1.4
                    box(a,b,z-1.4,z,deck-.3+.6*i,deck+1.55+.6*i)
            box(a,b,-6,-4,4.7,6.12)
    if name=='grandhall':
        for i in range(-5,5):
            x=i*.48
            half=sqrt(2.4**2-(x+.24)**2)
            box(x,x+.48,-5-half,-5+half,1.96,3.1)
    return result


def collision(idx):
    from io_scene_swg import extents
    shape=extents.ComponentExtent()
    shape.extent=extents.CompositeExtent()
    shape.extent.extents=[extents.BoxExtents(b[:3],b[3:]) for b in boxes(ROOMS[idx])]
    return shape


def hub(name):
    if name=='r0':
        return (0,2,19)
    if name=='grandhall':
        return (0,2,3)
    l,r,h,f,y,_ = PLAN[name]
    x=(l+h)/2
    if name in STAIRS:
        return (x,5,-5)
    if name=='senate':
        return (0,8,-18.4)
    if name=='overlook':
        return (0,8,10)
    if name=='meeting':
        return (x+4,8,1)
    return (x,y,(r+f)/2)


def graph(nodes,pairs):
    from io_scene_swg import swg_types as swg
    result=swg.PathGraph()
    for kind,key,pos in nodes:
        n=swg.PathGraphNode()
        n.index,n.type,n.key,n.position=len(result.nodes),kind,key,pos
        n.radius=.4 if kind==1 else 0.
        result.nodes.append(n)
    for a,b in sorted(pairs+[(b,a) for a,b in pairs]):
        e=swg.PathGraphEdge()
        e.indexA,e.indexB=a,b
        result.edges.append(e)
    return result


def building_graph():
    ports=[(5 if i else 3,i,center(p)) for i,p in enumerate(PASSAGES)]
    places=[(4,i,hub(n)) for i,n in enumerate(ROOMS)]
    return graph(ports+places,[(i,len(ports)+ROOMS.index(n)) for i,p in enumerate(PASSAGES) for n in p[:2]])


def routes(name):
    ids=[i for i,p in enumerate(PASSAGES) if name in p[:2]]
    nodes=[(0,i,center(PASSAGES[i])) for i in ids]
    pairs=[]
    def connect(a,b):
        assert a!=b
        pairs.append((a,b))
    def point(pos,*others):
        k=len(nodes)
        nodes.append((1,-1,pos))
        for neighbor in others:
            connect(k,neighbor)
        return k
    at={}
    for j,i in enumerate(ids):
        port=PASSAGES[i]
        x,y,z=center(port)
        nx,nz=normal(name,port)
        at[i]=point((x+nx,y,z+nz),j)
    if name=='r0':
        crest=point((0,2,20),at[0])
        foot=point((0,0,24.8),crest)
        point((0,0,31.8),foot)
        for x in (-9,9):
            lane=point((x,2,19),at[0])
            top=point((x,2,20),lane)
            point((x,0,32),top)
    elif name in STAIRS:
        x=hub(name)[0]
        last=point((x,2,5),*[at[i] for i in ids if i<11])
        for z,y in ((3,2),(-4,5),(-5,5),(-6,5),(-13,8)):
            last=point((x,y,z),last)
        point((x,8,-19.5),last,*[at[i] for i in ids if i>=11])
    elif name=='grandhall':
        north=point((0,2,-14),at[2])
        south=point(hub(name),at[1])
        for x,i in ((-9.5,3),(9.5,4)):
            corner=point((x,2,3),at[i],south)
            point((x,2,-14),north,corner)
        point((-4.8,2,2.9),south)
    elif name in ('library','mayoroffice'):
        side=1 if name=='mayoroffice' else -1
        landing=point((side*21,2,5),*at.values())
        point((side*19,2,2.1),landing)
        point(hub(name),landing)
    else:
        point(hub(name),*at.values())
    return nodes,pairs


def floor(root,idx):
    from mathutils import Vector
    from io_scene_swg import swg_types as swg
    name=ROOMS[idx]
    rel=f'appearance/collision/{BASE}_{name}.flr'
    (root/rel).parent.mkdir(parents=True,exist_ok=True)
    f=swg.FloorFile(str(root/rel))
    verts,edges,thresholds={},{},{}
    for p in PASSAGES:
        if name in p[:2]:
            a,b=portal_vertices(p,True)[:2]
            thresholds[edge((a[0],p[7],a[2]),(b[0],p[7],b[2]))]=len(thresholds)
    for pts in surfaces(name):
        a,b,c=map(Vector,pts)
        normal=(b-a).cross(c-a).normalized()
        if normal.y<0:
            pts.reverse()
            normal.negate()
        assert normal.y>.915
        face=swg.FloorTri()
        face.index=len(f.tris)
        face.normal=-normal
        f.tris.append(face)
        for i,p in enumerate(pts):
            if p not in verts:
                verts[p]=len(f.verts)
                f.verts.append(Vector(p))
            setattr(face,'corner'+str(i+1),verts[p])
            edges.setdefault(edge(p,pts[(i+1)%3]),[]).append((face,str(i+1)))
    for line,pair in edges.items():
        if len(pair)==2:
            for (a,k),(b,_) in (pair,pair[::-1]):
                setattr(a,'nindex'+k,b.index)
                setattr(a,'edgeType'+k,swg.FloorEdgeType.Crossable)
        else:
            (a,k),=pair
            if line in thresholds:
                setattr(a,'portalId'+k,thresholds.pop(line))
                setattr(a,'edgeType'+k,swg.FloorEdgeType.Crossable)
            elif not idx and all(y==0 for x,y,z in line):
                setattr(a,'edgeType'+k,swg.FloorEdgeType.Crossable)
    assert not thresholds,(name,thresholds)
    f.pathGraph=graph(*routes(name))
    f.write()
    loaded=swg.FloorFile(str(root/rel))
    assert loaded.load() and len(loaded.tris)==len(f.tris)
    assert len(loaded.pathGraph.nodes)==len(f.pathGraph.nodes)
    return rel


def lights(name):
    from io_scene_swg import swg_types as swg
    def at(x,y,z):
        return [1,0,0,x,0,1,0,y,0,0,1,z]
    def point(x,y,z,blue=False):
        return swg.Light(2,.52 if blue else .50,
                         (.31,.68,1.) if blue else (1.,.77,.52),
                         (.75,.88,1.) if blue else (1.,.86,.72),at(x,y,z),1,.11,.052)
    if name=='r0':
        return [point(x,5,18.65) for x in (-3.6,3.6)]
    out=[swg.Light(0,.60,(1.,.96,.91),(.36,.33,.35),at(0,0,0),1,0,0),
         swg.Light(1,.53,(1.,.91,.80),(.6,.55,.47),[1,0,0,0,0,0,-1,0,0,1,0,0],1,0,0)]
    l,r,h,f,y,Y=PLAN[name]
    x,z=(h+l)/2,(r+f)/2
    if name=='grandhall':
        out+=[point(a,6,b) for a in (-7,7) for b in (-12,2)]
        out.append(point(0,4.35,-5,True))
    elif name in STAIRS:
        out+=[point(x,y,z,cyan) for y,z,cyan in ((5,4,False),(8,-5,True),(11.8,-17,False))]
    elif name=='overlook':
        out+=[point(a,12,z,a==0) for a in (-18,-9,0,9,18)]
    else:
        out.append(point(x,y+4,z))
        if name in ('hall1','senate','gallery'):
            out.append(point(x,y+3,z+2,True))
        if f-r>20:
            out.extend([point(x,y+4,a) for a in (r+4,f-4)])
    return out


def build(root):
    from io_scene_swg import swg_types as swg
    rel='appearance/'+BASE+'.pob'
    (root/rel).parent.mkdir(parents=True,exist_ok=True)
    pob=swg.PobFile(str(root/rel))
    ports=[*PASSAGES,LOOKOUT,*windows()]
    for i,p in enumerate(ports):
        corners=portal_vertices(p,i<len(PASSAGES))
        pob.portals.append(swg.Portal(corners,[(0,1,2),(0,2,3)]))
    for idx,name in enumerate(ROOMS):
        connections=[]
        for i,p in enumerate(ports):
            if name not in p[:2]:
                continue
            first=name==p[0]
            dest=ROOMS.index(p[1] if first else p[0])
            # Local front is +Z. Rotate both lateral axes together to face the
            # travelling player, keeping the two matched leaves symmetric.
            hardpoint=[-1,0,0,0, 0,1,0,2, 0,0,-1,17.75]
            connections.append(swg.PortalData(i,first,i<len(PASSAGES),dest,
                                              DOOR if not i else None,hardpoint if not i else None))
        art=f'appearance/mesh/{BASE}_{name}.msh' if idx else f'appearance/lod/{BASE}_entry.lod'
        pob.cells.append(swg.Cell(name,True,connections,art,floor(root,idx),collision(idx),lights(name)))
    pob.pathGraph=building_graph()
    pob.write(str(root/rel))
    loaded=swg.PobFile(str(root/rel))
    loaded.load()
    assert [c.name for c in loaded.cells]==list(ROOMS)
    assert len(loaded.portals)==len(ports)
    return loaded


if __name__=='__main__':
    import bpy
    sys.dont_write_bytecode=True
    sys.path[:0]=bpy.utils.script_paths(subdir='addons')
    assert __debug__ and CLIENT.resolve()==CLIENT and SERVER.resolve()==SERVER
    check=build(CLIENT)
    data={}
    for key in ['appearance/'+BASE+'.pob']+[c.floor_file for c in check.cells]:
        b=(CLIENT/key).read_bytes()
        data[key]=sha256(b).hexdigest()
        path=SERVER/key
        assert SERVER in path.resolve().parents
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b)
        assert path.read_bytes()==b
    assert len(data)==17
    for root in (CLIENT,SERVER):
        assert {f.relative_to(root).as_posix() for f in root.rglob('*') if f.is_file()}==set(data)
    report=dict(portalCRC=check.crc,assets=data,cells=list(ROOMS),terminals=TERMINALS,
                links=len(PASSAGES),windows=len(windows()),lookout=1)
    (HERE/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Exported',len(data),'matched assets. PRTO CRC',check.crc)
