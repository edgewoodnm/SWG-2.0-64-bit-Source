package script.old_flurry;

import script.*;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

/** Roster changes are accepted only after the native party has been confirmed. */
final class PartyLifecycleTest {
    private static final CrewTravel cmd=new CrewTravel();
    private static final int X=590,Z=410;
    private static final String LIST="instance_data.player_list_1";
    private static obj_id leader,peer,extra,team,controller;

    private static int actors() {
        return (int)entities.values().stream().filter(e->CrewTravel.TEMPLATE.equals(e.template)).count();
    }
    private static void setup(boolean inside) throws Exception {
        reset();
        scene=inside?"dungeon1":"corellia";
        controller=null;
        if (inside) {
            controller=spawn("object/tangible/instance_controller.iff",X,Z);
            bindInstance(controller,"heroic_ig88",120);
        }
        leader=player(601,X,Z);
        peer=player(602,X+2,Z);
        extra=player(603,X+3,Z);
        team=group(leader,peer);
        if (inside) {
            obj_id building=spawn("object/building/dungeon/test.iff",X,Z);
            obj_id cell=spawn("object/cell/test.iff",X,Z);
            get(cell).container=building;
            get(cell).roomIndex=1;
            get(building).cells.put("entry",cell);
            for (obj_id human:new obj_id[]{leader,peer,extra})
                get(human).pos=new location(get(human).pos.x-X,0,1,scene,cell);
            get(controller).vars.put(LIST,leader+"_"+peer);
        }
        api.inspect("off");
        check("Crew on call".equals(api.inspect("standby")),"arm new party");
        cmd.cmdAiInvite(leader,null,"",0);
        a=qa_commando.crewForCommand(leader);
        check(a!=null && actors()==1 && get(a).group==null,"one pending actor");
    }
    private static void active(obj_id owner) throws Exception {
        check(get(a)!=null && actors()==1 && invites==1 && joins==1 && leaves==0 &&
            get(a).group==team && get(team).leader==owner && get(owner).group==team &&
            ref("leader")==owner && qa_commando.crewForCommand(owner)==a,
            "same companion remains bound to the current party leader");
    }
    private static boolean local(obj_id human) {
        for (int i=0;i<n("pcCount");i++) if (ref("pc"+i)==human) return true;
        return false;
    }
    private static void begin(boolean inside) throws Exception {
        setup(inside);
        advance(8);
        active(leader);
        check(n("pcCount")==2 && local(leader) && local(peer),"original party confirmed");
    }
    private static void release(obj_id owner) throws Exception {
        cmd.cmdAiDismiss(owner,null,"",0);
        advance(7);
        check(get(a)==null && actors()==0 && leaves==1 && get(owner).group==team &&
            get(team).leader==owner && "Offline".equals(api.inspect("status")),
            "leader can retire only the companion");
    }
    private static void pending(boolean queued) throws Exception {
        setup(false);
        if (queued) {
            joinDelay=4f;
            advance(3);
            check(joins==1 && get(a).group==null,"native join already queued");
        }
        get(peer).group=null;
        get(extra).group=team;
        advance(18);
        check(actors()==0 && (queued?joins==1:joins==0) && get(leader).group==team &&
            get(extra).group==team && get(peer).group==null && get(team).leader==leader &&
            "Offline".equals(api.inspect("status")),"member substitution cannot authorize a pending join");
    }
    private static obj_id enemy() {
        obj_id mob=spawn("object/mobile/womp_rat.iff",X+10,Z);
        get(mob).attackable=true;
        get(mob).level=85;
        get(mob).maxHealth=get(mob).health=50000;
        return mob;
    }
    private static void foot() throws Exception {
        begin(false);
        get(extra).group=team;
        move(leader,X+9,Z);
        advance(4);
        active(leader);
        check(local(extra) && local(peer) && n("pcCount")==3 && base_class.getDistance(a,leader)<=6,
            "following continues after another player joins");
        get(leader).intended=extra;
        cmd.cmdAiGuard(leader,extra,"target",0);
        check(ref("assigned")==extra,"a new local member may be guarded");
        cmd.cmdAiDismiss(extra,null,"",0);
        advance(2);
        active(leader);
        get(extra).group=null;
        move(leader,X+18,Z);
        advance(6);
        active(leader);
        check(!local(extra) && n("pcCount")==2 && ref("assigned")==null && base_class.getDistance(a,leader)<=6,
            "leaving the group cancels an assignment and returns the escort to the leader");
        int nearEnd=base_class.getCalendarTime()+3;
        qa_commando.put(a,"expiry",nearEnd);
        advance(8);
        active(leader);
        check(n("expiry")>base_class.getCalendarTime(),"confirmed membership renews lifetime before trial expiry");
        release(leader);
        check(get(peer).group==team && get(extra).group==null,"dismiss preserves human membership");
    }
    private static void remote() throws Exception {
        begin(false);
        obj_id mob=enemy();
        get(peer).pos.area="naboo";
        get(peer).authoritative=false;
        advance(3);
        active(leader);
        check(!local(peer) && get(peer).group==team,"a remote member is outside the local escort roster");
        get(peer).intended=mob;
        get(peer).combat=true;
        get(mob).combat=true;
        get(mob).target=peer;
        get(mob).vars.put("creditForKills.attackerList."+peer+".xp.rifle",400);
        get(mob).vars.put("creditForKills.timestamp",base_class.getGameTime());
        get(mob).vars.put("creditForKills.damageTally",400);
        int moved=get(a).relocations;
        cmd.cmdAiAttack(peer,mob,"",0);
        cmd.cmdAiRecall(peer,null,"",0);
        cmd.cmdAiHoldFire(peer,null,"",0);
        cmd.cmdAiGuard(peer,null,"",0);
        cmd.cmdRannikGroupChat(peer,null,"Rannik guard me",0);
        cmd.cmdAiDismiss(peer,null,"",0);
        advance(4);
        active(leader);
        check(attacks.isEmpty() && ref("ordered")==null && get(a).relocations==moved &&
            n("recallAfter")==0 && n("holdFire")==0 && n("guard")==0,
            "remote member cannot direct, recall, dismiss or trigger assistance");
        release(leader);
        check(get(peer).group==team,"remote teammate remains grouped");
    }
    private static void skiff() throws Exception {
        begin(false);
        obj_id ride=vehicle(leader,X,Z);
        advance(4);
        check(get(a).mount==ride && mounts==1,"companion starts seated");
        get(extra).group=team;
        move(ride,X+40,Z);
        advance(3);
        active(leader);
        check(local(extra) && get(a).mount==ride && mounts==1 && dismounts==0,
            "new teammate does not break a passenger seat");
        get(peer).group=null;
        move(ride,X+90,Z);
        advance(4);
        active(leader);
        check(!local(peer) && get(a).mount==ride && mounts==1 && dismounts==0 &&
            get(ride).driver==leader && get(leader).mount==ride,"leaving teammate does not disturb a moving skiff");
        release(leader);
        check(dismounts==1 && get(leader).mount==ride && get(extra).group==team,
            "dismiss while riding keeps the driver and remaining players");
    }
    private static void fight() throws Exception {
        begin(false);
        obj_id mob=enemy();
        get(leader).intended=mob;
        get(leader).combat=get(mob).combat=true;
        get(mob).target=leader;
        cmd.cmdAiAttack(leader,mob,"",0);
        advance(1);
        int first=attacks.size();
        check(first>0,"legal combat started before roster changes");
        get(extra).group=team;
        advance(3);
        active(leader);
        int next=attacks.size();
        check(next>first && local(extra) && get(a).facing==mob,"same fight continues after a join");
        get(peer).group=null;
        advance(3);
        active(leader);
        check(attacks.size()>next && !local(peer) && get(a).facing==mob,
            "same fight continues after a departure");
        release(leader);
    }
    private static void transfer() throws Exception {
        begin(false);
        get(extra).group=team;
        advance(3);
        get(team).leader=peer;
        get(leader).group=null;
        cmd.cmdAiDismiss(leader,null,"",0);
        advance(4);
        active(peer);
        check(!local(leader) && local(peer) && local(extra),"leadership can pass as original leader leaves");
        cmd.cmdAiHoldFire(leader,null,"",0);
        cmd.cmdAiDismiss(extra,null,"",0);
        advance(2);
        active(peer);
        check(n("holdFire")==0,"former leader and ordinary member cannot command or dismiss");
        cmd.cmdAiHoldFire(peer,null,"",0);
        check(n("holdFire")==1,"new leader directs the original companion");
        release(peer);
    }
    private static void instance() throws Exception {
        begin(true);
        String members=leader+"_"+peer+"_"+extra;
        get(controller).vars.put(LIST,members);
        get(extra).group=team;
        advance(4);
        active(leader);
        check(local(extra) && get(a).instanceController==controller && get(a).pos.cell==get(extra).pos.cell,
            "admitted local join keeps the instance companion");
        get(peer).group=null;
        get(controller).vars.put(LIST,leader+"_"+extra);
        advance(4);
        active(leader);
        check(!local(peer) && local(extra) && get(a).instanceController==controller &&
            (leader+"_"+extra).equals(get(controller).vars.get(LIST)),"departed teammate no longer needs instance membership");
        release(leader);
    }
    private static void fromSolo() throws Exception {
        reset();
        scene="corellia";
        api.inspect("off");
        check("Crew on call".equals(api.inspect("standby")),"solo late join standby");
        leader=player(711,X,Z);
        cmd.cmdAiInvite(leader,null,"",0);
        advance(8);
        a=qa_commando.crewForCommand(leader);
        team=get(leader).group;
        active(leader);
        check(n("pcCount")==1,"solo companion confirmed");
        peer=player(712,X+2,Z);
        get(peer).group=team;
        advance(3);
        active(leader);
        check(n("pcCount")==2 && local(peer),"first human invited after Rannik stays");
        release(leader);
    }
    static void run() throws Exception {
        fromSolo();
        pending(false);
        pending(true);
        foot();
        remote();
        skiff();
        fight();
        transfer();
        instance();
        System.out.println("PASS changing parties | pending invite, lifetime, travel, combat, instance and control");
    }
}
