package script.library;

import script.*;

public final class beast_lib {
    public static boolean isBeast(obj_id id) {return World.get(id).vars.containsKey("beast");}
}
