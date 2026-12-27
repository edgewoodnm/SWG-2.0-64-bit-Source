package script.item;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashSet;
import java.util.Set;
import script.base_script;
import script.dictionary;
import script.menu_info;
import script.menu_info_types;
import script.obj_id;
import script.string_id;
import script.library.static_item;
import script.library.sui;
import script.library.trial;
import script.library.utils;

public class old_flurry_token_box extends base_script
{
    private static final String TEXT = "old_flurry_token_box";
    private static final String BALANCES = "oldFlurry.tokenBox.balance.";
    private static final String PAGE = "oldFlurry.tokenBox.withdrawPage";
    private static final String[] EXTRA_CURRENCY = {
        "item_hoth_coin_01_01", "item_event_halloween_coin",
        "item_event_lifeday_rebel_token", "item_event_lifeday_imperial_token",
        "item_empire_day_imperial_token", "item_empire_day_rebel_token",
        "item_event_loveday_chak_heart", "item_old_flurry_mission_token"
    };

    private Set<String> currencies()
    {
        Set<String> ids = new LinkedHashSet<>(Arrays.asList(trial.HEROIC_TOKENS));
        ids.addAll(Arrays.asList(EXTRA_CURRENCY));
        return ids;
    }

    private boolean ownsBox(obj_id box, obj_id player) throws InterruptedException
    {
        if (!isIdValid(player) || !isPlayer(player) || isDead(player) || isIncapacitated(player))
            return false;
        obj_id inventory = utils.getInventoryContainer(player);
        return isIdValid(inventory) && inventory.equals(getContainedBy(box));
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (ownsBox(self, player))
        {
            menu.addRootMenu(menu_info_types.SERVER_MENU1, new string_id(TEXT, "deposit"));
            int parent = menu.addRootMenu(menu_info_types.SERVER_MENU2, new string_id(TEXT, "withdraw"));
            menu.addSubMenu(parent, menu_info_types.SERVER_MENU3, new string_id(TEXT, "withdraw_stack"));
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int option) throws InterruptedException
    {
        if (!ownsBox(self, player))
            return SCRIPT_CONTINUE;
        if (option == menu_info_types.SERVER_MENU1)
            deposit(self, player);
        else if (option == menu_info_types.SERVER_MENU2)
            showBalances(self, player, false);
        else if (option == menu_info_types.SERVER_MENU3)
            showBalances(self, player, true);
        return SCRIPT_CONTINUE;
    }

    public int OnGetAttributes(obj_id self, obj_id player, String[] names, String[] attributes)
        throws InterruptedException
    {
        int index = 0;
        for (String id : currencies())
        {
            int balance = getIntObjVar(self, BALANCES + id);
            if (balance <= 0)
                continue;
            while (index < names.length && names[index] != null && !names[index].isEmpty())
                index++;
            if (index >= names.length)
                break;
            names[index] = utils.packStringId(new string_id("static_item_n", id));
            attributes[index++] = Integer.toString(balance);
        }
        return SCRIPT_CONTINUE;
    }

    private void deposit(obj_id box, obj_id player) throws InterruptedException
    {
        obj_id inventory = utils.getInventoryContainer(player);
        obj_id[] contents = getContents(inventory);
        Set<String> supported = currencies();
        long total = 0;
        if (contents != null)
        {
            for (obj_id item : contents)
            {
                if (!isIdValid(item) || !exists(item) || !inventory.equals(getContainedBy(item)))
                    continue;
                String id = getStaticItemName(item);
                if (!supported.contains(id))
                    continue;
                String key = BALANCES + id;
                int prior = getIntObjVar(box, key);
                int amount = Math.max(1, getCount(item));
                if (prior < 0 || amount > Integer.MAX_VALUE - prior || !setObjVar(box, key, prior + amount))
                    continue;
                if (destroyObject(item))
                    total += amount;
                else
                    setObjVar(box, key, prior);
            }
        }
        sendSystemMessage(player, total == 0 ? "No supported tokens found directly in your inventory."
            : "Deposited " + total + " tokens.", null);
    }

    private void showBalances(obj_id box, obj_id player, boolean stack) throws InterruptedException
    {
        ArrayList<String> rows = new ArrayList<>();
        for (String id : currencies())
        {
            int balance = getIntObjVar(box, BALANCES + id);
            rows.add(utils.packStringId(new string_id("static_item_n", id)) + " (" + balance + ")");
        }
        if (sui.hasPid(player, PAGE))
            forceCloseSUIPage(sui.getPid(player, PAGE));
        int page = sui.listbox(box, player, stack ? "Choose up to 500 tokens to withdraw."
            : "Choose one token to withdraw.", rows.toArray(new String[0]),
            stack ? "withdrawStack" : "withdrawOne");
        if (page >= 0)
            sui.setPid(player, page, PAGE);
    }

    public int withdrawOne(obj_id self, dictionary params) throws InterruptedException
    {
        return withdraw(self, params, 1);
    }

    public int withdrawStack(obj_id self, dictionary params) throws InterruptedException
    {
        return withdraw(self, params, 500);
    }

    private int withdraw(obj_id box, dictionary params, int limit) throws InterruptedException
    {
        obj_id player = sui.getPlayerId(params);
        if (!ownsBox(box, player) || !sui.hasPid(player, PAGE)
            || params.getInt("pageId") != sui.getPid(player, PAGE))
            return SCRIPT_CONTINUE;
        sui.removePid(player, PAGE);
        String[] ids = currencies().toArray(new String[0]);
        int row = sui.getListboxSelectedRow(params);
        if (sui.getIntButtonPressed(params) != sui.BP_OK || row < 0 || row >= ids.length)
            return SCRIPT_CONTINUE;
        String id = ids[row];
        String key = BALANCES + id;
        int prior = getIntObjVar(box, key);
        int amount = Math.min(prior, limit);
        if (amount <= 0 || !setObjVar(box, key, prior - amount))
            return SCRIPT_CONTINUE;
        obj_id inventory = utils.getInventoryContainer(player);
        obj_id item = static_item.createNewItemFunction(id, inventory);
        if (!isIdValid(item) || !exists(item) || !inventory.equals(getContainedBy(item))
            || !setCount(item, amount))
        {
            if (isIdValid(item) && exists(item))
                destroyObject(item);
            setObjVar(box, key, prior);
            sendSystemMessage(player, "Could not withdraw tokens. Check your inventory space.", null);
            return SCRIPT_CONTINUE;
        }
        sendSystemMessage(player, "Withdrew " + amount + " tokens.", null);
        return SCRIPT_CONTINUE;
    }
}
