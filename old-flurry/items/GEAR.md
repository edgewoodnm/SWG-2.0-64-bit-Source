# Jewelry and composite armor

Run these optional tools from the items folder with Python 3.9 or later. They use the item IDs in [master_item.json](master_item.json) and your own compatible game source. They write local review files and leave the input files alone. Keep any generated donor-derived files in your own project.

```sh
python recipes.py
python test_gear.py
python recipes.py --jewelry tables --armor composite --out gear
```

The first command checks the packaged IDs, levels and container script references. The second exercises synthetic fixtures. The third builds both modules. You can use either input option independently. Omit `--out` to validate inputs without writing. Every output folder must be new.

## Prepare the jewelry tables

Put two decoded, UTF-8, tab-separated tables in `tables/`. Use a field-name header, no type row and no extra row numbers. Start with a baseline before these custom sets were added.

- `item_stats.tsv` needs the stock jewelry item names, their `objvars` and every other original stat column. The helper finds each donor by removing the first `old_flurry_` prefix from the custom item name. Each source item needs exactly one integer `item.set.set_id`.
- `item_sets.tsv` needs the three native columns in order, set ID, piece count and effect. Preserve the original column headings, row order and all effects, including more than one effect at the same threshold. Each set's final tier must be five pieces.

The tool groups 24 sets by their internal names and assigns IDs **160001–160024** in alphabetical order. All five donors in a group must agree on the source ID. An existing destination item or reserved set ID stops the build. Use matching stock effect definitions in your project.

Merge the resulting 120 `item_stats` rows under `datatables/item/master_item` and the new bonus rows into `datatables/item/item_sets`. Build `datatables/item/old_flurry_jewelry_box` from the 24 choices, with six string columns in the order shown in the fragment. They represent label, ring, band, necklace, right bracelet and left bracelet. This order matches [the jewelry box script](script/item/old_flurry_jewelry_box.java). The named choices include Grenadier, Frontman and Juggernaut.

## Prepare the composite templates

Put the nine server templates `armor_composite_<slot>.tpf` and their nine `shared_armor_composite_<slot>.tpf` partners together in `composite/`. The slot names are `helmet`, `chest_plate`, `leggings`, `bicep_l`, `bicep_r`, `bracer_l`, `bracer_r`, `gloves` and `boots`. Supply UTF-8 source with the standard shared template paths, localized names and descriptions.

Add your decoded `appearance_table.tsv` in that same folder to produce nine wearable mappings for your species and body types. Keep the `Object Template Name` field and every body column. The generator preserves each source column and handles the separate female helmet filename. If the table is absent, merge the mappings separately before testing wearables.

The default output targets `appearance/old_flurry_composite_*` resources from your own artwork. For a first pass with your stock appearance paths, run the following command.

```sh
python recipes.py --armor composite --stock-appearance --out stock-look
```

Both variants create distinct custom inventory objects. The stock appearance option covers wearable pieces only. The shared box and case templates still need their own appearances or compatible replacements.

- Split the generated `object/tangible/wearables/armor/old_flurry` files between your shared and server trees by the `shared_` filename prefix. Compile them against the existing base classes and register the paths listed in [templates.json](templates.json).
- Merge `armor_stats` under `datatables/item/master_item`. The nine level-90 pieces use advanced assault classification, 45,000 hit points, multipliers of 1 and zero sockets. Merge generated wearable mappings under `datatables/appearance/appearance_table` on the applicable server and client.
- Install [the armor case script](script/item/old_flurry_composite_armor_case.java) with the matching case templates and strings.

## Integration checks

Use only the corresponding master rows and strings for the modules you enable. Merge `no_trade_shared.tsv` into `datatables/no_trade/no_trade_shared` by the `Object Template` field. The combined output contains 129 wearable IDs. Preserve all unrelated rows and the native table types. This helper does not grant items or create account entitlements. If you use the supplied once-per-account descriptions, configure matching reward limits.

On a test server, check each container with insufficient and sufficient space, repeated use and relogging. Verify a five-piece set grants the expected bonuses at each tier, removes them when unequipped and does not combine with the stock set. Check all armor slots, species mappings, names, certification, stats and trade restrictions on a clean client.

Offline comparisons matched the archived 120 jewelry stat rows, 24 choice rows, nine armor stat rows and nine appearance mappings. Synthetic tests cover bonus remapping and template transformations. Native compilation, bonus behavior and in-game fit still need verification against your game files.
