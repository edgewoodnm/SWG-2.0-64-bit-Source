package script.qa;

import script.*;
import script.library.utils;

public class imperial_lounge_couch extends script.base_script
{
    private static final String MARKER = "object/tangible/furniture/old_flurry/imperial_lounge_seat_anchor.iff";
    private static final String KEY = "oldFlurry.lounge.";
    private static final float[] OFFSETS = {-.78f, 0f, .78f};
    private static final int[] MENU = {menu_info_types.SERVER_MENU1, menu_info_types.SERVER_MENU2, menu_info_types.SERVER_MENU3};
    private static final String[] LABELS = {"sit_left", "sit_middle", "sit_right"};

    private location placed(obj_id couch) throws InterruptedException
    {
        location at = getLocation(couch);
        if (at == null || !isIdValid(at.cell) || !at.cell.equals(getContainedBy(couch)))
            return null;
        return at;
    }

    private boolean allowed(obj_id couch, obj_id player) throws InterruptedException
    {
        if (!isIdValid(player) || !isPlayer(player) || !isPlayerConnected(player))
            return false;
        location here = placed(couch);
        location user = getLocation(player);
        return here != null && user != null && here.cell.equals(user.cell) && getDistance(couch, player) <= 2.4f;
    }

    private location seatLocation(location couch, float yaw, int index)
    {
        double angle = Math.toRadians(yaw);
        float x = OFFSETS[index];
        float z = -.50f;
        return new location(couch.x + (float)(x * Math.cos(angle) + z * Math.sin(angle)),
            couch.y + .10f, couch.z + (float)(z * Math.cos(angle) - x * Math.sin(angle)), couch.area, couch.cell);
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException
    {
        if (allowed(self, player))
            for (int i = 0; i < MENU.length; ++i)
                menu.addRootMenu(MENU[i], new string_id("imperial_lounge", LABELS[i]));
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int selected) throws InterruptedException
    {
        if (!allowed(self, player))
            return SCRIPT_CONTINUE;
        int seat = -1;
        for (int i = 0; i < MENU.length; ++i)
            if (selected == MENU[i]) seat = i;
        if (seat < 0)
            return SCRIPT_CONTINUE;
        location at = placed(self);
        float yaw = getYaw(self);
        location spot = seatLocation(at, yaw, seat);
        location user = getLocation(player);
        float dx = user.x - spot.x, dy = user.y - spot.y, dz = user.z - spot.z;
        if (dx*dx + dy*dy + dz*dz > 4.0f)
        {
            sendSystemMessage(player, "Move closer to that cushion.", null);
            return SCRIPT_CONTINUE;
        }
        if (occupied(self, seat, player))
        {
            sendSystemMessage(player, "That cushion is occupied.", null);
            return SCRIPT_CONTINUE;
        }
        obj_id marker = utils.getObjIdScriptVar(self, KEY + "marker." + seat);
        if (!isIdValid(marker) || !exists(marker))
        {
            marker = createObject(MARKER, spot);
            if (!isIdValid(marker) || !exists(marker))
            {
                sendSystemMessage(player, "The couch could not create its seat marker.", null);
                return SCRIPT_CONTINUE;
            }
            utils.setScriptVar(self, KEY + "marker." + seat, marker);
        }
        else if (getDistance(marker, self) > 1.5f || !spot.cell.equals(getLocation(marker).cell))
        {
            clearSeat(self, seat);
            return SCRIPT_CONTINUE;
        }
        setLocation(marker, spot);
        setYaw(marker, yaw);
        utils.setScriptVar(self, KEY + "occupant." + seat, player);
        utils.setScriptVar(self, KEY + "reserved." + seat, getGameTime() + 5);
        dictionary request = new dictionary();
        request.put("player", player);
        request.put("seat", seat);
        messageTo(self, "finishSeatRequest", request, 1.0f, false);
        if (!utils.hasScriptVar(self, KEY + "checking"))
        {
            utils.setScriptVar(self, KEY + "checking", 1);
            messageTo(self, "maintainSeats", null, 5, false);
        }
        return SCRIPT_CONTINUE;
    }

    public int finishSeatRequest(obj_id self, dictionary request) throws InterruptedException
    {
        int seat = request.getInt("seat");
        obj_id player = request.getObjId("player");
        obj_id reserved = utils.getObjIdScriptVar(self, KEY + "occupant." + seat);
        if (!isIdValid(player) || !player.equals(reserved))
            return SCRIPT_CONTINUE;
        obj_id marker = utils.getObjIdScriptVar(self, KEY + "marker." + seat);
        if (!allowed(self, player) || !isIdValid(marker) || !exists(marker))
        {
            clearSeat(self, seat);
            return SCRIPT_CONTINUE;
        }
        location spot = getLocation(marker);
        location user = getLocation(player);
        float dx = user.x - spot.x, dy = user.y - spot.y, dz = user.z - spot.z;
        if (!user.cell.equals(spot.cell) || dx*dx + dy*dy + dz*dz > 4.0f)
        {
            sendSystemMessage(player, "Move closer to that cushion.", null);
            clearSeat(self, seat);
            return SCRIPT_CONTINUE;
        }
        String params = spot.x + "," + spot.y + "," + spot.z + "," + spot.cell;
        if (!queueCommand(player, getStringCrc("sitserver"), null, params, COMMAND_PRIORITY_IMMEDIATE))
        {
            sendSystemMessage(player, "The couch could not start the sit command.", null);
            clearSeat(self, seat);
        }
        return SCRIPT_CONTINUE;
    }

    private boolean occupied(obj_id couch, int seat, obj_id requesting) throws InterruptedException
    {
        obj_id player = utils.getObjIdScriptVar(couch, KEY + "occupant." + seat);
        obj_id marker = utils.getObjIdScriptVar(couch, KEY + "marker." + seat);
        if (!isIdValid(player) || !exists(player) || !isPlayerConnected(player) || player.equals(requesting))
            return false;
        if (getGameTime() < utils.getIntScriptVar(couch, KEY + "reserved." + seat))
            return true;
        return isIdValid(marker) && exists(marker) && getDistance(player, marker) < .45f
            && getPosture(player) == POSTURE_SITTING;
    }

    public int maintainSeats(obj_id self, dictionary params) throws InterruptedException
    {
        boolean active = false;
        location at = placed(self);
        for (int i = 0; i < OFFSETS.length; ++i)
        {
            obj_id marker = utils.getObjIdScriptVar(self, KEY + "marker." + i);
            if (at != null && isIdValid(marker) && exists(marker)
                && occupied(self, i, null) && at.cell.equals(getLocation(marker).cell))
            {
                location expected = seatLocation(at, getYaw(self), i);
                location actual = getLocation(marker);
                if (Math.abs(expected.x - actual.x) < .05f && Math.abs(expected.y - actual.y) < .05f
                    && Math.abs(expected.z - actual.z) < .05f)
                {
                    active = true;
                    continue;
                }
            }
            clearSeat(self, i);
        }
        if (active)
            messageTo(self, "maintainSeats", null, 5, false);
        else
            utils.removeScriptVar(self, KEY + "checking");
        return SCRIPT_CONTINUE;
    }

    public int OnTransferred(obj_id self, obj_id from, obj_id to, obj_id actor) throws InterruptedException
    {
        clearSeats(self);
        return SCRIPT_CONTINUE;
    }

    public int OnDestroy(obj_id self) throws InterruptedException
    {
        clearSeats(self);
        return SCRIPT_CONTINUE;
    }

    private void clearSeats(obj_id self) throws InterruptedException
    {
        for (int i = 0; i < OFFSETS.length; ++i)
            clearSeat(self, i);
    }

    private void clearSeat(obj_id self, int seat) throws InterruptedException
    {
        obj_id marker = utils.getObjIdScriptVar(self, KEY + "marker." + seat);
        if (isIdValid(marker) && exists(marker) && MARKER.equals(getTemplateName(marker)))
            destroyObject(marker);
        utils.removeScriptVar(self, KEY + "marker." + seat);
        utils.removeScriptVar(self, KEY + "occupant." + seat);
        utils.removeScriptVar(self, KEY + "reserved." + seat);
    }
}
