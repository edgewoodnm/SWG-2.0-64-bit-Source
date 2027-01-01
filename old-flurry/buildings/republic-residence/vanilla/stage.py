"""Build a local vanilla dsrc overlay and matching native resources without editing the input."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from materials import shader
from storage import patch_storage
from test_templates import check_stock, tree

SPEC = json.loads((HERE.parent / 'bindings.json').read_bytes())
HOUSE = SPEC['objects'][0]['object']
SERVER = tree('server')
LARGE = 'object/building/player/player_house_generic_large_style_01.iff'
TABLES = {
    'player_structure': 'STRUCTURE TEMP_STRUCTURE FOOTPRINT_TEMPLATE NO_LOT_REQUIREMENT LOT_REDUCTION EJECT_RANGE CIVIC CITY_RANK CITY_COST SHUTTLEPORT CLONE_FACILITY GARAGE CAN_RECLAIM MAINT_RATE DECAY_RATE CONDITION REDEED_COST HAS_SIGN POWER_RATE SKILLMOD SKILLMODVALUE SKILLMOD_MESSAGE VERSION OBJECT X Y Z CELL HEADING COMMENTS',
    'player_structure_sign': 'STRUCTURE_APPEARANCE DEFAULT_SIGN X Y Z HEADING ALT_X ALT_Y ALT_Z ALT_HEADING COMMENTS',
    'cell_height': 'template cell max_height min_height',
}
TYPES = {
    'player_structure': 's s s i I f[0] I I I I I I b[1] i i i i[0] I[0] f[0] s i s i s f f f s f c',
    'player_structure_sign': 's s[object/tangible/sign/player/house_address.iff] f[0] f[0] f[0] f[0] f[0] f[0] f[0] f[0] c',
    'cell_height': 's s f f',
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def merge_table(table, raw):
    """Preserve all existing rows, comments, byte encoding and line endings."""
    lines = raw.decode('latin1').splitlines()
    cols = TABLES[table].split()
    require(len(lines) >= 2 and lines[0].removeprefix('\xef\xbb\xbf').split('\t') == cols
            and lines[1].split('\t') == TYPES[table].split(), f'Check {table} columns and types')
    rows = [line.split('\t') for line in lines[2:]]
    if table == 'player_structure':
        # Keep local prices, construction model and maintenance policy of the stock large home.
        stock = [row for row in rows if row[0] == LARGE]
        require(len(stock) == 1 and len(stock[0]) == len(cols), 'Need one generic large home row')
        src = dict(zip(cols, stock[0]))
        require(src['TEMP_STRUCTURE'].startswith('object/building/player/construction/')
                and not any(src[n] for n in ('FOOTPRINT_TEMPLATE','SKILLMOD','OBJECT'))
                and all(src[n] in ('', '0') for n in ('CIVIC','NO_LOT_REQUIREMENT','CITY_RANK')),
                'Incompatible large home placement rules')
        terminal = SPEC['terminal']
        x, y, z = terminal['at']
        additions = [
            dict(src, STRUCTURE=HOUSE, LOT_REDUCTION=SPEC['footprint']['lotReduction'],
                 CAN_RECLAIM=1, HAS_SIGN=1, COMMENTS=''),
            dict(OBJECT=terminal['template'], X=x, Y=y, Z=z, CELL=terminal['room'],
                 HEADING=terminal['heading']),
        ]
    elif table == 'player_structure_sign':
        sign = SPEC['sign']
        x, y, z = sign['at']
        additions = [dict(STRUCTURE_APPEARANCE=HOUSE, DEFAULT_SIGN=sign['template'],
                          X=x, Y=y, Z=z, HEADING=0, ALT_X=-5.7, ALT_Y=0, ALT_Z=-9, ALT_HEADING=180)]
    else:
        additions = [dict(template=HOUSE, cell=room, max_height=4.23, min_height=0.52)
                     for room in SPEC['rooms'][1:]]
    expected = [[str(row.get(c, '')) for c in cols] for row in additions]
    indices = [i for i, row in enumerate(rows) if row[0].strip().lower().replace('\\', '/') == HOUSE]
    if indices:
        start = indices[0]
        end = start + len(expected)
        keys = [start+i for i, row in enumerate(expected) if row[0]]
        require(indices == keys and rows[start:end] == expected, f'Conflicting rows in {table}')
        if table == 'player_structure':
            for row in rows[end:]:
                if row[0]:
                    break
                require(not any(row), 'Unexpected object attached to the residence')
        return raw
    newline = b'\r\n' if b'\r\n' in raw else b'\n'
    sep = b'' if raw.endswith(b'\n') else newline
    return raw + sep + b''.join(('\t'.join(r)).encode('ascii') + newline for r in expected)


def overlay(dsrc):
    check_stock(dsrc)
    server = dsrc / SERVER
    files = {}
    for obj in SPEC['objects']:
        for side, key in [('server', 'object'), ('shared', 'shared')]:
            rel = tree(side) / Path(obj[key]).with_suffix('.tpf')
            files[rel] = (HERE / 'dsrc' / rel).read_bytes()
    require(len(files) == 36, 'Need all 18 template pairs')
    script = 'of_republic_residence_capacity.java'
    files[SERVER / 'script/structure' / script] = (HERE.parent / script).read_bytes()
    for path, data in files.items():
        target = dsrc / path
        if target.exists():
            require(target.read_bytes() == data, f'Conflicting custom file {path}')
    for name in TABLES:
        path = SERVER / 'datatables/structure' / (name + '.tab')
        files[path] = merge_table(name, (dsrc / path).read_bytes())
    for path, data in patch_storage(server).items():
        files[SERVER / path] = data
    return files


def strings():
    labels = {}
    for i, obj in enumerate(SPEC['objects']):
        key = 'house' if i == 0 else 'deed' if i == 1 else f'f{i-1:02d}'
        labels[key] = obj['name']
        labels[key + '_d'] = {
            'house': 'A five-lot private home with a central salon, HoloNet room, workshop, bedroom and bath.',
            'deed': 'Place an unfurnished five-lot home with room for 8,000 items. Furnishings are separate.',
            'f01': 'A freestanding table with a miniature skyline projection.',
        }.get(key, "Decorative furniture from the Republic Officer's Residence.")
    require(len(labels) == 36, 'Wrong number of localized strings')
    result = bytearray(struct.pack('<IBII', 0xabcd, 1, len(labels)+1, len(labels)))
    for i, text in enumerate(labels.values(), 1):
        data = text.encode('utf-16-le')
        result.extend(struct.pack('<III', i, 0xffffffff, len(data)//2) + data)
    for i, key in enumerate(labels, 1):
        result.extend(struct.pack('<II', i, len(key)) + key.encode('ascii'))
    return bytes(result)


def footprint():
    def chunk(tag, data):
        return tag + struct.pack('>I', len(data)) + data
    fp = SPEC['footprint']
    w, h, unit = fp['width'], fp['length'], fp['cell']
    require((w,h,unit) == (5,5,8) and w*h//4-fp['lotReduction'] == SPEC['lots'] == 5,
            'Unexpected lot calculation')
    info = chunk(b'INFO', struct.pack('<4i2f', w, h, w//2, h//2, unit, unit))
    pattern = chunk(b'PRNT', (b'F'*w + b'\0')*h)
    return chunk(b'FORM', b'FOOT' + chunk(b'FORM', b'0000' + info + pattern))


def resources():
    manifest = json.loads((HERE / 'art.json').read_bytes())
    art = {}
    for name, expected in manifest['sha256'].items():
        require(re.fullmatch(r'(?:appearance/(?:mesh/|collision/|lod/)?|clientdata/|texture/)of_republic_[a-z0-9_]+\.(?:msh|flr|pob|lod|apt|dds|cdf)', name),
                f'Unexpected asset name {name}')
        data = (HERE / 'art' / name).read_bytes()
        require(hashlib.sha256(data).hexdigest() == expected, f'Corrupt asset {name}')
        art[name] = data
    require(len(art) == 201, 'Incomplete art manifest')
    for name in list(art):
        if name.startswith('texture/of_republic_decor_'):
            key = Path(name).stem.removeprefix('of_republic_decor_')
            art['shader/' + Path(name).stem + '.sht'] = shader(name, key in manifest['glow'])
    for i in range(4):
        for kind in ('light', 'surface'):
            art[f'shader/of_republic_residence_{kind}_l{i}.sht'] = shader(
                f'texture/of_republic_residence_l{i}.dds', kind == 'light')
    art['string/en/of_republic.stf'] = strings()
    art[SPEC['objects'][0]['footprint']] = footprint()
    require(len(art) == 269, 'Incomplete native output')
    return art


def stage(dsrc, out):
    dsrc, out = dsrc.resolve(), out.resolve()
    require(not out.exists() and not any(out.is_relative_to(r) for r in (dsrc, HERE.parent)),
            'Choose a new output directory outside dsrc and the residence module')
    source, assets = overlay(dsrc), resources()
    out.mkdir(parents=True)
    for folder, mapping in [('dsrc', source), ('resources', assets)]:
        for key, data in mapping.items():
            target = out / folder / key
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as dest:
                dest.write(data)
    print(f'Staged {len(source)} source files and {len(assets)} shared resources. Compile in a disposable checkout.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dsrc', type=Path, help='stock dsrc containing sku.0 and build.xml')
    parser.add_argument('output', type=Path, help='new, local-only output directory')
    args = parser.parse_args()
    try:
        stage(args.dsrc, args.output)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
