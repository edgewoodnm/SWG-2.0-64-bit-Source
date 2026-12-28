# Integrating the experimental player assistant

Use an isolated development environment and disposable test characters. You supply the engine, templates, data tables and matching build tools. The [NPC template](native/of_rannik.tpf) and [native invitation changes](native/rannik-invite.patch) describe the required engine contracts. Review them against your own branch. Keep the trial disabled until the native safeguards, Java scripts and client commands agree.

## Server and scene requirements

1. Build the six Java files in [src/script/old_flurry](src/script/old_flurry/) against the matching `script` and `script.library` APIs. Keep the package `script.old_flurry` and attachable name `old_flurry.qa_commando`. Exclude the synthetic classes in `tests/` and `drills/`.
2. Verify the creature, gear, weapons, Swoop, buffs, jewelry, skill modifiers and combat commands against your own content. Check the native group join and leave command constants. Follow the template, group service and command table sections below.
3. Restrict `qa_commando.inspect(String)` to authenticated staff. The method itself does not authenticate callers. The test host must explicitly set `enableRannikTrial=true` in the `GameServer` section. A missing setting leaves calls disabled. Player accounts need no elevated privileges.
4. On **each** supported scene, check `commands` for `Crew commands 8/8`, then `status` for `Offline` before requesting `standby`. Verify `availability` returns `Crew on call`. Scene activation is held in memory. Repeat after a process restart or script reload. Use `availability` for a later readiness check while groups are active.

