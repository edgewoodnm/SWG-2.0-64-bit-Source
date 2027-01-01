"""Check both the parser input guard and exact generated additions, without touching game files."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from argparse import ArgumentParser
from hashlib import sha256

sys.path.insert(0, str(Path(__file__).resolve().parent))
import holonet as mod


def reject(call):
    try:
        call()
    except (ValueError, FileExistsError):
        return
    raise AssertionError("Expected a refusal")


def main():
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    args = cli.parse_args()
    parser = mod.read_parser(args.source, args.git)
    raw = parser.replace(b"\r\n", b"\n")
    result = mod.transform(parser)
    assert mod.transform(raw.replace(b"\n", b"\r\n")) == result
    assert result.count(b"Commands::holonet") == 2 and result.count(b"MAKE_COMMAND (holonet)") == 1
    assert result.count(b'include "HolonetGuide.h"') == result.count(b"OldFlurryHolonet::lookup(query)") == 1
    assert sha256(result).hexdigest() == mod.AFTER
    reject(lambda: mod.transform(result))
    reject(lambda: mod.transform(raw + b"\n"))
    reject(lambda: mod.export(args.source, args.source, result))
    with TemporaryDirectory() as temp:
        fresh = Path(temp) / "sample"
        mod.export(args.source, fresh, result)
        unit = fresh / mod.PARSER
        assert unit.read_bytes() == result
        assert {p.name for p in fresh.rglob("*") if p.is_file()} == {unit.name, "HolonetGuide.h", "HolonetRows.inc"}
        reject(lambda: mod.export(args.source, fresh, result))
    print("PASS HoloNet parser overlay and output guards")


if __name__ == "__main__":
    main()
