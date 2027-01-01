"""Check all source templates offline. Optionally pass the stock dsrc root."""
import json
from pathlib import Path
import re
import sys
import unittest


HERE = Path(__file__).resolve().parent
SPEC = json.loads((HERE.parent / 'bindings.json').read_bytes())
PARENTS = {
    'player_building': ('building/base/base_player_building', 'building/base/shared_base_player_building'),
    'deed_building': ('tangible/deed/base/base_deed', 'tangible/deed/base/shared_deed_building_base'),
    'furniture_base': ('tangible/furniture/base/furniture_base', 'tangible/furniture/base/shared_furniture_base'),
}
VERSIONS = {
    # Building (when present), tangible, object. Server first, then shared.
    'player_building': ((1, 1, 3), (0, 4, 6)),
    'deed_building': ((0, 7), (6, 5)),
    'furniture_base': ((4, 11), (10, 10)),
}


def tree(side):
    return Path('sku.0', 'sys.' + side, 'compiled', 'game')


def check_stock(dsrc):
    """Require the six direct vanilla parents and the ordinary placement script."""
    required = [tree(side) / 'object' / (name + '.tpf')
                for pair in PARENTS.values() for side, name in zip(('server', 'shared'), pair)]
    required.append(tree('server') / 'script/item/structure_deed/player_structure_deed.java')
    for relative in required:
        if not (dsrc / relative).is_file():
            raise FileNotFoundError(dsrc / relative)


class Templates(unittest.TestCase):
    def test_pairs(self):
        source = HERE / 'dsrc'
        expected = set()
        for n, obj in enumerate(SPEC['objects']):
            with self.subTest(template=obj['object']):
                key = 'house' if n == 0 else 'deed' if n == 1 else f'f{n - 1:02d}'
                server = {'sharedTemplate': f'"{obj["shared"]}"'}
                shared = {
                    'objectName': f'"of_republic" "{key}"',
                    'detailedDescription': f'"of_republic" "{key}_d"',
                    'lookAtText': f'"of_republic" "{key}_d"',
                    'appearanceFilename': f'"{obj.get("appearance", "appearance/eqp_tool_datapad.apt")}"',
                }
                if key == 'house':
                    server.update(objvars=f'+["structure.capacity_override" = {SPEC["capacity"]}]',
                                  scripts=f'+["{obj["script"]}"]')
                    shared.update(structureFootprintFileName=f'"{obj["footprint"]}"',
                                  portalLayoutFilename=f'"{obj["portal"]}"', clearFloraRadius='20')
                elif key == 'deed':
                    self.assertEqual(obj['builds'], SPEC['objects'][0]['object'])
                    server.update(objvars=f'+[ "player_structure.deed.template" = "{obj["builds"]}", '
                                          f'"player_structure.deed.buildtime" = {obj["buildTime"]}]',
                                  scripts='+["item.structure_deed.player_structure_deed"]')
                else:
                    shared.update(portalLayoutFilename='""', clientDataFile=f'"{obj.get("clientData", "")}"')
                    if not obj['collision']:
                        shared['forceNoCollision'] = 'true'

                for side, field, fields, parent in zip(('server', 'shared'), ('object', 'shared'),
                                                       (server, shared), PARENTS[obj['parent']]):
                    path = source / tree(side) / Path(obj[field]).with_suffix('.tpf')
                    expected.add(path)
                    text = path.read_text(encoding='ascii')
                    versions = VERSIONS[obj['parent']][int(side == 'shared')]
                    classes = ('building_object_template', 'tangible_object_template', 'object_template')
                    directives = [f'@base object/{parent}.iff']
                    directives.extend(f'@class {name} {ver}'
                                      for name, ver in zip(classes[-len(versions):], versions))
                    self.assertEqual([line for line in text.splitlines() if line.startswith('@')], directives)
                    text = re.sub(r'\n[ \t]+', ' ', text)
                    assignments = [line.split(' = ', 1) for line in text.splitlines() if not line.startswith('@')]
                    self.assertEqual(len(assignments), len(fields))
                    self.assertEqual(dict(assignments), fields)
        self.assertEqual(len(expected), 36)
        self.assertEqual(set(source.rglob('*.tpf')), expected)


if __name__ == '__main__':
    if len(sys.argv) == 2 and not sys.argv[1].startswith('-'):
        check_stock(Path(sys.argv.pop()))
    unittest.main()
