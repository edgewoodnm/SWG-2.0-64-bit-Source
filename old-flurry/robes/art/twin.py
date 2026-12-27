"""Rebuild the four original Twin Legacy authoring studies from your local donor rigs."""
import contextlib
import io
import json
import math
import sys

import bpy
from pathlib import Path
from mathutils import Vector
from io_scene_swg import swg_types, import_skt
if not bpy.app.background:
    raise RuntimeError('Run in a fresh Blender background process.')
if '--' not in sys.argv or len(sys.argv) != sys.argv.index('--') + 3:
    raise SystemExit('Provide -- INPUT_ASSETS NEW_OUTPUT_FOLDER')
D, P = (Path(arg).resolve() for arg in sys.argv[-2:])
for asset in ['skeleton/all_b.skt', *(f'mesh/{name}_{sex}_l0.mgn' for name in ('robe_jedi_dark_s04', 'robe_s32_h1') for sex in ('m', 'f'))]:
    if not (D / 'appearance' / asset).is_file():
        raise FileNotFoundError(asset)
P.mkdir(parents=True, exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(n, col, rough=0.85, cloth=True):
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    ns = m.node_tree.nodes
    ps = ns.get('Principled BSDF')
    ps.inputs['Base Color'].default_value = (*col, 1)
    ps.inputs['Roughness'].default_value = rough
    if cloth:
        noise = ns.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 190
        noise.inputs['Detail'].default_value = 2
        bump = ns.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.18
        bump.inputs['Distance'].default_value = 0.0011
        m.node_tree.links.new(noise.outputs['Fac'], bump.inputs['Height'])
        m.node_tree.links.new(bump.outputs['Normal'], ps.inputs['Normal'])
    return m
palettes = {'dark': [(0.012, 0.014, 0.017), (0.047, 0.028, 0.024), (0.019, 0.019, 0.021), (0.012, 0.013, 0.015)], 'light': [(0.4, 0.32, 0.22), (0.62, 0.53, 0.37), (0.24, 0.14, 0.07), (0.11, 0.065, 0.032)]}
materials = {}
for theme, cols in palettes.items():
    materials[theme] = [mat(theme + ' heavy woven outer cloak', cols[0]), mat(theme + ' brown woven tabards and sash', cols[1]), mat(theme + ' tunic leather', cols[2], 0.7, False), mat(theme + ' belt and boots', cols[3], 0.52, False), mat(theme + ' brushed silver buckle', (0.25, 0.26, 0.27), 0.3, False)]
with contextlib.redirect_stdout(io.StringIO()):
    import_skt.import_skt(bpy.context, str(D / 'appearance/skeleton/all_b.skt'), lod_0_only=True)
rig = next((o for o in bpy.data.objects if o.type == 'ARMATURE'))
rig.name = 'SWG native all_b skeleton'
rig.hide_render = True
rig.show_in_front = False
# Skeleton remains unmodified. Existing donor positions, weights and body-shape deltas are retained.
allmodels = []
audit = []

def donor(n):
    with contextlib.redirect_stdout(io.StringIO()):
        g = swg_types.SWGMgn(str(D / 'appearance/mesh' / (n + '.mgn')), str(D))
        g.load()
    return g

def create(n, v, f, mi, weights, g, theme, uvs=None):
    me = bpy.data.meshes.new(n)
    me.from_pydata(v, [], f)
    me.update()
    o = bpy.data.objects.new(n, me)
    bpy.context.collection.objects.link(o)
    for m in materials[theme]:
        me.materials.append(m)
    for p, i in zip(me.polygons, mi):
        p.material_index = i
        p.use_smooth = True
    uv = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = (co.x + 0.5, co.z / 1.9) if uvs is None else uvs[me.loops[li].vertex_index]
    groups = {name: o.vertex_groups.new(name=name) for name in g.joint_names}
    for i, ws in enumerate(weights):
        total = sum((w for _, w in ws)) or 1
        for j, w in ws:
            if w > 0:
                groups[g.joint_names[j]].add([i], w / total, 'REPLACE')
    mod = o.modifiers.new('Native SWG weighted skeleton', 'ARMATURE')
    mod.object = rig
    for i, s in enumerate(g.skeletons):
        o['SKTM_' + str(i)] = s
    o['OCC_LAYER'] = g.occlusion_layer
    for zone in g.occlusions:
        o['OZN_' + zone[0]] = zone[2]
    o['design_note'] = 'Custom clothing mesh; stock skeleton and weight transfer; native species and animation QA pending'
    return o
for sex in ['m', 'f']:
    inner = donor('robe_jedi_dark_s04_' + sex + '_l0')
    cloak = donor('robe_s32_h1_' + sex + '_l0')
    for theme in ['dark', 'light']:
        female = 0.94 if sex == 'f' else 1
        parts = []
        v = [(-p[0], p[2], p[1]) for p in inner.positions]
        faces = []
        ids = []
        for s in inner.psdts:
            # The fitted outer cloak supplies the hood, shoulders and sleeves.
            # Do not overlap the old robe shell/arms with the new native outer layer.
            if 'dark_robe_asb14' in s.name or 'dark_arm_asb14' in s.name:
                continue
            idx = 1 if 'skirt' in s.name else 3 if 'boot' in s.name else 2
            for prim in s.prims:
                for t in prim:
                    face = tuple((s.pidx[i] for i in [t.p3, t.p2, t.p1]))
                    faces.append(face)
                    ids.append(idx)
        body = create(theme + '_' + sex + '_native_fitted_inner', v, faces, ids, inner.vertex_weights, inner, theme)
        parts.append(body)
        body.shape_key_add(name='Basis')
        for blend in inner.blends:
            k = body.shape_key_add(name=blend.name)
            for index, delta in blend.positions:
                k.data[index].co += Vector((-delta[0], -delta[2], delta[1]))
        # Native Cloak of Hate construction: fitted hood, continuous shoulder drape,
        # authored inside faces, and stock skeletal weights. No parametric spherical cap.
        verts = [(-p[0], p[2], p[1]) for p in cloak.positions]
        faces = []
        uvfaces = []
        for shader in cloak.psdts:
            for prim in shader.prims:
                for tri in prim:
                    indices = [tri.p3, tri.p2, tri.p1]
                    faces.append(tuple((shader.pidx[q] for q in indices)))
                    uvfaces.append([shader.uvs[0][q] for q in indices])
        shell = create(theme + '_' + sex + '_tailored_native_drape', verts, faces, [0] * len(faces), cloak.vertex_weights, cloak, theme)
        parts.append(shell)
        for poly, coords in zip(shell.data.polygons, uvfaces):
            for li, uv in zip(poly.loop_indices, coords):
                shell.data.uv_layers.active.data[li].uv = uv
        shell.shape_key_add(name='Basis')
        for blend in cloak.blends:
            key = shell.shape_key_add(name=blend.name)
            for index, delta in blend.positions:
                key.data[index].co += Vector((-delta[0], -delta[2], delta[1]))
        shell['construction'] = 'Cloak of Hate native fitted hood and inner-facing cloth, custom Twin Legacy palette and layered outfit'
        # Curved waist sash and belt, not square stacked primitives.
        for name, z, height, rx, ry, matid in [('woven waist sash', 0.975, 0.12, 0.158, 0.116, 1), ('leather utility belt', 0.98, 0.047, 0.166, 0.124, 3)]:
            vs = []
            fs = []
            for j in [0, 1]:
                for i in range(64):
                    a = 2 * math.pi * i / 64
                    vs.append((rx * female * math.sin(a), ry * math.cos(a) + 0.008, z + (j - 0.5) * height))
            for i in range(64):
                fs.append((i + 64, (i + 1) % 64 + 64, (i + 1) % 64, i))
            ws = [inner.vertex_weights[min(range(len(inner.positions)), key=lambda q: (Vector((-inner.positions[q][0], inner.positions[q][2], inner.positions[q][1])) - Vector(v)).length_squared)] for v in vs]
            o = create(theme + '_' + sex + '_' + name, vs, fs, [matid] * len(fs), ws, inner, theme)
            parts.append(o)
        # Buckle and pouch sculpted as rounded forms, joined to waist weight in later native export.
        for name, loc, scale, matid in [('silver belt clasp', (0, -0.143, 0.98), (0.035, 0.009, 0.018), 4), ('leather pouch', (0.135 * female, -0.12, 0.95), (0.035, 0.022, 0.069), 3)]:
            bpy.ops.mesh.primitive_cube_add(size=2, location=loc)
            o = bpy.context.object
            o.name = theme + '_' + sex + '_' + name
            o.scale = scale
            bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
            o.data.materials.append(materials[theme][matid])
            be = o.modifiers.new('Rounded tailored edges', 'BEVEL')
            be.width = 0.006
            be.segments = 3
            for j, namej in enumerate(inner.joint_names):
                o.vertex_groups.new(name=namej)
            for vert in o.data.vertices:
                point = o.matrix_world @ vert.co
                q = min(range(len(inner.positions)), key=lambda q: (Vector((-inner.positions[q][0], inner.positions[q][2], inner.positions[q][1])) - point).length_squared)
                for joint, w in inner.vertex_weights[q]:
                    o.vertex_groups[inner.joint_names[joint]].add([vert.index], w, 'REPLACE')
            mod = o.modifiers.new('Native SWG waist weights', 'ARMATURE')
            mod.object = rig
            o['SKTM_0'] = 'appearance/skeleton/all_b.skt'
            parts.append(o)
        coll = bpy.data.collections.new(theme.upper() + ' ' + sex.upper() + ' wearable')
        bpy.context.scene.collection.children.link(coll)
        for o in parts:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)
        variant_rig = rig.copy()
        variant_rig.data = rig.data.copy()
        variant_rig.name = theme + '_' + sex + '_native_all_b'
        coll.objects.link(variant_rig)
        variant_rig.location.x = -0.72 if theme == 'dark' else 0.72
        variant_rig.hide_render = True
        variant_rig.hide_set(True)
        for part in parts:
            for mod in part.modifiers:
                if mod.type == 'ARMATURE':
                    mod.object = variant_rig
        # Keep four full editable versions, render dark and light male together.
        for o in parts:
            o.hide_render = sex == 'f'
            o.hide_set(sex == 'f')
            o.location.x += -0.72 if theme == 'dark' else 0.72
        tris = sum((sum((len(p.vertices) - 2 for p in o.data.polygons)) for o in parts if o.type == 'MESH'))
        audit.append({'theme': theme, 'sex': sex, 'base_triangles': tris, 'native_donor': 'robe_jedi_dark_s04_' + sex, 'native_cloak_weight_donor': 'robe_s32_h1_' + sex, 'native_skeleton': 'all_b.skt', 'export_and_species_qa': 'pending'})
        allmodels += parts
