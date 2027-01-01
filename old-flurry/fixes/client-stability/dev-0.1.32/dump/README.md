# Macro stop shortcuts

**Experimental Windows x64 client patch.** Enter `/dump` or `/dumpp` in chat to stop paused commands and repeating macros in the current client. Both forms use the existing `dumpPausedCommands` handler. This does not undo completed actions, cancel combat abilities already sent to the server or affect another client.

## Why the spelling matters

The original action is still called `dumpPausedCommands`. When an exact match is missing, the command parser accepts the first matching abbreviation in sorted order. A command list that includes `dumpObjectInformation` puts that candidate ahead of the paused-command action. Typing the extra “p” narrows the prefix. The exact list visible to a given player depends on the command tables and parser filters.

The chat strategy now recognizes the two bare spellings after its normal exact-match checks and before generic abbreviation matching. It resolves the full stop command in the current player's command table and passes it back through the normal parser. Queue behavior, permission checks, localized feedback and full command names stay in place. Arguments, other prefixes and missing actions fall through to normal processing. This does not register a new global command or change tab completion.

## Verify and build

Use Python 3.10 or later and client revision `0dc21e65c213a429628aaf3d51f2a6625c108737`. Run the following from this directory in an x64 developer prompt. Use a clean checkout with `src/` or use `--git` to read the pinned local commit. The test needs C++14 with assertions enabled. Use `--compiler` on the test command to specify a different C++ compiler.

```text
python -I -B test_dump.py PATH_TO_CLIENT --git
python -I -B dump.py PATH_TO_CLIENT --git --out FRESH_OUTPUT
```

The script checks the exact original and modified parser hashes after line ending normalization. Without `--out` it only verifies the parser. Use an unused output folder outside your source and this module. Review the one-file overlay in a separate build tree, rebuild clientUserInterface and link the Windows x64 client. The exported file contains upstream code and belongs in your own build environment. No server, asset, keymap or launcher change is required for these shortcuts.

## Gameplay checks

1. Start a harmless local macro that pauses before its second action. Send `/dump` during the pause. Confirm the original stop message and that the second action does not run.
2. Repeat with `/dumpp`, mixed case and `/dumpPausedCommands`. Check the existing empty-queue feedback with no pending macros.
3. Verify a second game window keeps its independent queue. Check that other chat commands work normally. Retest with a normal player and a tester who sees extended commands.

The fixture checks dispatch, exact-match precedence, command boundaries and unavailable or denied commands. In-game behavior still needs a manual check. Final (Malakai) developed the upstream client. Old Flurry credit and noncommercial terms apply only to the original additions and tests.
