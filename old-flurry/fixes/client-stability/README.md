# Old Flurry Windows x64 client fixes

Final (Malakai) developed the upstream native client. Old Flurry contributed controller support and these graphics, manual flight, settings, shutdown and focus fixes. The Old Flurry credit and noncommercial reuse terms cover only Old Flurry’s original contributions. Upstream code and third-party components retain their own terms.

This source kit needs a separately obtained client tree at commit `0dc21e65c213a429628aaf3d51f2a6625c108737`. Choose one profile when running `apply.py`. All profiles omit the upstream tree, client binaries, game assets, launcher, server, player files, earlier private toolbar changes and unrelated patches.

| Profile | Option | Public overlay |
| --- | --- | --- |
| Live 0.1.21 | `--live-controllers` | Live 0.1.20 plus [Xbox and DualSense support](Gamepads.md) |
| Live 0.1.20 | `--live` | Original fixes plus toolbar shutdown and Windows focus fixes |
| Dev QA 0.1.29 | `--craft-survey` | Dev QA 0.1.28 plus experimental [crafting and survey recovery](CraftSurvey.md) |
| Dev QA 0.1.28 | `--controllers` | Dev QA 0.1.27 plus the same controller edits |
| Dev QA 0.1.27 | `--dev-qa` | Same five additional edits as Live 0.1.20 |
| Original 0.1.19 | No profile flag | Graphics, recovery, manual flight and settings fixes |

## Apply in a clean checkout

Use Python 3.10 or later. Run the following from this directory. Substitute your source root containing `src/` and choose a new output directory outside the checkout.

```text
python -B test_overlay.py ../client
python -B apply.py ../client --live-controllers --out ../client-overlay
```

If the local Git checkout contains unrelated changes, read the pinned commit directly. The Git mode uses local objects. It leaves your working tree alone.

```text
python -B test_overlay.py ../client --git
python -B apply.py ../client --git --live-controllers --out ../client-overlay
```

Without `--out`, the tool only checks the candidate in memory. It verifies SHA-256 before and after edits with line endings normalized to LF. A different baseline or existing output directory stops the operation. Review the generated overlay against the exact baseline. Copy its `src/` tree over a clean build checkout, retaining the same directory layout. Merge the edits manually if you have local customizations. Keep generated files in your own build area because they include upstream code.

Rebuild the Windows x64 client and the affected libraries using your normal Release solution and native dependencies. Rebuild sharedFoundation, sharedUtility, clientDirectInput, clientGraphics, clientGame, clientUserInterface and swgClientUserInterface together. The two headers sit alongside their respective source files. The shared library changes use Windows APIs and are intended only for this client build.

## Dev QA 0.1.33

The [experimental login recovery overlay](dev-0.1.33/) includes the 0.1.32 toolbar edits and covers delayed disconnects, command queues, radial menus and restoring the selected action. Start with the pinned upstream source.

## Dev QA 0.1.32

The [experimental module](dev-0.1.32/) includes [macro stop shortcuts](dev-0.1.32/dump/), [toolbar recovery after switching characters](dev-0.1.32/toolbar/) and a [searchable HoloNet window](dev-0.1.32/panel/). Review the separate instructions and tests before combining these updates with earlier profiles.

## Local waypoint lookup

**Experimental, Dev QA 0.1.31.** The [HoloNet overlay](holonet/) adds a local `/holonet` command. It includes synthetic examples and separate tests. Apply it independently of the profiles above. The private destination list and diagnostics are omitted.

## Separate logs for each game window

**Experimental, Dev QA 0.1.30.** This optional part of the update keeps two clients running in the same game folder from overwriting each other’s network and watchdog logs. It preserves the existing timestamps and messages inside each file. It cannot repair a lost connection or explain a stalled command on its own.

Look beside the game executable for a matching pair of files. Both names begin with the process start date and time in UTC and its Windows process ID. Times **inside** the logs use the existing local clock. A numeric suffix distinguishes a reused name.

- `SwgClient_x64_YYYYMMDD-HHMMSS-PID_netstats.log` holds network measurements while connected.
- `SwgClient_x64_YYYYMMDD-HHMMSS-PID_watchdog.log` holds main-loop and stall diagnostics.

