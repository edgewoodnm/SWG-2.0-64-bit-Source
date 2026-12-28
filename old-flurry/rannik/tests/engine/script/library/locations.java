package script.library;

import script.World;
import script.obj_id;

public final class locations {
    public static String getBuildoutAreaName(obj_id entity) {
        return World.get(entity)==null?null:(String)World.get(entity).vars.get("buildoutArea");
    }
}
