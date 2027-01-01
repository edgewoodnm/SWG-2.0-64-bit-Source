"""Run with a pristine dsrc checkout. No files in the checkout are changed."""
import re
from pathlib import Path
import struct
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / 'house'), str(HERE.parent / 'furniture')]
import stage
import audit_native
import check_frames
import native_forms as nf


class Integration(unittest.TestCase):
    def test_vanilla_delta(self):
        files = stage.overlay(DSRC)
        self.assertEqual(len(files), 42)
        for name, count in zip(stage.TABLES, (2, 1, 5)):
            key = stage.SERVER / 'datatables/structure' / (name + '.tab')
            original = (DSRC / key).read_bytes()
            result = files[key]
            self.assertTrue(result.startswith(original))
            self.assertEqual(len(result.splitlines()) - len(original.splitlines()), count)
            self.assertEqual(stage.merge_table(name, result), result)
            for nl in (b'\n', b'\r\n'):
                data = nl.join(original.splitlines())
                self.assertEqual(nl.join(stage.merge_table(name, data).splitlines()),
                                 nl.join(result.splitlines()))
            with self.assertRaises(ValueError):
                stage.merge_table(name, original + b'\n' + stage.HOUSE.encode() + b'\tbad\n')
            with self.assertRaises(ValueError):
                stage.merge_table(name, b'wrong' + original)
        rows = files[stage.SERVER / 'datatables/structure/player_structure.tab'].decode('latin1').splitlines()
        names = rows[0].split('\t')
        home, term = [dict(zip(names, r.split('\t'))) for r in rows[-2:]]
        self.assertEqual(home['LOT_REDUCTION'], '1')
        self.assertEqual(home['HAS_SIGN'], '1')
        self.assertEqual(term['CELL'], 'salon')
        self.assertEqual([float(term[c]) for c in 'XYZ'], [3.95, .52, -5.38])
        for template in [home['TEMP_STRUCTURE'], term['OBJECT'], stage.SPEC['sign']['template']]:
            self.assertTrue((DSRC / stage.SERVER / Path(template).with_suffix('.tpf')).is_file(), template)

    def test_localization(self):
        raw = stage.strings()
        self.assertEqual(struct.unpack_from('<IBII', raw), (0xabcd,1,37,36))
        offset = 13
        texts = {}
        values = {}
        for i in range(1,37):
            key, flags, n = struct.unpack_from('<III', raw, offset)
            self.assertEqual((key,flags), (i,0xffffffff))
            texts[key] = raw[offset+12:offset+12+2*n].decode('utf-16-le')
            offset += 12 + 2*n
        for i in range(1,37):
            key, n = struct.unpack_from('<II', raw, offset)
            name = raw[offset+8:offset+8+n].decode('ascii')
            values[name] = texts[key]
            offset += 8+n
        self.assertEqual(len(raw), offset)
        self.assertEqual(len(values),36)
        for obj, name in zip(stage.SPEC['objects'], ['house','deed']+[f'f{i:02d}' for i in range(1,17)]):
            self.assertEqual(values[name], obj['name'])
            self.assertTrue(values[name + '_d'])

    def test_art(self):
        files = stage.resources()
        audit_native.ROOT = HERE / 'art'
        audit_native.SEEN.clear()
        audit_native.audit()
        check_frames.measure(audit_native.ROOT / 'appearance/mesh', .025)
        seats, bindings, textures = set(), set(), set()
        for name,data in files.items():
            if name.endswith(('.msh','.pob','.apt','.flr','.lod','.cdf','.sht','.sfp')):
                self.assertEqual(data[:4], b'FORM')
                self.assertEqual(int.from_bytes(data[4:8], 'big'), len(data)-8)
            if name.endswith('.apt'):
                target = nf.redirect_target(data)
                if name == nf.OFF:
                    self.assertEqual(target, nf.NO_RENDER)
                else:
                    self.assertIn(target, files)
            if name.startswith('appearance/lod/of_republic_f'):
                nf.lod(data)
                if b'foot\0' in data:
                    self.assertEqual(data.count(b'foot\0'), 1)
                    seats.add(Path(name).stem[-2:])
            if name.startswith('appearance/mesh/of_republic_f'):
                nf.mesh(data)
            if name.endswith('.msh'):
                for ref in re.findall(rb'shader/[a-z0-9_]+\.sht', data):
                    if ref != b'shader/ply_window_house_window_aa7.sht':
                        bindings.add(ref.decode())
            if name.endswith('.sht'):
                texture, = re.findall(rb'texture/[a-z0-9_]+\.dds', data)
                textures.add(texture.decode())
                self.assertTrue(b'effect/a_simple.eft\0' in data or
                                b'effect/a_alpha_emis_full_bloom_soft.eft\0' in data)
        self.assertEqual(seats, {'02','05','08','09','12','16'})
        self.assertEqual(bindings, {k for k in files if k.endswith('.sht')})
        self.assertEqual(textures, {k for k in files if k.endswith('.dds')})
        self.assertEqual((len(bindings),len(textures)), (66,62))
        child = nf.take(nf.take(nf.take(nf.blocks(files['clientdata/of_republic_f01.cdf']), 'CLDF'), '0000'), 'CHLD')
        path, transform = child.split(b'\0',1)
        self.assertEqual(path, b'appearance/of_republic_f01_skyline.apt')
        self.assertEqual(transform, struct.pack('<17f',0,.54,0,*([0]*14)))


if __name__ == '__main__':
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit('Usage: python -I -B test_stage.py /path/to/dsrc')
    DSRC = Path(sys.argv.pop())
    unittest.main()
