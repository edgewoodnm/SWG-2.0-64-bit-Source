"""Portal layout, walk meshes, path graphs, collision and lights, in SWG X/up/depth metres."""
from mathutils import Vector
from io_scene_swg import swg_types as swg, extents

BASE = 'of_republic_residence'
ROOMS = ('r0', 'salon', 'holonet', 'workshop', 'bedroom', 'bath')
STEMS = [BASE + '_' + cell for cell in ('exterior', *ROOMS[1:])]
DECK = .52
SILL = -5.82
DOOR = 'door_nboo_emp_s02_x2'
TOE = -19.5
LOW = -3.0
BASEMENT = -9.
ENTRY = (0., DECK, SILL)
WINGS = {2:(-1,1), 3:(-1,-1), 4:(1,1), 5:(1,-1)}
CENTERS = [(0., DECK, -6.58), (0., DECK, 0.)] + [(x*10.8, DECK, z*2.8) for x,z in WINGS.values()]

# (first cell, second cell, center of sill, horizontal normal toward first cell, width, top).
# Order is significant. Walkable ports precede all visibility ports.
PASSAGES = [(0, 1, ENTRY, (0, -1), 3.6, 3.82)] + [
    (1, room, (s*8., DECK, z*2.8), (-s, 0), 2.4, 3.32)
    for room, (s, z) in WINGS.items()]
PORTS = list(PASSAGES)
for s in [-1,1]:
    front, rear = (3,2) if s < 0 else (5,4)
    PORTS += [
        (0, front, (10.35*s,1.354,-5.795), (0,-1), 3.232,3.276),
        (0, 1, (5.82*s,1.354,-5.795), (0,-1), 3.072,3.276),
        (0, rear, (10.4*s,1.384,5.835), (0,1), 2.832,3.316),
        (0, front, (s*13.815+.02,1.834 if s<0 else 2.694,-2.36), (s,0), 2.952,3.326),
        (0, rear, (s*13.815+.02,1.394,2.36), (s,0), 2.952,3.326)]
PORTS.append((0, 1, (0.,1.334,5.835), (0,1), 13.032,3.606))


def portal(i):
    _, _, (x,y,z), (nx,nz), width, top = PORTS[i]
    w = width/2
    if i < len(PASSAGES):
        poly = [(-w,y-.11),(w,y-.11),(w,top),(-w,top)]
    else:
        # Measurements come from the eleven individual bevelled GLB panes.
        k = .19
        poly = [(-w+k,y),(w-k,y),(w,y+k),(w,top-k),
                (w-k,top),(-w+k,top),(-w,top-k),(-w,y+k)]
    return swg.Portal([(x+u*nz,h,z-u*nx) for u,h in poly],
                      [(0,j,j+1) for j in range(1,len(poly)-1)])


def graph(nodes, pairs):
    g = swg.PathGraph()
    for kind, key, p in nodes:
        n = swg.PathGraphNode()
        n.index, n.type, n.key = len(g.nodes), kind, key
        n.position, n.radius = p, .4 if kind == 1 else 0.
        g.nodes.append(n)
    for a,b in sorted(pairs + [(b,a) for a,b in pairs]):
        e = swg.PathGraphEdge()
        e.indexA, e.indexB = a,b
        g.edges.append(e)
    return g


def building_graph():
    nodes = [(5 if i else 3, i, p[2]) for i,p in enumerate(PASSAGES)]
    pairs = [(i,c+len(nodes)) for i,p in enumerate(PASSAGES) for c in p[:2]]
    return graph(nodes + [(4,i,point) for i,point in enumerate(CENTERS)], pairs)


def walk_graph(idx, ids):
    nodes = [(0,i,PASSAGES[i][2]) for i in ids]
    edges = []
    def join(point, *peers):
        k = len(nodes)
        nodes.append((1,-1,point))
        edges.extend((k,p) for p in peers)
        return k
    if idx == 0:
        last = 0
        for z,y in ((-6.5,DECK),(-7.,DECK),(-10.,0.),(-11.,0.),(-12.,0.),(TOE+.3,LOW*7.2/7.5)):
            last = join((0.,y,z),last)
    elif idx == 1:
        # Turn into the side openings in their own lanes, clear of the jambs.
        c = join(CENTERS[1],0)
        for k,i in enumerate(ids[1:],1):
            x,y,z = PASSAGES[i][2]
            join((x*.75,y,z),k,c)
        join((3.29,DECK,-4.35),c)
    else:
        join(CENTERS[idx],0)
    return graph(nodes,edges)


