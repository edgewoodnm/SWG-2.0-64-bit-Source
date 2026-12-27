"""Check the portable vehicle sources and optionally write new TSV fragments."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SEATS = dict(imperial_tanker=8, m68_landspeeder=2, doc_1985=2,
             vanguard_rebel=1, vanguard_imperial=1)


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def check_geometry(folder, levels):
    materials = {s[7:] for s in (folder / 'colors.mtl').read_text('ascii').splitlines()
                 if s.startswith('newmtl ')}
    require(len(levels) == 3, folder)
    for index, expected in enumerate(levels):
        mesh = folder / f'lod{index}.obj'
        counts = dict(v=0, vt=0, vn=0, f=0)
        for line in mesh.read_text('ascii').splitlines():
            kind, _, val = line.partition(' ')
            if kind in counts:
                counts[kind] += 1
            if kind == 'usemtl':
                require(val in materials, mesh)
            if kind == 'f':
                require(len(val.split()) == 3, mesh)
                for vertex in val.split():
                    pos, uv, normal = map(int, vertex.split('/'))
                    require(1 <= pos == uv == normal <= counts['v'], mesh)
        require(counts['v'] == counts['vn'] == counts['vt'] == expected['vertices'], mesh)
        require(counts['f'] == expected['triangles'] > 0, mesh)


def read_pack():
    files = {p.relative_to(ROOT).as_posix(): p
             for folder in ('models', 'dsrc', 'vehicles')
             for p in (ROOT / folder).rglob('*') if p.is_file()}
    sums = {}
    for line in (ROOT / 'SHA256SUMS').read_text('ascii').splitlines():
        digest, key = line.split('  ', 1)
        sums[key] = digest
    require(files.keys() == sums.keys(), 'Source inventory changed')
    for name, path in files.items():
        data = path.read_bytes().replace(b'\r\n', b'\n')
        require(hashlib.sha256(data).hexdigest() == sums[name], name)
    result = {'labels': [['table', 'key', 'text']], 'templates': [['template']]}
    for name, count in SEATS.items():
        info = json.loads((ROOT / 'vehicles' / f'{name}.json').read_text('utf8'))
        check_geometry(ROOT / 'models' / name, info['lods'])
        required = {'player'} | {f'passenger_{i}' for i in range(1, count)}
        require(required <= set(info['hardpoints']), name)
        require(len(set(info['templates'])) == 8, name)
        for path in info['templates']:
            source = files[path].read_text('utf8')
            key = path.split('/game/')[1].removesuffix('.tpf') + '.iff'
            result['templates'].append([key])
            if key.endswith('/' + name + '_deed.iff'):
                require(f'"vehicle_attribs.object_ref" = "{name}"' in source, path)
                require('"systems.vehicle_system.vehicle_deed"' in source, path)
        for key, value in info['labels'].items():
            result['labels'].append([*key.split(':'), value])
        tables = info['tables']
        for key, table in tables.items():
            cols = table['columns']
            records = result.setdefault(key, [cols])
            require(records[0] == cols, key)
            for row in table['rows']:
                require(len(row) == len(cols), key)
                records.append(row)
        sat, lookup = tables['logical_saddle_name_map']['rows'][0]
        saddle, cap, apt, _ = tables['saddle_appearance_map']['rows'][0]
        require(cap == count and saddle == lookup, name)
        require(tables['valid_scale_range']['rows'][0][0] == sat, name)
        poses = tables['rider_pose_map']['rows']
        require(sorted((r[0], r[1]) for r in poses) ==
                [(apt, n + 1) for n in range(count)], name)
        ref, _, mobile, *_ = tables['vehicle_template']['rows'][0]
        stats = tables['vehicle_stats']
        row = dict(zip(stats['columns'], stats['rows'][0]))
        require(ref == name and mobile == row['vehicle'] and row['speed'] == 35, name)
    for key, records in result.items():
        size = 2 if key in ('labels', 'rider_pose_map', 'valid_scale_range') else 1
        require(len({tuple(r[:size]) for r in records[1:]}) == len(records) - 1, key)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rows', type=Path, help='A new folder for source fragments')
    args = parser.parse_args()
    tables = read_pack()
    if args.rows:
        args.rows.mkdir(exist_ok=False)
        for key, records in tables.items():
            with (args.rows / (key + '.tsv')).open('x', encoding='utf8', newline='') as f:
                csv.writer(f, delimiter='\t', lineterminator='\n').writerows(records)
    print('Checked 5 vehicles, 15 mesh levels, 40 templates and 14 seats.')


if __name__ == '__main__':
    main()
