"""Build the two SWG cells, step-free floor meshes and entry/roof portals in Blender."""
import json
import math
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt, tessellate_polygon
from io_scene_swg import export_flr, extents, support, swg_types
from art.cantina_foundation import approach_height, porch_outline


LAYOUT = json.loads((Path(__file__).resolve().parent/"art/layout.json").read_text())
DOOR_Y = LAYOUT["threshold_y"]
HALF_DOOR = LAYOUT["door_half_width"]
DOOR_TOP = LAYOUT["door_clear_height"]
DOOR_STYLE = "door_nboo_emp_s02_x2"
RISE = LAYOUT["porch"]["rise"]
PFX = "of_city_cantina"


def arc(cx, cy, rx, ry, start, stop, segments):
    return [(cx + rx * math.cos(start + (stop-start) * i / segments),
             cy + ry * math.sin(start + (stop-start) * i / segments)) for i in range(segments+1)]


def hall_outline():
    outline = list(map(tuple,LAYOUT["walkable_outline"]))
    assert outline[0] == (HALF_DOOR, DOOR_Y) and outline[-1] == (-HALF_DOOR, DOOR_Y)
    return outline


def bar_outline():
    start, end = map(math.radians, (LAYOUT["bar_start_deg"],LAYOUT["bar_end_deg"]))
    r, s = LAYOUT["bar_outer_radius"], LAYOUT["bar_inner_radius"]
    outside = arc(*LAYOUT["bar_center_xy"],r,r,start,end,LAYOUT["bar_segments"])
    inside = arc(*LAYOUT["bar_center_xy"],s,s,start,end,LAYOUT["bar_segments"])
    return outside + list(reversed(inside))


def hall_waypoints():
    return [(0,-8),(0,-4),(-6,0),(6,0),(-6,6),(6,6),(0,8),
            (0,5.3),(0,3.25),(-2,1),(2,1),(0,-1)]


def verify_bartender_floor(floor):
    # Query the actual FLR triangles. The add-on's general lookup falls back
    # to the nearest triangle even when a point is inside a furniture cutout.
    def walkable(x,y):
        for tri in floor.tris:
            points=[floor.verts[i] for i in (tri.corner1,tri.corner2,tri.corner3)]
            coords=[v[axis] for v in points for axis in (0,2)]
            if floor._point_in_tri_xz(-x,y,*coords):
                return True
        return False
    for x in (-.55,0,.55):
        assert not walkable(x,-2.45), "Walkmesh crosses front of the counter"
        for y in (3.0,3.6,4.05,4.5,5.0,5.5,6.0):
            assert walkable(x,y), "Rear bartender entrance missing from floor"
    entrance=min(floor.pathGraph.nodes,key=lambda n:n.position[2])
    bartender=min(floor.pathGraph.nodes,key=lambda n:abs(n.position[2]-3.25)+abs(n.position[0]))
    links={node.index:set() for node in floor.pathGraph.nodes}
    for edge in floor.pathGraph.edges:
        links[edge.indexA].add(edge.indexB)
    reached={entrance.index}
    todo=[entrance.index]
    while todo:
        adjacent=links[todo.pop()]-reached
        reached.update(adjacent)
        todo.extend(adjacent)
    assert bartender.index in reached, "Door waypoint cannot reach rear bartender entrance"


def mesh(name, coords, faces):
    data = bpy.data.meshes.new(name)
    data.from_pydata(coords, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def inside(point, ring):
    x, y = point
    result = False
    for a, b in zip(ring, ring[1:] + ring[:1]):
        if (a[1] > y) != (b[1] > y) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]):
            result = not result
    return result


