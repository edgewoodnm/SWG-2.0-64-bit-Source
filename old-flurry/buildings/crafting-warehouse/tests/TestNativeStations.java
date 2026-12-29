package script;

import java.util.List;
import java.util.Map;
import script.library.buff;
import script.library.utils;
import script.structure.of_warehouse_crafting;
import script.systems.crafting.base_station;
import script.systems.crafting.base_tool;
import script.systems.crafting.station_cell;
import script.systems.spawning.spawn_player;

public class TestNativeStations extends base_script {
    private static void checkCapacity(of_warehouse_crafting init) throws Exception {
        obj_id other = new obj_id("other.iff");
        init.OnAttach(other);
        init.OnInitialize(other);
        assert other.vars.isEmpty();
        String extra = "structureChange.storageIncrease";
        setObjVar(house, "itemLimit", 7123);
        for (int cap : new int[] {500, 1200, 5000, 8000, 10000, 500}) {
            baseCeiling = cap;
            init.OnAttach(house);
            assert getPobBaseItemLimit(house) + getIntObjVar(house, extra) == 8000;
            assert hasObjVar(house, extra) == (cap < 8000);
            assert getIntObjVar(house, "itemLimit") == 7123;
        }
        failWrite = extra;
        init.OnAttach(house);
        assert logged == 0 && stations.isEmpty();
        failWrite = null;
    }
    private static void checkRecovery(of_warehouse_crafting init) throws Exception {
        init.OnInitialize(new obj_id("another_house.iff"));
        assert stations.isEmpty() && retries == 0;
        ready = false;
        init.OnInitialize(house);
        assert stations.isEmpty() && retries == 1;
        init.retryWarehouseStations(house, null);
        assert logged == 1 && retries == 1;  // No endless message loop.
        init.OnInitialize(house);
        assert retries == 2;
        ready = true;
        init.retryWarehouseStations(house, null);
        assert stations.size() == 5 && logged == 1;
        stations.clear();

        for (String field : List.of("ofWarehouse.stationType", "crafting.type", "crafting.stationMod")) {
            failWrite = field;
            int before = retries;
            init.OnInitialize(house);
            assert stations.isEmpty() && retries == before + 1 : field;
        }
        failWrite = null;
        failAt = 2;
        init.OnInitialize(house);
        assert stations.size() == 2;
        List<obj_id> first = List.copyOf(stations);
        failAt = -1;
        init.retryWarehouseStations(house, null);
        assert stations.size() == 5 && stations.containsAll(first);

        // Model an existing warehouse with the original stations and a player's space station.
        obj_id ship = stations.remove(4);
        assert getIntObjVar(ship, "ofWarehouse.stationType") == 393216;
        List<obj_id> ground = List.copyOf(stations);
        obj_id personal = new obj_id("object/tangible/crafting/station/space_station.iff");
        setObjVar(personal, "crafting.type", 393216);
        setObjVar(personal, "crafting.stationMod", 12.5f);
        stations.add(personal);
        failAt = stations.size();
        int before = retries;
        init.OnInitialize(house);
        assert retries == before + 1 && stations.size() == 5 && stations.containsAll(ground);
        failAt = -1;
        init.retryWarehouseStations(house, null);
        assert stations.size() == 6 && stations.containsAll(ground);
        assert stations.remove(personal);
        assert personal.vars.equals(Map.of("crafting.type", 393216, "crafting.stationMod", 12.5f));
        obj_id replacement = stations.get(4);
        assert getIntObjVar(replacement, "ofWarehouse.stationType") == 393216;
        assert getIntObjVar(replacement, "crafting.type") == 393216;
        assert getFloatObjVar(replacement, "crafting.stationMod") == 45.0f;

        List<obj_id> original = List.copyOf(stations);
        obj_id known = first.get(0);
        setObjVar(known, "crafting.stationMod", 1.0f);
        failWrite = "crafting.stationMod";
        init.OnInitialize(house);
        assert stations.equals(original);
        failWrite = null;
        init.retryWarehouseStations(house, null);
        assert stations.equals(original) && known.vars.get("crafting.stationMod").equals(45.0f);

        // A colliding tag on another template must never grant ownership of that object.
        stations.clear();
        obj_id other = new obj_id(known.template), chair = new obj_id("furniture.iff");
        obj_id placed = new obj_id("object/tangible/crafting/station/weapon_station.iff");
        setObjVar(placed, "crafting.type", 526369);
        setObjVar(placed, "crafting.stationMod", 18.5f);
        setObjVar(chair, "ofWarehouse.stationType", 526369);
        stations.addAll(List.of(other, placed, chair));
        init.OnInitialize(house);
        assert stations.size() == 8 && stations.containsAll(List.of(other, placed, chair));
        assert other.vars.isEmpty() && chair.vars.equals(Map.of("ofWarehouse.stationType", 526369));
        assert placed.vars.equals(Map.of("crafting.type", 526369, "crafting.stationMod", 18.5f));
        stations.clear();
    }

    public static void main(String[] args) throws Exception {
        Map<String, Integer> masks = Map.of("food_station", 8644, "armor_station", 10,
                                            "structure_station", 1536, "weapon_station", 526369,
                                            "space_station", 393216);
        of_warehouse_crafting init = new of_warehouse_crafting();
        checkCapacity(init);
        checkRecovery(init);
        int priorRetries = retries;
        init.OnInitialize(house);
        failWrite = "crafting.type"; // A second init must not rewrite intact stations.
        init.OnInitialize(house);
        failWrite = null;
        assert stations.size() == masks.size() && retries == priorRetries : stations.size();
        base_station station = new base_station();
        for (obj_id s : stations) {
            station.OnInitialize(s);
            station.OnInitialize(s);
        }
        assert hasScript(cell, "systems.crafting.station_cell");
        assert utils.getObjIdArrayScriptVar(cell, "crafting.stations").length == masks.size();
        station_cell handlers = new station_cell();
        base_tool tools = new base_tool();
        obj_id tool = new obj_id("tool");
        for (int visit = 0; visit < 3; visit++) {
            if (visit == 2) {
                new spawn_player().checkStationCells(player, null);
            } else {
                handlers.OnReceivedItem(cell, obj_id.NULL_ID, player, player);
            }
            assert buff.active.keySet().equals(masks.keySet()) : buff.active;
            for (Map.Entry<String, Integer> pair : masks.entrySet()) {
                obj_id caster = buff.active.get(pair.getKey());
                assert getIntObjVar(caster, "crafting.type") == pair.getValue();
                assert Float.valueOf(45.0f).equals(caster.vars.get("crafting.stationMod")) : pair;
                // The ordinary weapon tool and the station do not share an identical mask.
                List<Integer> types = pair.getKey().equals("weapon_station")
                        ? List.of(524321, 526369) : List.of(pair.getValue());
                for (int type : types) {
                    chosen = null;
                    setObjVar(tool, "crafting.type", type);
                    int result = tools.determineCraftingLevel(tool, player);
                    assert result == 3 && level == 3 && chosen == caster : type;
                }
            }
            handlers.OnAboutToLoseItem(cell, obj_id.NULL_ID, player, player);
            assert buff.active.isEmpty() : buff.active;
        }
        System.out.println("PASS: recovery and reuse, five native private level 3 stations at +45 including Shipwright, exit, re-entry and login");
    }
}
