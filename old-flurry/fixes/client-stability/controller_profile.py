"""Gamepad edits shared by Live 0.1.21 and Dev QA 0.1.28, relative to their previous overlays."""

from edits import HERE


PAD_HEADERS = "\n" + "\n".join(
    (HERE / name).read_text("ascii") for name in ("controller_core.h", "controller_win.h")
) + "\n"

BUTTON_EDGES = """\
		if (flags & downFlags[b]) OfPad::physicalMouse(button, true);
		if (flags & upFlags[b]) OfPad::physicalMouse(button, false);
"""

SELECT_SLOT = """\

        if (OfPad::modern(lpddi))
            return DIENUM_CONTINUE;
        int freeSlot = 0;
        while (freeSlot < cms_numberOfJoysticks && ms_joystickDevice[freeSlot])
            ++freeSlot;
        if (freeSlot == cms_numberOfJoysticks)
            return DIENUM_STOP;

"""

CHOOSE_MODE = """\

#include "clientUserInterface/CuiManager.h"
#include "clientGame/Game.h"
#include "UIManager.h"

namespace OfPad {
int detected();
int inputMode() {
    // OfPad::Mode. No gameplay actions on the login screen, in chat or in transit.
    if (!Game::getPlayer() || Game::isSceneLoading() || Game::isPlayingCutScene() ||
        CuiManager::getKeyboardInputActive())
        return 0;
    UIWidget const * const focus = UIManager::gUIManager().GetFocusedLeafWidget();
    if (focus && (focus->IsA(TUITextbox) || focus->IsA(TUIWebBrowser)))
        return 0;
    if (CuiManager::getPointerInputActive()) return 3;
    if (Game::isHudSceneTypeSpace()) return Game::getPlayerPilotedShip() ? 2 : 0;
    return 1;
}
}
"""

REPORT_SCAN = """\
        DirectInput::reaquireJoystick();
        int const kind = OfPad::detected();
        char const * status = 0;
        if (kind == 2)
            status = "PS5 DualSense connected. Flight: left stick steers, right looks, L1/R1 roll, R2 guns, L2 missiles. D-pad up/down changes throttle.";
        else if (kind == 1)
            status = "Xbox / XInput connected. Flight: left stick steers, right looks, LB/RB roll, RT guns, LT missiles. D-pad up/down changes throttle.";
        else if (DirectInput::getNumberOfJoysticksAvailable() > 0)
            status = "Joystick detected. No active Xbox or PS5 controller.";
        else if (kind < 0)
            status = "Modern gamepads are disabled in the client configuration.";
        else
            status = "No controller detected. Connect a USB data cable or pair it in Windows, then use Find Controllers again.";
        CuiSystemMessageManager::sendFakeSystemMessage(Unicode::narrowToWide(status));
"""

CONTROLLER_UNITS = {
    "src/engine/client/library/clientDirectInput/src/win32/DirectInput.cpp": (
        "fd351619591b869f0563f88c0661ff77cd595382557141c366a2dac73f550afa",
        "a67062159793560012571d52179349d954b4402bbb1a5c6ca62ba2851613b7f6",
        [
            (342, 0, 0, PAD_HEADERS),
            (706, 0, 176, "\tOfPad::physical(static_cast<int>(key), pressed);\n"),
            (896, 0, 152, BUTTON_EDGES),
            (960, 0, 133, "\t\t\tOfPad::physicalMouse(button, (od.dwData & 0x80) != 0);\n"),
            (1806, 0, 32, SELECT_SLOT),
            (1807, 103, 29, "freeSlot"),
            (1812, 21, 29, "freeSlot"),
            (1866, 0, 39, "\treturn ms_numberOfJoysticksAvailable + (OfPad::active() ? 1 : 0);\n"),
            (1967, 0, 0, "\tOfPad::start();\n"),
            (2005, 0, 0, "\tOfPad::stop();\n"),
            (2137, 0, 113, "\t\tfor (Devices::iterator i = ms_devices.begin(); i != ms_devices.end(); )\n"),
            (2143, 0, 38, ""),
            (2145, 0, 43, "\t\t\t\ti = ms_devices.erase(i);\n"),
            (2167, 0, 0, "\t\tOfPad::reset();\n"),
            (2202, 0, 0, "\tOfPad::update(readInput);\n"),
            (2502, 0, 0, "\tOfPad::search(true);\n"),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptControls.cpp": (
        "1e4ded15c4b36005aef37c55ae4f323f2c8619dc548162fbf84ea8792f275faf",
        "3a977cc984076ba65954604c05ff9a46e692e6712594446f03621548c27384b3",
        [
            (25, 0, 0, CHOOSE_MODE),
            (83, 0, 389, REPORT_SCAN),
        ],
    ),
}
