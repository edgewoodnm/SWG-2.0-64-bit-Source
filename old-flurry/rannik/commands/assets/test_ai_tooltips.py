"""Synthetic tests for the standalone two-description update."""
from pathlib import Path
import struct,sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ai_tooltips import ORIGINAL, BEFORE,AFTER,update

def sample(fields):
    strings={"other":"Keep this unchanged \U0001f6f8",**fields,"duplicate_text":BEFORE["aiinvite"]}
    items=list(enumerate(strings.items(),start=11))
    values=b""
    keys=b""
    for idx,(key,value) in items:
        b=value.encode("utf-16le")
        values+=struct.pack("<III",idx,6543+idx,len(b)//2)+b
        keys=struct.pack("<II",idx,len(key))+key.encode()+keys
    return struct.pack("<IBII",0xabcd,1,99,len(items))+values+keys

class Tooltips(unittest.TestCase):
    def test_exact_update_and_reversal(self):
        self.assertEqual(update(sample(BEFORE)),sample(AFTER))
        self.assertEqual(update(sample(AFTER),reverse=True),sample(BEFORE))

    def test_reject_drift(self):
        for data in (sample(AFTER),sample({}),sample(BEFORE|{"aiinvite":"Different"}),
                     b"",sample(BEFORE)[:-1],sample(BEFORE)+b"x"):
            with self.assertRaises(ValueError):update(data)

    def test_early_tooltips(self):
        data=sample(ORIGINAL)
        changed=update(data,original=True)
        self.assertEqual(changed,sample(AFTER))
        self.assertEqual(update(changed,reverse=True,original=True),data)
        with self.assertRaises(ValueError):update(data)
        with self.assertRaises(ValueError):update(sample(BEFORE),original=True)

    def test_limits(self):
        self.assertEqual(set(BEFORE),{"aiinvite","airecall"})
        self.assertEqual(set(BEFORE),set(AFTER))
        for text in AFTER.values():
            for word in ("leader","open ground","supported instance","out of combat"):
                self.assertIn(word,text)
            self.assertNotIn("Tatooine",text)
        for word in ("solo","same supported instance","PvP","permitted doors"):
            self.assertIn(word,AFTER["aiinvite"])
        for word in ("on foot","safe spot","current instance","after entry","15 seconds"):
            self.assertIn(word,AFTER["airecall"])

if __name__=="__main__":unittest.main()
