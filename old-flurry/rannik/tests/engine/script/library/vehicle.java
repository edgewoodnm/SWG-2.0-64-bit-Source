package script.library;

import script.base_class;
import script.World;
import script.obj_id;
import static script.World.get;

/** Conservative fixture for a human driver and a noncombat group passenger. */
public final class vehicle extends base_class {
    public static void initializeVehicle(obj_id id) {
        if (!World.privateBike(id) || !get(id).mountable || get(id).driver!=null)
            throw new AssertionError("expected empty mountable Swoop");
        // Swoop speed in vehicle_stats. Only the properties used by this trial are modeled.
        get(id).runSpeed=21.9f;
        get(id).initialized=true;
    }
    public static boolean isVehicle(obj_id id) {return get(id).template.startsWith("object/mobile/vehicle/");}
    public static boolean isJetPackVehicle(obj_id id) {return get(id).jetpack;}
    public static boolean mountPermissionCheck(obj_id ride,obj_id bot,boolean verbose) {
        if (verbose) throw new AssertionError("expected a silent check");
        obj_id driver=get(ride).driver;
        return isPlayer(driver) && !get(bot).combat && get(bot).faction==0
            && get(bot).group!=null && get(bot).group.equals(get(driver).group);
    }
}
