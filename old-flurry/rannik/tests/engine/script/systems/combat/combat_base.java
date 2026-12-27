package script.systems.combat;

import script.*;
import script.combat_engine.combat_data;
import static script.World.get;

/** Dispatch boundary only. The game remains responsible for hit rolls, damage and rewards. */
public final class combat_base {
    public boolean combatStandardAction(String name,obj_id attacker,obj_id defender,obj_id weapon,
            String params,combat_data data,boolean tangible) {
        World.Entity actor=get(attacker),target=get(defender);
        if (script.library.factions.ignorePlayer(attacker,defender)) throw new AssertionError("player filter");
        if ("co_sh_3".equals(name)) {
            if (actor!=target || actor.player || !actor.alive || actor.incapacitated || actor.mount!=null ||
                actor.stunned || actor.frozen || actor.weapon!=weapon || actor.action<1150 || data.hitType!=5 ||
                data.actionCost!=1150 || !"co_heal".equals(data.specialLine)) throw new AssertionError("unsafe self heal");
            if (actor.vars.containsKey("rejectHeal")) return false;
            actor.action-=1150;
            actor.health=Math.min(actor.maxHealth,actor.health+data.addedDamage);
            return true;
        }
        boolean nest=!target.mob && target.template.startsWith("object/tangible/lair/base/")
            && target.scripts.contains("systems.npc_lair.lair_destruct") && target.health>0 && !target.disabled
            && target.objVars.containsKey("poi.baseObject") && !target.objVars.containsKey("lairDestroyed");
        if (actor.player || target.player || !(target.mob || nest) || !target.alive || target.invulnerable ||
            actor.weapon!=weapon || !target.attackable || target.restricted || target.master!=null ||
            !params.isEmpty() || tangible || !name.equals(data.actionName) || data.attackType!=1 ||
            data.attack_rolls!=1 || !"no_proc".equals(data.specialLine) || actor.action<data.actionCost)
            throw new AssertionError("unsafe crew attack "+name);
        if (target.vars.containsKey("throwShot")) throw new IllegalStateException("injected combat engine fault");
        if (target.vars.containsKey("rejectShot")) return false;
        actor.action-=(int)data.actionCost;
        World.attacks.add(name);
        return true;
    }
}
