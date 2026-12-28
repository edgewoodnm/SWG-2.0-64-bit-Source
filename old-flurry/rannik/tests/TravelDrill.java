package script.old_flurry;

import script.obj_id;
import script.World;
import static script.World.get;
import static script.World.RANGE_X;
import static script.World.RANGE_Z;
import static script.old_flurry.GroundTravel.*;
import static script.old_flurry.GroundTravel.Action.*;
import static script.old_flurry.RangeTest.check;
import static script.old_flurry.RannikPlan.State.*;

final class TravelDrill {
    private static RannikPlan invited(String zone) {
        RannikPlan bot=new RannikPlan();
        check(!bot.startGround(zone,0,0),"no solo ride");
        check(bot.invite(7,true,true),"travel invitation");
        bot.confirm(7,11,true,true);
        bot.arrive(7,11,true);
        check(bot.startGround(zone,0,0) && !bot.startGround(zone,33,0),"start at verified arrival once");
        return bot;
    }
    private static Frame trip(long tick,String zone,Vehicle... offers) {
        Frame f=new Frame(tick,7,11,zone);
        f.leaderReady=f.roster=f.vehiclesAllowed=f.safeGround=true;
        f.leaderMount=20; f.leaderX=60; f.leaderZ=0;
        f.route=Route.CLEAR; f.offers=offers;
        return f;
    }
    private static Vehicle seat(long id,long party,long driver,String zone,boolean skiff) {
        Vehicle v=new Vehicle(id,party,driver,zone,skiff?SKIFF:"speeder",skiff);
        v.x=3; v.z=0; v.freeSeats=1;
        v.permitted=v.mountable=v.onLeaderRoute=true;
        return v;
    }
    private static void seats() {
        String z="tatooine";
        RannikPlan b=invited(z);
        GroundTravel g=b.ground;
        Vehicle lead=seat(20,7,11,z,false), second=seat(30,7,12,z,false);
        check(b.travel(trip(1,z,second,lead))==BOARD_LEADER && g.vehicle()==lead,"leader first despite ordering");
        check(lead.freeSeats==0 && second.freeSeats==1 && lead.hasPassenger(g),"only one seat taken");
        check(!b.board(7,90,true,true),"cannot board a ship from a car");
        lead.x=20;
        check(b.travel(trip(2,z,lead))==RIDE && g.x()==20,"stay on now full seat");
        lead.x=40;
        Frame stop=trip(3,z,lead); stop.leaderMount=0;
        check(b.travel(stop)==DISEMBARK && g.x()==40 && lead.freeSeats==1,"dismount at current location");
        check(b.travel(stop)==HOLD && lead.freeSeats==1,"no duplicate release");
        second.x=45;
        Frame race=trip(4,z,lead,second);
        lead.freeSeats=0;
        check(b.travel(race)==BOARD_GROUP && g.vehicle()==second,"lost leader seat, group seat at 5m");
        check(lead.freeSeats==0 && second.freeSeats==0,"no player eviction");
        second.permitted=false;
        check(b.travel(trip(5,z,lead,second))==CALL_SKIFF && second.freeSeats==1,"revocation returns only bot seat");
        Vehicle mine=g.vehicle();
        check(b.travel(trip(6,z,lead))==FOLLOW && g.vehicle()==mine,"one personal ride");
        b.dismiss();
        check(!g.active() && g.vehicle()==null,"dismissal clears personal ride");

        b=invited(z);
        Vehicle wrong=seat(20,8,11,z,false), far=seat(40,7,12,z,false), pvp=seat(41,7,13,z,false);
        Vehicle offRoute=seat(42,7,14,z,false), disabled=seat(43,7,15,z,false), stale=seat(44,7,16,"naboo",false);
        far.x=5.01; pvp.inPvp=true; offRoute.onLeaderRoute=false; disabled.mountable=false;
        Vehicle[] bad={wrong,null,far,pvp,offRoute,disabled,stale,second};
        check(b.travel(trip(1,z,bad))==CALL_SKIFF,"skip foreign, far, hostile, separated, disabled and private");
        for (Vehicle v:bad) if (v!=null) check(v.freeSeats==1,"refused seats intact");
        b.dismiss();
        b=invited(z);
        Vehicle shared=seat(20,7,17,z,false);
        check(b.travel(trip(1,z,shared))==BOARD_LEADER,"leader is also a passenger");
        shared.hit(500);
        check(b.travel(trip(2,z,shared))==CALL_SKIFF && shared.condition()==0,"recover after normal ride destroyed");
        System.out.println("PASS ground seats | leader then group then one private skiff, consent, seat loss, recovery");
    }

