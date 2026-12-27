# Native furniture geometry

The [catalog](catalog.json) lists 75 Old Flurry procedural designs with two mesh detail levels each. It records triangle counts, file hashes and the exact shader paths for each model. The five families are Gothic furniture, Imperial Lounge, Mansion Furnishings, Mansion Additions and Imperial Bath and Kitchen. The ceiling fan uses its revised mounting orientation.

These files contain geometry and shader references. Supply your own 46 referenced materials in the `goth_furniture`, `imperial_lounge` and `imperial_bath_kitchen` shader directories. You can also rebind the material names in the JSON representation before rebuilding. Use the [editable source](../art/README.md) for solid-colour material suggestions. The imported tables, donor-based throne, hidden anchor, test console, texture art, audio and shader binaries are excluded.

Each model was decoded into its material sections, numeric bounds, indexed triangles, positions, normals and UVs, then re-encoded with a restricted static mesh writer. Twenty source meshes had invalid or non-unit normals. For those exports, affected zero-area triangles were discarded, remaining affected normals reconstructed from triangle winding, and unused vertices removed. Check shading and culling in your own renderer, particularly the bathroom fixtures. The catalog hashes refer to the cleaned outputs.

## Inspect and rebuild

Run with Python 3.10 or newer in this directory. Use new file names for outputs.

```sh
python models.py verify
python models.py dump appearance/mesh/goth_furniture_bed_l0.msh bed.json
python models.py build bed.json bed-preview.msh
```

Verify checks the entire catalog, material path restrictions, indices, finite coordinates, unit normals and byte-exact JSON round trips. The codec accepts only this mesh subset. Use trusted files. Each part stores native X, height Y, Z, three normal components and U, V per vertex. Triangle indices start at zero within each part. Keep the existing winding. Update the bounding sphere and box if you edit the dimensions.

## Client appearance bindings

The [binding manifest](bindings.json) maps 75 appearance files and their 75 detail descriptors to SHA-256 digests. Keep the directory structure under the client asset root. Each `appearance/<stem>.apt` loads `appearance/lod/<stem>.lod`. That descriptor selects only the corresponding `appearance/mesh/<stem>_l0.msh` and `_l1.msh`. Every descriptor was rebuilt from its numeric settings, approved geometry bounds and matching references, then compared byte for byte with the original authoring output. Seven seat descriptors also retain their authored `foot` hardpoint.

| Collection | First detail range | Second detail range |
| --- | --- | --- |
| Gothic | 0–18 m | 18–90 m |
| Lounge | 0–20 m | 20–115 m |
| Mansion, Additions, Bath and Kitchen | 0–20 m | 20–100 m |

The verification command above checks the mesh catalog. Verify descriptor hashes separately against `bindings.json`. Supply your own shader files and connect the appearance names in your local item templates. If you resize a mesh, update its detail bounds and review hardpoints. Test visibility transitions, seat interactions and collision before packaging.
