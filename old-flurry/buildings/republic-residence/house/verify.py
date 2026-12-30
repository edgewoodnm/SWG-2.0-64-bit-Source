"""Offline readback checks on the emitted POB, per-cell FLRs and all 24 native meshes."""
from math import ceil, dist
from pathlib import Path
import os
import sys

if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.path[:0]=[str(Path(__file__).resolve().parent),
                  str(Path(os.environ['APPDATA'])/'Blender Foundation/Blender/3.6/scripts/addons')]
from mathutils import Vector
from mathutils.geometry import intersect_ray_tri
from io_scene_swg import swg_types as swg, extents
import cells as c


def connected(edges):
    seen=set()
    todo=[0]
    while todo:
        a=todo.pop()
        if a in seen:
            continue
        seen.add(a)
        for b in edges[a]:
            assert a in edges[b]
            todo.append(b)
    assert len(seen)==len(edges)


def graph(obj):
    links={x.index:set() for x in obj.nodes}
    for e in obj.edges:
        links[e.indexA].add(e.indexB)
    connected(links)
    assert [e.indexA for e in obj.edges]==sorted(e.indexA for e in obj.edges)


def floor_check(f,cell):
    graph(f.pathGraph)
    ids=[p.id for p in cell.portals if p.passable]
    assert [n.key for n in f.pathGraph.nodes if n.type==0]==ids
    links={t.index:set() for t in f.tris}
    thresholds={}
    for t in f.tris:
        verts=[Vector(f.verts[v]) for v in (t.corner1,t.corner2,t.corner3)]
        n=(verts[1]-verts[0]).cross(verts[2]-verts[0]).normalized()
        assert not t.fallthrough and n.y>.92 and n.dot(Vector(t.normal))<-.9999
        for k in range(3):
            nindex,portal,kind=(getattr(t,key+str(k+1)) for key in ('nindex','portalId','edgeType'))
            if nindex>=0:
                assert kind==1 and portal==-1
                links[t.index].add(nindex)
            elif portal>=0:
                assert kind==1 and portal<len(ids) and ids[portal] not in thresholds
                thresholds[ids[portal]]=(verts[k],verts[(k+1)%3])
            elif cell.name!='r0':
                assert kind==0
    connected(links)
    assert sorted(thresholds)==ids
    return thresholds


def check_surface(f,x,y,z):
    heights=set()
    for t in f.tris:
        a,b,d=(f.verts[u] for u in (t.corner1,t.corner2,t.corner3))
        denom=(b[2]-d[2])*(a[0]-d[0])+(d[0]-b[0])*(a[2]-d[2])
        u=((b[2]-d[2])*(x-d[0])+(d[0]-b[0])*(z-d[2]))/denom
        v=((d[2]-a[2])*(x-d[0])+(a[0]-d[0])*(z-d[2]))/denom
        w=1-u-v
        if min(u,v,w)>=-1.e-5:
            heights.add(round(a[1]*u+b[1]*v+d[1]*w,4))
    assert len(heights)==1 and abs(next(iter(heights))-y)<.0002, (x,y,z,heights)


def clear(cell,x,y,z,pad=.43):
    for box in cell.collision.extent.extents:
        assert isinstance(box,extents.BoxExtents)
        # The add-on decodes the native maximum first.
        lo,hi=box.max,box.min
        assert lo.x<hi.x and lo.y<hi.y and lo.z<hi.z
        if hi.y<=y+.02 or lo.y>=y+2.45:
            continue
        dx=max(lo.x-x,0,x-hi.x)
        dz=max(lo.z-z,0,z-hi.z)
        assert dx*dx+dz*dz>pad*pad, ('blocked',cell.name,(x,y,z),lo,hi)


def route(f,cell):
    n=0
    for e in f.pathGraph.edges:
        if e.indexA>e.indexB:
            continue
        a,b=(Vector(f.pathGraph.nodes[i].position) for i in (e.indexA,e.indexB))
        steps=max(2,ceil((b-a).length/.10))
        for k in range(steps+1):
            xyz=a.lerp(b,k/steps)
            check_surface(f,*xyz)
            clear(cell,*xyz)
            n+=1
    return n


