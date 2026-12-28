"""Update only two existing Rannik descriptions in an English cmd_d.stf."""
import struct

ORIGINAL = {
    "aiinvite": "Invite Rannik to your group. No target is needed.",
    "airecall": ("Recall Rannik to a clear spot beside you outdoors on Tatooine. "
                 "You must lead his group and he must be on foot. You may be in a parked vehicle. "
                 "Both must be out of combat. Cooldown is 15 seconds."),
}

BEFORE = {
    "aiinvite": ("Invite Rannik while solo or as group leader. No target is needed. "
                 "Everyone must be outdoors on the same supported planet, out of combat and PvP. "
                 "Unavailable in space or instances."),
    "airecall": ("As group leader, call Rannik to a clear spot beside you on the same supported planet. "
                 "Everyone must be outdoors and out of combat. Rannik must be on foot. "
                 "You may be in a parked vehicle. Cooldown is 15 seconds."),
}

AFTER = {
    "aiinvite": ("Invite Rannik solo or as leader on open ground or after everyone enters the same supported instance. "
                 "Stay out of combat and PvP. He follows through permitted doors."),
    "airecall": ("As leader, recall Rannik on foot to open ground or a safe spot in your current instance. "
                 "In supported instances you can also call him after entry. Keep the group together and out of combat. "
                 "Recall cooldown is 15 seconds."),
}

def update(raw, *, reverse=False, original=False):
    """Require the reviewed strings. Preserve every other byte, including IDs and CRCs."""
    prior = ORIGINAL if original else BEFORE
    old,new = (AFTER,prior) if reverse else (prior,AFTER)
    def require(ok):
        if not ok:
            raise ValueError("Unrecognized or outdated AI command descriptions")
    require(len(raw)>=13)
    magic,version,_,n=struct.unpack_from("<IBII",raw)
    require((magic,version)==(0xabcd,1))
    start=13
    values={}
    for _ in range(n):
        require(start+12<=len(raw))
        idx,_,size=struct.unpack_from("<III",raw,start)
        end=start+12+size*2
        require(idx not in values and end<=len(raw))
        values[idx]=(start+8,end)
        start=end
    patches=[]
    keys=set()
    for _ in range(n):
        require(start+8<=len(raw))
        idx,size=struct.unpack_from("<II",raw,start)
        end=start+8+size
        require(idx in values and end<=len(raw))
        key=raw[start+8:end].decode("latin1").lower()
        require(key not in keys)
        keys.add(key)
        a,b=values.pop(idx)
        if key in old:
            require(raw[a+4:b]==old[key].encode("utf-16le"))
            encoded=new[key].encode("utf-16le")
            patches.append((a,b,struct.pack("<I",len(encoded)//2)+encoded))
        start=end
    require(start==len(raw) and not values and len(patches)==len(old))
    for a,b,replacement in sorted(patches,reverse=True):
        raw=raw[:a]+replacement+raw[b:]
    return raw
