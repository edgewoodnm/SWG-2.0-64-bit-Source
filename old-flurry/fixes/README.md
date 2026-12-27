# Optional source changes

Each diff is independent. Run `git apply --check` with the path to the chosen patch from the appropriate checkout root. Inspect local differences and rebase deliberately. The included context belongs to the associated upstream project.

| File | Target and verification |
| --- | --- |
| [GCW map](guard-gcw-map.patch) | Client. Skip missing or incorrectly typed map controls. Check map tabs with and without optional planet buttons. |
| [Expertise menu](expertise-menu.patch) | Client. Check visibility for a profession with expertise trees at zero points and after leveling. |
| [Waypoints](waypoint-locomotion.patch) | Server. Check waypoint creation while piloting and ordinary command restrictions on the ground. |
| [Entertainer inspiration](inspiration.patch) | Server. Preserve matching skill modifiers only when the buff itself persists. Review your death flags, expiration and removal scripts first. |
| [Worn item ownership](owner.patch) | Server Java. Check owner validity before removing worn effects, including swaps and transfers. |

All five diffs passed a context check against local reference sources with whitespace tolerance. Build and exercise your branch separately. These patches are excluded from automatic staging.
