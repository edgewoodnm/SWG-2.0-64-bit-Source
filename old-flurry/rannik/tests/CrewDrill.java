package script.old_flurry;
import static script.old_flurry.RangeTest.check;
import static script.old_flurry.RannikPlan.*;
import static script.old_flurry.RannikPlan.Move.*;
import static script.old_flurry.RannikPlan.State.*;

class CrewDrill {
    static void run() throws Exception {
        TravelDrill.run();
        RannikPlan r=new RannikPlan();
        check(!r.invite(1,false,true) && !r.invite(1,true,false),"authority and room");
        check(r.invite(1,true,true) && !r.invite(2,true,true),"busy");
        r.confirm(1,21,false,true);
        check(r.state==SOLO && r.leader==0,"no warp on rejection");
        check(r.invite(1,true,true),"second attempt");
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
        r.dismiss();
        check(r.state==SOLO && r.instance==0 && r.invite(2,true,true),"ready for a different crew");
        System.out.println("PASS offline invitation, warp, ship and ISD decisions only");
        Scene x=new Scene();
        check(r.assist(x)==HOLD,"wait for group confirmation");
        r.confirm(2,30,true,true);
        r.arrive(2,30,true);
        check(r.assist(null)==HOLD,"no observation");
        check(r.assist(x)==FOLLOW,"stay with leader until combat");
        x.hostile=true;
        check(r.assist(x)==FOLLOW,"avoid pulling unmarked hostiles");
        x.leaderTarget=true;
        check(r.assist(x)==ASSIST_LEADER,"engage hostile PvE target");
        x.immune=true;
        check(r.assist(x)==FOLLOW,"no attacks on immune targets");
        x.immune=false;
        x.playerTarget=true;
        check(r.assist(x)==HOLD,"player excluded");
        x.playerTarget=false;
        x.playerOwned=true;
        check(r.assist(x)==HOLD,"pet excluded");
        x.playerOwned=false;
        x.leaderInPvp=true;
        check(r.assist(x)==HOLD,"PvP excluded");
        x.leaderInPvp=false;
        x.down=true;
        check(r.assist(x)==HOLD,"no attacks while down");
        r.dismiss();
        System.out.println("PASS offline assistant decisions, group readiness, valid targets and PvP veto");
    }
}
