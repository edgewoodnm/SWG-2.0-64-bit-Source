"""Route only the player's bare /dump and /dumpp to the existing pause cancellation command."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from subprocess import check_output

BASE = "0dc21e65c213a429628aaf3d51f2a6625c108737"
UNIT = "src/engine/client/library/clientUserInterface/src/shared/core/CuiChatParserStrategy.cpp"
BEFORE = "5e9bf832bb21af3ab0af1f6a29dbce26c8e80d5e36f64767b7050dd6e59aab2d"
AFTER = "f240c8f5978fe241633323480490e6b3bd725d034beef64c2a8e5c680265d67d"
ANCHOR = "\t\t\t// If we get here, we didn't find an exact parser match"
BLOCK = """\t\t\t// Preserve exact commands and aliases. Only redirect a bare macro stop shortcut.
\t\t\tif ((commandToken.size() == 4 || commandToken.size() == 5) &&
\t\t\t\t(Unicode::caseInsensitiveCompare(commandToken, Unicode::narrowToWide("dump")) ||
\t\t\t\t Unicode::caseInsensitiveCompare(commandToken, Unicode::narrowToWide("dumpp"))) &&
\t\t\t\tUnicode::getTrim(strippedString) == commandToken)
\t\t\t{
\t\t\t\tUnicode::String const stop = Unicode::narrowToWide("dumpPausedCommands");
\t\t\t\ttokenVector[0] = stop;
\t\t\t\tCommandParser const * const action = m_commandTableParser->findParser(tokenVector, 0);
\t\t\t\tif (action && Unicode::caseInsensitiveCompare(stop, action->getCmd()))
\t\t\t\t{
\t\t\t\t\tif (m_commandTableParser->parse(NetworkId::cms_invalid, stop, result) != CommandParser::ERR_CMD_NOT_FOUND)
\t\t\t\t\t\treturn true;

\t\t\t\t\tresult.erase();
\t\t\t\t}
\t\t\t}

"""


def read_unit(source, git=False):
    if git:
        return check_output(["git", "-C", str(source), "show", BASE + ":" + UNIT])
    return (source / UNIT).read_bytes()


def transform(raw):
    normalized = raw.replace(b"\r\n", b"\n")
    if sha256(normalized).hexdigest() != BEFORE or normalized.count(ANCHOR.encode()) != 1:
        raise ValueError("Review the chat parser before applying the shortcut")
    updated = normalized.replace(ANCHOR.encode(), (BLOCK + ANCHOR).encode())
    if sha256(updated).hexdigest() != AFTER:
        raise ValueError("Unexpected chat parser output")
    return updated


def export(source, out, updated):
    out = out.resolve()
    if out.is_relative_to(source.resolve()) or out.is_relative_to(Path(__file__).resolve().parent):
        raise ValueError("Choose an unused folder outside the source and patch")
    out.mkdir(exist_ok=False)
    path = out / UNIT
    path.parent.mkdir(parents=True)
    path.write_bytes(updated)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true", help="Read the pinned source from local Git objects")
    cli.add_argument("--out", type=Path, help="Create a separate overlay in a new directory")
    args = cli.parse_args()
    candidate = transform(read_unit(args.source, args.git))
    if args.out:
        export(args.source, args.out, candidate)
    print("PASS dump shortcut overlay", AFTER)
