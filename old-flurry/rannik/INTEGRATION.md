# Bringing up a private trial

Use an isolated development scene and disposable test characters. This is source for integration. You supply the engine, templates, data tables, build tools and a trusted staff console. The [invitation diff](native/rannik-invite.patch) and [NPC template](native/of_rannik.tpf) are optional development sources. Supply your own base engine and game assets.

## Script and scene

1. Build the six Java files in `src/script/old_flurry` against your matching `script` and `script.library` APIs. Keep the package `script.old_flurry` and attachable script name `old_flurry.qa_commando`. Do not install the doubles from `tests` or any `drills` classes.
2. Review `qa_commando.devSite()`. As shipped it checks Tatooine, the test site near (3860, -4740), the `object/static/structure/general/of_dev_steps.iff` marker and terrain. The expected actor origin is (3876, -4749), using horizontal world coordinates. Supply your own uniquely identifiable test marker and adapt the site checks and routes together if needed. Keep the scene and terrain guards.
3. Check your own database of game content against the template constants, command names, skill modifiers, jewelry sets, buffs and expertise in the source. Verify the target dummy has no player loot or credit path. Match the group join and leave command constants to the target engine. Check the Legacy tables before attempting that mode.
4. Expose `qa_commando.inspect(String)` only through an authenticated staff tool in this scene. The Java method provides no operator authentication. Explicitly set `enableRannikTrial=true` under `GameServer` on this test server only when ready. A missing setting disables startup.

## Crew template and native contract

The crew variant requires a registered server creature template named `object/creature/npc/base/of_rannik.iff`. Derive it from `object/creature/npc/base/human_base_male.iff` and reference `object/creature/player/shared_human_male.iff` as its shared template. Check your shared slot arrangements for `rider` and numbered passenger arrangements `rider1` through `rider7`. Compile and register with your own tools. The creature must remain a non-player NPC. Check inventory, reward and ownership behavior explicitly.

Adapt your branch's group implementation in `CreatureObject.cpp` and `CommandCppFuncs.cpp`. Limit the new behavior to this exact template, a non-player actor and the attached `old_flurry.qa_commando` script. Preserve the normal invitation, capacity and leadership checks.

- Refuse duplicate pending joins or a second group. After a successful native invite, queue the nonpersistent Java callback `ofCrewInvited` on the invited actor. Supply object references `leader` for the inviter and `party` for the current group. Preserve an invalid group reference for a solo inviter.
- At group join, require the command target to match the current inviter. Reserve that inviter as pending before dispatch. Check it again on the completion path and clear pending state on failure or cancellation. Reject stale replies and any change in actor eligibility.
- Leave roster membership to the normal group service. Do not fabricate a successful arrival in Java or relax unrelated NPC, player or vehicle rules. Without the callback and native safeguards, keep crew mode off.

## Trial commands

Pass one lowercase action to `inspect`. These are staff actions, not player chat commands.

| Action | Effect |
| --- | --- |
| `heavy`, `frontman`, `grenadier` | Start a range session |
| `legacy-heavy`, `legacy-frontman`, `legacy-grenadier` | Start the bounded rehearsal if the route matches |
| `crew`, `crew-heavy`, `crew-frontman`, `crew-grenadier` | Start one group and passenger trial. The default is heavy. |
| `status` | Read the current state or refusal |
| `last` | Read the last crew stop reason, if available, until the next trial or script reload |
| `pause`, `resume` | Suspend or resume a non-crew trial. Pausing crew retires it. |
| `off` | Request cleanup. Confirm dismount and roster removal before restarting. |

## Verify on your own server

1. Start with `status`. Launch `crew` and confirm one labeled NPC. Have a nearby, out-of-combat solo player or group leader target him and use `/invite`. Wait for the real roster to show him. A second inviter must fail.
2. Stay within 80 m of the site. Park a permitted, working multi-seat vehicle within 5 m of him in clear view. Keep the driver seated and leave a numbered seat free. Check `status` before moving.
3. Verify the same human still owns the driver slot, the NPC occupies a numbered passenger slot, and the NPC's mount reference points back to that vehicle. Drive a short distance and check another client's view. A nearby NPC following on foot is a failed test.
4. Repeat with a full vehicle, permission denied, a leader change and combat. Check for refused boarding, stale reservations, group combat on hold and any impact on other passengers. Check ordinary player invites as a regression test.
5. Request `off` and wait for the roster and seat to clear. If cleanup stalls, inspect the group and mount before removing anything. Confirm no stranded NPCs, items, loot claims or player changes. Trials expire after 30 minutes. Check expiry independently.

### Passenger and PvE checks

* Call a skiff through a player's own control device. On the reference server this sets `vehicularTestBed` on the vehicle and `ai.pet.trainedMount` on its device. The vehicle can lack the `ai.pet` script. Verify that an unmarked vehicle without that script still fails, as does a marked vehicle without the required mount training.
* Before inviting, test a nonlethal ground impact nearby. An idle combat flag should temporarily prevent acceptance without removing the actor. Wait for combat to clear, then invite the same actor. Check `last` if he disappears.
* Block the route to a parked skiff for at least 18 seconds. After three stalled movement checks the companion should pause for five seconds, then retry on foot. Bring a permitted vehicle into range during the pause. Rannik should still check its passenger seats each tick.
* Start a short PvE fight immediately after the roster shows Rannik. He should pause travel and retain his group. An invitation that has yet to reach the group service still requires an idle party. PvP, a changed roster or leaving the trial area can still end the trial.
* Repeat as the driver with Rannik seated. He can stay aboard while the driver fights if the game still permits the ride. If combat prevents Rannik himself from riding, verify that only his numbered seat clears and that he boards again after combat. A stale seat must clear before another boarding attempt.

To revert, end the trial, confirm cleanup, remove the opt-in setting and restore your previous script package, template registry and native build together. Keep your own rollback copies before integration.
