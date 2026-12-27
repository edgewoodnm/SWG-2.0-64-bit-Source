# Rannik · Experimental Commando companion

Rannik is an early server-side NPC prototype for the SWG Source scripting API. He has a level 90 Commando loadout, a training range, and a separate trial for accepting one party invitation and riding as a passenger. The behavior is scripted. No model service or account login is involved.

**Work in progress.** Group invitations and following on foot worked on a development server. The first skiff attempt failed because Rannik required a pet script on a player-called vehicle. The revised check accepts the vehicle marker and preserves passenger permissions. A player-driven ride still needs confirmation. Rannik does not attack for a player group.

[Progress log](PROGRESS.md) · [Java source](src/script/old_flurry/) · [Native invitation changes](native/rannik-invite.patch) · [Integration guide](INTEGRATION.md)

## Run the offline suite

You need Python 3.8+ and a JDK 11 or newer. Put `java` and `javac` on PATH or point `JAVA_HOME` at the JDK. In this directory run the command for your platform.

| Platform | Command |
| --- | --- |
| Windows | `py -3 test.py` |
| macOS or Linux | `python3 test.py` |

The runner compiles into a temporary folder here, runs the checks with assertions enabled and removes its output. A nonzero exit indicates a failure. No game files, external packages, network or database are needed. The synthetic API exercises Java decisions and state changes. It cannot prove actual vehicle containment, animation, combat balance, engine callbacks or persistence.

## What is here

| Path | Role |
| --- | --- |
| `src/script/old_flurry/qa_commando.java` | Trial lifetime, range control, equipment, abilities and a bounded Legacy rehearsal |
| `BotLoadout.java`, `BotGear.java` | Heavy and Frontman cannon builds, Grenadier variant, set jewelry, stat and exotic choices |
| `Skynet.java` | NPC membership checks and display label. No persistent guild is created. |
| `CrewTravel.java`, `PassengerCheck.java` | Invite reservation, roster confirmation, follow, passenger checks, cleanup |
| `drills/` | Independent route and travel simulations. The server trial does not run these. |
| `tests/` | Assertions and small synthetic API doubles. Keep these out of game builds. |

The training range targets its own dummies. The Legacy rehearsal checks the expected quest tables and exercises an opening route without completing a player's journal. The portable suite omits the original game tables. It cannot validate that route against your server.

Private vehicle fallback, lava crossings, space travel, full quest progression, heroic access, player-group damage, loot distribution and real medic recovery are outside the verified feature set. Equipment and buff choices also depend on the host's item and combat tables.

See [Integration and verification](INTEGRATION.md) for the engine contracts and a reproducible skiff test. This export defaults to disabled.
