package script.old_flurry;

import script.dictionary;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;
import script.library.money;
import script.library.static_item;
import script.library.utils;

public class officer_supply_console extends script.base_script
{
    static final int PRICE = 2500;
    static final String PENDING = "oldFlurry.officerConsole.pending";
    private static final int[] TAC_LEVELS = {22, 30, 44, 58, 72, 86};
    private static final int[] STIM_LEVELS = {18, 30, 44, 58, 72, 86};
    private static final int TAC = menu_info_types.SERVER_MENU1;
    private static final int STIM = menu_info_types.SERVER_MENU2;

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        setName(self, "Officer Supply Console");
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (isPlayer(player) && getDistance(self, player) <= 8.0f)
        {
            menu.addRootMenu(TAC, new string_id("old_flurry_officer_console", "buy_tacs"));
            menu.addRootMenu(STIM, new string_id("old_flurry_officer_console", "buy_stims"));
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int choice) throws InterruptedException
    {
        if ((choice != TAC && choice != STIM) || !isPlayer(player) || !isPlayerConnected(player) ||
                getDistance(self, player) > 8.0f || isDead(player) || isIncapacitated(player))
            return SCRIPT_CONTINUE;
        if (utils.hasScriptVar(player, PENDING))
            return SCRIPT_CONTINUE;
        int[] levels = choice == TAC ? TAC_LEVELS : STIM_LEVELS;
        int tier = levels.length;
        while (tier > 0 && getLevel(player) < levels[tier - 1])
            tier--;
        if (tier == 0)
        {
            sendSystemMessage(player, "You must be level " + levels[0] + " to buy that supply.", null);
            return SCRIPT_CONTINUE;
        }
        obj_id inventory = utils.getInventoryContainer(player);
        if (!isIdValid(inventory) || getVolumeFree(inventory) < 1)
        {
            sendSystemMessage(player, "Free an inventory slot before purchasing supplies.", null);
            return SCRIPT_CONTINUE;
        }
        String item = (choice == TAC ? "item_off_temp_tactical_buff_02_0" : "item_off_temp_stimpack_02_0") + tier;
        dictionary payment = new dictionary();
        payment.put("officerConsoleItem", item);
        utils.setScriptVar(player, PENDING, self);
        if (!hasScript(player, "old_flurry.officer_supply_delivery"))
            attachScript(player, "old_flurry.officer_supply_delivery");
        if (!messageTo(player, "requestOfficerSupplyPayment", payment, 0.0f, false))
        {
            utils.removeScriptVar(player, PENDING);
            sendSystemMessage(player, "The console could not start the purchase.", null);
        }
        return SCRIPT_CONTINUE;
    }
}
