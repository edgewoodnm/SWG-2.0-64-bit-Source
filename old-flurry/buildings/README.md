# Old Flurry player buildings

Source material for six player-placeable structures. Start with the column describing the files available for each project. These are editable models, scripts and integration examples. Every project still requires work in your own SWG Source checkout before installation.

| Project | Included here | Still needed |
| --- | --- | --- |
| [Republic Officer’s Residence](republic-residence/) | [Vanilla kit](republic-residence/vanilla/) with native art, 18 template pairs, seating, storage and integration tests | Complete SWG Source tree, stock game dependencies and a test galaxy |
| [Crafting Warehouse](crafting-warehouse/) | Original fitted assembly, two animated doorway proxies, mesh and cell exporters, entrance and trim work, placement templates, and the five-station script | Engine door definitions, materials, integration of the supplied stair layer and housing table integration |
| [Gothic Manor](gothic-manor/) or Goth Castle | Procedural Blender model with original materials, mesh exporter, building and deed templates, capacity script | Native floor, portals, final foundation and stair integration, shader conversion and fixture layout |
| [Imperial Mansion](imperial-mansion/) | Procedural OBJ and material generator, placement anchors, draft house, deed and seat templates, capacity and fixture checks | Finished native cells, final roof and terrain revisions, furnishing assets and wiring for storage safety |
| [Imperial Guild Hall](imperial-guild-hall/) | Management terminal recovery and capacity script, local template adapter | Your compatible association hall layout, elevator and management fixtures, custom art and portal layout |
| [City Cantina](city-cantina/) | Editable walls, windows, furnishings, counter, dome, terrain approach, Blender mesh and cell exporters and local template adapter | Custom shaders, textures, final dome seam and LOD tuning, city tables and sign |

## Experimental city hall

The [Republic City Hall](republic-city-hall/) project includes an exterior study and a [founding experiment](republic-city-hall/founding/) with public template changes, geometry, floor paths, a door and stock decor references. Supply authorized inputs separately.

## Start offline

Use Python 3.10 or newer from this directory. Run with assertions enabled. Keep the entire folder in a disposable working copy. Some authoring scripts reset the active Blender scene and write adjacent output files. Run them in **fresh background processes** with no unsaved work.

```sh
python -I -B test_buildings.py
python -I -B imperial-mansion/build_blockout.py example-mansion
```

The mansion command writes an OBJ, MTL and anchor JSON into a new folder. Its mesh is Y-up. Authoring anchor coordinates use Z up. Convert an authoring point `(x, y, z)` to OBJ space with `(x, z, -y)`. Check the source for each anchor's fields.

The tests check Python syntax, template and script connections, the warehouse assembly hash and embedded resources, the mansion build, approach elevations and donor rejection. They do not run Blender, compile Java or TPFs, or prove movement in game.

### Shipwright support · experimental

The warehouse now creates five private stations in one room. The same effects reach the main floor and office. The fifth station uses the stock Starship Crafting Tool mask (393216) and the single-stack `space_station` effect at +45.0. This is station effectiveness. The crafter still supplies the tool, skills, schematic and materials.

On a compatible server, check `craftinglib.STATION_TYPE_SPACE`, the hidden station template, station registration, cell and login scripts, tool selection and the space station buff. Rebuild only `structure.of_warehouse_crafting` for this change. Existing warehouses pick up the fifth station when the building initializes. No client file changes are needed with the stock tool and effects installed.

Run the additional [station tests](crafting-warehouse/tests/run.py) with JDK 11 and a trusted local server class tree. The tests simulate engine calls and buff storage. Keep everything under `tests/` out of the game.

~~~sh
python -I -B crafting-warehouse/tests/run.py /path/to/compiled/game
~~~

Check an existing warehouse and a new one. Use a private-station ship schematic on both floors, relog inside, leave and re-enter. Check that the buff clears on exit, other tools still work and no personal station is replaced. On December 28, 2026, a Dev tester confirmed the Shipwright station worked in game. The report did not specify a recipe, floor or building age.

### Model workflows

