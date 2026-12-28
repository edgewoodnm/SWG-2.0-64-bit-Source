package script.library;

import script.base_script;
import script.World;
import script.obj_id;

/** Synthetic admission check. There is no travel, saved player, timer or game catalog. */
public final class instance extends base_script {
    public static final String INSTANCE_DATATABLE="fixture/instances";
    public static final String PLAYER_INSTANCE_PROTECTED="fixture.allowed";
    public static String getPlayerList(obj_id controller) {
        return exists(controller)?(String)World.get(controller).vars.getOrDefault("instance_data.player_list_1","none"):"none";
    }
    public static boolean isPlayerInPlayerList(obj_id player,String list) {
        if (player==null || list==null) return false;
        for (String part:list.split("_")) if (part.equals(player.toString())) return true;
        return false;
    }
    public static void flagPlayerForInstance(obj_id actor,String key) {
        if (isPlayer(actor)) throw new AssertionError("unexpected player flag");
        setObjVar(actor,PLAYER_INSTANCE_PROTECTED+"."+key,1);
    }
    public static boolean isFlaggedForInstance(obj_id actor,String name) {
        return hasObjVar(actor,PLAYER_INSTANCE_PROTECTED+"."+name);
    }
}
