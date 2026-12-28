package script.old_flurry;

import script.*;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

/** Interleaved real Java command handlers using the existing offline group service. */
final class PlanetAccessTest {
    private static final CrewTravel hook=new CrewTravel();
    private static final String[] PLANETS={"corellia","dantooine","dathomir","endor","hoth",
        "kashyyyk_main","lok","mustafar","naboo","rori","talus","tatooine","yavin4"};

    private static int actors() {
        return (int)entities.values().stream().filter(e->CrewTravel.TEMPLATE.equals(e.template)).count();
    }
    private static void invite(obj_id p) throws Exception {
        hook.cmdAiInvite(p,null,"",0);
    }
    private static void begin(String planet) throws Exception {
        reset();
        scene=planet;
        // The assistant must work without the optional staff range on every planet.
        config.remove("GameServer.rannikRangeX");
        config.remove("GameServer.rannikRangeZ");
        config.remove("GameServer.rannikRangeMarker");
        api.inspect("off");
        check(api.inspect("availability").equals("Crew paused"),"staff stop disables calls "+scene);
        obj_id caller=player(801,210,-500);
        invite(caller);
        check(actors()==0 && invites==0,"no calls until standby "+scene);
        check(api.inspect("status").equals("Offline") && api.inspect("commands").equals("Crew commands 8/8"),
              "idle scene "+scene);
        check(api.inspect("standby").equals("Crew on call"),"standby "+scene);
        check(api.inspect("availability").equals("Crew on call"),"armed readback "+scene);
        config.remove("GameServer.enableRannikTrial");
        check(api.inspect("availability").equals("Crew paused"),"configured pause "+scene);
        invite(caller);
        check(hook.cmdRannikInvite(caller,null,"rannik",0)==base_class.SCRIPT_CONTINUE &&
              actors()==0 && invites==0,"opt-out blocks both call paths "+scene);
        config.put("GameServer.enableRannikTrial","true");
    }
    private static void denied() throws Exception {
        for (String blocked:new String[]{"","space_corellia","space_tatooine",
            "tutorial","kashyyyk_north_dungeons","kashyyyk_rryatt_trail","future"}) {
            reset();
            scene=blocked;
            obj_id p=player(91,100,150);
            check(api.inspect("standby").startsWith("Wrong") && api.inspect("commands").startsWith("Wrong"),
                  "no operator access "+scene);
            check(api.inspect("availability").equals("Wrong scene or action"),"unknown scene "+scene);
            invite(p);
            hook.cmdRannikInvite(p,null,"Rannik",0);
            check(actors()==0 && joins==0 && invites==0,"fail closed "+scene);
        }
    }
    private static void world(String planet) throws Exception {
        begin(planet);
        obj_id p=player(9001,1034,-201), q=player(9002,1036,-201);
        for (String op:new String[]{"crew","heavy","grenadier"}) {
            String response=api.inspect(op);
            check(planet.equals("tatooine")?response.equals("Dev site unavailable"):response.startsWith("Wrong"),
                  "no fixed practice actor without configured range "+planet);
        }
        get(p).faction=1;
        invite(p);
        get(p).faction=0;
        get(p).combat=true;
        invite(p);
        get(p).combat=false;
        get(p).pos.cell=spawn("object/cell.iff",1034,-201);
        invite(p);
        get(p).pos.cell=null;
        config.put("wet","true");
        invite(p);
        config.remove("wet");
        check(actors()==0 && invites==0,"no faction, combat, cell or wet spawn "+scene);
        nameMatch=q;
        check(hook.cmdRannikInvite(p,null,"rannik",0)==base_class.SCRIPT_CONTINUE && actors()==0,
              "native player name wins "+scene);
        invite(p);
        nameMatch=null;
        check(hook.cmdRannikInvite(p,null,"Rannik",0)==base_class.SCRIPT_OVERRIDE,
              "duplicate name call stops before native lookup "+scene);
        obj_id bot=qa_commando.crewForCommand(p);
        check(bot!=null && actors()==1 && get(bot).pos.area.equals(scene) &&
              base_class.getDistance(bot,p)<=3.1,"button dispatch by ordinary player "+scene);
        invite(p);
        advance(8);
        check(invites==1 && joins==1 && get(p).group!=null && get(bot).group==get(p).group
              && get(get(p).group).leader==p,"one solo crew "+scene);
        check(api.inspect("availability").equals("Crew on call"),"readback while grouped "+scene);
        check(!get(bot).player && !get(bot).persisted && !get(bot).invulnerable &&
              base_class.getIntObjVar(bot,"denyLoot")==1 &&
              !get(bot).scripts.contains("systems.combat.credit_for_kills") &&
              !base_class.isIdValid(base_class.getObjectInSlot(bot,"inventory")),"loot isolation "+scene);
        get(p).target=q;
        hook.cmdAiAttack(p,q,"",0);
        advance(3);
        check(attacks.isEmpty() && shots.isEmpty(),"no player target "+scene);
        hook.cmdAiDismiss(p,null,"",0);
        advance(6);
        check(actors()==0 && get(p).group==null && api.inspect("status").equals("Offline"),"release "+scene);
        obj_id team=group(p,q);
        invite(q);
        get(q).pos.area="space_corellia";
        invite(p);
        get(q).pos.area=scene;
        check(actors()==0,"no nonleader or split group "+scene);
        check(hook.cmdRannikInvite(p,null," RANNIK ",0)==base_class.SCRIPT_OVERRIDE,"exact alias "+scene);
        advance(8);
        bot=qa_commando.crewForCommand(p);
        check(bot!=null && get(bot).group==team && get(team).leader==p && get(q).group==team,
              "existing group "+scene);
        move(p,1400,350);
        hook.cmdAiRecall(q,null,"",0);
        check(base_class.getDistance(bot,p)>100,"only leader recalls "+scene);
        hook.cmdAiRecall(p,null,"",0);
        check(base_class.getDistance(bot,p)<=4.6 && get(bot).group==team && actors()==1 &&
              get(bot).pos.area.equals(scene) && qa_commando.crewForCommand(p)==bot,
              "same-planet recall returns existing crew "+scene);
        api.inspect("off");
        advance(6);
        invite(p);
        check(actors()==0 && get(p).group==team && get(q).group==team,"operator off "+scene);
    }
    private static void concurrent(String planet) throws Exception {
        begin(planet);
        obj_id p=player(201,590,30), q=player(202,591,30), team=group(p,q);
        obj_id r=player(203,598,30), s=player(204,599,30), other=group(r,s);
        hook.cmdRannikInvite(p,null,"Rannik",0);
        invite(r);
        invite(p);
        invite(r);
        obj_id first=qa_commando.crewForCommand(p), second=qa_commando.crewForCommand(r);
        check(first!=null && second!=null && first!=second && actors()==2,"independent reservations");
        check(qa_commando.crewForCommand()==null,"staff diagnostics never choose a crew arbitrarily");
        check(!api.inspect("status").equals("Offline") && !api.inspect("standby").equals("Crew on call"),
              "no idle report while crews active");
        advance(8);
        check(invites==2 && joins==2 && get(first).group==team && get(second).group==other,
              "both groups join once");
        hook.cmdAiGuard(p,second,"",0);
        hook.cmdAiHoldFire(r,first,"",0);
        hook.cmdAiDismiss(s,second,"",0);
        api.OnHearSpeech(first,r,"Rannik follow me");
        check(qa_commando.num(first,"guard")==1 && qa_commando.num(first,"holdFire")==0 &&
              qa_commando.num(second,"guard")==0 && qa_commando.num(second,"holdFire")==1,
              "orders routed only to the issuing leader's actor");
        hook.cmdRannikGroupChat(p,null,"Rannik follow me",0);
        check(qa_commando.num(first,"guard")==0 && qa_commando.num(second,"holdFire")==1,
              "party chat stays in the party");
        get(team).leader=q;
        invite(q);
        hook.cmdAiGuard(p,null,"",0);
        check(actors()==2 && qa_commando.num(first,"guard")==0,"former leader cannot issue an order during transfer");
        advance(6);
        check(get(first)!=null && get(first).group==team && get(p).group==team && get(q).group==team &&
              get(team).leader==q && get(second).group==other && leaves==0 && joins==2,
              "leadership changes preserve both companions");
        invite(q);
        hook.cmdAiGuard(q,null,"",0);
        advance(3);
        check(qa_commando.crewForCommand(q)==first && qa_commando.num(first,"guard")==1 &&
              qa_commando.num(second,"guard")==0 && actors()==2 && joins==2 && invites==2,
              "the new leader directs the same actor without affecting the other party");
        get(q).connected=false;
        advance(6);
        check(get(first)==null && get(second).group==other && actors()==1,"disconnect isolated");
        get(q).connected=true;
        invite(q);
        advance(8);
        check(actors()==2,"restart independently");
        api.inspect("off");
        advance(7);
        check(actors()==0 && api.inspect("status").equals("Offline") && get(p).group==team &&
              get(q).group==team && get(r).group==other && get(s).group==other,"stop all without disband");
    }
    private static void registry() throws Exception {
        begin("corellia");
        obj_id p=player(101,20,30), q=player(102,28,30), group=group(p,q);
        invite(p);
        obj_id pending=qa_commando.crewForCommand(p);
        get(group).leader=q;
        invite(q);
        check(actors()==1,"pending party blocks another reservation after transfer");
        advance(6);
        check(get(pending)==null && get(p).group==group && get(q).group==group,"stale invitation retired");
        invite(q);
        obj_id bot=qa_commando.crewForCommand(q);
        get(bot).authoritative=false;
        obj_id solo=player(103,24,30);
        advance(3);
        invite(q);
        check(actors()==1 && qa_commando.crewForCommand(q)==null && !api.inspect("status").equals("Offline"),
              "uncertain authority cannot grant a duplicate reservation");
        check(invites==0 && joins==0,"pending tick paused without issuing commands");
        invite(solo);
        check(actors()==2,"unrelated party can dispatch during a known reservation handoff");
        get(bot).authoritative=true;
        advance(8);
        check(actors()==2 && joins==2 && invites==2 && get(bot).group==group && get(solo).group!=group,
              "both crews join with the original pending token");
        int sequence=qa_commando.num(bot,"sequence");
        get(bot).authoritative=false;
        advance(4);
        check(qa_commando.num(bot,"sequence")==sequence,"no actor mutation during handoff");
        get(bot).authoritative=true;
        advance(4);
        check(qa_commando.num(bot,"sequence")==sequence+4 && get(bot).group==group,
              "exactly one tick stream resumes after handoff");
        obj_id active=qa_commando.crewForCommand(q);
        // Simulate an unexpected loss of just one registry binding.
        api.OnDestroy(active);
        invite(q);
        advance(6);
        check(get(active)==null && actors()==1 && qa_commando.crewForCommand(solo)!=null,
              "orphan retires, other party stays attached");
        obj_id other=qa_commando.crewForCommand(solo);
        get(other).authoritative=false;
        api.inspect("off");
        advance(3);
        get(other).authoritative=true;
        advance(6);
        check(actors()==0 && get(solo).group==null,"deferred stop also retires safely");
        check(api.inspect("standby").equals("Crew on call"),"rearm after pause");
        invite(q);
        bot=qa_commando.crewForCommand(q);
        check(base_class.destroyObject(bot),"destroy an ungrouped pending actor");
        invite(q);
        advance(8);
        check(actors()==1 && qa_commando.crewForCommand(q)!=bot && joins==3,"stale entry released");
        api.inspect("off");
        advance(6);
        check(actors()==0,"clean shutdown");
    }
    static void run() throws Exception {
        denied();
        for (String planet:PLANETS) world(planet);
        concurrent("tatooine");
        concurrent("mustafar");
        registry();
        System.out.println("PASS 13 outdoor planets, independent parties, leader transfer and registration guards");
    }
}
