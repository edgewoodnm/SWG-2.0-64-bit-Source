package script.terminal;

import script.*;
import script.library.combat;
import script.library.sui;
import script.library.travel;
import script.library.utils;

public class old_flurry_itv extends terminal_travel_instant
{
    private static final int SLOTS = 10;
    private static final String SHIP = "object/tangible/terminal/old_flurry_itv.iff";
    public static final String IMPERIAL_SHIP = "object/tangible/terminal/imperial_star_fighter_itv.iff";
    public static final String IMPERIAL_DEED = "object/tangible/deed/vehicle_deed/imperial_star_fighter_itv_deed.iff";
    public static final String IMPERIAL_COMMAND = "callforimperialstarfighteritv";
    public static final String IMPERIAL_NAME = "Imperial Star Fighter ITV";
    private static final String KEY = "old_flurry_itv";
    public static final String CALL_COMMAND = "callforoldflurryitv";
    private static final String SLOT = KEY + ".slot";

    private boolean isShip(obj_id self) throws InterruptedException
    {
        String template = getTemplateName(self);
        return SHIP.equals(template) || IMPERIAL_SHIP.equals(template);
    }

    private boolean isImperial(obj_id self) throws InterruptedException
    {
        String template = getTemplateName(self);
        return IMPERIAL_SHIP.equals(template) || IMPERIAL_DEED.equals(template);
    }

    private boolean ownsShip(obj_id self, obj_id player) throws InterruptedException
    {
        return isIdValid(player) && player.equals(utils.getObjIdScriptVar(self, "playerOwner"))
            && getDistance(self, player) <= 24.0f;
    }

    private boolean inInventory(obj_id self, obj_id player) throws InterruptedException
    {
        obj_id inventory = getObjectInSlot(player, "inventory");
        return isIdValid(inventory) && inventory.equals(getContainedBy(self));
    }

    private boolean canUse(obj_id player) throws InterruptedException
    {
        location here = getLocation(player);
        return here != null && !isIdValid(here.cell) && !isSpaceScene()
            && !isIdValid(getMountId(player)) && !combat.isInCombat(player)
            && !isDead(player) && !isIncapacitated(player) && !travel.isTravelBlocked(player, false);
    }

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        if (isShip(self))
        {
            return super.OnInitialize(self);
        }
        setName(self, isImperial(self) ? IMPERIAL_NAME + " Deed" : "Old Flurry ITV Deed");
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (isShip(self))
        {
            if (ownsShip(self, player))
            {
                menu.addRootMenu(menu_info_types.SERVER_MENU8, new string_id("tcg", "manage_locations"));
                menu.addRootMenu(menu_info_types.SERVER_MENU9, new string_id("tcg", "travel_locations"));
            }
        }
        else if (inInventory(self, player))
        {
            menu.addRootMenu(menu_info_types.ITEM_USE, new string_id("item_n", "instant_travel_terminal_learn"));
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException
    {
        if (!isShip(self))
        {
            if (item != menu_info_types.ITEM_USE || !inInventory(self, player))
            {
                return SCRIPT_CONTINUE;
            }
            String command = isImperial(self) ? IMPERIAL_COMMAND : CALL_COMMAND;
            if (hasCommand(player, command))
            {
                sendSystemMessage(player, "This character already knows this pickup command.", null);
                return SCRIPT_CONTINUE;
            }
            String caller = "player.old_flurry_itv_call";
            if (!hasScript(player, caller))
            {
                attachScript(player, caller);
            }
            if (hasScript(player, caller))
            {
                grantCommand(player, command);
            }
            if (hasCommand(player, command))
            {
                sendSystemMessage(player, "Your pickup command is now in the Other tab of your Command Browser.", null);
                destroyObject(self);
            }
            return SCRIPT_CONTINUE;
        }
        if (!ownsShip(self, player) || !canUse(player))
        {
            return SCRIPT_CONTINUE;
        }
        if (item == menu_info_types.SERVER_MENU8 || item == menu_info_types.SERVER_MENU9)
        {
            String[] rows = new String[SLOTS];
            for (int i = 0; i < rows.length; i++)
            {
                String name = getStringObjVar(player, slot(self, i) + ".name");
                rows[i] = (i + 1) + ". " + (name == null ? "Empty" : name);
            }
            boolean save = item == menu_info_types.SERVER_MENU8;
            sui.listbox(self, player, save ? "Choose a slot to save or replace." : "Choose a saved destination.",
                sui.OK_CANCEL, isImperial(self) ? IMPERIAL_NAME : "Old Flurry ITV", rows, save ? "chooseSaveSlot" : "travel", true, true);
        }
        return SCRIPT_CONTINUE;
    }

    private String slot(obj_id self, int index) throws InterruptedException
    {
        return (isImperial(self) ? "imperial_star_fighter_itv" : KEY) + ".destinations." + index;
    }

    private boolean validSelection(obj_id self, obj_id player, dictionary params) throws InterruptedException
    {
        return sui.getIntButtonPressed(params) == sui.BP_OK && ownsShip(self, player) && canUse(player);
    }

    public int chooseSaveSlot(obj_id self, dictionary params) throws InterruptedException
    {
        obj_id player = sui.getPlayerId(params);
        int index = sui.getListboxSelectedRow(params);
        if (validSelection(self, player, params) && index >= 0 && index < SLOTS)
        {
            utils.setScriptVar(self, SLOT, index);
            sui.filteredInputbox(self, player, "Name this destination.", isImperial(self) ? IMPERIAL_NAME : "Old Flurry ITV", "save", "");
        }
        return SCRIPT_CONTINUE;
    }

    public int save(obj_id self, dictionary params) throws InterruptedException
    {
        obj_id player = sui.getPlayerId(params);
        if (!validSelection(self, player, params) || !utils.hasScriptVar(self, SLOT))
        {
            return SCRIPT_CONTINUE;
        }
        int index = utils.getIntScriptVar(self, SLOT);
        utils.removeScriptVar(self, SLOT);
        String name = sui.getInputBoxText(params);
        if (name != null && !name.trim().isEmpty() && name.trim().length() <= 40)
        {
            String key = slot(self, index);
            setObjVar(player, key + ".location", getLocation(player));
            setObjVar(player, key + ".name", name.trim());
            sendSystemMessage(player, "Destination saved in slot " + (index + 1) + ".", null);
        }
        return SCRIPT_CONTINUE;
    }

    public int travel(obj_id self, dictionary params) throws InterruptedException
    {
        obj_id player = sui.getPlayerId(params);
        int index = sui.getListboxSelectedRow(params);
        if (!validSelection(self, player, params) || index < 0 || index >= SLOTS)
        {
            return SCRIPT_CONTINUE;
        }
        location destination = getLocationObjVar(player, slot(self, index) + ".location");
        if (destination == null || destination.area == null || isIdValid(destination.cell))
        {
            sendSystemMessage(player, "This slot has no outdoor destination.", null);
            return SCRIPT_CONTINUE;
        }
        warpPlayer(player, destination.area, destination.x, destination.y, destination.z,
            null, 0, 0, 0, "", false);
        return cleanupShip(self, null);
    }
}
