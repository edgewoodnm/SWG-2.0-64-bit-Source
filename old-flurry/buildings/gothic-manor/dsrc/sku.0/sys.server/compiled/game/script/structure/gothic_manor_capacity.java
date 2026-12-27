package script.structure;

import script.obj_id;

public class gothic_manor_capacity extends script.base_script
{
    public int OnAttach(obj_id self) throws InterruptedException
    {
        return OnInitialize(self);
    }

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        if ("object/building/player/player_house_gothic_manor.iff".equals(getTemplateName(self)))
        {
            int increase = 5000 - getPobBaseItemLimit(self);
            if (increase > 0)
                setObjVar(self, "structureChange.storageIncrease", increase);
        }
        return SCRIPT_CONTINUE;
    }
}
