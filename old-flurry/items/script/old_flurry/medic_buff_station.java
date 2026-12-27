package script.old_flurry;

import script.dictionary;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;
import script.library.utils;

public class medic_buff_station extends script.base_script
{
    static final int PRICE = 2500;
    static final String PENDING = "oldFlurry.medicBuffStation.pending";
    private static final String DELIVERY = "old_flurry.medic_buff_delivery";
    private static final int BUY = menu_info_types.SERVER_MENU1;

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        setName(self, "Medic Buff Station");
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (isPlayer(player) && getDistance(self, player) <= 8.0f)
            menu.addRootMenu(BUY, new string_id("old_flurry_medic_buff_station", "buy_buffs"));
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int choice) throws InterruptedException
    {
        if (choice != BUY || !canUse(self, player) || utils.hasScriptVar(player, PENDING))
            return SCRIPT_CONTINUE;

        utils.setScriptVar(player, PENDING, self);
        if (!hasScript(player, DELIVERY))
            attachScript(player, DELIVERY);
        if (!messageTo(player, "requestMedicBuffPayment", new dictionary(), 0.0f, false))
        {
            utils.removeScriptVar(player, PENDING);
            sendSystemMessage(player, "The station could not start the purchase.", null);
        }
        return SCRIPT_CONTINUE;
    }

    public static boolean canUse(obj_id station, obj_id player) throws InterruptedException
    {
        return isIdValid(station) && exists(station) && isPlayer(player) && isPlayerConnected(player)
                && !isDead(player) && !isIncapacitated(player) && getDistance(station, player) <= 8.0f;
    }
}
