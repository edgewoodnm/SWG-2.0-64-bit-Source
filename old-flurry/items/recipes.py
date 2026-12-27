"""Build optional gear fragments from locally supplied tables and TPFs."""
import argparse
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
SLOTS = ('helmet', 'chest_plate', 'leggings', 'bicep_l', 'bicep_r', 'bracer_l', 'bracer_r',
         'gloves', 'boots')
ARMOR = 'armor_old_flurry_composite_'
PREFIX = 'object/tangible/wearables/armor/'
PIECES = ('ring', 'band', 'necklace', 'bracelet_r', 'bracelet_l')
COLUMNS = ('ring', 'band', 'necklace', 'right_bracelet', 'left_bracelet')
PATTERN = re.compile(r'item_old_flurry_(' + '|'.join(PIECES) + r')_set_(.+)_01_01')
SET_ID = re.compile(r'(?<![\w.])int:item\.set\.set_id=(\d+)\b')
LABELS = {
    'bh_dps': 'Enforcer Set', 'bh_utility_a': 'Flawless Set', 'bh_utility_b': 'Dire Fate Set',
    'commando_dps': 'Grenadier Set', 'commando_utility_a': 'Frontman Set',
    'commando_utility_b': 'Juggernaut Set', 'ent': 'Tragedy Set', 'hero': 'Heroism Set',
    'jedi_dps': 'Lightsaber Duelist Set', 'jedi_utility_a': 'Dark Fury Set',
    'jedi_utility_b': 'Guardian Set', 'medic_dps': 'Striker Set',
    'medic_utility_a': 'First Responder Set', 'medic_utility_b': "Blackbar's Doom Set",
    'officer_dps': 'Dead Eye Set', 'officer_utility_a': 'Hellstorm Set',
    'officer_utility_b': 'General Set', 'smuggler_dps': 'Scoundrel Set',
    'smuggler_utility_a': 'Rogue Set', 'smuggler_utility_b': 'Gambler Set',
    'spy_dps': 'Assassin Set', 'spy_utility_a': 'The Ghost Set',
    'spy_utility_b': 'The Razor Cat Set', 'trader': 'Tinkerer Set',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def package():
    rows = json.loads((ROOT / 'master_item.json').read_text(encoding='utf-8'))
    ids = {r['name']: r for r in rows}
    require(len(ids) == len(rows), 'Duplicate master names')
    groups = {}
    for name in ids:
        match = PATTERN.fullmatch(name)
        if match:
            piece, key = match.groups()
            groups.setdefault(key, {})[piece] = name
    require(set(groups) == set(LABELS), 'Review jewelry set names')
    for key, pieces in groups.items():
        require(set(pieces) == set(PIECES), 'Incomplete set ' + key)
    for slot in SLOTS:
        name = ARMOR + slot
        require(ids[name]['template_name'] == PREFIX + 'old_flurry/' + name + '.iff'
                and ids[name]['required_level'] == 90, name)
    for template in ('old_flurry_composite_armor_case', 'old_flurry_jewelry_box'):
        require(ids['item_' + template]['scripts'] == 'item.' + template, template)
    return groups


def read_tsv(path):
    with path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file, delimiter='\t')
        names = reader.fieldnames
        require(names and all(names) and len(set(names)) == len(names), 'Bad header ' + path.name)
        rows = list(reader)
    require(rows and all(None not in row and None not in row.values() for row in rows),
            'Missing or malformed rows in ' + path.name)
    return rows


def jewelry(groups, stats, bonuses):
    require(stats and {'name', 'objvars'} <= stats[0].keys(), 'Missing item_stats fields')
    require(bonuses and len(bonuses[0]) == 3, 'Expect set ID, count and effect')
    sid, count, effect = bonuses[0]
    new_names = {item for group in groups.values() for item in group.values()}
    wanted = {n.replace('item_old_flurry_', 'item_', 1) for n in new_names}
    reserved = set(range(160001, 160025))
    donors = {}
    for r in stats:
        name = r['name']
        require(name not in new_names, 'Target already exists ' + name)
        require(not reserved.intersection(map(int, SET_ID.findall(r['objvars']))),
                'Existing item uses an Old Flurry set ID')
        if name in wanted:
            require(name not in donors, 'Duplicate item ' + name)
            donors[name] = r
    require(set(donors) == wanted, 'Missing donor items ' + str(sorted(wanted - donors.keys())))
    tiers = {}
    for r in bonuses:
        key = int(r[sid])
        require(key not in reserved, 'Set ID collision ' + str(key))
        tiers.setdefault(key, []).append(r)
    output, effects, choices = [], [], []
    for index, key in enumerate(sorted(groups), 160001):
        original = set()
        choice = {'label': LABELS[key]}
        for piece, column in zip(PIECES, COLUMNS):
            name = groups[key][piece]
            donor = donors[name.replace('item_old_flurry_', 'item_', 1)]
            matches = SET_ID.findall(donor['objvars'])
            require(len(matches) == 1, 'Missing or ambiguous set ID ' + name)
            original.add(int(matches[0]))
            objvars = SET_ID.sub('int:item.set.set_id=' + str(index), donor['objvars'])
            output.append(dict(donor, name=name, objvars=objvars))
            choice[column] = name
        require(len(original) == 1, 'Conflicting set IDs in ' + key)
        group = tiers.get(original.pop(), [])
        require(group and int(group[-1][count]) == 5 and
                all(1 <= int(row[count]) <= 5 and str(row[effect]).strip() for row in group),
                'Review bonus tiers for ' + key)
        effects.extend({**r, sid: str(index)} for r in group)
        choices.append(choice)
    return {'item_stats': output, 'item_sets': effects, 'old_flurry_jewelry_box': choices}


