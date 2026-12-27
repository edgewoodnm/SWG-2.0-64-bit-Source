# Old Flurry weapon sources

Three game weapons and one redeemable deed for a compatible SWG server. This is a source integration kit. The TPFs inherit your existing stock models so you can test the mechanics before supplying custom artwork.

| Item | Static item ID | Eligibility | Static damage | Element |
| --- | --- | --- | ---: | --- |
| Stormtrooper's Deluxe Blaster Rifle | `weapon_stormtrooper_deluxe_90_01` | Level 90 | 485–980 | None |
| O-F AR-15 Rifle | `weapon_old_flurry_ar15_90_01` | Level 90 | 550–1,100 | Cold 20 |
| Storm Trooper Heavy Gatlin gun | `weapon_old_flurry_gatlin_05_01` | Level 88 Commando | 659–1,500 | Type 32, value 135 |
| Gatlin deed | `item_old_flurry_gatlin_deed_05_01` | Directly in the player's inventory, with one free slot | — | Grants the heavy weapon |

The figures describe static items. Weaponsmith recrafts use the local crafting system. The AR-15 subclass calls the standard finalizer first, enforces Cold on this rifle only, and supplies a value of 20 only when the calculated value is nonpositive. The Gatlin uses a separate crafted weapon certification row. Its deed can be redeemed before the player meets the equip requirements.

## Generate source fragments

Use Python 3.9 or newer from this directory. No external libraries are required.

```sh
python weapons.py
python test_weapons.py
python weapons.py --out basic
```

The first command checks the source links and signed template CRCs. The tests also exercise missing, duplicate and interrupted recipe blocks. The third command writes the four standalone data fragments, registration list and English strings. Each output directory must be new.

For complete crafting fragments, prepare the following UTF-8 files in a separate `inputs` folder. Use decoded, tab-delimited records with a single field-name header, original column spelling and no type row. Keep the numeric fields in their decoded form. Preserve every slot immediately after its header. Supply tables from before these custom weapons were added.

| Input | Reference records |
| --- | --- |
| `weapon_appearance.tsv` | E-11 with seven slots and heavy rocket launcher with eight |
| `weapon_schematics.tsv` | Legacy E-11 with five slots and heavy rocket launcher with seven |
| `combat_effects_ranged.tsv` | Optional. See the effects list below. |

```sh
python weapons.py --inputs inputs --out expanded
```

Expect **25** appearance rows and **20** legacy rows. Each output contains only the new blocks. Keep their order intact. The same stock E-11 ingredients serve both rifles. The Gatlin uses the regular heavy rocket launcher crafting block and the generic heavy launcher item template. The two source tables have different slot counts and scripts by design. The generator rejects a duplicate target or an unexpected donor block. Adjust your local source format before retrying.

The optional effects input produces three new records using these local shared template basenames.

- Deluxe takes the Massassi row `shared_carbine_kun_massassi.iff`.
- AR-15 starts with `shared_rifle_e11.iff`, takes visuals from `shared_rifle_lightning_heavy_static.iff` and muzzle sound and pitch from `shared_carbine_nym_slugthrower.iff`.
- Gatlin takes `shared_heavy_rocket_launcher_generic.iff`.

## Integrate on a test server

1. Preserve your current files and compare template names, static IDs, string keys, CRCs and target rows for conflicts. Merge the fragments by field name into your native typed sources. Keep unrelated rows and existing type declarations. Never replace entire tables with these TSVs.
2. Copy the twelve files under `templates/object` to your normal game object source trees. Put `shared_` files under the shared tree and their partners under the server tree. The overrides reference stock definitions with `@base`. Compile them against compatible definitions and register their compiled paths using `templates.json`. Rebuild applicable object registries and verify the shared templates resolve on a clean client. The deed uses the existing generic deed template.
3. Compile `script/old_flurry/craft_ar15.java` and `script/old_flurry/gatlin_deed.java` against your own server libraries. Keep the package paths. The deed locks redemption, rechecks ownership on every selection and validates delivery before consuming the deed. An interrupted, uncertain grant stays locked for review. Verify actual delivery before clearing such a lock.
4. Merge `master_item` and `weapon_stats` under `datatables/item/master_item`, `weapon_level` under `datatables/combat`, and `appearance_bonus`, `weapon_appearance` and `weapon_schematics` under `datatables/crafting`. Merge the optional firing rows into `datatables/weapon/combat_effects_ranged`. Add the 19 keys from `strings.json` to their named English STFs. Update the origin descriptions to reflect your chosen rewards.
5. Preserve the standard single-use deconstruction path, weapon core logic and deed inventory rules. Add your own reward sources. This module has no loot, vendor, account or entitlement changes.
6. Rebuild matching server and client data. Test each static item, ranged firing, equip restrictions, unequipped deconstruction, recipe ingredients and single-use crafting. Check Cold with and without an elemental core. Test deed transfer, full inventory, double selection, actual delivery, bio-link on equip and the Commando restriction on both versions of the Gatlin.

## Scope and verification

The package contains the custom rows, crafting header changes, scripts, string entries and portable template overrides. Stock ingredient blocks and templates come from the receiving project. The Deluxe uses its updated shared effect index 10. Its client firing row is also needed on builds using ranged effects tables. To use your own art, set `appearanceFilename` on each shared weapon after building its appearance chain. `optional-appearances.json` lists the original resource names. Models, textures, base game files, binaries and deployment tooling are outside this package.

Offline checks reconstructed all 45 source crafting rows from the local references, including ingredient order. Both rifle effects matched the available reference rows. The heavy effect was checked against its generic launcher source and sound. The portable TPF inheritance and Java integration still require compilation and in-game testing on the receiving server.
