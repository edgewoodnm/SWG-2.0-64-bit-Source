# Rannik · Experimental Commando companion

Rannik is a scripted level 90 Commando companion for the SWG Source server API. The project includes a training range and a separate trial for joining a group, assisting in combat and traveling together. No model service or account login is involved.

**Experimental and disabled by default.** Players confirmed the invitation button, group replies, skiff boarding, Attack kills and Rannik following on his own Swoop on Mustafar. The latest changes address sporadic automatic fire in longer fights and add group defense. See the [development log](PROGRESS.md) for measured results and remaining gameplay checks.

[Progress log](PROGRESS.md) · [Java source](src/script/old_flurry/) · [Native invitation changes](native/rannik-invite.patch) · [Integration guide](INTEGRATION.md)

## Group controls

The [AI command tab](commands/assets/) sits beside Other. Its eight actions can be dragged to the toolbar. Invite Rannik starts the request for a solo player or party leader. After the roster confirms membership, the original leader can use Follow, Guard, Hold Fire, Status, Dismiss, Warp to Me and Attack. Follow aims for 4 m of space. Guard closes that to 2.5 m. Both modes keep the current firing order.

On foot, Rannik starts ready to assist. Select a normal hostile NPC and deal weapon damage to it as leader. Keep landing hits. Rannik checks damage increases, attack permission, visibility and distance before firing. When the enemy keeps attacking you, rising threat can sustain fire through a short pause between hits.

If he has no active order or eligible target to assist, Rannik can defend his escort, a nearby groupmate or himself against an NPC already attacking them. He checks for rising threat before opening fire and uses single-target attacks for defense. A lingering combat flag alone allows following. It still prevents a new ride or recall. Rannik holds fire while seated.

Rannik reserves action for Heal 4 and can switch to a cheaper single shot. On foot he attempts to heal at 60% health or below, even under Hold Fire. Use Status to check health, action and the heal count. His player exclusion flag is intended to block friendly weapon damage while leaving NPC combat active.

Hold Fire stays in effect until the leader types `/aiHoldFire resume` or says “Rannik, weapons free” nearby in Spatial. It stops new attacks. Fire already applied can keep ticking until it expires. Automatic assistance pauses at 50% recorded NPC damage. A large hit or remaining ticks could still exceed the host's XP cutoff. Test rewards separately.

### Fight with the Lava Cannon

Rannik opens with Focused Beam and uses Lethal Beam when he has enough action. He then weaves beam shots between rank-five Heat applications. He reserves 1,150 action for healing.

* **It Burns!** applies fire to one creature. The Attack button always stays on your marked target. Lairs and power objectives receive direct shots only.
* **Burn Down!** can hit two enemies during automatic assist. Hit both with your weapon, then keep one selected. The second must be fighting you within five meters of the first, with recent combat credit. The same rule applies to the teammate Rannik is assisting. A nearby bystander alone never triggers this attack.
* **Riddle Armor** can fill a gap in automatic assist after four seconds on a creature. It costs 200 action and has a 13-second cooldown. Rannik keeps enough action for Heal 4 and one It Burns! cast when choosing it.
* **Status** counts accepted attacks, including misses. It shows the active Heat stack count on the last primary burn target only while Rannik owns that effect. The two burns share a two-second cooldown and the same 15-second effect, capped at ten stacks. At the cap Rannik waits until the last five seconds to refresh. He leaves another Commando's active fire stack alone.

### Travel with Rannik

Keep the group together outdoors on Tatooine or on a staff-enabled Mustafar. Dismiss him before changing planets. On arrival, regroup on clear ground out of combat and press **Invite Rannik**. On Mustafar he spawns beside the leader for the invitation. Wait for his group greeting before heading out.

Park within 5 m to offer a passenger seat. He tries the leader's vehicle first, then nearby group vehicles. If the ride is full or pulls away for about four seconds, he can call a temporary one-seat Swoop and follow at 4–6 m. He holds fire in transit. Dismount on clear ground and check that the Swoop disappears and Rannik resumes the escort on foot. **Status** reports which ride he took.

**Warp to Me** recalls the same NPC beside the leader on clear ground. Everyone must be outdoors on the same supported planet and out of combat. Rannik must be on foot. The leader may be in a parked vehicle. A successful recall starts a 15-second cooldown. The script also recognizes a small set of addressed phrases such as `Rannik status` and `Rannik follow`.

### Assign Rannik to a groupmate

Select a living human member of your party on foot, visible within 24 m of Rannik. As the leader, type `/aiGuard target` or say “Rannik, guard my target” near him. Rannik stays close and assists that member's current fight. Only the original leader can issue orders. Follow and ordinary Guard return the escort to the leader. The assignment pauses when the member goes down or mounts. Direct Attack orders and rides still follow the leader.

### Nests and casualties

For automatic assistance, select a wild nest and land weapon hits. Stay on foot near Rannik. He checks the actual spawning controller and its link to the destructible target. The trial also recognizes neutral NPC camp generators, power nodes and transformers. A mission target must match its mission holder and destroyer. Player buildings, banners and other structures are excluded.

If the leader falls, Rannik can finish an active target while another nearby human is fighting. He can then assist a survivor with fresh weapon damage or defend one against an NPC that is actively attacking them. An untouched nearby creature never qualifies just for being close. He waits when nobody is fighting and returns to his normal escort on recovery. The group roster and leadership must stay intact. This trial supports one Rannik. Resurrection and a separate Medic are future work.

### Attack a selected PvE target

On foot, select an attackable wild creature, independent NPC or eligible lair. The leader can press the red crosshair **Attack**, type `/aiAttack` or say “Rannik, attack” nearby. An explicit order can start a fight without the leader firing. It locks onto that single target for up to 30 seconds, including when the leader changes selection. Both actors need line of sight. Rannik must be within 64 m of the target and 12 m of the leader. Players, pets, grouped creatures, bosses, protected targets and faction flagging are excluded.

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

The Swoop has a server movement test and a player report of successful following on Mustafar. Long turns, lava crossings, visible firing effects and the new assist behavior still need in-game confirmation. Space travel, full quest progression, heroic access, group damage and loot distribution, and medic recovery remain outside the verified feature set. Equipment and buffs depend on the host's item and combat tables.

See [Integration and verification](INTEGRATION.md) for the engine contracts and a reproducible skiff test. This export defaults to disabled.
