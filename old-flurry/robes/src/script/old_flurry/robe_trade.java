package script.old_flurry;

import script.base_script;
import script.dictionary;
import script.obj_id;
import script.library.static_item;

public class robe_trade extends base_script {
    private static final String LEGACY = "item.special.nomove";
    private static final String SCRIPTS = "item.buff_worn_item,old_flurry.robe_trade,item.set_bonus_item";

    private int refresh(obj_id self) throws InterruptedException {
        if (!hasScript(self, LEGACY)) return SCRIPT_CONTINUE;
        String name = getStaticItemName(self);
        String path = getTemplateName(self);
        if (!(("item_hoth_jedi_cloak_90_01".equals(name) &&
                "object/tangible/wearables/robe/jedi_cloak_of_hoth.iff".equals(path)) ||
              ("item_hoth_jedi_cloak_light_90_01".equals(name) &&
                "object/tangible/wearables/robe/hoth_frostguard.iff".equals(path)) ||
              ("stic_darth_maul_robe".equals(name) &&
                "object/tangible/wearables/robe/stic/darth_maul_robe.iff".equals(path)) ||
              ("twin_legacy_maul_mantle".equals(name) &&
                "object/tangible/wearables/robe/twin_legacy/dark_mantle.iff".equals(path)) ||
              ("twin_legacy_ben_mantle".equals(name) &&
                "object/tangible/wearables/robe/twin_legacy/light_mantle.iff".equals(path))))
            return SCRIPT_CONTINUE;

        dictionary row = static_item.getMasterItemDictionary(self);
        if (row != null && SCRIPTS.equals(row.getString("scripts")) && detachScript(self, LEGACY)) {
            removeObjVar(self, "noTrade");
            removeObjVar(self, "notrade");
        }
        return SCRIPT_CONTINUE;
    }

    public int OnAttach(obj_id self) throws InterruptedException { return refresh(self); }
    public int OnInitialize(obj_id self) throws InterruptedException { return refresh(self); }
}
