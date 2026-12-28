package script.library;

public final class xp {
    public static final String VAR_ATTACKER_LIST="creditForKills.attackerList", VAR_COMBAT_TIMESTAMP="creditForKills.timestamp",
        VAR_DAMAGE_TALLY="creditForKills.damageTally", VAR_NPC_DAMAGE="creditForKills.npcDamage",
        PET_DAMAGE="pet_damage", CREATUREHANDLER="creaturehandler";
    public static final String WEAPON_TYPE="weaponType";
    // Keep the short names used by the fixture. Stock heavy weapons accrue rifle XP.
    public static String getWeaponXpType(int type) {
        return type==1 || type==3 ? "rifle" : type==2 ? "pistol" : null;
    }
}
