"""Prepare an offline overlay for a separately obtained Windows x64 source tree."""
import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

from edits import BASE, HEADERS, HERE, UNITS


def verify(path, data, expected):
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{path} differs from the expected source or edit. Stop and review.")
    return data


def patch(path, data, spec):
    old, new, changes = spec
    src = verify(path, data.replace(b"\r\n", b"\n"), old)
    offsets = [0]
    for line in src.split(b"\n"):
        offsets.append(offsets[-1] + len(line) + 1)
    result = bytearray()
    start = 0
    for line, column, remove, text in changes:
        position = offsets[line - 1] + column
        if not (1 <= line < len(offsets) and column >= 0 and remove >= 0
                and start <= position < offsets[line] and position + remove <= len(src)):
            raise ValueError(f"Invalid span in {path} at line {line}")
        result.extend(src[start:position])
        if callable(text):
            text = text(src)  # Move existing code from the verified local input.
        result.extend(text.encode("ascii"))
        start = position + remove
    result.extend(src[start:])
    return verify(path, bytes(result), new)


def read_source(root, path, from_git):
    if from_git:
        return subprocess.check_output(["git", "-C", str(root), "show", BASE + ":" + path])
    return (root / path).read_bytes()


def overlay(root, from_git=False, dev_qa=False, *, live=False, controllers=False, live_controllers=False, craft_survey=False):
    if sum(bool(flag) for flag in (live, dev_qa, controllers, live_controllers, craft_survey)) > 1:
        raise ValueError("Select only one client profile.")
    files = {}
    layers = [UNITS]
    if live or live_controllers:
        from shutdown_focus import FOCUS_UNITS
        layers.append(FOCUS_UNITS)
    elif dev_qa or controllers or craft_survey:
        from dev_qa import QA_UNITS
        layers.append(QA_UNITS)
    if controllers or live_controllers or craft_survey:
        from controller_profile import CONTROLLER_UNITS
        layers.append(CONTROLLER_UNITS)
    for layer in layers:
        for path, spec in layer.items():
            data = files[path] if path in files else read_source(root, path, from_git)
            files[path] = patch(path, data, spec)
    if craft_survey:
        from craft_survey_profile import UNITS as recovery_units
        for path, (transform, expected) in recovery_units.items():
            data = read_source(root, path, from_git).replace(b"\r\n", b"\n")
            result = transform(path, data.decode("ascii")).encode("ascii")
            files[path] = verify(path, result, expected)
    for path, digest in HEADERS.items():
        data = (HERE / Path(path).name).read_bytes().replace(b"\r\n", b"\n")
        files[path] = verify(path, data, digest)
    return files


def write_new(folder, files):
    folder.mkdir()
    for path, data in files.items():
        dest = folder / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open("xb") as f:
            f.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Root containing src/")
    parser.add_argument("--git", action="store_true", help="Read the pinned local commit instead of files")
    profile = parser.add_mutually_exclusive_group()
    profile.add_argument("--live", action="store_true", help="Live 0.1.20 with shutdown and focus fixes")
    profile.add_argument("--dev-qa", action="store_true", help="Dev QA 0.1.27")
    profile.add_argument("--controllers", action="store_true", help="Dev QA 0.1.28 with gamepads")
    profile.add_argument("--live-controllers", action="store_true", help="Live 0.1.21 with gamepads")
    profile.add_argument("--craft-survey", action="store_true", help="Dev QA 0.1.29 with crafting and survey recovery")
    parser.epilog = "Omit all profile flags for the original 0.1.19 overlay."
    parser.add_argument("--out", type=Path, help="Write to a new directory, otherwise check only")
    args = parser.parse_args()
    files = overlay(args.source, args.git, args.dev_qa, live=args.live,
                    controllers=args.controllers, live_controllers=args.live_controllers,
                    craft_survey=args.craft_survey)
    if args.out:
        write_new(args.out, files)
    print(f"Verified {len(files) - len(HEADERS)} source files and {len(HEADERS)} new headers.")


if __name__ == "__main__":
    main()
