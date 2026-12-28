# Bringing up a private trial

Use an isolated development scene and disposable test characters. This is source for integration. You supply the engine, templates, data tables, build tools and a trusted staff console. The [invitation diff](native/rannik-invite.patch) and [NPC template](native/of_rannik.tpf) are optional development sources. Supply your own base engine and game assets.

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

## Script and scene

1. Build the six Java files in `src/script/old_flurry` against your matching `script` and `script.library` APIs. Keep the package `script.old_flurry` and attachable script name `old_flurry.qa_commando`. Do not install the doubles from `tests` or any `drills` classes.
2. Review `qa_commando.devSite()`. As shipped it checks Tatooine, the test site near (3860, -4740), the `object/static/structure/general/of_dev_steps.iff` marker and terrain. The expected actor origin is (3876, -4749), using horizontal world coordinates. Supply your own uniquely identifiable test marker and adapt the site checks and routes together if needed. Keep the scene and terrain guards.
3. Check your own database of game content against the template constants, command names, skill modifiers, jewelry sets, buffs and expertise in the source. Verify the target dummy has no player loot or credit path. Match the group join and leave command constants to the target engine. Check the Legacy tables before attempting that mode.
4. Expose `qa_commando.inspect(String)` only through an authenticated staff tool on your test scenes. The Java method provides no operator authentication. Explicitly set `enableRannikTrial=true` under `GameServer` on this test server only when ready. A missing setting disables startup.

### Optional outdoor Mustafar trial

With the server opt-in set, check `status` on Mustafar. When it returns `Offline`, issue `standby` there and confirm `Crew on call`. Repeat after a process restart or script reload. The Tatooine marker, standing crew, dummies and Legacy route remain on Tatooine. Mustafar allows only local on-demand invitations and the staff actions `status`, `standby`, `last` and `off`. Each game process holds its own reservation. Party membership never transfers across planets.

Use a clear outdoor site and keep every human on the same planet. Check that a split party, interior, restricted destination or submerged landing fails safely. Repeat the invitation after dismissing on the previous planet. Verify actual group membership before giving orders.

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

Separately, append the eight new actions with the [row merger](commands/rows/) on the server. The [client resource merger](commands/assets/) applies the same additions to the client's own table. Run it against an original client table, without pre-appending the commands. Keep the 14 existing-row edits on the server only. Check the new names, script hooks and visibility in both layers, including persistent overrides. Reversing the eight additions and 14 edits on the server should reproduce its original bytes.

## Client integration and replies

Build the [native browser and reply patch](commands/native/) and supply the matching tab, localized names, help, styles and icons from the [client resource merger](commands/assets/). The command browser selects rows by the `ai` display group. If adding Warp to Me to a client already built with this patch, the same native code supports the extra row.

Only the original leader of the verified party can give orders. Spatial orders require line of sight within 12 m. Address Rannik by name for a new conversation. Recognized follow-up phrases work for 30 seconds. Dismiss and recall always require a name when spoken. The script sends fixed responses to each eligible human member. The patched client displays the labeled personal response in its Group channel while grouped. This does not create a chat account for the NPC. Acknowledging Legacy or heroic content does not start it.

## Trial commands

Pass one lowercase action to `inspect` through an authenticated staff tool.

| Action | Effect |
| --- | --- |
| `heavy`, `frontman`, `grenadier` | Start a range session |
| `legacy-heavy`, `legacy-frontman`, `legacy-grenadier` | Start the bounded rehearsal if the route matches |
| `crew`, `crew-heavy`, `crew-frontman`, `crew-grenadier` | Start one group and passenger trial. The default is heavy. |
| `status` | Read the current state or refusal |
| `last` | Read the last crew stop reason, if available, until the next trial or script reload |
| `pause`, `resume` | Suspend or resume a non-crew trial. Pausing crew retires it. |
| `off` | Request cleanup and suppress on-demand calls in this process. Confirm dismount and roster removal. |
| `standby` | Allow calls again when the site is valid and no actor is active. A successful staff crew start also enables calls. |

## Verify on your own server

1. Start with `status`. Launch `crew` and confirm one labeled NPC. Have a nearby, out-of-combat solo player or group leader target him and use `/invite`. Wait for the real roster to show him. A second inviter must fail.
2. Keep the initial local party within 80 m of the site. Park a permitted, working multi-seat vehicle within 5 m of him in clear view. Keep the driver seated and leave a numbered seat free. Check `status` before moving.
3. Verify the same human still owns the driver slot, the NPC occupies a numbered passenger slot, and the NPC's mount reference points back to that vehicle. Drive a short distance and check another client's view. A nearby NPC following on foot is a failed test.
4. Repeat with a full vehicle and a second driver offering a seat. Verify the passenger seat wins. Then try a full vehicle alone and a moving vehicle beyond boarding range. Expect a personal Swoop after roughly four seconds. Check the driver slot, 4–6 m follow distance, turns and cleanup on dismount, dismissal and logout. Confirm the player's vehicle and datapad stay unchanged. Test permission refusal, combat and leader changes separately.
5. Once seated, drive past 80 m and 575 m, still outdoors on Tatooine. Dismount, check that Rannik resumes following, then reboard. Verify that a passenger in a second party vehicle retains the original seat as the convoy spreads out. Check cleanup when a member enters a building or leaves Tatooine.
6. Try `/invite Rannik` with no target from open ground and the Invite Rannik toolbar action in a separate session. Verify there is no arrival until actual membership. Try another group and a nonleader. Test all eight toolbar actions, number keys, one spatial reply, one Group reply per recipient, and a silent outsider.
7. Use Warp to Me with Rannik on foot and the party out of combat. Confirm a clear landing beside the leader, no human movement and no new join. Retry within 15 seconds, with a moving vehicle, while Rannik is seated, during combat and with blocked ground. Each attempt should leave him in place.
8. Request `off` and wait for the roster and seat to clear. If cleanup stalls, inspect the group and mount before removing anything. Confirm no stranded NPCs, items, loot claims or player changes. Trials expire after 30 minutes. Check expiry independently.

