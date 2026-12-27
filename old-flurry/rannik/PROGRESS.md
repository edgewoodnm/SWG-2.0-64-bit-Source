# Rannik development log

Rannik is an experimental server-side Commando. Follow [changes to this folder](https://github.com/edgewoodnm/SWG-2.0-64-bit-Source/commits/main/old-flurry/rannik/) for the implementation history. Each update should distinguish offline checks, server observations and remaining work.

## December 26, 2026

| Area | Evidence | Next check |
| --- | --- | --- |
| Group invitations | A player invited Rannik and saw him on the real development roster. The native invitation diff applied to the reference server sources. | Repeat with simultaneous invitations, cancellation and a full group. |
| Passenger seat | The skiff test left Rannik underneath the vehicle. The revised seat and mount checks pass the offline harness. | Confirm the seat number, vehicle passenger list and NPC mount agree while moving. |
| Combat | The NPC disappeared when fighting began. Group attacks remain disabled. | Reproduce with a fresh trial and check departure and cleanup before enabling combat. |
| Decision drills | 2,676 offline assertions passed across the test suite. | Verify engine behavior separately. No end-to-end quest or instance completion is claimed. |

Run [the offline suite](README.md) without a server. Read [the integration guide](INTEGRATION.md) before any private trial. The optional native diff needs your source tree, a rebuild and normal-player regression tests.
