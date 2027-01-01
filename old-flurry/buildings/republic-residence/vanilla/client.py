"""Prepare a local client overlay. Never distribute the merged client registry."""
import argparse
from pathlib import Path
import re
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_build
from check_build import require


REGISTRY = 'misc/object_template_crc_string_table.iff'
SHARED = {obj['shared']: check_build.crc(obj['shared']) for obj in check_build.SPEC['objects']}


def entries(raw):
    """Return sorted (CRC, offset) pairs and the original string pool."""
    check_build.check_registry(raw, {})
    _, ids, offsets, pool = check_build.fields(
        raw, b'CSTB', b'0000', [b'DATA', b'CRCT', b'STRT', b'STNG'])
    pairs = [(i, p) for (i,), (p,) in zip(struct.iter_unpack('<I', ids), struct.iter_unpack('<I', offsets))]
    require(pairs and pool.endswith(b'\0'), 'provide the existing populated client registry')
    return pairs, pool


def chunk(tag, body):
    return struct.pack('>4sI', tag, len(body)) + body


def merge_registry(original):
    """Keep existing IDs and offsets intact, including unrelated client additions."""
    old, strings = entries(original)
    missing = dict(SHARED)
    assigned = set(SHARED.values())
    for value, pos in old:
        name = strings[pos:strings.index(b'\0', pos)].decode('latin1')
        normalized = name.lower().replace('\\', '/')
        if normalized in SHARED or value in assigned:
            require(name in missing and missing[name] == value,
                    f'client CRC collision or inconsistent registration at {value}')
            del missing[name]
    if not missing:
        return original

    pool = bytearray(strings)
    added = []
    for name, value in missing.items():
        added.append((value, len(pool)))
        pool.extend(name.encode('ascii') + b'\0')
    pairs = sorted(old + added)
    ids, offsets = zip(*pairs)
    fmt = f'<{len(pairs)}I'
    body = (chunk(b'DATA', struct.pack('<I', len(pairs))) +
            chunk(b'CRCT', struct.pack(fmt, *ids)) +
            chunk(b'STRT', struct.pack(fmt, *offsets)) +
            chunk(b'STNG', pool))
    merged = chunk(b'FORM', b'CSTB' + chunk(b'FORM', b'0000' + body))
    check_build.check_registry(merged, SHARED)
    actual, text = entries(merged)
    require(actual == pairs and text.startswith(strings), 'client registry readback mismatch')
    return merged


def assemble(stage_root, data, original, output):
    from stage import resources

    stage_root, data, original = (p.resolve(strict=True) for p in (stage_root, data, original))
    game = original.parent.parent if original.parent.name.lower() == 'misc' else original
    require(not output.exists() and not output.is_symlink(), 'output must be a new directory')
    output = output.resolve()
    for root in (stage_root, data, game):
        require(not output.is_relative_to(root), f'output must be outside {root}')

    check_build.verify(data)
    source = stage_root / 'resources'
    shared = data / 'sku.0/sys.shared/compiled/game'
    allowed = resources()
    require(len(allowed) == 269 and len(SHARED) == 18, 'unexpected residence file count')
    files = {}
    for name in [*allowed, *SHARED]:
        require(re.fullmatch(r'(?:[a-z0-9_]+/)+[a-z0-9_]+\.[a-z0-9]+', name)
                and name not in files and name != REGISTRY, f'invalid or conflicting path {name}')
        root = source if name in allowed else shared
        path = root / name
        require(path.resolve(strict=True) == path, f'unexpected link in {name}')
        raw = path.read_bytes()
        if name in allowed:
            require(raw == allowed[name], f'staged bytes changed for {name}')
        files[name] = raw
    files[REGISTRY] = merge_registry(original.read_bytes())

    # Finish all input checks before creating any output. Never replace an existing file.
    output.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as handle:
            handle.write(raw)
        require(target.read_bytes() == raw, f'failed readback of {name}')
    return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path, help='local staging folder containing resources/')
    parser.add_argument('data', type=Path, help='Ant data folder containing sku.0/')
    parser.add_argument('original_client_crc', type=Path, help='existing client ' + REGISTRY)
    parser.add_argument('output', type=Path, help='new folder outside the inputs')
    args = parser.parse_args()
    try:
        count = assemble(args.stage, args.data, args.original_client_crc, args.output)
    except (OSError, ValueError, struct.error) as exc:
        parser.error(str(exc))
    print(f'Verified {count} local client files. Keep the merged registry private.')


if __name__ == '__main__':
    main()
