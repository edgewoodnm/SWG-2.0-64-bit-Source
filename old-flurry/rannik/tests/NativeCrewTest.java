package script.old_flurry;

import script.*;
import static script.World.*;
import static script.old_flurry.RangeTest.*;

/** Exercise the actual crew actor through radial replies, queued commands and observed engine state. */
final class NativeCrewTest {
    private static final int X=RANGE_X, Z=RANGE_Z;
    private static obj_id lead,peer,party;

    private static void start(boolean existing) throws Exception {
        setup("crew");
        lead=player(51,X,Z);
        peer=player(52,X+1,Z);
        party=existing ? group(lead,peer) : null;
        check(get(a).group==null && get(a).mount==null && invites==0,"crew waits for a player");
    }
    private static void open(obj_id p) throws Exception {
        api.OnObjectMenuSelect(a,p,menu_info_types.ITEM_USE);
        Page page=pages.get(p);
        check(page!=null && page.owner==a && page.options.length==3
            && page.options[0].contains("Invite") && page.options[1].contains("Dismiss")
            && page.options[2].contains("Status"),"crew actions only");
    }
    private static void click(obj_id p,int row) throws Exception {
        open(p);
        reply(p,row,true);
    }
    // A refused action may suppress its menu before either the request or the reply.
    private static void tryClick(obj_id p,int row) throws Exception {
        api.OnObjectMenuSelect(a,p,menu_info_types.ITEM_USE);
        if (pages.containsKey(p)) reply(p,row,true);
    }
    private static void quiet() {
        check(shots.isEmpty() && entities.values().stream().noneMatch(
            e->e.template.equals("object/mobile/tcg_target_dummy.iff")),"travel only, no targets or attacks");
    }
    private static void joined(boolean existing) throws Exception {
        start(existing);
        click(lead,0);
        tryClick(lead,0);
        tryClick(peer,0);
        advance(1.9f);
        check(invites==1 && joins==0 && get(a).group==null && mounts==0,"one invitation, delayed acceptance");
        advance(5);
        if (!existing) party=get(lead).group;
        check(party!=null && get(party).leader==lead && get(a)!=null && get(a).group==party &&
            get(lead).group==party && get(peer).group==(existing?party:null),"observed leader, bot and original members");
        check(invites==1 && joins==1 && leaves==0,"no duplicate invite or join");
        check(base_class.getGroupSize(party)==(existing?3:2) &&
            base_class.getPCGroupSize(party)==(existing?2:1),"one extra NPC, same human count");
        check(!base_class.isPlayer(a) && base_class.getObjectInSlot(a,"inventory")==null
            && base_class.getObjectInSlot(a,"mission_bag")==null && base_class.getNumItemsIn(a)==17,
            "native membership leaves Rannik without bags");
        check(api.OnAboutToReceiveItem(a,lead,lead,peer)==base_class.SCRIPT_OVERRIDE,"refuse item in group");
        check(api.inspect("status").contains("Crew"),"staff sees crew status");
        quiet();
    }
    private static void cleaned() throws Exception {
        advance(6);
        check(get(a)==null && api.inspect("status").equals("Offline"),"crew retired");
        check(get(lead)!=null && get(peer)!=null && shots.isEmpty(),"preserve both people");
        quiet();
    }
    private static void humansIntact() {
        check(get(lead).group==party && get(peer).group==party && get(party).leader==lead &&
            base_class.getGroupSize(party)==2,"original human party unchanged");
    }
    private static void passenger(obj_id v,obj_id driver) throws Exception {
        check(get(a)!=null && get(a).mount==v && get(a).container==v && "rider1".equals(get(a).slot),
            "reserved passenger slot confirmed");
        check(get(v).driver==driver && get(driver).mount==v && get(a).group!=null
            && get(a).group==get(driver).group,"same party driver remains in control");
        check(api.inspect("status").contains("Passenger"),"staff can locate mounted bot");
        quiet();
    }

    private static void rides() throws Exception {
        joined(false);
        move(lead,X+10,Z);
        advance(4);
        check(get(a).pos.x>X+5 && get(a).group==party,"follow leader on foot");
        obj_id v=vehicle(lead,X+10,Z);
        advance(3);
        passenger(v,lead);
        check(mounts==1,"no repeated board while seated");
        driverExit(v);
        advance(2);
        check(get(a)!=null && get(a).mount==null && get(a).group==party,"dismount without leaving party");
        click(lead,1);
        advance(4);
        check(api.inspect("status").contains("Crew ready"),"available after confirmed release");
        check(leaves==1 && get(lead).group==null && get(peer).group==null,"solo dismissal returns solo");
        api.inspect("off");
        cleaned();

        joined(true);
        tryClick(peer,1);
        obj_id alt=vehicle(peer,X+1,Z);
        advance(2);
        check(get(a).mount==null && mounts==0 && leaves==0,"nonleader cannot dismiss or start trip");
        v=vehicle(lead,X,Z);
        advance(3);
        passenger(v,lead);
        check(mounts==1 && get(alt).driver==peer,"prefer leader even when second vehicle came first");
        api.inspect("off");
        cleaned();
        humansIntact();
        check(dismounts==1 && leaves==1 && get(lead).mount==v && get(peer).mount==alt,
            "staff stop removes only Rannik from the ride and roster");

        joined(true);
        v=vehicle(lead,X,Z);
        alt=vehicle(peer,X+1,Z);
        get(v).room=false;
        advance(3);
        passenger(alt,peer);
        check(mounts==1 && !get(v).room,"full leader car stays full");
        api.inspect("pause");
        cleaned();
        humansIntact();
        check(get(v).driver==lead && get(alt).driver==peer,"pause only stops the bot");

        joined(true);
        v=vehicle(lead,X,Z);
        get(v).passengerSeats=2;
        get(peer).container=get(peer).mount=v;
        get(peer).slot="rider1";
        advance(3);
        check(get(a).mount==v && base_class.getObjectInSlot(v,"rider2")==a
            && base_class.getObjectInSlot(v,"rider1")==peer,"use next free passenger slot");
        api.inspect("off");
        cleaned();
        humansIntact();
        check(get(v).driver==lead && base_class.getObjectInSlot(v,"rider1")==peer
            && base_class.getObjectInSlot(v,"rider2")==null,"existing passenger left untouched");
        System.out.println("PASS native crew | consenting invite, delayed join, roster, follow, leader and alternate passenger, safe leave");
    }

