package script.player;

import script.base_script;
import script.location;
import script.obj_id;
import script.string_id;
import script.library.buff;
import script.library.combat;
import script.library.create;
import script.library.locations;
import script.library.travel;
import script.library.utils;
import script.terminal.old_flurry_itv;

public class old_flurry_itv_call extends base_script
{
    private static final String SHIP = "object/tangible/terminal/old_flurry_itv.iff";
    private static final String PICKUP_BUFF = "call_for_pickup";

    public int callForOldFlurryItvPickup(obj_id self, obj_id target, String params, float defaultTime)
        throws InterruptedException
    {
        return call(self, old_flurry_itv.CALL_COMMAND, SHIP, "Old Flurry ITV", 1.0f);
    }

    public int callForImperialStarFighterItvPickup(obj_id self, obj_id target, String params, float defaultTime)
        throws InterruptedException
    {
        return call(self, old_flurry_itv.IMPERIAL_COMMAND, old_flurry_itv.IMPERIAL_SHIP,
            old_flurry_itv.IMPERIAL_NAME, 3.0f);
    }

    private int call(obj_id self, String command, String template, String name, float scale)
        throws InterruptedException
    {
        if (!hasCommand(self, command) || travel.isTravelBlocked(self, false))
        {
            return SCRIPT_CONTINUE;
        }
        location here = getLocation(self);
        if (here == null || isIdValid(here.cell) || isSpaceScene() || combat.isInCombat(self)
            || isDead(self) || isIncapacitated(self) || isIdValid(getMountId(self)))
        {
            sendSystemMessage(self, "Call the Starfighter while outdoors, dismounted, and out of combat.", null);
            return SCRIPT_CONTINUE;
        }
        if (buff.hasBuff(self, PICKUP_BUFF))
        {
            sendSystemMessage(self, "A pickup is already active.", null);
            return SCRIPT_CONTINUE;
        }
        location landing = null;
        for (float range = 1.0f; landing == null && range <= 8.0f; range *= 2.0f)
        {
            landing = locations.getGoodLocationAroundLocation(here, range, range, 4 * range, 4 * range);
        }
        if (landing == null)
        {
            sendSystemMessage(self, "No landing spot nearby. Move to a clear area and call again.", null);
            return SCRIPT_CONTINUE;
        }
        obj_id ship = create.object(template, landing);
        if (isIdValid(ship))
        {
            setName(ship, name);
            if (scale != 1.0f)
            {
                setScale(ship, scale);
            }
            utils.setScriptVar(self, "instantTravelShip.pickupCraft", ship);
            utils.setScriptVar(ship, "playerOwner", self);
            messageTo(ship, "initializeInstaTravelShip", null, 1, false);
            buff.applyBuff(self, PICKUP_BUFF);
            sendSystemMessage(self, "Your " + name + " has arrived.", null);
        }
        else
        {
            sendSystemMessage(self, "The Starfighter could not land here.", null);
        }
        return SCRIPT_CONTINUE;
    }
}
