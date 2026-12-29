"""Offline source package checks. Only the standard library is required."""
from pathlib import Path
import hashlib
import json
import runpy
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent


class BuildingChecks(unittest.TestCase):
    def test_python_sources(self):
        for source in ROOT.rglob("*.py"):
            with self.subTest(source=source.name):
                compile(source.read_bytes(), source.name, "exec")

    def test_templates_and_scripts(self):
        for project in ["gothic-manor", "crafting-warehouse", "imperial-mansion"]:
            source = ROOT / project / "dsrc/sku.0"
            server = source / "sys.server/compiled/game"
            shared = source / "sys.shared/compiled/game"
            buildings = list((server / "object/building").rglob("*.tpf"))
            deeds = list((server / "object/tangible/deed").rglob("*.tpf"))
            self.assertEqual((len(buildings), len(deeds)), (1, 1))
            building = buildings[0].relative_to(server).with_suffix(".iff").as_posix()
            self.assertIn(f'"{building}"', deeds[0].read_text(encoding="utf-8"))
            for path in server.rglob("*.tpf"):
                client = shared / path.relative_to(server).with_name("shared_" + path.name)
                expected = client.relative_to(shared).with_suffix(".iff").as_posix()
                self.assertTrue(client.is_file())
                self.assertIn(f'"{expected}"', path.read_text(encoding="utf-8"))
            script, = (server / "script/structure").glob("*.java")
            self.assertIn("structure." + script.stem, buildings[0].read_text(encoding="utf-8"))

    def test_mansion(self):
        script = ROOT / "imperial-mansion/build_blockout.py"
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            destination = Path(folder) / "model"
            command = [sys.executable, "-I", "-B", str(script), str(destination)]
            subprocess.run(command, check=True, capture_output=True)
            model = (destination / "Imperial_Mansion_Blockout.obj").read_text()
            vertices = model.count("\nv ")
            self.assertGreater(vertices, 100)
            faces = [row.split()[1:] for row in model.splitlines() if row.startswith("f ")]
            self.assertGreater(len(faces), 50)
            self.assertTrue(all(1 <= int(i) <= vertices for face in faces for i in face))
            self.assertTrue((destination / "Imperial_Mansion_Blockout.mtl").is_file())
            info = json.loads((destination / "Native_Integration_Anchors.json").read_text())
            self.assertTrue(any(a["type"] == "native_structure_management" for a in info["anchors"]))
            self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_warehouse_station_types(self):
        scripts = ROOT / "crafting-warehouse/dsrc/sku.0/sys.server/compiled/game/script/structure"
        source = (scripts / "of_warehouse_crafting.java").read_text(encoding="utf-8")
        types = source.split("int[] TYPES = {", 1)[1].split("}", 1)[0]
        self.assertCountEqual([token.strip() for token in types.split(",") if token.strip()],
                              ["craftinglib.STATION_TYPE_" + name
                               for name in ("FOOD", "ARMOR", "STRUCTURE", "WEAPON", "SPACE")])
        self.assertIn("EFFECTIVENESS = 45.0f", source)
        self.assertIn("CAPACITY = 8000", source)

    def test_warehouse(self):
        raw = (ROOT / "crafting-warehouse/source/OF-WH-Fitted-Assembly.glb").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "fbc5bc6dbf75f6f2aa869038c618bfe1b51ad8d85b4f3688de89fb2220e3e06d")
        magic, version, size, length, kind = struct.unpack_from("<4sIII4s", raw)
        self.assertEqual((magic, version, size, kind), (b"glTF", 2, len(raw), b"JSON"))
        meta = json.loads(raw[20:20 + length])
        self.assertEqual(len(meta["animations"]), 2)
        self.assertTrue(all("uri" not in row for row in meta["images"] + meta["buffers"]))
        self.assertEqual(len(meta["images"]), 1)

    def test_cantina_ramp(self):
        folder = ROOT / "city-cantina/art"
        model = json.loads((folder / "layout.json").read_text())
        functions = runpy.run_path(str(folder / "cantina_foundation.py"))
        height = functions["approach_height"]
        self.assertAlmostEqual(height(model, -18.7), -1.8)
        self.assertAlmostEqual(height(model, -15.85), -.64)
        self.assertAlmostEqual(height(model, -13.), .52)
        self.assertAlmostEqual(height(model, model["threshold_y"]), .52)

    def test_adapter_rejects_unknown_sources(self):
        tools = runpy.run_path(str(ROOT / "adapt_templates.py"))
        self.assertEqual(tools["field"]('objectName = "a" "b"', "objectName", '"c" "d"'),
                         'objectName = "c" "d"')
        for sample in ("", 'objectName = "a" "b"\nobjectName = "c" "d"'):
            with self.assertRaises(ValueError):
                tools["field"](sample, "objectName", '"c" "d"')
        with self.assertRaises(ValueError):
            tools["once"]("x x", "x", "y")


if __name__ == "__main__":
    unittest.main(verbosity=2)
