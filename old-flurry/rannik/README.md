# Rannik · Experimental PvE player assistant

Rannik is a scripted level 90 Commando who joins a player's group, follows the leader, rides along and helps fight NPCs. He has no player account, general inventory or loot claim. This SWG Source project is **experimental and disabled by default**.

[Development log](PROGRESS.md) · [Integration and verification](INTEGRATION.md) · [Server scripts](src/script/old_flurry/) · [Command resources](commands/assets/)

## Call Rannik

1. Stand outdoors on clear ground on a supported planet. You can play solo or lead a group with a free slot. Every member must be connected, on the same planet, outdoors, alive, out of combat and out of PvP.
2. Open **Commands → AI → Invite Rannik** or type `/aiInvite`. You can also clear your target and type `/invite Rannik`. If a player has that name, the name command goes to the player. Use the AI button instead.
3. Wait for the group roster and **“Reporting for duty!”** before moving. An NPC appearing beside you only means the invitation started.

**One Rannik per party.** Two groups on the same planet can each call their own companion. Commands follow the issuing leader's group, even when the other Rannik is selected. A second call cannot add a duplicate. Once joined, Rannik stays through ordinary joins and departures. Control passes to the new eligible party leader. A remote member cannot command him. A change during the pending invitation can still cancel the request.

**13 outdoor maps** include Corellia, Dantooine, Dathomir, Endor, Hoth, Kashyyyk's main map, Lok, Mustafar, Naboo, Rori, Talus, Tatooine and Yavin 4. Each map requires local trial activation. Separate Kashyyyk zones, space and tutorials are excluded. Dismiss Rannik before a planet change and call again outdoors after landing. The 30-minute trial timer renews while the assignment remains valid. Death, loss of the party, access restrictions, PvP or staff shutdown can still end an assignment.

### Through doors and into instances

For an ordinary interior, invite outside and walk in on foot. Try a starport, cantina, accessible player house or cave. Rannik uses the door route and waits when he lacks access. He needs to be in the same room as the player and enemy to shoot.

For an instance, dismiss him first. Enter through the usual player entrance. With everyone admitted to the same copy, out of combat and out of PvP, have the leader use **Warp to Me** or **Invite Rannik**. A new companion spawns beside the leader if a safe spot is available. Use **Warp to Me** again to recall him within that copy. Dismiss before leaving.

