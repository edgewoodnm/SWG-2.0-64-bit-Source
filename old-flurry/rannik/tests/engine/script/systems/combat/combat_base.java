package script.systems.combat;

import script.*;
import script.combat_engine.combat_data;
import script.combat_engine.weapon_data;
import script.library.factions;
import script.library.heavyweapons;
import static script.World.get;

/** Dispatch boundary only. The game remains responsible for hit rolls, damage and rewards. */
public class combat_base extends base_script {
    public obj_id[] getCombatDefenders(obj_id attacker,obj_id target,weapon_data weaponData,
            combat_data data,boolean special) throws InterruptedException {
        return data.attackType==3?pvpGetTargetsInRange(attacker,target,5f):new obj_id[]{target};
    }

    private static void checkVictim(obj_id attacker,obj_id primary,obj_id id,boolean burn) {
        World.Entity target=get(id);
        if (target==null) throw new AssertionError("stale defender");
        boolean nest=!burn && !target.mob && target.template.startsWith("object/tangible/lair/base/")
            && target.scripts.contains("systems.npc_lair.lair_destruct") && target.health>0 && !target.disabled
            && target.objVars.containsKey("poi.baseObject") && !target.objVars.containsKey("lairDestroyed");
        if (id==attacker || target.player || !(target.mob || nest) || !target.alive || target.invulnerable ||
            !pvpCanAttack(attacker,id) || target.restricted || target.master!=null ||
            target.vars.containsKey("pet") || target.vars.containsKey("beast") || factions.ignorePlayer(attacker,id))
            throw new AssertionError("unsafe crew defender "+id);
        if (id!=primary) {
            float distance=getDistance(primary,id);
            if (!(distance>=0 && distance<=5f)) throw new AssertionError("splash outside target radius");
        }
    }

    public boolean combatStandardAction(String name,obj_id attacker,obj_id defender,obj_id weapon,
            String params,combat_data data,boolean tangible) throws InterruptedException {
        World.Entity actor=get(attacker),target=get(defender);
        if (factions.ignorePlayer(attacker,defender)) throw new AssertionError("player filter");
        if ("co_sh_3".equals(name)) {
            if (actor!=target || actor.player || !actor.alive || actor.incapacitated || actor.mount!=null ||
                actor.stunned || actor.frozen || actor.weapon!=weapon || actor.action<1150 || data.hitType!=5 ||
                data.actionCost!=1150 || !"co_heal".equals(data.specialLine)) throw new AssertionError("unsafe self heal");
            if (actor.vars.containsKey("rejectHeal")) return false;
            actor.action-=1150;
            actor.health=Math.min(actor.maxHealth,actor.health+data.addedDamage);
            return true;
        }
        boolean area="co_ae_hw_dot_fire_5".equals(name);
        String playback="co_hw_dm_1".equals(name)?"fire_1_single_light":"fire_1_single_medium";
        if (!playback.equals(data.anim_heavyweapon) || !playback.equals(data.animDefault))
            throw new AssertionError("missing targeted firing animation "+name);
        boolean burn=area || "co_hw_dot_fire_5".equals(name);
        if (actor.player || actor.weapon!=weapon || !params.isEmpty() || tangible ||
            data.commandType!=2 || data.validTarget!=0 || data.hitType!=-1 ||
            !name.equals(data.actionName) || data.attackType!=(area?3:1) ||
            data.attack_rolls!=1 || !"no_proc".equals(data.specialLine) || actor.action<data.actionCost)
            throw new AssertionError("unsafe crew attack "+name);
        if (burn && (!name.equals(heavyweapons.getHeavyWeaponDotName(attacker,weapon,!area)) ||
            getWeaponElementalValue(weapon)!=25 ||
            !"co_hw_dot_fire_5".equals(data.buffNameTarget) || data.actionCost!=(area?180:85) ||
            data.addedDamage!=(area?600:1000) || data.percentAddFromWeapon!=0.5f ||
            data.coneLength!=(area?5f:0f) || data.maxRange!=(area?64f:0f)))
            throw new AssertionError("wrong cannon burn "+name);
        if ("co_riddle_armor".equals(name)) {
            if (!target.mob || data.actionCost!=200 || data.percentAddFromWeapon!=0.75f ||
                data.addedDamage!=0 || !"armor_break".equals(data.buffNameTarget))
                throw new AssertionError("invalid Riddle Armor cast");
        } else if (!burn && !"".equals(data.buffNameTarget)) throw new AssertionError("unexpected cannon buff");
        if (target.vars.containsKey("throwShot")) throw new IllegalStateException("injected combat engine fault");
        if (target.vars.containsKey("rejectShot")) return false;
        weapon_data stats=new weapon_data();
        stats.id=weapon;
        stats.elementalType=getWeaponElementalType(weapon);
        obj_id[] victims=getCombatDefenders(attacker,defender,stats,data,data.commandType==2);
        if (victims==null || victims.length==0) return false;
        java.util.Set<obj_id> unique=new java.util.HashSet<>();
        for (obj_id id:victims) {
            checkVictim(attacker,defender,id,burn);
            if (!unique.add(id)) throw new AssertionError("duplicate crew defender");
        }
        if (!unique.contains(defender) || (!area && victims.length!=1))
            throw new AssertionError("unexpected crew target list");
        target.vars.put("hitList",victims.clone());
        actor.action-=(int)data.actionCost;
        World.attacks.add(name);
        return true;
    }
}
