package script.old_flurry;

import script.dictionary;
import script.obj_id;
import script.library.money;
import script.library.static_item;
import script.library.utils;

public class officer_supply_delivery extends script.base_script
{
    private static final String SCRIPT = "old_flurry.officer_supply_delivery";
    private static final int EXTRA_CHARGES = 76;

    public int requestOfficerSupplyPayment(obj_id self, dictionary payment) throws InterruptedException
    {
        if (!utils.hasScriptVar(self, officer_supply_console.PENDING))
            return SCRIPT_CONTINUE;
        if (!money.pay(self, money.ACCT_DISPENSER, officer_supply_console.PRICE,
                "onOfficerSupplyPaid", payment, false))
        {
            finish(self);
            sendSystemMessage(self, "The console could not start the purchase.", null);
        }
        return SCRIPT_CONTINUE;
    }

    public int onOfficerSupplyPaid(obj_id self, dictionary payment) throws InterruptedException
    {
        if (payment.getInt(money.DICT_CODE) != money.RET_SUCCESS)
        {
            sendSystemMessage(self, "You need 2,500 credits to buy a stack.", null);
        }
        else
        {
            obj_id inventory = utils.getInventoryContainer(self);
            obj_id item = isIdValid(inventory) && getVolumeFree(inventory) > 0
                    ? static_item.createNewItemFunction(payment.getString("officerConsoleItem"), inventory, EXTRA_CHARGES)
                    : null;
            if (isIdValid(item))
                sendSystemMessage(self, "80 supplies were added to your inventory for 2,500 credits.", null);
            else if (money.bankTo(money.ACCT_DISPENSER, self, officer_supply_console.PRICE))
                sendSystemMessage(self, "Supply delivery failed. A 2,500-credit bank refund was requested.", null);
            else
                CustomerServiceLog("officer_supply_console", "Unable to refund " + self + " 2500 credits.");
        }
        finish(self);
        return SCRIPT_CONTINUE;
    }

    private void finish(obj_id self) throws InterruptedException
    {
        utils.removeScriptVar(self, officer_supply_console.PENDING);
        detachScript(self, SCRIPT);
    }
}