# Neutral head forms for scale only; excluded from wearable model.
for theme in ['dark', 'light']:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, location=(-0.72 if theme == 'dark' else 0.72, -0.08, 1.69))
    o = bpy.context.object
    o.name = theme + ' mannequin head NOT EXPORT'
    o.scale = (0.085, 0.088, 0.12)
    o.data.materials.append(mat('Neutral mannequin ' + theme, (0.19, 0.18, 0.16), 0.9, False))
    for p in o.data.polygons:
        p.use_smooth = True
# Display set, not part of exported clothing.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.012))
floor = bpy.context.object
floor.name = 'Studio floor NOT EXPORT'
floor.data.materials.append(mat('Studio gray', (0.09, 0.1, 0.12), 0.85, False))

def light(n, loc, power, size):
    bpy.ops.object.light_add(type='AREA', location=loc)
    o = bpy.context.object
    o.name = n
    o.data.energy = power
    o.data.shape = 'DISK'
    o.data.size = size
    o.rotation_euler = (Vector((0, 0, 1)) - o.location).to_track_quat('-Z', 'Y').to_euler()
light('Soft key', (-3, 4, 4), 280, 4)
light('Fill', (3, 2, 2.8), 120, 3)
light('Cloth rim', (0, -2, 3.5), 300, 3)
bpy.ops.object.camera_add(location=(2.6, -6, 2.5))
cam = bpy.context.object
cam.rotation_euler = (Vector((0, 0, 1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 3.35
bpy.context.scene.camera = cam
s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'
s.eevee.use_gtao = True
s.eevee.gtao_distance = 0.22
s.eevee.gtao_factor = 1.2
s.render.resolution_x = 1500
s.render.resolution_y = 1100
s.render.resolution_percentage = 100
s.world = bpy.data.worlds.new('Studio World')
s.world.color = (0.12, 0.12, 0.12)
s.view_settings.view_transform = 'Standard'
s.view_settings.look = 'Medium High Contrast'
s.render.image_settings.file_format = 'PNG'
(P / 'MODEL_AUDIT.json').write_text(json.dumps(audit, indent=2))
s.render.filepath = str(P / 'Twin_Legacy_Blender_Front.png')
bpy.ops.wm.save_as_mainfile(filepath=str(P / 'Twin_Legacy_Jedi_Cloaks.blend'))
bpy.ops.render.render(write_still=True)
cam.location = (2.6, 6, 2.5)
cam.rotation_euler = (Vector((0, 0, 1)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
s.render.filepath = str(P / 'Twin_Legacy_Blender_Back.png')
bpy.ops.render.render(write_still=True)
print('TWIN_CLOAK_MODEL_READY', audit)
