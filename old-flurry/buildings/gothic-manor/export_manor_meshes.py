"""Export the Gothic Manor's render meshes and source textures."""
from pathlib import Path
import sys

import bpy


ROOT = Path(__file__).resolve().parent
NATIVE = ROOT / "Native staging"
from io_scene_swg import export_msh, swg_types

if not hasattr(bpy.types.Mesh, "calc_normals_split"):
    # Blender 4.2 computes corner normals on demand.
    bpy.types.Mesh.calc_normals_split = lambda mesh: mesh.corner_normals


bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Gothic Manor.blend"))
texture_source = NATIVE / "texture_source"
texture_source.mkdir(parents=True, exist_ok=True)
for mat in bpy.data.materials:
    if not mat.name.startswith("Manor "):
        continue
    short_name = mat.name.removeprefix("Manor ").replace(" ", "_")
    if short_name in {"ivory_beeswax", "candle_flame"}:
        continue
    path = texture_source / (short_name + ".png")
    nodes = mat.node_tree.nodes
    image = next((node.image for node in nodes if node.type == "TEX_IMAGE"), None)
    if image is None:
        image = bpy.data.images.new(short_name, 1, 1)
        image.pixels[:] = mat.diffuse_color
    image.file_format = "PNG"
    image.filepath_raw = str(path)
    image.save()
    mat.name = "gothic_manor/" + short_name

interior = bpy.data.collections["Interior"]
exterior = bpy.data.collections["Exterior"]
door = bpy.data.collections["Front sliding door"]
glass = bpy.data.materials.new("ply_window_house_window_aa7")
for obj in [*interior.objects,*exterior.objects]:
    if obj.get("native_window_glass"):
        obj.data.materials[0] = glass
for obj in list(exterior.objects):
    if obj.name.startswith(("Outer long wall", "Front wall beside entry", "Entry lintel wall")):
        lining = obj.copy()
        lining.data = obj.data.copy()
        lining.data.materials[0] = bpy.data.materials["gothic_manor/interior_limestone"]
        if obj.name.startswith("Outer"):
            lining.location.x *= .998
        else:
            lining.location.y += .045
        interior.objects.link(lining)

for label, source in (("exterior", exterior), ("interior", interior), ("front_door",door)):
    objects = [obj for obj in source.objects if obj.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
        if source == door:
            obj.location.y += 17.93
            obj.location.z -= 1
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for obj in objects:
        data = obj.data
        uv = data.uv_layers.active or data.uv_layers.new()
        for face in data.polygons:
            axis = max(range(3), key=lambda i: abs(face.normal[i]))
            u, v = [i for i in range(3) if i != axis]
            for index in face.loop_indices:
                position = data.vertices[data.loops[index].vertex_index].co
                if obj.name.startswith("Burgundy patterned carpet") and axis==2:
                    x_values=[vertex.co.x for vertex in data.vertices]
                    y_values=[vertex.co.y for vertex in data.vertices]
                    uv.data[index].uv = ((position.x-min(x_values))/(max(x_values)-min(x_values)),
                                         (position.y-min(y_values))/(max(y_values)-min(y_values)))
                else:
                    uv.data[index].uv=(position[u]/4,position[v]/4)
    bpy.ops.object.join()
    obj = bpy.context.object
    path = NATIVE / "appearance" / "mesh" / f"gothic_manor_{label}.msh"
    path.parent.mkdir(parents=True, exist_ok=True)
    assert "FINISHED" in export_msh.export_one(str(path), str(NATIVE), obj, True)
    imported = swg_types.SWGMesh(str(path), str(NATIVE))
    assert imported.load() is not False
    assert all(section.shader.startswith("shader/gothic_manor/") or
               section.shader=="shader/ply_window_house_window_aa7.sht" for section in imported.spss)
    if source==door:
        swg_types.AptFile(str(NATIVE/"appearance/gothic_manor_front_door.apt"),
                          "appearance/mesh/gothic_manor_front_door.msh").write()
    print(label, sum(len(section.tris) for section in imported.spss), "triangles")

swg_types.AptFile(str(NATIVE / "appearance/gothic_manor_exterior.apt"),
                  "appearance/mesh/gothic_manor_exterior.msh").write()
