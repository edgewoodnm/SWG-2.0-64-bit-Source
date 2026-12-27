# Experimental AI command tab

This source patch extends the command browser on a compatible SWG client. It uses the ordinary draggable command pages and toolbar action path. Match it with the AI command table, icons, UI and server handlers in the sibling modules.

* The AI tab has the data name `@ui_command:command_tab_ai` and uses the same page as Other. The display group is the engine CRC of lowercase `ai`. The eight rows use visibility 3 and distinct localized names.
* The commands are `aiInvite`, `aiFollow`, `aiGuard`, `aiHoldFire`, `aiStatus`, `aiDismiss`, `aiRecall` (Warp to Me) and `aiAttack`. Authorization and behavior belong on the server. The native browser selects entries by display group, so adding Attack requires only the matching data and server hooks on clients already using this patch.
* The companion sends one plain personal system message per eligible human member. A grouped recipient's client directs the exact prefix `[AI] Rannik - ` with a nonempty body to the existing Group channel. The marker is local to the client's network listener. Ordinary chat, local synthetic messages, broadcasts, quest messages and out-of-band payloads retain their existing routes.
* This is presentation in the recipient's Group channel. It does not create a chat-server account, transmit a player-authored message or add a second Group tab. The receiving server script must enforce party membership, privacy and command eligibility. A prefix is never an authorization check.

## Build and test

Review `ai-command-browser.patch` against your client source tree. Run `git apply --check` with the path to the patch from the checkout root, then apply it in a development checkout. Rebuild both clientUserInterface and swgClientUserInterface and relink your client. Use the matching client resources and server tables in a test environment.

Run `python test_native.py` for the offline checks. To test the changed routing branches without game files, redirect `python test_native.py --emit-cpp` into a temporary C++ file and compile with C++14 and assertions enabled. The stand-ins exercise category isolation, all 256 message flag values, grouping and prefix validation.

In game, check that AI appears beside Other. Drag all eight unique entries to the toolbar and check that they survive relogging and invoke their respective server handlers. Verify that Attack sends `/aiAttack` for the selected NPC. Verify that Warp to Me sends `/aiRecall` and cannot be used by an outsider to take Rannik away from the group. Check a second party member and an outsider for delivery. Confirm one reply in chat tabs subscribed to Group, no extra system echo, and normal handling of unrelated system and player messages.

This directory provides integration changes only. Game sources, game data, executable files and deployment tooling are excluded. Existing third-party terms remain in force.
