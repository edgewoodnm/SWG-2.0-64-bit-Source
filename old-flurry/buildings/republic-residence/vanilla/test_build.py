"""Exercise the Ant output checker with disposable, synthetic IFF fragments."""
from pathlib import Path
import runpy
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = Path(__file__).resolve().with_name('check_build.py')
CHECK = runpy.run_path(str(SCRIPT))
SPEC = CHECK['SPEC']
HOUSE = SPEC['objects'][0]['object']
CRC = CHECK['crc']


def chunk(tag, data):
    return struct.pack('>4sI', tag, len(data)) + data


def form(kind, *parts):
    return chunk(b'FORM', kind + b''.join(parts))


def string(text):
    return text.encode('ascii') + b'\0'


def u32(value):
    return struct.pack('<I', value)


def registry(entries):
    pool, offsets, ids = bytearray(), bytearray(), bytearray()
    for value, name in sorted(entries):
        offsets.extend(u32(len(pool)))
        pool.extend(string(name))
        ids.extend(u32(value))
    return form(b'CSTB', form(b'0000', chunk(b'DATA', u32(len(entries))),
                              chunk(b'CRCT', ids), chunk(b'STRT', offsets), chunk(b'STNG', pool)))


def table(names, records):
    cols = u32(len(names)) + b''.join(map(string, names))
    rows = u32(len(records)) + b''.join(string(x) for row in records for x in row)
    return form(b'DTII', form(b'0001', chunk(b'COLS', cols),
                              chunk(b'TYPE', b's\0' * len(names)), chunk(b'ROWS', rows)))


def template(kind, **refs):
    parts = [chunk(b'XXXX', string(k) + b'\1' + string(v)) for k, v in refs.items()]
    return form(kind, form(b'0001', *parts))


class Build(unittest.TestCase):
    def test_registry_rejections(self):
        self.assertEqual(CRC('123456789'), 0xfc891918)
        key = CRC(HOUSE)
        valid = (key, HOUSE)
        for entries in [[(key, HOUSE.upper())], [(key + 1, HOUSE)], [(key, 'other')],
                        [valid, (key, 'other')], [valid, (key + 1, HOUSE)], []]:
            with self.subTest(entries=entries), self.assertRaises(ValueError):
                CHECK['check_registry'](registry(entries), {HOUSE: key})

    def test_cli(self):
        with TemporaryDirectory() as work:
            root = Path(work) / 'sku.0'
            server = root / 'sys.server/compiled/game'
            shared = root / 'sys.shared/compiled/game'
            tables = server / 'datatables/structure'

            def put(path, content):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content)

            def run(*flags):
                return subprocess.run([sys.executable, '-I', '-B', str(SCRIPT), work, *flags],
                                      capture_output=True, text=True)

            for obj in SPEC['objects']:
                house = obj['object'] == HOUSE
                refs = {'sharedTemplate': obj['shared']}
                if 'builds' in obj:
                    refs['objvars'] = 'player_structure.deed.template\0\3\1' + HOUSE
                put(server / obj['object'], template(b'BUIO' if house else b'TANO', **refs))
                put(shared / obj['shared'], template(
                    b'SBOT' if house else b'STOT',
                    appearanceFilename=obj.get('appearance', 'appearance/eqp_tool_datapad.apt'),
                    portalLayoutFilename=obj.get('portal', ''),
                    structureFootprintFileName=obj.get('footprint', ''),
                    clientDataFile=obj.get('clientData', '')))
            client = [obj['shared'] for obj in SPEC['objects']]
            paths = client + [obj['object'] for obj in SPEC['objects']]
            for side, names in [('client', client), ('server', paths)]:
                put(root / ('sys.' + side) / CHECK['REGISTRY'], registry([(CRC(n), n) for n in names]))
            put(tables / 'player_structure.iff', table(['STRUCTURE', 'OBJECT', 'CELL'],
                [[HOUSE, '', ''], ['', SPEC['terminal']['template'], 'salon']]))
            put(tables / 'player_structure_sign.iff', table(['STRUCTURE_APPEARANCE', 'DEFAULT_SIGN'],
                [[HOUSE, SPEC['sign']['template']]]))
            cells = tables / 'cell_height.iff'
            put(cells, table(['template', 'cell'], [[HOUSE, room] for room in SPEC['rooms'][1:]]))
            output = run('--tsv')
            self.assertEqual(output.returncode, 0, output.stderr)
            self.assertEqual(output.stdout.splitlines(),
                             [f"{struct.unpack('<i', u32(CRC(p)))[0]}\t{p}" for p in sorted(paths)])
            self.assertIn('-309240247\t' + HOUSE, output.stdout)

            # Never emit partial database comparisons on a failed readback.
            for path, replacement in [
                (server / HOUSE, template(b'BUIO', sharedTemplate=client[1], decoy=client[0])),
                (shared / client[0], b'FORM'),
                (cells, table(['template', 'cell'], [[HOUSE, 'salon']] * 5)),
                (root / 'sys.client' / CHECK['REGISTRY'], registry([(CRC(HOUSE), HOUSE)])),
            ]:
                with self.subTest(path=path):
                    original = path.read_bytes()
                    path.write_bytes(replacement)
                    failure = run('--tsv')
                    self.assertNotEqual(failure.returncode, 0)
                    self.assertIn(path.name, failure.stderr)
                    self.assertEqual(failure.stdout, '')
                    path.write_bytes(original)


if __name__ == '__main__':
    unittest.main()