def hit(portal,a,b):
    for t in portal.tris:
        points=[Vector(portal.verts[i]) for i in (t.p1,t.p2,t.p3)]
        n=(points[1]-points[0]).cross(points[2]-points[0])
        if n.dot(b-a)<0 and intersect_ray_tri(*points,b-a,a,True) is not None:
            return True
    return False


def test(root,pob,built,glass):
    graph(pob.pathGraph)
    assert len(pob.cells)==6 and len(pob.portals)==16 and pob.crc==-1210059823
    thresholds,floors,samples=[],[],[]
    for idx,cell in enumerate(pob.cells):
        assert cell.name==c.ROOMS[idx] and cell.can_see_parent
        assert cell.appearance_file==f'appearance/lod/{c.STEMS[idx]}.lod'
        assert len(cell.lights)==(2 if not idx else 7 if idx==1 else 3)
        assert [p.id for p in cell.portals]==[i for i,p in enumerate(c.PORTS) if idx in p[:2]]
        f=swg.FloorFile(str(root/cell.floor_file))
        assert f.load()
        thresholds.append(floor_check(f,cell))
        floors.append(f)
        samples.append(route(f,cell))
    crossings=0
    for i,(a,b,center,(nx,nz),width,top) in enumerate(c.PORTS):
        x,y,z=center
        first,second=[next(p for p in pob.cells[j].portals if p.id==i) for j in (a,b)]
        assert first.clockwise and not second.clockwise
        assert first.connecting_cell==b and second.connecting_cell==a
        for link in (first,second):
            assert link.passable==(i<5)
            if i==0:
                assert link.doorstyle==c.DOOR and dist(link.doorhardpoint[3::4],c.ENTRY)<1.e-4
            else:
                assert link.doorstyle is None and link.doorhardpoint is None
        if i>=5:
            continue
        assert thresholds[a][i]==thresholds[b][i][::-1]
        for off in (-.69,.013,.69):
            for h in (.455,.52,1.91,top-.25):
                point=Vector((x+nz*off,h,z-nx*off))
                normal=Vector((nx,0,nz))
                start=point+normal*.25
                end=point-normal*.25
                assert hit(pob.portals[i],start,end) and not hit(pob.portals[i],end,start)
                for room,pos in ((a,start),(b,end)):
                    check_surface(floors[room],pos.x,c.DECK,pos.z)
                    clear(pob.cells[room],pos.x,c.DECK,pos.z)
                    crossings+=1
    # Functional fixture location on the inner right wall. The in-game asset
    # is a server fixture, not baked into the cell. No dummy terminal remains.
    check_surface(floors[1],3.95,.52,-5.38)
    clear(pob.cells[1],3.95,.52,-5.38,.16)
    clear(pob.cells[1],3.95,.52,-4.35,.58)
    rays=panes=walk=0
    for lod,level in enumerate(built):
        for i,(a,b,center,(nx,nz),width,top) in enumerate(c.PORTS):
            x,y,z=center
            for room,side in ((a,1),(b,-1)):
                tree,labels=level[room][4:]
                # Stay inside the opaque metal bevels and off the pier strips.
                offsets=(-.9,-.4,.4,.9) if i<5 else (-.69,-.22,.22,.69)
                for off in offsets:
                    for frac in (.2,.5,.85):
                        p=(x+nz*off*width*.5+side*nx*.56,y+(top-y)*frac,z-nx*off*width*.5+side*nz*.56)
                        r=tree.ray_cast(p,(-side*nx,0,-side*nz),1.12)
                        if i<5:
                            assert r[0] is None, ('blocked passage',lod,i,room,p,r)
                            rays+=1
                        else:
                            assert r[0] is not None and labels[r[2]]==glass, ('pane',lod,i,room,p,r)
                            panes+=1
        ext=level[0][4]
        for x in (-1.71,-.47,.48,1.71):
            for z in [-19.42+i*.133 for i in range(103)]:
                if z>c.SILL:
                    break
                y=(z+12)*.4 if z< -12 else max(0.,min(.52,(z+10)*.52/3))
                check_surface(floors[0],x,y,z)
                clear(pob.cells[0],x,y,z,.06)
                h=ext.ray_cast((x,y+.05,z),(0,-1,0),.09)
                assert h[0] and abs(h[0].y-y)<.001 and h[1].y>.91,(lod,x,y,z,h)
                walk+=1
        for i in range(1,6):
            tree=level[i][4]
            for x,y,z in [c.CENTERS[i],(3.95,.52,-4.35)] if i==1 else [c.CENTERS[i]]:
                floor=tree.ray_cast((x,y+.15,z),(0,-1,0),.25)
                ceiling=tree.ray_cast((x,y+1.,z),(0,1,0),4.)
                assert floor[0] and abs(floor[0].y-y)<.003 and ceiling[0] and 4.23<ceiling[0].y<4.33
        # Stock housing sign and terminal have clear line of sight.
        assert not ext.ray_cast((-3.35,2.1,-11.),(0,0,1),4.54)[0]
        for x in (3.72,3.95,4.19):
            for y in (1.78,1.94,2.15,2.35):
                assert not level[1][4].ray_cast((x,y,-3.),(0,0,-1),2.40)[0]
        # Stock double slider swept box incl 1.70 m travel and .30 m depth.
        for room in (0,1):
            for x in (-3.699,-2.80,-1.85,-1.72,0.,1.72,1.85,2.8,3.699):
                for y in (.54,1.65,2.44,3.809):
                    pos=(x,y,c.SILL-.151)
                    assert not level[room][4].ray_cast(pos,(0,0,1),.302)[0], ('pocket',lod,room,pos)
    return dict(cells=list(c.ROOMS),passages=5,windows=11,
                door=c.DOOR,door_placement=c.ENTRY,clear_open_width=2.40,
                terminal=(3.95,.52,-5.38),terminal_view_rays=48,
                route_samples=samples,directed_crossings=crossings,aperture_rays=rays,
                window_rays=panes,approach_samples=walk)


