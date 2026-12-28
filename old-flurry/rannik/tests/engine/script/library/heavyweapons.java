package script.library;

import script.base_script;
import script.obj_id;

/** Test resolver for the four elemental weapon choices supported by the crew. */
public final class heavyweapons extends base_script {
    public static String getHeavyWeaponDotName(obj_id actor,obj_id weapon,boolean single) {
        String element;
        switch (getWeaponElementalType(weapon)) {
            case 32: element="fire"; break;
            case 64: element="cold"; break;
            case 128: element="acid"; break;
            case 256: element="electrical"; break;
            default: return null;
        }
        int level=getLevel(actor);
        if (level<50 || level>90) return null;
        return (single?"co_hw_dot_":"co_ae_hw_dot_")+element+"_"+(level/10-4);
    }
}
