"""Test the Live and Dev QA shutdown and focus fixes on a separate client tree."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from apply import HERE, overlay, patch, read_source
from dev_qa import QA_UNITS
from focus_test import build_fixture
from shutdown_focus import FOCUS_UNITS
from test_overlay import require


def block(text, marker, indent=""):
    require(text.count(marker) == 1, "Review changed source near " + marker)
    start = text.index(marker)
    stop = "\n" + indent + "}"
    return text[start:text.index(stop, start) + len(stop)] + "\n"


def toolbar(folder, sources, fixed):
    scene = sources["SwgCuiToolbar.cpp"]
    icons = sources["CuiIconManager.cpp"]
    branch = block(scene, "if (message.isType (Game::Messages::SCENE_CHANGED))", "\t")
    methods = block(icons, "static UIPage const * getIconRootPage()", "\t") if fixed else ""
    for marker in (
        "UIImageStyle * CuiIconManager::getFallback (",
        "UIButtonStyle * CuiIconManager::getFallbackButton (",
        "UIImageStyle * CuiIconManager::findIconImageStyle(",
        "UIImageStyle * CuiIconManager::findIconImageStyle (",
        "UIButtonStyle * CuiIconManager::findButtonStyle (",
        "UIImageStyle * CuiIconManager::findIcon (",
    ):
        methods += block(icons, marker)
    (folder / "toolbar_scene.inc").write_text(branch, encoding="latin1")
    (folder / "toolbar_methods.inc").write_text(methods, encoding="latin1")
    compile_and_run(folder, HERE / "toolbar_fixture.cpp", f"/DFIXED={int(fixed)}")


def compile_and_run(folder, source, *flags):
    subprocess.run(["cl", "/nologo", "/EHsc", "/std:c++17", "/MT", "/O2", *flags,
                    "/I" + str(folder), source, "/Fe:test.exe"], cwd=folder, check=True, timeout=90)
    subprocess.run([folder / "test.exe"], cwd=folder, check=True, timeout=15)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--git", action="store_true")
    parser.add_argument("--compile", action="store_true", help="Run synthetic C++ tests with MSVC")
    args = parser.parse_args()
    stable = overlay(args.source, args.git)
    trial = overlay(args.source, args.git, dev_qa=True)
    live = overlay(args.source, args.git, live=True)
    require(live == trial, "Live 0.1.20 and Dev QA 0.1.27 should yield identical public edits")
    require(FOCUS_UNITS is not QA_UNITS, "Separate the Live and QA selections")
    require({Path(p).name for p in FOCUS_UNITS} == {
        "SwgCuiToolbar.cpp", "CuiIconManager.cpp", "Os.cpp", "Graphics.cpp", "DirectInput.cpp"
    }, "Unexpected Live fixes")
    try:
        overlay(args.source, args.git, dev_qa=True, live=True)
    except ValueError:
        pass
    else:
        raise AssertionError("Combined profiles accepted")
    require(len(stable) == 15 and len(trial) == 18, "Unexpected source set")
    require(trial.keys() == stable.keys() | QA_UNITS.keys(), "Incomplete Dev QA overlay")
    for name in stable.keys() - QA_UNITS.keys():
        require(stable[name] == trial[name], "Unrelated change in " + name)

    before, after = {}, {}
    for path, spec in QA_UNITS.items():
        data = stable[path] if path in stable else read_source(args.source, path, args.git)
        data = data.replace(b"\r\n", b"\n")
        require(patch(path, data.replace(b"\n", b"\r\n"), spec) == trial[path], path)
        for bad in (data + b"\n", trial[path]):
            try:
                patch(path, bad, spec)
            except ValueError:
                continue
            raise AssertionError("Accepted changed or previously patched " + path)
        before[Path(path).name] = data.decode("latin1")
        after[Path(path).name] = trial[path].decode("latin1")

    require(after["CuiIconManager.cpp"].count("getIconRootPage()") == 7, "Icon lookup guards")
    require("ExitChain::isRunning()" in after["SwgCuiToolbar.cpp"], "Exit guard")
    require("GetForegroundWindow() == ms_window" in after["Os.cpp"], "Foreground ownership")
    require("Os::wasFocusLost()" in after["Graphics.cpp"], "Pending cursor state")
    require("KeyboardDevice::unacquire()" in after["DirectInput.cpp"], "Keyboard reset")
    focus_source = build_fixture(after)
    if args.compile:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            toolbar(folder, before, False)
            toolbar(folder, after, True)
            focus = folder / "focus.cpp"
            focus.write_text(focus_source, encoding="latin1")
            compile_and_run(folder, focus, "/W4", "/WX")
    print("PASS. Live 0.1.20, Dev QA 0.1.27, original 0.1.19, CRLF and refusal checks.")


if __name__ == "__main__":
    main()
