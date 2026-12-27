package script.item;

import script.library.static_item;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;

public class old_flurry_christmas_2026 extends script.base_script
{
    private static final String STATE = "oldFlurryChristmas2026.state";
    private static final int OPENING = 1;
    private static final int OPENED = 2;
    private static final string_id OPEN = new string_id("npe", "crate_use");
    private static final String CHEST = "rare_loot_chest_quality_1";
    private static final String TREE = "item_lifeday_imperial_frostspire_01";
    private static final String TOKEN = "item_old_flurry_mission_token";
    private static final int AMOUNT = 250;
    private static final String[] REWARDS = {CHEST, CHEST, CHEST, TREE, TOKEN};

    private obj_id inventoryFor(obj_id box, obj_id player) throws InterruptedException
    {
        if (!isIdValid(box) || !exists(box) || !isIdValid(player) || !exists(player)
            || isInSecureTrade(box) || isInSecureTrade(player))
            return null;
        obj_id inventory = utils.getInventoryContainer(player);
        return isIdValid(inventory) && inventory.equals(getContainedBy(box)) ? inventory : null;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inventoryFor(self, player) != null && !hasObjVar(self, STATE))
            menu.addRootMenu(menu_info_types.ITEM_USE, OPEN);
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException
    {
        if (item != menu_info_types.ITEM_USE)
            return SCRIPT_CONTINUE;
        obj_id inventory = inventoryFor(self, player);
        if (inventory == null || hasObjVar(self, STATE))
            return SCRIPT_CONTINUE;
        if (getVolumeFree(inventory) < REWARDS.length)
        {
            sendSystemMessage(player, "Make room for five items in your inventory before opening your present.", null);
            return SCRIPT_CONTINUE;
        }

        // Never change the count of an existing stack, or roll it back as a new item.
        obj_id[] previous = getContents(inventory);
        if (previous == null || !setObjVar(self, STATE, OPENING))
        {
            sendSystemMessage(player, "Your present could not be opened. Please try again.", null);
            return SCRIPT_CONTINUE;
        }

        obj_id[] created = new obj_id[REWARDS.length];
        boolean complete = false;
        try
        {
            // The token script queues automatic stacking. Create this stack last.
            for (int i = 0; i < REWARDS.length; i++)
            {
                obj_id reward = static_item.createNewItemFunction(REWARDS[i], inventory);
                if (!isIdValid(reward) || !exists(reward) || contains(previous, reward)
                    || contains(created, reward))
                    return SCRIPT_CONTINUE;
                created[i] = reward;
                if (!inventory.equals(getContainedBy(reward)) || !REWARDS[i].equals(getStaticItemName(reward)))
                    return SCRIPT_CONTINUE;
                if (TOKEN.equals(REWARDS[i]) && (!setCount(reward, AMOUNT) || getCount(reward) != AMOUNT))
                    return SCRIPT_CONTINUE;
            }
            if (!inventory.equals(inventoryFor(self, player)) || getIntObjVar(self, STATE) != OPENING)
                return SCRIPT_CONTINUE;
            complete = setObjVar(self, STATE, OPENED);
        }
        finally
        {
            if (!complete)
            {
                boolean clean = true;
                for (int i = created.length - 1; i >= 0; --i)
                {
                    obj_id reward = created[i];
                    if (isIdValid(reward) && exists(reward) && !destroyObject(reward))
                        clean = false;
                }
                // If removal failed, keep the lock to avoid issuing duplicate rewards.
                if (clean && exists(self) && getIntObjVar(self, STATE) == OPENING)
                    removeObjVar(self, STATE);
                sendSystemMessage(player, !hasObjVar(self, STATE)
                    ? "Delivery failed. Check your inventory space and open your present again."
                    : "Delivery was interrupted. Please contact staff before trying again.", null);
            }
        }
        if (complete)
            sendSystemMessage(player, "You received 250 Old Flurry Tokens, three Rare Loot Chests and an Imperial Frostspire. Keep your present as a decoration!", null);
        return SCRIPT_CONTINUE;
    }

    private boolean contains(obj_id[] items, obj_id target)
    {
        for (obj_id item : items)
            if (target.equals(item))
                return true;
        return false;
    }
}
