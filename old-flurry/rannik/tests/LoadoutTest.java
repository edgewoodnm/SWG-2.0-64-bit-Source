package script.old_flurry;

import script.*;
import java.util.*;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

final class LoadoutTest {
    private static final Map<String,Integer> values=new HashMap<>();
    private static void profile(String mode,String label,String suffix,int set,boolean heavy) throws Exception {
        setup(mode);
        String full="set_bonus_commando_"+suffix+"_3";
        check(n("setId")==set && n("heavy")== (heavy?1:0) && n("points")== (heavy?45:17),"profile and plan");
        check(api.inspect("status").contains(label+" 5/5 | Basic +35/35"),"active catalog set "+mode);
        check(get(a).setActivations==1 && get(a).buffs.size()==20 && get(a).buffs.contains(full),"highest tier only");
        check(base_class.getNumItemsIn(a)==17 && base_class.getObjectInSlot(a,"inventory")==null,"17 worn, no bag");
        check(get(ref("gear")).template.endsWith(heavy?"som_lava_cannon.iff":"rifle_t21.iff"),"right weapon");
        check(get(ref("shirt")).slot.equals("chest1") && get(ref("plate0")).slot.equals("chest2"),"two layers");
        Set<obj_id> seen=new HashSet<>();
        String[] slots={"ring_l","ring_r","neck","wrist_l","wrist_r"};
        String[] names={"ring","band","necklace","bracelet_l","bracelet_r"};
        for (int i=0;i<5;i++) {
            obj_id item=ref("jewel"+i);
            String name="item_"+names[i]+"_set_commando_"+suffix+"_01_01";
            check(seen.add(item) && item==base_class.getObjectInSlot(a,slots[i]) && name.equals(get(item).staticName),
                "five distinct items in exact slots "+name);
            check(get(item).bonuses.size()==3 && base_class.getIntObjVar(item,"item.set.set_id")==set,"synthetic jewelry fixture");
        }
        String[] basic={"combat_block_value","precision_modified","strength_modified"};
        String[] special=heavy?new String[]{"expertise_damage_weapon_3","expertise_critical_heavy","commando_devastation"}:
            new String[]{"expertise_damage_weapon_0","expertise_critical_rifle","expertise_action_weapon_0"};
        for (int i=0;i<12;i++) {
            obj_id item=ref(i==10?"shirt":i==11?"gear":"plate"+i);
            String[] mods=i==0||i>=10?special:basic;
            check(seen.add(item) && get(item).sockets==0 && get(item).consumed==1 && get(item).bonuses.size()==3,
                "exactly one filled triple "+i);
            for (String key:mods) check(values.get(key).equals(get(item).bonuses.get(key)),key);
        }
        for (obj_id item:seen) {
            check(get(item).container==a && !get(item).persisted && base_class.getIntObjVar(item,"denyLoot")==1,
                "temporary worn gear only");
            check(api.OnAboutToBeTransferred(item,null,null)==base_class.SCRIPT_OVERRIDE,"gear bound");
        }
        Map<String,Integer> before=new HashMap<>(get(a).wornMods);
        check(before.get("combat_block_value")==315 && before.get("precision_modified")==315 &&
            before.get("strength_modified")==315,"item bonuses before set effects");
        for (String key:special) check(before.get(key)==3*values.get(key),"three exotics contribute exactly once");
        check(!before.containsKey(heavy?"expertise_critical_rifle":"expertise_critical_heavy"),"no weapon contamination");
        if (mode.startsWith("crew")) {
            obj_id p=player(901,RANGE_X,RANGE_Z);
            check(invite(p,a),"direct invite");
            advance(6);
            check(get(p).group!=null && get(a).group==get(p).group,"party agreed");
            obj_id ride=vehicle(p,RANGE_X,RANGE_Z);
            advance(4);
            check(get(a).mount==ride && get(ride).driver==p && get(p).wornMods.isEmpty() && get(p).buffs.isEmpty(),
                "passenger keeps all bonuses private");
            check(get(a).setActivations==1 && get(a).wornMods.equals(before),"no reapplying active stats");
            get(a).buffs.remove(full);
            advance(6);
            check(get(a).buffs.contains(full) && get(a).setActivations==2 && get(a).wornMods.equals(before),
                "restore removed tier exactly once without re-equipping");
        }
        api.inspect("off");
        advance(5);
        check(get(a)==null && seen.stream().noneMatch(base_class::exists),"all 17 destroyed with trial");
    }
    static void run() throws Exception {
        for (String key:new String[]{"combat_block_value","precision_modified","strength_modified"}) values.put(key,35);
        for (String key:new String[]{"expertise_damage_weapon_3","expertise_damage_weapon_0","commando_devastation"}) values.put(key,2);
        for (String key:new String[]{"expertise_critical_heavy","expertise_critical_rifle","expertise_action_weapon_0"}) values.put(key,3);
        for (String prefix:new String[]{"","crew-"}) {
            profile(prefix+"heavy","Juggernaut","utility_b",40003,true);
            profile(prefix+"frontman","Frontman","utility_a",40002,true);
            profile(prefix+"grenadier","Grenadier","dps",40001,false);
        }
        check(BotLoadout.select("medic","heavy")==null && BotLoadout.select("commando","unknown")==null,
            "future professions must opt into their own equipment");
        System.out.println("PASS heroic profiles | 6 modes, 15 synthetic items, 5/5 bonus, 9 basic triples and 3 exotic triples per actor");
        for (String slot:new String[]{"chest1","chest2","wrist_r","hold_r","hat","bonus","cap"}) {
            reset();
            spawn(MARKER,RANGE_X-16,RANGE_Z+9);
            refuseSlot=slot;
            refuseSet=slot.equals("bonus");
            if (slot.equals("cap")) bonusLimit=25;
            check(api.inspect("crew").equals("Setup failed") && entities.size()==1 && events.isEmpty(),"rollback "+slot);
        }
        for (int i=0;i<5;i++) {
            setup("crew");
            if (i==0) get(ref("jewel0")).staticName="item_ring_set_commando_dps_01_01";
            if (i==1) get(ref("plate0")).bonuses.clear();
            if (i==2) base_class.destroyObject(ref("jewel4"));
            if (i==3) get(ref("shirt")).bonuses.put("combat_block_value",35);
            if (i==4) get(ref("jewel2")).bonuses.put("strength_modified",999);
            advance(6);
            check(get(a)==null && entities.size()==1,"no phantom bonus or replacement on gear loss");
        }
        for (String key:new String[]{"maxSocketSkillModBonus","maxObjectSkillModBonus","default"}) {
            reset(); spawn(MARKER,RANGE_X-16,RANGE_Z+9);
            if ("default".equals(key)) config.keySet().removeIf(k -> k.endsWith("SkillModBonus")); else config.put("GameServer."+key,"25");
            check(api.inspect("heavy").startsWith("Started"),"cap trial starts");
            a=named("[AI] Rannik <SKYNT>");
            check(api.inspect("status").contains("Basic +25/35") && get(a).wornMods.get("precision_modified")==225,
                "observe lower runtime cap");
            api.inspect("off");
        }
        System.out.println("PASS loadout guards | cap readback, set repair, partial setup rollback, tamper and cleanup");
    }
}
