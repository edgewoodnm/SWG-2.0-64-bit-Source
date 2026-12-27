"""Generate an editable scene per piece and a JSON report inside Blender."""
import argparse
import importlib
import json
import math
from pathlib import Path
import sys

SETS = ("gothic", "lounge", "mansion", "additions", "kitchen", "council")


def catalog():
    for family in SETS:
        for stem, make in importlib.import_module(family).catalog.items():
            yield family, stem, make


def measure(collection):
    import bpy
    from mathutils import Vector
    bpy.context.view_layer.update()
    points = []
    triangles = 0
    for obj in collection.objects:
        if obj.type != "MESH" or not obj.data.materials or not obj.data.polygons:
            raise ValueError(f"Invalid part {obj.name}")
        if obj.data.validate(verbose=True):
            raise ValueError(f"Invalid mesh {obj.name}")
        points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
        triangles += sum(len(poly.vertices)-2 for poly in obj.data.polygons)
    if not points or not all(math.isfinite(c) for pt in points for c in pt):
        raise ValueError(f"Invalid bounds for {collection.name}")
    return {"parts": len(collection.objects), "triangles": triangles,
            "min_m": list(map(min, zip(*points))), "max_m": list(map(max, zip(*points)))}


def main():
    import bpy
    if not bpy.app.background:
        raise RuntimeError("Use a separate Blender background process")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New, unused folder")
    parser.add_argument("--family", choices=SETS)
    parser.add_argument("--item", help="Exact model stem")
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    target = args.output.resolve()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    from kit import group
    selections = [(family, stem, make) for family, stem, make in catalog()
                  if (args.family in (None, family)) and (args.item in (None, stem))]
    if not selections:
        parser.error("No matching item")
    target.mkdir(parents=True, exist_ok=False)
    report = {}
    for family, stem, make in selections:
        report[stem] = {"family": family}
        groups = []
        for level in (0, 1):
            col = group(f"{stem}_l{level}")
            groups.append(col)
            make(col, level == 0)
            report[stem][f"lod{level}"] = measure(col)
        groups[1].hide_viewport = True
        groups[1].hide_render = True
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = None
        result = bpy.ops.wm.save_as_mainfile(filepath=str(target / (stem+".blend")), copy=True)
        if 'FINISHED' not in result:
            raise RuntimeError(f"Failed saving {stem}")
        for col in groups:
            for obj in list(col.objects):
                bpy.data.objects.remove(obj, do_unlink=True)
            bpy.data.collections.remove(col)
        for mesh in list(bpy.data.meshes):
            if mesh.users == 0:
                bpy.data.meshes.remove(mesh)
    (target / "catalog.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(f"Built {len(report)} models")


if __name__ == "__main__":
    main()
