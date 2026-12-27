package script.library;

import script.World;
import script.obj_id;

public final class factions {
    public static final String IGNORE_PLAYER="ignorePlayer";
    public static void setIgnorePlayer(obj_id npc) {World.get(npc).vars.put(IGNORE_PLAYER,true);}
    private static boolean playerSide(obj_id id) {
        World.Entity actor=World.get(id), owner=World.get(actor.master);
        return actor.player || (owner!=null && owner.player);
    }
    public static boolean ignorePlayer(obj_id attacker,obj_id target) {
        return (playerSide(attacker) && World.get(target).vars.containsKey(IGNORE_PLAYER))
            || (playerSide(target) && World.get(attacker).vars.containsKey(IGNORE_PLAYER));
    }
    public static boolean isDeclared(obj_id id) {return World.get(id).faction!=0;}
}
