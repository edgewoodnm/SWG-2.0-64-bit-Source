"""Apply only the experimental local chat lookup to a separate, pinned client tree."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import check_output

BASE = "0dc21e65c213a429628aaf3d51f2a6625c108737"
PARSER = "src/game/client/library/swgClientUserInterface/src/shared/parser/SwgCuiCommandParserDefault.cpp"
BEFORE = "0a66228932944a43b96faddca039084b05cd97ef3c0fcca45dabecaba1379b9b"
AFTER = "fb3761592148e1bf857f6cd745833a8c83e73395aaa5429c2110a075537269a0"
HERE = Path(__file__).resolve().parent

BRANCH = """\telse if (isCommand( argv [0], Commands::holonet))
\t{
\t\tstd::string query;
\t\tfor (size_t i = 1; i < argv.size() && query.size() <= 80; ++i)
\t\t{
\t\t\tif (i > 1)
\t\t\t\tquery += ' ';
\t\t\tquery += Unicode::wideToNarrow(argv[i].substr(0, 81));
\t\t}
\t\tresult += Unicode::narrowToWide(OldFlurryHolonet::lookup(query));
\t\treturn true;
\t}

"""


def read_parser(source, from_git=False):
    if from_git:
        return check_output(["git", "-C", str(source), "show", BASE + ":" + PARSER])
    return (source / PARSER).read_bytes()


def transform(raw):
    data = raw.replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != BEFORE:
        raise ValueError("Review changes to the parser before applying this overlay.")
    lines = data.decode("latin-1").splitlines(True)
    for anchor, addition, offset in (
        ('#include "swgClientUserInterface/SwgCuiCommandParserDefault.h"', '#include "HolonetGuide.h"\n', 1),
        ("\t\tMAKE_COMMAND (faceForward);", "\t\tMAKE_COMMAND (holonet);\n", 1),
        ("\t\t{ Commands::faceForward,", '\t\t{ Commands::holonet, 0, "[search terms]", "Find Old Flurry waypoints in the local guide."},\n', 1),
        ("\telse if (isCommand( argv [0], Commands::faceForward))", BRANCH, 0),
    ):
        found = [i for i, line in enumerate(lines) if line.startswith(anchor)]
        if len(found) != 1:
            raise ValueError("Missing or ambiguous parser anchor")
        lines.insert(found[0] + offset, addition)
    result = "".join(lines).encode("latin-1")
    if sha256(result).hexdigest() != AFTER:
        raise ValueError("Unexpected parser output")
    return result


def export(source, fresh, parser):
    folder = fresh.resolve()
    base = source.resolve()
    if folder.is_relative_to(base) or folder.is_relative_to(HERE):
        raise ValueError("Use a new folder outside the source and this module.")
    folder.mkdir(exist_ok=False)
    unit = folder / PARSER
    unit.parent.mkdir(parents=True)
    unit.write_bytes(parser)
    for name in ("HolonetGuide.h", "HolonetRows.inc"):
        (unit.parent / name).write_bytes((HERE / name).read_bytes())


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true", help="Read the pinned revision from local Git objects.")
    cli.add_argument("--out", type=Path, help="New directory to receive an overlay with synthetic example destinations.")
    args = cli.parse_args()
    parser = transform(read_parser(args.source, args.git))
    if args.out:
        export(args.source, args.out, parser)
    print("Verified the parser overlay. This public kit uses fictional locations.")