Each file stops accepting new lines at 8 MiB. If the folder is unwritable, the game can continue without logs. Previous sessions remain on disk. Keep the relevant pair and review them privately before sharing, since watchdog entries can include module names and stack addresses.

### Build and test the optional layer

Run these commands from this module in an x64 Visual Studio developer PowerShell with Python 3.10 or later and the Windows SDK. Use the separate client checkout at the revision above and two unused output paths. The first command prepares the earlier profile for the replay. The last command creates the complete public overlay to build.

```powershell
$client = "../client"
$prior = "../survey-overlay"
$output = "../session-overlay"
python -B apply.py $client --git --craft-survey --out $prior
$network = Join-Path $client "src/engine/client/library/clientGame/src/shared/network/GameNetwork.cpp"
$focused = Join-Path $prior "src/engine/shared/library/sharedFoundation/src/win32/Os.cpp"
python -I -B logs_test.py $network $focused
python -B logs.py $client --git --out $output
```

The [offline replay](logs_test.py) reads the local, unmodified `GameNetwork.cpp` and the focus-fixed `Os.cpp` from the earlier overlay. It runs temporary test processes with synthetic data to check concurrent writers, file collisions, size limits and reading logs while the writer is running. It does not launch the game.

[logs.py](logs.py) applies the earlier public Dev QA 0.1.29 profile in memory, adjusts only those two diagnostic writers and puts a copy of [session_log.h](session_log.h) beside each source file. Omit `--out` on this last command for a check without writing. Follow the build steps above using only the final output. Verify that two running clients create distinct pairs and that closing one leaves the other’s files intact.

The existing profiles stay unchanged. The public layer excludes private action counters and their integration, release tooling, game files, settings and captured logs. The helper’s third stream is exercised with synthetic lines in the replay. This overlay writes no actions log in the game. No server or asset update is required.

## Xbox and DualSense controllers

Select `--live-controllers` alone to target Live 0.1.21. This profile starts with Live 0.1.20, independently of the Dev QA profile. The controller patch modifies only `DirectInput.cpp` and `SwgCuiOptControls.cpp`. The patcher embeds the controller headers while preparing the output. It requires no new launcher, server scripts, assets or configuration files. Version numbers identify the intended source profiles. Check your launcher for package availability.

Run the profile test from this directory. Use an x64 Visual Studio developer prompt for the standalone C++ tests. The [controller guide](Gamepads.md) covers default bindings and setup. A player reported successful Xbox gameplay on Dev QA. Individual actions and connection types need wider testing. Physical DualSense testing is pending.

```text
python -B test_controller_profile.py ../client --git --compile
python -B controller_test.py
python -B apply.py ../client --git --live-controllers --out ../client-controller-overlay
```

Keep existing player keymaps when testing. For comparison, select `--live` for the previous Live profile or `--controllers` for Dev QA 0.1.28 and choose a different output directory. The tests verify identical controller output, independent Live selection and the two-file change against each previous profile.

## Toolbar shutdown and Windows focus

The original overlay edits 13 C++ files and adds two headers. Live 0.1.20 applies the five entries in `shutdown_focus.py` on top of that overlay. Two entries extend existing edits, bringing the total to 16 C++ files and two headers. Dev QA 0.1.27 selects the same public edits through `dev_qa.py`. The release packages remain separate. The server, game assets and launcher require no changes.

Live already supports windowed mode through `SwgClientSetup_r.exe` and the optional `.include "oldflurry_display.cfg"` at the end of `oldflurry_2026.cfg`. Dev QA 0.1.27 reuses this setup utility from Windows runtime 0.1.16. Setup saves display choices on the player's machine. Leave that file out of packages and preserve it on upgrade. This source overlay excludes the separate Setup utility and all local settings.

Run the shared regression tests and optionally generate the Dev QA overlay in its own directory.

```text
python -B test_dev_qa.py ../client --git
python -B apply.py ../client --git --dev-qa --out ../client-qa-overlay
```

Omit `--git` to use clean source files on disk. To run the native checks, add `--compile` to the test command in an x64 Visual Studio developer prompt with C++17, the Windows SDK and DirectInput headers. The tests compile selected methods from your verified client tree against simulated UI and input devices in a temporary directory.

