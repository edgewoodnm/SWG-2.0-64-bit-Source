package script.old_flurry;
import script.base_script;
import script.obj_id;
import script.library.buff;
import script.library.utils;

public class krayt_familiar_defense extends base_script
{
    public static float apply(float current, obj_id defender) throws InterruptedException
    {
        return isPlayer(defender) && buff.hasBuff(defender, "old_flurry_krayt_familiar")
            ? current + 1.0f : current;
    }

    // Private, transient. This flag controls one message, never the combat bonus.
    private static final String PENDING = "oldFlurry.krayt.verify";

    public static void onSummon(obj_id player, String nameBuff) throws InterruptedException
    {
        try
        {
            if (!"old_flurry_krayt_familiar".equals(nameBuff))
            {
                if (utils.hasScriptVar(player, PENDING)) utils.removeScriptVar(player, PENDING);
                return;
            }
            // Read the actual buff. An existing familiar can renew an already active effect.
            float points = apply(0.0f, player);
            if (points <= 0.0f)
            {
                utils.removeScriptVar(player, PENDING);
                sendSystemMessageTestingOnly(player, "Krayt Dragon Familiar - Punishing Blow Defense is inactive.");
                return;
            }
            utils.setScriptVar(player, PENDING, 1);
            sendSystemMessageTestingOnly(player, "\\#FFDD44Krayt Dragon Familiar\\#. - NPC Punishing Blow Defense "
                    + "\\#66FF66+" + Math.round(points) + " percentage point\\#.."
                    + " The first reduction will appear in chat.");
        }
        catch (RuntimeException ignored)
        {
            // A chat failure must not interrupt familiar setup.
        }
    }

    // The combat resolver rounds percentage points to a 1,000-step roll.
    private static int tenths(float value)
    {
        return Math.min(1000, Math.max(0, Math.round(value * 10.0f)));
    }

    private static String percent(int value)
    {
        return value / 10 + (value % 10 == 0 ? "" : "." + value % 10) + "%";
    }

    public static void report(obj_id player, float before, float after) throws InterruptedException
    {
        try
        {
            if (!utils.hasScriptVar(player, PENDING)) return;
            int initial = tenths(before);
            int reduced = tenths(after);
            if (initial <= reduced) return;
            utils.removeScriptVar(player, PENDING);
            sendSystemMessageTestingOnly(player, "\\#FFDD44Krayt Dragon Familiar\\#. - NPC Punishing Blow chance on this attack fell from "
                    + percent(initial) + " to \\#66FF66" + percent(reduced) + "\\#.");
        }
        catch (RuntimeException ignored)
        {
            // Reporting is optional. The caller always returns the same calculated chance.
        }
    }
}
