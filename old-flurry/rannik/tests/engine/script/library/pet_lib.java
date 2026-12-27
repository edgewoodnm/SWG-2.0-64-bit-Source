package script.library;

import script.base_class;
import script.obj_id;
import static script.World.get;

/** Only the training flag and restricted-zone input are modelled here. */
public final class pet_lib extends base_class {
    public static boolean isPet(obj_id id) {return get(id).vars.containsKey("pet");}
    public static boolean isInRestrictedScene(obj_id id) {return get(id).restricted;}
    public static boolean canMount(obj_id ride,obj_id bot) {
        obj_id device=get(ride).control;
        return exists(device) && get(device).objVars.containsKey("ai.pet.trainedMount") && get(bot).mount==null;
    }
}
