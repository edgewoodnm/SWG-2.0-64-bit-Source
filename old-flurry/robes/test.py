"""Synthetic tests. No original game tables or artwork are required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from build import LEGACY, ROBES, ROOT, TRADE, merge, overlay
from test_trade import Trade

HERE = Path(__file__).resolve().parent


def fixture(master):
    common = ["name", "sentinel"]
    headers = common + (["template_name", "required_level", "required_skill", "scripts",
                         "version", "string_name", "string_detail", "unique", "can_reverse_engineer"]
                        if master else ["skill_mods", "objvars", "buff_name"])
    lines = [headers, ["s"] * len(headers), ["other", "untouched"]]
    for theme in ("light", "dark"):
        row = [f"item_jedi_robe_{theme}_04_04", "preserve"]
        if master:
            row += [ROOT + f"robe_jedi_{theme}_s04.iff", "80", "force_sensitive",
                    LEGACY, "1", "", "", "", "1"]
        else:
            attrs = ["luck", "precision"] if theme == "dark" else ["agility", "strength"]
            row += [",".join(attr + "_modified=250" for attr in ["constitution", *attrs]),
                    "int:armor.general_protection_clothing=6500,int:item.set.set_id=7,int:other=250", theme]
        lines.append(row)
    return "\r\n".join("\t".join(row) for row in lines).encode("utf-8-sig")


class Robes(unittest.TestCase):
    def test_manifest(self):
        trade_code = (HERE / "src/script/old_flurry/robe_trade.java").read_text(encoding="utf-8")
        with TemporaryDirectory(dir=HERE) as d:
            root = Path(d)
            (root / "master_item.tab").write_bytes(fixture(True))
            (root / "item_stats.tab").write_bytes(fixture(False))
            for elder, count in ((False, 5), (True, 7)):
                files = overlay(root, elder)
                registry = files["templates.txt"].decode().splitlines()
                self.assertEqual(len(set(registry)), 2 * (count + 2))
                self.assertEqual(len(files), len(registry) + 4)
                for name, data in files.items():
                    if name.endswith(".tpf"):
                        self.assertIn(name.split("/compiled/game/")[1][:-4] + ".iff", registry)
                        if name.startswith("sys.server/"):
                            self.assertIn(data.decode().split('"')[1], registry)
                    if name.endswith(".tab"):
                        self.assertTrue(data.startswith(fixture(name.endswith("master_item.tab"))))
                        self.assertEqual(data.count(b"\tpreserve\t"), 2 + count)
                for r in ROBES:
                    self.assertEqual((ROOT + r.path + ".iff") in registry, elder or not r.elder)
                    self.assertEqual(r.key in trade_code, not r.elder)
                    self.assertEqual((ROOT + r.path + ".iff") in trade_code, not r.elder)
                    self.assertEqual(r.key.encode() in files["strings.tsv"], elder or not r.elder)

    def test_stats_and_trade(self):
        for master in (True, False):
            data = merge(fixture(master), ROBES, master)
            lines = data.decode("utf-8-sig").splitlines()
            for r, line in zip(ROBES, lines[5:]):
                row = dict(zip(lines[0].split("\t"), line.split("\t")))
                self.assertEqual(row["name"], r.key)
                if master:
                    self.assertEqual(row["scripts"], LEGACY if r.elder else TRADE)
                    self.assertEqual(row["required_level"], "90")
                    self.assertEqual(row["required_skill"], r.skill)
                else:
                    self.assertEqual(row["skill_mods"].count(f"={r.bonus}"), 3)
                    self.assertIn(f"clothing={r.protection},", row["objvars"])
                    self.assertTrue(row["objvars"].endswith("set_id=7,int:other=250"))
                    self.assertEqual(row["buff_name"], r.theme)
            with self.assertRaises(ValueError):
                merge(data, ROBES, master)

    def test_incompatible_sources(self):
        for master, match in ((True, b"item.special.nomove"), (True, b"item_jedi_robe_dark"),
                              (False, b"=6500"), (False, b"luck_modified"), (False, b"set_id")):
            with self.subTest(match=match), self.assertRaises(ValueError):
                merge(fixture(master).replace(match, b"changed"), ROBES, master)

    def test_art_if_installed(self):
        try:
            from PIL import Image
            import numpy as np
        except ImportError:
            self.skipTest("Optional art test requires Pillow and NumPy")
        from art.cloth import elder_tint, project_crest
        image = Image.new("RGBA", (8, 8), (80, 80, 80, 172))
        self.assertEqual(elder_tint(image, "blue").getpixel((0, 0)), (54, 85, 110, 172))
        xyz = [(-.3, .9, -.1), (.3, .9, -.1), (.3, 1.4, -.1), (-.3, 1.4, -.1)]
        xyz += [(x, y, .1) for x, y, z in xyz]
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)] * 2
        faces = [(0, 1, 2), (0, 2, 3), (4, 5, 6), (4, 6, 7)]
        front, back, projected, painted = project_crest(image, xyz, uv, faces,
                                                      Image.new("RGBA", (8, 8), "red"))
        self.assertEqual(len(front), 2)
        self.assertEqual(len(back), 2)
        self.assertTrue(np.isfinite(projected).all())
        self.assertEqual(painted.getpixel((256, 256)), (255, 0, 0, 172))


if __name__ == "__main__":
    unittest.main(verbosity=2)
