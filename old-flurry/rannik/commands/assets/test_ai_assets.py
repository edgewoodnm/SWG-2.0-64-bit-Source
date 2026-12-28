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
import ai_tooltips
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


def seven():
    prior = inputs()
    prior[assets.TABLE] = ai_rows._append(prior[assets.TABLE],ai_rows.PREVIOUS)
    prior[assets.SKILL] = assets.add_tab(prior[assets.SKILL])
    prior[assets.STYLES] = assets.add_styles(prior[assets.STYLES],ai_rows.PREVIOUS)
    for path, fields in assets.STRINGS.items():
        if path == assets.HELP:
            fields = fields | ai_tooltips.ORIGINAL
        prior[path] = assets.append_strings(prior[path],{k:v for k,v in fields.items() if k != "aiattack"})
    for name in ai_rows.PREVIOUS:
        prior["texture/" + assets.SOURCES[name] + ".dds"] = assets.ai_icon.encode(assets.ai_icon.draw(name))
    return prior


class Assets(unittest.TestCase):
    def test_all_eight_commands(self):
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
        self.assertEqual(len({merged[k] for k in assets.TEXTURES}), 8)
        for command, icon in assets.SOURCES.items():
            style = f"Name='{command.lower()}' Source='{icon}' SourceRect='0,0,64,64'"
            self.assertEqual(ground.count(style.encode("ascii")), 1)
            raw = merged[f"texture/{icon}.dds"]
            self.assertEqual(len(raw), 128 + 64*64*4)
            with Image.open(io.BytesIO(raw)) as image:
                self.assertEqual((image.size, image.mode), ((64, 64), "RGBA"))
                self.assertEqual(image.getchannel("A").getextrema(), (0, 255))
        self.assertEqual(prior, inputs())

    def test_attack_upgrade_is_minimal(self):
        prior = seven()
        new = assets.patch(prior)
        self.assertEqual(set(new), {assets.TABLE, assets.STYLES, assets.NAMES,
                                    assets.HELP, "texture/ui_of_aiattack.dds"})
        self.assertEqual(prior | new, assets.patch(inputs()))
        self.assertEqual(strings(new[assets.NAMES])[1]["aiattack"][2], "Attack")
        self.assertIn("No PvP",strings(new[assets.HELP])[1]["aiattack"][2])
        self.assertIn(b"cmdAiAttack\0",new[assets.TABLE])
        style = b"<ImageStyle Name='aiattack' Source='ui_of_aiattack' SourceRect='0,0,64,64'/>"
        self.assertEqual(new[assets.STYLES].count(style),1)
        self.assertEqual(new[assets.STYLES].replace(b"\n\t\t\t\t"+style,b""),prior[assets.STYLES])
        self.assertEqual(prior,seven())

    def test_reject_partial_previous_assets(self):
        baseline = seven()
        for key in (assets.SKILL, assets.TAB, assets.STYLES, assets.NAMES, assets.HELP):
            with self.assertRaises(ValueError):
                assets.patch(baseline | {key:inputs()[key]})
        for collision in ({"texture/ui_of_aiattack.dds":b"exists"},
                          {"texture/ui_of_airecall.dds":b"invalid"}):
            with self.assertRaises(ValueError):
                assets.patch(baseline | collision)
        with self.assertRaises(ValueError):
            assets.patch({k:v for k,v in baseline.items() if k != "texture/ui_of_airecall.dds"})

    def test_existing_eight_match_fresh_install(self):
        prior = inputs()
        merged = assets.patch(prior)
        previous = assets.append_strings(prior[assets.HELP],
                                         assets.STRINGS[assets.HELP] | ai_tooltips.BEFORE)
        self.assertEqual(ai_tooltips.update(previous), merged[assets.HELP])
        self.assertEqual(ai_tooltips.update(merged[assets.HELP], reverse=True), previous)

    def test_preserve_customized_seven_command_help(self):
        baseline = seven()
        raw = baseline[assets.HELP]
        for value in ai_tooltips.ORIGINAL.values():
            altered = raw.replace(value.encode("utf-16le"), value.swapcase().encode("utf-16le"))
            with self.assertRaises(ValueError):
                assets.patch(baseline | {assets.HELP: altered})

    def test_invite_and_warp_buttons(self):
        merged = assets.patch(inputs())
        _, labels = strings(merged[assets.NAMES])
        _, descriptions = strings(merged[assets.HELP])
        self.assertEqual(labels["airecall"][2], "Warp to Me")
        self.assertIn(b"cmdAiRecall\0", merged[assets.TABLE])
        for key in ("aiinvite", "airecall"):
            self.assertEqual(descriptions[key][2], ai_tooltips.AFTER[key])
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
