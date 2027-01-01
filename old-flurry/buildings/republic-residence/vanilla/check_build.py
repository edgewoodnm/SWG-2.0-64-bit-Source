"""Read back the residence templates, housing tables and both Ant CRC outputs."""
import argparse
import json
from pathlib import Path
import struct


SPEC = json.loads((Path(__file__).resolve().parents[1] / 'bindings.json').read_bytes())
REGISTRY = 'built/game/misc/object_template_crc_string_table.iff'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def chunks(data):
    """SWG IFF has big-endian chunk lengths and no alignment padding."""
    pos = 0
    while pos < len(data):
        tag, size = struct.unpack_from('>4sI', data, pos)
        pos += 8
        require(size <= len(data) - pos, f'truncated {tag!r} chunk')
        yield tag, data[pos:pos + size]
        pos += size


def form(data, kind):
    (tag, body), = chunks(data)
    require(tag == b'FORM' and body[:4] == kind, f'expected {kind!r} form')
    return body[4:]


def fields(data, kind, version, tags):
    items = list(chunks(form(form(data, kind), version)))
    require([key for key, _ in items] == tags, f'unexpected {kind!r} fields')
    return [value for _, value in items]


def params(data):
    for tag, value in chunks(data):
        if tag == b'FORM' and value[:4] != b'DERV':
            yield from params(value[4:])
        elif tag == b'XXXX':
            key, _, payload = value.partition(b'\0')
            yield key.decode('ascii'), payload


def check_template(data, kind, references, builds=None):
    values = list(params(form(data, kind)))
    for key, expected in references.items():
        actual = [value for name, value in values if name == key]
        require(actual == [b'\1' + expected.encode('ascii') + b'\0'],
                f'expected exactly one {key} pointing to {expected}')
    if builds:
        targets = [value for name, value in values if name == 'objvars']
        key = b'player_structure.deed.template\0'
        require(len(targets) == 1 and targets[0].count(key) == 1
                and key + b'\3\1' + builds.encode('ascii') + b'\0' in targets[0],
                'deed does not build the residence')


def crc(path):
    """Unsigned SWG path CRC, stored in unsigned sort order in CSTB."""
    value = 0xffffffff
    for byte in path.encode('ascii'):
        value ^= byte << 24
        for _ in range(8):
            feedback = 0x04c11db7 if value & 0x80000000 else 0
            value = ((value << 1) & 0xffffffff) ^ feedback
    return value ^ 0xffffffff


def check_registry(data, expected):
    count, ids, offsets, pool = fields(data, b'CSTB', b'0000', [b'DATA', b'CRCT', b'STRT', b'STNG'])
    n, = struct.unpack('<I', count)
    require(len(ids) == len(offsets) == 4 * n, 'invalid registry array lengths')
    previous = -1
    missing = set(expected)
    for (value,), (pos,) in zip(struct.iter_unpack('<I', ids), struct.iter_unpack('<I', offsets)):
        require(value > previous, f'CRC collision or unsorted entry at {value}')
        previous = value
        require(pos < len(pool) and (not pos or pool[pos - 1] == 0), 'invalid string offset')
        path = pool[pos:pool.index(b'\0', pos)].decode('latin1')
        normalized = path.lower().replace('\\', '/')
        if normalized in expected:
            require(path == normalized and path in missing and value == expected[path],
                    f'bad CRC, path or duplicate for {normalized}')
            missing.remove(path)
    if missing:
        raise ValueError('missing CRC entry for ' + min(missing))


