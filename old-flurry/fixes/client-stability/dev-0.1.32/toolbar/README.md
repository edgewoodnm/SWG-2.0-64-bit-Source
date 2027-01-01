# Restore toolbar input after changing characters

This experimental overlay updates four x64 client units together. It handles a stale toolbar or command queue after a soft logout. There is no change to the layout, slot count, saved bindings or server permissions.

- The toolbar listens to scene changes and reacquires its key actions when the active HUD has a player and its first binding is absent or belongs to another toolbar. An unrelated action bound there is left alone.
- The command queue clears old pending work during teardown after detaching the player. An ordinary clear with a player keeps its original path. A local action is copied and removed from the queue before its callback, so a callback that resets the scene cannot cause a second removal.
- The first scene of a fresh connection and a different character reset pending ground inputs, targeting flags, timers and predicted animations. Traveling between zones as the same character on the same connection keeps the current state. Sequence IDs and cooldown history remain separate from this cleanup.

## Offline checks and integration

Use the upstream client at `0dc21e65c213a429628aaf3d51f2a6625c108737`, Python 3.10 or later and a C++14 compiler. From this directory in an x64 developer prompt, run the following. Drop `--git` to read the source files on disk.

```text
python -I -B test_toolbar.py PATH_TO_CLIENT --git
python -I -B apply_toolbar.py PATH_TO_CLIENT --git --out NEW_OUTPUT
```

Without `--out`, the script verifies all four changes in memory. Keep generated code private and use a new output folder outside this module and your source tree. The test inserts the added blocks into a small fixture and verifies transitions, missing or stale actions, unrelated bindings and exact source hashes. It does not simulate a network connection.

Review and merge the four edited units as a set. The public version uses the original toolbar update method and excludes custom row logic and private diagnostic callbacks. If you use any earlier client overlays, merge the changes into your own copies of SwgCuiToolbar.cpp and GameNetwork.cpp before building. Replacing either file outright could discard earlier client fixes. Rebuild clientGame and swgClientUserInterface together, then relink the client.

## In-game checks

Use a non-destructive command on a bound slot. Confirm it works by click and key after soft logout to the same character, another character and a fresh reconnect. Test ground and space HUD changes, ordinary zoning and existing cooldowns. Check that an earlier attack does not fire on the next character and a second game window still handles its own actions.
