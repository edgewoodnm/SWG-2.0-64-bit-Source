package script.library;

public final class chat {
    public static void chat(script.obj_id speaker,String line) {
        if (!script.base_class.exists(speaker) || script.base_class.isPlayer(speaker))
            throw new AssertionError("spatial reply must come from the NPC");
        script.World.speech.add(line);
    }
}
