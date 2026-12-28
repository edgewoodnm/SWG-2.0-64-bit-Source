# Rannik development log

Rannik is an experimental server-side Commando. Follow [changes to this folder](https://github.com/edgewoodnm/SWG-2.0-64-bit-Source/commits/main/old-flurry/rannik/) for the implementation history. Each update should distinguish offline checks, server observations and remaining work.

## December 28, 2026

### Joining an active party · experimental

A player reported losing Rannik as soon as another human joined. The invitation used a fixed list even after the native join completed. The fixed list now protects the pending invite. Once confirmed, the same party can change members or promote another eligible leader without losing Rannik. The timer renews for active groups. A departed guard target clears the assignment. Remote members cannot command an escort.

[Party tests](tests/PartyLifecycleTest.java) cover the first human joining a solo leader and Rannik, later joins, combat, rides, admitted instances, leadership transfer, remote players and dismissal. Recheck all of these on ordinary accounts, especially the timing of a second invitation.

### Doorways, instance recall and combat targeting · experimental

**Player reports.** A starport transition removed the companion. A player could initiate an attack on Rannik even though he took no damage.

**Changes.** Follow now uses permitted door paths. Invite and Warp to Me can request a local escort after the party enters a supported instance. Each escort is bound to one controller. Cross-room shots and commands from another copy are rejected. The companion-specific native guard checks player attack eligibility in both directions. Ordinary NPC combat is preserved. Only the two relevant help entries changed. The portable version excludes custom encounters and world content.

**Offline tests.** The portable Java suite passed 6,897 assertions including portal movement, permissions, admission and revocation for 13 stock areas, and same-copy boss checks. The two native attack guards passed 324 synthetic cases. An ordinary account still needs to verify the cursor, single-target and area attacks, NPC damage, actual doors, encounter transitions and cleanup. No full run is claimed.

### Outdoor player assistance and separate parties · experimental

**What changed.** A solo player or group leader can call Rannik on any of [13 supported outdoor maps](README.md#call-rannik). Each group can have one companion. Two parties can use different Ranniks on the same planet. Orders, recall, chat and dismissal use the issuing leader's reservation. A later revision keeps a confirmed assignment through teammate changes and hands control to the current eligible leader. A temporary loss of server authority pauses the affected actor's update and retains its reservation.

**Portable source.** The trial requires explicit host opt-in and per-scene activation. The optional practice range takes host-supplied settings and is independent of player invitations. Existing eight-command clients can update just the two English help strings with the [reversible helper](commands/assets/ai_tooltips.py). The source project excludes game packages and shared data tables.

**Offline verification.** The portable Java suite passed 6,513 assertions, including both invite paths, same-planet recall on all 13 maps, two-party isolation, duplicate calls, leadership transfer, handoff recovery, staff stop and malformed practice settings. The command suites passed 21 Python tests. The group and travel drills use synthetic observations. Their results establish local decisions only.

**Dev observations.** The separate development build passed 7,641 assertions. Two loader checks each resolved 98 links across eight isolated loaders. All 13 scenes reported eight commands and on-call status. A fresh QA installer test from an empty cache checked 3,512 effective resources. The only changed resource was the English command-description file.

**Player verification pending.** Earlier reports below cover group invitations, passenger boarding, selected kills and Swoop following. They predate the expanded map and multi-party support. Test on ordinary accounts with two groups alongside each other, assign an escort, recall one companion and dismiss the other. Repeat across planets with a fresh call after each landing. Check combat credit, cleanup and visible attacks separately.

Earlier entries describe the features and limits at the time of each test.

### Sustained assist and group defense · experimental

**Player report from Mustafar.** Rannik mounted his own Swoop and followed. He fired on Attack orders but only occasionally helped when the leader fired without an order. This report predates the combat changes below.

**What changed.** Automatic assist now reads the weapon type used for XP credit, including overrides. It checks new damage after the first hit and can bridge brief pauses while an enemy actively fights the escort. It also checks fresh damage on a second engaged creature for Burn Down! and can fit Riddle Armor between shots. If no assisted target takes priority, Rannik can defend the group against a verified incoming NPC attack. Direct orders retain their original target and deadline through a brief loss of range or sight.

**Offline checks.** All six server sources compiled against the development API with Java 11. The portable suite passed 6,120 assertions and the command suites passed 16 tests. The new cases cover sustained fights after dismount on both planets, credit limits, rising and steady threat, blocked shots, target protection and Hold Fire. This change uses the existing commands and needs no client update.

**Still to verify in game.** Repeat a longer Mustafar fight after dismount without pressing Attack. Compare accepted shots, actual damage, Heat, armor reduction and player credit. Check defense with a groupmate under attack, then test Hold Fire and nearby bystanders. Riding across lava and reliable firing animations remain unverified.

## December 27, 2026

### Outdoor Mustafar, Swoop escort and Lava Cannon playback · experimental

**In game.** The player confirmed kills with Attack and reported that friendly fire appeared to stop. Some shots had no visible animation. The crew now selects a targeted firing action for the equipped weapon on a private copy of the combat data. The underlying command rows stay unchanged.

**Server measurements.** A level 90 test shooter faced a level 90 target with 50,000 HP. The engine resolved all five attack records through both the heavy-weapon and default playback paths. Eight shots were accepted. One early repeat cost zero action. Three caster-owned Heat stacks remained after the last shot. With no further shots, HP fell from 38,795 at 12 seconds to 37,745 at 16 seconds. Both temporary NPCs and the weapon were removed. This test measured the single-target rotation. The two-target burn still needs a group test.

In a separate driver test, a temporary NPC mounted a single-seat Swoop. Keeping both AI objects awake allowed the native follow command to move the pair together to about 3.3 m from a moving test NPC. The crew uses a 4–6 m follow band. The bike is invulnerable and has no player control device. Rannik remains vulnerable to NPC damage. The crew prefers a passenger seat whenever boarding is possible.

**Regression coverage.** A server probe exposed a Java access error when scripts loaded separately. Five cross-script methods now have public visibility. The corrected build passed 95 linkage checks across separate class loaders, 6,515 local behavior assertions, 5,536 portable assertions and 16 command tests.

**Still to verify with players.** Check visible firing and impact effects, invitation on open Mustafar terrain, long turns behind a moving player, dismount, cleanup and the transition back to combat. Lava crossings and instance travel remain unverified. Dismiss before leaving a planet and invite again outdoors after arrival.

### Lava Cannon and stacking Heat · experimental

The crew trial now uses the game's **It Burns!** and **Burn Down!** attacks between beam shots. The two abilities share one recovery timer. Rannik reads the target's active effect to report his own Heat stacks. A direct Attack order locks to one target. During automatic assist, Burn Down! can reach one additional enemy already engaged by the same teammate. The [integration guide](INTEGRATION.md) covers the engine hooks and restrictions.

The local suite passed 6,393 assertions. The portable build passed 5,413 assertions and 16 command tests. The tests include rejected splash targets, ownership, refreshing at the stack cap, shared recovery, limited action, Hold Fire and healing priority. The two server classes loaded on Dev with all eight commands registered. No new client resources are required.

In a Dev range test, a temporary level 90 NPC with a Heat Lava Cannon ran the same single-target crew routine against a second test NPC. The opening shots cost 2,060 and 2,574 action. A repeated attempt during the same server second spent zero. Four accepted It Burns! casts cost 85 each and produced three observed stacks belonging to the shooter. With no new shots, the target fell from 37,692 to 36,642 HP between seconds 11 and 15. The two NPCs and their test weapon were removed.

Burn Down! on a pair still needs a player test. Check nearby bystanders, the combat log, damage attribution and rewards. Existing fire damage can continue after Hold Fire or after automatic assistance pauses for credit.

### Attack selection, self-healing and action recovery · experimental

Players saw Rannik assist and ride in a skiff, but reported inconsistent Attack orders, friendly weapon damage, no self-heal and an empty action bar. The server now checks a supplied command target against both the intended and look-at selections when available. It validates the chosen object again before firing. Rannik uses the standard player and player-pet exclusion flag. He remains vulnerable to NPCs.

On foot he saves 1,150 action for Heal 4, can fire a cheaper single shot and recovers action on timed updates. Hold Fire still permits self-care. Status reports health, action and successful heals. All eight commands use the existing client resources.

The full local suite passed 5,954 assertions and the portable suite passed 4,974. On an isolated Dev scene the initial native rate reported 300 but action stayed flat. After switching to timed recovery, all three delayed readings gained 600 action. Two heavy shots dealt 2,779 and 2,291 damage. The light shot was accepted but showed no damage on that run. A separate heal took health from 4,000 to 7,500 and action from 5,000 to 3,850. Immediate repeats were blocked. The player exclusion flag was set and invulnerability was off.

These checks used server test actors. Still needed in game are a real toolbar click with split targets, direct and splash player and pet attacks, friendly healing, sustained fights, damage attribution and rewards. Compare an ordinary player with a privileged tester. This trial remains opt-in.

## December 26, 2026

### Nests, assigned teammates and leader recovery · experimental

**Player observation.** Automatic creature assistance worked in the updated Dev trial. The tester saw seven controls while still on the earlier client package. The launcher subsequently installed the updated QA assets. The installed archives match the verified eight-command package. A fresh in-game check of the Attack button is still needed.

**Dev changes.** Two server scripts add assist and direct orders on verified wild lairs and neutral camp power targets. A leader can assign the existing bot to a party member with `/aiGuard target`. A death or incapacitation no longer counts as leaving an established group. Rannik can cover a surviving fighter, finish a recent fight or react to a confirmed incoming attack. No new command rows, client or launcher changes are required for this step.

**Evidence.** The full local build passed 5,854 assertions and the isolated loader. The portable harness passed 4,874 Java assertions and 16 Python checks. The Dev reload preserved all eight commands. Test actual nest damage, mission and kill credit, assignment behavior, ceasefire and casualty recovery in game. The roster still allows one bot. Future work includes per-bot assignments and a Medic focused on keeping the leader and teammates alive.

### Explicit Attack command · experimental

A new eighth AI action lets the group leader order one selected creature or NPC attacked immediately. The optional command target must agree with the leader's selection when both are present. Permission and visibility checks repeat before each shot. Hold Fire, lost eligibility and a 30-second limit clear the order. Automatic assistance now checks the leader's weapon damage without waiting for the NPC's own combat state and hate list.

**Offline evidence.** The local build passed 4,702 assertions, including the first shot before the leader draws aggro. The portable copy passed 3,722 Java assertions and 16 Python tests. The browser test produced eight draggable AI actions from 2,150 rows. A seven-command upgrade and a clean merge produced matching resources. The runtime and launcher code are unchanged.

**Dev checks.** All eight commands and all zones loaded. The eighth command added its row, icon, style and two labels. The upgrade preserved all 2,149 existing command rows.

**Still needed in game.** Verify accepted attacks and actual NPC damage, rejection of protected targets, reward credit and immediate ceasefire. Earlier command and travel results do not establish these behaviors.

### QA results from the travel and combat builds

**Working in game.** A group leader used the toolbar invitation, received the duty greeting and saw Rannik board passenger seat 1. The same session reached Anchorhead beyond the original rendezvous area. Rannik was still grouped and on foot nearby. Follow and Guard produced distinct replies. The development server also showed the same party following on foot through changes in combat state.

**Open issue.** Rannik acknowledged Guard during a cu pa encounter but the player saw no assistance. The server counted zero accepted attacks and zero script errors during observation. Guard confirms formation only. A reply does not prove an attack. The next experiment is a separate leader order for one selected attackable PvE target. Group damage and rewards remain unverified. The scoped development option is off by default.

### PvE assist and combat orders

**Observed before this change.** The leader confirmed that the toolbar invite and passenger boarding worked. A screenshot showed the group greeting and several order replies. After a fight the crew still reported waiting for combat to clear. No group attacks were enabled in that build.

**New experiment.** A lingering combat flag no longer freezes formation. The leader can issue different orders within one second and hear separate acknowledgements. A repeated click on the same movement or fire order is filtered for two seconds. Hold Fire stays active until explicitly released. The Commando can try two single-target specials against a recently damaged independent hostile NPC. New boarding and recall still require combat to clear.

**Evidence.** The full local suite passed 4,628 assertions. The portable suite passed 3,648 Java assertions and 12 Python tests. The two revised scripts loaded on the development server with seven commands registered. No client update was needed. Simulations exercise the dispatch boundary and rejection paths. The engine owns damage, action, misses and rewards. Actual hits, kill credit, dismount behavior, all seven controls and recovery after combat still need player checks.

### Outdoor rides and seven leader controls

**Observed in game on the earlier skiff build.** A player confirmed Rannik boarded the player-called skiff after the vehicle recognition fix. That test established boarding. A longer trip beyond the original test site and recovery during PvE still need a player test on the updated build.

**Changes under test.** Confirmed parties can travel outdoors on Tatooine beyond the original 80 m rendezvous area. The passenger can remain in a second party vehicle as the convoy separates. New code handles a named invitation, checks membership before arrival and offers seven [AI tab actions](commands/assets/). Warp to Me checks the leader, combat, passenger state, landing and cooldown. Group replies use a labeled personal message per eligible human. Spatial responses use the NPC. Group attacks remain disabled.

**Offline evidence.** The server build passed 4,011 assertions with local game data. The separate portable Java suite passed 3,031 assertions using synthetic fixtures, including two checks that a missing opt-in blocks on-demand calls. The command-row, asset and native patch suites passed 12 Python tests. Compiled browser functions with a simulated UI produced seven unique drag payloads from a 2,149-row test table, with none appearing under Other, Combat or Space. The reply test covered all 256 wire flag values, recipient membership and prefix filtering.

The ordinary QA installer was exercised offline with the existing launcher, a clean installation, an upgrade and a rollback. The client resources and runtime were checked without private overrides. Adding Warp to Me left the native runtime unchanged. These installer and component tests do not demonstrate in-game clicks, movement or chat delivery.

**Next player checks.** Verify the seven actions and number keys after relogging, a long drive, dismount and reboarding, a stationary recall and its refusal cases, party-only acknowledgements and a combat pause without losing the NPC. The [integration checklist](INTEGRATION.md) includes the server hooks and regression cases.

### Player-called skiffs

The server and the driver's chat both reported `vehicle script missing` while Rannik stood beneath a skiff. Our simulated vehicles always carried a pet script. Correcting the fixture to use the control device's vehicle marker reproduced the failed seat check. The passenger check now recognizes the same two mount identities as the player command. Both paths still require the correct group, an eligible driver and control device, permission and an available passenger seat.

The portable suite passed 2,815 assertions, including rejection of an unmarked skiff and a missing training flag. The updated class loaded on the development server and a fresh trial started.

### Passenger recovery and combat timing

The old party check could end the trial when a teammate entered combat. A second failure reproduced offline when a blocked route to the vehicle made Rannik give up after three movement checks. The crew now waits five seconds and retries the path while continuing to check seats. Confirmed membership also survives a fight that begins between the native join and the next script tick. The same invitation, roster, PvP and distance checks still apply.

During a second development trial a player fired at the ground before inviting Rannik. His status went from ready to offline. The old idle check ended the trial on a combat flag, but no record identified the exact stop reason for that shot. The revised idle check waits for combat to clear. Actual incapacitation still ends this travel trial. Staff can use `last` to check the most recent stop in the current process.

The portable suite passed 2,787 assertions. New cases cover a nonlethal hit before an invitation, a moving skiff, a delayed seat release, combat on the passenger, boarding while movement is paused and immediate combat after a join. In isolated server tests, a temporary NPC driver and passenger shared a skiff. The revised scripts loaded and a new crew trial started on the development server. The player-driven ride and ground-shot retest still need confirmation. Group combat assistance remains disabled.

### First player trial

| Area | Evidence | Next check |
| --- | --- | --- |
| Group invitations | A player invited Rannik and saw him on the real development roster. The native invitation diff applied to the reference server sources. | Repeat with simultaneous invitations, cancellation and a full group. |
| Passenger seat | The skiff test left Rannik underneath the vehicle. The revised seat and mount checks pass the offline harness. | Confirm the seat number, vehicle passenger list and NPC mount agree while moving. |
| Combat | The NPC disappeared when fighting began. Group attacks remain disabled. | Reproduce with a fresh trial and check departure and cleanup before enabling combat. |
| Decision drills | 2,676 offline assertions passed across the test suite. | Verify engine behavior separately. The checks used synthetic inputs. |

Run [the offline suite](README.md) without a server. Read [the integration guide](INTEGRATION.md) before any private trial. The optional native diff needs your source tree, a rebuild and normal-player regression tests.
