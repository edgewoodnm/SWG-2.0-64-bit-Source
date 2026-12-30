# Crafting and survey recovery

Experimental Windows x64 changes for Dev QA 0.1.29. These changes use the existing protocol and require no new game assets, tool templates or server scripts.

## What to test in game

1. Open a crafting tool and choose a familiar schematic. Advance to the ingredient screen, complete an item and repeat with another schematic. Check the Next button, double-click and any existing crafting macro.
2. If a download hangs before the ingredient screen, use **Cancel**. Reopen the same tool and select the same recipe. On a second hang, leave the dialog alone. Each wait (slots, then synchronized schematic) has its own 20-second limit while the UI is running. Check that you can reopen the tool without logging out.
3. Use an existing mineral survey tool. Expand the list, select an actual resource, then press **Survey**. Check **Sample** when it is safe to do so. Close and reopen the tool and try both shortcuts. Repeat after switching to a different tool and back. No need to craft a replacement.
4. After a resource disappears from the refreshed list, check that the old results and selection clear. Pick a current resource and try again. Changing tools should restore only that tool’s valid selection.
5. If anything still stalls, record the character, planet, local time with time zone, tool type, resource or recipe, and last button or command. Note whether Cancel, reopening or switching tools changed the result. Share privately with QA.

## Implementation and limits

The client tracks the player, tool and current wait. A cancellation or deadline can close an unfinished selection before ingredients are transferred. It never resends a craft request or imposes a timer on assembly, experimentation or production. A ready object can complete the wait even if its notification was missed.

Survey and Sample use the current resource leaf. A refreshed list clears obsolete per-tool defaults, including the shortcut path. Empty and zero-width results are handled without plotting invalid coordinates. This does not force a list refresh or repair a server-side busy tool.

The protocol cannot distinguish all late replies from a new request on the same tool. Survey point replies have no tool or resource identifier. Offline tests exercise the affected C++ methods with synthetic messages, trees and queues. A real trader session is still needed to confirm the reported symptoms.

## Offline checks

From this module in an x64 Visual Studio developer shell, use a separate, unmodified checkout of the client revision listed in the README.

```powershell
python -B apply.py <client-root> --git --craft-survey
python -B craft_test.py <client-root>
python -B survey_test.py <client-root>/src
```

The first command checks the cumulative profile. The two replays read local source files, compile fixtures in temporary folders and run without a game login. Only original changes and test scaffolding are included. Upstream code, game data, player records, launcher packages, operational scripts and server files are excluded.
