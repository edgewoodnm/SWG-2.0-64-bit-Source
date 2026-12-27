"""Build Old Flurry wearable source overlays from your own SWG Source item tables."""
import argparse
import csv
from dataclasses import dataclass
from pathlib import Path
import re

ROOT = "object/tangible/wearables/robe/"
LEGACY = "item.buff_worn_item,item.special.nomove,item.set_bonus_item"
TRADE = LEGACY.replace("item.special.nomove", "old_flurry.robe_trade")


@dataclass(frozen=True)
class Robe:
    key: str
    title: str
    path: str
    theme: str
    bonus: int
    protection: int
    version: int
    elder: bool = False

    @property
    def donor(self):
        return "item_jedi_robe_" + self.theme + "_04_04"

    @property
    def skill(self):
        return "force_sensitive_elder" if self.elder else "force_sensitive"

    @property
    def description(self):
        restriction = "Elder Jedi" if self.elder else "Force-sensitive"
        return f"Level 90 {restriction}. +{self.bonus} to three attributes, {self.protection} clothing protection."


ROBES = (
    Robe("stic_darth_maul_robe", "Darth Maul's Robe", "stic/darth_maul_robe", "dark", 300, 7000, 4),
    Robe("twin_legacy_maul_mantle", "Maul's Mantle of Vengeance", "twin_legacy/dark_mantle", "dark", 500, 7500, 2),
    Robe("twin_legacy_ben_mantle", "Ben Kenobi's Mantle of Resolve", "twin_legacy/light_mantle", "light", 500, 7500, 2),
    Robe("item_hoth_jedi_cloak_90_01", "Frostshadow - Jedi Cloak of Hoth", "jedi_cloak_of_hoth", "dark", 500, 13000, 4),
    Robe("item_hoth_jedi_cloak_light_90_01", "Frostguard - Jedi Cloak of Hoth", "hoth_frostguard", "light", 500, 13000, 3),
    Robe("elder_maul_ascendant_mantle", "Maul's Ascendant Mantle", "elder_legacy/dark_mantle", "dark", 600, 8000, 1, True),
    Robe("elder_ben_luminous_mantle", "Ben Kenobi's Luminous Mantle", "elder_legacy/light_mantle", "light", 600, 8000, 1, True),
)


def derive(item, donor, master):
    row = dict(donor, name=item.key)
    if master:
        expected = ROOT + f"robe_jedi_{item.theme}_s04.iff"
        if (row["template_name"] != expected or row["scripts"] != LEGACY or
                row["required_skill"] != "force_sensitive" or row["unique"] not in ("", "0")):
            raise ValueError(f"Unexpected restrictions or template on {item.donor}")
        row.update(template_name=ROOT + item.path + ".iff", required_level="90",
                   required_skill=item.skill, version=str(item.version),
                   string_name=item.title, string_detail=item.description,
                   scripts=LEGACY if item.elder else TRADE)
        if item.key == "stic_darth_maul_robe":
            row["can_reverse_engineer"] = "0"
    else:
        extra = ("luck", "precision") if item.theme == "dark" else ("agility", "strength")
        keys = [stat + "_modified" for stat in ("constitution", *extra)]
        mods = row["skill_mods"].split(",")
        if sorted(mods) != sorted(key + "=250" for key in keys):
            raise ValueError(f"Unexpected skill mods on {item.donor}")
        row["skill_mods"] = ",".join(f"{key}={item.bonus}" for key in keys)
        protection = "int:armor.general_protection_clothing="
        values = row["objvars"].split(",")
        if ([v for v in values if v.startswith(protection)] != [protection + "6500"]
                or not any(re.fullmatch(r"int:item\.set\.set_id=\d+", v) for v in values)):
            raise ValueError(f"Check protection and set on {item.donor}")
        row["objvars"] = ",".join(protection + str(item.protection)
                                  if v.startswith(protection) else v for v in values)
    return row


