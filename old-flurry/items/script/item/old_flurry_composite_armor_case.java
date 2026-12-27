package script.item;

import script.library.static_item;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;

public class old_flurry_composite_armor_case extends script.base_script
{
    private static final String OPENED = "oldFlurryCompositeArmor.delivered";
    private static final string_id OPEN = new string_id("npe", "crate_use");
    private static final String[] ITEMS = {
        "armor_old_flurry_composite_helmet", "armor_old_flurry_composite_chest_plate",
        "armor_old_flurry_composite_leggings", "armor_old_flurry_composite_bicep_l",
        "armor_old_flurry_composite_bicep_r", "armor_old_flurry_composite_bracer_l",
        "armor_old_flurry_composite_bracer_r", "armor_old_flurry_composite_gloves",
        "armor_old_flurry_composite_boots"
    };

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inInventory(self, player))
        {
            menu.addRootMenu(menu_info_types.ITEM_USE, OPEN);
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException
    {
        if (item != menu_info_types.ITEM_USE || !inInventory(self, player))
        {
            return SCRIPT_CONTINUE;
        }
        if (hasObjVar(self, OPENED))
        {
            destroyObject(self);
            return SCRIPT_CONTINUE;
        }

        obj_id inventory = utils.getInventoryContainer(player);
        obj_id[] created = new obj_id[ITEMS.length];
        boolean complete = false;
        try
        {
            for (int index = 0; index < ITEMS.length; index++)
            {
                created[index] = static_item.createNewItemFunction(ITEMS[index], inventory);
                if (isIdNull(created[index]))
                {
                    sendSystemMessage(player, "The armor set could not be delivered. Make room for all nine pieces and try again.", null);
                    return SCRIPT_CONTINUE;
                }
                setObjVar(created[index], "noTrade", 1);
            }
            setObjVar(self, OPENED, 1);
            complete = true;
        }
        finally
        {
            if (!complete)
            {
                for (obj_id piece : created)
                {
                    if (!isIdNull(piece))
                    {
                        destroyObject(piece);
                    }
                }
            }
        }
        destroyObject(self);
        sendSystemMessage(player, "You received the Old Flurry Composite Armor Set.", null);
        return SCRIPT_CONTINUE;
    }

    private boolean inInventory(obj_id item, obj_id player) throws InterruptedException
    {
        if (isIdNull(item) || isIdNull(player) || !exists(item))
        {
            return false;
        }
        obj_id inventory = utils.getInventoryContainer(player);
        return !isIdNull(inventory) && inventory.equals(getContainedBy(item));
    }
}