    private static void crossing() {
        String z="mustafar";
        RannikPlan b=invited(z);
        GroundTravel g=b.ground;
        Vehicle human=seat(20,7,11,z,true), regular=seat(30,7,12,z,false);
        Frame lava=trip(1,z,human,regular); lava.route=Route.LAVA;
        check(b.travel(lava)==BOARD_LEADER,"permitted safe group skiff on Mustafar");
        human.hit(20);
        check(human.condition()==80,"human ride with identical appearance remains vulnerable");
        human.hit(100);
        Frame recover=trip(2,z,human,regular);
        recover.safeGround=false; recover.route=Route.LAVA;
        check(b.travel(recover)==CALL_SKIFF && g.vehicle()!=human,"recover over lava");
        Vehicle own=g.vehicle();
        check(own.lavaSafe && SKIFF.equals(own.template) && own.freeSeats==0,"private lava skiff");
        RannikPlan.Scene assist=new RannikPlan.Scene();
        assist.hostile=assist.leaderTarget=true;
        check(b.assist(assist)==RannikPlan.Move.HOLD,"no mounted attack");
        own.hit(Integer.MAX_VALUE);
        check(own.condition()==100 && human.condition()==0,"explosion protection only on private skiff");
        RannikPlan other=invited(z);
        check(other.travel(trip(1,z,own))==CALL_SKIFF && other.ground.vehicle()!=own,"no borrowing bot skiffs");
        other.dismiss();
        double start=g.x();
        for(int i=3;i<=8;i++) {
            Frame f=trip(i,z);
            f.route=Route.LAVA; f.safeGround=false;
            f.leaderX=75; f.leaderZ=54;
            if (i>=6) f.leaderMount=0; // leader is on dry land while bot is still crossing
            double x=g.x(), oldZ=g.z();
            Action a=b.travel(f);
            double step=Math.hypot(g.x()-x,g.z()-oldZ);
            check((a==FOLLOW || a==HOLD) && step<=SPEED+1e-9 && g.vehicle()==own,"bounded pursuit, no warp or churn");
            own.hit(500);
            check(own.condition()==100 && g.x()==own.x && g.z()==own.z,"lava cannot destroy bot skiff");
        }
        check(g.x()>start+60 && Math.abs(Math.hypot(75-g.x(),54-g.z())-GAP)<1e-8,"reached far bank with following gap");
        Frame edge=trip(9,z);
        edge.route=Route.LAVA; edge.safeGround=false; edge.leaderMount=0;
        edge.leaderX=75; edge.leaderZ=54;
        edge.landingX=(75+g.x())/2; edge.landingZ=(54+g.z())/2;
        check(b.travel(edge)==FOLLOW && g.vehicle()==own && Math.hypot(g.x()-edge.landingX,g.z()-edge.landingZ)<1e-8,
            "follow gap ends over lava, close on a surveyed bank without dismounting");
        Frame bank=trip(10,z); bank.leaderMount=0; bank.leaderX=75; bank.leaderZ=54;
        check(b.travel(bank)==DISEMBARK && g.vehicle()==null && b.state==FOLLOW_ASSIST,"resume follow on foot");
        check(b.assist(assist)==RannikPlan.Move.ASSIST_LEADER,"PvE assist after landing");
        assist.playerTarget=true;
        check(b.assist(assist)==RannikPlan.Move.HOLD,"PvP veto after landing");
        check(b.board(7,33,true,true) && !g.active() && b.travel(trip(11,z))==HOLD,"ground cleanup before flight");

        b=invited(z);
        Frame hot=trip(1,z,regular); hot.route=Route.LAVA;
        check(b.travel(hot)==CALL_SKIFF && regular.freeSeats==1,"avoid unprotected passenger ride on hot route");
        Frame blocked=trip(2,z); blocked.route=Route.BLOCKED; blocked.safeGround=false;
        check(b.travel(blocked)==HOLD && b.ground.x()==0,"no driving through a blocked path");
        Frame fight=trip(3,z); fight.route=Route.LAVA; fight.safeGround=false; fight.combat=true;
        check(b.travel(fight)==HOLD && b.ground.vehicle()!=null,"no unsafe combat dismount");
        Frame down=trip(4,z); down.down=true;
        check(b.travel(down)==HOLD && b.ground.vehicle()==null && !b.board(7,88,true,true),
            "vehicle protection never protects the rider or authorizes flight while down");
        System.out.println("PASS Mustafar crossing | private skiff survives blasts and lava, safe exit, human vehicles unchanged");
    }

