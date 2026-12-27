package script.old_flurry;

import script.dictionary;
import script.obj_id;
import script.library.buff;
import script.library.money;
import script.library.utils;

public class medic_buff_delivery extends script.base_script
{
    private static final String[] BUFFS = {
        "of_station_medic_health", "of_station_medic_action", "of_station_medic_strength",
        "of_station_medic_agility", "of_station_medic_precision", "of_station_medic_block",
        "of_station_medic_dodge"
    };

    public int requestMedicBuffPayment(obj_id self, dictionary payment) throws InterruptedException
    {
        obj_id station = utils.getObjIdScriptVar(self, medic_buff_station.PENDING);
        if (!medic_buff_station.canUse(station, self) || !canApplyPackage(self) ||
                !money.pay(self, money.ACCT_DISPENSER, medic_buff_station.PRICE,
                        "onMedicBuffPaid", payment, false))
        {
            utils.removeScriptVar(self, medic_buff_station.PENDING);
            sendSystemMessage(self, "The station could not start the purchase.", null);
        }
        return SCRIPT_CONTINUE;
    }

    public int onMedicBuffPaid(obj_id self, dictionary payment) throws InterruptedException
    {
        try
        {
            if (payment.getInt(money.DICT_CODE) != money.RET_SUCCESS)
            {
                sendSystemMessage(self, "You need 2,500 credits to buy the Medic buffs.", null);
                return SCRIPT_CONTINUE;
            }

            obj_id station = utils.getObjIdScriptVar(self, medic_buff_station.PENDING);
            if (!medic_buff_station.canUse(station, self) || !canApplyPackage(self))
            {
                refund(self);
                return SCRIPT_CONTINUE;
            }

            int applied = 0;
            for (String effect : BUFFS)
            {
                if (buff.applyBuff(self, effect))
                    applied++;
            }
            if (applied == BUFFS.length)
                sendSystemMessage(self, "All seven Medic buffs applied for six hours.", null);
            else
                refund(self);
            return SCRIPT_CONTINUE;
        }
        finally
        {
            utils.removeScriptVar(self, medic_buff_station.PENDING);
        }
    }

    private boolean canApplyPackage(obj_id player) throws InterruptedException
    {
        for (String effect : BUFFS)
        {
            if (!buff.canApplyBuff(player, getStringCrc(effect)))
                return false;
        }
        return true;
    }

    private void refund(obj_id player) throws InterruptedException
    {
        if (money.bankTo(money.ACCT_DISPENSER, player, medic_buff_station.PRICE))
            sendSystemMessage(player, "The full buff package could not be applied. A 2,500-credit bank refund was requested.", null);
        else
            CustomerServiceLog("medic_buff_station", "Unable to refund " + player + " 2500 credits.");
    }
}