def recheck():
    """Re-read both trees from disk. Only the evidence JSON is refreshed."""
    from hashlib import sha256
    import json
    from mathutils.bvhtree import BVHTree
    from export import CLIENT,HERE,CAPS,GLASS
    assets=json.loads((HERE/'manifest.json').read_bytes())['assets']
    for path in (CLIENT,HERE/'server/data/sku.0/sys.shared/compiled/game'):
        for rel,digest in assets.items():
            assert sha256((path/rel).read_bytes()).hexdigest()==digest
    pob=swg.PobFile(str(CLIENT/f'appearance/{c.BASE}.pob'))
    pob.load()
    built=[[] for _ in CAPS]
    for cell in pob.cells:
        path=str(CLIENT/cell.appearance_file)
        lod=swg.LodFile(path)
        assert lod.load(path)
        for i,level in enumerate(built):
            rel=lod.lods[i][2]
            mesh=swg.SWGMesh(str(CLIENT/'appearance'/rel),str(CLIENT))
            assert mesh.load() is not False
            vertices,faces,labels=[],[],[]
            for section in mesh.spss:
                offset=len(vertices)
                vertices.extend(v.pos for v in section.verts)
                for t in section.tris:
                    faces.append(tuple(k+offset for k in (t.p1,t.p2,t.p3)))
                    labels.append(section.shader)
            level.append((rel,None,None,len(faces),BVHTree.FromPolygons(vertices,faces,all_triangles=True),labels))
    result=test(CLIENT,pob,built,GLASS)
    counts=[[m[3] for m in level] for level in built]
    totals=list(map(sum,counts))
    assert all(n<=cap for n,cap in zip(totals,CAPS))
    result.update(triangles=counts,totals=totals,caps=CAPS,crc=pob.crc)
    (HERE/'integrity.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS',result)


if __name__=='__main__':
    recheck()
