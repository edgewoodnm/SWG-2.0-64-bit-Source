package script.old_flurry;

import script.obj_id;
import script.location;
import script.library.factions;
import script.library.utils;
import script.library.vehicle;
import static script.old_flurry.qa_commando.*;

/** Native party and ground passenger trial. Reservation state belongs only to this NPC. */
public final class CrewTravel {
    public static final String TEMPLATE="object/creature/npc/base/of_rannik.iff";
    public static final String[] MENU={"Invite Rannik to my group","Dismiss Rannik","Status"};
    // Wire CRCs of the engine group commands. Match these to your command table.
    private static final int INVITE=0x88505D58, JOIN=0xA99E6807, LEAVE=0x5061D654;
    private static final int READY=0, INVITING=1, JOINING=2, FOLLOWING=3, RELEASING=4;
    private static final int TIMEOUT=12;
    private static final String BLOCK="old_flurry.crew.boarding";

    public static boolean actor(obj_id a) throws InterruptedException {
        return valid(a) && !isPlayer(a) && TEMPLATE.equals(getTemplateName(a)) && num(a,"crew")==1;
    }
    public static boolean expectGroup(obj_id a) throws InterruptedException {
        return actor(a) && num(a,"phase")>=JOINING;
    }
    private static boolean near(obj_id o) throws InterruptedException {
        return outside(o) && dist(o,3876,-4749)<=80;
    }
    private static obj_id positionOf(obj_id who) throws InterruptedException {
        obj_id v=getMountId(who);
        return isIdValid(v)?v:who;
    }
    private static boolean eligible(obj_id p,boolean confirmed) throws InterruptedException {
        return valid(p) && isPlayer(p) && isPlayerConnected(p) && !isDead(p) && !isIncapacitated(p)
            && (confirmed || getState(p,STATE_COMBAT)==0) && !factions.isDeclared(p) && near(positionOf(p));
    }
    // This trial is for a known set of local, human testers. The engine decides capacity.
    private static obj_id[] humans(obj_id a,obj_id leader,boolean joined) throws InterruptedException {
        // The group service can commit a join between ticks, just before the driver starts PvE.
        boolean confirmed=joined && (num(a,"phase")==FOLLOWING || num(a,"phase")==JOINING);
        if (!eligible(leader,confirmed)) return null;
        obj_id g=getGroupObject(leader);
        if (!isIdValid(g)) return joined?null:new obj_id[]{leader};
        if (!exists(g) || !leader.equals(getGroupLeaderId(g))) return null;
        obj_id[] members=getGroupMemberIds(g);
        int count=getPCGroupSize(g);
        if (members==null || count<1 || count>32 || members.length!=getGroupSize(g)
            || members.length!=count+(joined?1:0)) return null;
        obj_id[] result=new obj_id[count];
        int n=0;
        boolean sawLeader=false,sawBot=false;
        for (obj_id member:members) {
            if (!valid(member) || !g.equals(getGroupObject(member))) return null;
            if (member.equals(a)) {
                if (!joined || sawBot) return null;
                sawBot=true;
                continue;
            }
            if (n>=count || !eligible(member,confirmed)) return null;
            for (int i=0;i<n;i++) if (member.equals(result[i])) return null;
            result[n++]=member;
            if (leader.equals(member)) sawLeader=true;
        }
        return n==count && sawLeader && sawBot==joined?result:null;
    }
    private static boolean sameRoster(obj_id a,obj_id[] members) throws InterruptedException {
        if (members==null || members.length!=num(a,"pcCount")) return false;
        for (int i=0;i<members.length;i++) {
            obj_id original=ref(a,"pc"+i);
            boolean found=false;
            for (obj_id member:members) if (member.equals(original)) found=true;
            if (!found) return false;
        }
        return true;
    }
    private static boolean sameGroup(obj_id a,obj_id g) throws InterruptedException {
        obj_id expected=ref(a,"group");
        return num(a,"soloInvite")==1 && num(a,"phase")<FOLLOWING
            || (isIdValid(expected) && expected.equals(g));
    }
    private static void reserve(obj_id a,obj_id player,obj_id[] members) throws InterruptedException {
        obj_id g=getGroupObject(player);
        link(a,"leader",player);
        link(a,"group",g);
        put(a,"soloInvite",isIdValid(g)?0:1);
        put(a,"pcCount",members.length);
        for (int i=0;i<members.length;i++) link(a,"pc"+i,members[i]);
        put(a,"phase",INVITING);
        put(a,"acceptAt",getCalendarTime()+2);
        put(a,"deadline",getCalendarTime()+TIMEOUT);
    }
    // Called after the engine has actually stored a pending invite. The actor dispatches
    // its own events serially. The first matching request owns this actor until verified exit.
    public static void invited(obj_id a,obj_id player,obj_id fromGroup) throws InterruptedException {
        int phase=num(a,"phase");
        if (phase!=READY && phase!=INVITING) return;
        if (phase==INVITING && !player.equals(ref(a,"leader"))) return;
        obj_id[] members=humans(a,player,false);
        obj_id g=getGroupObject(player);
        if (members==null || (isIdValid(fromGroup)?!fromGroup.equals(g):isIdValid(g)) ||
            isIdValid(getGroupObject(a)) || isIdValid(getMountId(a)) || getState(a,STATE_COMBAT)!=0) {
            put(a,"off",1);
            return;
        }
        if (phase==READY) reserve(a,player,members);
        put(a,"acceptedInvite",1);
    }
    public static void order(obj_id a,obj_id player,int row) throws InterruptedException {
        if (!actor(a) || !Skynet.member(a) || row<0 || row>=MENU.length) return;
        if (row==1 && player.equals(ref(a,"leader"))) {
            if (num(a,"phase")==FOLLOWING) put(a,"phase",RELEASING);
            else put(a,"off",1);
            sendSystemMessage(player,"Rannik is standing down.",null);
            return;
        }
        if (row==0 && num(a,"phase")==READY && !isIdValid(getGroupObject(a))
            && !isIdValid(getMountId(a)) && getState(a,STATE_COMBAT)==0 && getHealth(a)>1) {
            obj_id[] members=humans(a,player,false);
            if (members==null) {
                sendSystemMessage(player,"Only a nearby solo player or group leader can invite. Keep the whole test group nearby and out of combat and PvP.",null);
                return;
            }
            reserve(a,player,members);
            // Only the human who chose the Invite row may issue this single targeted command.
            if (!queueCommand(player,INVITE,a,"",COMMAND_PRIORITY_DEFAULT)) put(a,"off",1);
        }
        sendSystemMessage(player,status(a),null);
    }
    public static String status(obj_id a) throws InterruptedException {
        obj_id g=getGroupObject(a);
        if (num(a,"off")!=0 || num(a,"phase")==RELEASING) {
            if (isIdValid(g) && a.equals(getGroupLeaderId(g))) return "Crew stopped. Transfer leadership away from Rannik before removal.";
            if (num(a,"leaveTime")>0 && getCalendarTime()-num(a,"leaveTime")>=5)
                return "Crew waiting for the group leader to remove Rannik. Further invitations blocked.";
            return "Crew stopping. Waiting for safe dismount and roster removal.";
        }
        switch (num(a,"phase")) {
            case READY: return getState(a,STATE_COMBAT)!=0 ? "Crew waiting for combat to clear before inviting."
                : "Crew ready. Target Rannik and use /invite. Passenger seat feedback enabled.";
            case INVITING: return "Crew invitation requested.";
            case JOINING: return "Crew waiting for confirmed membership.";
            default: int seat=passengerSeat(a,getMountId(a));
                return "Crew | "+(seat>0?"Passenger seat "+seat:
                num(a,"combatWait")==1?"Waiting for combat to clear":
                num(a,"pathRetry")>getCalendarTime()?"Path blocked | retrying on foot":
                utils.hasScriptVar(a,BLOCK)?"On foot | "+utils.getStringScriptVar(a,BLOCK):"Following on foot")
                +" | Humans "+num(a,"pcCount");
        }
    }
    public static boolean step(obj_id a) throws InterruptedException {
        if (!near(positionOf(a)) || factions.isDeclared(a)) return false;
        obj_id g=getGroupObject(a),leader=ref(a,"leader");
        int phase=num(a,"phase"), now=getCalendarTime();
        // A nearby impact can put an idle actor in combat before anyone has invited him.
        // Stay available but do not start a join, attack, board, or disturb a human's actions.
        if (phase==READY) return !isIdValid(g) && !isIdValid(getMountId(a));
        if ((phase==INVITING || (phase==JOINING && !isIdValid(g))) && getState(a,STATE_COMBAT)!=0) return false;
        if (phase==RELEASING || (phase==FOLLOWING && !isIdValid(g))) {
            put(a,"phase",RELEASING);
            if (detached(a)) {
                resetMotion(a);
                for (int i=0;i<num(a,"pcCount");i++) link(a,"pc"+i,null);
                link(a,"leader",null);
                link(a,"group",null);
                put(a,"leaving",0);
                put(a,"leaveTime",0);
                put(a,"pcCount",0);
                put(a,"acceptedInvite",0);
                clearWait(a);
                put(a,"noticeAfter",0);
                put(a,"combatWait",0);
                put(a,"phase",READY);
            }
            return true;
        }
        if (phase==INVITING) {
            if (isIdValid(g) || now>=num(a,"deadline") || !sameRoster(a,humans(a,leader,false))) return false;
            obj_id group=getGroupObject(leader);
            if (!sameGroup(a,group) || (num(a,"soloInvite")==1 && isIdValid(group))) return false;
            float distance=getDistance(a,leader);
            if (!(distance>=0 && distance<=8) || !canSee(leader,a)) return false;
            if (now<num(a,"acceptAt") || num(a,"acceptedInvite")!=1) return true;
            // The scoped native hook checks the expected inviter again at command execution.
            // Missing notification, a conflicting invite or an old reply cannot authorize a join.
            put(a,"phase",JOINING);
            return queueCommand(a,JOIN,leader,"",COMMAND_PRIORITY_DEFAULT);
        }
        if (phase==JOINING && !isIdValid(g)) return now<num(a,"deadline") && eligible(leader,false);
        if (!isIdValid(g) || !sameGroup(a,g) || !eligible(leader,true) || !g.equals(getGroupObject(leader))) return false;
        obj_id[] members=humans(a,leader,true);
        if (!sameRoster(a,members)) return false;
        if (phase==JOINING) {
            if (now>=num(a,"deadline")) return false;
            link(a,"group",g);
            put(a,"phase",FOLLOWING);
            sendSystemMessage(leader,"Rannik joined. Park a multi-seat vehicle within 5 m and wait for his seat message. Stay within 80 m of the test site.",null);
        }
        return travel(a,g,leader,members);
    }

