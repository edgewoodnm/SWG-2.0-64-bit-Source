package script.structure;

import script.obj_id;

public class imperial_mansion_capacity extends script.base_script
{
    private static final String MANSION = "object/building/player/player_house_imperial_mansion.iff";

    public int OnAttach(obj_id self) throws InterruptedException
    {
        applyCapacity(self);
        return SCRIPT_CONTINUE;
    }

    public int OnInitialize(obj_id self) throws InterruptedException
    {
        applyCapacity(self);
        return SCRIPT_CONTINUE;
    }

    private void applyCapacity(obj_id self) throws InterruptedException
    {
        if (!MANSION.equals(getTemplateName(self)))
            return;

        int increase = 5000 - getPobBaseItemLimit(self);
        if (increase > 0)
            setObjVar(self, "structureChange.storageIncrease", increase);
    }

    public static boolean hasStoredFixtures(obj_id structure) throws InterruptedException
    {
        if (!MANSION.equals(getTemplateName(structure)))
            return false;
        if (!areAllContentsLoaded(structure))
            return true;
        obj_id[] fixtures = getObjIdArrayObjVar(structure, "player_structure.base_objects");
        if (fixtures == null)
            return false;
        for (obj_id fixture : fixtures)
        {
            if (!isIdValid(fixture) || !exists(fixture))
                continue;
            String template = getTemplateName(fixture);
            if (!"object/tangible/container/general/tech_armoire.iff".equals(template)
                && !"object/tangible/container/general/tech_chest.iff".equals(template))
                continue;
            obj_id[] contents = getContents(fixture);
            if (contents != null && contents.length > 0)
                return true;
        }
        return false;
    }
}
