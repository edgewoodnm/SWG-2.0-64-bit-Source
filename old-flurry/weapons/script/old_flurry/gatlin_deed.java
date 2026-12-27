package script.old_flurry;

import script.*;
import script.library.static_item;
import script.library.utils;

public class gatlin_deed extends base_script
{
    private static final String DEED = "item_old_flurry_gatlin_deed_05_01";
    private static final String REWARD = "weapon_old_flurry_gatlin_05_01";
    private static final String CLAIMED = "old_flurry.gatlin.redeemed";
    private static final string_id LABEL = new string_id("old_flurry_gatlin", "redeem_deed");

    public gatlin_deed() throws InterruptedException {}

    // The radial can outlive a trade. Recheck ownership on every click.
    private obj_id inventory(obj_id self, obj_id player) throws InterruptedException
    {
        if (!isIdValid(self) || !exists(self) || !isIdValid(player) || !isPlayer(player)
            || !DEED.equals(getStaticItemName(self)) || hasObjVar(self, CLAIMED))
            return null;
        obj_id bag = utils.getInventoryContainer(player);
        return isIdValid(bag) && exists(bag) && bag.equals(getContainedBy(self)) ? bag : null;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inventory(self, player) != null)
            menu.addRootMenu(menu_info_types.ITEM_USE, LABEL);
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int action) throws InterruptedException
    {
        if (action != menu_info_types.ITEM_USE)
            return SCRIPT_CONTINUE;
        obj_id bag = inventory(self, player);
        if (bag == null)
            return SCRIPT_CONTINUE;
        if (getVolumeFree(bag) < 1)
        {
            sendSystemMessageTestingOnly(player, "Free one inventory slot before redeeming this deed.");
            return SCRIPT_CONTINUE;
        }
        // Lock before creation. An interrupted grant with an uncertain outcome
        // stays locked for review, as does a redeemed deed that fails to delete.
        if (!setObjVar(self, CLAIMED, 1))
            return SCRIPT_CONTINUE;
        obj_id item = static_item.createNewItemFunction(REWARD, bag);
        if (!isIdValid(item) || !exists(item))
        {
            removeObjVar(self, CLAIMED);
            sendSystemMessageTestingOnly(player, "Redemption failed. Your deed has not been used.");
            return SCRIPT_CONTINUE;
        }
        if (!bag.equals(getContainedBy(item)) || !REWARD.equals(getStaticItemName(item)))
        {
            if (destroyObject(item))
                removeObjVar(self, CLAIMED);
            sendSystemMessageTestingOnly(player, "Delivery failed. Keep the deed and contact a GM if it remains locked.");
            return SCRIPT_CONTINUE;
        }
        destroyObject(self);
        sendSystemMessageTestingOnly(player, "You received the Storm Trooper Heavy Gatlin gun. Only Commandos can equip it.");
        return SCRIPT_CONTINUE;
    }
}
