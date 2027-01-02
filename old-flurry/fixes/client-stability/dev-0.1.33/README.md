# Dev QA 0.1.33 Windows x64 login recovery

This experimental update addresses lost commands after returning to character selection and entering the game again. A delayed close from the previous connection could clear the replacement connection. Offline tests reproduce that sequence. A tester still needs to confirm its role in actual gameplay.

## What changes

- Track the newest cluster connection from construction through destruction. An old connection still releases its buffers but cannot announce a disconnect for the new one.
- On the first scene of a connection or a change of character, discard old local commands while the player is detached. Keep normal queue handling for an attached player and during ordinary zoning.
- Clear outstanding object menu requests, retries and ground targeting state at that boundary. Keep the global request sequence moving forward.
- Reset the ground and space toolbar displays independently. Restore the selected ground action without executing it or saving settings. Wait for a selected item to become available.

## Apply and test

Use Python 3.10 or newer, a C++14 compiler and a separately obtained copy of Final (Malakai)'s x64 client at `0dc21e65c213a429628aaf3d51f2a6625c108737`. Keep the sibling [0.1.32 toolbar module](../dev-0.1.32/toolbar/) in place. This overlay includes its changes, including the unchanged combat reset. Start from the pinned upstream source and apply this overlay once.

Run the following from this directory. On Windows, use an x64 Visual Studio developer prompt. Use `--git` to read local Git objects at the pinned commit. Omit that option to check files in a clean source tree.

```text
python -B test_toolbar.py PATH_TO_CLIENT --git
python -B apply_login.py PATH_TO_CLIENT --git --out NEW_OUTPUT
```

Without `--out`, the exporter checks the six input and output hashes in memory. Use a fresh output folder outside both source trees. Keep generated files private because they contain upstream code. Merge these changes with your existing edits, especially earlier toolbar and networking fixes. Review the six files together and rebuild `clientGame`, `clientUserInterface` and `swgClientUserInterface` before relinking the client.

The test compiles a small replay using the edited blocks and selected methods from your local source. It exercises delayed closes, ordinary disconnects, object menu retries, stale HUD ownership, 100 alternating reconnects and character switches, zoning, and delayed item loading. The player, transport, timing and UI are simulated. This test cannot establish the cause of a particular disconnect or verify a full client build.

## Gameplay checks still needed

1. Log out to character selection and re-enter the same character several times. Repeat with a different character. Try a toolbar key, a click, a typed command, movement and the same object's radial menu each time.
2. Check a selected ability and a selected inventory item. Neither should fire on login. Verify that normal zoning preserves combat state, then switch between ground and space.
3. Confirm a real disconnect still reaches the login screen and that two client windows keep separate selections.

There are no new server, protocol or asset dependencies. The module omits custom toolbar rows, diagnostic callbacks, binaries, game data and deployment tools. Old Flurry's noncommercial credit terms apply only to its contributions. Upstream and third-party code retain their own terms.