def surfaces(idx):
    def fan(points,center):
        for a,b in zip(points,points[1:]+points[:1]):
            yield [a,b,center]
    def flat(points):
        return [(x,DECK,z) for x,z in points]
    def quad(a,b,c,d):
        return [[a,b,c],[a,c,d]]
    if idx == 0:
        # Fold a broad continuation below level ground at the edge of the apron.
        # Its upper face can meet falling terrain without a vertical step.
        for z,Z,h,H in ((TOE,-12,LOW,0.),(-12,-10,0.,0.),(-10,-7,0.,DECK),(-7,-6,DECK,DECK)):
            for a,b in ((-2.4,-1.8),(-1.8,1.8),(1.8,2.4)):
                yield from quad((a,h,z),(b,h,z),(b,H,Z),(a,H,Z))
        yield from quad(*flat([(-1.8,-6),(1.8,-6),(1.8,SILL),(-1.8,SILL)]))
        for x in (-1,1):
            yield from fan([(x*a,0.,z) for a,z in [(2.4,-12),(6.,-12),(7.,-11),(7.,-6),
                                                     (2.4,-6),(2.4,-10)]], (x*5.,0.,-9.))
    elif idx == 1:
        depths = (-5.6,-4.,-1.6,1.6,4.,5.6)
        points = [(-1.8,-5.6),(1.8,-5.6)] + [(7.9,z) for z in depths] + [(-7.9,z) for z in depths[::-1]]
        yield from fan(flat(points), CENTERS[1])
        yield from quad(*flat([(-1.8,-5.6),(1.8,-5.6),(1.8,SILL),(-1.8,SILL)]))
        for s,t in WINGS.values():
            yield from quad(*flat([(s*7.9,t*1.6),(s*8,t*1.6),(s*8,t*4),(s*7.9,t*4)]))
    else:
        s,t = WINGS[idx]
        points = [(8.1,.1),(13.6,.1),(13.6,4.43),(12.43,5.6),(8.1,5.6),(8.1,4.),(8.1,1.6)]
        yield from fan(flat([(s*x,t*z) for x,z in points]), CENTERS[idx])
        yield from quad(*flat([(s*8.1,t*1.6),(s*8,t*1.6),(s*8,t*4),(s*8.1,t*4)]))


def edge(a,b):
    return tuple(sorted(tuple(round(v,4) for v in point) for point in (a,b)))


def floor(root, idx, ids):
    rel = 'appearance/collision/' + STEMS[idx] + '.flr'
    (root / rel).parent.mkdir(parents=True,exist_ok=True)
    f = swg.FloorFile(str(root / rel))
    vertices, edges, thresholds = {}, {}, {}
    for k,i in enumerate(ids):
        a,b = portal(i).verts[:2]
        thresholds[edge((a[0],DECK,a[2]),(b[0],DECK,b[2]))] = k
    for points in surfaces(idx):
        a,b,c = map(Vector,points)
        n = (b-a).cross(c-a).normalized()
        if n.y < 0:
            points.reverse()
            n.negate()
        assert n.y > .92
        tri = swg.FloorTri()
        tri.index = len(f.tris)
        tri.normal = -n  # FLOR 0006 stores negated normals.
        f.tris.append(tri)
        for i,p in enumerate(points):
            if p not in vertices:
                vertices[p] = len(f.verts)
                f.verts.append(Vector(p))
            setattr(tri,'corner'+str(i+1),vertices[p])
            edges.setdefault(edge(p,points[(i+1)%3]),[]).append((tri,str(i+1)))
    for e,owners in edges.items():
        if len(owners)==2:
            for (t,k),(other,_) in (owners,owners[::-1]):
                setattr(t,'nindex'+k,other.index)
                setattr(t,'edgeType'+k,swg.FloorEdgeType.Crossable)
        else:
            (t,k), = owners
            if e in thresholds:
                # Local portal index on the FLR triangle. Path graph nodes use the global ID.
                setattr(t,'portalId'+k,thresholds.pop(e))
                setattr(t,'edgeType'+k,swg.FloorEdgeType.Crossable)
            elif not idx and (min(p[2] for p in e)<-10 or max(abs(p[0]) for p in e)>6.99):
                setattr(t,'edgeType'+k,swg.FloorEdgeType.Crossable)
    assert not thresholds
    f.pathGraph = walk_graph(idx,ids)
    f.write()
    return rel


