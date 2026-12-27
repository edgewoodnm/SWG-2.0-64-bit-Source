package script.library;

import script.*;

public final class ai_lib {
    public static final int DIFFICULTY_BOSS=2;
    public static int getDifficultyClass(obj_id id) {
        return World.get(id).vars.containsKey("boss")?2:0;
    }
}
