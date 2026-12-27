package script.item;

import script.library.groundquests;
import script.library.instance;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;

public class old_flurry_access_scroll extends script.base_script
{
    private String instanceKey(obj_id scroll) throws InterruptedException
    {
        String item = getStaticItemName(scroll);
        if ("item_old_flurry_scroll_tusken_king".equals(item))
            return "heroic_tusken_army";
        if ("item_old_flurry_scroll_imperial_star_destroyer".equals(item))
            return "heroic_star_destroyer";
        if ("item_old_flurry_scroll_exar_kun".equals(item))
            return "heroic_exar_kun";
        if ("item_old_flurry_scroll_ig88".equals(item))
            return "heroic_ig88";
        if ("item_old_flurry_scroll_axkva_min".equals(item))
            return "heroic_axkva_min";
        if ("item_old_flurry_scroll_uplink_cave".equals(item))
            return "uplink_cave";
        if ("item_old_flurry_scroll_old_republic_facility".equals(item))
            return "old_republic_facility";
        if ("item_old_flurry_scroll_decrepit_droid_factory".equals(item))
            return "decrepit_droid_factory";
        if ("item_old_flurry_scroll_working_droid_factory".equals(item))
            return "working_droid_factory";
        return null;
    }

    private boolean inInventory(obj_id self, obj_id player) throws InterruptedException
    {
        obj_id inventory = utils.getInventoryContainer(player);
        return isIdValid(inventory) && inventory.equals(getContainedBy(self));
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inInventory(self, player))
            menu.addRootMenu(menu_info_types.SERVER_MENU1, new string_id("old_flurry_unlock_scroll", "redeem_access"));
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int selected) throws InterruptedException
    {
        if (selected != menu_info_types.SERVER_MENU1 || !inInventory(self, player)
            || isDead(player) || isIncapacitated(player))
            return SCRIPT_CONTINUE;

        if ("item_old_flurry_scroll_trials_of_obi_wan".equals(getStaticItemName(self)))
        {
            startObiWanTrial(self, player);
            return SCRIPT_CONTINUE;
        }
        String key = instanceKey(self);
        if (key == null)
            return SCRIPT_CONTINUE;
        if (instance.isFlaggedForInstance(player, key))
        {
            sendSystemMessage(player, "This encounter is already unlocked on this character.", "");
            return SCRIPT_CONTINUE;
        }

        instance.flagPlayerForInstance(player, key);
        if (!instance.isFlaggedForInstance(player, key))
        {
            sendSystemMessage(player, "The scroll could not unlock this encounter.", "");
            return SCRIPT_CONTINUE;
        }

        consume(self);
        sendSystemMessage(player, "Encounter access unlocked for this character.", "");
        return SCRIPT_CONTINUE;
    }

    private void startObiWanTrial(obj_id self, obj_id player) throws InterruptedException
    {
        String quest = "som_kenobi_main_quest_1";
        if (groundquests.isQuestActiveOrComplete(player, quest)
            || groundquests.isQuestActiveOrComplete(player, "som_kenobi_main_quest_3")
            || groundquests.isQuestActiveOrComplete(player, "som_kenobi_main_quest_3_b"))
        {
            sendSystemMessage(player, "This character has already started the Trials of Obi-Wan.", "");
            return;
        }
        groundquests.grantQuest(player, quest);
        if (!groundquests.isQuestActive(player, quest))
        {
            sendSystemMessage(player, "The scroll could not start the Trials of Obi-Wan.", "");
            return;
        }
        consume(self);
        sendSystemMessage(player, "The Trials of Obi-Wan have been added to your journal.", "");
    }

    private void consume(obj_id self) throws InterruptedException
    {
        int count = getCount(self);
        if (count > 1)
            setCount(self, count - 1);
        else
            destroyObject(self);
    }
}
