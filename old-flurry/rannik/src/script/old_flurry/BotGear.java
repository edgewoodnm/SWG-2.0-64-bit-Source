package script.old_flurry;

import script.dictionary;
import script.obj_id;
import script.library.buff;
import script.library.static_item;
import script.library.utils;
import static script.old_flurry.qa_commando.*;

/** Bound NPC equipment. Prepare item mods before equip so native container hooks see them once. */
public final class BotGear {
    public BotGear() {}
    private static final String[] KIND={"ring","band","necklace","bracelet_l","bracelet_r"};
    private static final String[] SLOT={"ring_l","ring_r","neck","wrist_l","wrist_r"};

    private static obj_id fresh(obj_id a,obj_id bag,String template) throws InterruptedException {
        if (!Skynet.member(a) || !valid(bag) || isObjectPersisted(bag) ||
            !bag.equals(getObjectInSlot(a,"inventory")) || !a.equals(getContainedBy(bag)) ||
            getNumItemsIn(bag)!=0 || hasScript(a,SCRIPT)) return null;
        obj_id item=createObject(template,bag,"");
        if (!valid(item) || isObjectPersisted(item) || !bag.equals(getContainedBy(item)) ||
            !template.equals(getTemplateName(item)) || !setObjVar(item,"denyLoot",1)) return null;
        return item;
    }
    private static boolean bind(obj_id a,obj_id item,String slot,String key) throws InterruptedException {
        if (isIdValid(getObjectInSlot(a,slot))) return false;
        boolean equipped="hold_r".equals(slot)?equip(item,a):equip(item,a,slot);
        if (!equipped ||
            !item.equals(getObjectInSlot(a,slot)) || !a.equals(getContainedBy(item))) return false;
        link(item,"source",a);
        put(item,"boundWeapon",1);
        attachScript(item,SCRIPT);
        link(a,key,item);
        return hasScript(item,SCRIPT);
    }
    private static boolean bound(obj_id a,obj_id item,String slot) throws InterruptedException {
        return valid(item) && !isObjectPersisted(item) && item.equals(getObjectInSlot(a,slot)) &&
            a.equals(getContainedBy(item)) && a.equals(ref(item,"source")) && num(item,"boundWeapon")==1 &&
            hasScript(item,SCRIPT) && hasObjVar(item,"denyLoot") && getIntObjVar(item,"denyLoot")==1;
    }
    private static int limit(String key) throws InterruptedException {
        String raw=getConfigSetting("GameServer",key);
        if (raw==null || raw.trim().isEmpty()) return 25; // ConfigServerGame.cpp defaults
        try {return Integer.parseInt(raw.trim());} catch (NumberFormatException invalid) {return 0;}
    }
    public static int attachmentLimit() throws InterruptedException {
        return Math.min(BotLoadout.POWER,Math.min(limit("maxSocketSkillModBonus"),limit("maxObjectSkillModBonus")));
    }
    private static boolean exotic(String slot) {
        return "hold_r".equals(slot) || "chest2".equals(slot) || "chest1".equals(slot);
    }
    private static boolean stats(obj_id item,BotLoadout spec,boolean special,int cap) throws InterruptedException {
        dictionary mods=getSkillModBonuses(item);
        if (getSkillModSockets(item)!=0 || mods==null || mods.size()!=3) return false;
        for (int i=0;i<3;i++)
            if (getSkillModBonus(item,spec.stat(special,i))!=Math.min(cap,spec.value(special,i))) return false;
        return true;
    }
    public static boolean wear(obj_id a,obj_id bag,BotLoadout spec,String template,String slot,String key) throws InterruptedException {
        boolean gun="hold_r".equals(slot);
        boolean special=exotic(slot);
        int cap=num(a,"attachmentLimit");
        if (cap<1 || cap>BotLoadout.POWER) return false;
        obj_id item=fresh(a,bag,template);
        if (!valid(item)) return false;
        if (gun) {
            if (!spec.weapon.equals(template) || !setObjVar(item,"isCreatureWeapon",1)) return false;
            utils.setScriptVar(item,"isCreatureWeapon",1);
        }
        // Pre-filled NPC equivalents only. Never change a player recipe or bypass a runtime cap.
        if (getSkillModSockets(item)!=1 && !setSkillModSockets(item,1)) return false;
        if (getSkillModSockets(item)!=1) return false;
        for (int i=0;i<3;i++) {
            String name=spec.stat(special,i);
            if (getSkillModBonus(item,name)!=0 || !setSkillModBonus(item,name,Math.min(cap,spec.value(special,i)))) return false;
        }
        return setSkillModSockets(item,0) && stats(item,spec,special,cap) && bind(a,item,slot,key);
    }
    public static boolean check(obj_id a,BotLoadout spec,String template,String slot,String key) throws InterruptedException {
        obj_id item=ref(a,key);
        return bound(a,item,slot) && template.equals(getTemplateName(item)) &&
            stats(item,spec,exotic(slot),num(a,"attachmentLimit"));
    }
    public static boolean jewelry(obj_id a,obj_id bag,BotLoadout spec) throws InterruptedException {
        if (!Skynet.member(a) || getLevel(a)<85 || spec==null || spec.setId!=num(a,"setId")) return false;
        for (int i=0;i<KIND.length;i++) {
            String name=spec.jewel(KIND[i]);
            dictionary row=static_item.getMasterItemDictionary(name);
            if (row==null || !spec.profession.equals(row.getString("required_skill")) ||
                row.getInt("required_level")!=85 || row.getInt("tier")!=6) return false;
            String template=row.getString("template_name");
            if (template==null || !template.startsWith("object/tangible/wearables/")) return false;
            obj_id item=fresh(a,bag,template);
            if (!valid(item)) return false;
            setStaticItemName(item,name);
            setStaticItemVersion(item,row.getInt("version"));
            // Initialize the actual item_stats row without the player-only reward and login scripts.
            if (!static_item.initializeItem(item,name) || !static_item.isSetBonusItem(item) ||
                static_item.getSetBonusIndex(item)!=spec.setId || !bind(a,item,SLOT[i],"jewel"+i)) return false;
        }
        return true;
    }
    public static boolean refresh(obj_id a,BotLoadout spec) throws InterruptedException {
        if (!Skynet.member(a) || spec==null || getLevel(a)<85 || spec.setId!=num(a,"setId")) return false;
        dictionary first=null;
        for (int i=0;i<KIND.length;i++) {
            obj_id item=ref(a,"jewel"+i);
            if (!bound(a,item,SLOT[i]) || !spec.jewel(KIND[i]).equals(getStaticItemName(item)) ||
                !static_item.isSetBonusItem(item) || static_item.getSetBonusIndex(item)!=spec.setId) return false;
            dictionary actual=getSkillModBonuses(item);
            if (actual==null || actual.size()!=3) return false;
            // The engine dictionary wraps a Hashtable and cannot compare directly to another wrapper.
            // Each of the five pieces in these verified sets has the same three positive item bonuses.
            if (i==0) first=actual;
            for (Object key:first.keySet())
                if (first.getInt(key)<=0 || !actual.keySet().contains(key) || actual.getInt(key)!=first.getInt(key)) return false;
        }
        obj_id last=ref(a,"jewel4");
        String bonus=spec.fullBonus();
        if (static_item.getNumSetItems(a,last,spec.setId)!=5 ||
            !bonus.equals(static_item.getSetBonusBuffName(last,spec.setId,5))) return false;
        // The stock script only handles players. Refresh just the winning tier if combat cleared it.
        if (!buff.hasBuff(a,bonus)) {
            utils.setScriptVar(last,static_item.NO_SET_ITEM_EQUIP_SPAM,1);
            static_item.checkForAddSetBonus(last,a);
        }
        return buff.hasBuff(a,bonus);
    }
}
