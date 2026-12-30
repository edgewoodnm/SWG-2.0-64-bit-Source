# Xbox and PS5 controllers for Windows x64

Live 0.1.21 and Dev QA 0.1.28 support flying and playing on foot. DualSense support is experimental. The client sends controls through the game's existing input system. Keyboard and mouse stay available. This is a client change only.

## Connect and find

1. Turn on one Xbox controller or PS5 DualSense. Connect a USB data cable or pair it with Windows first. Close external programs that also turn your gamepad into key presses for the game.
2. Close all game windows and Setup, restart your usual launcher, update if prompted and press Play. In **Options → Controls**, press **Find Controllers**. The message identifies Xbox / XInput or PS5 DualSense, including when it was already connected. A standard flight stick still uses the joystick controls.
3. Set **Starship Piloting Mouse Mode** to **Automatic** for testing. In the cockpit, try a slow turn. Adjust **Joystick Dead Zone**, **Joystick Sensitivity** and **Invert Joystick Pitch** as needed. Start at 0.10 dead zone and 1.0 sensitivity. The right stick follows the existing **POV Hat Mode** setting. Snap returns to centre on release. Pan uses the pan speed setting.
4. Centre the sticks and release buttons on login, after opening or closing menus, after switching windows, and after plugging in. Allow a moment for detection. Press **Find Controllers** again if the device changes.

## Default pilot layout

| Action | Xbox | DualSense |
|---|---|---|
| Steer and pitch | Left stick | Left stick |
| Look around | Right stick | Right stick |
| Roll left / right | LB / RB | L1 / R1 |
| Fire guns / missiles | RT / LT | R2 / L2 |
| Raise / lower throttle | D-pad up / down | D-pad up / down |
| Stop / full throttle | D-pad left / right | D-pad left / right |
| Closest enemy / next enemy | A / Y | Cross / Triangle |
| Booster / countermeasures | X / B | Square / Circle |
| Match speed / centre view | Press left / right stick | L3 / R3 |
| Toggle pointer / Escape | View / Menu | Create / Options |

Select a ship before matching speed. Press the left stick again to copy a change in target speed. For missiles, keep the target in range and near the centre of your sights. Wait for the lock indicator or tone, then press the left trigger.

The default pitch behaves like a flight stick. Pull back to raise the nose. The native yaw, pitch, POV and weapon bindings must be present in the active pilot keymap. Equipped weapons, the current weapon group, target locks and cooldowns still apply. Space flight controls are for the pilot seat. No special gunner layout is included.

## Default on-foot layout

| Action | Xbox | DualSense |
|---|---|---|
| Move and strafe | Left stick | Left stick |
| Look or move the pointer | Right stick | Right stick |
| Jump / cycle target | A / X | Cross / Square |
| Primary / secondary mouse action | RT / LT | R2 / L2 |
| Toolbar slots 1, 2, 3, 4 | D-pad up, right, down, left | D-pad up, right, down, left |
| Toolbar slots 5, 6, 7 | LB, RB, Y | L1, R1, Triangle |
| Escape | B or Menu | Circle or Options |
| Toggle pointer | View | Create |

In pointer mode the right stick moves the pointer and A or Cross clicks. Close chat, modal prompts and text fields before flying. Ground movement uses W, S, Q and E, so custom keymaps may change these actions. The controller does not rewrite your keymap.

## Scope and verification

The client handles one active controller. Search gives priority to XInput in slot order, followed by a native DualSense or DualSense Edge. A virtual Xbox device can take precedence over the physical Sony device. Pairing, rumble, adaptive resistance, touchpad gestures, headset audio and a full controller-only login are outside this patch.

When a pad is present, Automatic can select Cockpit Camera. For mouse flight select Virtual Joystick or disconnect the controller. To return to legacy input at startup set `modernGamepads=false` under `[ClientDirectInput]` in a local configuration file the client reads. Remove the override to re-enable it. The legacy joystick setting and controller selection are otherwise preserved.

The optional source overlay targets the x64 game. Build both patched units with the Windows SDK and the normal client DirectInput dependencies. XInput 9.1.0 and COM are linked from the Windows SDK. No extra runtime package, content archive or server script is needed. Run `python -B controller_test.py` in an x64 Visual Studio developer shell for a synthetic Xbox and DualSense replay.

Hardware detection and the compiled replay are separate from in-game verification. Check both transports, focus changes, disconnect during sustained fire, simultaneous keyboard and mouse use, travel, pitch inversion and both camera modes. An Xbox player reported a successful Dev QA test. Individual actions and connection types still need wider testing. Physical DualSense testing is pending.