def armor_stats():
    return [dict(name=ARMOR + slot, armor_level=2, armor_category=2, condition_multiplier=1.0,
                 protection=1.0, sockets=0, hit_points=45000, skill_mods='', attribute_bonus='',
                 objvars='', reactive_effect='', color='', buff_name='', required_level_for_effect=0,
                 client_effect='') for slot in SLOTS]


def appearance(text, stock):
    if stock:
        return text
    return (text.replace('appearance/armor_composite_s01_', 'appearance/old_flurry_composite_')
            .replace('appearance/armor_composite_helmet_f.sat',
                     'appearance/old_flurry_composite_helmet_f.sat'))


def mappings(rows, stock):
    key = 'Object Template Name'
    result = []
    for slot in SLOTS:
        target = 'shared_' + ARMOR + slot
        donors = [r for r in rows if r[key] == 'shared_armor_composite_' + slot]
        require(len(donors) == 1 and all(r[key] != target for r in rows),
                'Missing donor or duplicate appearance for ' + slot)
        result.append({k: target if k == key else appearance(v, stock)
                       for k, v in donors[0].items()})
    return result


def customize(text, slot, shared, stock=False):
    require(slot in SLOTS, slot)
    name = ARMOR + slot
    if not shared:
        before = PREFIX + 'composite/shared_armor_composite_' + slot + '.iff'
        require(text.count('"' + before + '"') == 1, 'Review sharedTemplate for ' + slot)
        return text.replace(before, PREFIX + 'old_flurry/shared_' + name + '.iff')
    for field, table in [('objectName', 'static_item_n'), ('detailedDescription', 'static_item_d')]:
        pattern = r'(?m)^([ \t]*' + field + r'[ \t]*=[ \t]*)"[^"\r\n]*"[ \t]+"[^"\r\n]*"'
        text, n = re.subn(pattern, lambda m: m[1] + f'"{table}" "{name}"', text)
        require(n == 1, 'Review ' + field + ' for ' + slot)
    require(appearance(text, False) != text, 'Review appearance on ' + slot)
    return appearance(text, stock)


def armor_templates(folder, stock):
    result = {}
    for slot in SLOTS:
        for stem in ('', 'shared_'):
            source = folder / (stem + 'armor_composite_' + slot + '.tpf')
            target = PREFIX + 'old_flurry/' + stem + ARMOR + slot + '.tpf'
            result[target] = customize(source.read_text(encoding='utf-8-sig'), slot, bool(stem), stock)
    return result


def write(folder, tables, templates):
    folder.mkdir(exist_ok=False)
    for key, rows in tables.items():
        with (folder / (key + '.tsv')).open('x', encoding='utf-8', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter='\t', lineterminator='\n')
            writer.writeheader()
            writer.writerows(rows)
    for key, source in templates.items():
        path = folder / key
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x', encoding='utf-8', newline='\n') as file:
            file.write(source)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jewelry', type=Path, help='Folder with item_stats.tsv and item_sets.tsv')
    parser.add_argument('--armor', type=Path, help='Folder containing the 18 local composite TPFs')
    parser.add_argument('--stock-appearance', action='store_true', help='Keep original armor art paths')
    parser.add_argument('--out', type=Path, help='New output directory, omit to validate only')
    args = parser.parse_args()
    if args.stock_appearance and not args.armor:
        parser.error('--stock-appearance requires --armor')
    if args.out and not (args.armor or args.jewelry):
        parser.error('Select at least one module before writing')
    groups = package()
    print('Checked 24 jewelry sets, 9 armor definitions and 2 containers.')
    data, templates = {}, {}
    if args.jewelry:
        data.update(jewelry(groups, read_tsv(args.jewelry / 'item_stats.tsv'),
                            read_tsv(args.jewelry / 'item_sets.tsv')))
    if args.armor:
        templates = armor_templates(args.armor, args.stock_appearance)
        data['armor_stats'] = armor_stats()
        mapping = args.armor / 'appearance_table.tsv'
        if mapping.is_file():
            data['appearance_table'] = mappings(read_tsv(mapping), args.stock_appearance)
    if data:
        data['no_trade_shared'] = [{'Object Template': r['name']}
                                   for key in ('item_stats', 'armor_stats') for r in data.get(key, [])]
        print({key: len(rows) for key, rows in data.items()}, 'Templates', len(templates))
    if args.out:
        write(args.out, data, templates)


if __name__ == '__main__':
    main()
