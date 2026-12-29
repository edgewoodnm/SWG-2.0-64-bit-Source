package script;

import java.util.ArrayList;
import java.util.List;

// Only the JVM running these tests sees stand-ins for game engine calls.
public class base_script {
    public static int GOT_misc_crafting_station = 1;
    static final obj_id house = new obj_id("object/building/player/player_house_of_warehouse.iff");
    static final obj_id cell = new obj_id("warehouse"), player = new obj_id("player");
    static final List<obj_id> stations = new ArrayList<>();
    static obj_id chosen;
    static int level;
    static String attached;
    static boolean ready = true;
    static int failAt = -1, retries, logged;
    static String failWrite;
    static int baseCeiling = 500;
    public static int getPobBaseItemLimit(obj_id o) {
        assert o == house;
        return Math.min(baseCeiling, getIntObjVar(o, "structure.capacity_override"));
    }
    public static void removeObjVar(obj_id o, String name) { o.vars.remove(name); }

    public static obj_id getCellId(obj_id o, String name) {
        assert o == house && name.equals("warehouse");
        return ready ? cell : obj_id.NULL_ID;
    }
    public static obj_id createObjectInCell(String path, obj_id o, String name) {
        assert getCellId(o, name) == cell;
        assert path.equals("object/tangible/crafting/station/inivisible_crafting_station.iff");
        if (stations.size() == failAt) return obj_id.NULL_ID;
        obj_id s = new obj_id(path);
        // Native template inherits these from base_station and base_public_station.
        setObjVar(s, "crafting.station", 1);
        setObjVar(s, "crafting.private", 1);
        stations.add(s);
        return s;
    }
    public static obj_id[] getContents(obj_id o) {
        assert o == cell;
        return stations.isEmpty() ? null : stations.toArray(new obj_id[0]);
    }
    public static boolean destroyObject(obj_id o) { return stations.remove(o); }
    public static boolean messageTo(obj_id o, String method, dictionary params, float delay, boolean persist) {
        assert o == house && method.equals("retryWarehouseStations") && delay == 2.0f && !persist;
        retries++;
        return true;
    }
    public static void LOG(String category, String message) { assert category.equals("crafting"); logged++; }
    public static boolean exists(obj_id o) { return o != null && o != obj_id.NULL_ID; }
    public static boolean isIdValid(obj_id o) { return exists(o); }
    public static boolean isValidId(obj_id o) { return exists(o); }
    public static String getTemplateName(obj_id o) { return o.template; }
    public static boolean hasObjVar(obj_id o, String name) { return o.vars.containsKey(name); }
    public static int getIntObjVar(obj_id o, String name) { return o.vars.getOrDefault(name, 0).intValue(); }
    public static float getFloatObjVar(obj_id o, String name) { return o.vars.getOrDefault(name, 0).floatValue(); }
    public static boolean setObjVar(obj_id o, String name, int n) { return write(o, name, n); }
    public static boolean setObjVar(obj_id o, String name, float n) { return write(o, name, n); }
    private static boolean write(obj_id o, String name, Number n) {
        if (name.equals(failWrite)) return false;
        o.vars.put(name, n);
        return true;
    }
    public static obj_id getContainedBy(obj_id o) { return cell; }
    public static boolean isPlayer(obj_id o) { return o == player; }
    public static boolean isMob(obj_id o) { return false; }
    public static boolean isInWorldCell(obj_id o) { return false; }
    public static int getGameObjectType(obj_id o) { return stations.contains(o) ? GOT_misc_crafting_station : 0; }
    public static boolean hasScript(obj_id o, String script) { return o == cell && script.equals(attached); }
    public static int attachScript(obj_id o, String script) { assert o == cell; attached = script; return 1; }
    public static String[] split(String s, char sep) { return s.split(String.valueOf(sep)); }
    public static void debugServerConsoleMsg(obj_id o, String text) {}
    public static boolean setCraftingLevelAndStation(obj_id p, int n, obj_id station) {
        assert p == player;
        chosen = station;
        level = n;
        return true;
    }
    public static location getLocation(obj_id p) {
        throw new AssertionError("Tool fell back to a proximity search instead of using its station buff");
    }
}
