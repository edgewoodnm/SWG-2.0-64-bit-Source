"""Native cell, visibility, collision and floor data for the fitted warehouse.

Run inside Blender 3.6 with io_scene_swg on sys.path. All points are in native
SWG (X, height, depth), i.e. fitted GLB (X, Y, -Z). No scene edits are needed.
"""
from math import cos, pi, sin
from pathlib import Path

from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
from io_scene_swg import extents, swg_types as swg
import warehouse_approach as apron


DECK, TURN, OFFICE = .52, 2.62, 4.72
SILL = -9.60
# Native openings, not the widths left between the moving leaves.
DOORS = ((-9.75, 2.25, 6.52, "door_of_warehouse_freight"),
         (11.20, 14.80, 3.82, "door_nboo_emp_s02_x2"))
POSTS = ((8.17, -9.07), (8.17, -3.35), (16.92, -9.05))
ENTRIES = [((left + right) / 2, DECK, SILL) for left, right, _, _ in DOORS]
FLOORS = ["appearance/collision/of_warehouse_" + name + ".flr"
          for name in ("r0", "warehouse")]


def graph(nodes, pairs):
    """Write directed links grouped by origin for PGRF's ECNT/ESTR ranges."""
    result = swg.PathGraph()
    for kind, key, point in nodes:
        node = swg.PathGraphNode()
        node.index, node.type, node.key = len(result.nodes), kind, key
        node.position, node.radius = point, .45 if kind == 1 else 0.
        result.nodes.append(node)
    for a, b in sorted(pairs + [(b, a) for a, b in pairs]):
        edge = swg.PathGraphEdge()
        edge.indexA, edge.indexB = a, b
        result.edges.append(edge)
    return result


def floor_graph(inside):
    # Explicit routes avoid connecting the upper office to the floor beneath
    # it. The general add-on waypoint search projects all levels to XZ.
    nodes = [(0, i, p) for i, p in enumerate(ENTRIES)]
    if inside:
        points = [(-3.75, DECK, -6), (13, DECK, -6), (5, DECK, -6),
                  (-4, DECK, 4), (-13, DECK, 4), (-4, DECK, 13),
                  (6, DECK, 4), (6, DECK, 13), (15.5, DECK, 5),
                  (11.9, DECK, -3.2), (11.9, TURN, 14.3),
                  (11.9, TURN, 15.8), (15.5, TURN, 15.8),
                  (15.5, TURN, 14.3), (15.5, OFFICE, -3.2),
                  (15.5, OFFICE, -6), (10, OFFICE, -6), (15.5, DECK, -5)]
        pairs = [(0, 2), (1, 3), (2, 4), (3, 4), (2, 5), (5, 6),
                 (5, 7), (5, 8), (4, 8), (8, 9), (7, 9), (3, 19), (19, 10),
                 (3, 11)] + [(i, i + 1) for i in range(11, 18)]
    else:
        # Both doors use the same apron. Put a node at each grade change.
        points = [(-3.75, DECK, -11), (13, DECK, -11), (0, DECK, -11)]
        points.extend((0, y, z) for z,y in reversed(apron.PROFILE[:-1]))
        points.extend((x,apron.wing(x),apron.TRACK) for x in
                      (0, -apron.FLAT, -apron.TIP, apron.FLAT, apron.TIP))
        pairs = [(0,2),(1,3),(2,4),(3,4),(4,5),(5,6),(6,7),
                 (7,8),(8,9),(9,10),(8,11),(11,12)]
    return graph(nodes + [(1, -1, p) for p in points], pairs)


def hall():
    # Run 1 and the landing are too low to walk under. Run 2 has a usable
    # underside from the office to D=10.55 (2.25 m minimum head clearance).
    # Shape the front wall around the silo recess, jambs and steel supports.
    outline = [(-17, -6.96), (-11.32, -6.96), (-11.32, -9.2),
               (-9.75, -9.2), (-9.75, SILL), (2.25, SILL), (2.25, -9.2),
               (8.095, -9.2), (8.095, -9), (8.245, -9), (8.245, -9.2),
               (11.2, -9.2), (11.2, SILL), (14.8, SILL), (14.8, -9.2),
               (16.845, -9.2), (16.845, -8.98), (17, -8.98),
               (17, 10.55), (14, 10.55), (14, -3.2), (13.4, -3.2),
               (10.4, -3.2), (10.4, 17.3), (-17, 17.3)]
    column = [(8.095, -3.42), (8.245, -3.42), (8.245, -3.28), (8.095, -3.28)]
    points, edges = [], []
    for ring in (outline, column):
        start = len(points)
        points.extend(Vector(p) for p in ring)
        edges.extend((start + i, start + (i + 1) % len(ring)) for i in range(len(ring)))
    points.extend(Vector((x, d)) for x in (-11, -4, 3, 8) for d in (-4, 3, 10))
    coords, _, faces, *_ = delaunay_2d_cdt(points, edges, [], 0, 1e-5)

    def within(x, d, ring):
        # Axis-aligned loops, sampled strictly inside each CDT triangle.
        return sum((a[1] > d) != (b[1] > d) and a[0] > x
                   for a, b in zip(ring, ring[1:] + ring[:1])) % 2

    for face in faces:
        center = sum((coords[i] for i in face), Vector((0, 0))) / 3
        if within(*center, outline) and not within(*center, column):
            yield [(coords[i].x, DECK, coords[i].y) for i in face]


