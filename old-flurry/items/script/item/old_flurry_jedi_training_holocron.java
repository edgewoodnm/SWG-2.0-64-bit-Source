package script.item;

import script.library.elder_jedi;
import script.library.utils;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;

public class old_flurry_jedi_training_holocron extends script.base_script
{
    private static final int TRAINING_CAP = 80000000;
    private static final String RESERVE = "oldFlurry.jediTrainingHolocron.reserve";

    private boolean inInventory(obj_id self, obj_id player) throws InterruptedException
    {
        if (!isIdValid(player) || !isPlayer(player))
            return false;
        obj_id inventory = utils.getInventoryContainer(player);
        return isIdValid(inventory) && inventory.equals(getContainedBy(self));
    }

    private int reserve(obj_id self) throws InterruptedException
    {
        if (hasObjVar(self, RESERVE))
            return getIntObjVar(self, RESERVE);
        int total = 0;
        for (int cost : dataTableGetIntColumn(elder_jedi.SKILLS, "xp_cost"))
            total += Math.max(0, cost);
        return total;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inInventory(self, player))
            menu.addRootMenu(menu_info_types.SERVER_MENU1,
                new string_id("old_flurry_jedi_training_holocron", "draw_xp"));
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int selected) throws InterruptedException
    {
        if (selected != menu_info_types.SERVER_MENU1 || !inInventory(self, player)
            || isDead(player) || isIncapacitated(player))
            return SCRIPT_CONTINUE;
        if (!elder_jedi.active(player))
        {
            sendSystemMessage(player, "Only an Elder Jedi can draw training experience from this holocron.", "");
            return SCRIPT_CONTINUE;
        }
        int before = getExperiencePoints(player, elder_jedi.XP);
        int remaining = reserve(self);
        int requested = Math.min(remaining, Math.max(0, TRAINING_CAP - before));
        if (requested <= 0)
        {
            sendSystemMessage(player, "Spend some Elder Jedi training XP before drawing more.", "");
            return SCRIPT_CONTINUE;
        }
        // Debit only XP observed in the pool, including a partial native grant.
        elder_jedi.grantTrainingXp(player, requested);
        int granted = Math.min(requested, Math.max(0, getExperiencePoints(player, elder_jedi.XP) - before));
        if (granted == 0)
            return SCRIPT_CONTINUE;
        remaining -= granted;
        setObjVar(self, RESERVE, remaining);
        sendSystemMessage(player, "Drew " + granted + " Elder Jedi training XP. Reserve remaining: " + remaining + ".", "");
        if (remaining == 0)
            destroyObject(self);
        return SCRIPT_CONTINUE;
    }
}
