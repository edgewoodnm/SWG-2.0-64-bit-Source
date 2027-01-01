"""Export four optional x64 client edits to a fresh source overlay."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import edits

BASE = "0dc21e65c213a429628aaf3d51f2a6625c108737"
GAME = "src/engine/client/library/clientGame/src/shared/"
UI = "src/game/client/library/swgClientUserInterface/src/shared/"
PINS = {
    UI + "page/SwgCuiToolbar.cpp": (
        "2545163d0a45cc0acf237838f02a3230eb4b6d412b6891a7ec35139f32d58295",
        "7bf4ecad8bc32767743907d7638e90da3c0c8427b6c69836107ded2c7ed0f3df"),
    GAME + "command/ClientCommandQueue.cpp": (
        "158de2213411f6b6ef72be343666d7b76c2f027726abf38eec8f8847810480ea",
        "87092a4fa6cf1059dbfdc12a6b4f398169bb4242f4acca16a052ad4d3e397f5b"),
    GAME + "combat/GroundCombatActionManager.cpp": (
        "658269b27d79aa5ac1277630fcb091b8dd015f8eb8a4c1f7fa2b014a2eecf4c3",
        "928a3fdd5957219d8a04b89025f3cf9b705f30c00eebfef14656e748c3c5c363"),
    GAME + "network/GameNetwork.cpp": (
        "a0bbc27d938a723617a26235b7b10421ab0778b857e62b04e6d6214c77721a69",
        "746ceb3398169820d699246379f8e0179a32c0947a2b3d47255b1ce721acceed"),
}


def read_unit(source, name, git):
    if git:
        return subprocess.check_output(["git", "-C", str(source), "show", BASE + ":" + name])
    return (source / name).read_bytes()


def transform(name, raw):
    before, after = PINS[name]
    unit = raw.replace(b"\r\n", b"\n")
    if sha256(unit).hexdigest() != before:
        raise ValueError("Review the baseline before merging " + name)
    updated = edits.transform(Path(name).stem, unit)
    if sha256(updated).hexdigest() != after:
        raise ValueError("Unexpected output for " + name)
    return updated


def build(source, git):
    return {name: transform(name, read_unit(source, name, git)) for name in PINS}


def export(source, out, files):
    dst = out.resolve()
    if dst.is_relative_to(HERE) or dst.is_relative_to(source.resolve()) or files.keys() != PINS.keys():
        raise ValueError("Use a new folder outside the patch and client for all four files")
    dst.mkdir(exist_ok=False)
    for name, data in files.items():
        path = dst / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    files = build(args.source, args.git)
    if args.out is not None:
        export(args.source, args.out, files)
    print("PASS four pinned source units")
