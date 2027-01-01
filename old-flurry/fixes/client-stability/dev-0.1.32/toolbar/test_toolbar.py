"""Check four guarded source edits and execute their added code in a standalone fixture."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apply_toolbar as patch


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--compiler", default="cl" if os.name == "nt" else "c++")
    args = cli.parse_args()
    units = patch.build(args.source, args.git)
    assert len(units) == 4
    for name, result in units.items():
        base = patch.read_unit(args.source, name, args.git).replace(b"\r\n", b"\n")
        assert patch.transform(name, base.replace(b"\n", b"\r\n")) == result
        for bad in (b"", result, base + b" "):
            try:
                patch.transform(name, bad)
            except ValueError:
                continue
            raise AssertionError("Accepted changed input for " + name)
    files = {Path(n).stem: raw.decode("latin1") for n, raw in units.items()}
    queue = files["ClientCommandQueue"]
    drain = queue[queue.index("void ClientCommandQueue::executeClientCommands()"):]
    assert drain.index("Entry const e =") < drain.index("ms_clientOnlyQueue.pop();") < drain.index("m_cppHook")
    network = files["GameNetwork"]
    login = network[network.index("void GameNetwork::connectConnectionServer("):]
    assert login.index("firstSceneOnConnection = true;") < login.index("disconnectConnectionServer();")
    assert "else if (s_activeToolbar == this)" in files["SwgCuiToolbar"]
    fixture = (HERE / "fixture.cpp").read_text(encoding="ascii")
    for tag in ("COMBAT", "NETWORK", "QUEUE", "BIND"):
        added = getattr(patch.edits, tag)
        assert sum(source.count(added) for source in files.values()) == 1
        assert fixture.count("// " + tag) == 1
        fixture = fixture.replace("// " + tag, added)
    with TemporaryDirectory() as d:
        scratch = Path(d)
        out = scratch / "export"
        patch.export(args.source, out, units)
        assert {f.relative_to(out).as_posix(): f.read_bytes() for f in out.rglob("*") if f.is_file()} == units
        (scratch / "run.cpp").write_bytes(fixture.encode("ascii"))
        exe = "run.exe" if os.name == "nt" else "run"
        if Path(args.compiler).stem.lower() in ("cl", "clang-cl"):
            flags = ["/nologo", "/W4", "/WX", "/EHsc", "/MT", "/std:c++14", "run.cpp", "/Fe:" + exe]
        else:
            flags = ["-std=c++14", "-Wall", "-Wextra", "-Werror", "run.cpp", "-o", exe]
        subprocess.run([args.compiler, *flags], cwd=scratch, check=True, timeout=90)
        subprocess.run([str(scratch / exe)], cwd=scratch, check=True, timeout=20)


if __name__ == "__main__":
    main()
