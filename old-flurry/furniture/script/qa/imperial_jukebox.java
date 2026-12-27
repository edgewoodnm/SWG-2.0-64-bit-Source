package script.qa;

import script.*;
import script.library.*;

public class imperial_jukebox extends script.base_script
{
    private static final String TABLE = "datatables/old_flurry/imperial_jukebox_tracks.iff";
    private static final String STOP_SOUND = "sound/imperial_crawl_tv_off.snd";

    private boolean inRange(obj_id self, obj_id player) throws InterruptedException
    {
        if (!isIdValid(player) || !isPlayer(player) || !isPlayerConnected(player))
            return false;
        location device = getLocation(self);
        location listener = getLocation(player);
        return device != null && listener != null && isIdValid(device.cell)
            && device.cell.equals(getContainedBy(self)) && device.cell.equals(listener.cell)
            && getDistance(self, player) <= 12.0f;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (inRange(self, player))
        {
            menu.addRootMenu(menu_info_types.SERVER_MENU1, new string_id("imperial_additions", "browse_music"));
            menu.addRootMenu(menu_info_types.SERVER_MENU2, new string_id("imperial_additions", "stop_music"));
        }
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int option) throws InterruptedException
    {
        if (!inRange(self, player))
            return SCRIPT_CONTINUE;
        if (option == menu_info_types.SERVER_MENU2)
            play2dNonLoopingSound(player, STOP_SOUND);
        else if (option == menu_info_types.SERVER_MENU1)
        {
            int count = dataTableGetNumRows(TABLE);
            if (count <= 0)
                return SCRIPT_CONTINUE;
            String[] titles = new String[count];
            for (int i = 0; i < count; i++)
                titles[i] = dataTableGetString(TABLE, i, "title");
            sui.listbox(self, player, "Select a track to play on your client.", sui.OK_CANCEL,
                "Imperial Jukebox", titles, "onTrackSelected", true, false);
        }
        return SCRIPT_CONTINUE;
    }

    public int onTrackSelected(obj_id self, dictionary params) throws InterruptedException
    {
        if (params == null || sui.getIntButtonPressed(params) != sui.BP_OK)
            return SCRIPT_CONTINUE;
        obj_id player = sui.getPlayerId(params);
        int row = sui.getListboxSelectedRow(params);
        if (inRange(self, player) && row >= 0 && row < dataTableGetNumRows(TABLE))
            play2dNonLoopingSound(player, dataTableGetString(TABLE, row, "sound"));
        return SCRIPT_CONTINUE;
    }
}
