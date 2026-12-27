"""Check the facing of both curtain leaves in the actual native SWG interior mesh."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from io_scene_swg.support import convert_vector3


def check_curtain_mesh(native, apertures):
    vertices, faces = [], []
    for sps in native.spss:
        if not sps.shader.endswith("_scarlet.sht"):
            continue
        start = len(vertices)
        vertices.extend(convert_vector3(v.pos) for v in sps.verts)
        # Native SWG triangle winding is reversed when converting to Blender axes.
        faces.extend((start+t.p3, start+t.p2, start+t.p1) for t in sps.tris)
    if not faces:
        raise ValueError("Interior mesh has no red fabric")
    tree = BVHTree.FromPolygons(vertices, faces, all_triangles=True)
    failures = []
    tested = 0
    for index, points in enumerate(apertures):
        left, right, spring = points[:3]
        span = right-left
        outward = Vector((span.y,-span.x,0)).normalized()
        for leaf in (-1,1):
            for height in (.24,.74):
                on_glass = (left+right)*.5 + span*(leaf*.43)
                on_glass.z += (spring.z-left.z)*height
                for side in (-1,1):
                    direction = outward*side
                    _,normal,_,distance = tree.ray_cast(on_glass-direction*.8,direction,1.6)
                    if normal is None or normal.dot(direction)>=-.1 or distance is None:
                        failures.append((index,leaf,height,"inside" if side==1 else "outside"))
                    tested+=1
    if failures:
        raise ValueError(f"{len(failures)}/{tested} curtain-facing checks failed; first {failures[:6]}")
    return tested
