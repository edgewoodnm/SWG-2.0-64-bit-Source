package script.old_flurry;

import script.*;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

/** Admission and party isolation in synthetic copies of stock content. */
final class StockInstanceTest {
    private static final CrewTravel commands=new CrewTravel();
    private static final String LIST="instance_data.player_list_1";
    private static final int X=930,Z=1160;
    private static obj_id lead,peer,party,controller,cell;

    private static int actors() {
        return (int)entities.values().stream().filter(e->CrewTravel.TEMPLATE.equals(e.template)).count();
    }
    private static void place(obj_id who,int x,int z) {
        get(who).pos=cell==null ? new location(X+x,height,Z+z) : new location(x,0,z,scene,cell);
    }
    private static obj_id copy(String name,int x) {
        obj_id other=spawn("object/tangible/instance_controller.iff",x,Z);
        bindInstance(other,name,125);
        return other;
    }
    private static void start(String planet,String name,boolean inside) throws Exception {
        reset();
        a=controller=cell=null;
        scene=planet;
        api.inspect("off");
        check(api.inspect("standby").equals("Crew on call"),"arm allowed scene "+planet);
        if (name!=null) controller=copy(name,X);
        if (inside) {
            obj_id building=spawn("object/building/dungeon/test.iff",X,Z);
            cell=spawn("object/cell/cell.iff",X,Z);
            get(cell).container=building;
            get(cell).roomIndex=1;
            get(building).cells.put("hall",cell);
        }
        lead=player(260,X,Z);
        peer=player(261,X+2,Z);
        place(lead,0,0);
        place(peer,2,0);
        party=group(lead,peer);
    }
    private static void reject(String why) throws Exception {
        commands.cmdAiInvite(lead,null,"",0);
        commands.cmdAiRecall(lead,null,"",0);
        advance(6);
        check(actors()==0 && invites==0 && joins==0 && get(lead).group==party &&
            get(peer).group==party && get(party).leader==lead,why);
    }
    private static void denied() throws Exception {
        for (String world:new String[]{"adventure1","dungeon1"}) {
            start(world,null,false);
            reject("no unbound open-air dispatch in "+world);
            start(world,"unlisted_area",true);
            get(controller).vars.put(LIST,lead+"_"+peer);
            reject("unlisted area refused even with a roster in "+world);
        }
        start("mustafar",null,false);
        commands.cmdAiRecall(lead,null,"",0);
        check(actors()==0,"ordinary exterior Recall cannot create a companion");
        start("dungeon1","heroic_ig88",true);
        reject("missing player list");
        get(controller).vars.put(LIST,lead+"0_"+peer);
        reject("leader ID must be an entire token");
        get(controller).vars.put(LIST,""+lead);
        reject("second member missing from copy roster");
        get(controller).vars.put(LIST,lead+"_"+peer);
        get(controller).authoritative=false;
        reject("remote controller cannot authorize a dispatch");
        get(controller).authoritative=true;
        obj_id other=copy("heroic_ig88",X+420);
        get(other).vars.put(LIST,lead+"_"+peer);
        get(peer).instanceController=other;
        reject("two authoritative copies with the same name cannot share a crew");
        get(peer).instanceController=controller;
        commands.cmdAiRecall(peer,null,"",0);
        commands.cmdAiInvite(peer,null,"",0);
        check(actors()==0 && invites==0,"instance admission never gives nonleaders command rights");
    }
    private static void dispatch(boolean recall,int count,String name) throws Exception {
        if (recall) commands.cmdAiRecall(lead,null,"",0);
        else commands.cmdAiInvite(lead,null,"",0);
        check(actors()==1,(recall?"Recall":"Invite")+" starts the first dispatch "+name);
        commands.cmdAiInvite(lead,null,"",0);
        commands.cmdAiRecall(lead,null,"",0);
        advance(8);
        a=qa_commando.crewForCommand(lead);
        check(get(a)!=null && get(a).group==party && get(lead).group==party && get(peer).group==party &&
            get(party).leader==lead && actors()==1 && invites==count && joins==count &&
            get(a).pos.cell==cell && get(a).instanceController==controller &&
            base_class.getDistance(a,lead)>=0 && base_class.getDistance(a,lead)<=6,
            "exactly one admitted companion in "+name);
        check((lead+"_"+peer).equals(get(controller).vars.get(LIST)) && n("recallAfter")==0,
            "no player list writes or warp cooldown for initial dispatch "+name);
    }
    private static void recall(String name) throws Exception {
        place(lead,25,2);
        commands.cmdAiRecall(lead,null,"",0);
        check(n("recallAfter")==base_class.getCalendarTime()+15 && get(a).pos.cell==cell &&
            base_class.getDistance(a,lead)>=0 && base_class.getDistance(a,lead)<=5,
            "warp to the admitted party "+name);
        int moves=get(a).relocations;
        place(lead,0,0);
        commands.cmdAiRecall(lead,null,"",0);
        check(get(a).relocations==moves && base_class.getDistance(a,lead)>15 && actors()==1,
            "second warp waits for cooldown "+name);
        place(lead,25,2);
    }
    private static void boss(String name) throws Exception {
        obj_id target=spawn("object/mobile/test.iff",X+35,Z);
        get(target).attackable=true;
        get(target).level=90;
        get(target).maxHealth=get(target).health=50000;
        get(target).vars.put("boss",true);
        place(target,35,2);
        check(get(target).instanceController==controller,"boss bound to map copy "+name);
        obj_id other=copy(name,X+420);
        get(target).instanceController=other;
        get(lead).intended=target;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        check(attacks.isEmpty(),"never attack a boss belonging to another copy "+name);
        get(target).instanceController=controller;
        commands.cmdAiAttack(lead,target,"",0);
        advance(2);
        check(!attacks.isEmpty(),"same-copy boss in an admitted area "+name);
    }
    private static void released(String why) {
        advance(7);
        check(get(a)==null && actors()==0 && leaves==1 && get(lead).group==party && get(peer).group==party &&
            get(party).leader==lead,why);
    }
    private static void admitted(String planet,String name,boolean inside,boolean viaRecall) throws Exception {
        start(planet,name,inside);
        get(controller).vars.put(LIST,lead+"_"+peer);
        dispatch(viaRecall,1,name);
        recall(name);
        boss(name);
        commands.cmdAiDismiss(lead,null,"",0);
        released("leave human party intact on dismissal "+name);
    }
    private static void changed() throws Exception {
        String name="heroic_tusken_army";
        start("adventure1",name,false);
        get(controller).vars.put(LIST,lead+"_"+peer);
        dispatch(true,1,name);
        obj_id old=a;
        int moves=get(old).relocations;
        controller=copy(name,X+420);
        get(controller).vars.put(LIST,lead+"_"+peer);
        for (obj_id p:new obj_id[]{lead,peer}) {
            get(p).instanceController=controller;
            get(p).pos=new location(X+420,height,Z);
        }
        commands.cmdAiRecall(lead,null,"",0);
        check(actors()<=1 && (get(old)==null || get(old).relocations==moves),
            "never relocate the old companion across copies");
        released("retire before any replacement");
        dispatch(true,2,name);
        check(a!=old,"new command creates a separate companion after release");
        get(controller).vars.put(LIST,""+peer);
        advance(7);
        check(get(a)==null && actors()==0 && leaves==2 && get(lead).group==party && get(peer).group==party,
            "lost admission revokes crew without ejecting players");
    }
    static void run() throws Exception {
        denied();
        int ordinal=0;
        for (String id:new String[]{"heroic_axkva_min","heroic_ig88","heroic_star_destroyer","heroic_exar_kun"})
            admitted("dungeon1",id,true,ordinal++%2==0);
        admitted("adventure1","heroic_tusken_army",false,true);
        for (String id:new String[]{"uplink_cave","old_republic_facility","decrepit_droid_factory",
                "working_droid_factory","mustafar_droid_army","mustafar_volcano","sher_kar_cave","obiwan_crystal_cave"})
            admitted("mustafar",id,!id.equals("mustafar_droid_army") && !id.equals("mustafar_volcano"),ordinal++%2==0);
        changed();
        System.out.println("PASS 13 stock copies | authorization, duplicate calls, warp cooldown, boss boundaries and revocation");
    }
}
