"""Check both controller profiles against a separately obtained Windows client source tree."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch as replace

from apply import overlay, patch
from controller_profile import CONTROLLER_UNITS
from focus_test import build_fixture
from test_dev_qa import compile_and_run, toolbar
from test_overlay import require


# Isolate the focus and keyboard handlers from physical pad discovery.
# controller_test.py exercises the gamepad implementation separately.
PAD_STUBS = r"""
namespace OfPad {
    unsigned background, foreground, resets, physicalEdges;
    void physical(int key, bool down) {
        ++physicalEdges;
        if (down) IoWinManager::queueKeyDown(0, key);
        else IoWinManager::queueKeyUp(0, key);
    }
    void reset() { ++resets; }
    void update(bool active) {
        assert(active == Os::isFocused());
        if (active) ++foreground;
        else ++background;
    }
    struct Audit {
        ~Audit() {
            assert(background >= 240 && foreground > 0);
            assert(resets > 0 && physicalEdges > 0);
        }
    } audit;
}
"""


def reject(call):
    try:
        call()
    except ValueError:
        return
    raise AssertionError("Unsupported input accepted")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--git", action="store_true")
    parser.add_argument("--compile", action="store_true", help="Exercise the patched focus handlers with MSVC")
    args = parser.parse_args()
    qa = overlay(args.source, args.git, dev_qa=True)
    trial = overlay(args.source, args.git, controllers=True)
    live = overlay(args.source, args.git, live=True)
    require(qa == live, "Previous QA and Live profiles diverged")
    # The profiles share controller edits. Live must never pull in a QA-only edit.
    with replace("dev_qa.QA_UNITS", {}):
        release = overlay(args.source, args.git, live_controllers=True)
    require(release == trial, "Live 0.1.21 differs from the tested Dev QA 0.1.28 source")
    require(qa.keys() == trial.keys(), "Unexpected change in the controller output file set")
    changed = {key for key in trial if qa[key] != trial[key]}
    require(len(changed) == 2 and {Path(k).name for k in changed} == {
        "DirectInput.cpp", "SwgCuiOptControls.cpp"
    }, "Unexpected controller source changes")
    for key in changed:
        require(b"\r" not in trial[key], "Line endings in " + key)
        spec = CONTROLLER_UNITS[key]
        require(patch(key, qa[key].replace(b"\n", b"\r\n"), spec) == trial[key], key)
        reject(lambda: patch(key, qa[key] + b"\n", spec))
        reject(lambda: patch(key, trial[key], spec))
    reject(lambda: overlay(args.source, args.git, live=True, controllers=True))
    reject(lambda: overlay(args.source, args.git, dev_qa=True, controllers=True))
    reject(lambda: overlay(args.source, args.git, live=True, live_controllers=True))
    reject(lambda: overlay(args.source, args.git, dev_qa=True, live_controllers=True))
    reject(lambda: overlay(args.source, args.git, controllers=True, live_controllers=True))
    names = ("Os.cpp", "Graphics.cpp", "DirectInput.cpp", "CuiIconManager.cpp", "SwgCuiToolbar.cpp")
    sources = {Path(k).name: v.decode("latin1") for k, v in trial.items() if Path(k).name in names}
    fixture = build_fixture(sources, device_stubs=PAD_STUBS)
    if args.compile:
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            toolbar(folder, sources, True)
            path = folder / "focus.cpp"
            path.write_text(fixture, encoding="latin1")
            compile_and_run(folder, path, "/W4", "/WX")
    print("PASS. Live 0.1.21, Dev QA 0.1.28, controller-only changes and independent profile selection.")


if __name__ == "__main__":
    main()
