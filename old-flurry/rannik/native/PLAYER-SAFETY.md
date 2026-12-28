# Player protection for the Rannik companion

[The PvP patch](rannik-pvp.patch) applies to the server's normal and battlefield attack rules. Both the attack command and the client’s attackable flag use these rules. The guards apply in both directions between a player and the exact nonplayer server template `object/creature/npc/base/of_rannik.iff`. Pet rules pass the master's identity into the same checks.

Other creatures still follow ordinary combat rules. Rannik can take NPC damage. Keep the Java player filter for splash damage and indirect effects. Group admission, healing eligibility, invitations and loot rules are separate.

## Offline check

Run `python -I -B test_rannik_pvp.py` from this folder with a C++17 compiler on PATH. The test extracts the added lines directly from the patch. Its 324 synthetic cases cover players, Rannik, pets, wild creatures, unrelated templates, null names and both previous outcomes. It simulates pet ownership and previous decisions. It does not run a real server or validate client display.

## Integration

In a server checkout containing `src/engine/server/library/serverGame/src/shared/pvp/`, run `git apply --check` with the path to this patch. Review both changes alongside any local rules, apply them and rebuild the game server. Retain the matching invitation hook and Java filters. No client template or launcher change is needed for these two rule changes.

Use an ordinary account to check that Rannik remains selectable for group commands with no attack affordance. Try an explicit attack, a player pet command and area damage, both in and out of the group. Confirm that a nearby hostile NPC can still deal damage to Rannik, that he can fight back, and that other NPCs remain attackable.
