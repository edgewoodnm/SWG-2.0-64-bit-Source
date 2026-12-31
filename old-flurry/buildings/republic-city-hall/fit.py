"""Metric exterior study. Run in Blender 3.6 with io_scene_swg installed."""
from pathlib import Path
from hashlib import sha256
import json
import sys
import struct

import bpy
import numpy as np
from mathutils import Vector
sys.path[:0] = bpy.utils.script_paths(subdir="addons")
from io_scene_swg import swg_types as swg, extents, vertex_buffer_format as vf

SOURCE = "ac0f630fcec1d2cda0a23736e325b643e6a0469240748f0a750e0e035b005615"
STEM = "of_republic_cityhall"
CAPS = (10000, 5000, 2200, 900)
RANGES = ((0, 100), (100, 175), (175, 250), (250, 10000))


def read_shell(path):
    data = path.read_bytes()
    assert sha256(data).hexdigest() == SOURCE
    n = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20+n])
    p = doc["meshes"][0]["primitives"][0]
    def read(index):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        dim = {"VEC3":3, "VEC2":2, "SCALAR":1}[a["type"]]
        offset = 28 + n + view.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.ndarray((a["count"], dim), {5125:"<u4", 5126:"<f4"}[a["componentType"]],
                          data, offset, (view.get("byteStride", dim * 4), 4))
    v = read(p["attributes"]["POSITION"]).astype(float)
    uv = read(p["attributes"]["TEXCOORD_0"]).astype(float)
    tri = read(p["indices"]).reshape(-1, 3)
    assert tri.shape == (10000, 3) and tri.max() < len(v)
    uv[:, 1] = (1 + uv[:, 1] * 31) / 32
    v = (v - v.min(0)) / np.ptp(v, axis=0) * [62, 30, 46] - [31, 0, 28]
    return np.column_stack([fit(v), uv])[tri]


