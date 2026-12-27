"""Validate Old Flurry weapon sources or write reviewable TSV fragments offline."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BOOKS = ('weapon_appearance', 'weapon_schematics')
DATA = ('master_item', 'weapon_stats', 'appearance_bonus', 'weapon_level')
FX = 'combat_effects_ranged'
STOCK = 'systems.crafting.weapon.core.crafting_new_weapon_final'


def read(name):
    return json.loads((ROOT / (name + '.json')).read_text(encoding='utf-8'))


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def crc(text):
    value = 0xffffffff
    for byte in text.encode('ascii'):
        value ^= byte << 24
        for bit in range(8):
            feedback = 0x04c11db7 if value & 0x80000000 else 0
            value = ((value << 1) & 0xffffffff) ^ feedback
    value ^= 0xffffffff
    return value if value < 0x80000000 else value - 0x100000000


def check():
    registrations = read('templates')
    links = {r['template']: r for r in registrations}
    require(len(links) == len({r['crc'] for r in registrations}) == len(registrations) == 12,
            'Duplicate or missing template')
    bodies = {}
    for path, record in links.items():
        require(record['crc'] == crc(path), path)
        file = ROOT / 'templates' / (path[:-4] + '.tpf')
        src = file.read_text(encoding='utf-8')
        require(src.splitlines()[0] == '@base ' + record['base'], path)
        bodies[path] = src
    strings = read('strings')
    items = read('rows/master_item')
    stats = read('rows/weapon_stats')
    weapons = {i['template_name']: i for i in items if i['type'] == 1}
    require(len(items) == 4 and len(weapons) == len(stats) == 3, 'Item count')
    require({i['name'] for i in weapons.values()} == {r['name'] for r in stats}, 'Stat links')
    for table in ('static_item_n', 'static_item_d'):
        require(set(strings[table]) == {i['name'] for i in items}, table)
    levels = read('rows/weapon_level')
    require(len(levels) == 1, 'Gatlin level')
    level = levels[0]
    gatlin = weapons[level['crafted_object_template']]
    require(level['secondary_restriction'] == gatlin['required_skill'] == 'commando' and
            level['weapon_level'] == gatlin['required_level'] == 88, 'Commando certification')
    deed = next(r for r in items if r['type'] == 3)
    java = (ROOT / 'script/old_flurry/gatlin_deed.java').read_text(encoding='utf-8')
    require(deed['scripts'] == 'old_flurry.gatlin_deed' and deed['name'] in java and
            gatlin['name'] in java, 'Deed linkage')
    craft = (ROOT / 'script/old_flurry/craft_ar15.java').read_text(encoding='utf-8')
    schema = {r['crafted_object_template']: r['schematic_name']
              for r in read('rows/appearance_bonus')}
    require(schema.keys() == weapons.keys(), 'Bonus links')
    deltas = read('recipe-deltas')
    for book in BOOKS:
        require(len(deltas[book]) == 3 and
                {d['set']['crafted_object_template'] for d in deltas[book]} == weapons.keys(), book)
        for delta in deltas[book]:
            fields = delta['set']
            path = fields['crafted_object_template']
            name = schema[path]
            require(name == fields['schematic_name'] and
                    fields['crafted_object_template_hash'] == crc(path), path)
            if book == 'weapon_schematics':
                require(fields['crc_schematic_name'] == crc(name), name)
            ref = 'object/draft_schematic/weapon/appearance/'
            draft = ref + name + '.iff'
            shared = ref + 'shared_' + name + '.iff'
            shared_item = str(Path(path).with_name('shared_' + Path(path).name).as_posix())
            require(path in bodies[draft] and shared in bodies[draft] and
                    shared_item in bodies[shared] and shared_item in bodies[path], name)
            if 'ar15' in path:
                require(path in craft and fields['elemental_type'] == 64 and
                        fields['crafting_script'] == 'old_flurry.craft_ar15' and
                        fields['crafting_script'] in bodies[draft], name)


def unique_index(rows, key, name):
    indices = [i for i, r in enumerate(rows) if r[key] == name]
    require(len(indices) == 1, 'Expected one donor for ' + name)
    return indices[0]


def recipes(book, rows):
    """Resolve one header and its contiguous ingredient block per weapon."""
    output = []
    for delta in read('recipe-deltas')[book]:
        key = 'crafted_object_template'
        start = unique_index(rows, key, delta['source'])
        source = rows[start]
        stop = start + 1 + delta['slots']
        require(int(source['entry_type']) == 0 and source['schematic_name'] == delta['schematic']
                and int(source['slots']) == delta['slots'] and stop <= len(rows), delta['source'])
        require(all(int(r['entry_type']) != 0 for r in rows[start + 1:stop]) and
                (stop == len(rows) or int(rows[stop]['entry_type']) == 0), 'Broken ingredient block')
        if book == 'weapon_appearance':
            require(source['crafting_script'] == STOCK, 'Review donor crafting script')
        changes = delta['set']
        require(changes.keys() <= source.keys(), 'Missing recipe fields')
        result = dict(source, **changes)
        for field in ('crafted_object_template', 'schematic_name', 'crafted_object_template_hash',
                      'crc_schematic_name'):
            if field in changes:
                require(not any(str(r[field]) == str(result[field]) for r in rows),
                        'Existing custom recipe or collision in ' + field)
        output.append(result)
        output.extend(rows[start + 1:stop])
    return output


def effects(rows):
    def donor(key):
        return rows[unique_index(rows, 'Weapon', key)]

    ar = donor('shared_rifle_e11.iff').copy()
    guardian = donor('shared_rifle_lightning_heavy_static.iff')
    nym = donor('shared_carbine_nym_slugthrower.iff')
    for field in ('Muzzle Appearance', 'Hue Muzzle Effect', 'Bolt Appearance', 'Hue Bolt',
                  'Hit Target Appearance', 'Hue Hit', 'Miss Target Appearance', 'Hue Miss',
                  'Ricochet Appearance', 'Hue Ricochet', 'Hit Effect Scale'):
        ar[field] = guardian[field]
    for field in ('Muzzle Sound', 'Muzzle Sound Pitch'):
        ar[field] = nym[field]
    sources = dict(deluxe=donor('shared_carbine_kun_massassi.iff'), ar15=ar,
                   gatlin=donor('shared_heavy_rocket_launcher_generic.iff'))
    result = []
    for suffix, row in sources.items():
        name = 'shared_old_flurry_' + suffix + '.iff'
        require(not any(r['Weapon'] == name for r in rows), 'Existing effect ' + name)
        result.append(dict(row, Weapon=name))
    return result


def read_tsv(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file, delimiter='\t')
        fields = reader.fieldnames
        require(fields and len(set(fields)) == len(fields), 'Empty or duplicate column')
        rows = list(reader)
    require(rows and all(None not in r and None not in r.values() for r in rows), 'Bad TSV row')
    return rows


def fragments(inputs=None):
    result = {k: read('rows/' + k) for k in DATA}
    result['templates'] = read('templates')
    result['strings'] = [dict(table=table, key=k, text=t) for table, labels
                         in read('strings').items() for k, t in labels.items()]
    if inputs is not None:
        for book in BOOKS:
            result[book] = recipes(book, read_tsv(inputs / (book + '.tsv')))
        fx = inputs / (FX + '.tsv')
        if fx.exists():
            result[FX] = effects(read_tsv(fx))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inputs', type=Path, help='Folder of decoded donor TSV files')
    parser.add_argument('--out', type=Path, help='New folder for fragments')
    args = parser.parse_args()
    check()
    tables = fragments(args.inputs)
    print('Validated 3 weapon definitions, 1 deed and 12 template links.')
    if args.out is not None:
        args.out.mkdir(exist_ok=False)
        for key, rows in tables.items():
            with (args.out / (key + '.tsv')).open('x', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
                writer.writeheader()
                writer.writerows(rows)
            print(key, len(rows))


if __name__ == '__main__':
    main()
