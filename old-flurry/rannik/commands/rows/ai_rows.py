"""Append the seven experimental AI commands to a supplied SWG DTII command table.

No game data is distributed here. Run the same merge on each installation's
own client and server baseline. Server handlers and UI resources are separate.
"""
import struct


COMMANDS = ('aiInvite', 'aiFollow', 'aiGuard', 'aiHoldFire', 'aiStatus', 'aiDismiss', 'aiRecall')
HOOKS = {name: 'cmd' + name[0].upper() + name[1:] for name in COMMANDS}
SCRIPT = 'old_flurry.CrewTravel'


def _check(condition, message):
    if not condition:
        raise ValueError(message)


def crc(text):
    """Signed 32-bit SWG name hash used by the command table."""
    value = 0xffffffff
    for ch in text.lower().replace('\\', '/').encode('latin1'):
        value ^= ch << 24
        for _ in range(8):
            value = ((value << 1) ^ (0x04c11db7 if value & 0x80000000 else 0)) & 0xffffffff
    value ^= 0xffffffff
    return value if value < (1 << 31) else value - (1 << 32)


DISPLAY_GROUP = crc('ai')
_VALUES = dict(
    defaultPriority=0, failScriptHook='', cppHook='', failCppHook='', defaultTime=0.,
    characterAbility='', tempScript=SCRIPT, target=2, targetType=0, stringId='', visible=3,
    callOnTarget=0, commandGroup=0, disabled=0, maxRangeToTarget=0., godLevel=0,
    displayGroup=DISPLAY_GROUP, addToCombatQueue=0, validWeapon=1 << 29, invalidWeapon=0,
    cooldownGroup='defaultCooldownGroup', warmupTime=0., executeTime=0., cooldownTime=0.,
    cooldownGroup2='', cooldownTime2=0., toolbarOnly=0, fromServerOnly=0,
)
_ALLOWED = ('L:standing', 'L:walking', 'L:running', 'L:drivingVehicle', 'L:ridingCreature',
            'S:ridingMount', 'S:mountedCreature', 'S:combat', 'S:peace')
_BLOCKED = ('L:dead', 'L:incapacitated', 'S:feignDeath')


def _layout(data):
    _check(len(data) >= 52 and data[:4] == b'FORM' and data[8:16] == b'DTIIFORM'
           and data[20:24] == b'0001', 'Expected DTII version 0001')
    for offset in (4, 16):
        _check(struct.unpack_from('>I', data, offset)[0] == len(data) - offset - 4, 'Invalid form length')
    pos = 24
    parts = []
    for tag in (b'COLS', b'TYPE', b'ROWS'):
        _check(data[pos:pos+4] == tag and pos+8 <= len(data), 'Invalid DTII layout')
        size = struct.unpack_from('>I', data, pos+4)[0]
        pos += 8
        _check(size >= 4 and pos+size <= len(data), 'Invalid DTII chunk length')
        parts.append(data[pos:pos+size])
        pos += size
    _check(pos == len(data), 'Unexpected trailing data')
    cols, kinds, rows = parts
    count, = struct.unpack_from('<I', cols)
    names = cols[4:].decode('ascii').split('\0')
    types = kinds.decode('ascii').split('\0')
    _check(names.pop() == types.pop() == '' and len(names) == count == len(types) == len(set(names)),
           'Invalid column definitions')
    _check(all(t and t[0] in 'spefihbv' for t in types), 'Unknown field encoding')
    _check(set(_VALUES).union(('commandName', 'scriptHook'), _ALLOWED, _BLOCKED) <= set(names),
           'Missing command fields')
    _check(all(k in _VALUES or k in ('commandName', 'scriptHook') or
               (k.startswith(('L:', 'S:', 'R:')) and t.startswith('b'))
               for k,t in zip(names, types)), 'Review additional command fields')
    rowcount, = struct.unpack_from('<I', rows)
    _check(0 < rowcount <= (len(rows)-4)//count, 'Invalid row count')
    return names, types, rowcount, len(data)-len(rows)


def _read(data):
    names, types, count, offset = _layout(data)
    pos = offset + 4
    selected = []
    known = set()
    for _ in range(count):
        row = {}
        for key, kind in zip(names, types):
            if kind[0] in 'sp':
                end = data.index(b'\0', pos)
                value = data[pos:end].decode('latin1')
                pos = end + 1
            else:
                _check(pos+4 <= len(data), 'Truncated field')
                value, = struct.unpack_from('<f' if kind[0]=='f' else '<i', data, pos)
                pos += 4
            row[key] = value
        name = row['commandName']
        _check(isinstance(name, str), 'Expected text command name')
        known.add(crc(name.strip()))
        if name.strip().lower() == 'tellpet':
            selected.append(row)
    _check(pos == len(data), 'Row count does not match data')
    _check(len(selected) == 1, 'Need one tellpet row for locomotion and state permissions')
    template = selected[0]
    _check(all(template[k] == 1 for k in _ALLOWED) and all(template[k] == 0 for k in _BLOCKED),
           'Review local movement permissions')
    _check(not known.intersection(map(crc, COMMANDS)), 'AI command name or hash already present')
    permissions = {k: v for k, v in template.items() if k.startswith(('L:', 'S:', 'R:'))}
    _check(set(permissions.values()) <= {0, 1}, 'Invalid movement permissions')
    return names, types, count, offset, permissions


def _append(original):
    names, types, count, offset, permissions = _read(original)
    out = bytearray(original)
    for command in COMMANDS:
        row = dict(_VALUES, **permissions, commandName=command, scriptHook=HOOKS[command])
        for name, kind in zip(names, types):
            value = row[name]
            if kind[0] in 'sp':
                _check(isinstance(value, str), 'Unexpected string column')
                out.extend(value.encode('ascii') + b'\0')
            else:
                _check(isinstance(value, float if kind[0]=='f' else int), 'Unexpected numeric column')
                out.extend(struct.pack('<f' if kind[0]=='f' else '<i', value))
    for location in (4, 16, offset-4):
        struct.pack_into('>I', out, location, len(out)-location-4)
    struct.pack_into('<I', out, offset, count+len(COMMANDS))
    return bytes(out)


def verify(original, candidate):
    """Reject any edited old cell, missing command, altered hook or extra byte."""
    _check(candidate == _append(original), 'Mismatch in command rows or preserved data')
    return True


def patch(raw):
    """Return a new table. Applying this to an already merged table raises ValueError."""
    return _append(raw)


if __name__ == '__main__':
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('original', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    original = args.original.read_bytes()
    candidate = patch(original)
    verify(original, candidate)
    with args.output.open('xb') as f:
        f.write(candidate)
    verify(original, args.output.read_bytes())
    print('Added', len(COMMANDS), 'commands. Existing rows preserved.')
