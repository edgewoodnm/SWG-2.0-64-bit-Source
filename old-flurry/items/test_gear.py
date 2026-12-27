"""Offline checks for gear fragments. The fixtures contain no game files."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recipes


def fixture():
    groups = recipes.package()
    stats, tiers = [], []
    for i, key in enumerate(sorted(groups), 1):
        for target in groups[key].values():
            name = target.replace('item_old_flurry_', 'item_', 1)
            stats.append(dict(name=name, objvars=f'int:item.set.set_id={i},int:extra=9',
                              skill_mods='example', other='keep'))
        for threshold in (2, 3, 5):
            tiers.append(dict(source=str(i), count=str(threshold), effect=f'test_{i}_{threshold}'))
    return groups, stats, tiers


class GearTest(unittest.TestCase):
    def test_jewelry(self):
        groups, stats, tiers = fixture()
        out = recipes.jewelry(groups, stats, tiers)
        self.assertEqual(len(out['item_stats']), 120)
        self.assertEqual(len(out['old_flurry_jewelry_box']), 24)
        self.assertEqual(len(out['item_sets']), 72)
        self.assertEqual(out['old_flurry_jewelry_box'][3]['label'], 'Grenadier Set')
        for i, row in enumerate(out['old_flurry_jewelry_box']):
            names = [row[c] for c in recipes.COLUMNS]
            items = out['item_stats'][5 * i:5 * i + 5]
            self.assertEqual(names, [r['name'] for r in items])
            for r in items:
                self.assertEqual(r['objvars'], f'int:item.set.set_id={160001 + i},int:extra=9')
                self.assertEqual(r['other'], 'keep')
            for tier in out['item_sets'][3 * i:3 * i + 3]:
                self.assertEqual(tier['source'], str(160001 + i))
                self.assertEqual(tier['effect'], f"test_{i + 1}_{tier['count']}")
        self.assertEqual(tiers[0]['source'], '1')
        self.assertEqual(stats[0]['objvars'], 'int:item.set.set_id=1,int:extra=9')

    def test_bad_inputs(self):
        groups, stats, tiers = fixture()
        for bad_stats, bad_tiers in (
            (stats[:-1], tiers), (stats + stats[:1], tiers), (stats, tiers[:-1]),
            (stats, tiers + [dict(tiers[0], source='160017')]),
            (stats + [dict(stats[0], name='extra', objvars='int:item.set.set_id=160024')], tiers),
            ([dict(stats[0], objvars='int:item.set.set_id=9')] + stats[1:], tiers),
            ([dict(stats[0], objvars='')] + stats[1:], tiers),
            ([dict(stats[0], objvars='int:item.set.set_id=1,int:item.set.set_id=2')] + stats[1:], tiers),
        ):
            with self.assertRaises(ValueError):
                recipes.jewelry(groups, bad_stats, bad_tiers)

    def test_armor(self):
        stats = recipes.armor_stats()
        self.assertEqual(len(stats), 9)
        for slot, row in zip(recipes.SLOTS, stats):
            self.assertEqual(row['name'], recipes.ARMOR + slot)
            self.assertEqual((row['armor_level'], row['armor_category'], row['sockets'],
                              row['hit_points']), (2, 2, 0, 45000))
            source = f'sharedTemplate = "{recipes.PREFIX}composite/shared_armor_composite_{slot}.iff"'
            self.assertEqual(recipes.customize(source, slot, False),
                             f'sharedTemplate = "{recipes.PREFIX}old_flurry/shared_{row["name"]}.iff"')
            look = (f'objectName = "demo" "name"\ndetailedDescription = "demo" "note"\n'
                    f'appearanceFilename = "appearance/armor_composite_s01_{slot}_f.sat"\n'
                    'unrelated = 42\n')
            shared = recipes.customize(look, slot, True)
            self.assertIn(f'appearance/old_flurry_composite_{slot}_f.sat', shared)
            self.assertIn(f'"static_item_n" "{row["name"]}"', shared)
            self.assertIn(f'"static_item_d" "{row["name"]}"', shared)
            self.assertIn('unrelated = 42', shared)
            self.assertIn('appearance/armor_composite_s01_', recipes.customize(look, slot, True, True))
        with self.assertRaises(ValueError):
            recipes.customize('unexpected', 'helmet', True)
        with self.assertRaises(ValueError):
            recipes.customize('unexpected', 'helmet', False)

    def test_appearance(self):
        key = 'Object Template Name'
        rows = [{key: 'shared_armor_composite_' + slot, 'sample': ''}
                for slot in recipes.SLOTS]
        rows[0]['sample'] = 'appearance/armor_composite_helmet_f.sat'
        self.assertEqual(recipes.mappings(rows, False)[0]['sample'],
                         'appearance/old_flurry_composite_helmet_f.sat')
        self.assertEqual(recipes.mappings(rows, True)[0]['sample'], rows[0]['sample'])
        with self.assertRaises(ValueError):
            recipes.mappings(rows[:-1], False)


if __name__ == '__main__':
    unittest.main()