The portable trial recognizes Axkva Min, IG-88, Tusken Army, Imperial Star Destroyer, Exar Kun and eight Mustafar areas listed in [the integration guide](INTEGRATION.md#instance-admission). It leaves player access, timers and group requirements in the hands of the host. A companion cannot qualify a player for entry. Real portal routing and encounter behavior still need testing.

The [development log](PROGRESS.md) separates earlier player observations from test results. Players have reported group invitations, skiff boarding, Attack kills and Swoop following on Mustafar. Ordinary-player tests of calls across all 13 maps and two groups side by side are still pending.

## Group controls

Drag any of the eight [AI actions](commands/assets/) onto your toolbar. Only the leader can issue orders once Rannik joins.

| Action | Command | What it does |
| --- | --- | --- |
| Invite Rannik | `/aiInvite` | Request a companion without targeting one. |
| Follow | `/aiFollow` | Follow the leader at about 4 m. |
| Guard | `/aiGuard` | Close to about 2.5 m. Use `/aiGuard target` to escort a teammate. |
| Hold Fire | `/aiHoldFire` | Stop new attacks while following. Use `/aiHoldFire resume` to resume automatic fire. |
| Status | `/aiStatus` | Check health, action, combat and travel state. |
| Dismiss | `/aiDismiss` | Release the companion and wait for the roster to clear. |
| Warp to Me | `/aiRecall` | Recall your companion on the same planet. Cooldown is 15 seconds. |
| Attack | `/aiAttack` | Engage the selected eligible PvE target for up to 30 seconds. |

Follow and Guard preserve the current firing order. Acknowledging Guard confirms a change in formation. Check Status and the target's health to see whether Rannik is firing.

### Automatic assistance

On foot, Rannik starts ready to assist. Select a normal hostile NPC and deal weapon damage to it as leader. Keep landing hits. Rannik checks damage increases, attack permission, visibility and distance before firing. When the enemy keeps attacking you, rising threat can sustain fire through a short pause between hits.

If he has no active order or eligible target to assist, Rannik can defend his escort, a nearby groupmate or himself against an NPC already attacking them. He checks for rising threat before opening fire and uses single-target attacks for defense. A lingering combat flag alone allows following. It still prevents a new ride or recall. Rannik holds fire while seated.

Rannik reserves action for Heal 4 and can switch to a cheaper single shot. On foot he attempts to heal at 60% health or below, even under Hold Fire. Use Status to check health, action and the heal count. The [native attack guard](native/PLAYER-SAFETY.md) rejects player attacks on the companion while keeping NPC combat active. The script alone can leave Rannik attackable even when he takes no damage.

Hold Fire stays in effect until the leader types `/aiHoldFire resume` or says “Rannik, weapons free” nearby in Spatial. It stops new attacks. Fire already applied can keep ticking until it expires. Automatic assistance pauses at 50% recorded NPC damage. A large hit or remaining ticks could still exceed the host's XP cutoff. Test rewards separately.

### Fight with the Lava Cannon

Rannik opens with Focused Beam and uses Lethal Beam when he has enough action. He then weaves beam shots between rank-five Heat applications. He reserves 1,150 action for healing.

* **It Burns!** applies fire to one creature. The Attack button always stays on your marked target. Lairs and power objectives receive direct shots only.
* **Burn Down!** can hit two enemies during automatic assist. Hit both with your weapon, then keep one selected. The second must be fighting you within five meters of the first, with recent combat credit. The same rule applies to the teammate Rannik is assisting. A nearby bystander alone never triggers this attack.
* **Riddle Armor** can fill a gap in automatic assist after four seconds on a creature. It costs 200 action and has a 13-second cooldown. Rannik keeps enough action for Heal 4 and one It Burns! cast when choosing it.
* **Status** counts accepted attacks, including misses. It shows the active Heat stack count on the last primary burn target only while Rannik owns that effect. The two burns share a two-second cooldown and the same 15-second effect, capped at ten stacks. At the cap Rannik waits until the last five seconds to refresh. He leaves another Commando's active fire stack alone.

### Travel with Rannik

Rannik can ride along while you remain on the same outdoor map. He does not transfer between planets with the party.

Park within 5 m to offer a passenger seat. He tries the leader's vehicle first, then nearby group vehicles. If the ride is full or pulls away for about four seconds, he can call a temporary one-seat Swoop and follow at 4–6 m. He holds fire in transit. Dismount on clear ground and check that the Swoop disappears and Rannik resumes the escort on foot. **Status** reports which ride he took.

**Warp to Me** recalls the same NPC beside the leader on clear ground. For outdoor recall, everyone must be outdoors on the same supported planet and out of combat. Rannik must be on foot. The leader may be in a parked vehicle. A successful recall starts a 15-second cooldown. The script also recognizes a small set of addressed phrases such as `Rannik status` and `Rannik follow`.

### Assign Rannik to a groupmate

Select a living human member of your party on foot, visible within 24 m of Rannik. As the leader, type `/aiGuard target` or say “Rannik, guard my target” near him. Rannik stays close and assists that member's current fight. Only the current leader can issue orders. Follow and ordinary Guard return the escort to the leader. The assignment pauses when the member goes down or mounts. Direct Attack orders and rides still follow the leader.

### Nests and casualties

For automatic assistance, select a wild nest and land weapon hits. Stay on foot near Rannik. He checks the actual spawning controller and its link to the destructible target. The trial also recognizes neutral NPC camp generators, power nodes and transformers. A mission target must match its mission holder and destroyer. Player buildings, banners and other structures are excluded.

If the leader falls, Rannik can finish an active target while another nearby human is fighting. He can then assist a survivor with fresh weapon damage or defend one against an NPC that is actively attacking them. An untouched nearby creature never qualifies just for being close. He waits when nobody is fighting and returns to his normal escort on recovery. The group roster and leadership must stay intact. Only one companion can assist a given party. Resurrection and a separate Medic are future work.

### Attack a selected PvE target

On foot, select an attackable wild creature, independent NPC or eligible lair. The leader can press the red crosshair **Attack**, type `/aiAttack` or say “Rannik, attack” nearby. An explicit order can start a fight without the leader firing. It locks onto that single target for up to 30 seconds, including when the leader changes selection. Both actors need line of sight. Rannik must be within 64 m of the target and 12 m of the leader. Players, pets, grouped creatures, outdoor bosses, protected targets and faction flagging are excluded. Inside a supported instance, allowed bosses in the same copy still need to pass the engine attack checks.

If range or line of sight breaks after Rannik accepts an order, he waits up to five seconds for a clear shot at the same target. The original 30-second deadline still applies. Losing attack permission or pressing **Hold Fire** cancels the order immediately.

If Hold Fire was already set, an explicit Attack permits just that target and then returns to hold. To resume automatic assistance, type `/aiHoldFire resume`. Explicit Attack can spend the whole target's health before a player makes contact. Normal NPC damage rules can cost the player kill credit or rewards. For reward tests, do substantial damage first. Rannik never receives a share through this code.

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
| `src/script/old_flurry/qa_commando.java` | Scene activation, party reservations, trial lifetime, equipment, abilities and optional range control |
| `BotLoadout.java`, `BotGear.java` | Heavy and Frontman cannon builds, Grenadier variant, set jewelry, stat and exotic choices |
| `Skynet.java` | NPC membership checks and display label. No persistent guild is created. |
| `CrewTravel.java`, `PassengerCheck.java` | Invite reservation, roster confirmation, follow, PvE eligibility, passenger checks, cleanup |
| `drills/` | Offline group and travel simulations. The server trial does not run these. |
| `tests/` | Assertions and small synthetic API doubles. Keep these out of game builds. |

The optional staff practice range uses its own dummies. Normal players can call Rannik without a practice range. The [planet tests](tests/PlanetAccessTest.java) use synthetic characters to check invitations, separate parties, leadership changes, recall and recovery after a temporary loss of server authority.

For the separate client and command checks, use Python 3.10+ and Pillow 9.1+. Run these from this directory.

~~~sh
python -I -B commands/rows/test_ai_rows.py
python -I -B commands/assets/test_ai_assets.py
python -I -B commands/assets/test_ai_tooltips.py
python -I -B commands/native/test_native.py
~~~

If you already have all eight actions, use the [reversible English help update](commands/assets/README.md#existing-eight-command-installations) for Invite Rannik and Warp to Me.

The [row merger](commands/rows/), [client resources](commands/assets/) and [native UI diff](commands/native/) are integration sources. The server also needs the invitation and group-chat hooks in [INTEGRATION.md](INTEGRATION.md). The game client, shared tables, operating tools and player records are excluded.

The Swoop has a server movement test and a player report of successful following on Mustafar. Long turns, lava crossings, visible firing effects and the new assist behavior still need in-game confirmation. Space travel, heroic access, group damage and loot distribution, and medic recovery remain outside the verified feature set. Equipment and buffs depend on the host's item and combat tables.

See [Integration and verification](INTEGRATION.md) for the engine contracts and a reproducible skiff test. This export defaults to disabled.

The [Old Flurry noncommercial license](../LICENSE) covers Old Flurry's original contributions. Keep the credit and notice when sharing. Engine code and third-party materials retain their own terms.
