package script.library;

import java.util.Vector;
import script.obj_id;

// One cell's station registry. The registration logic runs in the real base_station.
public class utils {
    private static Vector<Object> ids;
    public static boolean isNestedWithinAPlayer(obj_id o) { return false; }
    public static boolean hasScriptVar(obj_id o, String key) { return key.equals("crafting.stations") && ids != null; }
    public static boolean setScriptVar(obj_id o, String key, Vector<Object> v) {
        assert key.equals("crafting.stations");
        ids = v;
        return true;
    }
    public static Vector<Object> getResizeableObjIdArrayScriptVar(obj_id o, String key) { return ids; }
    public static obj_id[] getObjIdArrayScriptVar(obj_id o, String key) { return ids.toArray(new obj_id[0]); }
    public static boolean isElementInArray(Vector<Object> v, Object id) { return v.contains(id); }
    public static Vector<Object> addElement(Vector<Object> v, Object id) { v.add(id); return v; }
}
