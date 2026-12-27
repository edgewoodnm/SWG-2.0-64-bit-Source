package script.old_flurry;

import script.obj_id;
import script.library.pet_lib;
import script.library.vehicle;
import static script.base_class.*;

/** Read-only admission check shared by the simulated rules drill and the Dev crew trial. */
public final class PassengerCheck {
    private static boolean available(obj_id id) throws InterruptedException {
        return isIdValid(id) && exists(id) && id.isAuthoritative()
            && !isDead(id) && !isIncapacitated(id);
    }

    private static boolean human(obj_id who) throws InterruptedException {
        if (!available(who) || !isPlayer(who) || !isPlayerConnected(who) || getState(who,STATE_COMBAT)!=0) return false;
        if (isInWorld(who)) return true;
        // Seated characters can be spatially represented by their carrier.
        obj_id carrier=getMountId(who);
        return available(carrier) && isInWorld(carrier) && carrier.equals(getContainedBy(who));
    }

    public static boolean allows(obj_id bot, obj_id party, obj_id leader, obj_id driver, obj_id mount)
            throws InterruptedException {
        return issue(bot,party,leader,driver,mount)==null;
    }

    /** First refusal only. Never grant a seat on the strength of a previous check. */
    public static String issue(obj_id bot,obj_id party,obj_id leader,obj_id driver,obj_id mount)
            throws InterruptedException {
        if (!available(bot) || !isInWorld(bot) || !Skynet.member(bot) || isIdValid(getMountId(bot))) return "rider unavailable";
        if (!human(leader) || !human(driver)) return "leader or driver unavailable";
        if (!available(mount) || !isInWorld(mount) || isPlayer(mount) || !vehicle.isVehicle(mount)
            || vehicle.isJetPackVehicle(mount) || bot.equals(getOwner(mount))) return "unsupported vehicle";
        if (!isIdValid(party) || !exists(party) || !leader.equals(getGroupLeaderId(party))
            || !party.equals(getGroupObject(leader)) || !party.equals(getGroupObject(driver))
            || !party.equals(getGroupObject(bot))) return "group changed";
        if (!driver.equals(getRiderId(mount)) || !mount.equals(getMountId(driver))) return "driver changed";
        float range=getDistance(bot,mount);
        if (!(range>=0 && range<=5)) return "park within 5 m";
        if (!isInWorldCell(bot) || !isInWorldCell(mount) || !getMountsEnabled() || !getMountsMultiSeaterEnabled()
            || pet_lib.isInRestrictedScene(bot)) return "mounts restricted here";
        if (!canSee(bot,mount)) return "no line of sight";
        // Match the player mount command. A control-device vehicle carries a marker instead of a pet script.
        if (!hasObjVar(mount,"vehicularTestBed") && !hasScript(mount,"ai.pet")) return "vehicle script missing";
        if (isDisabled(mount)) return "vehicle disabled";
        if (!doesMountHaveRoom(mount)) return "no passenger space";
        if (!vehicle.mountPermissionCheck(mount,bot,false)) return "passenger permission denied";
        if (!pet_lib.canMount(mount,bot)) return "mount eligibility denied";
        return null;
    }
}
