# Republic Officer’s Residence and Furniture Pack

**Old Flurry Development Team · Experimental vanilla SWG Source integration**

Build the unfurnished home and deed, then place each of the 16 decorations separately. The house has a sliding front door, 11 windows, a central salon, four adjoining rooms and a management terminal inside the entrance. The sofa, bed, dining chair, lounge chair, lower bar stool and sanitary unit each support one seat. The holotable has a separate noncolliding skyline. No Old Flurry services or custom shop are required.

This is free, noncommercial community fan art. We created the original fitted building and furnishings with AI assistance and Meshy. The [Old Flurry license](../../../LICENSE) covers only our original contributions. Keep that notice, credit the Old Flurry Development Team, identify changes and retain the noncommercial terms. No rights to the game, brands, third-party designs, code or assets are claimed or granted. Obtain your own authorized game resources.

## What to get

Keep the **[entire residence directory](../)** together, including `bindings.json`, the capacity script, `house/`, `furniture/` and this `vanilla/` directory. Keep a copy of the license. The following steps use the supplied native art. No Blender or Meshy account is needed for these steps. The optional GLB re-export workflow in the parent folder is separate.

Use a disposable, complete [SWG Source](https://github.com/SWG-Source/swg-main) test tree with its normal native tools, Ant, JDK 11, Python 3.10+ and a matching stock client. The reference [dsrc revision](https://github.com/SWG-Source/dsrc/tree/f3f61875ba44492c96968c6f361b8c8e589a627a) supplies the base templates, construction site, deed placement, address sign, management terminal and ordinary structure scripts. The kit checks the five storage methods it edits. Review differences on other branches before porting the guards. The older warehouse-specific bytecode helper is unnecessary.

The client supplies the usual furniture, building and deed parents, datapad, window glass (`shader/ply_window_house_window_aa7.sht`), `appearance/no_render.iff`, `effect/a_simple.eft`, `effect/a_alpha_emis_full_bloom_soft.eft` and door style `door_nboo_emp_s02_x2` with its leaves and effects. Make sure the server can resolve the same shared collision, portal, door and floor data.

## Stage and compile in a scratch tree

Set these paths for your machine. Both output directories must be new, outside the source tree and the client. Start with a stock build that already works. Keep backups of the originals, effective tables, registries and database. Use a separate test database.

```sh
KIT=/path/to/republic-residence/vanilla
SWG=/path/to/disposable/swg
STAGE=/path/to/new-residence-stage
GAME=/path/to/clean/client
OUT=/path/to/new-client-overlay

python3 -I -B "$KIT/test_templates.py" "$SWG/dsrc"
python3 -I -B "$KIT/test_stage.py" "$SWG/dsrc"
python3 -I -B "$KIT/test_storage.py" "$SWG/dsrc/sku.0/sys.server/compiled/game" --java
python3 -I -B "$KIT/test_build.py"
python3 -I -B "$KIT/test_client.py"
python3 -I -B "$KIT/stage.py" "$SWG/dsrc" "$STAGE"
```

Review the 42 staged source files. The builder adds 18 server/shared TPF pairs and a house capacity script. It appends eight rows to the three local structure tables and changes only the two storage mutations and three terminal checks in the two existing Java sources. It retains the generic large home’s construction and maintenance settings. The 5 × 5 footprint at 8 m per square uses a one-lot reduction. The target is five lots and 8,000 total items. Test both on your engine. Never apply the seat or window adjustments a second time.

In **that same disposable tree**, apply the reviewed source overlay. Stop on any error. Run Ant at the superproject root with the full data set. Review compiler messages even on a successful exit.

```sh
set -e
cd "$SWG"
cp -R "$STAGE/dsrc/." dsrc/
ant compile_java compile_tpf compile_tab build_object_template_crc
python3 -I -B "$KIT/check_build.py" "$SWG/data"
python3 -I -B "$KIT/check_build.py" "$SWG/data" --tsv > "$STAGE/residence-ids.tsv"
```

Check all three classes under `sys.server/compiled/game/script` including `structure/of_republic_residence_capacity.class`. If your build uses a different output root, replace `$SWG/data` with the directory containing `sku.0`. The compiled registries belong in the server and client `built/game/misc` trees. Verify your startup overrides do not mask the new output.

Use the stock template registration workflow on the test database. The superproject’s `ant process_templates` prepares SQL for review. Inspect the generated SQL and compare all 36 signed CRC/path pairs in the TSV with your database. Use the normal approved import for missing pairs only. Stop on conflicts or unrelated changes. Recheck the database before creating any items. Building a CRC file alone does not register templates. Direct-template creation needs no master item changes.

## Match the server and client

Mount `$STAGE/resources` on the test server as a shared resource root alongside the compiled shared templates. It contains 201 original art files, 66 freshly generated material bindings, the footprint and the 36-key English string file. Keep it out of the server-only script path. Ensure the same resources resolve on the client.

Give the builder the **effective original client** registry. For a packed client, first obtain your own local resolved copy of that file. The builder preserves prior mappings and adds only the 18 shared paths. Never use the server registry as a client baseline.

```sh
python3 -I -B "$KIT/client.py" "$STAGE" "$SWG/data" \
  "$GAME/misc/object_template_crc_string_table.iff" "$OUT"
```

Mount the resulting 288 files as an overlay on the matching **test** client. Check for higher-priority overrides. Keep the merged registries, full tables, database exports and generated local build trees private. Distribute only material you have rights to share.

## Acceptance checks

1. Verify the [template paths](../bindings.json) and create the deed at `object/tangible/deed/player_house_deed/of_republic_residence_deed.iff`. Create `object/tangible/furniture/republic/of_republic_f01.iff` through `of_republic_f16.iff` separately. All 17 inventory items must have the proper names and models.
2. With a regular player, test placement, a five-lot debit, the entrance ramp, owner and visitor access, the salon terminal, sign, four passages and five interior floor heights. Verify all window edges from both sides, distant models and lighting.
3. Verify the 8,000 total limit, persistence after reload, ordinary transfer rules and refusal of storage enhancements and removals on this home. Check an unrelated home still allows its normal operations.
4. Place and rotate each object. Check Sit and Stand on all six seats, the 45 cm stool, the walkable rug, one skyline offset by 0.54 m, and distance culling. Retrieve the items and redeed the empty house. Check lot return and persistence.
5. To roll back, remove test placements through normal housing tools first. Restore the matching original server, client and database snapshot together. Never remove registrations while objects still reference them.

The reference build passed source, native template, geometry, Java and registry checks offline. The end-to-end Ant build, database import, new material appearance and play on a clean vanilla galaxy still need operator testing.
