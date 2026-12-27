# Equipment, rewards and supplies

See [master_item.json](master_item.json) for 148 individual item records and [templates.json](templates.json) for source mappings. A static item ID and an object template are different entry points. Use the static item system for sets, consumables and other items with per-row scripts or creation variables.

- [Gear](GEAR.md) covers 24 five-piece jewelry sets and nine composite armor slots. Use the builder to derive stats, set bonuses and equipment appearances from your own baseline.
- [Item scripts](script/item/) cover the two equipment containers, ten unlock scrolls, Jedi training and the token box. The level 90 holocron calls the engine's auto-level script. Scrolls depend on existing access and quest APIs. No encounter content ships here.
- [Supporting scripts](script/old_flurry/) include the resource deed, tradeable token transition, Krayt defense and the medical and officer terminals. The token transition is optional for servers with legacy stacks. Review the exact name, version and scripts before enabling it. Never run a bulk conversion.
- Familiar deed templates reference existing creature and controller definitions. Supply the five pet definitions and appropriate buff tables. Connect the defense helper only once in your damage calculation. The mining droid's creature key uses the additional `_familiar` suffix.
- The standalone ice crystal uses two small item repair scripts. Verify tuning, color and the frozen blade effect on an isolated character. The generator and its deed need local template implementations.

The [dependency list](../contents/items.json) distinguishes server, client and shared resources. Entries marked `source` come from project templates. Entries marked `adapted` are portable overrides derived from project fields. Review inherited values such as collision, appearance and trade behavior. An entry marked `local donor` requires your own source or generator. Merge [labels](strings.json) by file and key. Check item use, full inventory, relogging, trade restrictions and consumption on failure.
