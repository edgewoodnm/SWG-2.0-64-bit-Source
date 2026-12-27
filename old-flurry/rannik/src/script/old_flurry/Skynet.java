package script.old_flurry;

import script.obj_id;
import script.library.utils;
import static script.base_class.*;

/** Shared bot affiliation. Never enroll temporary NPCs in the native player guild service. */
public final class Skynet {
    public static final String GUILD = "Skynet";
    public static final String TAG = "SKYNT";
    private static final String KEY = "old_flurry.bot.guild";
    public Skynet() {}

    public static String label(String callsign) {
        if (callsign == null || !callsign.matches("[A-Za-z][A-Za-z'-]{1,19}"))
            throw new IllegalArgumentException("Invalid bot name");
        return "[AI] " + callsign + " <" + TAG + ">";
    }

    private static boolean eligible(obj_id actor) throws InterruptedException {
        return isIdValid(actor) && exists(actor) && actor.isAuthoritative() && isMob(actor) && !isPlayer(actor)
            && !isObjectPersisted(actor) && !isIdValid(getMaster(actor));
    }

    // Called only by the bot's own spawn code. A name or guild tag grants no privileges.
    public static boolean enroll(obj_id actor, String callsign) throws InterruptedException {
        if (!eligible(actor) || utils.hasScriptVar(actor, KEY)) return false;
        if (!setName(actor, label(callsign))) return false;
        utils.setScriptVar(actor, KEY, GUILD);
        return member(actor);
    }

    public static boolean member(obj_id actor) throws InterruptedException {
        return eligible(actor) && utils.hasScriptVar(actor, KEY) && GUILD.equals(utils.getStringScriptVar(actor, KEY));
    }

    // Unknown or controlled objects never qualify as independent PvE targets.
    public static boolean independentNpc(obj_id target) throws InterruptedException {
        return isIdValid(target) && exists(target) && target.isAuthoritative() && isMob(target) && !isPlayer(target)
            && !isIdValid(getMaster(target)) && !member(target);
    }
}
