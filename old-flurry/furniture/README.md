# Furniture, usable stations and seasonal decorations

Find a display name or template in [the catalog](../CATALOG.md). [Template records](templates.json) also cover helpers such as hidden seats that do not have a static item row.

- [Editable model generators](art/) cover 80 designs and studies. [Native geometry](geometry/) contains 75 original designs with two mesh levels, appearance wrappers and detail descriptors. The collections overlap. The [material list](geometry/catalog.json) identifies 46 shader bindings to supply or replace. Inspect the 20 repaired mesh normals in game.
- [Server templates](server/) bind scripts. [Shared templates](shared/) supply matching client references. The `qa` package name is retained for the original furniture handlers. Supply appropriate seating definitions and your own permitted jukebox tracks. Television panels and test consoles are decorative here. No playback media or administrative hooks are supplied. Five Slave I furniture pieces use simple replacement labels.
- Stage with `python -B stage.py --only furniture --only items --out ../furniture-review` from the parent directory for the medical and officer stations. Review costs, buff definitions, payment callbacks and refund behavior before enabling them. The Christmas gift is a standalone container. Its original claim service is outside scope.
- [Item records](master_item.json) and [English strings](strings.json) are additions for key-based merges. Two Halloween paintings are reference-only. Additional city decorations, Rebel variants and seasonal items may require your own artwork. See [the dependency list](../contents/furniture.json).

Test placement, rotation, retrieval, interaction distance, overlapping seats and camera behavior. Walk across both model detail thresholds. Check that actors and decorative objects survive a saved restart before allowing placement in occupied buildings.
