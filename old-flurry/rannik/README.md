# Rannik · Experimental Commando companion

Rannik is an early server-side NPC prototype for the SWG Source scripting API. He has a level 90 Commando loadout, a training range, and a separate trial for accepting one party invitation and riding as a passenger. The behavior is scripted. No model service or account login is involved.

**Experimental and disabled by default.** Players confirmed the invitation button, group replies, skiff boarding and creature assistance. The latest server trial updates Attack selection, friendly fire protection, self-healing and action recovery. See the [development log](PROGRESS.md) for measured results and remaining gameplay checks.

[Progress log](PROGRESS.md) · [Java source](src/script/old_flurry/) · [Native invitation changes](native/rannik-invite.patch) · [Integration guide](INTEGRATION.md)

## Group controls

The [AI command tab](commands/assets/) sits beside Other. Its eight actions can be dragged to the toolbar. Invite Rannik starts the request for a solo player or party leader. After the roster confirms membership, the original leader can use Follow, Guard, Hold Fire, Status, Dismiss, Warp to Me and Attack. Follow aims for 4 m of space. Guard closes that to 2.5 m. Both modes keep the current firing order.

On foot, Rannik starts ready to assist. Select a normal hostile NPC and deal weapon damage to it as leader. He checks recent hits, attack permission, visibility and distance before firing. A lingering combat flag alone allows following. It still prevents a new ride or recall. Rannik holds fire while seated.

Rannik reserves action for Heal 4 and can switch to a cheaper single shot. On foot he attempts to heal at 60% health or below, even under Hold Fire. Use Status to check health, action and the heal count. His player exclusion flag is intended to block friendly weapon damage while leaving NPC combat active.

Hold Fire stays in effect until the leader types `/aiHoldFire resume` or says “Rannik, weapons free” nearby in Spatial. Status counts attacks accepted by the engine, including misses. Automatic assistance pauses at 50% recorded NPC damage. A large hit could still exceed the host's XP cutoff. Test rewards separately.

Warp to Me recalls the same NPC beside the leader on clear ground. Everyone must be outdoors on Tatooine and out of combat. Rannik must be on foot. The leader may be in a parked vehicle. A successful recall starts a 15-second cooldown. The script also recognizes a small set of addressed phrases such as `Rannik status` and `Rannik follow`.

### Assign Rannik to a groupmate

Select a living human member of your party on foot, visible within 24 m of Rannik. As the leader, type `/aiGuard target` or say “Rannik, guard my target” near him. Rannik stays close and assists that member's current fight. Only the original leader can issue orders. Follow and ordinary Guard return the escort to the leader. The assignment pauses when the member goes down or mounts. Direct Attack orders and rides still follow the leader.

### Nests and casualties

For automatic assistance, select a wild nest and land weapon hits. Stay on foot near Rannik. He checks the actual spawning controller and its link to the destructible target. The trial also recognizes neutral NPC camp generators, power nodes and transformers. A mission target must match its mission holder and destroyer. Player buildings, banners and other structures are excluded.

If the leader falls, Rannik can finish an active target while another nearby human is fighting. He can then assist a survivor with fresh weapon damage or defend one against an NPC that is actively attacking them. An untouched nearby creature never qualifies just for being close. He waits when nobody is fighting and returns to his normal escort on recovery. The group roster and leadership must stay intact. This trial supports one Rannik. Resurrection and a separate Medic are future work.

### Attack a selected PvE target

On foot, select an attackable wild creature, independent NPC or eligible lair. The leader can press the red crosshair **Attack**, type `/aiAttack` or say “Rannik, attack” nearby. An explicit order can start a fight without the leader firing. It locks onto that single target for up to 30 seconds, including when the leader changes selection. Both actors need line of sight. Rannik must be within 64 m of the target and 12 m of the leader. Players, pets, grouped creatures, bosses, protected targets and faction flagging are excluded.

**Hold Fire** cancels the order. If Hold Fire was already set, an explicit Attack permits just that target and then returns to hold. To resume automatic assistance, type `/aiHoldFire resume`. Explicit Attack can spend the whole target's health before a player makes contact. Normal NPC damage rules can cost the player kill credit or rewards. For reward tests, do substantial damage first. Rannik never receives a share through this code.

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
| `CrewTravel.java`, `PassengerCheck.java` | Invite reservation, roster confirmation, follow, PvE eligibility, passenger checks, cleanup |
| `drills/` | Independent route and travel simulations. The server trial does not run these. |
| `tests/` | Assertions and small synthetic API doubles. Keep these out of game builds. |

The training range targets its own dummies. The Legacy rehearsal checks the expected quest tables and exercises an opening route without completing a player's journal. The portable suite omits the original game tables. It cannot validate that route against your server.

For the separate client and command checks, use Python 3.10+ and Pillow 9.1+. Run these from this directory.

~~~sh
python -I -B commands/rows/test_ai_rows.py
python -I -B commands/assets/test_ai_assets.py
python -I -B commands/native/test_native.py
~~~

The [row merger](commands/rows/), [client resources](commands/assets/) and [native UI diff](commands/native/) are integration sources. The server also needs the invitation and group-chat hooks in [INTEGRATION.md](INTEGRATION.md). The game client, shared tables, operating tools and player records are excluded.

Private vehicle fallback, lava crossings, space travel, full quest progression, heroic access, player-group damage, loot distribution and real medic recovery are outside the verified feature set. Equipment and buff choices also depend on the host's item and combat tables.

See [Integration and verification](INTEGRATION.md) for the engine contracts and a reproducible skiff test. This export defaults to disabled.