- **Warehouse**. Open [the fitted GLB](crafting-warehouse/source/OF-WH-Fitted-Assembly.glb) in a glTF editor. The source was rebuilt to the project's metric drawings with its own embedded colour atlas. The two animations are alignment references. Use a native portal for each door. The freight opening is 12 × 6 m and the personnel opening is 3.6 × 3.3 m. The exterior approach and trim revisions are in the exporter. The model retains the earlier office ramps.
- **Gothic Manor**. Run [build_manor.py](gothic-manor/build_manor.py) in Blender 4.2. It makes an editable scene with procedural finishes. The optional exporter expects the generated blend and a compatible SWG add-on. The authoring layout retains the earlier ramp version.
- **City Cantina**. Run [build_cantina.py](city-cantina/art/build_cantina.py) in Blender 3.6 with NumPy. This adaptation derives the canopy perimeter from the hand-built bays, replacing the earlier external Meshy survey. Solid colours replace the reference texture atlas and badges. Verify the canopy meets the eaves across all distances. The approach rises from −1.80 m to +0.52 m over 5.70 m.
- **Imperial Guild Hall**. Use a compatible generic guild building as a starting point in your own licensed workspace. The original art pass used stock mesh and crest references. Supply your own replacement art and create `appearance/imperial_guild_hall.pob`. Preserve the `closeta` cell and elevator routes expected by the scripts.

Example authoring commands, with the matching Blender version on your path.

```sh
blender --background --factory-startup --python-exit-code 1 --python gothic-manor/build_manor.py
blender --background --factory-startup --python-exit-code 1 --python city-cantina/art/build_cantina.py
```

For optional native export, obtain a compatible `io_scene_swg` Blender add-on separately. Make its modules importable in the relevant Blender Python environment. Review [warehouse](crafting-warehouse/export_warehouse.py), [manor](gothic-manor/export_manor_meshes.py) and [cantina](city-cantina/export_cantina.py) exporters before running them in a working copy. These are porting references. Their validation checks may require adjustment for different add-on versions and regenerated art.

The [finish generators](finishes/README.md) supply the shorter 30° flights, movement surfaces, collision boxes, warehouse panel coordinates and the revised cantina approach and canopy. Apply these after the base authoring pass. Remove superseded ramps and reconnect floors and path graphs. Never stack old and new collision.

### Source templates and gameplay

The warehouse templates are source reconstructions of the custom house and deed fields. Check inherited class versions and flora clearance on your branch. The Gothic and Mansion folders preserve original authoring drafts. For the other two projects, provide a compatible `dsrc` tree containing `sku.0`. The adapter creates four local drafts per project outside your source tree. It keeps the original scene restrictions and checks key donor fields. Review the generated differences before compiling.

```sh
python -I -B adapt_templates.py city-cantina path/to/dsrc example-cantina
python -I -B adapt_templates.py imperial-guild-hall path/to/dsrc example-hall
```

1. Merge the building, shared building, deed and shared deed under your corresponding source roots. Compile the included Java scripts against your branch. Resolve any local template versions, references, localization keys and script dependencies. Use your normal registry and database procedures for newly compiled templates.
2. Make the shared footprint, portal, appearance, string and material resources. The cantina and warehouse each use a centred 5 × 5 footprint of 8 m cells and a target cost of five lots. Confirm lot reduction and refund rules on your fork. Append only your own building rows to the effective structure, sign and cell-height tables. Preserve all other entries.
3. Keep one usable management terminal per building. For the warehouse, reserve space near X 9.65, Z −8.60 inside the `warehouse` cell by the small door. The warehouse script targets 8,000 items and supplies food, armor, structure, weapon and Shipwright stations at effectiveness 45. Check your crafting library's caps and hidden station template. Test duplicate prevention after reload. Gothic and Mansion scripts target 5,000 items each. The guild hall script targets 3,000. Check storage upgrades before changing the limits of an existing house.
4. Test with a new deed in an isolated world. Check level and uneven ground, every rotation, both sides of every entrance, permissions, camera, sign, stairs, terminal, elevators, city services and guest access. Verify lot and item counts before and after packing. Test restarts, relog, item protection and rollback before using an occupied building.

### Scope and attribution

Old Flurry supplied the project-specific models, generators and gameplay work. The warehouse uses a metric rebuild exported with trimesh. Blender, NumPy, the SWG add-on and SWG Source are separate dependencies. Game assets, generic hall geometry, underlying donor templates, third-party Meshy output, packaged client assets, credentials, server tooling and saved worlds are excluded. Keep original asset rights and dependency notices with your own project. The custom player buildings are distinct from event instances, world decorations, stock houses made available on additional planets and ships. Those are outside this collection.
