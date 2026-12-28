package script.library;
import script.*;
public class buff {
    // Observations only. A fixture assigns buff.<name>.{caster,stacks,until}, with an absolute expiry.
    public static boolean hasBuff(obj_id p,String name) {
        return World.get(p).buffs.contains(name) || getBuffStackCount(p,name)>0;
    }
    public static float getBuffTimeRemaining(obj_id p,String name) {
        Number until=(Number)World.get(p).vars.get("buff."+name+".until");
        return until==null?0f:(float)Math.max(0,until.doubleValue()-World.now);
    }
    public static long getBuffStackCount(obj_id p,String name) {
        if (getBuffTimeRemaining(p,name)<=0f) return 0;
        return ((Number)World.get(p).vars.getOrDefault("buff."+name+".stacks",0)).longValue();
    }
    public static obj_id getBuffCaster(obj_id p,String name) {
        return getBuffStackCount(p,name)>0?(obj_id)World.get(p).vars.get("buff."+name+".caster"):null;
    }
    public static boolean applyBuff(obj_id p,String name,float duration) {
        if (World.get(p).player || duration!=7200f) throw new AssertionError("invalid buff target or duration");
        return World.get(p).buffs.add(name);
    }
}
