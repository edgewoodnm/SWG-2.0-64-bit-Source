# Optional source changes

## Windows x64 client updates

Start with the [original SWG 2.0 client](../../client/) by Malakai (Final). The two updates below target different files at the same baseline. Test each against the original source and apply both to your build checkout if desired.

- [Running animation](running-animation/) includes Final's high-FPS fix, adapted and tested by Old Flurry for client 0.1.14.
- [Client stability](client-stability/) offers the original 0.1.19 changes for graphics, recovery, manual flight and settings. Select `--live` for 0.1.20 or `--dev-qa` for 0.1.27 to include the toolbar shutdown and Windows focus fixes.
  For [Xbox and PS5 controls](client-stability/Gamepads.md), choose `--live-controllers` for Live 0.1.21 or `--controllers` for Dev QA 0.1.28. DualSense support is experimental.
  Select `--craft-survey` for Dev QA 0.1.29 with [crafting and survey recovery](client-stability/CraftSurvey.md).

Dev QA 0.1.31 adds an independent [HoloNet waypoint lookup](client-stability/holonet/) for local chat. The public example uses fictional destinations.

See the experimental [Dev QA 0.1.32 client update](client-stability/dev-0.1.32/) for the next set of optional changes and tests.

The [Dev QA 0.1.33 login recovery overlay](client-stability/dev-0.1.33/) extends the 0.1.32 toolbar fixes. It includes an offline replay for returning from character selection.

The repository preserves the upstream client bundle. These optional changes ship as source and tests. They do not install themselves when you fetch the bundle.

## Individual patches

Each diff is independent. Run `git apply --check` with the path to the chosen patch from the appropriate checkout root. Inspect local differences and rebase deliberately. The included context belongs to the associated upstream project.

| File | Target and verification |
| --- | --- |
| [GCW map](guard-gcw-map.patch) | Client. Skip missing or incorrectly typed map controls. Check map tabs with and without optional planet buttons. |
| [Expertise menu](expertise-menu.patch) | Client. Check visibility for a profession with expertise trees at zero points and after leveling. |
| [Waypoints](waypoint-locomotion.patch) | Server. Check waypoint creation while piloting and ordinary command restrictions on the ground. |
| [Entertainer inspiration](inspiration.patch) | Server. Preserve matching skill modifiers only when the buff itself persists. Review your death flags, expiration and removal scripts first. |
| [Worn item ownership](owner.patch) | Server Java. Check owner validity before removing worn effects, including swaps and transfers. |

All five diffs passed a context check against local reference sources with whitespace tolerance. Build and exercise your branch separately. These patches are excluded from automatic staging.

## Missing character titles

[titles.py](titles.py) implements the 40 Old Flurry title mappings from the December 26 client update. Supply your own decoded `string/en/skl_t.stf` labels and the title keys enabled in your skill table to `additions(labels, enabled_titles)`. Merge just the returned keys into a copy with your string table editor, keeping existing entries and IDs. The helper uses English prefixes. Localize them if needed. The corresponding skills must already exist on the server.

Run `python -B test_titles.py` here. The tests use artificial labels. In game, check a character with a Classic or Legacy title from another character's view and confirm that a pre-existing title still displays correctly.
