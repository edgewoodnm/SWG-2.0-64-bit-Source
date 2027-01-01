"""Create fictional HoloNet records and a resource script for a supplied JPEG."""
from argparse import ArgumentParser
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
TABS = frozenset(("Places", "Legacy", "Expeditions", "Theme Parks", "Heroics", "Space", "Factions",
                  "Battles", "Supplies", "Quests", "Guides", "Items"))
SAMPLE = (
    ("Demo North", "Lookouts", "Places", "sample", "/waypoint sample 11 -22 Demo North",
     "", "tower observatory", "Look for the northern tower.\n## Arrival\nUse the east path."),
    ("Demo South", "Ridge", "Places", "sample", "/waypoint sample 33 7 -44 Demo South",
     "", "ridge altitude", "The path climbs to an elevated viewpoint."),
    ("Flight school", "Training", "Guides,Space", "", "", "", "cadet",
     "Use a training craft.\n## Practice\nFly through two rings."),
    ("Bring back the beacon", "Training", "Quests,Space", "", "", "", "exercise",
     "Return the beacon to the instructor."),
    ("Spare beacon", "Signals", "Items", "", "", "", "recovery",
     "A fictional training item for the beacon exercise."),
)


def serialize(rows):
    lines = []
    for row in rows:
        if len(row) != 8 or any(not isinstance(field, str) for field in row):
            raise ValueError("Expected eight text fields")
        if any(re.search(r"[\x00-\x09\x0b-\x1f\x7f]", field) for field in row):
            raise ValueError("Control character")
        title, category, tabs, world, command, url, words, body = row
        if not all((title, category, tabs, body)) or any("\n" in field for field in row[:-1]):
            raise ValueError("Invalid field or line break")
        labels = tabs.split(",")
        if any(label not in TABS for label in labels) or len(labels) != len(set(labels)):
            raise ValueError("Use distinct available tabs")
        if command and not re.fullmatch(
            r"/waypoint [a-z0-9]+ -?\d+(?:\.\d+)? -?\d+(?:\.\d+)?(?: [A-Za-z0-9 .,'()\-]+)?", command
        ):
            raise ValueError("Expected a single reviewed waypoint")
        if command and command.split()[1] != world:
            raise ValueError("Map mismatch")
        if url and not re.fullmatch(r"/(?:wiki|holopedia|holonet|gcw|resources)/#[a-zA-Z0-9._-]+", url):
            raise ValueError("Use an approved relative guide fragment")
        lines.append("\t".join((*row[:-1], body.replace("\n", "\v"))))
    if not lines:
        raise ValueError("Empty library")
    binary = "\n".join(lines).encode("utf8")
    if len(binary) >= 32 * 1024 * 1024:
        raise ValueError("Keep the library below 32 MiB")
    return binary


def resources(banner, out):
    path = out.resolve()
    if path.is_relative_to(HERE):
        raise ValueError("Use a new scratch directory")
    jpeg = banner.read_bytes()
    if not jpeg.startswith(b"\xff\xd8\xff") or not jpeg.endswith(b"\xff\xd9"):
        raise ValueError("Provide your own JPEG with a valid header and end marker")
    path.mkdir(exist_ok=False)
    (path / "library.txt").write_bytes(serialize(SAMPLE))
    (path / "banner.jpg").write_bytes(jpeg)
    (path / "panel.rc").write_bytes(b'27401 RCDATA "library.txt"\r\n27402 RCDATA "banner.jpg"\r\n')


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("banner", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    resources(args.banner, args.out)
    print("Created five fictional records and the resource script")
