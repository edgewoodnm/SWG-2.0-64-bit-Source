# Old Flurry ground vehicles

These editable sources cover five custom vehicles. Open `models/<id>/lod0.obj` with an OBJ importer to preview the high-detail mesh. Keep `colors.mtl` beside it. The other two levels are suitable starting points for distance rendering. Integration requires your own server source tree, game assets and native toolchain.

| Vehicle | ID | Seats including driver | Triangles, near / medium / far | Handling reference |
| --- | --- | ---: | ---: | --- |
| Imperial Tanker | `imperial_tanker` | 8 | 15,852 / 7,133 / 2,693 | Desert Skiff |
| M-68 Landspeeder | `m68_landspeeder` | 2 | 4,756 / 3,116 / 1,336 | AV-21 |
| Doc-1985 | `doc_1985` | 2 | 17,552 / 9,126 / 3,860 | AV-21 |
| Imperial Vanguard | `vanguard_imperial` | 1 | 22,304 / 10,668 / 3,955 | Existing bike registration |
| Rebel Vanguard | `vanguard_rebel` | 1 | 20,712 / 9,903 / 3,668 | Existing bike registration |

The [Razor Crest passenger ship](https://github.com/edgewoodnm/razor-crest-pob) has its own project.

## Check the source

Use Python 3.9 or newer. The first command checks the data without creating output. The second also writes eight TSV files into a new directory. An existing directory is refused.

```sh
python vehicles.py
python vehicles.py --rows fragments
```

The check compares source data with `SHA256SUMS` after normalizing CRLF to LF. It validates triangle indices, vertex counts, materials, seat translations, rider poses, saddle links, deed references, vehicle IDs and speed settings. To check an edited copy, review the diff and update the corresponding hashes. Each TSV includes column names. These are fragments for review and merging into your own typed tables. Replacing an existing table with one of these fragments would discard other vehicles.

## Build a vehicle

1. Choose an ID above. Read `vehicles/<id>.json` for the model name, local hardpoint translations in metres, the eight template paths, strings and six table fragments. Work on a test server and keep a copy of the files you plan to change.
2. Import the three ASCII Wavefront meshes at one unit per metre, Y up. Preserve their common origin. The geometry comes from the custom Old Flurry vehicle builds, checked against the recorded mesh hashes before conversion. Each file preserves position, UV and normal data with face winding aligned to the source normals by material group. Flat colours approximate the materials. Recreate textures, vertex colours, glass and effects in your own pipeline.
3. Export each mesh as `appearance/mesh/<meshStem>_l0.msh`, then use suffixes `_l1` and `_l2` for the distance meshes. Build the LOD object, bounds, collision and attachment points. Supply local orientations from your compatible rig. The Tanker uses the Desert Skiff driver orientation as its starting point. Use `player` for the driver and `passenger_1` through `passenger_7` for its passengers. The rider pose table numbers the driver as seat 1.
4. Build the appearance, saddle and client data files at the paths in `logical_saddle_name_map` and `saddle_appearance_map`. Connect a compatible skeleton, animation, audio and ground effects. Match the seat count to the saddle appearance and rider poses. Keep the separate valid-scale entries as supplied. Their capacity field can differ from the rideable seat count.
5. Merge the selected server and shared TPFs under `dsrc` into your tree. Compile them with your own base templates. Register the resulting paths from `templates.tsv` in the relevant server and client registries. Ship shared templates to the client. Leave unrelated entries intact. Each deed uses your existing `systems.vehicle_system.vehicle_deed` script and an object reference matching `vehicle_template`.
6. Merge the relevant rows from `vehicle_template`, `vehicle_stats`, the two saddle maps, `rider_pose_map` and `valid_scale_range`. Keep your table types and compare existing keys before adding any entries. Match rider poses by appearance and seat index. Add strings from `labels.tsv` to the named string tables. Identical Vanguard entries are represented once. The Doc description replaces a test placeholder.
7. Match both asset customization managers to your own stock handling references. Keep their independent internal IDs. Old Flurry uses 16 movement variables with a speed setting of **35** in the vehicle stats table and **350** in the scaled movement variable. These are configuration targets before modifiers. The shared template walk and run fields have separate values. Preserve existing Vanguard registrations if present, or start with a compatible speeder bike. Rebuild server and client assets together.
8. Test the deed, datapad entry, call, store and recall on a clean test client. Check turning, terrain, speed and transitions across all three mesh levels. Fill every passenger seat with grouped testers, verify posture and dismount, then check relogging and garage display. The source checks do not exercise a running game.

## Scope

The export includes the custom geometry, preview materials, template declarations and selected table data. Original modeling scenes, packed game files, stock templates, native rigs, animations, client libraries, texture atlases and distribution tools are outside this pack. The Tanker geometry includes the project's Meshy-based custom model. Use assets and tools you have permission to use.

Dreams BARC, Best Budz BARC, Exar Kun Koro-2 and Nightsister Podracer appear in the handling study. Their independent artwork provenance was unresolved, so this pack omits their assets. The study used BARC, BARC, Koro-2 and stock podracer handling respectively. No additional completed custom space vehicle was verified for this selection.