def rows(data):
    """Decode the string and 32-bit fields in the three structure tables."""
    cols, types, raw = fields(data, b'DTII', b'0001', [b'COLS', b'TYPE', b'ROWS'])
    width, = struct.unpack_from('<I', cols)
    names = cols[4:].decode('ascii').split('\0')
    kinds = types.decode('ascii').split('\0')
    require(names[-1] == kinds[-1] == '' and len(names) == len(kinds) == width + 1
            and len(set(names)) == width + 1 and width > 0, 'invalid structure table header')
    count, = struct.unpack_from('<I', raw)
    pos = 4
    for _ in range(count):
        row = {}
        for name, kind in zip(names[:-1], kinds[:-1]):
            if kind.startswith(('s', 'p')):
                end = raw.index(b'\0', pos)
                row[name] = raw[pos:end].decode('latin1')
                pos = end + 1
            else:
                require(kind.startswith(('f', 'i', 'I', 'b')), f'unsupported column {name}')
                row[name], = struct.unpack_from('<f' if kind.startswith('f') else '<i', raw, pos)
                pos += 4
        yield row
    require(pos == len(raw), 'incorrect structure table row count')


def check_table(data, name):
    house = SPEC['objects'][0]['object']
    records = list(rows(data))
    if name == 'player_structure':
        matches = [i for i, r in enumerate(records) if r['STRUCTURE'] == house]
        require(len(matches) == 1 and matches[0] + 1 < len(records), 'expected house and terminal')
        terminal = records[matches[0] + 1]
        require(not terminal['STRUCTURE'] and terminal['OBJECT'] == SPEC['terminal']['template']
                and terminal['CELL'] == SPEC['terminal']['room'], 'wrong or missing terminal')
    elif name == 'player_structure_sign':
        signs = [r['DEFAULT_SIGN'] for r in records if r['STRUCTURE_APPEARANCE'] == house]
        require(signs == [SPEC['sign']['template']], 'expected one residence sign')
    else:
        cells = [r['cell'] for r in records if r['template'] == house]
        require(sorted(cells) == sorted(SPEC['rooms'][1:]), 'expected each of the five interior cells once')


def inspect(path, check, *args):
    try:
        check(path.read_bytes(), *args)
    except (ValueError, KeyError, struct.error) as exc:
        raise ValueError(f'{path}: {exc}') from exc


def verify(data):
    root = data / 'sku.0'
    server = root / 'sys.server/compiled/game'
    shared = root / 'sys.shared/compiled/game'
    objects = SPEC['objects']
    client_ids = {obj['shared']: crc(obj['shared']) for obj in objects}
    all_ids = client_ids | {obj['object']: crc(obj['object']) for obj in objects}
    require(len(objects) == len(client_ids) == 18 and len(set(all_ids.values())) == 36,
            'expected 18 distinct pairs without CRC collisions')
    for obj in objects:
        house = obj['parent'] == 'player_building'
        inspect(server / obj['object'], check_template, b'BUIO' if house else b'TANO',
                {'sharedTemplate': obj['shared']}, obj.get('builds'))
        refs = {'appearanceFilename': obj.get('appearance', 'appearance/eqp_tool_datapad.apt')}
        for attr, field in [('portal', 'portalLayoutFilename'), ('footprint', 'structureFootprintFileName'),
                            ('clientData', 'clientDataFile')]:
            if attr in obj:
                refs[field] = obj[attr]
        inspect(shared / obj['shared'], check_template, b'SBOT' if house else b'STOT', refs)
    for side, expected in [('sys.client', client_ids), ('sys.server', all_ids)]:
        inspect(root / side / REGISTRY, check_registry, expected)
    for name in ('player_structure', 'player_structure_sign', 'cell_height'):
        inspect(server / 'datatables/structure' / (name + '.iff'), check_table, name)
    return all_ids


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('data', type=Path, help='Ant data directory containing sku.0')
    parser.add_argument('--tsv', action='store_true', help='print signed CRC and path only, no header')
    args = parser.parse_args()
    try:
        result = verify(args.data)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.tsv:
        for path, value in sorted(result.items()):
            signed = value if value < 0x80000000 else value - 0x100000000
            print(f'{signed}\t{path}')
    else:
        print('PASS 36 templates, 18 client and 36 server registrations, 3 housing tables')


if __name__ == '__main__':
    main()
