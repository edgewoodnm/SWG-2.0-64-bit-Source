package script.library;

import script.*;

public final class weapons {
    public static void setWeaponData(obj_id weapon) {
        if (World.get(weapon).persisted || !World.get(weapon).vars.containsKey("isCreatureWeapon"))
            throw new AssertionError("expected transient crew cannon");
        utils.setScriptVar(weapon,"dctWeaponStats",1);
    }
}