def fit(v):
    # Symmetric thin-plate interpolation between perimeter landmarks. The drum has
    # its own anchors so its central axis can move independently of the front.
    cage = [
        (0, 14.55, 0, 17.65), (2.5, 16.15, 3.3, 18.03),
        (3.7, 16.15, 4.5, 18.03), (5.1, 17.1, 5.9, 18.48),
        (6.6, 16.14, 7.1, 17.9), (8.3, 16.15, 8.9, 16.45),
        (10, 17.95, 10.5, 17.35), (12, 16.2, 12.4, 16.23),
        (17, 16.4, 17.1, 16.25), (20, 16.2, 20, 16.24),
        (21.55, 14.5, 21.75, 16.01), (23.0, 14.8, 23.2, 16.17),
        (24.5, 16.9, 24.4, 16.85), (26.85, 15.3, 26.64, 16.24),
        (25.3, 13.1, 26.18, 11), (25.3, 11, 26.15, 7.25),
        (29.4, 11.25, 31.1, 7.45), (30.85, 9, 31.39, 5.7),
        (30.85, 4, 31.45, -4), (30.85, 1, 31.4, -9.5),
        (29.5, -1, 31.29, -12), (26.05, -1.8, 31.05, -14.5),
        (26, -5.9, 31.11, -18.45), (27.1, -10, 31.52, -22.39),
        (26, -12, 30.1, -22.53), (24.0, -12.5, 27.2, -22.3),
        (21, -14, 24.35, -22.27), (20.2, -17, 22.4, -22.56),
        (16, -17.9, 17, -22.25), (13, -18.8, 12.37, -22.21),
        (10.1, -21, 12.07, -26.15), (8.1, -22.93, 11.63, -28.10),
        (4, -26.45, 5.61, -28.41), (0, -27.8, 0, -28.47),
        (0, 3.63, 0, -5), (0, 11.35, 0, 5.28), (0, -4, 0, -15.25),
        (10.5, 3.63, 11.6, -5), (6, 10.3, 6.55, 3.87),
        (6, -3, 6.55, -13.83), (16, 4, 17.5, -4.5),
        (17, 13, 17.55, 10.5), (15, -10, 16.45, -18.5)
    ]
    cage += [(-x, z, -a, b) for x,z,a,b in cage if x]
    a = np.array(cage)
    src, dst = a[:,:2], a[:,2:]
    def weights(q):
        r = np.sum((q[:, None, :] - src[None, :, :]) ** 2, axis=2)
        return np.column_stack([r * np.log(r + 1e-12), np.ones(len(q)), q])
    base = weights(src)
    base[:, :len(src)] += np.eye(len(src)) * .08
    mat = np.vstack([base, np.column_stack([base[:, -3:].T, np.zeros((3, 3))])])
    coef = np.linalg.solve(mat, np.vstack([dst, np.zeros((3, 2))]))
    y = v[:,1]
    q = v[:,[0,2]]
    shaped = weights(q) @ coef
    # Keep the upper silhouette circular and independent of the long rear wing.
    crown = (q - [0, 3.63]) * [1.095, 1.32] + [0, -5]
    w = np.clip((y - 9.2) / 1.3, 0, 1) * np.clip((q[:,1] + 16) / 6, 0, 1)
    w *= np.clip((13.1 - np.abs(q[:,0])) / 2.3, 0, 1)
    w *= np.clip((13 - q[:,1]) / 1.6, 0, 1)
    shaped += (crown - shaped) * w[:,None]
    # Ease projecting bays back to the measured lines and bring the banner
    # supports forward. Keep distinct surfaces distinct at all distances.
    x, z = np.abs(shaped[:,0]), shaped[:,1]
    def step(value, start, end):
        t = np.clip((value-start)/(end-start), 0, 1)
        return t*t*(3 - 2*t)
    z += (18.0 - z) * .83 * (1-step(x, 6.9, 8.55)) * step(z, 13, 16)
    z -= (z + 28.19) * .88 * (1-step(x, 12.12, 13.6)) * (1-step(z, -25.4, -23))
    z -= (z + 22.24) * .73 * step(x, 12.7, 14) * (1-step(z, -21.45, -19.35))
    x += (31.22 - x) * .79 * step(x, 28, 30.1)
    x += (26.23 - x) * .73 * step(x, 24.5, 25.8) * step(z, 7.8, 9)
    shaped[:,0] = np.sign(shaped[:,0]) * x
    # Retain depth in the front pennant and rear finials.
    center = (1-step(np.abs(q[:,0]), 2.2, 4.9)) * step(q[:,1], 12.4, 14.35)
    shaped[:,0] += (q[:,0]*1.17 - shaped[:,0])*center
    z += (17.81 + (q[:,1]-14.6)*.24 - z)*center
    for axis, depth, ax, az in [(5.73,-23.52,7.91,-27.56), (9.02,-19.95,10.83,-24.32)]:
        r = np.hypot(np.abs(q[:,0])-axis, q[:,1]-depth)
        back = step(y, 10.52, 11.45) * (1-step(r, .82, 1.77))
        shaped[:,0] += (np.sign(q[:,0])*(np.abs(q[:,0])-axis+ax) - shaped[:,0])*back
        z += (q[:,1]-depth+az - z)*back
    # Two six-metre storeys plus a recessed terrain skirt. Preserve the roof ribs.
    up = np.interp(y, [0, .25, 1, 4.95, 9.38, 11.5, 21.6, 30],
                   [-.64, .84, 2.44, 8, 14.04, 16.04, 24.63, 30])
    return np.column_stack([shaped[:,0], up, shaped[:,1]])


def make_object(tris, name, mat=None):
    pts = np.array(tris).reshape(-1,5)
    coords = pts[:,[0,2,1]] * [1,-1,1]
    verts, ids = np.unique(coords.round(6), axis=0, return_inverse=True)
    faces = ids.reshape(-1,3)
    keep = np.all(np.diff(np.sort(faces),axis=1) != 0,axis=1)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(), [], faces[keep].tolist())
    mesh.update()
    layer = mesh.uv_layers.new(name="Atlas")
    uv = pts[:,3:].reshape(-1,3,2)[keep].reshape(-1,2)
    uv[:,1] = 1 - uv[:,1]
    layer.data.foreach_set("uv", np.ascontiguousarray(uv, dtype=np.float32).reshape(-1))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    if mat:
        mesh.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    return obj