    private static void guards() {
        String z="tatooine";
        RannikPlan b=invited(z);
        Vehicle v=seat(20,7,11,z,false);
        Frame f=trip(1,z,v); f.vehiclesAllowed=false;
        check(b.travel(f)==HOLD && b.ground.vehicle()==null,"restricted area");
        f=trip(2,z,v); f.pvp=true; check(b.travel(f)==HOLD,"no PvP assistance");
        f=trip(3,z,v); f.down=true; check(b.travel(f)==HOLD,"no boarding while down");
        f=trip(4,z,v); f.leaderX=Double.NaN; check(b.travel(f)==HOLD,"unknown location");
        f=trip(5,z,v); f.route=Route.LAVA; check(b.travel(f)==HOLD,"no lava override outside Mustafar");
        f=trip(6,z,v); f.combat=true; check(b.travel(f)==HOLD && v.freeSeats==1,"no boarding in combat");
        f=trip(7,z,v); f.leaderMount=0; check(b.travel(f)==ON_FOOT,"foot leader");
        check(b.travel(trip(8,z,v))==BOARD_LEADER,"recover");
        check(b.travel(new Frame(8,7,99,z))==HOLD && v.freeSeats==0,"stale observation");
        check(b.travel(new Frame(9,8,11,z))==HOLD && v.freeSeats==0,"wrong group");
        v.inPvp=true;
        f=trip(9,z,v); f.route=Route.BLOCKED;
        check(b.travel(f)==HOLD && v.freeSeats==1,"lost authority on blocked path");
        v.inPvp=false;
        check(b.travel(trip(10,z,v))==BOARD_LEADER,"valid offer again");
        f=new Frame(11,7,12,z); f.roster=true;
        check(b.travel(f)==HOLD && b.state==WAIT && v.freeSeats==1 && !b.ground.active(),"promotion cancels seat");
        b.confirm(7,12,true,true); b.arrive(7,12,true);
        check(b.startGround(z,0,0),"new leader requires fresh arrival");
        check(b.travel(trip(10,z,v))==HOLD && b.leader==12 && b.state==FOLLOW_ASSIST,"old leader cannot regain control");
        check(b.travel(new Frame(12,7,12,z))==HOLD && b.state==SOLO && !b.ground.active()
            && !b.board(7,30,true,true),"roster loss clears travel rights");
        System.out.println("PASS ground travel guards | PvP, combat, restricted zones, stale observations, leader and roster changes");
    }

