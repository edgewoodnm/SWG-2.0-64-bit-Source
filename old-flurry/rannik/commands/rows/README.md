# Experimental AI command rows

This Python 3 helper installs eight commands or upgrades the seven-command trial on a compatible SWG DTII version 0001 command table. Supply your own client and server tables. Run the merge independently for each one. Keep both originals for rollback. The output must be a new file.

~~~sh
python -I -B test_ai_rows.py
python -I -B ai_rows.py original.iff candidate.iff
~~~

The merger appends `aiInvite`, `aiFollow`, `aiGuard`, `aiHoldFire`, `aiStatus`, `aiDismiss`, `aiRecall` and `aiAttack`. When all seven previous commands already match, the merger appends only Attack. A partial or altered command set fails validation. The merger preserves the existing cells byte for byte. Only the enclosing lengths and row count change in the original portion. It checks for conflicting command names and hashes, unsupported layouts and changes to the expected movement permissions. The tests generate a synthetic table with reordered fields.

Each command runs immediately on the requesting player. Attack uses the optional targeting fields of `tellpet` so the server can explain why a missing or ineligible target was rejected. It must validate the selected NPC before firing. The temporary script `old_flurry.CrewTravel` supplies matching methods from `cmdAiInvite` to `cmdAiAttack`. The display group is `ai` with visibility 3. Movement and state permissions follow the supplied `tellpet` row. The script must independently validate the leader, group, location and AI actor before acting.

These rows require a matching script and client UI resources. They leave the existing invitation and chat rows untouched. Check later command tables for overrides, compare the resulting tables, and verify all eight actions in a controlled game session before release.
