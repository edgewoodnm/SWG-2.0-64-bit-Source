"""Verify the pinned source delta and run its isolated dispatch fixture with a C++14 compiler."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import dump


def main():
    if not __debug__:
        raise RuntimeError("Tests require assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--compiler", default="cl" if os.name == "nt" else "c++")
    args = cli.parse_args()
    original = dump.read_unit(args.source, args.git).replace(b"\r\n", b"\n")
    updated = dump.transform(original)
    assert dump.transform(original.replace(b"\n", b"\r\n")) == updated
    assert updated.replace(dump.BLOCK.encode(), b"") == original
    assert updated.index(b"commandParserList[i]->parse") < updated.index(dump.BLOCK.encode()) < updated.index(dump.ANCHOR.encode())
    for bad in (updated, original + b"\n", b""):
        try:
            dump.transform(bad)
        except ValueError:
            continue
        raise AssertionError("Accepted a different parser")
    with TemporaryDirectory() as directory:
        scratch = Path(directory)
        target = scratch / "overlay"
        dump.export(args.source, target, updated)
        assert [p for p in target.rglob("*") if p.is_file()] == [target / dump.UNIT]
        assert (target / dump.UNIT).read_bytes() == updated
        fixture = (HERE / "fixture.cpp").read_text(encoding="ascii")
        marker = "// INSERT_SHORTCUT_HERE"
        assert fixture.count(marker) == 1
        (scratch / "trial.cpp").write_bytes(fixture.replace(marker, dump.BLOCK).encode("ascii"))
        exe = "test.exe" if os.name == "nt" else "test"
        if Path(args.compiler).stem.lower() in ("cl", "clang-cl"):
            flags = ["/nologo", "/W4", "/WX", "/std:c++14", "/EHsc", "/MT", "trial.cpp", "/Fe:" + exe]
        else:
            flags = ["-std=c++14", "-Wall", "-Wextra", "-Werror", "trial.cpp", "-o", exe]
        subprocess.run([args.compiler, *flags], cwd=scratch, check=True, timeout=90)
        subprocess.run([str(scratch / exe)], cwd=scratch, check=True, timeout=20)


if __name__ == "__main__":
    main()
