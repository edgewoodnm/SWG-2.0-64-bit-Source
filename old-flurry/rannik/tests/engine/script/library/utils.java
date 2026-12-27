package script.library;

import script.*;

public class utils extends base_script {
    private static boolean store(obj_id id,String key,Object value) {
        if (!exists(id)) return false;
        World.get(id).vars.put(key,value);
        return true;
    }
    public static boolean setScriptVar(obj_id id,String key,int value) { return store(id,key,value); }
    public static boolean setScriptVar(obj_id id,String key,int[] value) { return store(id,key,value.clone()); }
    public static boolean setScriptVar(obj_id id,String key,String[] value) { return store(id,key,value.clone()); }
    public static boolean setScriptVar(obj_id id,String key,String value) { return store(id,key,value); }
    public static boolean setScriptVar(obj_id id,String key,obj_id value) { return store(id,key,value); }
    public static boolean hasScriptVar(obj_id id,String key) { return exists(id) && World.get(id).vars.containsKey(key); }
    public static boolean removeScriptVar(obj_id id,String key) {
        return exists(id) && World.get(id).vars.keySet().removeIf(k -> k.equals(key) || k.startsWith(key+"."));
    }
    public static int getIntScriptVar(obj_id id,String key) { return hasScriptVar(id,key) ? (int)World.get(id).vars.get(key) : 0; }
    public static String getStringScriptVar(obj_id id,String key) { return hasScriptVar(id,key) ? (String)World.get(id).vars.get(key) : null; }
    public static obj_id getObjIdScriptVar(obj_id id,String key) { return hasScriptVar(id,key) ? (obj_id)World.get(id).vars.get(key) : null; }
}