def merge(raw, items, master):
    # Keep every input byte, including the type row, comments, BOM and line endings.
    text = raw.decode("utf-8-sig")
    lines = text.splitlines()
    header = lines[0].split("\t")
    required = ({"template_name", "required_level", "required_skill", "scripts", "version",
                 "string_name", "string_detail", "unique", "can_reverse_engineer"}
                if master else {"skill_mods", "objvars"})
    if len(header) != len(set(header)) or not required.union({"name"}).issubset(header):
        raise ValueError("Unrecognized columns")
    if len(lines) < 2 or len(lines[1].split("\t")) != len(header):
        raise ValueError("Missing SWG data type row")
    donors = {}
    keys = {item.key for item in items}
    targets = {ROOT + item.path + ".iff" for item in items}
    wanted = {item.donor for item in items}
    for fields in csv.reader(lines[2:], delimiter="\t", quoting=csv.QUOTE_NONE):
        row = dict(zip(header, fields))
        name = row.get("name", "").strip('"')
        if name in keys or row.get("template_name", "").strip('"') in targets:
            raise ValueError(f"Target already present ({name}). Review manually.")
        if name in wanted:
            if name in donors or len(fields) > len(header):
                raise ValueError(f"Ambiguous donor {name}")
            donors[name] = dict.fromkeys(header, "")
            donors[name].update(row)
    new = []
    for item in items:
        if item.donor not in donors:
            raise ValueError(f"Missing {item.donor}")
        row = derive(item, donors[item.donor], master)
        new.append("\t".join(row[name] for name in header))
    nl = "\r\n" if "\r\n" in text else "\n"
    prefix = "" if text.endswith("\n") else nl
    return raw + (prefix + nl.join(new) + nl).encode("utf-8")


def overlay(tables, include_elder=False):
    chosen = [item for item in ROBES if include_elder or not item.elder]
    files = {}
    strings = ["table\tkey\ttext"]
    registry = []

    def add_template(path, base, key, title, description):
        prefix, _, leaf = path.rpartition("/")
        shared = (prefix + "/" if prefix else "") + "shared_" + leaf
        server_name = ROOT + path
        shared_name = ROOT + shared
        registry.extend([server_name + ".iff", shared_name + ".iff"])
        server_classes = ("@class tangible_object_template 1\n@class object_template 5\n"
                          if path.startswith(("twin_legacy/", "elder_legacy/"))
                          else "@class object_template 10\n")
        files["sys.server/compiled/game/" + server_name + ".tpf"] = (
            f"@base {ROOT}{base}.iff\n{server_classes}"
            f'sharedTemplate = "{shared_name}.iff"\n').encode()
        # Inherit the appearance from a local wearable. No external art is required.
        files["sys.shared/compiled/game/" + shared_name + ".tpf"] = (
            f"@base {ROOT}shared_{base}.iff\n@class tangible_object_template 6\n@class object_template 5\n"
            f'objectName = "of_robes" "{key}_name"\n'
            f'detailedDescription = "of_robes" "{key}_detail"\n').encode()
        strings.extend([f"of_robes\t{key}_name\t{title}", f"of_robes\t{key}_detail\t{description}"])

    for robe in chosen:
        add_template(robe.path, f"robe_jedi_{robe.theme}_s04", robe.key, robe.title, robe.description)
        strings.extend([f"static_item_n\t{robe.key}\t{robe.title}",
                        f"static_item_d\t{robe.key}\t{robe.description}"])
    for suffix in ("", "_f"):
        add_template("aurilia/old_flurry_cultist_robe" + suffix, "exar_cultist_hood_down" + suffix,
                     "cultist" + suffix, "Old Flurry Cultist Robe", "A hood-down ceremonial robe.")
    for name in ("master_item.tab", "item_stats.tab"):
        files["sys.server/compiled/game/datatables/item/master_item/" + name] = merge(
            (tables / name).read_bytes(), chosen, name == "master_item.tab")
    files["strings.tsv"] = ("\n".join(strings) + "\n").encode()
    files["templates.txt"] = ("\n".join(sorted(registry)) + "\n").encode()
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tables", type=Path, help="Folder containing master_item.tab and item_stats.tab")
    parser.add_argument("output", type=Path, help="New staging folder")
    parser.add_argument("--elder", action="store_true", help="Also include the two restricted Elder rewards")
    args = parser.parse_args()
    files = overlay(args.tables, args.elder)
    args.output.mkdir(parents=True, exist_ok=False)
    for name, data in files.items():
        target = args.output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as stream:
            stream.write(data)
    print(f"Wrote {len(files)} local source files. Review strings and template registration before compilation.")


if __name__ == "__main__":
    main()