def strip(xs, d0, d1, y0, y1):
    for a, b in zip(xs, xs[1:]):
        corners = [(a, y0, d0), (b, y0, d0), (b, y1, d1), (a, y1, d1)]
        yield corners[:3]
        yield [corners[i] for i in (0, 2, 3)]


def surfaces(inside):
    if not inside:
        for a,b,c,d in apron.top():
            yield [a,b,c]
            yield [a,c,d]
        for left,right,_,_ in DOORS:
            # Keep one unsplit portal edge across the wide freight door.
            edge = [(x,DECK,apron.BACK) for x in apron.XS if left<=x<=right]
            anchor = (left, DECK, SILL)
            for a,b in zip(edge,edge[1:]):
                yield [anchor,a,b]
            yield [anchor,edge[-1],(right, DECK, SILL)]
        return
    yield from hall()
    yield from strip([10.4, 13.4], -3.2, 14.3, DECK, TURN)
    yield from strip([10.4, 13.4, 14, 17], 14.3, 17.3, TURN, TURN)
    yield from strip([14, 17], -3.2, 14.3, OFFICE, TURN)
    yield from strip([14, 17], -3.35, -3.2, OFFICE, OFFICE)
    yield from strip([8.17, 14, 17], -9.17, -3.35, OFFICE, OFFICE)


def floor(client, inside):
    path = client / FLOORS[inside]
    path.parent.mkdir(exist_ok=True, parents=True)
    result = swg.FloorFile(str(path))
    corner_ids, adjacency = {}, {}
    for face in surfaces(inside):
        indices = []
        for p in face:
            key = tuple(round(x, 5) for x in p)
            if key not in corner_ids:
                corner_ids[key] = len(result.verts)
                result.verts.append(Vector(key))
            indices.append(corner_ids[key])
        a, b, c = (result.verts[i] for i in indices)
        normal = (b - a).cross(c - a).normalized()
        if normal.y < 0:
            indices.reverse()
            normal.negate()
        tri = swg.FloorTri()
        tri.index = len(result.tris)
        tri.corner1, tri.corner2, tri.corner3 = indices
        # FloorMesh::read negates stored normals on FLOR 0006 and older.
        tri.normal = -normal
        result.tris.append(tri)
        for k, (a, b) in enumerate(zip(indices, indices[1:] + indices[:1]), 1):
            adjacency.setdefault(tuple(sorted((a, b))), []).append((tri, str(k)))
    for (a, b), owners in adjacency.items():
        p, q = result.verts[a], result.verts[b]
        if len(owners) == 2:
            for (t, k), (other, _) in (owners, owners[::-1]):
                setattr(t, "nindex" + k, other.index)
                setattr(t, "edgeType" + k, swg.FloorEdgeType.Crossable)
            continue
        (t, k), = owners
        if all(abs(v.z - SILL) < 1e-5 for v in (p, q)):
            for door, (x0, x1, _, _) in enumerate(DOORS):
                if abs(min(p.x, q.x) - x0) < 1e-5 and abs(max(p.x, q.x) - x1) < 1e-5:
                    setattr(t, "portalId" + k, door)
                    setattr(t, "edgeType" + k, swg.FloorEdgeType.Crossable)
        elif not inside and min(p.z, q.z) < -10.001:
            setattr(t, "edgeType" + k, swg.FloorEdgeType.Crossable)
        # Other single-owner edges keep FloorTri's Uncrossable default.
    result.pathGraph = floor_graph(inside)
    result.write()


def roof(inside):
    # Closed barrel from the fitted elliptical profile, reversed from indoors.
    shape = extents.MeshExtent()
    rx, base, rise, front, rear = (17, 8.52, 3, -9.2, 17.3) if inside else (18, 8.51, 3.63, -10, 18)
    for i in range(25):
        x = rx * cos(i * pi / 24)
        y = base + rise * sin(i * pi / 24)
        shape.verts.extend([(x, y, front), (x, y, rear)])
        if i:
            n = 2 * i
            shape.triangles.extend([(n - 2, n, n + 1), (n - 2, n + 1, n - 1)])
    if inside:
        shape.triangles = [t[::-1] for t in shape.triangles]
    return shape