def triangles(obj):
    mesh = obj.data
    mesh.calc_loop_triangles()
    xyz = np.array([tuple(v.co) for v in mesh.vertices])[:,[0,2,1]] * [1,1,-1]
    uv = np.array([tuple(v.uv) for v in mesh.uv_layers.active.data])
    uv[:,1] = 1 - uv[:,1]
    ids = np.array([tuple(t.vertices) for t in mesh.loop_triangles])
    lids = np.array([tuple(t.loops) for t in mesh.loop_triangles])
    return np.concatenate([xyz[ids],uv[lids]], axis=2)


def reduce_shell(src, target):
    obj = make_object(src, "Working")
    m = obj.modifiers.new("Silhouette", "DECIMATE")
    fixed = obj.vertex_groups.new(name="Finials")
    fixed.add([v.index for v in obj.data.vertices if v.co.z>28.25 or
               (v.co.z>17.5 and v.co.y>18) or
               (abs(v.co.x)<3 and v.co.y < -17.4 and v.co.z>6.3)], 1., "REPLACE")
    m.vertex_group = fixed.name
    m.invert_vertex_group = True
    m.vertex_group_factor = 5.0
    m.ratio = target / len(obj.data.polygons)
    m.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=m.name)
    result = triangles(obj)
    bpy.data.objects.remove(obj, do_unlink=True)
    return result


def opening(src, level):
    """Remove the old illustrated door. Cut after simplification at every level."""
    result = []
    def fan(poly):
        for k in range(2, len(poly)):
            result.append([poly[0], poly[k-1], poly[k]])
    # The cut edges are concealed in the volume of the rebuilt frame.
    planes = [(2, 13, 1), (0, -3.42, 1), (0, 3.42, -1), (1, 1.72, 1), (1, 6.31, -1)]
    lo, hi = src.min(axis=1), src.max(axis=1)
    near = (hi[:,2] > 13) & (lo[:,0] < 3.42) & (hi[:,0] > -3.42) & (hi[:,1] > 1.72) & (lo[:,1] < 6.31)
    result.extend(src[~near])
    for tri in src[near]:
        poly = list(tri)
        for axis, plane, sign in planes:
            inside, outside = [], []
            for a, b in zip(poly[-1:]+poly[:-1], poly):
                da, db = (a[axis]-plane)*sign, (b[axis]-plane)*sign
                if (da > 0) != (db > 0):
                    mid = a + (b-a)*(da/(da-db))
                    inside.append(mid)
                    outside.append(mid)
                (inside if db > 0 else outside).append(b)
            fan(outside)
            poly = inside
            if len(poly) < 3:
                break

    def block(x0, x1, y0, y1, z0, z1, color, omit=()):
        p = [(x, y, z, (color + .5)/8, 1/64)
             for z in (z0,z1) for y in (y0,y1) for x in (x0,x1)]
        for face, order in enumerate(((0,2,3,1), (4,5,7,6), (0,4,6,2),
                                      (1,3,7,5), (2,6,7,3), (0,1,5,4))):
            if face not in omit:
                fan([p[k] for k in order])
    # Sill aligns with the planned +2 landing. No graphic crosses the clear prism.
    block(-3.79, 3.79, -.55, 2, 16.96, 18.16, 2)
    block(-3.78, 3.78, 6, 6.67, 16.97, 18.35, 0)
    for side in (-1, 1):
        def pair(a, b, *args):
            block(*sorted((a*side,b*side)), *args)
        pair(3, 3.77, 2, 6, 17, 18.26, 2, (4,5))
        if level < 3:
            pair(3.12, 3.6, 2.07, 5.92, 18.21, 18.31, 0)
            pair(3.24, 3.48, 2.48, 5.58, 18.27, 18.36, 3)
        if level < 2:
            pair(3.51, 3.87, 1.95, 6.03, 18.17, 18.43, 1)
            pair(3.47, 3.93, 1.70, 2.48, 18.14, 18.50, 5)
    if level < 3:
        block(-2.94, 2.94, 6.24, 6.38, 18.3, 18.42, 3)
    if level == 0:
        block(-3.89, 3.89, 6.52, 6.81, 18.24, 18.47, 1)
        block(-3.72, 3.72, 1.71, 1.93, 18.13, 18.23, 0)
    v = np.array(result).round(6)
    return v[np.linalg.norm(np.cross(v[:,1,:3]-v[:,0,:3],v[:,2,:3]-v[:,0,:3]),axis=1)>1.e-7]


