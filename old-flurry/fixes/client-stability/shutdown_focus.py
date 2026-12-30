"""Live 0.1.20 shutdown and focus fixes. Coordinates are relative to the stable overlay."""

from edits import block


def foreground_handler(src):
    """Move the original focus callbacks, dropping the superseded state write."""
    lines = src.split(b"\n")
    callbacks = lines[2220:2228] + lines[2229:2233]
    moved = "\n".join(line[2:].decode("ascii") for line in callbacks)
    return "\n" + block("foreground.inc") + moved + "\n"


ICON_ROOT = """\
	// gUIManager() can construct a new singleton after ExplicitDestroy().
	static UIPage const * getIconRootPage()
	{
		if (!s_installed || !UIManager::isUIReady())
			return 0;

		return UIManager::gUIManager().GetRootPage();
	}

"""

REQUIRE_ROOT = """\
	UIPage const * const rootPage = getIconRootPage();
	if (!rootPage)
		return 0;
"""

CHECK_SCENE = """\
		// Scene cleanup also sends this message after UI teardown.
		if (ExitChain::isRunning())
			return;

		if (UIManager::isUIReady() && UIManager::gUIManager().GetRootPage())
"""

FOCUS_UNITS = {
    "src/engine/client/library/clientUserInterface/src/shared/core/CuiIconManager.cpp": (
        "8ed2bcbbd0ddfab785188ed1e2aaed7845fca064ceb540e482d9f48794bc155c",
        "cce4ca313eb16eb1efffb2820cc135b82c6114c3272c86c2f8b90aebd55f6d5e",
        [
            (269, 0, 0, ICON_ROOT),
            (441, 0, 0, REQUIRE_ROOT + "\n"),
            (444, 0, 96, ""),
            (633, 0, 0, REQUIRE_ROOT + "\n"),
            (634, 0, 97, ""),
            (690, 0, 0, "\tif (!getIconRootPage())\n\t\treturn 0;\n\n"),
            (699, 0, 46, ""),
            (703, 0, 97, ""),
            (1356, 0, 0, REQUIRE_ROOT + "\n"),
            (1360, 0, 99, ""),
            (1470, 0, 45, REQUIRE_ROOT),
            (1481, 0, 97, ""),
            (1503, 0, 145, REQUIRE_ROOT),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiToolbar.cpp": (
        "2545163d0a45cc0acf237838f02a3230eb4b6d412b6891a7ec35139f32d58295",
        "5f337c70b3aad4b87713d4fe400f6cd5fcd23a9f386703f69ba037adcb743b0a",
        [
            (52, 0, 0, '#include "sharedFoundation/ExitChain.h"\n'),
            (798, 0, 0, CHECK_SCENE + "\t"),
        ],
    ),
    "src/engine/shared/library/sharedFoundation/src/win32/Os.cpp": (
        "64ff936b50a1927576ec03108eb070a44f74a3617cc9d3ae86c242c22e6fee34",
        "a5a4cf915d54c0e2c9db56bd2110500fec24ceed8d0de148c93997e02bf0c6a3",
        [
            (91, 0, 0, foreground_handler),
            (2121, 0, 146, "\t" * 5 + "updateGameFocus(false);\n"),
            (2141, 0, 197, "\t\t\tif (hwnd == ms_window)\n\t\t\t\tupdateGameFocus(GetFocus() == hwnd);\n"),
            (2155, 0, 335, block("mouse_activate.inc")),
            (2172, 7, 31, "hwnd == ms_window && Os::isFocused()"),
            (2213, 0, 480, block("activate.inc")),
            (2235, 0, 4, "\n" + block("focus_events.inc") + "\n"),
            (2237, 0, 147, "\t\t\tif (hwnd == ms_window && wParam == FALSE)\n\t\t\t\tupdateGameFocus(false);\n"),
            (2526, 18, 0, " && (!ms_engineOwnsWindow || gameInForeground())"),
        ],
    ),
    "src/engine/client/library/clientGraphics/src/win32/Graphics.cpp": (
        "003cbee6e272e528b32c9cbf78c0e6bc78581319b50ad6045bceab90046772bb",
        "f68235dd785d4f65be6822b7196f17113ff4ca8759a5b8c49db62ca2fb5edb77",
        [
            (1664, 0, 0, block("cursor_flush.inc")),
            (1742, 0, 0, block("cursor_clip.inc") + "\n"),
        ],
    ),
    "src/engine/client/library/clientDirectInput/src/win32/DirectInput.cpp": (
        "9d4c5a370c96d0d2bb9dd5edeb0138e1cdaccc268483c59f3d89b04f074ebda4",
        "fd351619591b869f0563f88c0661ff77cd595382557141c366a2dac73f550afa",
        [
            (93, 0, 0, "\t\tvirtual void unacquire();\n"),
            (313, 0, 0, "\n\tbool canReadGameInput()\n\t{\n\t\treturn !Os::engineOwnsWindow() || Os::isFocused();\n\t}\n\n"),
            (526, 0, 0, "\n" + block("keyboard_release.inc")),
            (812, 28, 0, " || !canReadGameInput()"),
            (2118, 0, 23, block("update_devices.inc")),
            (2155, 1, 8, "while (readInput)"),
            (2597, 44, 0, " || !canReadGameInput()"),
            (2614, 22, 0, "canReadGameInput() && "),
        ],
    ),
}
