# Instant travel vehicles

The two pickups share [the terminal script](script/terminal/old_flurry_itv.java) and [the player handler](script/player/old_flurry_itv_call.java). Both use the same ten saved destinations. The two deeds grant distinct commands.

| Pickup | Grant this item | Command |
| --- | --- | --- |
| Jedi Starfighter | `object/tangible/deed/vehicle_deed/old_flurry_itv_deed.iff` | `callforoldflurryitv` |
| Imperial Starfighter | `item_itv_deed_imperial_star_fighter` | `callforimperialstarfighteritv` |

1. Stage the [server and shared templates](templates.json) and compile both scripts. The deeds depend on your shared Snowspeeder deed and the inherited instant travel classes. Check the [asset list](../contents/travel.json).
2. In your command table, duplicate the row identified by `donor` in [commands.json](commands.json) for each command. Apply every named change in that entry. Preserve other fields and the original row. Check both command names and script hooks for collisions. Compile for both sides.
3. Merge the Imperial [static item](master_item.json) and [English strings](strings.json) by key. Bind compatible local command icons. Verify registration in the command browser and persistence after character reload.
4. Test each deed with a fresh character. Redeem twice, save two outdoor locations, rename or overwrite a slot, travel, relog and use the other pickup. Exercise combat, indoors, mounted, blocked travel and active pickup cases. Confirm refusal preserves the deed on duplicate unlock. Check the Imperial pickup scale against your installed model.

Only items and pickup behavior are supplied. Choose your own distribution method.
