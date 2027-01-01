"""Check local parser fallback and the fictional HoloNet resources without opening a window."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import attach
import examples


def rejected(fn):
    try:
        fn()
    except ValueError:
        return
    raise AssertionError("Accepted an unexpected input")


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--banner", type=Path, help="Optional JPEG for a Windows SDK resource build")
    args = cli.parse_args()
    body = attach.build(args.source, args.git)
    assert body.count(b"openHoloPanel(") == 2
    assert body.index(b"query.empty() && openHoloPanel(Os::getWindow())") < body.index(b"OldFlurryHolonet::lookup(query)")
    rejected(lambda: attach.transform(body))
    rejected(lambda: attach.transform(b""))
    data = examples.serialize(examples.SAMPLE)
    rows = [r.split(b"\t") for r in data.split(b"\n")]
    assert len(rows) == 5 and all(len(row) == 8 for row in rows)
    assert b"\v## Arrival\v" in rows[0][7]
    assert rows[1][4] == b"/waypoint sample 33 7 -44 Demo South"
    assert rows[2][2] == b"Guides,Space"
    assert all(not row[5] for row in rows)
    panel_code = (HERE / "HoloPanel.cpp").read_text(encoding="utf8")
    assert all('L"' + label + '"' in panel_code for label in examples.TABS)
    rejected(lambda: examples.serialize([]))
    rejected(lambda: examples.serialize([examples.SAMPLE[0][:-1]]))
    for index, text in [(0, "bad\tfield"), (0, "bad\nrow"), (3, "other"), (4, "/waypoint sample 0 0;/second"),
                        (2, "Places,Places"), (2, "Place"), (2, "Guides, Space"), (2, "All"),
                        (4, "/unrelated"), (5, "//other.invalid"), (7, "bad\vseparator")]:
        row = list(examples.SAMPLE[0])
        row[index] = text
        rejected(lambda: examples.serialize([row]))
    if args.banner:
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "inputs"
            examples.resources(args.banner, out)
            subprocess.run(["rc.exe", "/nologo", "/fo", "panel.res", "panel.rc"], cwd=out, check=True, timeout=30)
            result = (out / "panel.res").read_bytes()
            assert data in result and args.banner.read_bytes() in result
            flags = ["/nologo", "/std:c++17", "/EHsc", "/O2", "/MT", "/utf-8", "/W4",
                     "/permissive-", "/DNOMINMAX", "/DUNICODE", "/D_UNICODE"]
            subprocess.run(["cl.exe", *flags, "/c", str(HERE / "HoloPanel.cpp")],
                           cwd=out, check=True, timeout=120)
            code = panel_code
            begin, end = code.index(" void reader(){"), code.index(" int GetDeviceCapsForWindow()")
            assert begin < end
            # Only the test copy omits drawing, clipboard and window interaction during filter().
            isolated = code[:begin] + " void reader(){position();}\n" + code[end:]
            (out / "test_reader.cpp").write_bytes(isolated.encode("utf8"))
            (out / "replay.cpp").write_bytes((HERE / "replay.cpp").read_bytes())
            subprocess.run(["cl.exe", *flags, "replay.cpp", "panel.res", "user32.lib", "kernel32.lib",
                            "gdi32.lib", "ole32.lib", "/Fe:replay.exe"], cwd=out, check=True, timeout=120)
            subprocess.run([str(out / "replay.exe")], cwd=out, check=True, timeout=25)
    print("PASS panel dispatch, fallback, record lengths and invalid input checks")


if __name__ == "__main__":
    main()
