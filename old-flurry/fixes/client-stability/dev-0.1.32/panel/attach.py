"""Add the optional HoloNet panel hook after the local waypoint search patch."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "holonet"))
import holonet

BEFORE = "fb3761592148e1bf857f6cd745833a8c83e73395aaa5429c2110a075537269a0"
AFTER = "fb2f6f0057c42963225325e76ab820dac15d0179b0bf33db4eba384ab52b3505"


def transform(raw):
    body = raw.replace(b"\r\n", b"\n")
    if sha256(body).hexdigest() != BEFORE:
        raise ValueError("Expected the 0.1.31 lookup parser")
    include = b'#include "HolonetGuide.h"'
    lookup = b"\t\tresult += Unicode::narrowToWide(OldFlurryHolonet::lookup(query));"
    if body.count(include) != 1 or body.count(lookup) != 1:
        raise ValueError("Check the lookup anchors")
    body = body.replace(include, include + b"\nextern bool openHoloPanel(void * owner);")
    body = body.replace(lookup, b"\t\tif (query.empty() && openHoloPanel(Os::getWindow()))\n\t\t\treturn true;\n" + lookup)
    if sha256(body).hexdigest() != AFTER:
        raise ValueError("Unexpected parser result")
    return body


def build(root, git):
    return transform(holonet.transform(holonet.read_parser(root, git)))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    candidate = build(args.source, args.git)
    if args.out:
        if args.out.resolve().is_relative_to(HERE.parents[1]):
            raise ValueError("Place generated outputs outside the module")
        holonet.export(args.source, args.out, candidate)
    print("PASS panel hook and chat fallback", AFTER)