    private static void convoy() {
        String z="mustafar";
        RannikPlan b=invited(z);
        GroundTravel g=b.ground;
        check(b.travel(trip(0,z))==CALL_SKIFF,"leader leaves first");
        Vehicle own=g.vehicle();
        for(int tick=1; tick<=30; ++tick) {
            Frame f=trip(tick,z);
            f.leaderX=Math.min(15,tick)*12;
            f.leaderZ=Math.max(0,tick-15)*12;
            f.route=tick>=9 && tick<=18 ? Route.LAVA : Route.CLEAR;
            f.safeGround=f.route==Route.CLEAR;
            double x=g.x(),oldZ=g.z();
            check(b.travel(f)==FOLLOW && g.vehicle()==own,"one skiff through turn");
            check(Math.abs(Math.hypot(f.leaderX-g.x(),f.leaderZ-g.z())-GAP)<1e-8 &&
                Math.hypot(g.x()-x,g.z()-oldZ)<=SPEED,"moving leader tracked with gap");
        }
        Frame stop=trip(31,z); stop.leaderMount=0; stop.leaderX=stop.leaderZ=180;
        check(b.travel(stop)==DISEMBARK && g.vehicle()==null,"stow personal skiff at destination");
        System.out.println("PASS moving convoy | 30 ticks, 360 m leader route, turn, lava, no warp");
    }
    private static void passengerRules() throws Exception {
        RangeTest.setup("heavy");
        obj_id bot=RangeTest.a;
        obj_id lead=World.player(11,RANGE_X,RANGE_Z), driver=World.player(12,RANGE_X+3,RANGE_Z);
        obj_id party=World.group(lead,driver);
        obj_id v=World.spawn(SKIFF,RANGE_X+3,RANGE_Z);
        get(v).room=true;
        get(v).scripts.add("ai.pet");
        get(v).driver=get(v).master=driver;
        get(driver).mount=v;
        obj_id cd=World.spawn("object/intangible/vehicle/landspeeder_lava_skiff_pcd.iff",0,0);
        get(cd).objVars.put("ai.pet.trainedMount",1);
        get(v).control=cd;
        RangeTest.order(lead,0);
        check(RangeTest.ref("leader")==lead && get(bot).group==null,"real escort link stays outside roster");
        check(!script.library.vehicle.mountPermissionCheck(v,bot,false)
            && !PassengerCheck.allows(bot,party,lead,driver,v),"simulated group rule refuses escort alone");

        // Only the fake world supplies a hypothetical native roster. No roster command or slot edit in the actor.
        get(bot).group=party;
        Vehicle candidate=seat(30,7,12,"tatooine",true);
        candidate.permitted=PassengerCheck.allows(bot,party,lead,driver,v);
        RannikPlan b=invited("tatooine");
        check(candidate.permitted && b.travel(trip(1,"tatooine",candidate))==BOARD_GROUP,"confirmed passenger rules");
        b.dismiss();
        get(bot).combat=true;
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"simulated combat veto");
        get(bot).combat=false;
        get(bot).faction=1; get(driver).faction=2;
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"simulated faction veto");
        get(bot).faction=get(driver).faction=0;
        get(cd).objVars.clear();
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"simulated trained mount check");
        get(cd).objVars.put("ai.pet.trainedMount",1);
        get(v).room=false;
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"no passenger room");
        get(v).room=true;
        get(v).disabled=true;
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"disabled mount");
        get(v).disabled=false;
        get(bot).restricted=true;
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"restricted scene");
        get(bot).restricted=false;
        World.move(v,RANGE_X+6,RANGE_Z);
        check(!PassengerCheck.allows(bot,party,lead,driver,v),"too far for taming command");
        World.move(v,RANGE_X+5,RANGE_Z);
        check(PassengerCheck.allows(bot,party,lead,driver,v) && get(v).driver==driver
            && get(driver).mount==v && get(bot).mount==null && get(v).room,"read-only check at five meters");
        get(bot).group=null;
        RangeTest.api.inspect("off");
        World.reset();
        System.out.println("PASS simulated passenger rules | escort alone refused, simulated roster eligible, no mount issued");
    }
    static void run() throws Exception {seats(); crossing(); convoy(); guards(); passengerRules();}
}
