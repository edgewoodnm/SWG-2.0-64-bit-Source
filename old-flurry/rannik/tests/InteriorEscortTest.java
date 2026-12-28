package script.old_flurry;

import script.*;
import java.util.List;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

/** Synthetic cell-local floors and adjacent portals. No installed map or player data. */
final class InteriorEscortTest {
    private static final CrewTravel commands=new CrewTravel();
    private static final int X=950, Z=1040;
    private static obj_id lead,peer,group,building,entry,back;
    private static int relocations;

    private static obj_id room(String name,int index) {
        obj_id cell=spawn("object/cell/cell.iff",X,Z);
        get(cell).container=building;
        get(cell).roomIndex=index;
        get(building).cells.put(name,cell);
        return cell;
    }
    private static void place(obj_id id,obj_id cell,float x,float z) {
        get(id).pos=cell==null ? new location(X+x,height,Z+z) :
            new location(x,cell==back?-2f:0f,z,scene,cell);
    }
    private static void joined(String type) throws Exception {
        reset();
        scene="dathomir";
        building=spawn("object/building/"+type+".iff",X,Z);
        entry=room("entry",1);
        back=room("back",2);
        lead=player(560,X,Z-2);
        peer=player(561,X,Z-3);
        group=group(lead,peer);
        check(api.inspect("standby").equals("Crew on call"),"start an exterior crew");
        commands.cmdAiInvite(lead,null,"",0);
        advance(8);
        a=qa_commando.crewForCommand(lead);
        check(get(a)!=null && get(a).group==group && joins==1,"crew established outdoors");
        relocations=get(a).relocations;
        get(a).routes.clear();
    }
    private static void roster() {
        check(get(a)!=null && get(a).group==group && get(lead).group==group && get(peer).group==group
            && get(group).leader==lead && joins==1 && leaves==0,"same NPC and two humans across portals");
        check(get(a).relocations==relocations && get(a).mount==null && mounts==0 &&
              get(lead).relocations==0 && get(peer).relocations==0,"walking only, no warps or mounts");
    }
    private static void reach(obj_id dest,float x,float z) {
        place(lead,dest,x,z);
        advance(8);
        roster();
        check(get(a).pos.cell==dest && base_class.getDistance(a,lead)<=6,
              "walk beside leader in the confirmed destination cell");
    }
    private static void dismiss() throws Exception {
        commands.cmdAiDismiss(lead,null,"",0);
        advance(6);
        check(get(a)==null && get(lead).group==group && get(peer).group==group
            && get(group).leader==lead && leaves==1,"dismiss preserves original player group");
    }
    private static void roundTrip(String type) throws Exception {
        joined(type);
        place(peer,entry,-2,0);
        advance(3);
        roster();
        check(get(a).pos.cell==null,"unassigned member entering first cannot pull the companion");
        reach(entry,2,3);
        check(get(a).routes.stream().anyMatch(p->p.cell==entry && p.area.equals(scene) &&
            Math.abs(p.x)<12 && Math.abs(p.z)<12),"path service receives interior coordinates");
        reach(back,8,6);
        commands.cmdAiRecall(lead,null,"",0);
        commands.cmdAiInvite(lead,null,"",0);
        advance(2);
        roster();
        check(n("recallAfter")==0 && invites==1 && get(a).pos.cell==back,
            "interior recall and duplicate invite stay blocked");
        reach(entry,2,1);
        reach(null,4,-6);
        check(get(a).crossings.equals(List.of(1,2,1,0)),"walk both ways through adjacent cells");
        place(peer,null,-1,-1);
        reach(null,16,-6);
        dismiss();
    }
    private static void refused(boolean lockCell,boolean blockActor) throws Exception {
        joined("player/shared_house");
        obj_id locked=lockCell?entry:building;
        get(locked).permissionsPublic=false;
        get(locked).allowed.add(blockActor?lead:a);
        place(lead,entry,1,3);
        advance(9);
        roster();
        check(get(a).pos.cell==null && get(a).routes.stream().noneMatch(p->p.cell!=null),
            "wait outside a private room unless both permissions pass");
        commands.cmdAiRecall(lead,null,"",0);
        roster();
        check(n("recallAfter")==0,"no recall into a restricted room");
        if (blockActor) {
            get(locked).allowed.add(a);
            advance(8);
            roster();
            check(get(a).pos.cell==entry,"permission restored without a new invitation");
        }
        reach(null,8,-5);
        dismiss();
    }
    private static void cave() throws Exception {
        joined("cave/rancor_cave");
        reach(entry,1,3);
        reach(back,7,2);
        obj_id target=spawn("object/mobile/rancor.iff",X,Z);
        get(target).attackable=true;
        get(target).health=get(target).maxHealth=50000;
        get(target).level=85;
        place(target,entry,14,2);
        config.put("openPortal","true");
        check(base_class.canSee(a,target) && base_class.getDistance(a,target)<64,
              "open portal fixture allows a sightline into another room");
        get(lead).intended=target;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        check(attacks.isEmpty() && shots.isEmpty(),"no fire into the next room");
        place(target,back,14,2);
        get(target).restricted=true;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        check(attacks.isEmpty(),"no PvP flagging attack in the same cell");
        get(target).restricted=false;
        get(target).visible=false;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        check(attacks.isEmpty(),"respect interior line of sight");
        get(target).visible=true;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        int fired=attacks.size();
        check(fired>0,"eligible ordinary rancor in the same room can be attacked");
        place(target,entry,14,2);
        advance(3);
        check(attacks.size()==fired,"cancel an active order when the target leaves the room");
        roster();
        dismiss();
    }
    private static void excluded() throws Exception {
        joined("general/room");
        place(lead,entry,1,2);
        get(lead).instanceController=spawn("object/tangible/instance_controller.iff",X,Z);
        Entity bot=get(a);
        advance(7);
        check(get(a)==null && bot.crossings.isEmpty() && bot.relocations==relocations &&
            get(lead).group==group && get(peer).group==group && get(group).leader==lead,
            "no implicit instance admission, release only the companion");
    }
    static void run() throws Exception {
        roundTrip("general/cantina");
        roundTrip("general/starport");
        roundTrip("player/house");
        for (boolean cell:new boolean[]{false,true})
            for (boolean actor:new boolean[]{false,true}) refused(cell,actor);
        cave();
        excluded();
        System.out.println("PASS interior escort | walking, permissions, outdoor return, same-cell PvE and instance guard");
    }
}