    private static void permission() throws Exception {
        start(true);
        tryClick(peer,0);
        open(lead);
        reply(lead,0,false);
        click(lead,2);
        open(lead);
        move(lead,X+9,Z);
        reply(lead,0,true);
        move(lead,X,Z);
        open(lead);
        get(peer).combat=true;
        reply(lead,0,true);
        get(peer).combat=false;
        open(lead);
        get(lead).faction=1;
        reply(lead,0,true);
        get(lead).faction=0;
        open(lead);
        get(party).leader=peer;
        reply(lead,0,true);
        get(party).leader=lead;
        advance(5);
        check(invites==0 && joins==0 && leaves==0 && mounts==0,"eligibility rechecked when menu replies arrive");
        humansIntact();
        api.inspect("off");
        cleaned();

        start(true);
        click(lead,0);
        advance(1);
        api.inspect("off");
        cleaned();
        humansIntact();
        check(invites==1 && joins==0 && mounts==0,"pending acceptance cancelled on staff stop");

        start(true);
        dropJoin=true;
        click(lead,0);
        advance(18);
        cleaned();
        humansIntact();
        check(invites==1 && joins==1 && mounts==0,"queued join without membership times out safely");

        start(true);
        rejectJoin=true;
        click(lead,0);
        advance(15);
        cleaned();
        humansIntact();
        check(invites==1 && joins==1 && mounts==0,"failed join is not membership");

        start(true);
        partyLimit=2;
        click(lead,0);
        advance(18);
        check(get(a)==null || get(a).group==null,"full party never admits the bot");
        humansIntact();
        check(invites<=1 && joins<=1 && mounts==0,"no retries or seat on full party");
        api.inspect("off");
        cleaned();
    }
    private static void guards() throws Exception {
        joined(false);
        obj_id parked=vehicle(lead,X+4,Z);
        check(!get(parked).scripts.contains("ai.pet") && get(parked).objVars.containsKey("vehicularTestBed"),
            "a called skiff uses the vehicle marker without a pet script");
        get(parked).objVars.remove("vehicularTestBed");
        advance(5);
        check(mounts==0 && api.inspect("status").contains("vehicle script missing"),
            "a vehicle with neither mount identity is refused");
        get(parked).objVars.put("vehicularTestBed",1);
        get(get(parked).control).objVars.remove("ai.pet.trainedMount");
        advance(2);
        check(mounts==0 && api.inspect("status").contains("mount eligibility denied"),
            "vehicle marker never bypasses control device eligibility");
        get(get(parked).control).objVars.put("ai.pet.trainedMount",1);
        advance(2);
        passenger(parked,lead);
        check(mounts==1 && leaves==0,"called skiff seats the passenger and retains the human driver");
        driverExit(parked);
        advance(2);
        check(get(a).group==party && get(a).mount==null,"driver exit restores foot follow");
        api.inspect("off");
        cleaned();

        joined(false);
        obj_id skiff=vehicle(lead,X,Z);
        get(lead).inWorld=false;
        get(lead).container=skiff;
        get(skiff).room=false;
        rejectBike=true; // Even when the backup cannot deploy, do not spam the driver.
        advance(20);
        check(api.inspect("status").contains("no passenger space") && get(lead).messages.stream()
            .filter(m->m.contains("still on foot")).count()==1,"stable refusal reported once");
        rejectBike=false;
        get(skiff).room=true;
        advance(1);
        passenger(skiff,lead);
        check(get(lead).messages.stream().filter(m->m.contains("boarded passenger seat 1")).count()==1,
            "transient seat refusal clears on next tick with a contained driver");
        get(lead).inWorld=true;
        driverExit(skiff);
        advance(2);
        check(api.inspect("status").contains("Following on foot"),"clear previous status on exit");
        api.inspect("off");
        cleaned();

        joined(true);
        obj_id v=vehicle(lead,X,Z);
        get(v).room=false;
        advance(3);
        check(get(a).mount==null && get(a).group==party && mounts==0,"no available seat");
        get(v).room=true;
        get(v).disabled=true;
        advance(2);
        check(get(a).mount==null && mounts==0,"disabled vehicle");
        get(v).disabled=false;
        get(a).riderSlots=false;
        advance(2);
        check(get(a).mount==null && mounts==0,"incompatible NPC slot arrangement blocks mount call");
        get(a).riderSlots=true;
        rejectMount=true;
        advance(2);
        check(get(a).mount==null && mounts>=1 && get(v).driver==lead,"rejected mount remains on foot");
        int before=mounts;
        rejectMount=false;
        get(peer).combat=true;
        advance(22);
        check(get(a).group==party && get(a).mount==null && mounts==before && leaves==0 &&
            get(a).destination==null && api.inspect("status").contains("No active PvE target"),
            "a fighting peer pauses boarding and clears stall timers without releasing the reservation");
        get(peer).combat=false;
        advance(3);
        passenger(v,lead);
        get(lead).combat=true;
        advance(6);
        passenger(v,lead);
        check(mounts==before+1 && dismounts==0,"keep previously validated seat while driver fights");
        driverExit(v);
        advance(3);
        check(get(a).group==party && get(a).mount==null && get(a).destination==null,
            "driver exit during combat preserves the group on foot");
        get(lead).combat=false;
        move(lead,X+11,Z);
        advance(5);
        check(get(a).pos.x>X+5 && leaves==0,"resume foot follow after combat");
        api.inspect("off");
        cleaned();
        humansIntact();

        joined(false);
        get(lead).combat=true;
        move(lead,X+12,Z);
        advance(24);
        check(get(a).group==party && get(a).destination==null && joins==1 && leaves==0 &&
            get(a).pos.x>X+5 && shots.isEmpty() && attacks.isEmpty(),"keep following when flagged without an active target");
        get(a).combat=true;
        get(lead).combat=false;
        advance(6);
        check(get(a).group==party && get(a).destination==null && shots.isEmpty() && mounts==0,
            "a lingering combat flag on Rannik does not select a target");
        get(a).combat=false;
        advance(5);
        check(get(a).pos.x>X+5 && get(a).group==party,"solo leader follow resumes on same reservation");
        get(lead).combat=true;
        get(lead).faction=1;
        cleaned();
        check(mounts==0 && leaves==1,"combat pause never overrides PvP protection");

        joined(true);
        get(lead).connected=false;
        cleaned();
        humansIntact();
        joined(true);
        get(peer).faction=1;
        cleaned();
        humansIntact();
        joined(true);
        get(a).group=null;
        advance(3);
        check(api.inspect("status").contains("Crew ready"),"kick releases crew reservation");
        api.inspect("off");
        cleaned();
        humansIntact();
        check(leaves==0 && invites==1,"no rejoin on kick");
        start(true);
        move(peer,X+95,Z);
        click(lead,0);
        advance(3);
        check(invites==0 && joins==0,"initial crew invitation still requires a nearby roster");
        api.inspect("off");
        cleaned();
        humansIntact();
        System.out.println("PASS crew guards | invitation authority, full group, lost join, full seat, combat, PvP, logout, kick and rendezvous");
    }
    private static void outdoorTravel() throws Exception {
        joined(true);
        obj_id v=vehicle(lead,X,Z);
        advance(2);
        passenger(v,lead);
        move(v,X+95,Z);
        advance(3);
        passenger(v,lead);
        move(v,-1400,2300);
        advance(5);
        passenger(v,lead);
        check(api.inspect("crew").equals("Already running") && mounts==1 && leaves==0,
            "mounted crew beyond the staff scan remains the only session");
        driverExit(v);
        move(lead,-1386,2300);
        advance(5);
        check(get(a).mount==null && Math.abs(base_class.getDistance(a,lead)-4)<0.6 && get(a).group==party,
            "resume on foot after remote dismount");
        v=vehicle(lead,-1386,2300);
        advance(3);
        passenger(v,lead);
        driverExit(v);
        advance(2);
        leaveDelay=4f;
        click(lead,1);
        advance(2);
        check(get(a)!=null && get(a).group==party && get(a).mount==null && leaves==1,
            "remote dismissal waits for roster confirmation");
        cleaned();
        humansIntact();

        joined(true);
        v=vehicle(lead,X+20,Z);
        get(v).room=false;
        obj_id alt=vehicle(peer,X,Z);
        advance(1);
        check(mounts==0,"alternate vehicle must be near the leader for initial boarding");
        move(v,X,Z);
        advance(4);
        passenger(alt,peer);
        move(v,1700,-2000);
        move(alt,1800,-2000);
        advance(4);
        passenger(alt,peer);
        check(mounts==1 && dismounts==0,"a split convoy keeps the passenger on the original vehicle");
        api.inspect("off");
        cleaned();
        humansIntact();
        check(dismounts==1 && get(lead).mount==v && get(peer).mount==alt,
            "remote staff stop leaves both drivers in control");

        joined(true);
        v=vehicle(lead,X,Z);
        advance(2);
        move(v,1600,-2300);
        advance(2);
        passenger(v,lead);
        get(peer).pos.area="naboo";
        advance(5);
        passenger(v,lead);
        check(leaves==0 && dismounts==0,"a teammate on another planet cannot unseat the escort");
        api.inspect("off");
        cleaned();
        humansIntact();
        check(get(lead).mount==v && dismounts==1,"staff stop safely releases the seat");

        joined(true);
        move(lead,-1000,2000);
        get(lead).pos.cell=spawn("object/cell.iff",-1000,2000);
        cleaned();
        humansIntact();
        check(leaves==1,"an unregistered interior cell still ends the travel trial");
        System.out.println("PASS outdoor Tatooine crew | long ride, reboard, convoy, remote release and scene guards");
    }
    private static void convoyRecovery() throws Exception {
        start(false);
        get(a).combat=true;
        get(a).health-=175;
        int hp=get(a).health;
        advance(20);
        check(get(a)!=null && api.inspect("status").contains("waiting for combat") &&
            get(a).health==hp && !get(a).invulnerable && shots.isEmpty() && leaves==0 &&
            invites==0 && mounts==0 && "Active".equals(api.inspect("last")),
            "an idle actor survives a nonlethal ground hit with no retaliation or free heal");
        get(a).combat=false;
        advance(2);
        check(api.inspect("status").contains("Crew ready"),"ready after nearby fire clears");
        click(lead,0);
        advance(6);
        party=get(lead).group;
        check(get(a).group==party && party!=null && joins==1,"same actor can accept an invitation afterward");
        obj_id ride=vehicle(lead,X,Z);
        advance(3);
        passenger(ride,lead);
        api.inspect("off");
        cleaned();
        check(api.inspect("last").startsWith("Staff stop"),"record explicit shutdown");
        start(false);
        get(a).combat=true;
        get(a).health=1;
        cleaned();
        check(api.inspect("last").startsWith("Down or incapacitated") && api.inspect("last").contains("combat 1"),
            "a real down still stops the trial and leaves an explanation");

        joined(false);
        get(a).stuck=true;
        obj_id skiff=vehicle(lead,X+16,Z);
        advance(18);
        check(get(a)!=null && get(a).group==party && get(a).destination==null &&
            get(a).pos.x==X && leaves==0 && mounts==0,
            "a blocked route to the skiff must not retire the passenger");
        move(skiff,X+2,Z);
        advance(1.1f);
        passenger(skiff,lead);
        check(mounts==1,"boarding still runs during a path retry delay");
        get(a).stuck=false;
        move(skiff,X+22,Z);
        advance(9);
        passenger(skiff,lead);
        check(get(a).pos.x==X+22 && mounts==1 && dismounts==0,"same seat through movement and gear refresh");
        get(a).combat=true;
        advance(4);
        check(get(a).mount==null && get(a).group==party && get(lead).mount==skiff &&
            get(skiff).driver==lead && dismounts==1 && leaves==0 && mounts==1,
            "a combat-blocked passenger leaves only his own seat and holds the group");
        get(a).combat=false;
        advance(3);
        passenger(skiff,lead);
        check(mounts==2 && dismounts==1,"reboard once permission returns");
        api.inspect("off");
        cleaned();

        joined(false);
        get(a).stuck=true;
        move(lead,X+16,Z);
        advance(18);
        check(api.inspect("status").contains("Path blocked") && get(a).pos.x==X && leaves==0,
            "blocked walking route pauses without warping");
        get(a).stuck=false;
        advance(9);
        check(get(a).pos.x>X+10 && get(a).group==party && joins==1,"recover on foot without a new invitation");
        skiff=vehicle(lead,X+16,Z);
        advance(2);
        passenger(skiff,lead);
        get(a).mount=null; // exercise delayed slot removal during driver exit
        advance(2);
        check(get(a).group==party && mounts==1 && dismounts==0 && get(a).destination==null,
            "never reboard or path while an old seat is still occupied");
        get(a).container=null;
        get(a).slot="";
        advance(2);
        passenger(skiff,lead);
        check(mounts==2 && leaves==0,"boarding resumes when the stale slot clears");
        api.inspect("off");
        cleaned();

        start(false);
        joinDelay=1.25f;
        click(lead,0);
        advance(3.5f);
        party=get(lead).group;
        check(party!=null && get(a).group==party && !api.inspect("status").contains("Following"),
            "roster updates between script ticks");
        get(lead).combat=true;
        advance(4);
        check(get(a)!=null && get(a).group==party && api.inspect("status").contains("No active PvE target")
            && joins==1 && leaves==0 && mounts==0,"combat immediately after native join keeps the original roster");
        get(lead).combat=false;
        advance(2);
        check(api.inspect("status").contains("Following on foot"),"follow resumes after immediate combat");
        api.inspect("off");
        cleaned();
        System.out.println("PASS crew convoy recovery | blocked approach, moving skiff, passenger combat and roster timing");
    }
    private static void races() throws Exception {
        start(true);
        click(lead,0);
        advance(3);
        check(joins==1 && get(a).group==null,"join already queued and server has yet to confirm");
        api.inspect("off");
        advance(10);
        cleaned();
        humansIntact();
        check(joins==1 && mounts==0 && leaves==1,"late join after stop reconciled by leaving exactly once");

        // A stale invitation without an acknowledgment cannot authorize a later group's join.
        start(true);
        dropCallbacks=true;
        obj_id stranger=player(54,X,Z);
        obj_id foreignCar=vehicle(stranger,X,Z);
        check(World.invite(stranger,a),"pending third-party invitation");
        advance(0.4f);
        check(get(a).pendingInviter==stranger,"competing invitation reached server");
        dropCallbacks=false;
        tryClick(lead,0);
        advance(16);
        check(joins==0 && mounts==0 && get(stranger).group==null && get(stranger).mount==foreignCar
            && (get(a)==null || get(a).group==null),"no stranger escort, seat, or lingering membership");
        humansIntact();
        api.inspect("off");
        cleaned();

        joined(true);
        obj_id substitute=player(53,X,Z);
        get(peer).group=null;
        get(substitute).group=party;
        check(base_class.getGroupSize(party)==3,"same-size roster change");
        advance(4);
        check(get(a)!=null && get(a).group==party && leaves==0 && joins==1 &&
            ref("leader")==lead,"a confirmed group can replace a teammate");
        api.inspect("off");
        cleaned();
        check(leaves==1 && get(substitute).group==party && get(lead).group==party && get(peer).group==null,
            "member identity checked without moving either human");

        // Native leave as the group leader could disband the party. Hold for a human removal instead.
        joined(true);
        obj_id v=vehicle(lead,X,Z);
        advance(2);
        passenger(v,lead);
        get(party).leader=a;
        advance(4);
        api.inspect("off");
        advance(6);
        check(get(a)!=null && get(a).mount==null && get(a).destination==null && get(a).group==party
            && get(party).leader==a && get(lead).mount==v && leaves==0,"never disband or destroy a grouped leader");
        get(party).leader=lead;
        get(a).group=null;
        cleaned();
        humansIntact();
        check(leaves==0,"manual removal completes safety hold");
        System.out.println("PASS crew races | late join after stop, mismatched inviter, roster substitution and accidental leadership");
    }
    private static void exclusive() throws Exception {
        start(true);
        obj_id other=player(61,X,Z+1), mate=player(62,X,Z+2);
        obj_id second=group(other,mate);
        // A targeted /invite, without opening Rannik's radial menu.
        check(World.invite(lead,a) && World.invite(other,a),"two real invite requests in flight");
        advance(1);
        check(get(a).group==null && ref("leader")==lead,"first eligible invitation reserved");
        click(other,0);
        advance(2);
        check(joins==1 && get(a).group==null,"one pending join");
        check(World.invite(other,a),"competing request while native join outstanding");
        advance(4);
        check(get(a).group==party && ref("leader")==lead && joins==1
            && base_class.getGroupSize(second)==2,"first party has exclusive membership");
        obj_id firstRide=vehicle(lead,X,Z);
        obj_id secondRide=vehicle(other,X,Z+1);
        advance(3);
        passenger(firstRide,lead);
        click(other,1);
        click(other,0);
        World.invite(other,a);
        advance(3);
        check(get(a).group==party && get(a).mount==firstRide && leaves==0 && joins==1,
            "busy actor refuses another party, seat and dismissal");
        driverExit(firstRide);
        advance(2);
        leaveDelay=4f;
        click(lead,1);
        advance(2);
        click(other,0);
        World.invite(other,a);
        advance(1);
        check(leaves==1 && joins==1 && get(a).group==party && get(a).mount==null,
            "still reserved during delayed leave");
        advance(4);
        check(get(a).group==null && ref("leader")==null && ref("group")==null
            && api.inspect("status").contains("Crew ready"),"released only after observed exit");
        humansIntact();
        driverExit(secondRide);
        check(World.invite(other,a),"second party sends fresh invite");
        advance(6);
        check(joins==2 && get(a).group==second && ref("leader")==other,"same Rannik now available to another party");
        humansIntact();
        secondRide=vehicle(other,X,Z+1);
        advance(2);
        passenger(secondRide,other);
        api.inspect("off");
        cleaned();
        humansIntact();
        check(get(other).group==second && get(mate).group==second && get(second).leader==other &&
            base_class.getGroupSize(second)==2 && get(other).mount==secondRide,"second party preserved");

        start(true);
        dropLeave=true;
        click(lead,0);
        advance(6);
        click(lead,1);
        advance(10);
        check(get(a).group==party && leaves==1 && api.inspect("status").contains("blocked"),
            "no retry storm or reuse on missing leave response");
        get(a).group=null;
        advance(2);
        check(api.inspect("status").contains("Crew ready"),"manual removal confirms exit");
        api.inspect("off");
        cleaned();
        System.out.println("PASS one group per actor | simultaneous targeted invites, late leave, second party, both human rosters intact");
    }
    private static java.util.List<String> radio(obj_id p) {
        java.util.List<String> lines=new java.util.ArrayList<>();
        for (String msg:get(p).messages) if (msg.startsWith("[AI] Rannik - ")) lines.add(msg);
        return lines;
    }
    private static void radioOrders() throws Exception {
        CrewTravel hook=new CrewTravel();
        start(false);
        move(lead,1900,-4500);
        check(hook.cmdRannikInvite(lead,null,"Rannik Two",0)==base_class.SCRIPT_CONTINUE &&
            hook.cmdRannikInvite(lead,peer,"Rannik",0)==base_class.SCRIPT_CONTINUE,"preserve names and targets");
        nameMatch=peer;
        check(hook.cmdRannikInvite(lead,null,"Rannik",0)==base_class.SCRIPT_CONTINUE,"real player takes precedence");
        nameMatch=null;
        get(lead).faction=1;
        hook.cmdAiInvite(lead,null,"",0);
        get(lead).faction=0;
        get(lead).combat=true;
        hook.cmdAiInvite(lead,null,"",0);
        get(lead).combat=false;
        advance(2);
        check(invites==0 && get(a).group==null,"no PvP or combat invites");
        check(hook.cmdRannikInvite(lead,null,"  rAnNik ",0)==base_class.SCRIPT_OVERRIDE,"reserve by exact name");
        hook.cmdAiInvite(lead,null,"",0);
        advance(1.5f);
        check(invites==1 && joins==0 && get(a).pos.x==X,"no teleport before group confirmation");
        advance(7);
        party=get(lead).group;
        check(party!=null && get(a).group==party && get(peer).group==null && joins==1,"one named reservation");
        check(Math.abs(base_class.getDistance(a,lead)-4)<0.6,"arrive in formation outdoors");
        check(radio(lead).size()==1 && radio(lead).get(0).equals("[AI] Rannik - Reporting for duty!") && radio(peer).isEmpty(),
            "one greeting for the confirmed party only");
        hook.cmdAiGuard(peer,null,"",0);
        hook.cmdAiDismiss(peer,null,"",0);
        api.OnHearSpeech(a,peer,"Rannik follow me");
        api.OnHearSpeech(a,lead,"follow me");
        api.OnHearSpeech(a,lead,"Rannik should not follow me");
        check(speech.isEmpty() && radio(lead).size()==1 && qa_commando.num(a,"guard")==0,"other players and chatter ignored");
        api.OnHearSpeech(a,lead,"Hey Rakkin, hello!");
        check(speech.size()==1 && speech.get(0).equals("Rannik here. What's the plan?"),"spatial personality and alias");
        api.OnHearSpeech(a,lead,"follow me");
        check(speech.size()==2,"orders are acknowledged during conversational cooldown");
        advance(3);
        api.OnHearSpeech(a,lead,"protect me");
        advance(3);
        check(speech.size()==3 && speech.get(2).startsWith("Roger") && Math.abs(base_class.getDistance(a,lead)-2.5)<0.6,
            "bodyguard spacing");
        hook.cmdAiHoldFire(lead,peer,"",0);
        hook.cmdAiHoldFire(lead,peer,"",0);
        check(qa_commando.num(a,"holdFire")==1 && radio(lead).size()==2 && radio(lead).get(1).contains("Holding fire"),"quiet repeated button");
        hook.cmdAiFollow(lead,null,"",0);
        check(radio(lead).size()==3,"different same-second clicks each get a reply");
        advance(4);
        check(qa_commando.num(a,"guard")==0 && qa_commando.num(a,"holdFire")==1
            && Math.abs(base_class.getDistance(a,lead)-4)<0.6,"follow does not release hold fire");
        move(lead,get(a).pos.x,get(a).pos.z);
        advance(3);
        check(base_class.getDistance(a,lead)>3.4f,"step away if leader stands on actor");
        check(hook.cmdRannikGroupChat(lead,null,"Let's do heroics!",0)==base_class.SCRIPT_CONTINUE &&
            radio(lead).get(radio(lead).size()-1).endsWith("Let's go!"),"party reply preserves native chat");
        advance(32);
        int n=radio(lead).size();
        hook.cmdRannikGroupChat(lead,null,"guard",0);
        hook.cmdRannikGroupChat(lead,null,"Rannik - please echo this",0);
        check(radio(lead).size()==n && qa_commando.num(a,"guard")==0,"context expires and free text is never echoed");
        obj_id v=vehicle(lead,get(lead).pos.x,get(lead).pos.z);
        advance(2);
        passenger(v,lead);
        hook.cmdAiGuard(lead,null,"",0);
        advance(2);
        hook.cmdAiStatus(lead,null,"",0);
        check(radio(lead).get(radio(lead).size()-1).contains("Passenger seat 1"),"button reads the verified seat");
        hook.cmdAiDismiss(lead,null,"",0);
        cleaned();
        check(leaves==1 && get(lead).mount==v,"dismiss leaves the driver's skiff alone");
        start(true);
        move(lead,1750,-4100);
        noLanding=true;
        hook.cmdAiInvite(lead,null,"",0);
        advance(8);
        check(get(a)!=null && get(a).pos.x==X && radio(lead).isEmpty() && api.inspect("status").contains("Crew ready"),
            "no unsafe landing or greeting");
        humansIntact();
        api.inspect("off");
        cleaned();
        joined(true);
        advance(3);
        check(radio(lead).size()==1 && radio(lead).equals(radio(peer)),"exactly one greeting reaches both humans");
        hook.cmdAiGuard(lead,null,"",0);
        check(radio(lead).size()==2 && radio(lead).equals(radio(peer)),"group hears a button once");
        get(peer).faction=1;
        hook.cmdAiFollow(lead,null,"",0);
        check(radio(peer).size()==2 && qa_commando.num(a,"guard")==1,"changed eligibility blocks orders and chat");
        cleaned();
        get(peer).faction=0;
        hook.cmdAiInvite(peer,null,"",0);
        check(api.inspect("status").equals("Offline"),"a nonleader cannot summon a fresh actor");
        move(lead,-702,2330);
        hook.cmdAiInvite(lead,null,"",0);
        a=named("[AI] Rannik <SKYNT>");
        advance(8);
        check(get(a).group==party && base_class.getDistance(a,lead)<=4.6 && radio(lead).size()==3 &&
            radio(peer).equals(radio(lead)),"green button starts a fresh trial at the original group leader");
        api.inspect("off");
        cleaned();
        hook.cmdAiInvite(lead,null,"",0);
        check(api.inspect("status").equals("Offline"),"respect operator shutdown");
        check(api.inspect("standby").equals("Crew on call"),"enable on-demand testing again");
        System.out.println("PASS personality chip | remote invitation, radio, distance, spatial phrases, buttons and authority");
    }
    private static void recallOrders() throws Exception {
        CrewTravel hook=new CrewTravel();
        joined(true);
        move(lead,1234,-2000);
        hook.cmdAiRecall(peer,null,"",0);
        get(peer).combat=true;
        hook.cmdAiRecall(lead,null,"",0);
        check(radio(lead).get(radio(lead).size()-1).contains("clear of combat"),"explain combat lock on recall");
        get(peer).combat=false;
        noLanding=true;
        hook.cmdAiRecall(lead,null,"",0);
        noLanding=false;
        check(get(a).pos.x==X && n("recallAfter")==0,"no nonleader, combat or unsafe recall");
        hook.cmdAiRecall(lead,peer,"",0);
        check(get(a).pos.x==1234 && Math.abs(base_class.getDistance(a,lead)-4)<0.6 &&
            joins==1 && get(a).group==party,"return the same companion without moving a human");
        move(lead,-2200,900);
        hook.cmdAiRecall(lead,null,"",0);
        check(get(a).pos.x==1234,"recall cooldown");
        advance(16);
        obj_id skiff=vehicle(lead,-2200,900);
        advance(1);
        move(skiff,-2100,900);
        hook.cmdAiRecall(lead,null,"",0);
        check(get(a).pos.x>0,"no warp onto moving skiff");
        advance(2);
        hook.cmdAiRecall(lead,null,"",0);
        check(base_class.getDistance(a,skiff)<=3.5 && get(a).mount==null,"recall beside a parked skiff");
        advance(17);
        passenger(skiff,lead);
        hook.cmdAiRecall(lead,null,"",0);
        check(get(a).mount==skiff && mounts==1 && dismounts==0 && joins==1,"recall never pulls a seated passenger");
        api.inspect("off");
        cleaned();
        humansIntact();
        System.out.println("PASS crew recall | same follower, cooldown, safe ground, parked skiff and combat guards");
    }
    private static void disabledByDefault() throws Exception {
        reset();
        config.remove("GameServer.enableRannikTrial");
        spawn(MARKER,RANGE_X-16,RANGE_Z+9);
        obj_id player=player(71,X,Z);
        CrewTravel hook=new CrewTravel();
        check(hook.cmdRannikInvite(player,null,"Rannik",0)==base_class.SCRIPT_CONTINUE,
            "disabled named invite leaves native dispatch intact");
        hook.cmdAiInvite(player,null,"",0);
        advance(3);
        check(invites==0 && joins==0 && api.inspect("status").equals("Offline"),
            "no actor or invitation without explicit trial opt-in");
    }
    private static void damage(obj_id d,int amount) {
        damage(lead,d,amount);
    }
    private static void damage(obj_id who,obj_id d,int amount) {
        get(d).vars.put("creditForKills.attackerList."+who+".xp.rifle",amount);
        get(d).vars.put("creditForKills.timestamp",base_class.getGameTime());
        get(d).vars.put("creditForKills.damageTally",amount);
    }
    private static obj_id fight() {
        obj_id d=spawn("object/mobile/womp_rat.iff",X+12,Z);
        get(d).health=get(d).maxHealth=15000;
        get(d).attackable=get(d).combat=get(lead).combat=true;
        get(d).target=lead;
        get(lead).intended=d;
        get(lead).weapon=spawn("object/weapon/ranged/rifle/test.iff",X,Z);
        damage(d,1000);
        return d;
    }
    private static void assistance() throws Exception {
        CrewTravel hook=new CrewTravel();
        joined(true);
        obj_id d=fight();
        advance(1);
        check(attacks.equals(java.util.List.of("co_hw_dm_6")) && n("shots")==1,"leader opens, Rannik uses direct heavy fire");
        check(get(get(a).weapon).vars.containsKey("dctWeaponStats") && !get(get(lead).weapon).vars.containsKey("dctWeaponStats"),
            "initialize the temporary weapon only");
        advance(1);
        check(attacks.equals(java.util.List.of("co_hw_dm_6","co_hw_dm_crit_6")),"alternate heavy special on cooldown");
        advance(1);
        check(attacks.size()==3 && attacks.get(2).equals("co_hw_dot_fire_5"),"weave Heat while both beams recover");
        int count=radio(lead).size();
        hook.cmdAiHoldFire(lead,null,"",0);
        hook.cmdAiGuard(lead,null,"",0);
        hook.cmdAiFollow(lead,null,"",0);
        hook.cmdAiStatus(lead,null,"",0);
        check(radio(lead).size()==count+4 && radio(lead).equals(radio(peer)) &&
              radio(lead).get(count+3).contains("Hold fire confirmed"),"rapid combat orders acknowledged in sequence");
        hook.cmdAiHoldFire(peer,null,"resume",0);
        api.OnHearSpeech(a,lead,"weapons free");
        damage(d,1800);
        advance(4);
        check(n("holdFire")==1 && attacks.size()==3,"hold persists across orders, peer and ambient speech");
        api.OnHearSpeech(a,lead,"Rannik: weapons free!");
        damage(d,2500);
        advance(1);
        check(n("holdFire")==0 && attacks.size()==4,"leader releases fire by voice");
        get(d).health=0;
        move(lead,X+15,Z);
        advance(7);
        check(attacks.size()==4 && get(a).pos.x>X+9 && n("assistState")==0 && get(a).group==party,
              "corpse and lingering flag allow foot travel without another shot");
        hook.cmdAiStatus(lead,null,"",0);
        check(radio(lead).get(radio(lead).size()-1).contains("Attacks: 4"),"leader sees number of accepted attacks");
        hook.cmdAiDismiss(lead,null,"",0);
        check(radio(lead).get(radio(lead).size()-1).contains("Standing down"),"dismissal acknowledged in combat");
        advance(4);
        check(leaves==1,"release companion during combat");
        api.inspect("off"); cleaned(); humansIntact();

        joined(false);
        d=fight();
        get(lead).intended=null;
        get(lead).target=d;
        damage(d,0);
        advance(5);
        check(attacks.isEmpty(),"target and combat flag without weapon damage");
        damage(d,1000);
        advance(5);
        int old=attacks.size();
        advance(8);
        check(old>0 && old==attacks.size() && n("assistState")==0,"stop on stale damage even if both flags and hate persist");
        hook.cmdAiHoldFire(lead,null,"",0);
        hook.cmdAiHoldFire(lead,null,"resume",0);
        damage(d,2000);
        advance(1);
        check(attacks.size()==old+1 && n("holdFire")==0,"explicit slash resume with new hit");
        api.inspect("off"); cleaned();

        joined(false);
        d=fight();
        get(d).vars.put("throwShot",true);
        advance(4);
        check(n("shotErrors")==1 && n("assistState")==4 && get(a).group==party,"binding error preserves crew and backs off");
        get(d).vars.remove("throwShot");
        advance(12);
        damage(d,1400);
        advance(1);
        check(attacks.size()==1,"resume after engine recovery");
        api.inspect("off"); cleaned();
        for (String veto:new String[]{"player","pet","beast","boss","owner","group","damage_redirect","flag","nonMob","remote",
                "hidden","mayNotAttack","leaderBlocked","corpse","protected","incap","override","friendly",
                "enemyCredit","unsafe","noAction","stale","noPlayerHit","noLeaderCombat","seat","rejectShot","shield","ignorePlayer"}) {
            joined(false);
            d=fight();
            switch(veto) {
                case "player": get(d).player=true; break;
                case "owner": get(d).master=peer; break;
                case "group": group(peer,d); break;
                case "flag": get(d).restricted=true; break;
                case "nonMob": get(d).mob=false; break;
                case "remote": move(d,X+120,Z); break;
                case "hidden": get(d).visible=false; break;
                case "mayNotAttack": get(d).vars.put("deny."+a,true); break;
                case "leaderBlocked": get(d).vars.put("deny."+lead,true); break;
                case "corpse": get(d).alive=false; break;
                case "protected": get(d).invulnerable=true; break;
                case "shield": get(d).buffs.add("bm_shield_master_player"); break;
                case "incap": get(d).incapacitated=true; break;
                case "override": get(a).bonuses.put("attack_override_by_buff",1); break;
                case "friendly": get(d).attackable=false; break;
                case "enemyCredit": get(d).vars.put("creditForKills.npcDamage",500); break;
                case "unsafe": combat_engine.unsafe=true; break;
                case "noAction": get(a).action=0; break;
                case "ignorePlayer": script.library.factions.setIgnorePlayer(d); break;
                case "stale": get(d).vars.put("creditForKills.timestamp",base_class.getGameTime()-10); break;
                case "noPlayerHit": get(d).vars.remove("creditForKills.attackerList."+lead+".xp.rifle"); break;
                case "noLeaderCombat": get(lead).combat=false; break;
                case "seat": get(lead).combat=false; vehicle(lead,X,Z); advance(3);
                    check(get(a).mount!=null,"seated fixture"); get(lead).combat=true; damage(d,1200); break;
                default: get(d).vars.put(veto,true);
            }
            advance(3);
            check(attacks.isEmpty() && get(a)!=null && n("shotErrors")==0 && get(a).group==party,"safe veto: "+veto+" "+api.inspect("status"));
            if (!java.util.List.of("enemyCredit","stale","noPlayerHit","noLeaderCombat").contains(veto)) {
                hook.cmdAiAttack(lead,d,"",0);
                advance("noAction".equals(veto)?1:2);
                check(attacks.isEmpty() && get(a)!=null && n("shotErrors")==0,"direct order veto: "+veto);
            }
            combat_engine.unsafe=false;
            api.inspect("off"); cleaned();
        }
        System.out.println("PASS assist | active leader damage, heavy specials, targeting vetoes, hold/resume, flag-only travel, recovery");
    }
    private static obj_id lair(boolean creature) {
        obj_id parent=spawn("object/tangible/lair/npc_lair.iff",X+12,Z);
        String template="object/tangible/lair/base/"+(creature?"cave_small_light":"objective_power_generator")+".iff";
        obj_id d=spawn(template,X+12,Z);
        get(parent).scripts.add("systems.npc_lair.npc_lair");
        get(parent).objVars.put("npc_lair.target",d);
        get(parent).objVars.put("spawning.target",template);
        get(parent).objVars.put(creature?"npc_lair.isCreatureLair":"npc_lair.isNotCreatureLair",1);
        if (creature) get(d).objVars.put("npc_lair.isCreatureLair",1);
        get(d).scripts.add("systems.npc_lair.lair_destruct");
        get(d).scripts.add("systems.combat.credit_for_kills");
        get(d).objVars.put("poi.baseObject",parent);
        get(d).health=get(d).maxHealth=15000;
        get(d).attackable=true;
        get(lead).intended=d;
        get(lead).weapon=spawn("object/weapon/ranged/rifle/test.iff",X,Z);
        return d;
    }
    private static void lairTargets() throws Exception {
        CrewTravel hook=new CrewTravel();
        for (boolean creature:new boolean[]{true,false}) {
            joined(false);
            obj_id d=lair(creature);
            get(lead).combat=true;
            advance(1);
            check(attacks.isEmpty(),"selecting an objective with a combat flag never opens fire");
            damage(d,1000);
            advance(1);
            check(attacks.size()==1 && get(a).facing==d,"assist fresh rifle damage on a verified lair target");
            get(d).health=0;
            advance(4);
            check(attacks.size()==1 && get(a).group==party,"a destroyed objective ends automatic fire");
            api.inspect("off"); cleaned();

            joined(false);
            d=lair(creature);
            hook.cmdAiAttack(lead,d,"",0);
            check(attacks.size()==1 && get(a).facing==d && ref("ordered")==d,"order a first strike on the destructible, not its controller");
            obj_id parent=(obj_id)get(d).objVars.get("poi.baseObject");
            get(parent).objVars.remove("npc_lair.target");
            advance(3);
            check(attacks.size()==1 && ref("ordered")==null,"stop an existing order when the lair loses its target");
            api.inspect("off"); cleaned();
        }
        for (String veto:new String[]{"noParent","foreignChild","templateMismatch","noController","noDestruct",
                "noCredit","noType","unknownObjective","wrongType","owned","faction","controllerFaction","flag",
                "invulnerable","destroyed","disabled","noMax","lairDestroyed","foreignMission","partialMission",
                "hidden","denyLeader","denyBot"}) {
            joined(false);
            obj_id d=lair(false);
            obj_id parent=(obj_id)get(d).objVars.get("poi.baseObject");
            switch(veto) {
                case "noParent": get(d).objVars.remove("poi.baseObject"); break;
                case "foreignChild": get(parent).objVars.put("npc_lair.target",spawn(get(d).template,X+12,Z)); break;
                case "templateMismatch": get(parent).objVars.put("spawning.target","object/tangible/lair/base/cave_small_light.iff"); break;
                case "noController": get(parent).scripts.remove("systems.npc_lair.npc_lair"); break;
                case "noDestruct": get(d).scripts.remove("systems.npc_lair.lair_destruct"); break;
                case "noCredit": get(d).scripts.remove("systems.combat.credit_for_kills"); break;
                case "noType": get(parent).objVars.remove("npc_lair.isNotCreatureLair"); break;
                case "unknownObjective":
                    get(d).template="object/tangible/lair/base/objective_unknown.iff";
                    get(parent).objVars.put("spawning.target",get(d).template);
                    break;
                case "wrongType": get(d).objVars.put("npc_lair.isCreatureLair",1); break;
                case "owned": get(d).master=peer; break;
                case "faction": get(d).faction=1; break;
                case "controllerFaction": get(parent).objVars.put("faction","imperial"); break;
                case "flag": get(d).restricted=true; break;
                case "invulnerable": get(d).invulnerable=true; break;
                case "destroyed": get(d).health=0; break;
                case "disabled": get(d).disabled=true; break;
                case "noMax": get(d).maxHealth=0; break;
                case "lairDestroyed": get(d).objVars.put("lairDestroyed",1); break;
                case "foreignMission":
                    get(parent).objVars.put("objMission",spawn("object/mission.iff",X,Z));
                    get(parent).objVars.put("objMissionHolder",peer);
                    get(parent).objVars.put("objDestroyer",peer);
                    break;
                case "partialMission": get(parent).objVars.put("objMissionHolder",lead); break;
                case "hidden": get(d).visible=false; break;
                case "denyLeader": get(d).vars.put("deny."+lead,true); break;
                case "denyBot": get(d).vars.put("deny."+a,true); break;
            }
            get(lead).combat=true;
            damage(d,1000);
            advance(1);
            hook.cmdAiAttack(lead,d,"",0);
            advance(1);
            check(attacks.isEmpty() && get(a)!=null && ref("ordered")==null && n("shotErrors")==0,
                "lair automatic and direct safety: "+veto);
            api.inspect("off"); cleaned();
        }
        System.out.println("PASS lairs | nest and neutral objective, fresh damage, first strike, controller binding and vetoes");
    }
    private static void peerFights(obj_id d) {
        get(peer).weapon=spawn("object/weapon/ranged/rifle/test.iff",X+1,Z);
        get(peer).intended=d;
        get(peer).combat=get(d).combat=true;
        get(d).target=peer;
    }
    private static void assignments() throws Exception {
        joined(true);
        CrewTravel hook=new CrewTravel();
        obj_id d=fight();
        peerFights(d);
        damage(peer,d,700);
        hook.cmdAiGuard(lead,d,"target",0);
        check(ref("assigned")==null,"no creature assignment");
        get(lead).intended=peer;
        hook.cmdAiGuard(peer,lead,"target",0);
        hook.cmdAiGuard(lead,d,"target",0);
        check(ref("assigned")==null,"only leader and matching target may assign");
        hook.cmdAiGuard(lead,null,"target",0);
        check(ref("assigned")==peer && n("guard")==1 && get(party).leader==lead,"per-bot teammate assignment");
        advance(1);
        check(attacks.size()==1 && ref("shooter")==peer && get(a).facing==d,"assist the assigned group member");
        hook.cmdAiHoldFire(peer,null,"",0);
        check(n("holdFire")==0,"escort does not grant control");
        hook.cmdAiHoldFire(lead,null,"",0);
        hook.cmdAiFollow(lead,null,"",0);
        check(ref("assigned")==null && n("guard")==0,"Follow returns escort to leader");
        api.OnHearSpeech(a,lead,"Rannik, guard my target!");
        advance(1);
        check(ref("assigned")==peer && n("holdFire")==1 && attacks.size()==1,"addressed assignment preserves ceasefire");
        hook.cmdAiGuard(lead,null,"",0);
        check(ref("assigned")==null && n("guard")==1,"ordinary Guard protects leader");
        get(peer).incapacitated=true;
        hook.cmdAiGuard(lead,null,"target",0);
        check(ref("assigned")==null,"no assignment to an incapacitated player");
        get(peer).incapacitated=false;
        move(peer,X+80,Z);
        hook.cmdAiGuard(lead,null,"target",0);
        check(ref("assigned")==null,"assignment requires proximity");
        move(peer,X+1,Z);
        hook.cmdAiGuard(lead,null,"target",0);
        get(peer).incapacitated=true;
        get(lead).intended=d;
        hook.cmdAiHoldFire(lead,null,"resume",0);
        damage(d,1600);
        advance(1);
        check(ref("shooter")==lead && attacks.size()==2 && get(a).group==party,"cover leader while assigned teammate is down");
        get(peer).incapacitated=false;
        damage(peer,d,1800);
        advance(1);
        check(ref("shooter")==peer && get(party).leader==lead,"resume assignment without transferring authority");
        api.inspect("off"); cleaned(); humansIntact();
        System.out.println("PASS assignment | human groupmates only, leader control, verbal order, hold, recovery and return");
    }
    private static void leaderDown() throws Exception {
        CrewTravel hook=new CrewTravel();
        for (boolean dead:new boolean[]{true,false}) {
            joined(true);
            obj_id first=fight();
            advance(1);
            check(attacks.size()==1 && get(a).facing==first,"leader's active fight established");
            get(lead).alive=!dead;
            get(lead).incapacitated=!dead;
            get(lead).combat=false;
            peerFights(first);
            advance(1);
            check(get(a)!=null && get(a).group==party && get(party).leader==lead && leaves==0 &&
                attacks.size()==2 && get(a).facing==first,"continue the shared fight while the leader is down");
            get(first).health=0;
            obj_id second=spawn("object/mobile/womp_rat.iff",X+8,Z);
            get(second).attackable=true;
            get(second).health=get(second).maxHealth=15000;
            get(peer).intended=second;
            get(second).combat=true;
            get(second).target=peer;
            damage(peer,second,1200);
            advance(2);
            check(attacks.size()==4 && attacks.get(2).equals("co_hw_dot_fire_5") &&
                attacks.get(3).equals("co_hw_dm_6") && get(a).facing==second,
                "living member's personal damage takes over after the kill");
            get(lead).alive=true;
            get(lead).incapacitated=false;
            obj_id third=fight();
            damage(peer,second,1800);
            advance(1);
            check(ref("enemy")==third && attacks.size()==5 && get(a).facing==third,"revived leader takes priority for Heat");
            advance(1);
            check(attacks.size()==5,"recovery does not reset cooldowns");
            advance(1);
            check(attacks.size()==6 && get(a).facing==third && joins==1 && leaves==0,
                "next legal shot follows the same leader after recovery");
            api.inspect("off"); cleaned(); humansIntact();
        }
        for (String veto:new String[]{"hold","allDown","notFighting","mounted","otherCredit","stale",
                "denyPeer","denyBot","owned","player","flag","hidden","npcCredit"}) {
            joined(true);
            obj_id d=fight();
            get(d).vars.clear();
            peerFights(d);
            damage(peer,d,1000);
            if ("hold".equals(veto)) hook.cmdAiHoldFire(lead,null,"",0);
            get(lead).alive=get(lead).combat=false;
            switch(veto) {
                case "hold": hook.cmdAiHoldFire(peer,null,"resume",0); break;
                case "allDown": get(peer).incapacitated=true; break;
                case "notFighting": get(peer).combat=false; break;
                case "mounted": vehicle(peer,X+1,Z); break;
                case "otherCredit":
                    get(d).vars.clear();
                    damage(player(77,X,Z),d,1000);
                    break;
                case "stale": get(d).vars.put("creditForKills.timestamp",base_class.getGameTime()-10); break;
                case "denyPeer": get(d).vars.put("deny."+peer,true); break;
                case "denyBot": get(d).vars.put("deny."+a,true); break;
                case "owned": get(d).master=lead; break;
                case "player": get(d).player=true; break;
                case "flag": get(d).restricted=true; break;
                case "hidden": get(d).visible=false; break;
                case "npcCredit": get(d).vars.put("creditForKills.npcDamage",500); break;
            }
            advance(3);
            check(get(a)!=null && get(a).group==party && attacks.isEmpty() && n("shotErrors")==0,
                "leader-down safety: "+veto);
            api.inspect("off"); cleaned(); humansIntact();
        }
        joined(true);
        obj_id d=fight();
        get(d).vars.clear();
        get(lead).alive=get(lead).combat=false;
        get(peer).intended=d;
        advance(1);
        hook.cmdAiAttack(peer,d,"",0);
        hook.cmdAiDismiss(peer,null,"",0);
        advance(2);
        check(get(a)!=null && get(a).group==party && get(party).leader==lead && ref("ordered")==null &&
            attacks.isEmpty() && leaves==0,"combat support never transfers command authority");
        api.inspect("off"); cleaned(); humansIntact();
        System.out.println("PASS leader down | death and incap, shared fight, peer damage, revived leader, hold and authority");
    }
    private static void defensiveThreats() throws Exception {
        for (String scenario:new String[]{"defend","steady","falling","otherTarget","remote","notFighting",
                "notAttackable","flag","pet","hold"}) {
            joined(true);
            obj_id d=fight();
            get(d).vars.clear();
            get(lead).intended=get(peer).intended=null;
            if ("hold".equals(scenario)) new CrewTravel().cmdAiHoldFire(lead,null,"",0);
            get(lead).alive=get(lead).combat=false;
            get(d).target=peer;
            get(peer).attackable=get(peer).combat=true;
            get(peer).vars.put("hateList",new obj_id[]{d});
            get(peer).vars.put("hate",10);
            get(d).vars.put("hateTarget",peer);
            switch(scenario) {
                case "otherTarget": get(d).vars.put("hateTarget",lead); break;
                case "remote": move(d,X+32,Z); break;
                case "notFighting": get(d).combat=false; break;
                case "notAttackable": get(peer).attackable=false; break;
                case "flag": get(d).restricted=true; break;
                case "pet": get(d).master=lead; break;
            }
            advance(1);
            check(attacks.isEmpty(),"initial hate sample cannot prove a new threat: "+scenario);
            get(peer).vars.put("hate","steady".equals(scenario)?10:"falling".equals(scenario)?5:20);
            advance(1);
            if ("defend".equals(scenario))
                check(attacks.size()==1 && get(a).facing==d,"new nearby threat before personal damage");
            else check(attacks.isEmpty(),"invalid defensive threat: "+scenario);
            check(get(a)!=null && get(a).group==party && n("shotErrors")==0,"same party after hate checks: "+scenario);
            api.inspect("off"); cleaned(); humansIntact();
        }
        System.out.println("PASS defensive threats | fresh rising hate, active target, range, PvE, hold and stale samples");
    }
    // Simulate the defender's native credit ledger. Its timestamp is the first hit,
    // never the latest hit, and NPC damage is part of the same running total.
    private static void ledger(obj_id d,int human,int npc) {
        get(d).vars.putIfAbsent("creditForKills.timestamp",base_class.getGameTime());
        get(d).vars.put("creditForKills.attackerList."+lead+".xp.rifle",human);
        get(d).vars.put("creditForKills.damageTally",human+npc);
        get(d).vars.put("creditForKills.npcDamage",npc);
    }
    private static void incoming(obj_id victim,obj_id d,float hate) {
        get(victim).combat=get(victim).attackable=true;
        get(victim).vars.put("hateList",new obj_id[]{d});
        get(victim).vars.put("hate",hate);
        get(d).target=victim;
        get(d).vars.put("hateTarget",victim);
    }
    private static void sustainAfterRide() throws Exception {
        check(bikes()==0 && get(a).mount==null && get(lead).mount==null,"test begins after dismount");
        obj_id d=fight();
        move(d,get(lead).pos.x+12,get(lead).pos.z);
        get(d).level=81;
        get(d).maxHealth=get(d).health=90000;
        // This weapon overrides the native pistol type with heavy. Heavy damage
        // is stored under rifle in the stock XP table.
        obj_id gun=get(lead).weapon;
        get(gun).vars.put("nativeWeaponType",2);
        get(gun).objVars.put(script.library.xp.WEAPON_TYPE,3);
        int first=base_class.getGameTime(),start=attacks.size(),npc=0,prior=start,last=-1,armor=-1;
        get(d).vars.clear();
        for (int tick=0;tick<20;tick++) {
            ledger(d,(tick+1)*1500,npc);
            advance(1);
            check(get(a)!=null && get(a).group==party && n("shotErrors")==0 && get(a).action>=1150,
                "keep the party and heal reserve during sustained "+scene+" combat");
            if (attacks.size()>prior) {
                check(attacks.size()==prior+1 && get(a).facing==d,"one action on the proven target per tick");
                if ("co_riddle_armor".equals(attacks.get(prior))) {
                    check(tick>=3 && (armor<0 || tick-armor>=13),"Riddle Armor obeys opening and recovery");
                    armor=tick;
                }
                last=tick;
                npc+=800;
                prior=attacks.size();
            }
        }
        check((int)get(d).vars.get("creditForKills.timestamp")==first && last>=15 && prior-start>=10,
            "first-hit timestamp survives a long "+scene+" engagement "+attacks);
        check(armor>=0 && attacks.subList(start,prior).contains("co_hw_dot_fire_5"),
            "weave armor and the Lava Cannon burn after dismount "+scene+" "+attacks);
        get(d).health=0;
        get(lead).combat=get(d).combat=false;
        get(lead).intended=null;
        advance(24);
        check(attacks.size()==prior && get(a).group==party,"stop firing when the fight ends");
    }
    private static void sustainedAssist() throws Exception {
        joined(true);
        obj_id v=vehicle(lead,X,Z);
        get(v).room=false;
        advance(7);
        check(bikes()==1 && get(a).mount==ref("bike"),"Tatooine Swoop before sustained assist");
        driverExit(v);
        advance(2);
        sustainAfterRide();
        api.inspect("off"); cleaned(); humansIntact();

        joined(false);
        obj_id d=fight();
        ledger(d,3000,0);
        advance(1);
        check(attacks.size()==1,"credit fixture opener");
        ledger(d,3000,3000);
        advance(2);
        check(attacks.size()==1 && n("assistState")==2,"pause at exactly half NPC damage");
        ledger(d,3200,3500);
        advance(3);
        check(attacks.size()==1,"more NPC damage keeps credit protection active");
        ledger(d,5300,3500);
        advance(2);
        check(attacks.size()>1 && get(a).facing==d,"resume on fresh direct damage below the threshold");
        api.inspect("off"); cleaned();

        for (String mode:new String[]{"active","steady","hold","dead","protected"}) {
            joined(false);
            d=fight();
            ledger(d,10000,0);
            incoming(lead,d,10);
            advance(1);
            check(attacks.size()==1,"opened the leader's verified fight");
            if ("hold".equals(mode)) new CrewTravel().cmdAiHoldFire(lead,null,"",0);
            if ("dead".equals(mode)) get(d).health=0;
            if ("protected".equals(mode)) get(d).invulnerable=true;
            int beforeGap=0;
            for (int i=1;i<=9;i++) {
                get(lead).vars.put("hate","steady".equals(mode)?10:10+i);
                if (i==6) beforeGap=attacks.size();
                advance(1);
            }
            if ("active".equals(mode))
                check(attacks.size()>beforeGap && get(a).facing==d,"rising threat sustains fire across six seconds without a hit");
            else if ("steady".equals(mode)) {
                int stopped=attacks.size();
                advance(10);
                check(attacks.size()==stopped && (int)get(lead).vars.get("hate")==10,"unchanged hate and old damage expire");
            } else check(attacks.size()==1,"stop despite rising hate on "+mode);
            api.inspect("off"); cleaned();
        }
        System.out.println("PASS sustained assist | both planets, weapon override, live credit share, incoming pressure and ceasefire");
    }
    private static void groupDefense() throws Exception {
        for (String scenario:new String[]{"leader","peer","steady","neutral","other","player","pet","hold","protected","dead"}) {
            joined(true);
            obj_id d=fight(),victim="peer".equals(scenario)?peer:lead;
            get(d).vars.clear();
            get(lead).intended=get(lead).target=get(peer).intended=get(peer).target=null;
            get(lead).combat=false;
            incoming(victim,d,10);
            switch (scenario) {
                case "neutral": get(d).combat=false; get(d).target=null; get(d).vars.remove("hateTarget"); break;
                case "other": get(d).target=peer; get(d).vars.put("hateTarget",peer); break;
                case "player": get(d).player=true; break;
                case "pet": get(d).master=lead; break;
                case "hold": new CrewTravel().cmdAiHoldFire(lead,null,"",0); break;
                case "protected": get(d).invulnerable=true; break;
                case "dead": get(d).health=0; break;
            }
            advance(1);
            check(attacks.isEmpty(),"no response to a first hate sample "+scenario);
            get(victim).vars.put("hate","steady".equals(scenario)?10:25);
            advance(1);
            boolean defend="leader".equals(scenario) || "peer".equals(scenario);
            if (defend) check(attacks.size()==1 && get(a).facing==d,"defend "+scenario+" before return fire");
            else check(attacks.isEmpty(),"decline unsafe or unproven defense "+scenario);
            check(get(a).group==party && get(party).leader==lead && n("shotErrors")==0,
                "defense preserves authority "+scenario);
            api.inspect("off"); cleaned(); humansIntact();
        }
        System.out.println("PASS group defense | leader and peer under fire, no ambient pulls, no player or pet attacks");
    }
    private static void orderInterruptions() throws Exception {
        CrewTravel hook=new CrewTravel();
        for (String mode:new String[]{"sight","range","hold","veto","deadline"}) {
            joined(true);
            obj_id d=fight();
            get(d).vars.clear();
            get(d).combat=get(lead).combat=false;
            hook.cmdAiAttack(lead,d,"",0);
            int deadline=n("orderEnd");
            check(ref("ordered")==d && attacks.size()==1 && deadline==base_class.getCalendarTime()+30,
                "start one bounded order "+mode);
            get(lead).intended=peer;
            if ("range".equals(mode)) move(d,X+75,Z);
            else get(d).visible=false;
            advance(2);
            check(attacks.size()==1 && ref("ordered")==d && n("orderEnd")==deadline,
                "pause without retargeting or extending the order "+mode);
            if ("hold".equals(mode)) {
                hook.cmdAiHoldFire(lead,null,"",0);
                check(ref("ordered")==null && n("orderEnd")==0,"Hold Fire cancels a blocked order immediately");
            } else if ("veto".equals(mode)) {
                get(d).invulnerable=true;
                advance(1);
                check(ref("ordered")==null && attacks.size()==1,"veto cancels even while sight is blocked");
                get(d).invulnerable=false;
            }
            get(d).visible=true;
            move(d,X+12,Z);
            advance(2);
            if ("hold".equals(mode) || "veto".equals(mode))
                check(attacks.size()==1 && ref("ordered")==null,"no delayed shot on release "+mode);
            else {
                check(attacks.size()>1 && get(a).facing==d && n("orderEnd")==deadline,
                    "resume the same command after brief "+mode+" interruption");
                if ("deadline".equals(mode)) {
                    advance(27);
                    int count=attacks.size();
                    check(n("orderEnd")==0 && ref("ordered")==null,"original deadline remains in force");
                    advance(5);
                    check(attacks.size()==count,"no automatic extension");
                }
            }
            api.inspect("off"); cleaned(); humansIntact();
        }
        System.out.println("PASS command interruption | distance, sight, hold, target veto and maximum lifetime");
    }
    private static void attackButton() throws Exception {
        CrewTravel hook=new CrewTravel();
        joined(true);
        obj_id d=fight();
        get(d).vars.clear();
        get(d).combat=get(lead).combat=false;
        get(d).target=null;
        get(lead).weapon=null;
        advance(3);
        hook.cmdAiAttack(peer,d,"",0);
        api.OnHearSpeech(a,lead,"attack");
        check(attacks.isEmpty() && n("orderEnd")==0,"mere selection, ambient chat and peer cannot order fire");
        hook.cmdAiAttack(lead,peer,"",0);
        check(attacks.isEmpty(),"ignore target mismatch");
        hook.cmdAiAttack(lead,d,"",0);
        check(attacks.size()==1 && ref("ordered")==d && radio(lead).equals(radio(peer)),"first strike before any player damage");
        hook.cmdAiAttack(lead,d,"",0);
        check(attacks.size()==1,"repeat click respects global cooldown");
        get(lead).intended=peer;
        advance(1);
        check(attacks.size()==2 && ref("ordered")==d,"keep the original target during the order");
        get(d).master=peer;
        advance(4);
        check(attacks.size()==2 && ref("ordered")==null,"revalidate ownership each tick");
        get(d).master=null;
        get(lead).intended=null;
        hook.cmdAiAttack(lead,null,"",0);
        check(attacks.size()==2 && radio(lead).get(radio(lead).size()-1).contains("Select"),"explain missing target");
        get(lead).target=d;
        hook.cmdAiHoldFire(lead,null,"",0);
        api.OnHearSpeech(a,lead,"Rannik, attack my target!");
        check(attacks.size()==3 && n("holdFire")==1,"addressed order allows this one NPC only");
        hook.cmdAiHoldFire(lead,null,"",0);
        advance(5);
        check(attacks.size()==3 && ref("ordered")==null,"second Hold immediately cancels fresh order");
        hook.cmdAiAttack(lead,null,"",0);
        get(d).health=0;
        advance(4);
        check(attacks.size()==4 && ref("ordered")==null && n("holdFire")==1,"corpse releases explicit lock without clearing hold");
        get(d).health=5000;
        hook.cmdAiAttack(lead,null,"",0);
        advance(31);
        check(n("orderEnd")==0 && get(a).group==party,"bounded attack order");
        api.inspect("off"); cleaned(); humansIntact();
        joined(false);
        d=fight();
        get(d).combat=false;
        get(d).target=null;
        advance(1);
        check(attacks.size()==1,"fresh leader hit works before NPC aggro");
        api.inspect("off"); cleaned();
        System.out.println("PASS attack button | leader-only first strike, target lock, authority, hold, time limit, no PvP");
    }
    private static void observeHeat(obj_id target,obj_id caster,int count,int seconds) {
        String key="buff.co_hw_dot_fire_5.";
        get(target).vars.put(key+"caster",caster);
        get(target).vars.put(key+"stacks",count);
        get(target).vars.put(key+"until",now+seconds);
    }
    private static void crewHeat() throws Exception {
        final String single="co_hw_dot_fire_5", area="co_ae_hw_dot_fire_5";
        CrewTravel hook=new CrewTravel();
        for (String scenario:new String[]{"pair","pet","noncombat","player","owned","immune","other","credit",
                "distance","stale","hidden","flag","untouched","unseen","ordered","action","foreign","max","heal"}) {
            joined(true);
            obj_id other=fight(), d=fight();
            move(other,X+15,Z);
            obj_id bystander=spawn("object/mobile/womp_rat.iff",X+12,Z);
            get(bystander).attackable=true;
            get(d).vars.put("splash",new obj_id[]{d,lead,peer,null,bystander,other,other,a});
            if (scenario.equals("ordered")) {
                hook.cmdAiAttack(lead,d,"",0);
                advance(1);
            } else advance(2);
            check(attacks.equals(java.util.List.of("co_hw_dm_6","co_hw_dm_crit_6")),"heavy open "+scenario);
            switch (scenario) {
                case "pet": get(other).vars.put("pet",true); break;
                case "owned": get(other).master=peer; break;
                case "noncombat": get(other).combat=false; break;
                case "player": get(other).player=true; break;
                case "immune": get(other).invulnerable=true; break;
                case "other": get(other).target=peer; break;
                case "credit": get(other).vars.put("creditForKills.npcDamage",700); break;
                case "distance": move(other,X+18,Z); break;
                case "stale": get(other).vars.put("creditForKills.timestamp",0); break;
                case "hidden": get(other).visible=false; break;
                case "flag": get(other).restricted=true; break;
                case "untouched": damage(other,0); break;
                case "unseen": get(d).vars.put("splash",new obj_id[]{other}); break;
                case "action": get(a).action=950; break;
                case "foreign": observeHeat(d,peer,4,10); break;
                case "max": observeHeat(d,a,10,6); break;
                case "heal": get(a).health=4000; break;
            }
            int before=get(a).action;
            advance(1);
            if (java.util.Set.of("foreign","max","heal","unseen").contains(scenario)) {
                check(attacks.size()==2 && n("shots")==2,"skip invalid or unnecessary burn "+scenario);
                if (scenario.equals("heal")) check(n("heals")==1,"self-heal takes priority over burn");
                if (scenario.equals("max")) {
                    damage(d,2000);
                    advance(1);
                    check(attacks.size()==3 && attacks.get(2).equals(area),"refresh own cap with five seconds left");
                }
            } else {
                boolean pair=scenario.equals("pair");
                check(attacks.size()==3 && attacks.get(2).equals(pair?area:single),"safe Heat choice "+scenario+" "+attacks);
                check(get(a).action==before+300-(pair?180:85) && get(a).action>=1150,"native burn cost "+scenario);
                obj_id[] hit=(obj_id[])get(d).vars.get("hitList");
                check(java.util.Arrays.equals(hit,pair?new obj_id[]{d,other}:new obj_id[]{d}),"exact allowlist "+scenario);
                if (pair) {
                    check(qa_commando.fireReport(a).isEmpty(),"no stack reported on a resisted cast");
                    observeHeat(d,a,3,15);
                    hook.cmdAiStatus(lead,null,"",0);
                    check(radio(lead).get(radio(lead).size()-1).contains("Burn Down! Heat 3/10"),"owned Heat readback");
                    get(other).master=peer;
                    damage(d,1500);
                    advance(1);
                    check(attacks.size()==4 && attacks.get(3).equals("co_hw_dm_6"),"beam inside shared recovery");
                    damage(d,2000);
                    advance(1);
                    check(attacks.size()==5 && attacks.get(4).equals(single),"shared 2s timer and switch to single");
                    observeHeat(d,peer,6,10);
                    check(qa_commando.fireReport(a).isEmpty(),"never claim a teammate's stacks");
                    hook.cmdAiHoldFire(lead,null,"",0);
                    advance(6);
                    check(attacks.size()==5,"no more applications after Hold Fire");
                }
            }
            if (scenario.equals("player")) get(other).player=false;
            api.inspect("off"); cleaned();
        }
        System.out.println("PASS crew Heat | rank five, ownership, cooldown, target allowlist, action and self-heal");
    }
    private static void combatRecovery() throws Exception {
        CrewTravel hook=new CrewTravel();
        joined(true);
        obj_id d=fight(),pet=spawn("object/mobile/pet.iff",X,Z);
        get(pet).master=peer;
        check(script.library.factions.ignorePlayer(lead,a) && script.library.factions.ignorePlayer(peer,a)
            && script.library.factions.ignorePlayer(pet,a) && script.library.factions.ignorePlayer(a,lead)
            && !script.library.factions.ignorePlayer(d,a) && !script.library.factions.ignorePlayer(a,d)
            && !get(a).invulnerable,"player and pet filter preserves hostile NPC damage");
        get(lead).combat=get(d).combat=false;
        get(lead).intended=a;
        get(lead).target=d;
        hook.cmdAiAttack(lead,d,"",0);
        check(ref("ordered")==d && attacks.size()==1,"toolbar look-at wins over stale companion selection");
        get(lead).intended=d;
        get(lead).target=peer;
        hook.cmdAiAttack(lead,peer,"",0);
        check(ref("ordered")==null && attacks.size()==1,"never fall back from a clicked player to an enemy");
        advance(1);
        hook.cmdAiAttack(lead,d,"",0);
        check(ref("ordered")==d && attacks.size()==2,"explicit intended target accepted in combat targeting mode");
        hook.cmdAiHoldFire(lead,null,"",0);
        get(a).health=4000;
        get(a).action=3000;
        advance(1);
        check(get(a).health==7500 && get(a).action==2150 && n("heals")==1 && attacks.size()==2,
            "Hold Fire allows native self heal and charges exactly once");
        get(a).health=3000;
        advance(11);
        check(n("heals")==1 && get(a).health==3000,"no healing before 12 seconds");
        advance(1);
        check(n("heals")==2 && get(a).health==6500,"self heal comes back on cooldown");
        hook.cmdAiStatus(lead,null,"",0);
        check(radio(lead).get(radio(lead).size()-1).contains("heals 2"),"group can check successful casts");
        advance(60);
        check(get(a).action==get(a).maxAction && attacks.size()==2,"action caps and Hold Fire persists");
        api.inspect("off"); cleaned(); humansIntact();

        joined(false);
        d=fight();
        get(a).action=0;
        hook.cmdAiAttack(lead,d,"",0);
        for(int i=0;i<4;i++) hook.cmdAiAttack(lead,d,"",0);
        check(get(a).action==0 && get(a).actionRate==0,"no action from repeated clicks or a second regen source");
        advance(4);
        check(get(a).action==1200,"four ticks restore stock action on the NPC alone");
        check(attacks.isEmpty() && n("assistState")==5 && ref("ordered")==d,"a dry cannon waits without losing target");
        advance(2);
        check(attacks.equals(java.util.List.of("co_hw_dm_1","co_hw_dot_fire_5")) && get(a).action>=1150,
              "affordable single-target shot and Heat resume with a self-heal reserve");
        get(a).health=4000;
        advance(1);
        check(n("heals")==1 && get(a).health==7500 && get(a).action>=0,"low-action heal has priority");
        advance(19);
        check(attacks.size()>=6 && attacks.contains("co_hw_dm_6") && get(a).action>=1150,
            "sustained combat recovers to full-strength shots");
        hook.cmdAiHoldFire(lead,null,"",0);
        int before=attacks.size();
        advance(6);
        check(attacks.size()==before && n("orderEnd")==0,"no delayed attack after ceasefire");
        api.inspect("off"); cleaned();

        joined(false);
        get(a).health=3000;
        get(a).stunned=true;
        advance(3);
        get(a).stunned=false;
        get(a).frozen=true;
        advance(3);
        check(n("heals")==0 && get(a).health==3000,"no self heal while stunned or frozen");
        get(a).frozen=false;
        get(a).vars.put("rejectHeal",true);
        advance(1);
        check(n("healFailed")==1 && n("heals")==0 && get(a).health==3000 && get(a).group==party,
              "engine rejection gives no free health and keeps party");
        get(a).vars.remove("rejectHeal");
        advance(12);
        check(n("heals")==1 && get(a).health==6500,"rejected heal retries after cooldown");
        vehicle(lead,X,Z);
        advance(4);
        check(get(a).mount!=null,"mounted recovery fixture");
        get(a).health=3000;
        advance(15);
        check(n("heals")==1 && get(a).health==3000,"no casting from the passenger seat");
        api.inspect("off"); cleaned();
        System.out.println("PASS crew combat recovery | toolbar, player filter, PvE, heal priority, action management and seats");
    }
    private static long bikes() {
        return entities.values().stream().filter(e->SWOOP.equals(e.template)).count();
    }
    private static void privateRide() throws Exception {
        CrewTravel hook=new CrewTravel();
        joined(true);
        obj_id unrelated=spawn(SWOOP,X+2,Z);
        get(unrelated).master=peer;
        obj_id first=vehicle(lead,X,Z);
        get(first).room=false;
        advance(3);
        check(bikes()==1 && mounts==0,"wait for a group seat");
        advance(4);
        obj_id bike=ref("bike");
        check(bike!=null && bike!=unrelated && bikes()==2 && get(bike).driver==a && get(a).mount==bike
           && get(bike).control==bike && get(bike).invulnerable && !get(a).invulnerable
           && !get(bike).persisted && !base_class.doesMountHaveRoom(bike)
           && get(bike).waterModPercent==1f && get(bike).initialized,"single-seat private Swoop, protected bike only");
        check(api.inspect("status").contains("Driving Swoop") && get(first).driver==lead &&
           get(lead).mount==first && !get(first).invulnerable && !get(first).room,"preserve driver");
        check(api.OnAboutToReceiveItem(bike,lead,lead,peer)==base_class.SCRIPT_OVERRIDE,"no bike storage");
        hook.cmdAiAttack(lead,peer,"",0);
        move(first,X+62,Z);
        advance(5);
        float gap=base_class.getDistance(bike,first);
        check(gap>=3.9 && gap<=6.1 && get(a).mount==bike && attacks.isEmpty() && mounts==1,"follow without firing or remounting");
        move(first,X+60,Z+33);
        advance(3);
        check(base_class.getDistance(bike,first)<=6.1 && get(bike).driver==a,"follow changed direction");
        move(lead,X+60,Z+33);
        driverExit(first);
        advance(3);
        check(get(a).mount==null && get(bike)==null && get(a).runSpeed==7f && get(a).group==party &&
            get(unrelated).master==peer && get(first)!=null && bikes()==1,"stow only private mount on leader exit");
        obj_id next=vehicle(lead,get(a).pos.x,get(a).pos.z);
        advance(2);
        passenger(next,lead);
        api.inspect("off");
        cleaned();
        humansIntact();

        joined(true);
        first=vehicle(lead,X,Z);
        get(first).room=false;
        rejectBike=true;
        advance(10);
        check(bikes()==0 && get(a).mount==null && mounts==0 && get(first).driver==lead,"no leak on setup failure");
        rejectBike=false;
        rejectMount=true;
        advance(10);
        check(bikes()==0 && get(a).mount==null && mounts==1 && get(a).group==party,"no leak or repeated racing on driver failure");
        rejectMount=false;
        advance(14);
        check(bikes()==1 && get(a).mount==ref("bike"),"retry after bounded delay");
        hook.cmdAiDismiss(lead,null,"",0);
        advance(6);
        check(api.inspect("status").contains("Crew ready"),"returns to range on foot");
        humansIntact();
        check(bikes()==0 && get(first).driver==lead,"dismiss leaves player vehicle intact");
        api.inspect("off");
        cleaned();

        joined(true);
        first=vehicle(lead,X,Z);
        get(first).room=false;
        get(peer).combat=true;
        advance(9);
        check(bikes()==0 && mounts==0,"combat prevents summon");
        get(peer).combat=false;
        get(a).restricted=true;
        advance(9);
        check(bikes()==0 && mounts==0,"restricted scene prevents summon");
        get(a).restricted=false;
        advance(7);
        check(bikes()==1 && get(a).mount!=null,"driver active");
        get(lead).connected=false;
        cleaned();
        check(bikes()==0 && get(first).driver==lead,"logout releases the private ride only");
        joined(false);
        first=vehicle(lead,X+15,Z);
        for (int i=0;i<8;i++) {
            move(first,X+15+i*14,Z);
            advance(1);
        }
        check(bikes()==1 && get(a).mount==ref("bike") && mounts==1,"moving vehicle with an unreachable free seat");
        advance(10);
        check(base_class.getDistance(get(a).mount,first)<=6.1,"sustained pursuit");
        api.inspect("off");
        cleaned();
        check(bikes()==0 && get(first).driver==lead,"staff stop removes only the private Swoop");
        System.out.println("PASS Swoop fallback, follow, driver safety, cleanup, failures, retry and passenger priority");
    }
    private static void mustafar() throws Exception {
        reset();
        scene="mustafar";
        CrewTravel hook=new CrewTravel();
        lead=player(51,-920,2260);
        peer=player(52,-921,2260);
        party=group(lead,peer);
        check(api.inspect("status").equals("Offline"),"field readback");
        hook.cmdAiInvite(lead,null,"",0);
        check(qa_commando.crewForCommand()==null && invites==0,"unarmed field");
        config.remove("GameServer.enableRannikTrial");
        check(!api.inspect("standby").equals("Crew on call"),"disabled field");
        hook.cmdAiInvite(lead,null,"",0);
        check(qa_commando.crewForCommand()==null && invites==0,"no field dispatch without opt-in");
        config.put("GameServer.enableRannikTrial","true");
        check(api.inspect("standby").equals("Crew on call"),"operator arms field");
        for (String op:new String[]{"crew","heavy","grenade"})
            check(api.inspect(op).startsWith("Wrong"),"no remote range "+op);
        hook.cmdAiInvite(peer,null,"",0);
        check(api.inspect("status").equals("Offline"),"no peer dispatch");
        get(peer).pos.area="tatooine";
        hook.cmdAiInvite(lead,null,"",0);
        check(api.inspect("status").equals("Offline"),"reject split group");
        get(peer).pos.area=scene;
        config.put("wet","true");
        hook.cmdAiInvite(lead,null,"",0);
        check(api.inspect("status").equals("Offline"),"no spawn on lava");
        config.remove("wet");
        hook.cmdAiInvite(lead,null,"",0);
        a=named("[AI] Rannik <SKYNT>");
        check(scene.equals(get(a).pos.area) && base_class.getDistance(a,lead)<=3.1,"spawn by leader on Mustafar");
        advance(8);
        check(get(a)!=null && get(a).group==party && joins==1 && invites==1,"Mustafar join");
        obj_id skiff=vehicle(lead,-920,2260);
        get(skiff).room=false;
        advance(7);
        check(bikes()==1 && get(a).mount==ref("bike") && "mustafar".equals(get(ref("bike")).pos.area),"Mustafar private ride");
        driverExit(skiff);
        advance(2);
        check(bikes()==0 && get(a).mount==null,"ready to fight on foot");
        sustainAfterRide();
        int beforeOrder=attacks.size();
        obj_id d=fight();
        move(d,-906,2260);
        get(d).level=90;
        get(d).vars.clear();
        get(d).combat=get(lead).combat=false;
        get(d).target=null;
        get(lead).weapon=null;
        hook.cmdAiAttack(lead,d,"",0);
        advance(4);
        check(attacks.size()>=beforeOrder+3 && attacks.subList(beforeOrder,attacks.size()).contains("co_hw_dot_fire_5")
            && get(a).group==party,"sustained Mustafar fire");
        get(lead).pos.cell=spawn("object/cell.iff",-920,2260);
        advance(5);
        check(get(a)==null && get(lead).group==party && get(peer).group==party,"malformed interior ends field crew only");
        get(lead).pos.cell=null;
        hook.cmdRannikInvite(lead,null,"rannik",0);
        a=named("[AI] Rannik <SKYNT>");
        advance(8);
        check(get(a).group==party && joins==2,"fresh name dispatch");
        hook.cmdAiDismiss(lead,null,"",0);
        advance(5);
        check(get(a)==null && api.inspect("status").equals("Offline"),"never strand an idle field actor");
        api.inspect("off");
        hook.cmdAiInvite(lead,null,"",0);
        check(api.inspect("status").equals("Offline"),"staff shutdown");
        reset();
        spawn(MARKER,RANGE_X-16,RANGE_Z+9);
        check(api.inspect("standby").equals("Crew on call"),"range rearmed");
        System.out.println("PASS Mustafar outdoor dispatch, ground checks, level 90 firing, release and isolation");
    }
    static void run() throws Exception {
        disabledByDefault();
        mustafar();
        sustainedAssist();
        groupDefense();
        orderInterruptions();
        privateRide();
        crewHeat();
        combatRecovery();
        attackButton();
        assistance();
        lairTargets();
        assignments();
        leaderDown();
        defensiveThreats();
        recallOrders();
        radioOrders();
        rides();
        permission();
        guards();
        outdoorTravel();
        races();
        exclusive();
        convoyRecovery();
        PlanetAccessTest.run();
        InteriorEscortTest.run();
        StockInstanceTest.run();
        PartyLifecycleTest.run();
    }
}
