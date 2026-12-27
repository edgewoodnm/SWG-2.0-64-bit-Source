package script.old_flurry;

import script.base_script;
import script.dictionary;
import script.obj_id;
import script.library.static_item;

/** Convert existing mission token stacks in place. Never regenerate, move or count items. */
public class mission_token_trade extends base_script {
    private static final String OLD = "item.special.nomove";
    private static final String RULE = "object.autostack,old_flurry.mission_token_trade";
    private static final String CURRENT = "object/tangible/loot/misc/old_flurry_mission_token.iff";
    private static final String LEGACY = "object/tangible/loot/misc/hoth_coin.iff";

    private boolean eligible(obj_id self) throws InterruptedException {
        if (!"item_old_flurry_mission_token".equals(getStaticItemName(self))) return false;
        String path = getTemplateName(self);
        if (!CURRENT.equals(path) && !LEGACY.equals(path)) return false;
        dictionary row = static_item.getMasterItemDictionary(self);
        return row != null && CURRENT.equals(row.getString("template_name"))
            && RULE.equals(row.getString("scripts")) && row.getInt("version") == 1;
    }

    private int refresh(obj_id self) throws InterruptedException {
        if (hasScript(self, OLD) && eligible(self) && detachScript(self, OLD)) {
            clearLegacyFlags(self);
            // The original initialization dispatch may still call nomove after detach.
            messageTo(self, "finishOldFlurryTokenTrade", null, 0.0f, false);
        }
        return SCRIPT_CONTINUE;
    }

    private void clearLegacyFlags(obj_id self) throws InterruptedException {
        removeObjVar(self, "noTrade");
        removeObjVar(self, "notrade");
        sendDirtyAttributesNotification(self);
    }

    public int finishOldFlurryTokenTrade(obj_id self, dictionary params) throws InterruptedException {
        if (!hasScript(self, OLD) && eligible(self)
                && (hasObjVar(self, "noTrade") || hasObjVar(self, "notrade")))
            clearLegacyFlags(self);
        return SCRIPT_CONTINUE;
    }

    public int OnAttach(obj_id self) throws InterruptedException { return refresh(self); }
    public int OnInitialize(obj_id self) throws InterruptedException { return refresh(self); }
}
