"""Run directly with Python 3.10 or newer. No game installation is used."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from stairs import PRESETS, build, design, export


def normal(a, b, c):
    u, v, w = (b[i] - a[i] for i in range(3))
    p, q, r = (c[i] - a[i] for i in range(3))
    return v*r - w*q, w*p - u*r, u*q - v*p


def heights(mesh, x, z):
    """Independently sample exported faces in the horizontal plane."""
    vertices = mesh["vertices"]
    for _, i, j, k in mesh["triangles"]:
        a, b, c = vertices[i], vertices[j], vertices[k]
        p = (x, 0, z)
        divisor = normal(a, b, c)[1]
        if not divisor:  # vertical riser
            continue
        weights = [normal(p, b, c)[1] / divisor,
                   normal(a, p, c)[1] / divisor,
                   normal(a, b, p)[1] / divisor]
        if min(weights) >= -1e-9:
            yield sum(weight * v[1] for weight, v in zip(weights, (a, b, c)))


class StairTests(unittest.TestCase):
    def test_reference_dimensions(self):
        for name, height, run, span, turn in [
            ("warehouse", 4.2, 3.64, 6.6, 3.0),
            ("manor", 4.0, math.sqrt(12), 10., 2.8),
        ]:
            d = design(name)
            m = build(d)["measurements"]
            self.assertAlmostEqual(m["pitch_degrees"], 30, delta=.02)
            self.assertAlmostEqual(m["step_rise"], height / 22)
            self.assertAlmostEqual(m["tread_depth"], run / 11)
            self.assertAlmostEqual(m["overall_width"], span)
            self.assertAlmostEqual(m["overall_depth"], run + turn)
            self.assertEqual(d.inset, .38)
            self.assertEqual(d.radius, .6)

    def test_custom_is_independent(self):
        d = design("manor", height=5.6, risers=15)
        self.assertAlmostEqual(d.pitch, 30)
        self.assertAlmostEqual(d.run, 2.8 * math.sqrt(3))
        self.assertEqual(PRESETS["manor"].height, 4.)
        self.assertEqual(design(run=4).run, 4)
        self.assertEqual(design(gap=.8, width=2).span, 4.8)

    def test_reject_unsafe_or_ambiguous_dimensions(self):
        for invalid in [
            dict(height=0), dict(landing=1.2), dict(width=1), dict(run=-1),
            dict(gap=0), dict(radius=0), dict(risers=0), dict(risers=4.1),
            dict(overhang=-.1), dict(width=math.nan), dict(inset=math.inf),
            dict(angle=0), dict(angle=90), dict(angle=math.nan),
            dict(angle=42, run=4), dict(angle=45, inset=.38),
        ]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                design(**invalid)

    def test_mesh_topology_and_winding(self):
        for d in [*PRESETS.values(), design(angle=35, risers=1), design(angle=55, risers=15)]:
            model = build(d)
            for name in ("walk", "visible"):
                mesh = model[name]
                vertices = mesh["vertices"]
                self.assertEqual(len(vertices), len(set(vertices)))
                edges = Counter()
                graph = defaultdict(set)
                counts = Counter()
                for part, i, j, k in mesh["triangles"]:
                    counts[part] += 1
                    x, y, z = normal(vertices[i], vertices[j], vertices[k])
                    self.assertAlmostEqual(x, 0)
                    if part.endswith("_riser"):
                        self.assertEqual(y, 0)
                        self.assertGreater(z if part.startswith("upper") else -z, 0)
                    else:
                        self.assertGreater(y, 0)
                    for a, b in ((i, j), (j, k), (k, i)):
                        edges[a, b] += 1
                        graph[a].add(b)
                        graph[b].add(a)
                self.assertEqual(max(edges.values()), 1, "repeated or reversed winding")
                self.assertEqual(counts["lower_riser"], 2 * d.risers if name == "visible" else 0)
                self.assertEqual(counts["upper_riser"], counts["lower_riser"])
                # Each flight's top edge must have two opposite uses at the landing.
                for a in [0, d.width + d.gap]:
                    b = d.width if a == 0 else d.span
                    i = vertices.index((a, d.rise, d.run))
                    j = vertices.index((b, d.rise, d.run))
                    self.assertEqual((edges[i, j], edges[j, i]), (1, 1))
                pending, seen = [0], set()
                while pending:
                    vertex = pending.pop()
                    if vertex not in seen:
                        seen.add(vertex)
                        pending.extend(graph[vertex] - seen)
                self.assertEqual(len(seen), len(vertices))
                self.assertEqual(len(vertices) - sum(len(v) for v in graph.values()) // 2
                                 + len(mesh["triangles"]), 1)

    def test_route_and_step_offsets(self):
        for d in [*PRESETS.values(), design(angle=48, risers=7, width=2.35, gap=.7)]:
            model = build(d)
            route = model["route"]
            self.assertEqual((route[0][1], route[-1][1]), (0, d.height))
            error = d.rise / (2 * d.risers)
            worst = 0
            for a, b in zip(route, route[1:]):
                # Include each seam and both sides of every vertical riser.
                steps = 4 * d.risers
                for i in range(steps + 1):
                    x, y, z = [v + (w - v) * (i / steps) for v, w in zip(a, b)]
                    floors = list(heights(model["walk"], x, z))
                    treads = list(heights(model["visible"], x, z))
                    self.assertTrue(floors and treads)
                    self.assertLess(max(abs(h-y) for h in floors), 1e-9)
                    worst = max(worst, max(abs(h-y) for h in treads))
            self.assertAlmostEqual(worst, error)

    def test_supports_below_contact_and_radius_margin(self):
        for pitch in range(30, 66, 5):
            d = design(angle=pitch)
            model = build(d)
            self.assertAlmostEqual(d.pitch, pitch)
            self.assertEqual(len(model["support_boxes"]), 2 * d.risers + 1)
            for box in model["support_boxes"]:
                lo, hi = box["min"], box["max"]
                self.assertTrue(all(a < b for a, b in zip(lo, hi)))
                x = (lo[0] + hi[0]) / 2
                for z in (lo[2], (lo[2] + hi[2])/2, hi[2]):
                    y = min(heights(model["walk"], x, z))
                    self.assertGreater(y - hi[1], d.radius * math.tan(math.radians(pitch)))

    def test_exports_match_and_do_not_overwrite(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            root = Path(temp)
            model = build(design("manor"))
            export(model, root / "a")
            export(model, root / "b")
            with self.assertRaises(FileExistsError):
                export(build(design()), root / "a")
            parsed = json.loads((root / "a/stairs.json").read_text(encoding="utf-8"))
            self.assertEqual(parsed, json.loads(json.dumps(model)))
            for asset in (root / "a").iterdir():
                self.assertEqual(asset.read_bytes(), (root / "b" / asset.name).read_bytes())
            for part in ("visible", "walk"):
                vertices, faces = [], []
                for line in (root / "a" / (part + ".obj")).read_text(encoding="utf-8").splitlines():
                    kind, *values = line.split()
                    if kind == "g":
                        group, = values
                    elif kind == "v":
                        vertices.append(list(map(float, values)))
                    elif kind == "f":
                        faces.append([group, *(int(i)-1 for i in values)])
                self.assertEqual(vertices, parsed[part]["vertices"])
                self.assertEqual(faces, parsed[part]["triangles"])

    def test_cli(self):
        with tempfile.TemporaryDirectory(dir=HERE) as temp:
            cmd = [sys.executable, "-I", "-B", str(HERE / "stairs.py"), "sample stairs"]
            bad = subprocess.run(cmd + ["--angle", "30", "--run", "3"], cwd=temp, capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertFalse((Path(temp) / "sample stairs").exists())
            ok = subprocess.run(cmd + ["--height", "4.8", "--angle", "35", "--risers", "13"],
                                cwd=temp, capture_output=True, check=True)
            self.assertIn(b"35.000 degrees", ok.stdout)
            data = json.loads((Path(temp) / "sample stairs/stairs.json").read_text(encoding="utf-8"))
            self.assertEqual(data["design"]["risers"], 13)
            self.assertEqual(data["design"]["height"], 4.8)


if __name__ == "__main__":
    unittest.main(verbosity=2)
