"""Offline checks for the three detail layers."""
import json
import math
from pathlib import Path
import tempfile
import unittest

from export import export
from commons import normal


class TestFinishes(unittest.TestCase):
    def test_export(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as d:
            output = Path(d) / "draft"
            export(output)
            with self.assertRaises(FileExistsError):
                export(output)
            samples = {p.stem: json.loads(p.read_text()) for p in output.glob("*.json")}
            self.assertEqual(set(samples), {"warehouse", "manor", "cantina"})
            for key, data in samples.items():
                for tri in data["floor"]:
                    normal(*tri)
                if key == "cantina":
                    continue
                for lo, hi in data["boxes"]:
                    self.assertTrue(all(a < b for a,b in zip(lo,hi)))
                a,b,c,d,e,f = data["route"]
                self.assertEqual(b[1], c[1])
                self.assertEqual(c[1], d[1])
                self.assertEqual(d[1], e[1])
                for p,q in ((a,b),(e,f)):
                    slope = (q[1]-p[1]) / abs(q[2]-p[2])
                    self.assertAlmostEqual(math.degrees(math.atan(slope)), 30, delta=.05)
            w = samples["warehouse"]
            self.assertEqual(len(w["quads"]), 390)
            self.assertEqual(w["terminal"]["xyz"], [9.65,.52,-8.6])
            self.assertEqual(len(w["boxes"]), 50)
            m = samples["manor"]
            self.assertEqual(len(m["boxes"]), 65)
            for verts,faces in m["indexed_mesh"].values():
                for tri in faces:
                    self.assertTrue(all(0 <= i < len(verts) for i in tri))
            c = samples["cantina"]
            self.assertEqual(sum(map(len,c["roof"].values())), 1632)
            for tris in c["roof"].values():
                for tri in tris:
                    self.assertGreater(normal(*(v[:3] for v in tri))[1],0)
            x,y,z = c["approach_node"]
            self.assertAlmostEqual(y,.52 + 2.32*(z+13)/5.7)


if __name__ == "__main__":
    unittest.main()
