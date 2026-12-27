# Reward catalog and art scope

All seven static rewards require level 90. **Dark** gives Constitution, Luck and Precision. **Light** gives Constitution, Agility and Strength. The bonus shown applies to each attribute. The protection value is the clothing modifier from the original item recipe. Final combat effects depend on your server.

| Static item key | Name | Profile | Bonus | Protection | Source |
| --- | --- | --- | ---: | ---: | --- |
| `stic_darth_maul_robe` | Darth Maul's Robe | Dark | +300 | 7,000 | Heroic reward |
| `twin_legacy_maul_mantle` | Maul's Mantle of Vengeance | Dark | +500 | 7,500 | Castle |
| `twin_legacy_ben_mantle` | Ben Kenobi's Mantle of Resolve | Light | +500 | 7,500 | Castle |
| `item_hoth_jedi_cloak_90_01` | Frostshadow | Dark | +500 | 13,000 | Hoth |
| `item_hoth_jedi_cloak_light_90_01` | Frostguard | Light | +500 | 13,000 | Hoth |
| `elder_maul_ascendant_mantle` | Maul's Ascendant Mantle | Dark | +600 | 8,000 | Elder training, opt-in |
| `elder_ben_luminous_mantle` | Ben Kenobi's Luminous Mantle | Light | +600 | 8,000 | Elder training, opt-in |

The Old Flurry Cultist Robe uses `object/tangible/wearables/robe/aurilia/old_flurry_cultist_robe.iff` and its `_f` variant. These are direct wearable templates with inherited stats. Reward odds, encounter scripts, trainers and entitlement checks remain with the host server.

## Optional art tools

**Twin Legacy** · `art/twin.py` is the original authoring study adapted for Blender 3.6 background mode. Install your own compatible `io_scene_swg` add-on with `swg_types` and `import_skt` available to Blender Python. Supply `appearance/skeleton/all_b.skt` and the four local `appearance/mesh/` L0 inputs `robe_jedi_dark_s04_m_l0.mgn`, `robe_jedi_dark_s04_f_l0.mgn`, `robe_s32_h1_m_l0.mgn` and `robe_s32_h1_f_l0.mgn`. Use a fresh output folder.

```sh
blender --background --python-exit-code 1 --python art/twin.py -- path/to/assets new-study
```

The study resets the background scene, layers the inner outfit and outer drape, builds the sash, belt, clasp and pouch, and saves a Blender project with preview renders. Exclude mannequins and studio geometry from garment exports. Fit the species variants, resolve occlusion, check the armature and reduced skeleton bindings at every detail level and validate mounted poses before producing game assets. The study is an editable starting point. This export has only had a Python syntax check for the Blender path.

**Elder palettes** · `art/cloth.py` provides `elder_tint(image, cloth)` for a Pillow diffuse image. Use `crimson` for the dark tabard and tunic, `blue` for light trim and leather, or `ivory` for light cloth. Preserve normal maps and regenerate mip levels with your texture tools.

**Aurilia** · `project_crest(texture, xyz, uv, triangles, crest)` in the same module projects your own RGBA insignia into a separate UV space. Use the expanded cloth material of a hood-down model in native scale. Apply the original shader to the first returned face set and a separate shader using the returned UVs and texture to the second. The projection assumes a negative-Z back and positive-Y height. Test at all detail levels. The original custom shoe-compatible arrangement and logo are absent.

## Deliberate omissions

No game meshes, art, skeletons, extracted tables, compiled resources, branded images, asset archives, server settings, account records or deployment tools are distributed. The default templates inherit your stock looks. Recreating custom appearances requires your own authorized assets, shader and appearance bindings, customization registration, species routing and slot checks. The builder leaves those client decisions to the host. It does not reproduce the original artwork or any stock asset.