def native_floor(out, label, rings, door, waypoints):
    vertices, edges = [], []
    for ring in rings:
        first = len(vertices)
        vertices.extend(Vector(p) for p in ring)
        edges.extend((first+i, first+(i+1)%len(ring)) for i in range(len(ring)))
    if label == "r0":
        landing_y = LAYOUT["porch"]["landing_y"]
        crease = [i for i,(_,y) in enumerate(rings[0]) if abs(y-landing_y)<1e-5]
        assert len(crease)==2, (label,crease)
        edges.append(tuple(crease))
    coords, _, triangles, *_ = delaunay_2d_cdt(vertices, edges, [], 0, 1e-5)
    faces = []
    for triangle in triangles:
        points = [coords[k] for k in triangle]
        center = sum(points, Vector((0,0))) / 3
        if inside(center, rings[0]) and not any(inside(center, obstacle) for obstacle in rings[1:]):
            faces.append(triangle if (points[1]-points[0]).cross(points[2]-points[0]) > 0 else triangle[::-1])
    obj = mesh(label, [(p.x,p.y,approach_height(LAYOUT,p.y)) for p in coords], faces)
    counts = Counter(tuple(sorted(edge)) for face in obj.data.polygons for edge in face.edge_keys)
    for edge in obj.data.edges:
        if counts[edge.key] == 1:
            a, b = [coords[k] for k in edge.vertices]
            at_door = all(abs(v.y - DOOR_Y)<1e-4 and abs(v.x) <= HALF_DOOR+.0001 for v in (a,b))
            edge.use_seam = not at_door and (label == "cantina" or all(abs(v.y-DOOR_Y)<.0001 for v in (a,b)))
    for x,y in waypoints:
        point = bpy.data.objects.new("CellWaypoint", None)
        bpy.context.scene.collection.objects.link(point)
        point.parent, point.location, point["radius"] = obj, (x,y,approach_height(LAYOUT,y)), .45
    ref = "appearance/collision/" + PFX + "_" + label + ".flr"
    path = out / ref
    path.parent.mkdir(parents=True,exist_ok=True)
    status, result = export_flr.export_one(str(path), obj, [(door,0)], False)
    assert "FINISHED" in status
    saved = swg_types.FloorFile(str(path))
    assert saved.load() is not False and len(saved.tris) == len(faces)
    entrance = [t for t in saved.tris if 0 in (t.portalId1,t.portalId2,t.portalId3)]
    assert len(entrance) == 1 and all(abs(p[1]-approach_height(LAYOUT,p[2])) < .00001 for p in saved.verts), label
    for t in saved.tris:
        vertices=[saved.verts[k] for k in (t.corner1,t.corner2,t.corner3)]
        y=sum(v[2] for v in vertices)/3
        assert abs(sum(v[1] for v in vertices)/3-approach_height(LAYOUT,y))<1e-4, "Floor crosses grade crease"
    seen, todo = set(), [entrance[0].index]
    while todo:
        i = todo.pop()
        if i in seen:
            continue
        seen.add(i)
        t = saved.tris[i]
        todo.extend(n for n in (t.nindex1,t.nindex2,t.nindex3) if n >= 0)
    assert len(seen)==len(faces) and saved.pathGraph and saved.pathGraph.edges, "Disconnected " + label
    if label=="cantina":
        verify_bartender_floor(saved)
    return ref, len(faces)


def prism(ring, z, top):
    # Polygon may be concave, e.g. the bartender's counter surrounds an open working aisle.
    points = [Vector((x,y,z)) for x,y in ring]
    indices = tessellate_polygon([points])
    count = len(points)
    native = extents.MeshExtent()
    native.verts = [support.convert_vector3((x,y,h)) for h in (z,top) for x,y in ring]
    triangles = [tuple(reversed(t)) for t in indices] + [tuple(i+count for i in t) for t in indices]
    for i in range(count):
        j=(i+1)%count
        triangles += [(i,j,j+count), (i,j+count,i+count)]
    native.triangles = [tuple(reversed(t)) for t in triangles]
    return native


def box(x0, y0, z0, x1, y1, z1):
    return extents.BoxExtents((x0,z0,y0),(x1,z1,y1))


def shell_ceiling(interior):
    roof=extents.MeshExtent()
    for obj in bpy.data.collections["Exterior"].all_objects:
        if not obj.name.startswith(("Canopy | smoked","Canopy | closed")):
            continue
        data=obj.data
        base=len(roof.verts)
        roof.verts.extend(support.convert_vector3(obj.matrix_world@v.co) for v in data.vertices)
        data.calc_loop_triangles()
        for face in data.loop_triangles:
            indices=tuple(base+k for k in face.vertices)
            roof.triangles.append(indices if interior else indices[::-1])
    assert roof.triangles
    return roof