    private static int passengerSeat(obj_id a,obj_id v) throws InterruptedException {
        if (!valid(v) || !v.equals(getMountId(a)) || a.equals(getRiderId(v))
            || a.equals(getObjectInSlot(v,"rider"))) return 0;
        for (int i=1;i<=7;i++) if (a.equals(getObjectInSlot(v,"rider"+i))) return i;
        return 0;
    }
    private static void clearWait(obj_id a) throws InterruptedException {
        if (utils.hasScriptVar(a,BLOCK)) utils.removeScriptVar(a,BLOCK);
        if (num(a,"nextBoard")!=0) put(a,"nextBoard",0);
    }
    private static void blocked(obj_id a,obj_id leader,String issue) throws InterruptedException {
        int now=getCalendarTime();
        if (!utils.hasScriptVar(a,BLOCK) || !issue.equals(utils.getStringScriptVar(a,BLOCK))) {
            utils.setScriptVar(a,BLOCK,issue);
            put(a,"blockedSince",now);
            put(a,"reported",0);
        } else if (num(a,"reported")==0 && now>=num(a,"blockedSince")+3 && now>=num(a,"noticeAfter")) {
            sendSystemMessage(leader,"Rannik is still on foot ("+issue+").",null);
            put(a,"reported",1);
            put(a,"noticeAfter",now+15);
        }
    }
    private static boolean leaveSeat(obj_id a) throws InterruptedException {
        obj_id v=getMountId(a);
        if (isIdValid(v)) {
            // Dismounting the driver can eject everyone. Only touch our numbered seat.
            int seat=passengerSeat(a,v);
            if (seat==0) return false;
            dismountCreature(a);
            if (isIdValid(getMountId(a))) return false;
        }
        // A driver exit may have cleared the mount reference first. Wait for the slots too.
        obj_id previous=ref(a,"vehicle");
        if (valid(previous)) {
            if (previous.equals(getContainedBy(a)) || a.equals(getObjectInSlot(previous,"rider"))) return false;
            for (int i=1;i<=7;i++) if (a.equals(getObjectInSlot(previous,"rider"+i))) return false;
        }
        link(a,"driver",null);
        link(a,"vehicle",null);
        return true;
    }
    private static boolean nearbyRide(obj_id v,obj_id first) throws InterruptedException {
        if (!near(v) || isDisabled(v) || !vehicle.isVehicle(v) || !valid(first)) return false;
        float d=getDistance(v,first);
        return d>=0 && d<=10;
    }
    private static String board(obj_id a,obj_id g,obj_id leader,obj_id v,obj_id first) throws InterruptedException {
        if (!nearbyRide(v,first)) return "no nearby working vehicle";
        obj_id driver=getRiderId(v);
        if (!eligible(driver,false) || !driver.equals(getObjectInSlot(v,"rider"))) return "waiting for driver";
        String issue=PassengerCheck.issue(a,g,leader,driver,v);
        if (issue!=null) return issue;
        int code=canPutInSlot(a,v,"rider1"),firstCode=code;
        for (int i=2;code!=CEC_SUCCESS && i<=7;i++) code=canPutInSlot(a,v,"rider"+i);
        if (code!=CEC_SUCCESS) return "seat check failed ("+firstCode+")";
        if (!driver.equals(getRiderId(v)) || !driver.equals(getObjectInSlot(v,"rider"))) return "driver changed";
        // As in the normal mounting command, clear only this NPC's queued actions.
        resetMotion(a);
        queueClear(a);
        boolean mounted=mountCreature(a,v);
        int seat=passengerSeat(a,v);
        if (mounted && seat>0 && driver.equals(getRiderId(v))) {
            link(a,"driver",driver);
            link(a,"vehicle",v);
            clearWait(a);
            sendSystemMessage(leader,"Rannik boarded passenger seat "+seat+".",null);
            return null;
        }
        if (isIdValid(getMountId(a))) put(a,"off",1);
        put(a,"nextBoard",getCalendarTime()+2);
        return "server could not seat Rannik";
    }
    private static boolean travel(obj_id a,obj_id g,obj_id leader,obj_id[] members) throws InterruptedException {
        obj_id first=getMountId(leader), current=getMountId(a);
        // Combat only pauses an already verified roster. No attacks or new rides while fighting.
        boolean waiting=getState(a,STATE_COMBAT)!=0;
        for (obj_id member:members) if (getState(member,STATE_COMBAT)!=0) waiting=true;
        put(a,"combatWait",waiting?1:0);
        if (isIdValid(current)) {
            obj_id driver=ref(a,"driver");
            if (current.equals(ref(a,"vehicle")) && passengerSeat(a,current)>0 && nearbyRide(current,first)
                && eligible(driver,true) && driver.equals(getRiderId(current)) && driver.equals(getObjectInSlot(current,"rider"))
                && current.equals(getMountId(driver)) && g.equals(getGroupObject(driver))
                && vehicle.mountPermissionCheck(current,a,false)) return true;
        }
        if ((isIdValid(current) || isIdValid(ref(a,"vehicle"))) && !leaveSeat(a)) return true;
        if (waiting) {
            clearWait(a);
            resetMotion(a);
            return true;
        }
        if (!isIdValid(first)) clearWait(a);
        else if (getCalendarTime()>=num(a,"nextBoard")) {
            String issue=board(a,g,leader,first,first);
            if (issue==null) return true;
            for (obj_id p:members) {
                if (num(a,"off")!=0) return false;
                obj_id v=getMountId(p);
                if (isIdValid(v) && !first.equals(v) && p.equals(getRiderId(v)) && board(a,g,leader,v,first)==null) return true;
            }
            blocked(a,leader,issue);
        }
        if (num(a,"off")!=0 || isIdValid(getMountId(a))) return false;
        location destination=getLocation(positionOf(leader));
        approach(a,destination.x,destination.z,3,true);
        return true;
    }

    // Keep the NPC alive until it is out of every passenger slot and the group has released it.
    // A named group target and a nonleader check prevent a leader's untargeted disband action.
    public static boolean detached(obj_id a) throws InterruptedException {
        if (!leaveSeat(a)) return false;
        stop(a);
        obj_id g=getGroupObject(a);
        int now=getCalendarTime();
        if (!isIdValid(g)) return num(a,"phase")!=JOINING || num(a,"leaving")==1 || now>=num(a,"deadline");
        if (!exists(g) || !isIdValid(getGroupLeaderId(g)) || a.equals(getGroupLeaderId(g))) return false;
        if (num(a,"leaving")==0) {
            put(a,"leaving",1);
            put(a,"leaveTime",now);
            queueCommand(a,LEAVE,g,"",COMMAND_PRIORITY_DEFAULT);
        }
        return false;
    }
}
