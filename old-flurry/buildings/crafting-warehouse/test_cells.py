"""Round-trip checks on the native POB, triangle adjacency and movement routes.

These are offline geometry checks. Door authorization, movement with a live
avatar, camera clipping and lighting still need to be tested in the client.
"""
from math import ceil, dist
from pathlib import Path

from mathutils import Vector
from io_scene_swg import extents, swg_types as swg


def check_links(links, expected):
    remaining = set(links)
    groups = []
    while remaining:
        group = set()
        todo = [remaining.pop()]
        while todo:
            a = todo.pop()
            if a in group:
                continue
            group.add(a)
            for b in links[a]:
                assert a in links[b], (a, b)
                todo.append(b)
        remaining -= group
        groups.append(group)
    assert len(groups) == expected, ("Disconnected route", groups)
    return groups


def check_graph(graph, groups):
    links = {n.index: set() for n in graph.nodes}
    assert [e.indexA for e in graph.edges] == sorted(e.indexA for e in graph.edges)
    for edge in graph.edges:
        links[edge.indexA].add(edge.indexB)
    assert all(links.values())
    check_links(links, groups)


def floor_edges(floor, inside):
    doors = {}
    links = {t.index: set() for t in floor.tris}
    for tri in floor.tris:
        face = [Vector(floor.verts[i]) for i in (tri.corner1, tri.corner2, tri.corner3)]
        normal = (face[1] - face[0]).cross(face[2] - face[0]).normalized()
        assert normal.y > (.992 if inside else .87) and normal.dot(Vector(tri.normal)) < -.99999
        assert not tri.fallthrough
        for k in range(3):
            edge = (face[k], face[(k+1) % 3])
            attrs = [getattr(tri, name + str(k+1)) for name in ("nindex", "portalId", "edgeType")]
            adjacent, portal, kind = attrs
            if adjacent >= 0:
                links[tri.index].add(adjacent)
                assert kind == 1 and portal == -1
            elif portal >= 0:
                assert kind == 1 and portal in (0, 1) and portal not in doors
                doors[portal] = edge
            else:
                assert kind == (0 if inside or min(p.z for p in edge) >= -10.001 else 1)
    assert sorted(doors) == [0, 1]
    check_links(links, 1)
    check_graph(floor.pathGraph, 1)
    assert [n.key for n in floor.pathGraph.nodes if n.type == 0] == [0, 1]
    return doors


def floor_heights(floor, x, d):
    # Keep every level. The office and its return ramp overlap the lower deck.
    heights = set()
    for tri in floor.tris:
        a, b, c = [floor.verts[i] for i in (tri.corner1, tri.corner2, tri.corner3)]
        denom = (b[2]-c[2])*(a[0]-c[0]) + (c[0]-b[0])*(a[2]-c[2])
        alpha = ((b[2]-c[2])*(x-c[0]) + (c[0]-b[0])*(d-c[2])) / denom
        beta = ((c[2]-a[2])*(x-c[0]) + (a[0]-c[0])*(d-c[2])) / denom
        gamma = 1 - alpha - beta
        if min(alpha, beta, gamma) >= -1e-5:
            heights.add(round(alpha*a[1] + beta*b[1] + gamma*c[1], 4))
    return heights


def check_routes(floor, cell):
    boxes = []
    for shape in cell.collision.extent.extents:
        if isinstance(shape, extents.BoxExtents):
            # BOX stores maximum before minimum. The add-on's legacy reader
            # exposes them in file order under the opposite field names.
            hi, lo = shape.min, shape.max
            assert hi.x > lo.x and hi.y > lo.y and hi.z > lo.z
            boxes.append((lo, hi))
    count = 0
    graph = floor.pathGraph
    for edge in graph.edges:
        if edge.indexA > edge.indexB:
            continue
        a, b = (graph.nodes[i].position for i in (edge.indexA, edge.indexB))
        samples = ceil(dist(a, b) / .2)
        for j in range(samples + 1):
            x, y, d = (av + (bv - av)*j/samples for av, bv in zip(a, b))
            heights = floor_heights(floor, x, d)
            assert any(abs(h - y) < .0002 for h in heights), ("Missing walk surface", x, y, d, heights)
            for lo, hi in boxes:
                if hi.y <= y or lo.y >= y + 2.10:
                    continue
                dx = max(0, x - hi.x, lo.x - x)
                dz = max(0, d - hi.z, lo.z - d)
                assert dx*dx + dz*dz >= .35**2, ("Route blocked", x, y, d, str(lo), str(hi))
            count += 1
    return count


