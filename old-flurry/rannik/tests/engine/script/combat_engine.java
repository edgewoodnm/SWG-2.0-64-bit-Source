package script;

/** Synthetic data copies for Commando attacks and self-care. */
public final class combat_engine {
    public static boolean unsafe;
    public static final class weapon_data {
        public obj_id id;
        public int elementalType;
    }
    public static final class combat_data {
        public int commandType=2,attackType=1,attack_rolls=1,hitType=-1,validTarget=0;
        public float actionCost,percentAddFromWeapon=1f,coneLength,maxRange;
        public int attribute,addedDamage;
        public String actionName,specialLine,buffNameTarget="";
        public String anim_heavyweapon="*heavy_wpn",animDefault="";
    }
    public static combat_data getCombatData(String name) {
        combat_data data=new combat_data();
        data.actionName=name;
        if ("co_hw_dm_6".equals(name)) {
            data.actionCost=2060; data.addedDamage=2340; data.specialLine="co_hw_dm";
        }
        else if ("co_hw_dm_1".equals(name)) {
            data.actionCost=343; data.addedDamage=390; data.specialLine="co_hw_dm";
        }
        else if ("co_hw_dm_crit_6".equals(name)) {
            data.actionCost=2574; data.addedDamage=2100; data.specialLine="co_hw_dm_2";
        }
        else if ("co_hw_dot_fire_5".equals(name) || "co_ae_hw_dot_fire_5".equals(name)) {
            boolean area=name.startsWith("co_ae_");
            data.actionCost=area?180:85;
            data.addedDamage=area?600:1000;
            data.percentAddFromWeapon=0.5f;
            data.buffNameTarget="co_hw_dot_fire_5";
            data.specialLine=area?"co_ae_hw_dot":"co_hw_dot";
            if (area) {data.attackType=3; data.coneLength=5f; data.maxRange=64f;}
        }
        else if ("co_riddle_armor".equals(name)) {
            data.actionCost=200; data.percentAddFromWeapon=0.75f;
            data.buffNameTarget="armor_break"; data.specialLine="co_riddle_armor";
            data.animDefault="fire_area_light";
        }
        else if ("co_sh_3".equals(name)) {
            data.hitType=5; data.validTarget=-1; data.actionCost=1150;
            data.addedDamage=3500; data.specialLine="co_heal";
        }
        else throw new AssertionError("unexpected crew ability "+name);
        if (unsafe) data.attack_rolls=2;
        return data;
    }
}
