package script.library;

import script.World;
import script.obj_id;

public final class factions {
    public static boolean isDeclared(obj_id id) {return World.get(id).faction!=0;}
}
