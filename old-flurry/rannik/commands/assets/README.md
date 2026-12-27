# Experimental AI command browser assets

The eight original toolbar icons are shown at 64 and 32 pixels.

![Invite, Follow, Guard, Hold Fire, Status, Dismiss, Warp to Me and Attack](preview.png)

Use the matching server commands and native command browser patch. The AI tab
requires a client that recognizes display group `ai` and the tab identifier
`@ui_command:command_tab_ai`. A player macro may invoke a registered slash
command. A macro alone cannot add a server handler or a browser tab.

| Command | Action |
| --- | --- |
| /aiInvite | Invite Rannik without targeting him |
| /aiFollow | Follow the leader at 4 meters |
| /aiGuard | Stay about 2.5 meters from the leader and respect Hold Fire |
| /aiHoldFire | Stop attacks and keep following |
| /aiStatus | Check Rannik's status |
| /aiDismiss | Release Rannik from the group |
| /aiRecall | Warp Rannik to a clear spot beside his group leader |
| /aiAttack | Order Rannik to attack your selected hostile NPC or creature |

Select a valid enemy and press **Attack**. The server must verify leadership,
the target and attack permission before any shot. Merely selecting a target
does not issue an Attack order. Keep players and pets out of combat tests.

Hold Fire cancels an active attack. Type `/aiHoldFire resume` or say “Rannik, weapons free” to resume automatic assistance.

**Warp to Me** moves Rannik only. The group leader can use it outdoors on
Tatooine on foot or in a parked vehicle. Rannik must be on foot and both must be
out of combat. The cooldown is 15 seconds. The server enforces these rules.

## Build from your own files

Use Python 3.10 or later and Pillow 9.1 or later. Keep the neighboring
`rows` folder with its command merger. From this directory,
`python -B test_ai_assets.py` runs on synthetic fixtures only.

Supply your own effective files after resolving all archive priorities.
The function `ai_assets.patch(original)` accepts a dictionary of lowercase
relative paths to bytes. Include the six keys in `ai_assets.INPUTS` and any
existing files at `ai_assets.TEXTURES` so conflicts are caught.

| Input | Change |
| --- | --- |
| datatables/command/command_table.iff | Append eight command rows that match the server |
| string/en/cmd_n.stf and string/en/cmd_d.stf | Add command names and descriptions |
| string/en/ui_command.stf | Localize the AI tab |
| ui/ui_skill.inc | Add a scrollable AI tab after Other using the same page |
| ui/ui_styles.inc | Register icons under the ground command namespace |

A fresh install returns six changed files and eight new BGRA8 DDS icons.
For an upgrade, supply all seven existing icons with the six input files.
The merger checks the previous commands, styles and textures. It returns
the table, command names and descriptions, icon styles and
`texture/ui_of_aiattack.dds`. The tab, old icon files and all prior command
entries remain in place.
Merge them into your test package and verify the final effective files,
including the UI with no private overrides. This implementation targets the
English UI and a single-quoted tab layout. It refuses duplicate commands,
conflicting icons and ambiguous namespaces. Existing game files and client
packages are excluded.

## In-game verification

Open Commands and scroll right past Other. Confirm all eight labeled icons under
AI, then drag them to the toolbar and check clicks and number keys. Test on foot,
in a vehicle and during PvE combat. Check group leader authorization with a
second player. Try Warp to Me both on foot and from a parked vehicle. Verify
that a second immediate request, combat, indoor locations, a mounted Rannik
and an ungrouped request cannot move anyone. Verify earlier commands, player macros and unrelated tabs still
work after relogging. The offline suite does not establish in-game behavior.
