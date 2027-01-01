"""Isolated client assembly and registration tests with synthetic inputs."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import client
from test_build import CRC, registry


OTHER = 'object/tangible/example/shared_other.iff'
BASE = (CRC(OTHER), OTHER)


class Registry(unittest.TestCase):
    def test_preserve_existing_and_partial(self):
        name, value = next(iter(client.SHARED.items()))
        for before in [[BASE], [BASE, (value, name)]]:
            source = registry(before)
            merged = client.merge_registry(source)
            pairs, pool = client.entries(merged)
            old, text = client.entries(source)
            self.assertTrue(pool.startswith(text))
            self.assertTrue(set(old) <= set(pairs))
            self.assertEqual(len(pairs), 19)
            self.assertEqual(pairs, sorted(pairs))
            self.assertEqual(client.merge_registry(merged), merged)
            client.check_build.check_registry(merged, {OTHER: BASE[0], **client.SHARED})

    def test_no_conflicts(self):
        name, value = next(iter(client.SHARED.items()))
        for bad in [registry([]), registry([BASE])[:-1], registry([(value, OTHER)]),
                    registry([(value + 1, name)]), registry([(value, name.upper())]),
                    registry([(value, name.replace('/', '\\'))]), registry([BASE, BASE])]:
            with self.assertRaises(ValueError):
                client.merge_registry(bad)


class Overlay(unittest.TestCase):
    def test_file_scope(self):
        # The template and table reader has its own native-format fixtures in test_build.
        resources = {f'appearance/of_republic_{i}.apt': str(i).encode() for i in range(269)}
        stage = SimpleNamespace(resources=lambda: resources)
        with TemporaryDirectory() as work, patch.dict(sys.modules, {'stage': stage}), \
                patch.object(client.check_build, 'verify') as verify:
            root = Path(work)
            source = root / 'stage'
            data = root / 'data'
            original = root / 'game' / client.REGISTRY
            out = root / 'overlay'

            def put(path, raw):
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(raw)

            put(original, registry([BASE]))
            for path, raw in resources.items():
                put(source / 'resources' / path, raw)
            for path in client.SHARED:
                put(data / 'sku.0/sys.shared/compiled/game' / path, path.encode())
            put(source / 'resources/unrelated.txt', b'skip')
            put(data / 'sku.0/sys.shared/compiled/game' / OTHER, b'skip')
            put(data / 'sku.0/sys.server/compiled/game/unrelated.iff', b'skip')

            self.assertEqual(client.assemble(source, data, original, out), 288)
            verify.assert_called_once_with(data.resolve())
            paths = {p.relative_to(out).as_posix() for p in out.rglob('*') if p.is_file()}
            self.assertEqual(paths, {*resources, *client.SHARED, client.REGISTRY})
            self.assertEqual(original.read_bytes(), registry([BASE]))
            self.assertEqual((out / client.REGISTRY).read_bytes(), client.merge_registry(registry([BASE])))
            for path in client.SHARED:
                self.assertEqual((out / path).read_bytes(), path.encode())
            for where in [out, source / 'out', data / 'out', root / 'game/out']:
                with self.assertRaises(ValueError):
                    client.assemble(source, data, original, where)

            invalid = root / 'invalid'
            verify.side_effect = ValueError('unverified build')
            with self.assertRaisesRegex(ValueError, 'unverified build'):
                client.assemble(source, data, original, invalid)
            verify.side_effect = None
            put(source / 'resources' / next(iter(resources)), b'drift')
            with self.assertRaisesRegex(ValueError, 'staged bytes changed'):
                client.assemble(source, data, original, invalid)
            self.assertFalse(invalid.exists())


if __name__ == '__main__':
    unittest.main()
