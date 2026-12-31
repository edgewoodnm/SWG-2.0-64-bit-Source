# Old Flurry community sources

Build individual features in your own SWG Source environment. Start with [the item catalog](CATALOG.md) to find an item by display name, static key or template. For the original project outside this directory, see [the repository README](../README.md).

| Project | Included | Integration work |
| --- | --- | --- |
| [Furniture and decorations](furniture/) | 156 item rows, native geometry for 75 designs, seating scripts and editable models | Bind materials, review alternate art and supply local services |
| [Equipment and consumables](items/) | 148 rows including jewelry, armor, holocrons, scrolls and supplies | Build set bonuses and armor from local data and verify prerequisites |
| [Instant travel](travel/) | Jedi and Imperial Starfighter deeds, pickup commands and ten saved locations | Merge commands and strings, supply the game appearances |
| [Weapons](weapons/) | Two rifles, heavy Gatlin, deed, stat and crafting changes | Reconstruct recipes against local ingredient rows |
| [Robes](robes/) | Seven statted rewards and two Cultist variants | Generate templates and rows against local donor tables |
| [Vehicles](vehicles/) | Five ground vehicles with editable meshes, templates and table fragments | Supply rigs and materials. [Four further variants](contents/vehicles-extra.json) are references only |
| [Buildings](buildings/) | Six player structures including the experimental [Republic Residence](buildings/republic-residence/), scripts and [updated stairs, terminal placement and cantina geometry](buildings/finishes/). Also includes a separate [Republic City Hall founding experiment](buildings/republic-city-hall/founding/) | Integrate the floors, portals, fixtures, doors and housing tables |
| [Stair study](stairs/) | Stair profiles and smooth collision geometry | Test movement and clearance in your engine |
| [Client updates](fixes/) | Final's running animation fix and Old Flurry's graphics, options and space flight updates | Start with the original client bundle and follow the tests in each folder |
| [Optional source fixes](fixes/) | Five independent patches | Check each against your own branch |
| [Rannik](rannik/) | **Experimental** PvE group assistant | Call a companion, ride together and test doorway following, admitted instance recall and player attack protection. |

The [playable Ewok](https://github.com/edgewoodnm/swg-source-playable-ewok) and [Razor Crest passenger ship](https://github.com/edgewoodnm/razor-crest-pob) have separate projects. Mission terminals, shop inventories, pricing, custom instances, encounters and world populations stay outside this collection. Each server chooses how to grant or sell the items.

## Build a review copy

Use a short checkout path on Windows. Run from this directory with Python 3.10 or later. Start with one module. A fresh directory is required for each export.

```sh
python -B verify.py
python -B stage.py --only travel --out ../travel-review
python -B stage.py --out ../full-review --classpath /path/to/your/compiled/script-api
```

The classpath is the directory containing `script/base_script.class` and related classes, or an OS-specific classpath of API roots. With this argument, put JDK 11 or later on PATH. Without it, compile the staged Java with your server build. Use `--only` repeatedly to combine modules. Medical and officer furniture use scripts in **items**, so stage both together. The default excludes experimental Rannik, optional engine changes and reference-only variants.

1. Review `external-roots.json`. These paths need a local source build, installed art, an original replacement or a decision to omit an item. This list covers initial references. Use the [dependency collector](pack/) and the [per-project manifests](contents/) to follow additional links in your own loose files or TRE archives. Some dependencies are selected dynamically.
2. The `server/` tree holds compiled server and shared templates. `client/` holds matching shared templates and available art. The [native trees](native/) contain Old Flurry template overrides compiled from this collection. They inherit their bases from your installation. To change them, recompile the matching TPF in your branch. Item, furniture and travel sources are mapped in `dsrc/`. Other template sources live in their project folders.
3. Review the item, string and registration fragments in `merge/`. Merge by key into your **current** tables, preserving field types and unrelated rows. Stop on conflicting values. Generate each registry with your normal tools. The text lists contain additions only. Build the remaining data for weapons, vehicles, armor, robes and buildings with the module guides. Avoid inserting an item row twice.
4. Check the resulting dependencies in an isolated server and a clean client. Test acquisition, permissions, repeated use, relogging and removal. Back up the specific files you change. Do not overlay a running installation with a review directory.

These are integration materials. A complete game installation, launcher, account data, game engine, stock archives and third-party media are outside scope. Compiling an override verifies its format. It cannot prove that the client has the correct textures, animations or shaders, or that your scripts behave correctly in play.

## Reuse

Use Old Flurry contributions for free, noncommercial community projects with credit to **Old Flurry**. Keep the [license](LICENSE) and identify your changes. The terms apply only to original contributions here. Other projects, SWG Source and the underlying game retain their own terms.
