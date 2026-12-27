package script.item;

import script.dictionary;
import script.library.static_item;
import script.library.sui;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;

public class old_flurry_jewelry_box extends script.base_script
{
    private static final String TABLE = "datatables/item/old_flurry_jewelry_box.iff";
    private static final String CHOICE = "oldFlurryJewelryBox.choice";
    private static final String DELIVERED = "oldFlurryJewelryBox.delivered";
    private static final String[] PIECES = {"ring", "band", "necklace", "right_bracelet", "left_bracelet"};

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        setName(self, "Old Flurry Jewelry Box");
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inInventory(self, player))
        {
            menu.addRootMenu(menu_info_types.ITEM_USE, null);
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException
    {
        if (item != menu_info_types.ITEM_USE || !inInventory(self, player))
        {
            return SCRIPT_CONTINUE;
        }
        if (hasObjVar(self, CHOICE))
        {
            deliver(self, player, getIntObjVar(self, CHOICE));
            return SCRIPT_CONTINUE;
        }
        String[] labels = dataTableGetStringColumn(TABLE, "label");
        if (labels != null && labels.length > 0)
        {
            sui.listbox(self, player, "Choose one complete set. Your choice is final once delivery starts.",
                sui.OK_CANCEL, "Old Flurry Jewelry Box", labels, "handleJewelryChoice", true);
        }
        return SCRIPT_CONTINUE;
    }

    public int handleJewelryChoice(obj_id self, dictionary params) throws InterruptedException
    {
        obj_id player = sui.getPlayerId(params);
        int choice = sui.getListboxSelectedRow(params);
        if (sui.getIntButtonPressed(params) == sui.BP_OK && choice >= 0 &&
            inInventory(self, player) && !hasObjVar(self, CHOICE))
        {
            deliver(self, player, choice);
        }
        return SCRIPT_CONTINUE;
    }

    private boolean inInventory(obj_id box, obj_id player) throws InterruptedException
    {
        if (isIdNull(box) || isIdNull(player) || !exists(box))
        {
            return false;
        }
        obj_id inventory = utils.getInventoryContainer(player);
        return !isIdNull(inventory) && inventory.equals(getContainedBy(box));
    }

    private void deliver(obj_id box, obj_id player, int choice) throws InterruptedException
    {
        if (hasObjVar(box, DELIVERED))
        {
            destroyObject(box);
            return;
        }
        if (choice >= dataTableGetNumRows(TABLE))
        {
            return;
        }
        dictionary set = dataTableGetRow(TABLE, choice);
        if (set == null)
        {
            return;
        }
        obj_id inventory = utils.getInventoryContainer(player);
        setObjVar(box, CHOICE, choice);
        obj_id[] created = new obj_id[PIECES.length];
        boolean complete = false;
        try
        {
            for (int index = 0; index < PIECES.length; index++)
            {
                created[index] = static_item.createNewItemFunction(set.getString(PIECES[index]), inventory);
                if (isIdNull(created[index]))
                {
                    sendSystemMessage(player, "The set could not be delivered. Make room for five items and use the box again.", null);
                    return;
                }
                setObjVar(created[index], "noTrade", 1);
            }
            setObjVar(box, DELIVERED, 1);
            complete = true;
        }
        finally
        {
            if (!complete)
            {
                for (obj_id item : created)
                {
                    if (!isIdNull(item))
                    {
                        destroyObject(item);
                    }
                }
                removeObjVar(box, CHOICE);
            }
        }
        destroyObject(box);
        sendSystemMessage(player, "You received the complete " + set.getString("label") + " set.", null);
    }
}