### Lair, assignment and casualty checks

* The only new runtime dependencies are stock script bindings and object records. Check `systems.npc_lair.npc_lair`, `systems.npc_lair.lair_destruct`, `systems.combat.credit_for_kills`, `poi.baseObject`, `npc_lair.target` and `spawning.target` in the local branch. Preserve both engine attack checks. Never enable targeting through the template path alone.
* Check a wild lair, a neutral camp power objective, another player's mission, a faction banner and an ordinary house. Confirm only eligible targets take damage. Verify mission credit and normal defender waves through the game. Check that Hold Fire stops the next shot.
* In an existing party of two humans, assign the escort with `/aiGuard target`. Test addressed Spatial speech separately, including when the intended target and visible selection differ. Verify personal weapon damage, permissions and original leader control. Use Follow to clear the assignment.
* Incapacitate the leader during a fight. Observe the existing target, then the survivor's fight, and finally an incoming NPC whose primary target is that survivor and whose incoming hate value rises. Test steady hate, loss of sight and a wipe. Recheck the restored leader. Damage tracking and fallbacks rely on local authoritative objects. The script neither promotes a member nor revives anyone.

### Passenger and PvE checks

* Call a skiff through a player's own control device. On the reference server this sets `vehicularTestBed` on the vehicle and `ai.pet.trainedMount` on its device. The vehicle can lack the `ai.pet` script. Verify that an unmarked vehicle without that script still fails, as does a marked vehicle without the required mount training.
* Before inviting, test a nonlethal ground impact nearby. An idle combat flag should temporarily prevent acceptance without removing the actor. Wait for combat to clear, then invite the same actor. Check `last` if he disappears.
* Block the route to a parked skiff for at least 18 seconds. After three stalled movement checks the companion should pause for five seconds, then retry on foot. Bring a permitted vehicle into range during the pause. Rannik should still check its passenger seats each tick.
* Start a short PvE fight on foot after the roster confirms membership. Select an independent hostile NPC, stay near Rannik and land repeated weapon hits. Status should count accepted attacks. Confirm actual health loss and check the combat log separately. Switch to a corpse and walk away while still flagged. He should follow without shooting. A pending invite still requires an idle party. PvP, a changed roster, entering an interior or leaving Tatooine can still end the trial.
* Press Hold Fire, Guard, Follow and Status in quick succession. Check the four replies and no further attacks. Resume with `/aiHoldFire resume` or say “Rannik, weapons free” nearby. A second player and an unaddressed remark must never release the hold.
* Test `/aiAttack` from a fresh party against one undamaged, attackable NPC. Try a second target without reissuing the command. Check that fire stays on the original NPC and that death, lost permission or Hold Fire cancels it. Break sight or range for two seconds and expect a pause followed by fire on the same target. Repeat for more than five seconds and expect cancellation. Neither case should extend the 30-second deadline. Try a nonleader, a pet, a friendly target and a player. Confirm no combat starts. Verify dismounts and the immediate re-use of Hold Fire. Test the previous seven commands and a seven-to-eight table upgrade.
* Check `co_hw_dm_6` and `co_hw_dm_crit_6` in your command, combat and skill tables. Confirm that the engine supplies per-call copies and handles action charges. Verify single-target fire on an explicit order, no passenger shots and normal reward behavior. A high NPC share can cost the player credit.
* For automatic assist, land weapon hits on two hostile creatures within five meters of each other. Keep one selected while the second attacks you. Verify Burn Down! on the pair with a third untouched creature, pet and player nearby. Move the second enemy out of range and verify It Burns! on the primary. Compare Status to the actual defender buff. After Hold Fire, check that new casts stop while the existing effect runs out.
* Repeat as the driver with Rannik seated. He can stay aboard while the driver fights if the game still permits the ride. If combat prevents Rannik himself from riding, verify that only his numbered seat clears and that he boards again after combat. A stale seat must clear before another boarding attempt.

To revert, end the trial, confirm cleanup, remove the opt-in setting and restore the previous scripts, template registry, command tables, client resources and native builds together. Include any startup overrides in that restore.
