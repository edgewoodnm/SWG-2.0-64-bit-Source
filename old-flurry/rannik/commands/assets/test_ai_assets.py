"""Exercises the AI browser and icon patch on small synthetic data only."""
import io
from pathlib import Path
import struct
import sys
import unittest

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_assets as assets
import ai_rows
from test_ai_rows import synthetic


def strings(raw):
    magic, version, next_id, count = struct.unpack_from("<IBII", raw)
    if magic != 0xabcd or version != 1:
        raise ValueError("STF version")
    vals, fields = {}, {}
    stream = io.BytesIO(raw[13:])
    for _ in range(count):
        idx, crc, n = struct.unpack("<III", stream.read(12))
        vals[idx] = (crc, stream.read(2*n).decode("utf-16le"))
    for _ in range(count):
        idx, n = struct.unpack("<II", stream.read(8))
        fields[stream.read(n).decode("ascii")] = (idx, *vals[idx])
    if stream.read() or len(fields) != count:
        raise ValueError("Wrong STF length")
    return next_id, fields


def inputs():
    stf = (struct.pack("<IBII", 0xabcd, 1, 42, 1) + struct.pack("<III", 15, 71, 2) +
           "Hi".encode("utf-16le") + struct.pack("<II", 15, 4) + b"test")
    tabs = (b"<DataSource Name='TabData'>\r\n"
            b"<Data localName='[@ui_command:command_tab_other]' "
            b"Name='@ui_command:command_tab_other' Target='comp.target.page'/>\r\n</DataSource>")
    ns = b"<Namespace Name='icon'><Namespace Name='command'>\n</Namespace></Namespace>"
    style = (b"<Namespace Name='styles'>" + ns +
             b"<Namespace Name='space'>" + ns + b"</Namespace></Namespace>")
    return {assets.TABLE: synthetic()[0], assets.STYLES: style, assets.SKILL: tabs,
            assets.TAB: stf, assets.NAMES: stf, assets.HELP: stf}


class Assets(unittest.TestCase):
    def test_all_seven_commands(self):
        prior = inputs()
        merged = assets.patch(prior)
        self.assertEqual(set(merged), assets.INPUTS | assets.TEXTURES)
        self.assertTrue(ai_rows.verify(prior[assets.TABLE], merged[assets.TABLE]))
        for path, added in assets.STRINGS.items():
            next_id, values = strings(merged[path])
            self.assertEqual(next_id, 42 + len(added))
            self.assertEqual(values.pop("test"), (15, 71, "Hi"))
            self.assertEqual({k: v[2] for k, v in values.items()}, added)
        self.assertEqual(merged[assets.SKILL].count(b"Target='comp.target.page'"), 2)
        self.assertEqual(merged[assets.SKILL].count(b"Name='@ui_command:command_tab_ai'"), 1)
        self.assertIn(b"localName='[@ui_command:command_tab_ai]'", merged[assets.SKILL])
        ground, space = merged[assets.STYLES].split(b"<Namespace Name='space'>")
        self.assertEqual(space, prior[assets.STYLES].split(b"<Namespace Name='space'>")[1])
        self.assertEqual(len({merged[k] for k in assets.TEXTURES}), 7)
        for command, icon in assets.SOURCES.items():
            style = f"Name='{command.lower()}' Source='{icon}' SourceRect='0,0,64,64'"
            self.assertEqual(ground.count(style.encode("ascii")), 1)
            raw = merged[f"texture/{icon}.dds"]
            self.assertEqual(len(raw), 128 + 64*64*4)
            with Image.open(io.BytesIO(raw)) as image:
                self.assertEqual((image.size, image.mode), ((64, 64), "RGBA"))
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
        self.assertEqual(prior, inputs())

    def test_warp_button(self):
        merged = assets.patch(inputs())
        _, labels = strings(merged[assets.NAMES])
        _, descriptions = strings(merged[assets.HELP])
        self.assertEqual(labels["airecall"][2], "Warp to Me")
        self.assertIn(b"cmdAiRecall\0", merged[assets.TABLE])
        for requirement in ("lead his group", "outdoors on Tatooine", "he must be on foot",
                            "parked vehicle", "out of combat", "15 seconds"):
            self.assertIn(requirement, descriptions["airecall"][2])
        self.assertIn(b"Name='airecall' Source='ui_of_airecall'", merged[assets.STYLES])
        self.assertIn("texture/ui_of_airecall.dds", merged)

    def test_reject_conflicts_and_layout_drift(self):
        before = inputs()
        for files in (before | {next(iter(assets.TEXTURES)): b"existing"},
                      before | {assets.SKILL: before[assets.SKILL] * 2},
                      before | {assets.STYLES: before[assets.STYLES] * 2},
                      before | {assets.STYLES: before[assets.STYLES] + b"aiFoLLOW"},
                      before | {assets.SKILL: before[assets.SKILL].replace(b"target.page", b"other")},
                      before | {assets.HELP: before[assets.HELP][:-1]},
                      before | {assets.NAMES: before[assets.NAMES] + b"extra"},
                      before | {assets.TAB: assets.append_strings(before[assets.TAB], {"command_tab_ai": "X"})},
                      {k: v for k, v in before.items() if k != assets.TABLE}):
            with self.assertRaises(ValueError):
                assets.patch(files)

    def test_repeat_patch_rejected(self):
        merged = assets.patch(inputs())
        with self.assertRaises(ValueError):
            assets.patch(merged)
        with self.assertRaises(ValueError):
            assets.add_tab(merged[assets.SKILL])
        with self.assertRaises(ValueError):
            assets.add_styles(merged[assets.STYLES])


if __name__ == "__main__":
    unittest.main()