def collision(inside):
    solid = extents.ComponentExtent()
    solid.extent = extents.CompositeExtent()
    parts = solid.extent.extents

    def box(x0, x1, d0, d1, y0=-2.5, y1=8.55):
        if not inside and y0<0: y0=apron.BASE
        parts.append(extents.BoxExtents((x0, y0, d0), (x1, y1, d1)))

    side = 18 if inside else apron.RIB
    box(-side, -17, -9.4 if inside else -10, 18)
    box(17, side, -10, 18)
    box(-17, 17, 17.3, 18)
    box(-17, -11.32, -10, -6.96)
    if not inside:
        # Two fixed cylindrical tanks now sit ahead of the moving door.
        for x in (-16.35, -13.59):
            box(x-1.55, x+1.55, -13.65, -9.94, -1., 10.22)
        box(-18.03,18.03,-9.97,18.03,apron.BASE,DECK-apron.INSET)
        parts.append(apron.collision_mesh())
    box(-11.32, -9.75, -10, -9.2)
    box(2.25, 11.2, -10, -9.2)
    box(14.8, 17, -10, -9.2)
    for left, right, top, _ in DOORS:
        box(left, right, -10, -9.2, top)
    parts.append(roof(inside))
    if inside:
        for x, d in POSTS:
            box(x - .075, x + .075, d - .07, d + .07, DECK, 4.43)
        box(8, 17, -9.2, -3.2, 4.42, 4.64)
        box(8, 8.17, -9.2, -3.2, OFFICE, 7.97)
        box(8.17, 14, -3.35, -3.2, OFFICE, 7.97)
        box(8.14, 17, -9.2, -3.2, 7.77, 7.99)
        # Simple primitives resolve player movement. Full-height guard
        # barriers stop at the open turn and never bridge a ramp lane.
        box(10.305, 10.395, -3.16, 17.3, DECK, TURN + 1.1)
        box(13.405, 13.495, -3.02, 13.97, DECK, TURN + 1.1)
        box(13.905, 13.995, -3.2, 13.98, TURN - .025, OFFICE + 1.1)
        box(10.4, 17, 14.3, 17.3, 2.32, 2.54)
        # Approximate the two 30 cm slab undersides with inset, half-metre
        # boxes. An 8 cm inset leaves room for a 60 cm radius on 12% grades.
        for i in range(35):
            d = -3.2 + i * .5
            for x, h in ((10.4, DECK + i * .06), (14, OFFICE - (i + 1) * .06)):
                box(x, x + 3, d, d + .5, h - .30, h - .08)
    return solid


def transform(x, y, d):
    return [1, 0, 0, x, 0, 1, 0, y, 0, 0, 1, d]


def lights(inside):
    def point(x, y, d, radius, power):
        tint = (1., .72, .42)
        return swg.Light(2, power, tint, tint, transform(x, y, d), 1, 1/radius, 4/radius**2)
    if not inside:
        return [point(x, 2.6, -10.24, 4, .65) for x in (-10.3, 2.8, 10.65, 15.35)]
    lamps = [swg.Light(0, .58, (1, .94, .88), (.4, .37, .35), transform(0, 0, 0), 1, 0, 0),
             swg.Light(1, .54, (1, .92, .79), (.65, .6, .45),
                       [1, 0, 0, 0, 0, 0, -1, 0, 0, 1, 0, 0], 1, 0, 0)]
    for bay in range(5):
        d = -9.2 + 5.3 * bay
        lamps.extend(point(x, 5.3, d + 2.44, 6, .32) for x in (-16.75, 16.75))
        lamps.append(point(0, 11.15, d + 2.65, 12, .58))
    lamps.append(point(12.5, 7.45, -6, 6, .65))
    return lamps


def build(client: Path):
    """Write the POB and both FLRs. Return collision components for the LODs."""
    target = client / "appearance/of_warehouse.pob"
    pob = swg.PobFile(str(target))
    # Keep the published 1.0.109 portal layout identifier. Neither the
    # cell list nor portal vertices, directions or door styles have changed.
    pob.crc = 750676102
    # As in the Cantina, let the foot-height portal detector reach 11 cm
    # below the sill. Both hardpoints and both FLRs remain exactly at .52.
    openings = [(a, b, DECK - .11, y, SILL) for a, b, y, _ in DOORS]
    openings.append((8.7675, 16.89, 5.081, 6.869, -9.81))
    for left, right, low, high, d in openings:
        corners = [(left, low, d), (right, low, d), (right, high, d), (left, high, d)]
        pob.portals.append(swg.Portal(corners, [(0, 2, 1), (0, 3, 2)]))
    solids = []
    for i, (cell, label) in enumerate((("r0", "exterior"), ("warehouse", "interior"))):
        floor(client, i)
        links = [swg.PortalData(k, not i, True, 1-i, door[3], transform(*ENTRIES[k]))
                 for k, door in enumerate(DOORS)]
        links.append(swg.PortalData(2, not i, False, 1-i, None, None))
        solids.append(collision(i))
        pob.cells.append(swg.Cell(cell, True, links, f"appearance/lod/of_warehouse_{label}.lod",
                                  FLOORS[i], solids[i], lights(i)))
    pob.pathGraph = graph([(3, i, p) for i, p in enumerate(ENTRIES)] +
                          [(4, 0, (-3.75, DECK, -11)), (4, 1, (0, DECK, 1))],
                          [(0, 2), (0, 3), (1, 2), (1, 3)])
    pob.write(str(target))
    from test_cells import verify
    return solids, verify(client)


if __name__ == "__main__":
    print(build(Path(__file__).resolve().parent / "client")[1])
