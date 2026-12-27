"""Create local template drafts from a compatible source checkout. No installation."""
from pathlib import Path
import argparse
import re


PROJECTS = {
    "city-cantina": ("building/player/city", "cantina_tatooine", "cantina_old_flurry",
                     "city_deed", "cantina_tatooine_deed", "cantina_old_flurry_deed"),
    "imperial-guild-hall": ("building/player", "player_guildhall_generic_style_01",
                            "player_guildhall_imperial_style_01", "guild_deed",
                            "generic_guild_deed", "imperial_guild_hall_deed"),
}


def once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected one reference to {old!r}. Review the source revision.")
    return text.replace(old, new)


def field(text, name, value):
    # A quoted path may itself contain slashes. Match only the quoted values.
    pattern = rf'(?m)^([ \t]*{name}[ \t]*=[ \t]*)"[^"\n]*"(?:[ \t]+"[^"\n]*")?(?=[ \t]*(?://|$))'
    result, count = re.subn(pattern, lambda match: match[1] + value, text)
    if count != 1:
        raise ValueError(f"Expected one active {name} field")
    return result


def make(project, dsrc):
    folder, old_house, house, deeds, old_deed, deed = PROJECTS[project]
    hall = project == "imperial-guild-hall"
    label = "imperial_guild_hall" if hall else "of_city_cantina"
    old = [f"object/{folder}/{prefix}{old_house}.iff" for prefix in ("", "shared_")]
    old += [f"object/tangible/deed/{deeds}/{prefix}{old_deed}.iff" for prefix in ("", "shared_")]
    new = [name.replace(old_house, house) for name in old[:2]]
    new += [name.replace(old_deed, deed) for name in old[2:]]

    def paths(names):
        for i, name in enumerate(names):
            tree = "sys.shared" if i % 2 else "sys.server"
            yield Path("sku.0", tree, "compiled/game", name).with_suffix(".tpf")

    files = [(dsrc / name).read_text(encoding="utf-8-sig") for name in paths(old)]
    for i, j in ((0, 1), (2, 3), (2, 0)):
        files[i] = once(files[i], old[j], new[j])
    for index, kind in ((1, "building"), (3, "deed")):
        display = kind + "_name" if hall else kind
        detail = kind + "_description" if hall else kind + "_d"
        files[index] = field(files[index], "objectName", f'"{label}" "{display}"')
        files[index] = field(files[index], "detailedDescription", f'"{label}" "{detail}"')
    files[1] = field(files[1], "portalLayoutFilename", f'"appearance/{label}.pob"')
    if hall:
        for term in ("structure.imperial_guild_hall", "structure.capacity_override",
                     "player_structure.is_guild_hall"):
            if term in files[0]:
                raise ValueError(f"Already customized hall field {term}")
        elevator = '"systems.elevator.association_hall_elevators"'
        files[0] = once(files[0], elevator, elevator + ', "structure.imperial_guild_hall"')
        files[0] += '\nobjvars = +["structure.capacity_override" = 3000, "player_structure.is_guild_hall" = 1]\n'
    else:
        if not all(x in files[0] for x in ("healing.canhealshock", "safeLogout")):
            raise ValueError("Missing the expected city cantina services")
        files[1] = field(files[1], "structureFootprintFileName",
                         '"footprint/building/player/shared_of_city_cantina.sfp"')
        key = "appearanceFilename"
        value = '"appearance/of_city_cantina_exterior.apt"'
        if re.search(r"(?m)^\s*appearanceFilename\s*=", files[1]):
            files[1] = field(files[1], key, value)
        else:
            files[1] += f"\n{key} = {value}\n"
    return dict(zip(paths(new), files))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=PROJECTS)
    parser.add_argument("source", type=Path, help="local dsrc directory containing sku.0")
    parser.add_argument("output", type=Path, help="new working directory outside your checkout")
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(args.source.resolve()):
        parser.error("Keep generated files outside the source directory")
    results = make(args.project, args.source)
    args.output.mkdir(parents=True, exist_ok=False)
    for key, content in results.items():
        path = args.output / "dsrc" / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as f:
            f.write(content)
    print("Four local template drafts created. Review all differences before compiling.")


if __name__ == "__main__":
    main()
