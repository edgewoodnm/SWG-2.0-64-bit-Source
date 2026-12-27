# Old Flurry robes and mantles

Build wearable template sources and item rows from your own SWG Source tree. The builder stages five tradeable level 90 rewards by default. It also creates the two Aurilia Cultist template variants. Add `--elder` for two restricted training rewards if your server implements `force_sensitive_elder`.

The original items were **rewards**. No crafting schematic or resource bill was part of these projects. Use the static item keys in [the catalog](CATALOG.md) for reward integration.

## Test and build locally

Python 3.9+ is sufficient for the data builder. Run these commands from this directory, using `py -3` on Windows in place of `python3` as needed.

```sh
python3 -B test.py
python3 -B build.py path/to/datatables/item/master_item new-robe-overlay
```

Use a folder containing your active UTF-8 `master_item.tab` and `item_stats.tab` with the column names, data types and two local Jedi S04 donor rows. Choose a fresh output directory outside the source tree. Check for other table layers that override those files in your distribution.

The builder checks the donor paths, scripts, attribute choices and protection. It keeps the source table bytes as a prefix and appends new rows. A duplicate name, occupied target path or incompatible donor stops the build. Existing installations need a deliberate comparison and merge. The tool does not update an existing item or write to the server.

## Integrate on a test shard

1. Compare both generated tables to your inputs. Confirm the required skills, proc names, set membership and restrictions. Review extra columns inherited from your donors. Verify the Elder skill separately if selected.
2. Review `sys.server` and `sys.shared` as an overlay under your own `dsrc/sku.0` equivalent. Check the class versions against your template compiler and build the TPF and TAB files using your branch's tools. The shared templates inherit local appearance references. Plan species and gender mappings explicitly where your client uses the shared filename to select an appearance.
3. Merge entries from `strings.tsv` into your English string tables, matching by table and key. Build the STF files. Merge `templates.txt` into the server and client template registries with your normal CRC tools, checking for collisions. Both files are review lists. They cannot replace compiled game resources.
4. Compile `src/script/old_flurry/robe_trade.java` with your game scripting API. Keep the script name `old_flurry.robe_trade`. Review the binding behavior below before enabling new rows.
5. Generate one of each reward with your regular static item API. Test requirements at levels 89 and 90, attributes, clothing protection, set bonus, equip and unequip, trade, death, relog and persistence. Test both older bound items and fresh instances. For the Aurilia pair use direct template creation. Test both appearances, shoes and slot conflicts.
6. Back up registries, tables, scripts, templates and affected test objects before installing. Restore them together if needed. Reverting the script alone cannot recreate binding flags removed from an existing object.

## Binding behavior

The five ordinary static entries replace `item.special.nomove` with `old_flurry.robe_trade` and retain the worn buff and set bonus scripts. On attachment or initialization, the helper checks the exact item key, template path, current master script list and presence of the legacy restriction. It removes the two historical no-trade flags only if detaching that script succeeded. It never scans the world or refreshes objects in bulk. Your static item initialization must actually attach the helper to any old instances you intend to migrate.

Do not use this policy where a garment can have another independent restriction recorded in the same flags. Check no-trade tables, inherited templates, biolinks and local policies. The Elder pair retains the donor restriction. The Cultist pair is outside the helper's allowlist.

The test suite uses synthetic rows. A JDK 11+ on PATH or in `JAVA_HOME` enables 49 migration checks with small synthetic Java objects. Installing NumPy and Pillow enables an additional cloth and crest projection test. The suite checks template references, stat transforms, the Java allowlist and rejection paths. Native compilation, actual item migration and in-game rendering require your own test environment.