- `SwgCuiToolbar.cpp` skips slot rebuilding during shutdown or while the UI root is absent. `CuiIconManager.cpp` checks the icon manager and root before six lookups, including cache hits.
- `Os.cpp` checks the foreground window and minimized state before restoring focus. `Graphics.cpp` discards queued cursor moves across focus changes. `DirectInput.cpp` skips background input and clears pending Alt+Enter and menu state when releasing the keyboard.

The three focus files matched both builds after newline normalization. The icon manager also matched Live. The public toolbar omits earlier private edits, and the public icon manager omits separate Dev changes. The offline tests reproduced the earlier shutdown problem and checked icon caches, normal scene changes, delayed activation, 240 background frames, raw mouse input, cursor movement and Alt+Enter.

A tester reported that the fix worked on Dev QA 0.1.27. The report did not specify which scenarios were tried. Confirmation on Live and wider hardware coverage remain open.

For manual QA, fill toolbar slots with an item, a command and a macro. Travel and switch characters. Alt+Tab to a text editor, minimize and restore the game, and repeat with two game windows. Confirm only the foreground window accepts input. Check Enter alone and intentional Alt+Enter after returning. Close each game in turn and verify that icons and layout survive a restart. To rebuild without the shutdown and focus fixes, start from a fresh checkout and omit all profile flags.

## Graphics integration

For the saved renderer choice to take effect, set the following keys once in the effective client configuration. Check that no later launcher override forces a renderer.

```ini
[ClientGraphics]
launcherGraphicsBackend=-1
rasterMajor=7
```

The new default is native DirectX 12. The renderer selects its DirectX 12 path when backend 4 is active. The two Vulkan options require separate x64 components. Old Flurry tested [DXVK 2.6.2](https://github.com/doitsujin/dxvk/releases/tag/v2.6.2) as `d3d9.dll` and [DXVK 1.10.3](https://github.com/doitsujin/dxvk/releases/tag/v1.10.3) as `dxvk_compat_d3d9.dll`. Use the x64 D3D9 library from each release and preserve the required notices. Back up custom wrappers before testing. No DLLs or third-party notices are bundled here.

## Review the edits

- `edits.py` records source coordinates, removed byte counts, new text and digests. The longer additions live in `blocks/`. All coordinates refer to the unmodified baseline. The edits omit the deleted source text.
- `controller_profile.py` uses coordinates relative to the matching Live 0.1.20 and Dev QA 0.1.27 input files. It reads `controller_core.h` and `controller_win.h` from this directory. The output digests cover the full generated source after line endings are normalized.
- `Graphics.cpp` and `SetupSharedFoundation.cpp` share one recovery owner per install. Clean exits and secondary game windows should no longer count as failed starts. Recovery can still select a fallback after a genuine failure.
- `PlayerShipController.cpp` uses measured frame time for local manual flight when the scheduler interval matches one truncated frame. Both the motion model and prediction use the same step. Delayed updates and automatic flight retain their scheduled time.
- Machine preferences save through a short lock and merge. Unedited keys survive another window saving first. For two edits to the same key, the last successful save wins. Camera elasticity follows the character, with the machine value as fallback. Command button opacity and Windows key choices persist.
- Reset Defaults restores cockpit recentering off, offset 0 and zoom 1.5, along with the intended appearance, currency, secondary target and input defaults. AFK drafts survive tab changes until OK or Cancel, and the dialog checks the active pilot before accepting changes.

## Tests

The Python checks cover exact reconstruction, refusal of mismatched or already patched source, and integration points. File mode also compares CRLF input. Run the standalone timing test from an x64 Visual Studio developer prompt.

```text
cl /nologo /W4 /WX /std:c++17 /fp:precise /EHsc /O2 test_flight.cpp /Fe:test_flight.exe
test_flight.exe
```

Old Flurry checked both source modes against the pinned commit. For the original 0.1.19 overlay, eleven resulting units matched the release sources after newline normalization. The other two differed only by earlier toolbar edits excluded here. The timing test passed at eight frame rates from 30 through 500 FPS. These checks do not establish a complete upstream build or smooth flight on every GPU.

For gameplay QA, select each Vulkan mode, accept, exit and restart. Verify the active renderer after closing a second window. Compare manual turns in cockpit and chase views with autopilot and docking. Test two clients saving different settings in reverse order, switch pilots, reset the cockpit controls and try both OK and Cancel after changing AFK tabs. Revert in a separate build tree by restoring your pre-test sources, configuration and wrappers.