def native_collision(hall, counter, core, interior):
    shapes = []
    lining=next(x for x in bpy.data.collections["Interior"].all_objects if x.name.startswith("Hall | continuous"))
    eave=max((lining.matrix_world @ v.co).z for v in lining.data.vertices)
    # Player movement only resolves simple primitives inside a component. CMSH
    # walls still render/debug normally but are skipped by CollisionResolve.
    # Follow the center of the masonry thickness. Rounded, overlapping posts
    # track angled bays with <5 cm of scallop and do not snag at panel joints.
    bottom = -2.5
    wall_radius = .32
    axis = [Vector((x*1.0175,.70+(y-.70)*1.0175)) for x,y in hall]
    posts = set()
    for i,(a,b) in enumerate(zip(axis,axis[1:])):
        if abs(a.y-b.y)<.00001:
            x0,x1 = sorted((a.x,b.x))
            if i==0:
                x0 = HALF_DOOR
            if i==len(axis)-2:
                x1 = -HALF_DOOR
            shapes.append(box(x0,a.y-wall_radius,bottom,x1,a.y+wall_radius,eave))
            continue
        intervals = math.ceil((b-a).length/(wall_radius*1.05))
        for j in range(intervals+1):
            p = a.lerp(b,j/intervals)
            posts.add((round(p.x,5),round(p.y,5)))
    shapes.extend(extents.CylinderExtent((x,bottom,y),wall_radius,eave-bottom) for x,y in sorted(posts))
    shapes.append(box(-HALF_DOOR,DOOR_Y-.22,LAYOUT["porch"]["rise"]+DOOR_TOP,HALF_DOOR,DOOR_Y,eave))
    shapes.append(shell_ceiling(interior))
    if interior:
        shapes.extend((prism(counter, RISE, RISE+1.23), prism(core, RISE, RISE+3.77)))
    comp = extents.ComponentExtent()
    comp.extent = extents.CompositeExtent()
    comp.extent.extents = shapes
    return comp


def point_light(x,y,z,color,radius):
    transform = [1,0,0,x,0,1,0,z,0,0,1,y]
    return swg_types.Light(2,1,color,color,transform,1,1/radius,4/(radius*radius))


