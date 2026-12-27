"""Exercise the recipes in plain Python. Mesh primitives and modifiers need Blender."""
import math
import sys
import unittest
from unittest.mock import MagicMock, patch

from build import catalog


class Vector(tuple):
    @property
    def x(self):
        return self[0]

    @property
    def length(self):
        return math.sqrt(sum(c*c for c in self))

    def __add__(self, other):
        return Vector(a+b for a,b in zip(self, other))

    def __sub__(self, other):
        return Vector(a-b for a,b in zip(self, other))

    def __truediv__(self, n):
        return Vector(a/n for a in self)

    def __rmul__(self, n):
        return Vector(a*n for a in self)

    def cross(self, other):
        a,b,c = self
        x,y,z = other
        return Vector((b*z-c*y, c*x-a*z, a*y-b*x))

    def normalized(self):
        return self/self.length

    def to_track_quat(self, *_):
        return MagicMock()


class TestRecipes(unittest.TestCase):
    def test_both_levels(self):
        api = MagicMock()
        mathutils = MagicMock(Vector=Vector)
        with patch.dict(sys.modules, {"bpy": api, "mathutils": mathutils}):
            names = set()
            for family, stem, make in catalog():
                self.assertNotIn(stem, names)
                self.assertRegex(stem, r"^[a-z0-9_]+$")
                names.add(stem)
                for level in (0,1):
                    with self.subTest(stem=stem, level=level):
                        raw = api.data.meshes.new.return_value.from_pydata
                        raw.reset_mock()
                        api.ops.mesh.reset_mock()
                        make(MagicMock(), level == 0)
                        self.assertTrue(raw.called or api.ops.mesh.method_calls)
                        for call in raw.call_args_list:
                            vertices, _, faces = call.args
                            self.assertTrue(vertices and faces)
                            for v in vertices:
                                self.assertEqual(len(v), 3)
                                self.assertTrue(all(math.isfinite(x) for x in v))
                            for face in faces:
                                self.assertGreaterEqual(len(set(face)), 3)
                                self.assertGreaterEqual(min(face), 0)
                                self.assertLess(max(face), len(vertices))
            self.assertEqual(len(names), 80)


if __name__ == "__main__":
    unittest.main()
