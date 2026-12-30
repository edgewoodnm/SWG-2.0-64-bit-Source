package script.structure;

import script.base_script;
import script.dictionary;
import script.obj_id;

/** Built-in storage for the unfurnished Republic Officer's Residence. */
public class of_republic_residence_capacity extends base_script {
    private static final String HOUSE = "object/building/player/player_house_of_republic_residence.iff";
    private static final int CAPACITY = 8000;
    private static final String BASE = "structure.capacity_override";
    private static final String EXTRA = "structureChange.storageIncrease";

    private boolean ensureCapacity(obj_id self) throws InterruptedException {
        if (!HOUSE.equals(getTemplateName(self))) return true;
        if (getIntObjVar(self, BASE) != CAPACITY && !setObjVar(self, BASE, CAPACITY)) return false;
        // Ask the engine for the clamped base before adding the missing slots.
        int base = getPobBaseItemLimit(self);
        if (base <= 0 || base > CAPACITY) return false;
        int extra = CAPACITY - base;
        if (extra == 0) {
            if (hasObjVar(self, EXTRA)) removeObjVar(self, EXTRA);
            return true;
        }
        return (hasObjVar(self, EXTRA) && getIntObjVar(self, EXTRA) == extra)
            || setObjVar(self, EXTRA, extra);
    }

    public int OnAttach(obj_id self) throws InterruptedException {
        return OnInitialize(self);
    }

    public int OnInitialize(obj_id self) throws InterruptedException {
        if (!ensureCapacity(self)) messageTo(self, "retryResidenceStorage", null, 2.0f, false);
        return SCRIPT_CONTINUE;
    }

    public int retryResidenceStorage(obj_id self, dictionary params) throws InterruptedException {
        if (!ensureCapacity(self)) LOG("structure", "Republic Residence storage pending for " + self);
        return SCRIPT_CONTINUE;
    }
}