def export(out, level, obj):
    # Split normals at hard edges. Blender X,-Z,Y converts to game X,Y,Z
    # without changing winding. The game samples DDS from the upper left.
    mesh = obj.data
    mesh.use_auto_smooth = True
    mesh.auto_smooth_angle = np.deg2rad(39)
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.calc_normals_split()
    v = triangles(obj)
    loops = np.array([tuple(t.loops) for t in mesh.loop_triangles])
    norm = np.array([tuple(c.normal) for c in mesh.loops])[:,[0,2,1]] * [1,1,-1]
    arr = np.concatenate([v[:,:,:3], norm[loops], v[:,:,3:]],axis=2)
    assert np.isfinite(arr).all()
    points, ids = np.unique(arr.reshape(-1,8).round(6), axis=0, return_inverse=True)
    assert len(points) < 65536 and len(arr) <= CAPS[level]
    rel = f"mesh/{STEM}_exterior_l{level}.msh"
    path = out / "client/appearance" / rel
    path.parent.mkdir(exist_ok=True, parents=True)
    target = swg.SWGMesh(str(path), str(out / "client"))
    flags = vf.setNormal(vf.setPosition(0,True),True)
    flags = vf.setTextureCoordinateSetDimension(vf.setNumberOfTextureCoordinateSets(flags,1),0,2)
    part = swg.SPS(0, f"shader/{STEM}_surface_l{level}.sht", flags, [], [])
    for row in points.tolist():
        point = swg.SWGVertex()
        point.pos = Vector(row[:3])
        point.normal = Vector(row[3:6])
        point.texs = [row[6:]]
        part.verts.append(point)
    for idx in ids.reshape(-1,3).tolist():
        part.tris.append(swg.Triangle(*idx))
    target.spss.append(part)
    lo, hi = points[:,:3].min(0), points[:,:3].max(0)
    target.extents = extents.BoxExtents(lo.tolist(),hi.tolist())
    target.write(str(path))
    check = swg.SWGMesh(str(path), str(out / "client"))
    assert check.load() is not False and len(check.spss[0].tris) == len(arr)
    assert not check.collision
    print("Built", rel, len(arr), "triangles", lo, hi)
    glb = out / f"Republic-City-Hall-LOD{level}.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb), export_format="GLB", use_selection=True,
                              export_animations=False, export_yup=True)
    return rel, lo, hi


def main(source, out):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    src = read_shell(source)
    built = []
    for k, cap in enumerate(CAPS):
        goal = cap - [188,150,118,68][k]
        for attempt in range(4):
            group = opening(reduce_shell(src,goal), k)
            if len(group) <= cap:
                break
            goal -= len(group) - cap + 8
        mat = bpy.data.materials.new(f"Stone and cobalt L{k}")
        mat.use_nodes = True
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(out / f"atlas{k}.png"))
        tex.image.pack()
        mat.node_tree.links.new(tex.outputs["Color"], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        mat.use_backface_culling = True
        obj = make_object(group, f"{STEM}_exterior_l{k}", mat)
        built.append(export(out, k, obj))
        if k:
            obj.hide_set(True)
            obj.hide_render = True
    lo = np.min([a[1] for a in built], axis=0)
    hi = np.max([a[2] for a in built], axis=0)
    rel = f"appearance/lod/{STEM}_exterior.lod"
    dest = out / "client" / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    lod = swg.LodFile(str(dest))
    lod.extents = extents.BoxExtents(lo.tolist(),hi.tolist())
    for k,(near,far) in enumerate(RANGES):
        lod.lods[k] = [near,far,built[k][0]]
    lod.write(str(dest))
    check = swg.LodFile(str(dest))
    assert check.load(str(dest)) and check.lods == lod.lods and not check.collision
    swg.AptFile(str(out / f"client/appearance/{STEM}_exterior.apt"), rel).write()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "Republic-City-Hall-Fitted.blend"), compress=True)
    print("PASS native round-trip")


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[sys.argv.index("--")+1:]))
