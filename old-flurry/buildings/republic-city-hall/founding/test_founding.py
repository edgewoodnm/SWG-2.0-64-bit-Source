"""Read-only checks on the City Hall source. No game files or external modules needed."""
from pathlib import Path
import ast
import json
import runpy


def check(root):
    for source in ("windows.py", "geometry/cells.py", "geometry/check.py",
                   "layout/create.py", "layout/check.py", "art/palette.py", "art/visual.py"):
        ast.parse((root / source).read_bytes(), filename=source)
    cfg = json.loads((root / "templates.json").read_bytes())
    geometry = runpy.run_path(str(root / "geometry/cells.py"))
    art = runpy.run_path(str(root / "art/palette.py"))
    layout = runpy.run_path(str(root / "layout/create.py"))
    assert geometry["BASE"] == art["BASE"] == "of_republic_cityhall"
    assert len(art["SWATCHES"]) == 16
    assert art["PATHS"][2] == "shader/ply_window_house_window_aa7.sht"
    assert set(art["slot"](i) for i in range(16)) == {0, 1, 2}
    paths = set()
    for role in ("building", "deed"):
        obj = cfg[role]
        file = Path(obj["object"])
        assert obj["shared"] == file.with_name("shared_" + file.name).as_posix()
        assert obj["base"] == obj["object"].replace("_of_republic", "_tatooine")
        assert obj["base"] != obj["object"]
        paths.update([obj["object"], obj["shared"]])
        key = obj["displayKey"]
        assert cfg["text"]["keys"][key] and cfg["text"]["keys"][key + "_d"]
    assert len(paths) == 4
    building, deed = cfg["building"], cfg["deed"]
    assert building["appearanceFilename"] == "appearance/of_republic_cityhall_entry.apt"
    assert building["portalLayoutFilename"] == "appearance/of_republic_cityhall.pob"
    assert building["interiorLayoutFileName"] == "interiorlayout/of_republic_cityhall.ilf"
    assert building["script"] == "systems.city.city_hall"
    assert deed["script"] == "item.structure_deed.city_hall_deed"
    assert deed["player_structure.deed.template"] == building["object"]
    assert deed["player_structure.deed.buildtime"] == 10
    scenes = deed["player_structure.deed.scene"].split(",")
    assert scenes == "corellia dantooine lok naboo rori talus tatooine".split()
    site = cfg["footprint"]
    assert site["size"] == [9, 9] and site["center"] == [4, 4] and site["tileMeters"] == 8
    assert len(site["rows"]) == 9 and all(len(row) == 9 for row in site["rows"])
    mask = "".join(site["rows"])
    assert mask.count("F") == 67 and mask.count("H") == 14
    assert cfg["structure"]["CAN_RECLAIM"] == 0 and cfg["structure"]["CIVIC"] == 1
    assert cfg["structure"]["SKILLMOD"] == "private_place_cityhall"
    cells = geometry["ROOMS"]
    assert cells[0] == "r0" and len(set(cells)) == len(cells) == 16
    entries = layout["plan"]()
    assert layout["TARGET"] == building["interiorLayoutFileName"]
    assert {part for _, part, _ in entries} == set(layout["PATHS"])
    assert all(name in cells[1:] and len(xform) == 12 for name, _, xform in entries)
    raw = layout["encode"](entries)
    assert raw[:4] == b"FORM" and raw[8:12] == b"INLY" and raw.count(b"NODE") == len(entries)
    windows = geometry["windows"]()
    assert len(windows) == 16 and all(p[0] == "r0" and p[1] in cells for p in windows)
    links = geometry["PASSAGES"]
    assert geometry["DOOR"] == cfg["doorStyle"] == "door_nboo_emp_s02_x2"
    assert links[0] == ("r0", "hall1", 0, 17.75, "X", 3.6, 3.3, 2)
    assert len(links) == 19
    reached = {"r0"}
    for _ in cells:
        for left, right, *_ in links:
            if left in reached or right in reached:
                reached.update([left, right])
    assert reached == set(cells)
    anchors = {row["cell"]: tuple(row["xyz"]) for row in cfg["terminals"]}
    assert len(anchors) == 3 and anchors == geometry["TERMINALS"]
    for name, (x, y, z) in anchors.items():
        left, rear, right, front, floor, _ = geometry["PLAN"][name]
        assert left < x < right and rear < z < front and y == floor
    print("PASS two templates and shared pairs, seven scenes, 16 connected cells, 16 windows, three anchors and",
          len(entries), "decor placements")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions before running the checks.")
    check(Path(__file__).resolve().parent)