def collision(idx):
    shape = extents.ComponentExtent()
    shape.extent = extents.CompositeExtent()
    parts = shape.extent.extents
    def box(x,X,z,Z,y=.36,Y=4.32):
        assert X>x and Z>z and Y>y
        parts.append(extents.BoxExtents((x,y,z),(X,Y,Z)))
    if idx in (0,1):
        side = 12.65 if not idx else 8.1
        for x,X in ((-side,-1.8),(1.8,side)):
            box(x,X,-6.04,-5.60)
        box(-1.8,1.8,-6.,-5.60,3.82)
        box(-side,side,5.60,6.04)
    if idx==0:
        box(-14.,14.,-6.,6.,4.32,4.92)
        box(-9.4,9.4,-4.6,4.6,4.9,6.10)
        box(-3.8,3.8,-3.8,3.8,6.10,6.80)
        box(-13.6,13.6,-5.99,5.99,BASEMENT,.28)
        for s in (-1,1):
            box(*sorted([s*13.60,s*14.13]),-4.61,4.61,BASEMENT)
            box(*sorted([s*2.41,s*2.86]),-10,-6.,-.3,.93)
            box(*sorted([s*1.80,s*2.54]),-6.35,-6.,.4,3.86)
        # Keep the solid below the ramp deck and the threshold. Walkable heights
        # come from the FLR, not a set of vertical collision steps.
        box(-6.92,6.92,-11.97,-6.,BASEMENT,-.18)
        for k in range(3):
            box(-2.4,2.4,-10+k,-9+k,BASEMENT,DECK*k/3-.14)
        box(-2.4,2.4,-7,-5.82,BASEMENT,.36)
    if idx:
        if idx==1:
            box(-8.,8.,-5.6,5.6,4.32,4.50)
        for s in (-1,1) if idx==1 else (WINGS[idx][0],):
            x,X = sorted([s*7.90,s*8.10])
            for t in (-1,1) if idx==1 else (WINGS[idx][1],):
                for a,b in ((0.,1.6),(4.,5.60)):
                    box(x,X,*sorted([a*t,b*t]))
                box(x,X,*sorted([1.6*t,4.*t]),3.32)
        if idx in WINGS:
            s,t = WINGS[idx]
            x,X = sorted([s*8,s*13.6])
            box(x,X,*sorted([0.,t*5.60]),4.32,4.50)
            box(x,X,-.10,.10)
            box(x,X,*sorted([5.60*t,6.02*t]))
            box(*sorted([s*13.6,s*14.]),*sorted([0.,t*5.6]))
    for s,t in (WINGS.values() if not idx else [WINGS[idx]] if idx in WINGS else []):
        # Stair-step a diagonal clip with overlapping boxes inside its wall.
        for k in range(7):
            a=12.43 + k*.18
            b=5.60 - k*.18
            box(*sorted([s*a,s*(a+.59)]),*sorted([t*b,t*(b+.41)]))
    return shape


def transform(x,y,z):
    return [1,0,0,x,0,1,0,y,0,0,1,z]


def lights(idx):
    def point(x,z,h=3.85,strength=.41):
        return swg.Light(2,strength,(1.,.77,.52),(1.,.86,.72),transform(x,h,z),1,.18,.12)
    if idx==0:
        return [point(x,-6.56,2.36,.55) for x in (-2.2,2.2)]
    result = [swg.Light(0,.60,(1.,.96,.91),(.36,.33,.35),transform(0,0,0),1,0,0),
              swg.Light(1,.53,(1.,.91,.80),(.6,.55,.47),[1,0,0,0,0,0,-1,0,0,1,0,0],1,0,0)]
    if idx==1:
        result += [point(x,z) for x in (-5.,5.) for z in (-3.7,3.7)]
        result.append(swg.Light(2,.4,(.42,.7,1.),(.8,.9,1.),transform(0,4.,0),1,.14,.07))
    else:
        x,_,z=CENTERS[idx]
        result.append(point(x,z))
    return result


def build(root):
    target=root/('appearance/'+BASE+'.pob')
    pob=swg.PobFile(str(target))
    pob.portals=[portal(i) for i in range(len(PORTS))]
    for idx,name in enumerate(ROOMS):
        links=[]
        for i,p in enumerate(PORTS):
            if idx not in p[:2]:
                continue
            links.append(swg.PortalData(i,idx==p[0],i<len(PASSAGES),p[1] if idx==p[0] else p[0],
                                       DOOR if not i else None,transform(*ENTRY) if not i else None))
        rel=f'appearance/lod/{STEMS[idx]}.lod'
        path=floor(root,idx,[p.id for p in links if p.passable])
        pob.cells.append(swg.Cell(name,True,links,rel,path,collision(idx),lights(idx)))
    pob.pathGraph=building_graph()
    pob.write(str(target))
    check=swg.PobFile(str(target))
    check.load()
    assert [c.name for c in check.cells]==list(ROOMS)
    print('PRTO CRC',check.crc)
    return pob, check
