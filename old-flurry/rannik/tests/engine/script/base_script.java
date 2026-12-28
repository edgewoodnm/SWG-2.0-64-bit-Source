package script;

public class base_script extends base_class {
    // The local instance library fixture extends this class. Simulate its
    // read-only area-controller lookup without mutating any player's scripts.
    public static obj_id getAreaInstanceController(obj_id id) {
        return exists(id) ? World.get(id).instanceController : null;
    }
    public static String getPlayerList(obj_id controller) {
        return exists(controller)?(String)World.get(controller).vars.getOrDefault("instance_data.player_list_1","none"):"none";
    }
    public static boolean isPlayerInPlayerList(obj_id player,String list) {
        if (player==null || list==null) return false;
        for (String part:list.split("_")) if (part.equals(player.toString())) return true;
        return false;
    }

    public static String getPlayerList(obj_id room,int team) {
        return exists(room)?(String)World.get(room).vars.getOrDefault("instance_data.player_list_"+team,"none"):"none";
    }
}
