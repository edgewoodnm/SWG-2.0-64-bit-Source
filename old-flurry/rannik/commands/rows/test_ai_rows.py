"""Synthetic DTII fixtures for the standalone command merger."""
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ai_rows


def chunk(tag, body):
    return tag + struct.pack('>I', len(body)) + body


def synthetic(extra=None):
    # Reorder the columns deliberately. No row in this test comes from game files.
    seed = dict.fromkeys(ai_rows._ALLOWED, 1)
    seed.update(dict.fromkeys(ai_rows._BLOCKED, 0))
    seed.update({'S:testState': 0, 'L:testMovement': 1, 'R:testRequired': 0})
    seed.update({k: type(v)() for k,v in ai_rows._VALUES.items()})
    seed.update(commandName='tellpet', scriptHook='cmdExample', tempScript='demo.temporary',
                characterAbility='doNotCopy', defaultTime=12., godLevel=9, disabled=1)
    seed.update(extra or {})
    names = sorted(seed, reverse=True)
    def kind(k):
        if k.startswith(('S:', 'L:', 'R:')):
            return 'b'
        return {str:'s', int:'i', float:'f'}[type(seed[k])]
    def encode(value):
        if isinstance(value, str):
            return value.encode('ascii') + b'\0'
        return struct.pack('<i' if isinstance(value,int) else '<f', value)
    cols = struct.pack('<I',len(names)) + b''.join(encode(k) for k in names)
    types = b''.join(encode(kind(k)) for k in names)
    body = b''.join(encode(seed[k]) for k in names)
    rows = struct.pack('<I',1) + body
    children = chunk(b'COLS',cols) + chunk(b'TYPE',types) + chunk(b'ROWS',rows)
    raw = chunk(b'FORM', b'DTII'+chunk(b'FORM',b'0001'+children))
    return raw, names, [kind(k) for k in names]


def appended(raw, names, types, pos):
    rows = []
    while pos < len(raw):
        row = {}
        for k,t in zip(names,types):
            if t == 's':
                end = raw.index(b'\0',pos)
                row[k] = raw[pos:end].decode('ascii')
                pos = end + 1
            else:
                row[k], = struct.unpack_from('<f' if t == 'f' else '<i',raw,pos)
                pos += 4
        rows.append(row)
    return rows


class Commands(unittest.TestCase):
    def test_fields_and_preservation(self):
        raw, names, types = synthetic()
        out = ai_rows.patch(raw)
        self.assertTrue(ai_rows.verify(raw,out))
        marker = raw.index(b'ROWS')
        self.assertEqual(struct.unpack_from('<I',out,marker+8)[0],8)
        for offset in (4,16,marker+4):
            self.assertEqual(struct.unpack_from('>I',out,offset)[0],len(out)-offset-4)
        self.assertEqual(out[marker+12:len(raw)],raw[marker+12:])
        self.assertEqual(out[20:marker+4],raw[20:marker+4])
        rows = appended(out,names,types,len(raw))
        self.assertEqual([row['commandName'] for row in rows],
                         ['aiInvite','aiFollow','aiGuard','aiHoldFire','aiStatus','aiDismiss','aiRecall'])
        self.assertEqual(rows[-1]['scriptHook'],'cmdAiRecall')
        for row in rows:
            self.assertEqual(row['scriptHook'],'cmdAi'+row['commandName'][2:])
            self.assertEqual(row['tempScript'],'old_flurry.CrewTravel')
            self.assertEqual(row['displayGroup'],-1026017620)
            self.assertEqual(row['visible'],3)
            for key in ('cppHook','characterAbility','failScriptHook','failCppHook','disabled','godLevel',
                        'callOnTarget','targetType','defaultTime','defaultPriority','addToCombatQueue',
                        'S:testState','R:testRequired','L:dead','L:incapacitated','S:feignDeath'):
                self.assertFalse(row[key],key)
            for key in ('S:combat','S:ridingMount','L:drivingVehicle','L:testMovement','L:running'):
                self.assertEqual(row[key],1,key)

    def test_reject_invalid_baselines(self):
        raw,_,_ = synthetic()
        out = ai_rows.patch(raw)
        recall_collision = out
        for cmd in ai_rows.COMMANDS[:-1]:
            recall_collision = recall_collision.replace(cmd.encode(), ('xx'+cmd[2:]).encode())
        for data in (out,out.replace(b'aiInvite', b'AIINVITE'),raw[:-1],raw+b'X',
                     recall_collision.replace(b'aiRecall', b'AIRECALL'),
                     synthetic({'S:combat':0})[0],synthetic({'L:dead':1})[0],
                     synthetic({'unknownField':1})[0],synthetic({'commandName':'other'})[0]):
            with self.assertRaises(ValueError):
                ai_rows.patch(data)

    def test_reject_tampering(self):
        raw,_,_ = synthetic()
        out = ai_rows.patch(raw)
        for new in (out.replace(b'cmdExample',b'cmdChanged'),out.replace(b'cmdAiGuard',b'cmdAiOther'),
                    out.replace(b'cmdAiRecall',b'cmdAiBroken'),
                    out[:-1],out+b'X'):
            with self.assertRaises(ValueError):
                ai_rows.verify(raw,new)


if __name__ == '__main__':
    unittest.main()
