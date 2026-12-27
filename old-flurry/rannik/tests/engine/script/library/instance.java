package script.library;

import script.base_class;
import script.obj_id;

/** Synthetic admission check. There is no travel, saved player, timer or game catalog. */
public final class instance extends base_class {
    public static final String INSTANCE_DATATABLE="fixture/instances";
    public static final String PLAYER_INSTANCE_PROTECTED="fixture.allowed";
    public static void flagPlayerForInstance(obj_id actor,String key) {
        if (isPlayer(actor)) throw new AssertionError("unexpected player flag");
        setObjVar(actor,PLAYER_INSTANCE_PROTECTED+"."+key,1);
    }
    public static boolean isFlaggedForInstance(obj_id actor,String name) {
        return hasObjVar(actor,PLAYER_INSTANCE_PROTECTED+"."+name);
    }
}
