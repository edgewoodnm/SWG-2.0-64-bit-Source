package script.library;
import script.*;
public class buff {
    public static boolean hasBuff(obj_id p,String name) {return World.get(p).buffs.contains(name);}
    public static boolean applyBuff(obj_id p,String name,float duration) {
        if (World.get(p).player || duration!=7200f) throw new AssertionError("invalid buff target or duration");
        return World.get(p).buffs.add(name);
    }
}
