package script.structure;

import script.base_script;
import script.dictionary;
import script.library.craftinglib;
import script.obj_id;
import script.systems.crafting.crafting_structure;

/** Private ground and Shipwright stations for the warehouse's single interior (both decks). */
public class of_warehouse_crafting extends base_script {
    private static final String HOUSE = "object/building/player/player_house_of_warehouse.iff";
    private static final String CELL = "warehouse";
    private static final String STATION = crafting_structure.INVISIBLE_CRAFTING_STATION_TEMPLATE;
    private static final String SLOT = "ofWarehouse.stationType";
    private static final String TYPE = craftinglib.OBJVAR_CRAFTING_TYPE;
    private static final String QUALITY = craftinglib.OBJVAR_CRAFTING_STATION_BONUS;
    private static final int CAPACITY = 8000;
    private static final String BASE = "structure.capacity_override";
    private static final String INCREASE = "structureChange.storageIncrease";
    // 15 station + 5 control unit + 20 upgraded sensor suite + 5 storage.
    private static final float EFFECTIVENESS = 45.0f;
    // Each buff needs its own caster, including when spawn_player restores it on login.
    private static final int[] TYPES = {
        craftinglib.STATION_TYPE_FOOD, craftinglib.STATION_TYPE_ARMOR,
        craftinglib.STATION_TYPE_STRUCTURE, craftinglib.STATION_TYPE_WEAPON,
        craftinglib.STATION_TYPE_SPACE
    };

    // The engine clamps the base to the configured house cap before adding
    // storage. Only fill that difference. Never change the stored usage count.
    // Warehouse storage is permanent and guarded against storage-deed reclaim.
    private boolean ensureCapacity(obj_id self) throws InterruptedException {
        if (!HOUSE.equals(getTemplateName(self))) return true;
        if (getIntObjVar(self, BASE) != CAPACITY && !setObjVar(self, BASE, CAPACITY)) return false;
        int base = getPobBaseItemLimit(self);
        if (base < 0 || base > CAPACITY) return false;
        int extra = CAPACITY - base;
        if (extra == 0) {
            if (hasObjVar(self, INCREASE)) removeObjVar(self, INCREASE);
            return true;
        }
        return (hasObjVar(self, INCREASE) && getIntObjVar(self, INCREASE) == extra)
                || setObjVar(self, INCREASE, extra);
    }

    public int OnAttach(obj_id self) throws InterruptedException {
        if (!ensureCapacity(self)) LOG("crafting", "Warehouse storage pending for " + self);
        return SCRIPT_CONTINUE;
    }

    public int OnInitialize(obj_id self) throws InterruptedException {
        if (!ensureStations(self)) {
            // A building can initialize before its cell is available. Retry once.
            messageTo(self, "retryWarehouseStations", null, 2.0f, false);
        }
        return SCRIPT_CONTINUE;
    }

    public int retryWarehouseStations(obj_id self, dictionary params) throws InterruptedException {
        if (!ensureStations(self)) {
            LOG("crafting", "Warehouse stations incomplete for " + self);
        }
        return SCRIPT_CONTINUE;
    }

    private boolean ensureStations(obj_id self) throws InterruptedException {
        if (!HOUSE.equals(getTemplateName(self))) {
            return true;
        }
        if (!ensureCapacity(self)) return false;
        obj_id cell = getCellId(self, CELL);
        if (!isValidId(cell) || !exists(cell)) {
            return false;
        }
        // Scan a furnished room once. Never adopt a player's own crafting station.
        obj_id[] slots = new obj_id[TYPES.length];
        obj_id[] contents = getContents(cell);
        if (contents != null) {
            for (obj_id item : contents) {
                if (!isValidId(item) || !exists(item) || !hasObjVar(item, SLOT)
                        || !STATION.equals(getTemplateName(item))) {
                    continue;
                }
                int type = getIntObjVar(item, SLOT);
                for (int i = 0; i < TYPES.length; i++) {
                    if (TYPES[i] == type) {
                        slots[i] = item;
                        break;
                    }
                }
            }
        }
        for (int i = 0; i < TYPES.length; i++) {
            int type = TYPES[i];
            obj_id station = slots[i];
            boolean fresh = station == null;
            if (fresh) {
                // Same non-persisted, GM-only template and creation path as the diner.
                station = createObjectInCell(STATION, self, CELL);
                if (!isValidId(station) || !exists(station)) {
                    return false;
                }
            }
            // The template already inherits base_station, crafting.station and private level 1.
            if ((fresh && !setObjVar(station, SLOT, type))
                    || ((fresh || getIntObjVar(station, TYPE) != type) && !setObjVar(station, TYPE, type))
                    || ((fresh || getFloatObjVar(station, QUALITY) != EFFECTIVENESS)
                        && !setObjVar(station, QUALITY, EFFECTIVENESS))) {
                if (fresh) {
                    destroyObject(station);
                }
                return false;
            }
        }
        return true;
    }
}