def create_cells(out, glass_polygons):
    hall, bar = hall_outline(), bar_outline()
    r = LAYOUT["bar_core_radius"]
    core = arc(*LAYOUT["bar_center_xy"],r,r,0,math.tau,16)[:-1]
    # The center section of the porch shares precisely two vertices with the interior threshold.
    porch = porch_outline(LAYOUT)
    opening = [(-HALF_DOOR,DOOR_Y,RISE),(HALF_DOOR,DOOR_Y,RISE),
               (HALF_DOOR,DOOR_Y,DOOR_TOP+RISE),(-HALF_DOOR,DOOR_Y,DOOR_TOP+RISE)]
    door = mesh("Entry",opening,[(0,1,2,3)])
    floors = [native_floor(out,"r0",[porch],door,[(0,-17),(0,-12)]),
              native_floor(out,"cantina",[hall,bar,core],door,hall_waypoints())]
    solids = [native_collision(hall,bar,core,i==1) for i in range(2)]
    path = out / ("appearance/"+PFX+".pob")
    pob = swg_types.PobFile(str(path))
    # The Windows client tests the footprint at foot height to attach the floor
    # on the far side. Stock ply_tato_cantina_s01 extends portal 0 about 0.109 m
    # below its two FLRs. Give the detector the same overlap while the walkable
    # sill, door leaves, and hardpoint stay level with the landing.
    entry_portal = [(x, y, z - .11 if z == RISE else z) for x,y,z in opening]
    for polygon in [entry_portal]+glass_polygons:
        points = [Vector(v) for v in polygon]
        triangles = [tuple(reversed(t)) for t in tessellate_polygon([points])]
        assert len(triangles) == len(points)-2
        pob.portals.append(swg_types.Portal([support.convert_vector3(v) for v in points],triangles))
    for i,(cell,label) in enumerate([("r0","exterior"),("cantina","interior")]):
        # Both cells see the same door transform. The stock style mirrors the second
        # leaf and moves the two halves in opposite directions along local X.
        threshold = [1,0,0,0, 0,1,0,LAYOUT["porch"]["rise"], 0,0,1,DOOR_Y]
        links=[swg_types.PortalData(0,i==0,True,1-i,DOOR_STYLE,threshold)]
        links.extend(swg_types.PortalData(k,i==0,False,1-i,None,None) for k in range(1,len(pob.portals)))
        light = [point_light(0,-11.35,3.1,(1,.47,.19),6)]
        if i:
            neutral = [1,0,0,0,0,1,0,0,0,0,1,0]
            down = [1,0,0,0,0,0,-1,0,0,1,0,0]
            light = [swg_types.Light(0,.58,(1,.90,.78),(.4,.38,.35),neutral,1,0,0),
                     swg_types.Light(1,.65,(1,.88,.77),(.65,.6,.45),down,1,0,0)]
            light.extend(point_light(*lamp["position"],lamp["color"],lamp["range"]) for lamp in LAYOUT["lights"])
            tx, ty, _ = LAYOUT["terminal_position"]
            light.append(point_light(tx-.65,ty,2.75,(.65,.83,1),5))
        pob.cells.append(swg_types.Cell(cell,True,links,f"appearance/lod/{PFX}_{label}.lod",floors[i][0],solids[i],light))
    pob.pathGraph = swg_types.PathGraph()
    for kind,key,point in [(3,0,(0,DOOR_Y,0)),(4,0,(0,-12,0)),(4,1,(0,-8,0))]:
        node=swg_types.PathGraphNode()
        node.index,node.type,node.key,node.radius=len(pob.pathGraph.nodes),kind,key,0
        node.position=support.convert_vector3((point[0],point[1],approach_height(LAYOUT,point[1])))
        pob.pathGraph.nodes.append(node)
    for a,b in [(0,1),(1,0),(0,2),(2,0)]:
        edge=swg_types.PathGraphEdge()
        edge.indexA,edge.indexB=a,b
        pob.pathGraph.edges.append(edge)
    pob.write(str(path))
    reread=swg_types.PobFile(str(path))
    assert reread.load() is not False and [c.name for c in reread.cells]==["r0","cantina"]
    assert len(reread.portals)==len(glass_polygons)+1
    for i,cell in enumerate(reread.cells):
        assert cell.floor_file==floors[i][0] and [p.passable for p in cell.portals]==[True]+[False]*len(glass_polygons)
        entry = cell.portals[0]
        assert entry.id == 0 and entry.doorstyle == DOOR_STYLE
        assert all(abs(a-b)<.0001 for a,b in zip(entry.doorhardpoint,threshold))
        assert all(p.doorstyle is None and p.doorhardpoint is None for p in cell.portals[1:])
        assert all(p.connecting_cell==1-i for p in cell.portals) and cell.collision
        assert [x.lightType for x in cell.lights] == ([2] if i == 0 else [0,1]+[2]*(1+len(LAYOUT["lights"])))
        for expected,decoded in zip(pob.cells[i].lights, cell.lights):
            # The add-on mirrors X when reading a SWG light into Blender.
            for j in (3,7,11):
                assert abs(decoded.transform[j] - (-1 if j==3 else 1)*expected.transform[j]) < .0001
    chord_scale = math.cos(math.radians((LAYOUT["bar_end_deg"]-LAYOUT["bar_start_deg"])/LAYOUT["bar_segments"]/2))
    report={"cells":["r0","cantina"],"door_width_m":2*HALF_DOOR,"entry_height_m":DOOR_TOP,
            "entry_door":{"style":DOOR_STYLE,"portal":0,"position_x_y_z":threshold[3::4]},
            "floor_height_m":RISE,"bartender_clearance_m":LAYOUT["bar_inner_radius"]*chord_scale-r,
            "entry_grade":LAYOUT["porch"],
            "lighting":{"exterior":["entry point"],"cantina":["ambient","parallel",*[x["name"] for x in LAYOUT["lights"]],"terminal point"]},
            "passable_portals":1,"visibility_only_portals":len(glass_polygons),
            "connected_floor_triangles":dict(zip(("r0","cantina"),[x[1] for x in floors]))}
    return solids,report
