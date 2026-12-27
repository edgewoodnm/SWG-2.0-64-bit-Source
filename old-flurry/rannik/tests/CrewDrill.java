package script.old_flurry;
import static script.old_flurry.RangeTest.check;
import static script.old_flurry.RannikPlan.*;
import static script.old_flurry.RannikPlan.Move.*;
import static script.old_flurry.RannikPlan.State.*;

class CrewDrill {
    static void run() throws Exception {
        TravelDrill.run();
        RannikPlan r=new RannikPlan();
        check(!r.invite(1,4,false,true) && !r.invite(1,4,true,false),"authority and room");
        check(r.invite(1,4,true,true) && !r.invite(2,7,true,true),"busy");
        r.confirm(1,21,false,true);
        check(r.state==SOLO && r.leader==0,"no warp on rejection");
        check(r.invite(1,5,true,true),"second attempt");
        r.confirm(1,21,true,false);
        check(r.state==WAIT,"blocked spot");
        r.confirm(1,21,true,true);
        r.arrive(1,22,true);
        check(r.state==WAIT,"promotion during arrival");
        r.confirm(1,22,true,true);
        r.arrive(1,22,true);
        check(r.state==FOLLOW_ASSIST,"follow and assist by default");
        check(!r.board(1,10,false,true) && !r.board(1,10,true,false),"private and full ship");
        check(r.board(1,10,true,true) && r.state==PASSENGER,"approved boarding");
        check(!r.enter(1,22,10,1,false,true,true) && !r.enter(1,22,11,1,true,true,true),"wait for pilot and exact ship");
        check(!r.enter(1,22,10,1,true,false,true) && !r.enter(1,22,10,1,true,true,false),"permission and capacity");
        check(r.enter(1,22,10,400,true,true,true) && r.state==ISD && r.instance==400,"admitted copy");
        check(r.dismiss()==5 && r.state==SOLO && r.instance==0 && r.invite(2,5,true,true),"resume and repeat");
        System.out.println("PASS offline invitation, warp, ship and ISD decisions only");
        String w="working_droid_factory",v="mustafar_volcano",b="mustafar_droid_army",o="old_republic_facility";
        String d="decrepit_droid_factory",s="sher_kar_cave",c="obiwan_crystal_cave";
        Scene x=new Scene(); x.hostile=x.leaderTarget=x.bomb=x.repair=x.bombReachable=true;
        check(decide(w,x)==FOCUS_BOMB,"bomb");
        x.bombReachable=false;x.distance=7;check(decide(w,x)==EVADE,"blast");
        x.bomb=false;check(decide(w,x)==FOCUS_REPAIR,"repair");
        x.repair=false;x.twins=true;x.gapBasisPoints=500;check(decide(w,x)==ASSIST_LEADER,"5 percent");
        x.gapBasisPoints++;check(decide(w,x)==HOLD_DAMAGE,"hold");
        x.higher=true;check(decide(w,x)==BALANCE,"balance");
        x.firstKillAge=14;check(decide(w,x)==BURN,"finish");x.firstKillAge=15;check(decide(w,x)==RESET_PAIR,"respawn");
        x.pulse=x.center=true;check(decide(w,x)==CLEAR_CENTER,"duality");
        x.center=false;x.staffedRooms=1;check(decide(w,x)==KEEP_ROOM_STAFFED,"human room");
        x.sustain=x.warning=true;check(decide(v,x)==EVADE,"HK warning");
        x.currentTarget=true;check(decide(v,x)==FOCUS_SUSTAINER,"sustainer");
        x.immune=true;check(decide(v,x)==FOLLOW,"no attack");x.immune=false;
        x.generator=x.commander=true;x.distance=40;check(decide(b,x)==DEFEND_GENERATOR,"generator");
        x.distance=41;check(decide(b,x)==FOCUS_COMMANDER,"commander");
        x.commander=false;x.markedDroid=true;check(decide(b,x)==CLEAR_DROIDS,"marked");
        x.markedDroid=false;check(decide(b,x)==WAIT_FOR_VICTORY,"victory");
        x.status=9;check(decide(o,x)==WAIT_FOR_ACCESS,"locked");
        x.open=true;check(decide(o,x)==COVER_INSTALL,"install");x.status++;check(decide(o,x)==COVER_USE,"use");
        x.burning=x.seesColonel=true;check(decide(d,x)==BREAK_SIGHT,"OR5");x.seesColonel=false;
        check(decide(d,x)==ASSIST_LEADER,"clear sightline");
        x.sapper=x.wave=true;x.distance=12;check(decide(s,x)==EVADE,"shockwave");
        x.distance=13;check(decide(s,x)==FOCUS_SAPPER,"sapper");
        x.windup=true;x.burstDamage=2000;check(decide(c,x)==ASSIST_LEADER,"interrupt threshold");
        x.burstDamage++;check(decide(c,x)==INTERRUPT,"crystal");
        for(String area:new String[]{w,v,b,o,d,s,c}) {
            x.playerTarget=true;check(decide(area,x)==HOLD,"player excluded");x.playerTarget=false;
            x.playerOwned=true;check(decide(area,x)==HOLD,"pet excluded");x.playerOwned=false;
            x.leaderInPvp=true;check(decide(area,x)==HOLD,"PvP excluded");x.leaderInPvp=false;
        }
        System.out.println("PASS decision drills for 7 Mustafar encounters, PvP veto in every scenario");
    }
}