The [outdoor map list](README.md#call-rannik) covers 13 scenes, including `kashyyyk_main`. Only scene names are used. This project contains no world content. An unknown scene must reject calls. A solo caller or group leader can request a companion on clear outdoor ground without a practice marker.

## Instance admission

Activate the same trial on `dungeon1` and `adventure1` for the five original heroic areas. On Mustafar the supported area names are `uplink_cave`, `old_republic_facility`, `decrepit_droid_factory`, `working_droid_factory`, `mustafar_droid_army`, `mustafar_volcano`, `sher_kar_cave` and `obiwan_crystal_cave`. Match the host's buildout name, authoritative controller and actual player list. The script reads the existing `locations` and `instance` libraries. It never issues keys, edits admission lists or requests movement for players. Custom encounter adapters and world data are omitted.

At a permitted doorway confirm pathfinding into and out of successive rooms. Try a locked door and an adjacent visible target. For instances, test different copies of the same map, denied entry, an absent member, a boss in the current room and loss of admission. Check that only Rannik leaves when a visit ends. A same-copy recall must find a legal landing spot.

Build the [player attack guard](native/PLAYER-SAFETY.md) alongside the invitation patch. Test the combat cursor, normal and special attacks, player-owned pets, area attacks, NPC damage and ordinary non-companion targets with regular accounts.


### Optional Tatooine practice range

Only staff range exercises use `rannikRangeX`, `rannikRangeZ` and `rannikRangeMarker` under `GameServer`. Leave these settings unset if you only need player invitations. To test the range, choose integer origin values within ±8,100 on flat, dry terrain. Use a unique static marker template under `object/static/` ending in `.iff`. The marker must sit 16 m west and 9 m north of the origin at the same height. Review the offsets and terrain checks in `qa_commando.devSite()` before enabling range exercises. A missing, duplicate or invalid marker blocks those exercises. Confirm that the target dummies have no player credit or loot path.

## Combat dependencies

Check your branch's `factions.IGNORE_PLAYER`, `setIgnorePlayer` and `ignorePlayer` implementations and the player and pet checks in the primary and area damage paths. Never grant general invulnerability. Verify NPC damage and test friendly healing separately. A targetable reticle alone cannot establish damage.

Check the cost and cooldown of `co_sh_3` (Heal 4, 1,150 action and 12 seconds) and `co_hw_dm_1` (343 action) in addition to both heavy attacks. The on-foot heal uses the combat engine and a shared one-second recovery. The companion owns its action recovery at 300 per second, capped at the pool limit and three seconds per update. Keep native regeneration disabled for this actor to avoid double gains. Check actual HP after the combat delay because acceptance can include a miss.

For automatic assist, compare the equipped weapon's `xp.WEAPON_TYPE` override and native weapon type with the weapon XP key used by the defender's credit script. The combat timestamp records the first hit. Check the same player's increasing weapon damage over a longer fight. Confirm that `getHate(victim, attacker)` increases while the NPC targets that victim. Keep the existing permission, visibility and NPC damage checks in place.

### Lava Cannon requirements

Check that `heavyweapons.getHeavyWeaponDotName` resolves a level 90 Heat weapon to the two rank-five rows below. Both wrappers use the two-second `co_dm_dot` recovery group. The NPC enforces this shared timer and the one-second global recovery even when the resolved command row has no cooldown.

| Ability | Resolved combat row | Action | Targets |
| --- | --- | ---: | --- |
| It Burns! | `co_hw_dot_fire_5` | 85 | One creature |
| Burn Down! | `co_ae_hw_dot_fire_5` | 180 | Target area of 5 m, restricted to two engaged creatures |

Both rows apply `co_hw_dot_fire_5`. Verify that the buff table gives 15 seconds and ten stacks. The engine owns hit rolls, resistance, stack expiry and damage. Check `buff.getBuffCaster`, `getBuffStackCount` and `getBuffTimeRemaining` against your server. The per-cast `no_proc` override relies on defender buffs resolving before the proc gate.

`CrewTravel` extends `script.systems.combat.combat_base`. Keep the virtual `getCombatDefenders` call in the immediate attack path. Burn Down! intersects the engine's validated list with a previously approved pair and rechecks both before the hit. If either is missing, cancel that cast. Never substitute unrestricted area dispatch.

### Verify combat behavior

Check all six Lava Cannon casts with your client's combat manager. The NPC uses `fire_1_single_light` for rank-one Focused Beam and `fire_1_single_medium` for the other five actions. The client supplies the projectile for the equipped weapon. Watch another client's view of the shooter, the bolt and the target during multiple shots. Verify status and damage separately. Load the updated crew and combat scripts together, since server loaders can separate classes in the same Java package.

After dismount, keep an eligible NPC selected and land regular weapon hits for 20 seconds without issuing Attack. Check for continuing fire after the first four seconds. Verify `co_riddle_armor` uses 200 action, a 13-second recovery, 75% weapon damage, zero added damage and the `armor_break` target buff. Check healing priority and compare the target's actual damage records with the status count.

Clear the selected target. Have an eligible hostile NPC attack a nearby groupmate on foot. Look for single-target defense after the NPC's threat rises, then check that Hold Fire stops further shots. Repeat with unchanged threat, a pet and a bystander. None should trigger a new defense.

## Crew template and native contract

The crew variant requires a registered server creature template named `object/creature/npc/base/of_rannik.iff`. Derive it from `object/creature/npc/base/human_base_male.iff` and reference `object/creature/player/shared_human_male.iff` as its shared template. Check your shared slot arrangements for `rider` and numbered passenger arrangements `rider1` through `rider7`. Compile and register with your own tools. The creature must remain a non-player NPC. Check inventory, reward and ownership behavior explicitly.

Adapt your branch's group implementation in `CreatureObject.cpp` and `CommandCppFuncs.cpp`. Limit the new behavior to this exact template, a non-player actor and the attached `old_flurry.qa_commando` script. Preserve the normal invitation, capacity and leadership checks.

- Refuse duplicate pending joins or a second group. After a successful native invite, queue the nonpersistent Java callback `ofCrewInvited` on the invited actor. Supply object references `leader` for the inviter and `party` for the current group. Preserve an invalid group reference for a solo inviter.
- At group join, require the command target to match the current inviter. Reserve that inviter as pending before dispatch. Check it again on the completion path and clear pending state on failure or cancellation. Reject stale replies and any change in actor eligibility.
- Leave roster membership to the normal group service. Do not fabricate a successful arrival in Java or relax unrelated NPC, player or vehicle rules. Without the callback and native safeguards, keep crew mode off.

## Server command table

Keep a copy of your effective client and server tables. Confirm each existing command resolves exactly once across the loaded command tables. In the server's effective `datatables/command/command_table.iff`, fill two **empty** string cells per existing row. This changes 14 cells across seven rows. Review any existing handler or override before integrating.

| Existing command names | Set `scriptHook` | Set `tempScript` | Preserve native dispatch |
| --- | --- | --- | --- |
| `invite` | `cmdRannikInvite` | `old_flurry.CrewTravel` | `cppHook=groupInvite`, `failScriptHook=cmdInviteFail`, `targetType=2` |
| `groupChat`, `groupSay`, `gsay`, `gtell`, `g`, `gc` | `cmdRannikGroupChat` | `old_flurry.CrewTravel` | `cppHook=groupChat`, `targetType=0` |

Keep every other existing cell intact. The named invitation handler accepts an exact, untargeted Rannik request and yields to matching human names. It reserves the party and queues the native invite on the next NPC tick. The group handler returns `SCRIPT_CONTINUE` so human messages still use native chat. Test each alias in your client. A client that sends room messages directly can bypass these server command rows.

Separately, append the eight new actions with the [row merger](commands/rows/) on the server. The [client resource merger](commands/assets/) applies the same additions to the client's own table. For a fresh build, pass the original client table to that merger without appending any commands first. Keep the 14 existing-row edits on the server only. Check the new names, script hooks and visibility in both layers, including persistent overrides. Reversing the eight additions and 14 edits on the server should reproduce its original bytes.

## Client integration and replies

For a new installation, pair the [native browser and reply patch](commands/native/) with the tab, localized names, descriptions, styles and icons from the [client resource merger](commands/assets/). The command browser selects rows by the `ai` display group. Follow the asset guide for seven-command upgrades.

For an existing eight-command client, [ai_tooltips.py](commands/assets/ai_tooltips.py) updates only the English descriptions of Invite Rannik and Warp to Me. Supply the effective `string/en/cmd_d.stf` bytes. Confirm the [reverse operation](commands/assets/README.md#existing-eight-command-installations) restores the original exactly. Verify priority, unchanged command IDs and all other strings. This description update needs no new native code, command rows or icons. Pair it with the updated server logic.

Only the current leader of the verified party can give orders. Spatial orders require line of sight within 12 m. Address Rannik by name for a new conversation. Recognized follow-up phrases work for 30 seconds. Dismiss and recall always require a name when spoken. The script sends fixed responses to each eligible human member. The patched client displays the labeled personal response in its Group channel while grouped. The NPC has no chat account.

## Trial commands

Pass one lowercase action to `inspect` through an authenticated staff tool. A scene can contain several independent parties.

| On each supported scene | Effect |
| --- | --- |
| `commands` | Check the eight registered command ranges. Check hooks and UI separately. |
| `availability` | Read `Crew on call` or `Crew paused` without choosing an actor. |
| `status` | Read idle status, a single actor's state, a count of active actors or a refusal. |
| `last` | Read the scene's latest crew outcome. This is a shared summary. |
| `standby` | Allow requests when the trial is enabled and the scene is idle. |
| `off` | Stop new calls on this scene and request cleanup for every local companion. Verify dismounts and roster removal. |

| Optional Tatooine range | Effect |
| --- | --- |
| `heavy`, `frontman`, `grenadier` | Start a practice exercise on a validated range. |
| `crew`, `crew-heavy`, `crew-frontman`, `crew-grenadier` | Prepare a standing companion for a nearby invitation and enable calls on that scene. The default is heavy. |
| `pause`, `resume` | Pause or resume a single practice exercise. Pausing a crew retires it. |

## Verify on your own server

1. Test an ordinary solo player and then an existing group with room. Use the AI toolbar button and the untargeted `/invite Rannik` in separate sessions. Check that only confirmed membership enables control. Try a nonleader, a full party, a split party, an interior and a submerged landing. Confirm ordinary player invitations still work.
2. Have two nearby leaders call at the same time. Verify each party gets one distinct actor, a repeated invite adds none, and orders, acknowledgements, recall and dismissal stay with the issuing leader. Add and remove a player on foot and during a ride. Transfer leadership. Verify the same companion remains and obeys only the new leader. Check that the other party remains intact.
3. Exercise a server authority handoff while waiting for a join and again while grouped. Check that the script retains the original reservation and resumes one update stream after authority returns. Ensure an unrelated party can still call. Test a staff stop during the handoff.
4. Test all eight toolbar actions, number keys, one spatial reply and one Group reply per eligible recipient. Verify an outsider gets no party response. Recall the actor on foot, then try a moving vehicle, a seated companion, combat, blocked ground and a second request within 15 seconds. Only a successful recall should move Rannik. No human moves and no second join occurs.
5. Park an eligible multi-seat vehicle within 5 m. Verify the human driver still owns the driver slot and the passenger's numbered seat matches Rannik's mount reference. Observe a moving ride from another client. Dismount and reboard. Try a second driver with an available seat when the leader's vehicle is full.
6. Try a full vehicle alone or pull away beyond boarding range. Check for a temporary Swoop after roughly four seconds, a 4–6 m follow distance and cleanup after dismount, dismissal or logout. Verify the player's vehicle and datapad are unchanged.
7. Keep the party outdoors during a long ride. Try entering an interior separately. Before changing planets, dismiss Rannik and regroup at the destination for a fresh call. Test the optional standing range companion separately by targeting him with `/invite` while the initial party is within 80 m of the range.
8. Check renewal before 30 minutes for confirmed active groups and test `off` separately. Wait for the roster and seats to clear. Investigate any stranded actors, equipment, vehicle references or reward claims before repeating.

### Lair, assignment and casualty checks

* The only new runtime dependencies are stock script bindings and object records. Check `systems.npc_lair.npc_lair`, `systems.npc_lair.lair_destruct`, `systems.combat.credit_for_kills`, `poi.baseObject`, `npc_lair.target` and `spawning.target` in the local branch. Preserve both engine attack checks. Never enable targeting through the template path alone.
* Check a wild lair, a neutral camp power objective, another player's mission, a faction banner and an ordinary house. Confirm only eligible targets take damage. Verify mission credit and normal defender waves through the game. Check that Hold Fire stops the next shot.
* In an existing party of two humans, assign the escort with `/aiGuard target`. Test addressed Spatial speech separately, including when the intended target and visible selection differ. Verify personal weapon damage, permissions and current leader control. Use Follow to clear the assignment.
* Incapacitate the leader during a fight. Observe the existing target, then the survivor's fight, and finally an incoming NPC whose primary target is that survivor and whose incoming hate value rises. Test steady hate, loss of sight and a wipe. Recheck the restored leader. Damage tracking and fallbacks rely on local authoritative objects. The script neither promotes a member nor revives anyone.

### Passenger and PvE checks

* Call a skiff through a player's own control device. On the reference server this sets `vehicularTestBed` on the vehicle and `ai.pet.trainedMount` on its device. The vehicle can lack the `ai.pet` script. Verify that an unmarked vehicle without that script still fails, as does a marked vehicle without the required mount training.
* Before inviting, test a nonlethal ground impact nearby. An idle combat flag should temporarily prevent acceptance without removing the actor. Wait for combat to clear, then invite the same actor. Check `last` if he disappears.
* Block the route to a parked skiff for at least 18 seconds. After three stalled movement checks the companion should pause for five seconds, then retry on foot. Bring a permitted vehicle into range during the pause. Rannik should still check its passenger seats each tick.
* Start a short PvE fight on foot after the roster confirms membership. Select an independent hostile NPC, stay near Rannik and land repeated weapon hits. Status should count accepted attacks. Confirm actual health loss and check the combat log separately. Switch to a corpse and walk away while still flagged. He should follow without shooting. A pending invite still requires an idle party. PvP, a changed roster, entering an interior or changing planets can still end the trial.
* Press Hold Fire, Guard, Follow and Status in quick succession. Check the four replies and no further attacks. Resume with `/aiHoldFire resume` or say “Rannik, weapons free” nearby. A second player and an unaddressed remark must never release the hold.
* Test `/aiAttack` from a fresh party against one undamaged, attackable NPC. Try a second target without reissuing the command. Check that fire stays on the original NPC and that death, lost permission or Hold Fire cancels it. Break sight or range for two seconds and expect a pause followed by fire on the same target. Repeat for more than five seconds and expect cancellation. Neither case should extend the 30-second deadline. Try a nonleader, a pet, a friendly target and a player. Confirm no combat starts. Verify dismounts and the immediate re-use of Hold Fire. Test the previous seven commands and a seven-to-eight table upgrade.
* Check `co_hw_dm_6` and `co_hw_dm_crit_6` in your command, combat and skill tables. Confirm that the engine supplies per-call copies and handles action charges. Verify single-target fire on an explicit order, no passenger shots and normal reward behavior. A high NPC share can cost the player credit.
* For automatic assist, land weapon hits on two hostile creatures within five meters of each other. Keep one selected while the second attacks you. Verify Burn Down! on the pair with a third untouched creature, pet and player nearby. Move the second enemy out of range and verify It Burns! on the primary. Compare Status to the actual defender buff. After Hold Fire, check that new casts stop while the existing effect runs out.
* Repeat as the driver with Rannik seated. He can stay aboard while the driver fights if the game still permits the ride. If combat prevents Rannik himself from riding, verify that only his numbered seat clears and that he boards again after combat. A stale seat must clear before another boarding attempt.

To revert, end the trial, confirm cleanup, remove the opt-in setting and restore the previous scripts, template registry, command tables, client resources and native builds together. Include any startup overrides in that restore.
