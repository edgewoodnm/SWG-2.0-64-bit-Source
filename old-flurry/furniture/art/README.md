# Furniture model workshop

These Python recipes generate editable Blender scenes in metres. Each scene contains one furniture design with two detail collections at the same origin. Only the detailed collection is visible initially. See the [model index](MODELS.md) for all 80 stems.

| Family | Models | Scope |
| --- | ---: | --- |
| `gothic` | 21 | Goth Castle seating, storage, dining, organ, fabrics, planters and lighting |
| `lounge` | 6 | Imperial seating, tables, rug, cabinet and roster display |
| `mansion` | 20 | Bar, bedroom, desk, paintings, lamps, ceiling fan and planters |
| `additions` | 13 | Jukebox, lighting, picture frames and textiles |
| `kitchen` | 15 | Kitchen counters, appliances and bathroom fittings |
| `council` | 5 | Throne and four replacement tables |

## Build

Use Blender 3.6 LTS or 4.x with the standard Python modules included in Blender. Run from this directory in a fresh background process with an unused output folder. Start with one item.

```sh
blender --background --factory-startup --python-exit-code 1 --python build.py -- preview --item goth_furniture_pipe_organ
blender --background --factory-startup --python-exit-code 1 --python build.py -- room --family lounge
blender --background --factory-startup --python-exit-code 1 --python build.py -- all-models
```

Each command creates its own directory. A successful build writes one `.blend` per model and a final `catalog.json` containing triangle counts, part counts and axis-aligned bounds for both detail levels. The generator rejects an existing directory. If Blender stops midway, keep the log and rerun in a new directory after correcting the cause.

Open a generated scene and frame all visible parts with Home. Switch between the `_l0` and `_l1` collections using their viewport and render switches. Check both collections separately, especially feet, wall mounts and undersides. Edit the recipes to keep the two levels aligned. Shared bevels, lofts and material defaults live in `kit.py`.

## Adaptation and limits

The original Old Flurry procedural designs are separated from their local build and native export tools. The throne uses procedural masks inside the cowls in place of donor heads. The four tables are new illustrative designs under the corresponding stems, with different geometry and proportions from the imported originals. Use the dimensions in the report when fitting them. No separate Rebel mesh source is included.

Materials use solid colours. Frames, displays, rugs and the throne medallion supply editable surfaces for your own artwork. The package omits source images, emblems, native shaders, hidden seat markers, test consoles and external models. Existing colour variants can share geometry where appropriate.

For game integration, supply your own UVs, licensed textures and native exporter. Check normals, transparency, origin, scale, collision and hardpoints before connecting appearances to item templates. Inspect seating and interaction reach in a test environment. Building a scene does not install an item or change server data.

## Tests

Run `python -B test_models.py` with standard Python 3.10 or newer. This executes both recipe branches for each stem with a simulated Blender API and checks generated polygon indices and coordinates. It cannot evaluate Blender modifiers, materials, transforms or saved scenes. The Blender build adds mesh validation, finite bounds and save checks. Review the generated files in Blender before use.
