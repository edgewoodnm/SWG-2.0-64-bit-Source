package script;

/** Synthetic data copies for single-target fire and the Commando self heal. */
public final class combat_engine {
    public static boolean unsafe;
    public static final class combat_data {
        public int commandType=2,attackType=1,attack_rolls=1,hitType=-1,validTarget=0;
        public float actionCost;
        public int attribute,addedDamage;
        public String actionName,specialLine;
    }
    public static combat_data getCombatData(String name) {
        combat_data data=new combat_data();
        data.actionName=name;
        if ("co_hw_dm_6".equals(name)) data.actionCost=2060;
        else if ("co_hw_dm_1".equals(name)) data.actionCost=343;
        else if ("co_sh_3".equals(name)) {
            data.hitType=5; data.validTarget=-1; data.actionCost=1150;
            data.addedDamage=3500; data.specialLine="co_heal";
        }
        else if ("co_hw_dm_crit_6".equals(name)) data.actionCost=2574;
        else throw new AssertionError("unexpected crew ability "+name);
        if (unsafe) data.attack_rolls=2;
        return data;
    }
}
