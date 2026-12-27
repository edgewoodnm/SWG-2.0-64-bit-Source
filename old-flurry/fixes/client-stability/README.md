# Old Flurry Windows x64 client fixes • 0.1.19

Final (Malakai) developed the upstream native client. Old Flurry contributed these graphics, manual flight and settings fixes. The Old Flurry credit and noncommercial reuse terms cover only Old Flurry’s original contributions. Upstream code and third-party components retain their own terms.

This source kit needs a separately obtained client tree at commit `0dc21e65c213a429628aaf3d51f2a6625c108737`. It contains edits for 13 C++ files, two new headers and offline tests. It omits the upstream tree, client binaries, game assets, launcher, server, player files, private toolbar changes and unrelated patches.

## Apply in a clean checkout

Use Python 3.10 or later. Run the following from this directory. Substitute your source root containing `src/` and choose a new output directory outside the checkout.

```text
python -B test_overlay.py ../client
python -B apply.py ../client --out ../client-overlay
```

If the local Git checkout contains unrelated changes, read the pinned commit directly. The Git mode uses local objects. It leaves your working tree alone.

```text
python -B test_overlay.py ../client --git
python -B apply.py ../client --git --out ../client-overlay
```

Without `--out`, the tool only checks the candidate in memory. It verifies SHA-256 before and after edits with line endings normalized to LF. A different baseline or existing output directory stops the operation. Review the generated overlay against the exact baseline. Copy its `src/` tree over a clean build checkout, retaining the same directory layout. Merge the edits manually if you have local customizations. Keep generated files in your own build area because they include upstream code.

Rebuild the Windows x64 client and the affected libraries using your normal Release solution and native dependencies. Rebuild sharedFoundation, sharedUtility, clientDirectInput, clientGraphics, clientGame, clientUserInterface and swgClientUserInterface together. The two headers sit alongside their respective source files. The shared library changes use Windows APIs and are intended only for this client build.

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

Old Flurry checked both source modes against the pinned commit. Eleven resulting units matched the release sources after newline normalization. The other two differed only by earlier toolbar edits excluded here. The timing test passed at eight frame rates from 30 through 500 FPS. These checks do not establish a complete upstream build or smooth flight on every GPU.

For gameplay QA, select each Vulkan mode, accept, exit and restart. Verify the active renderer after closing a second window. Compare manual turns in cockpit and chase views with autopilot and docking. Test two clients saving different settings in reverse order, switch pilots, reset the cockpit controls and try both OK and Cancel after changing AFK tabs. Revert in a separate build tree by restoring your pre-test sources, configuration and wrappers.
