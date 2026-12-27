package script.old_flurry;

import script.draft_schematic;
import script.obj_id;
import script.systems.crafting.weapon.core.crafting_new_weapon_final;

/** Keep native Weaponsmith calculations and give this rifle Cold with a plain core. */
public class craft_ar15 extends crafting_new_weapon_final {
    @Override
    public void calcAndSetPrototypeProperties(obj_id prototype, draft_schematic.attribute[] attributes)
            throws InterruptedException {
        super.calcAndSetPrototypeProperties(prototype, attributes);
        if (!"object/weapon/ranged/rifle/old_flurry_ar15.iff".equals(getTemplateName(prototype))) {
            return;
        }
        if (getWeaponElementalType(prototype) != DAMAGE_ELEMENTAL_COLD) {
            setWeaponElementalType(prototype, DAMAGE_ELEMENTAL_COLD);
        }
        if (getWeaponElementalValue(prototype) <= 0) {
            setWeaponElementalValue(prototype, 20);
        }
    }
}
