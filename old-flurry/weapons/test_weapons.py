"""Offline consistency and failure-case checks using synthetic ingredient slots."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weapons


def fixtures(book):
    rows = []
    keys = set().union(*(d['set'] for d in weapons.read('recipe-deltas')[book]))
    for delta in weapons.read('recipe-deltas')[book]:
        if any(r['crafted_object_template'] == delta['source'] for r in rows):
            continue
        fields = dict.fromkeys(keys, '')
        fields.update(schematic_name=delta['schematic'], crafted_object_template=delta['source'],
                      entry_type=0, slots=delta['slots'], crafting_script=weapons.STOCK)
        rows.append(fields)
        for i in range(delta['slots']):
            rows.append(dict(fields, crafted_object_template='', entry_type=1, slot_name=i))
    return rows


class WeaponChecks(unittest.TestCase):
    def test_package(self):
        weapons.check()
        tables = weapons.fragments()
        self.assertEqual(len(tables['strings']), 19)
        self.assertEqual(len(tables['templates']), 12)

    def test_recipe_blocks(self):
        for book, total in zip(weapons.BOOKS, [25, 20]):
            base = fixtures(book)
            result = weapons.recipes(book, base)
            self.assertEqual(len(result), total)
            for index, row in enumerate(result):
                if row['entry_type'] == 0:
                    end = index + row['slots'] + 1
                    self.assertEqual([r['slot_name'] for r in result[index + 1:end]],
                                     list(range(row['slots'])))
            with self.assertRaises(ValueError):
                weapons.recipes(book, base + result)
            with self.assertRaises(ValueError):
                weapons.recipes(book, base[:-1])
            with self.assertRaises(ValueError):
                weapons.recipes(book, base + base)
            with self.assertRaises(ValueError):
                weapons.recipes(book, [])
            broken = [r.copy() for r in base]
            broken[1]['entry_type'] = 0
            with self.assertRaises(ValueError):
                weapons.recipes(book, broken)


if __name__ == '__main__':
    unittest.main()
