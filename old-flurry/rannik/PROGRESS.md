# Rannik development log

Rannik is an experimental server-side Commando. Follow [changes to this folder](https://github.com/edgewoodnm/SWG-2.0-64-bit-Source/commits/main/old-flurry/rannik/) for the implementation history. Each update should distinguish offline checks, server observations and remaining work.

## December 26, 2026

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
| Decision drills | 2,676 offline assertions passed across the test suite. | Verify engine behavior separately. No end-to-end quest or instance completion is claimed. |

Run [the offline suite](README.md) without a server. Read [the integration guide](INTEGRATION.md) before any private trial. The optional native diff needs your source tree, a rebuild and normal-player regression tests.
