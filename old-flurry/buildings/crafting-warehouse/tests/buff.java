package script.library;

import java.util.HashMap;
import java.util.Map;
import script.obj_id;

// Record station effects and casters for one player. Native station_cell controls entry/exit.
public class buff {
    public static final Map<String, obj_id> active = new HashMap<>();
    public static boolean applyBuff(obj_id p, obj_id caster, String name) { active.put(name, caster); return true; }
    public static boolean hasBuff(obj_id p, String name) { return active.containsKey(name); }
    public static obj_id getBuffCaster(obj_id p, String name) { return active.get(name); }
    public static int[] getAllBuffsByEffect(obj_id p, String effect) {
        assert effect.equals("station_buff");
        return active.keySet().stream().mapToInt(String::hashCode).toArray();
    }
    public static boolean removeBuff(obj_id p, int id) { return active.keySet().removeIf(s -> s.hashCode() == id); }
}
