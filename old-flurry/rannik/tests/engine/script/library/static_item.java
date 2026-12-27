package script.library;

import java.util.*;
import script.*;
import static script.World.get;

/** Synthetic jewels and effects. No game data or reward logic. */
public final class static_item extends base_class {
    public static final String NO_SET_ITEM_EQUIP_SPAM="fixture.suppress";
    private static final Map<String,String[]> rows=new HashMap<>();
    private static final Map<Integer,String> effects=new HashMap<>();
    static {
        for (String build:new String[]{"heavy","frontman","grenadier"}) {
            script.old_flurry.BotLoadout profile=script.old_flurry.BotLoadout.select("commando",build);
            String bonus="fixture_a=1,fixture_b=2,fixture_c=3";
            for (String piece:new String[]{"ring","band","bracelet_l","bracelet_r","necklace"}) {
                String name=profile.jewel(piece);
                String template="object/tangible/wearables/fixture/"+piece+".iff";
                rows.put(name,new String[]{name,template,"1",Integer.toString(profile.setId),bonus});
            }
            effects.put(profile.setId,profile.fullBonus());
        }
    }
    public static dictionary getMasterItemDictionary(String name) {
        String[] r=rows.get(name);
        if (r==null) return null;
        dictionary d=new dictionary();
        d.put("required_skill","commando"); d.put("required_level",85); d.put("tier",6);
        d.put("template_name",r[1]); d.put("version",Integer.parseInt(r[2]));
        return d;
    }
    public static boolean initializeItem(obj_id item,String name) {
        String[] r=rows.get(name);
        if (r==null || !r[1].equals(get(item).template) || !name.equals(getStaticItemName(item)) ||
            Integer.parseInt(r[2])!=get(item).staticVersion) return false;
        for (String pair:r[4].split(",")) {
            String[] parts=pair.split("=");
            if (!setSkillModBonus(item,parts[0],Integer.parseInt(parts[1]))) return false;
        }
        return setObjVar(item,"item.set.set_id",Integer.parseInt(r[3]));
    }
    public static boolean isSetBonusItem(obj_id id) {return hasObjVar(id,"item.set.set_id");}
    public static int getSetBonusIndex(obj_id id) {return getIntObjVar(id,"item.set.set_id");}
    public static int getNumSetItems(obj_id a,obj_id item,int id) {
        Set<obj_id> worn=new HashSet<>();
        for (String slot:new String[]{"neck","wrist_l","wrist_r","ring_l","ring_r"}) {
            obj_id p=getObjectInSlot(a,slot);
            if (exists(p) && isSetBonusItem(p) && getSetBonusIndex(p)==id) worn.add(p);
        }
        return worn.size();
    }
    public static String getSetBonusBuffName(obj_id item,int id,int count) {
        return count==5?effects.get(id):"none";
    }
    public static void checkForAddSetBonus(obj_id item,obj_id a) {
        int id=getSetBonusIndex(item);
        if (get(a).player || get(a).persisted || get(item).container!=a || getNumSetItems(a,item,id)!=5)
            throw new AssertionError("invalid heroic bonus target");
        if (World.refuseSet) return;
        get(a).setActivations++;
        get(a).buffs.add(effects.get(id));
    }
}
