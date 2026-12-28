package script.library;

import script.*;

/** No real control device is created or transferred in the private driver trial. */
public final class callable {
    private callable() {}
    public static obj_id getCallableCD(obj_id id) {
        return World.get(id)==null ? null : World.get(id).control;
    }
    public static boolean setCallableCD(obj_id id,obj_id device) {
        if (!World.privateBike(id) || device!=id)
            throw new AssertionError("only the new Swoop may serve as its own control device");
        World.get(id).control=device;
        World.get(id).objVars.put("pet.controlDevice",device);
        return true;
    }
}
