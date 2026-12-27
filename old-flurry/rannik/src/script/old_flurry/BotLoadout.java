package script.old_flurry;

/** Equipment belongs to a profession and build. No default for an unknown profession. */
public final class BotLoadout {
    public static final int POWER=35;
    // Each row is one three-stat attachment. Denominators come from reverse_engineering_mods.
    private static final String[] PHYSICAL={"combat_block_value/1","precision_modified/1","strength_modified/1"};
    private static final String[] HEAVY={"expertise_damage_weapon_3/14","expertise_critical_heavy/10","commando_devastation/15"};
    private static final String[] RIFLE={"expertise_damage_weapon_0/14","expertise_critical_rifle/10","expertise_action_weapon_0/10"};
    private static final String LAVA="object/weapon/ranged/heavy/som_lava_cannon.iff";
    private static final String T21="object/weapon/ranged/rifle/rifle_t21.iff";

    private static final BotLoadout[] BUILDS={
        new BotLoadout("commando","heavy","Juggernaut","utility_b",40003,LAVA,PHYSICAL,HEAVY),
        new BotLoadout("commando","frontman","Frontman","utility_a",40002,LAVA,PHYSICAL,HEAVY),
        new BotLoadout("commando","grenadier","Grenadier","dps",40001,T21,PHYSICAL,RIFLE)
    };
    public final String profession,build,title,weapon;
    public final int setId;
    private final String suffix;
    private final String[][] names=new String[2][3];
    private final int[][] values=new int[2][3];

    // The SWG script loader constructs every helper through a public no-argument constructor.
    public BotLoadout() {this("commando","heavy","Juggernaut","utility_b",40003,LAVA,PHYSICAL,HEAVY);}
    private BotLoadout(String profession,String build,String title,String suffix,int setId,String weapon,
                       String[] normal,String[] exotic) {
        this.profession=profession;
        this.build=build;
        this.title=title;
        this.suffix=suffix;
        this.setId=setId;
        this.weapon=weapon;
        for (int type=0;type<2;type++) {
            String[] stats=type==0?normal:exotic;
            if (stats.length!=3) throw new IllegalArgumentException(build);
            for (int i=0;i<3;i++) {
                String[] pair=stats[i].split("/");
                names[type][i]=pair[0];
                values[type][i]=POWER/Integer.parseInt(pair[1]);
                for (int k=0;k<i;k++) if (pair[0].equals(names[type][k])) throw new IllegalArgumentException(build);
            }
        }
    }
    public static BotLoadout select(String profession,String build) {
        for (BotLoadout spec:BUILDS)
            if (spec.profession.equals(profession) && spec.build.equals(build)) return spec;
        return null;
    }
    public static BotLoadout bySet(String profession,int id) {
        for (BotLoadout spec:BUILDS)
            if (spec.profession.equals(profession) && spec.setId==id) return spec;
        return null;
    }
    public boolean heavy() {return LAVA.equals(weapon);}
    public String jewel(String type) {return "item_"+type+"_set_"+profession+"_"+suffix+"_01_01";}
    public String fullBonus() {return "set_bonus_"+profession+"_"+suffix+"_3";}
    public String stat(boolean special,int i) {return names[special?1:0][i];}
    public int value(boolean special,int i) {return values[special?1:0][i];}
}
