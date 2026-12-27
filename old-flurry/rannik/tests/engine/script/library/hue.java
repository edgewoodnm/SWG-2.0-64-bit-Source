package script.library;
import script.*;
public class hue {
    public static boolean setColor(obj_id p,int channel,int paint){
        World.get(p).vars.put("color"+channel,paint);
        return true;
    }
}