def verify(client: Path):
    pob = swg.PobFile(str(client / "appearance/of_warehouse.pob"))
    assert pob.load() is not False and not pob.ship
    assert [c.name for c in pob.cells] == ["r0", "warehouse"]
    assert len(pob.portals) == 3
    check_graph(pob.pathGraph, 1)
    thresholds, floors, counts = [], [], []
    for i, cell in enumerate(pob.cells):
        assert cell.appearance_file == "appearance/lod/of_warehouse_" + ("interior" if i else "exterior") + ".lod"
        assert [p.id for p in cell.portals] == [0, 1, 2]
        assert [p.passable for p in cell.portals] == [True, True, False]
        assert [p.doorstyle for p in cell.portals] == ["door_of_warehouse_freight", "door_nboo_emp_s02_x2", None]
        assert all(p.clockwise == (i == 0) and p.connecting_cell == 1-i for p in cell.portals)
        assert cell.portals[2].doorhardpoint is None
        assert [light.lightType for light in cell.lights] == ([0, 1]+[2]*16 if i else [2]*4)
        floor = swg.FloorFile(str(client / cell.floor_file))
        assert floor.load()
        thresholds.append(floor_edges(floor, i))
        counts.append(check_routes(floor, cell))
        floors.append(floor)
    directed = 0
    for k, (x, width, height) in enumerate([(-3.75, 12, 6), (13, 3.6, 3.3)]):
        portal = pob.portals[k]
        assert thresholds[0][k] == thresholds[1][k][::-1]
        for p, offset in zip(sorted(thresholds[0][k], key=lambda v: v.x), (-width/2, width/2)):
            assert dist(p, (x + offset, .52, -9.60)) < 1e-5
        for point in portal.verts:
            assert abs(abs(point.x-x)-width/2) < 1e-5 and abs(point.z + 9.6) < 1e-5
            assert min(abs(point.y - .41), abs(point.y - .52 - height)) < 1e-5
        for i, cell in enumerate(pob.cells):
            link = cell.portals[k]
            # PobFile.load mirrors the hardpoint's X, not the raw VERTs.
            assert dist(link.doorhardpoint[3::4], (-x, .52, -9.60)) < 1e-5
            margin = 5.50 if k == 0 else .70
            for delta in (-margin, 0, margin):
                for foot in (.455, .52, .62):
                    start = (x + delta, foot, -9.60 + (.23 if i else -.23))
                    end = (x + delta, foot, -9.60 + (-.23 if i else .23))
                    assert floor_heights(floors[i], start[0], start[2]) == {.52}
                    assert floor_heights(floors[1-i], end[0], end[2]) == {.52}
                    if not link.clockwise:
                        start, end = end, start
                    # Backface-culling intersection in the owner's travel direction.
                    assert any(hit(portal.verts, tri, start, end) for tri in portal.tris)
                    assert not any(hit(portal.verts, tri, end, start) for tri in portal.tris)
                    directed += 1
    assert dist(pob.portals[2].verts[0], (8.7675, 5.081, -9.81)) < 1e-5
    assert dist(pob.portals[2].verts[2], (16.89, 6.869, -9.81)) < 1e-5
    assert floor_heights(floors[1], 11, -5) == {.52, 4.72}
    assert floor_heights(floors[1], 11.9, 5.55) == {1.57}
    assert floor_heights(floors[1], 15.5, 5.55) == {.52, 3.67}
    assert floor_heights(floors[1], 13.7, 15.8) == {2.62}
    assert not floor_heights(floors[1], 13.7, 4)
    # The west support occupies the lower deck up to the office slab.
    assert floor_heights(floors[1], 8.17, -3.35) == {4.72}
    assert floor_heights(floors[0], 5, -13) == {-.16}
    assert floor_heights(floors[0], 0, -17) == {-1.4}
    for x in (-18.75,18.75):
        assert floor_heights(floors[0], x, -17) == {-8.25}
    return {"cells": [c.name for c in pob.cells], "passable_portals": 2, "visibility_only_portals": 1,
            "lights_per_cell": [len(c.lights) for c in pob.cells], "directed_crossings": directed,
            "walk_samples_per_cell": counts, "triangles_per_floor": [len(f.tris) for f in floors],
            "office_run_lengths_m": [17.5, 17.5], "office_grade_percent": 12,
            "office_levels_m": [.52, 2.62, 4.72], "apron_components": 1}


def hit(points, tri, start, end):
    from mathutils.geometry import intersect_ray_tri
    a, b, c = (points[i] for i in (tri.p1, tri.p2, tri.p3))
    direction = Vector(end) - Vector(start)
    return ((b - a).cross(c - a).dot(direction) < 0 and
            intersect_ray_tri(a, b, c, direction, Vector(start), True) is not None)
