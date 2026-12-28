package script.old_flurry;

import script.obj_id;
import script.location;
import script.library.factions;
import script.library.utils;
import script.library.vehicle;
import script.library.callable;
import script.library.xp;
import script.library.pet_lib;
import script.library.beast_lib;
import script.library.buff;
import script.library.ai_lib;
import script.library.combat;
import static script.old_flurry.qa_commando.*;

/** Native party and ground passenger trial. Reservation state belongs only to this NPC. */
public final class CrewTravel extends script.systems.combat.combat_base {
    public static final String TEMPLATE="object/creature/npc/base/of_rannik.iff";
    public static final String[] MENU={"Invite Rannik to my group","Dismiss Rannik","Status"};
    // Wire CRCs of the engine group commands. Match these to your command table.
    private static final int INVITE=0x88505D58, JOIN=0xA99E6807, LEAVE=0x5061D654;
    private static final int READY=0, INVITING=1, JOINING=2, FOLLOWING=3, RELEASING=4;
    private static final int TIMEOUT=12;
    private static final String BLOCK="old_flurry.crew.boarding";
    private static final String SWOOP="object/mobile/vehicle/speederbike_swoop.iff";
    private static final float BIKE_SPEED=21.9f;

    // Only the existing instance controller can identify an admitted party.
    // Never reserve a new instance, grant a key, or add an NPC to its player list.
    private static boolean stockMap(String scene,String name) {
        if (name==null) return false;
        if ("dungeon1".equals(scene))
            return "heroic_axkva_min".equals(name) || "heroic_ig88".equals(name) ||
                "heroic_star_destroyer".equals(name) || "heroic_exar_kun".equals(name);
        if ("adventure1".equals(scene)) return "heroic_tusken_army".equals(name);
        if (!"mustafar".equals(scene)) return false;
        switch (name) {
            case "uplink_cave": case "old_republic_facility": case "decrepit_droid_factory":
            case "working_droid_factory": case "mustafar_droid_army": case "mustafar_volcano":
            case "sher_kar_cave": case "obiwan_crystal_cave": return true;
            default: return false;
        }
    }
    private static boolean dedicated(String scene) {
        return "adventure1".equals(scene) || "dungeon1".equals(scene);
    }
    private static obj_id stockRoom(obj_id o) throws InterruptedException {
        String s=getCurrentSceneName();
        if ((!dedicated(s) && !"mustafar".equals(s)) || !valid(o) ||
            !stockMap(s,script.library.locations.getBuildoutAreaName(o))) return null;
        obj_id c=script.library.instance.getAreaInstanceController(o);
        return valid(c)?c:null;
    }
    private static obj_id roomOf(obj_id o) throws InterruptedException {
        return stockRoom(o);
    }
    private static boolean memberOf(obj_id p,obj_id room) throws InterruptedException {
        if (!valid(p) || !isPlayer(p) || !valid(room) || !room.equals(roomOf(p))) return false;
        String members=script.library.instance.getPlayerList(room);
        return members!=null && script.library.instance.isPlayerInPlayerList(p,members);
    }
    private static boolean permittedBoss(obj_id a,obj_id p,obj_id target) throws InterruptedException {
        obj_id room=roomOf(p);
        return valid(room) && room.equals(ref(a,"admission")) && room.equals(roomOf(a))
            && room.equals(roomOf(target)) && memberOf(p,room) && room.equals(stockRoom(p));
    }
    private static boolean ordinary(obj_id o) throws InterruptedException {
        if (dedicated(getCurrentSceneName())) return false;
        if (stockMap(getCurrentSceneName(),script.library.locations.getBuildoutAreaName(o))) return false;
        return !isIdValid(script.library.instance.getAreaInstanceController(o));
    }
    private static boolean sameVisit(obj_id a,obj_id b) throws InterruptedException {
        obj_id room=roomOf(a);
        if (!isIdValid(room)) return !isIdValid(roomOf(b)) && ordinary(a) && ordinary(b);
        return room.equals(roomOf(b));
    }
    private static obj_id building(location p) throws InterruptedException {
        if (p==null || !valid(p.cell)) return null;
        obj_id b=getContainedBy(p.cell);
        if (!valid(b)) return null;
        String template=getTemplateName(b),name=getCellName(p.cell);
        return template!=null && template.startsWith("object/building/") && name!=null && !name.isEmpty()
            && p.cell.equals(getCellId(b,name)) ? b : null;
    }
    private static boolean allowed(obj_id who,location place) throws InterruptedException {
        if (!isIdValid(place.cell)) return true;
        obj_id b=building(place);
        return valid(b) && valid(who) && permissionsIsAllowed(b,who) && permissionsIsAllowed(place.cell,who);
    }
    private static boolean groundOrCell(obj_id o) throws InterruptedException {
        if (!valid(o) || !isInWorld(o)) return false;
        location p=getLocation(o);
        if (p==null || !getCurrentSceneName().equals(p.area) || !Float.isFinite(p.x)
            || !Float.isFinite(p.y) || !Float.isFinite(p.z)) return false;
        if (!isIdValid(p.cell)) return outside(o);
        return valid(building(p));
    }
    public static boolean crewPlace(obj_id o) throws InterruptedException {
        if (!groundOrCell(o)) return false;
        obj_id room=roomOf(o);
        if (isIdValid(room)) return !isPlayer(o) || memberOf(o,room);
        return ordinary(o);
    }
    public static boolean bindVisit(obj_id a,obj_id p) throws InterruptedException {
        if (!crewPlace(a) || !crewPlace(p) || !sameVisit(a,p) || !allowed(a,getLocation(a))) return false;
        obj_id room=roomOf(p);
        if (isIdValid(room)) link(a,"admission",room);
        return true;
    }
    private static boolean visitCurrent(obj_id a,obj_id p) throws InterruptedException {
        obj_id room=ref(a,"admission");
        if (isIdValid(room)) return room.equals(roomOf(a)) && memberOf(p,room);
        return ordinary(positionOf(a)) && ordinary(positionOf(p));
    }
    private static boolean mayCall(obj_id p) throws InterruptedException {
        obj_id anchor=positionOf(p);
        if (!crewPlace(anchor)) return false;
        if (isIdValid(roomOf(anchor))) return p.equals(anchor) && allowed(p,getLocation(p));
        return outside(anchor);
    }
    private static boolean sameCell(obj_id first,obj_id other) throws InterruptedException {
        obj_id x=getLocation(first).cell,y=getLocation(other).cell;
        return isIdValid(x)?x.equals(y):!isIdValid(y);
    }
    private static boolean sameFiringArea(obj_id a,obj_id p,obj_id target) throws InterruptedException {
        return crewPlace(a) && crewPlace(p) && crewPlace(target) && visitCurrent(a,p)
            && sameVisit(a,target) && sameCell(a,p) && sameCell(a,target)
            && allowed(a,getLocation(a)) && allowed(p,getLocation(p));
    }
    private static location localSpot(obj_id leader,float radius) throws InterruptedException {
        location p=getLocation(leader);
        if (!isIdValid(p.cell)) return beside(leader,radius);
        if (!allowed(leader,p)) return null;
        for (float r:new float[]{radius,1.25f}) for (int i=0;i<8;i++) {
            double theta=i*Math.PI/4;
            location point=new location(p.x+r*(float)Math.sin(theta),p.y,p.z-r*(float)Math.cos(theta),p.area,p.cell);
            if (isValidInteriorLocation(point) && canSee(leader,point)) return point;
        }
        return null;
    }
    // Preserve cell-local coordinates and let native portal routing take the NPC
    // through the actual doorway. Never setLocation across an ordinary doorway.
    private static boolean walkInside(obj_id a,obj_id p,float radius) throws InterruptedException {
        location dest=getLocation(p),here=getLocation(a);
        if (!isIdValid(here.cell) && !isIdValid(dest.cell)) {
            if (num(a,"doorRetry")!=0) {resetMotion(a);put(a,"doorRetry",0);}
            return false;
        }
        boolean together=sameCell(a,p);
        if (!together) clearAssist(a);
        if (!allowed(a,dest) || !allowed(p,dest)) {
            resetMotion(a);
            put(a,"doorRetry",0);
            if (getCalendarTime()>=num(a,"doorNotice")) {
                sendSystemMessage(p,"Rannik is waiting for access at the doorway.",null);
                put(a,"doorNotice",getCalendarTime()+15);
            }
            return true;
        }
        if (together && Math.abs(dist(a,dest.x,dest.z)-radius)<=0.7f && Math.abs(here.y-dest.y)<1.5f) {
            resetMotion(a);
            put(a,"doorRetry",0);
            return true;
        }
        int now=getCalendarTime();
        if (now<num(a,"doorRetry") && (isIdValid(dest.cell)?dest.cell.equals(ref(a,"doorCell")):!isIdValid(ref(a,"doorCell")))) return true;
        location goal=localSpot(p,radius);
        if (goal==null && !together) goal=new location(dest.x,dest.y,dest.z,dest.area,dest.cell);
        if (goal==null) { resetMotion(a);return true; }
        setMovementRun(a);
        pathTo(a,goal);
        link(a,"doorCell",dest.cell);
        put(a,"doorRetry",now+2);
        return true;
    }


    public static boolean actor(obj_id a) throws InterruptedException {
        return valid(a) && !isPlayer(a) && TEMPLATE.equals(getTemplateName(a)) && num(a,"crew")==1;
    }
    public static boolean expectGroup(obj_id a) throws InterruptedException {
        return actor(a) && num(a,"phase")>=JOINING;
    }
    // Only Tatooine has a standing range. Other crews dispatch beside their own leader.
    private static boolean atSite(obj_id o) throws InterruptedException {
        return atRange(o,80);
    }
    public static location rendezvous(obj_id leader) throws InterruptedException {
        return roster(null,leader,false,true)!=null?localSpot(positionOf(leader),3f):null;
    }
    private static obj_id positionOf(obj_id who) throws InterruptedException {
        obj_id v=getMountId(who);
        return isIdValid(v)?v:who;
    }
    private static boolean present(obj_id p) throws InterruptedException {
        return valid(p) && isPlayer(p) && isPlayerConnected(p) && !factions.isDeclared(p) && crewPlace(positionOf(p));
    }
    private static boolean down(obj_id p) throws InterruptedException {
        return isDead(p) || isIncapacitated(p);
    }
    private static boolean eligible(obj_id p,boolean confirmed) throws InterruptedException {
        return present(p) && !down(p) && (confirmed || getState(p,STATE_COMBAT)==0);
    }
    // The engine decides capacity. A named dispatch may originate outside the rendezvous area.
    private static obj_id[] humans(obj_id a,obj_id leader,boolean joined) throws InterruptedException {
        return roster(a,leader,joined,joined || num(a,"named")==1);
    }
    private static obj_id[] roster(obj_id a,obj_id leader,boolean joined,boolean remote) throws InterruptedException {
        // The group service can commit a join between ticks, just before the driver starts PvE.
        boolean confirmed=joined && (num(a,"phase")==FOLLOWING || num(a,"phase")==JOINING);
        // A casualty is still a member, but cannot join, command, drive or be recalled.
        boolean serving=joined && num(a,"phase")==FOLLOWING;
        if (!joined && !mayCall(leader)) return null;
        if (!(serving?present(leader):eligible(leader,confirmed)) || (!remote && !atSite(positionOf(leader)))) return null;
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
        int remoteCount=0;
        java.util.HashSet<obj_id> seen=new java.util.HashSet<>();
        for (obj_id member:members) {
            if (!isIdValid(member) || !seen.add(member)) return null;
            if (serving && !leader.equals(member) && !a.equals(member)) {
                // A distant party member may have no local object. They cannot be
                // assigned, receive orders, drive the escort or contribute a target.
                if (!valid(member)) {remoteCount++;continue;}
                if (!isPlayer(member) || factions.isDeclared(member)) return null;
                location pos=getLocation(positionOf(member));
                if (!isPlayerConnected(member) || pos==null || !getCurrentSceneName().equals(pos.area)) {
                    remoteCount++;continue;
                }
            }
            if (!valid(member) || !g.equals(getGroupObject(member))) return null;
            if (member.equals(a)) {
                if (!joined || sawBot) return null;
                sawBot=true;
                continue;
            }
            if (n>=count || !(serving?present(member):eligible(member,confirmed)) || (!remote && !atSite(positionOf(member)))) return null;
            if ((!joined && !mayCall(member)) || !sameVisit(positionOf(leader),positionOf(member))) return null;
            result[n++]=member;
            if (leader.equals(member)) sawLeader=true;
        }
        if (n+remoteCount!=count || !sawLeader || sawBot!=joined) return null;
        return remoteCount==0?result:java.util.Arrays.copyOf(result,n);
    }
    // Freeze only the invitation. After confirmation the group ID, its live
    // leader and this actor identify the assignment. Never modify a human roster.
    private static void refreshMembers(obj_id a,obj_id leader,obj_id[] members) throws InterruptedException {
        boolean promoted=!leader.equals(ref(a,"leader"));
        if (!promoted && sameRoster(a,members)) return;
        endCover(a); // threat samples are indexed by the old roster
        obj_id assigned=ref(a,"assigned"),shooter=ref(a,"shooter");
        boolean keepGuard=false,keepFire=false;
        for (obj_id member:members) {
            if (member.equals(assigned)) keepGuard=true;
            if (member.equals(shooter)) keepFire=true;
        }
        if (promoted || !keepGuard) link(a,"assigned",null);
        if (promoted || (isIdValid(shooter) && !keepFire)) clearAssist(a);
        if (promoted) {
            link(a,"leader",leader);
            put(a,"buttonAfter",0);
            put(a,"replyAfter",0);
            reservationChanged(a);
        }
        int previous=num(a,"pcCount");
        for (int i=0;i<members.length;i++) link(a,"pc"+i,members[i]);
        for (int i=members.length;i<previous;i++) link(a,"pc"+i,null);
        put(a,"pcCount",members.length);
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
    private static boolean reserve(obj_id a,obj_id player,obj_id[] members) throws InterruptedException {
        synchronized (qa_commando.class) {
            if (!canReserve(a,player)) return false;
            record(a,player,members);
            return true;
        }
    }
    private static void record(obj_id a,obj_id player,obj_id[] members) throws InterruptedException {
        obj_id g=getGroupObject(player);
        link(a,"leader",player);
        link(a,"group",g);
        put(a,"soloInvite",isIdValid(g)?0:1);
        put(a,"pcCount",members.length);
        for (int i=0;i<members.length;i++) link(a,"pc"+i,members[i]);
        put(a,"phase",INVITING);
        put(a,"acceptAt",getCalendarTime()+2);
        put(a,"deadline",getCalendarTime()+TIMEOUT);
        reservationChanged(a);
    }
    // Only installed temporarily on an issuing player by the server command table.
    // Preserve native player-name resolution, targeting and all nonmatching commands.
    public int cmdRannikInvite(obj_id self,obj_id target,String params,float time) throws InterruptedException {
        if (params==null || params.length()>32 || !"rannik".equalsIgnoreCase(params.trim())
            || isIdValid(target) || !valid(self) || !isPlayer(self)
            || isIdValid(getPlayerIdFromFirstName("rannik"))) return SCRIPT_CONTINUE;
        return dispatch(self);
    }
    private static int dispatch(obj_id self) throws InterruptedException {
        synchronized (qa_commando.class) {
            if (!valid(self) || !isPlayer(self)) return SCRIPT_CONTINUE;
            if (isIdValid(crewForCommand(self))) {
                sendSystemMessage(self,"You already have a Rannik assignment in progress.",null);
                return SCRIPT_OVERRIDE;
            }
            obj_id[] members=roster(null,self,false,true);
            if (members==null) {
                sendSystemMessage(self,"Invite as leader with everyone outdoors on the same planet or in one supported instance, out of combat and PvP.",null);
                return SCRIPT_OVERRIDE;
            }
            obj_id a=callCrew(self);
            if (!isIdValid(a)) return SCRIPT_CONTINUE;
            if (num(a,"phase")!=READY || isIdValid(getGroupObject(a)) || isIdValid(getMountId(a))
                || !(num(a,"privateDispatch")==1?crewPlace(a):atSite(a)) || getState(a,STATE_COMBAT)!=0
                || factions.isDeclared(a) || getHealth(a)<=1 || !reserve(a,self,members)) {
                sendSystemMessage(self,"Rannik is unavailable. Check your group and try again.",null);
                return SCRIPT_OVERRIDE;
            }
            put(a,"named",1);
            // Dispatch after the engine detaches the temporary command hook.
            put(a,"dispatch",1);
            return SCRIPT_OVERRIDE;
        }
    }
    public static boolean namedFor(obj_id a,obj_id player) throws InterruptedException {
        return num(a,"phase")==INVITING && num(a,"named")==1 && num(a,"dispatch")==0
            && eligible(player,false) && player.equals(ref(a,"leader"));
    }
    // The three channels share one decision path. Never forward or retain player text.
    private static final int FOLLOW_ORDER=1, GUARD_ORDER=2, HOLD_ORDER=3, STATUS_ORDER=4,
        DISMISS_ORDER=5, HEROICS=7, HELLO=8, RECALL=9, RESUME=10, ATTACK=11;
    public int cmdAiInvite(obj_id self,obj_id target,String params,float time) throws InterruptedException {
        if (dispatch(self)==SCRIPT_CONTINUE && valid(self) && isPlayer(self))
            sendSystemMessage(self,"Rannik is unavailable. Check your group and try clear ground outdoors.",null);
        return SCRIPT_OVERRIDE;
    }
    public int cmdAiFollow(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        return button(p,FOLLOW_ORDER);
    }
    public int cmdAiGuard(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        if ("target".equalsIgnoreCase(args==null?"":args.trim())) {
            obj_id a=crewForCommand(p);
            if (isIdValid(a) && authorized(a,p)) assign(a,p,t,true);
            else if (isPlayer(p)) sendSystemMessage(p,"Only the group leader can assign Rannik.",null);
            return SCRIPT_OVERRIDE;
        }
        return button(p,GUARD_ORDER);
    }
    // Store the assignment on this companion, never on the human or their party.
    private static void assign(obj_id a,obj_id p,obj_id explicit,boolean group) throws InterruptedException {
        obj_id g=getGroupObject(a),target=selected(p);
        if (isIdValid(explicit) && !explicit.equals(p) && !explicit.equals(target)) {
            speak(a,g,group,"Target changed. Select one groupmate and try again.");
            return;
        }
        boolean known=false;
        for (int i=0;i<num(a,"pcCount");i++) if (isIdValid(target) && target.equals(ref(a,"pc"+i))) known=true;
        float distance=known?getDistance(a,target):-1;
        if (!known || !eligible(target,true) || isIdValid(getMountId(target)) || isIdValid(getMountId(a))
            || isIdValid(getMountId(p)) || !(distance>=0 && distance<=24) || !canSee(a,target)) {
            speak(a,g,group,"Select a living group member on foot within 24 meters.");
            return;
        }
        endCover(a);
        clearAssist(a);
        resetMotion(a);
        put(a,"guard",1);
        put(a,"buttonAfter",0);
        link(a,"assigned",target.equals(p)?null:target);
        speak(a,g,group,(target.equals(p)?"Guarding you.":"Guarding your teammate. Follow brings me back.")
            +(num(a,"holdFire")==1?" Holding fire.":""));
    }
    public int cmdAiAttack(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        obj_id a=crewForCommand(p);
        if (!isIdValid(a) || !authorized(a,p)) {
            if (isPlayer(p)) sendSystemMessage(p,"Only Rannik's current group leader can order an attack.",null);
        } else attackOrder(a,p,t,true);
        return SCRIPT_OVERRIDE;
    }
    public int cmdAiHoldFire(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        if ("resume".equalsIgnoreCase(args==null?"":args.trim())) return button(p,RESUME);
        return button(p,HOLD_ORDER);
    }
    public int cmdAiStatus(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        return button(p,STATUS_ORDER);
    }
    public int cmdAiDismiss(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        return button(p,DISMISS_ORDER);
    }
    public int cmdAiRecall(obj_id p,obj_id t,String args,float time) throws InterruptedException {
        if (valid(p) && isPlayer(p) && !isIdValid(crewForCommand(p)) && isIdValid(roomOf(p)) && memberOf(p,roomOf(p)))
            return cmdAiInvite(p,t,args,time);
        return button(p,RECALL);
    }
    private static String recall(obj_id a,obj_id p) throws InterruptedException {
        if (isIdValid(getMountId(a)) || isIdValid(ref(a,"vehicle")))
            return "I'm still seated. Dismount first.";
        if (num(a,"pcCount")!=getPCGroupSize(getGroupObject(a))) return "Get the group together first.";
        if (getState(a,STATE_COMBAT)!=0) return "Wait until we're clear of combat.";
        for (int i=0;i<num(a,"pcCount");i++) if (!eligible(ref(a,"pc"+i),false))
            return "Wait until the group is clear of combat.";
        int now=getCalendarTime(), left=num(a,"recallAfter")-now;
        if (left>0) return "Recall ready in "+left+" seconds.";
        obj_id anchor=positionOf(p);
        if (!anchor.equals(p) && (!anchor.equals(ref(a,"parked")) || now-num(a,"parkTime")>2
            || dist(anchor,num(a,"parkX")/10f,num(a,"parkZ")/10f)>0.5f)) return "Park for a second, then call me.";
        boolean inside=isIdValid(ref(a,"admission"));
        if (!visitCurrent(a,p) || !crewPlace(a) || !allowed(a,getLocation(anchor)) ||
            (!inside && (!outside(a) || !outside(anchor)))) return "Meet me outside or in the same instance.";
        for (int i=0;i<num(a,"pcCount");i++) {
            obj_id member=ref(a,"pc"+i);
            if (!mayCall(member) || !sameVisit(anchor,positionOf(member))) return "Get the group together first.";
        }
        location spot=localSpot(anchor,anchor.equals(p)?(num(a,"guard")==1?2.5f:4f):3f);
        if (spot==null) return "I need a clear landing spot.";
        resetMotion(a);
        if (!setLocation(a,spot)) return "Couldn't reach you. Try open ground.";
        put(a,"recallAfter",now+15);
        return "Back on your six.";
    }
    private static int button(obj_id p,int order) throws InterruptedException {
        obj_id a=crewForCommand(p);
        if (!isIdValid(a) || !authorized(a,p)) {
            if (isPlayer(p)) sendSystemMessage(p,"Only Rannik's current group leader can give him orders.",null);
        } else decide(a,p,order,true,true);
        return SCRIPT_OVERRIDE;
    }
    public int cmdRannikGroupChat(obj_id p,obj_id target,String text,float time) throws InterruptedException {
        if (text!=null && text.length()<=128 && isPlayer(p)) {
            obj_id a=crewForCommand(p);
            if (isIdValid(a)) listen(a,p,text,true);
        }
        return SCRIPT_CONTINUE;
    }
    private static boolean authorized(obj_id a,obj_id p) throws InterruptedException {
        if (num(a,"phase")!=FOLLOWING || !eligible(p,true) || !p.equals(ref(a,"leader"))) return false;
        obj_id g=getGroupObject(a);
        return isIdValid(g) && sameGroup(a,g) && g.equals(getGroupObject(p))
            && sameRoster(a,humans(a,p,true)) && !factions.isDeclared(a);
    }
    private static int intent(String msg) {
        switch (msg) {
            case "follow": case "follow me": return FOLLOW_ORDER;
            case "guard": case "guard me": case "protect me": return GUARD_ORDER;
            case "hold fire": case "hold your fire": case "hold you fire": case "cease fire": return HOLD_ORDER;
            case "weapons free": case "resume fire": case "assist me": return RESUME;
            case "attack": case "attack my target": case "attack it": return ATTACK;
            case "status": case "report": return STATUS_ORDER;
            case "warp to me": case "recall": return RECALL;
            case "dismiss": case "stand down": return DISMISS_ORDER;
            case "heroics": case "lets do heroics": case "want to do heroics": return HEROICS;
            case "": case "hi": case "hello": case "hey": return HELLO;
            default: return 0;
        }
    }
    public static void listen(obj_id a,obj_id p,String text,boolean group) throws InterruptedException {
        if (text==null || text.isEmpty() || text.length()>128 || !authorized(a,p)) return;
        if (!group) {
            float d=getDistance(positionOf(a),positionOf(p));
            if (!(d>=0 && d<=12) || !canSee(positionOf(p),positionOf(a))) return;
        }
        String s=text.toLowerCase(java.util.Locale.ROOT).replace("'","").replace("\u2019","")
            .replaceAll("[,:.!?\\s]+"," ").trim();
        String body=s.replaceFirst("^(?:(?:hey|hi|hello) )?(?:rannik|rakkin|rakin)(?: |$)","");
        boolean addressed=!body.equals(s);
        if (addressed && ("guard my target".equals(body) || "protect my target".equals(body))) {
            assign(a,p,null,group);
            return;
        }
        if (!addressed && getCalendarTime()>=num(a,"talkUntil")) return;
        int order=intent(body);
        if (order==ATTACK) {
            if (addressed) attackOrder(a,p,null,group);
            return;
        }
        if (order==0 || (!addressed && (order==HELLO || order==DISMISS_ORDER || order==RECALL || order==RESUME))) return;
        if (addressed) put(a,"talkUntil",getCalendarTime()+30);
        decide(a,p,order,group,false);
    }
    private static void speak(obj_id a,obj_id g,boolean group,String line) throws InterruptedException {
        put(a,"replyAfter",getCalendarTime()+2);
        if (!group) {
            script.library.chat.chat(a,line);
            return;
        }
        // The QA client routes these personal messages into the Group tab. Never
        // publish as a human, open a public chat room, or trust a caller-supplied roster.
        obj_id[] recipients=humans(a,ref(a,"leader"),true);
        if (!sameGroup(a,g) || !sameRoster(a,recipients)) return;
        for (obj_id human:recipients) if (g.equals(getGroupObject(human)))
            sendSystemMessage(human,"[AI] Rannik - "+line,null);
    }
    private static void decide(obj_id a,obj_id p,int order,boolean group,boolean button) throws InterruptedException {
        endCover(a);
        String line;
        int now=getCalendarTime();
        // De-duplicate a repeated click, never a different order or changed status.
        if (button && order!=STATUS_ORDER && order!=RECALL && order!=DISMISS_ORDER
            && num(a,"button")==order && now<num(a,"buttonAfter")) return;
        if (button) {
            put(a,"button",order);
            put(a,"buttonAfter",now+2);
        } else if (order==HEROICS || order==HELLO) {
            if (now<num(a,"replyAfter")) return;
        } else {
            put(a,"buttonAfter",0);
        }
        boolean alt=num(a,"quip"+order)==1;
        switch(order) {
            case RECALL:
                line=recall(a,p);
                break;
            case FOLLOW_ORDER:
                link(a,"assigned",null);
                put(a,"guard",0);
                line=alt?"On your six.":"OK. I'll give you some room.";
                break;
            case GUARD_ORDER:
                link(a,"assigned",null);
                put(a,"guard",1);
                line=(alt?"Staying close.":"Roger. Close escort.")+(isIdValid(ref(a,"ordered"))?" Target locked.":
                    num(a,"holdFire")==1?" Holding fire.":" I'll assist and cover the group.");
                break;
            case HOLD_ORDER:
                put(a,"holdFire",1);
                clearAssist(a);
                line="Holding fire. Say 'Rannik, weapons free' to resume.";
                break;
            case RESUME:
                clearAssist(a);
                put(a,"holdFire",0);
                line="Weapons free. I'll assist your next PvE target.";
                break;
            case STATUS_ORDER:
                int seat=passengerSeat(a,getMountId(a));
                line=(driving(a,ref(a,"bike"))?"Following on my Swoop. Weapons safe.":seat>0?"Passenger seat "+seat+". Weapons safe.":
                    (isIdValid(ref(a,"assigned"))?"Assigned to a teammate. ":num(a,"guard")==1?"Close guard. ":"Following. ")
                    +assistStatus(a)+" Attacks: "+num(a,"shots")+"."+fireReport(a))
                    +" HP "+getHealth(a)+"/"+getMaxHealth(a)+", action "+getAction(a)+"/"+getMaxAction(a)
                    +", heals "+num(a,"heals")+"."+(num(a,"healFailed")==1?" Self-heal unavailable.":"");
                break;
            case DISMISS_ORDER:
                // Recipients must be checked while still in the confirmed party.
                try { speak(a,getGroupObject(a),group,"Standing down. Save me a seat."); }
                finally { put(a,"phase",RELEASING); }
                return;
            case HEROICS: line=alt?"I was hoping you'd ask.":"Let's go!"; break;
            default: line=alt?"What do you need?":"Rannik here. What's the plan?";
        }
        put(a,"quip"+order,alt?0:1);
        speak(a,getGroupObject(a),group,line);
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
        if (phase==READY && !reserve(a,player,members)) {
            // The engine has already stored this invitation. Retire an idle
            // actor with a disputed reservation rather than accepting it later.
            if (num(a,"phase")==READY) put(a,"off",1);
            return;
        }
        put(a,"acceptedInvite",1);
    }
    public static void order(obj_id a,obj_id player,int row) throws InterruptedException {
        if (!actor(a) || !Skynet.member(a) || row<0 || row>=MENU.length) return;
        if (row==1 && player.equals(ref(a,"leader"))) {
            if (num(a,"phase")==FOLLOWING && !authorized(a,player)) return;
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
            if (!reserve(a,player,members)) return;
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
                return "Crew | "+(driving(a,ref(a,"bike"))?"Driving Swoop":seat>0?"Passenger seat "+seat:
                num(a,"pathRetry")>getCalendarTime()?"Path blocked | retrying on foot":
                utils.hasScriptVar(a,BLOCK)?"On foot | "+utils.getStringScriptVar(a,BLOCK):"Following on foot")
                +" | Humans "+num(a,"pcCount")+" | "+assistStatus(a)+" | Attacks "+num(a,"shots")+" | Errors "+num(a,"shotErrors");
        }
    }
    public static boolean step(obj_id a) throws InterruptedException {
        obj_id g=getGroupObject(a),leader=ref(a,"leader");
        int phase=num(a,"phase"), now=getCalendarTime();
        boolean localDispatch=num(a,"privateDispatch")==1 && num(a,"named")==1 && (phase==INVITING || phase==JOINING);
        if (factions.isDeclared(a) || !(phase>=FOLLOWING || localDispatch ? crewPlace(positionOf(a)) : atSite(positionOf(a)))) return false;
        // A nearby impact can put an idle actor in combat before anyone has invited him.
        // Stay available but do not start a join, attack, board, or disturb a human's actions.
        if (phase==READY) return num(a,"privateDispatch")==0 && !isIdValid(g) && !isIdValid(getMountId(a));
        if ((phase==INVITING || (phase==JOINING && !isIdValid(g))) && getState(a,STATE_COMBAT)!=0) return false;
        if (phase==RELEASING || (phase==FOLLOWING && !isIdValid(g))) {
            put(a,"phase",RELEASING);
            if (detached(a)) {
                resetMotion(a);
                // Never leave an unassigned trial actor waiting at a remote dismount point.
                if (num(a,"privateDispatch")==1 || !atSite(a)) {
                    put(a,"off",1);
                    return true;
                }
                endCover(a);
                link(a,"assigned",null);
                for (int i=0;i<num(a,"pcCount");i++) link(a,"pc"+i,null);
                link(a,"leader",null);
                link(a,"group",null);
                reservationChanged(a);
                put(a,"leaving",0);
                put(a,"leaveTime",0);
                put(a,"pcCount",0);
                put(a,"acceptedInvite",0);
                put(a,"named",0);
                put(a,"dispatch",0);
                put(a,"guard",0);
                put(a,"holdFire",0);
                clearAssist(a);
                put(a,"shots",0);
                put(a,"shotErrors",0);
                put(a,"retryShot",0);
                put(a,"recallAfter",0);
                link(a,"parked",null);
                put(a,"talkUntil",0);
                put(a,"greetAt",0);
                put(a,"buttonAfter",0);
                put(a,"replyAfter",0);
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
            if (num(a,"named")==1) {
                if (num(a,"dispatch")==1) {
                    put(a,"dispatch",0);
                    return queueCommand(leader,INVITE,a,"",COMMAND_PRIORITY_DEFAULT);
                }
            } else {
                float distance=getDistance(a,leader);
                if (!(distance>=0 && distance<=8) || !canSee(leader,a)) return false;
            }
            if (now<num(a,"acceptAt") || num(a,"acceptedInvite")!=1) return true;
            // The scoped native hook checks the expected inviter again at command execution.
            // Missing notification, a conflicting invite or an old reply cannot authorize a join.
            put(a,"phase",JOINING);
            return queueCommand(a,JOIN,leader,"",COMMAND_PRIORITY_DEFAULT);
        }
        if (phase==JOINING && !isIdValid(g)) return now<num(a,"deadline") && eligible(leader,false);
        if (phase==FOLLOWING && isIdValid(g) && sameGroup(a,g) && exists(g))
            leader=getGroupLeaderId(g);
        if (!isIdValid(g) || !sameGroup(a,g) || !present(leader) || !visitCurrent(a,leader) || !g.equals(getGroupObject(leader))) return false;
        obj_id[] members=humans(a,leader,true);
        if (members==null) return false;
        if (phase==FOLLOWING) {
            refreshMembers(a,leader,members);
            // Renew a healthy assignment. Unclaimed trials and lost groups still expire.
            if (num(a,"expiry")-now<60) put(a,"expiry",now+1800);
        } else if (!sameRoster(a,members)) return false;
        if (phase==JOINING) {
            if (now>=num(a,"deadline")) return false;
            link(a,"group",g);
            reservationChanged(a);
            put(a,"phase",FOLLOWING);
            if (!sameCell(positionOf(a),positionOf(leader))) return false;
            if (num(a,"named")==1 && distToLeader(a,leader)>5) {
                location spot=localSpot(positionOf(leader),3f);
                if (spot==null || getState(a,STATE_COMBAT)!=0 || !eligible(leader,false)
                    || !setLocation(a,spot)) {
                    sendSystemMessage(leader,"No clear rendezvous. Move to open ground before trying again.",null);
                    put(a,"phase",RELEASING);
                    return true;
                }
            }
            put(a,"greetAt",now+2);
            sendSystemMessage(leader,isIdValid(ref(a,"admission"))?"Rannik joined your instance. Dismiss him before leaving.":"Rannik joined. Park a multi-seat vehicle within 5 m and wait for his seat message. Dismiss before changing planets.",null);
        }
        if (num(a,"greetAt")>0 && now>=num(a,"greetAt")) {
            put(a,"greetAt",0);
            speak(a,g,true,"Reporting for duty!");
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
        link(a,"bikeWait",null);
        if (utils.hasScriptVar(a,BLOCK)) utils.removeScriptVar(a,BLOCK);
        if (num(a,"nextBoard")!=0) put(a,"nextBoard",0);
    }
    private static void blocked(obj_id a,obj_id leader,String issue) throws InterruptedException {
        int now=getCalendarTime();
        if (!utils.hasScriptVar(a,BLOCK) || !issue.equals(utils.getStringScriptVar(a,BLOCK))) {
            utils.setScriptVar(a,BLOCK,issue);
            put(a,"blockedSince",now);
            put(a,"reported",0);
        } else if (num(a,"reported")==0 && now>=num(a,"blockedSince")+(isIdValid(ref(a,"bikeWait"))?5:3) && now>=num(a,"noticeAfter")) {
            sendSystemMessage(leader,"Rannik is still on foot ("+issue+").",null);
            put(a,"reported",1);
            put(a,"noticeAfter",now+15);
        }
    }
    // A script reference alone never grants control over a vehicle. Only our
    // freshly created one-seat, self-controlled mount can enter the driver path.
    private static boolean privateBike(obj_id v) throws InterruptedException {
        if (!valid(v) || isPlayer(v) || isObjectPersisted(v) || !SWOOP.equals(getTemplateName(v)) ||
            !vehicle.isVehicle(v) || isIdValid(getMaster(v)) || isIdValid(getGroupObject(v))) return false;
        obj_id owner=getOwner(v);
        return !isIdValid(owner) || owner.equals(v);
    }
    private static boolean ours(obj_id a,obj_id v) throws InterruptedException {
        return privateBike(v) && actor(a) && v.equals(ref(a,"bike")) && a.equals(ref(v,"pilot"))
            && num(v,"escortBike")==1 && v.equals(callable.getCallableCD(v));
    }
    private static boolean driving(obj_id a,obj_id v) throws InterruptedException {
        return ours(a,v) && v.equals(getMountId(a)) && v.equals(getContainedBy(a)) &&
            a.equals(getRiderId(v)) && a.equals(getObjectInSlot(v,"rider")) && !doesMountHaveRoom(v);
    }
    private static boolean emptyBike(obj_id v) throws InterruptedException {
        if (isIdValid(getRiderId(v)) || isIdValid(getObjectInSlot(v,"rider"))) return false;
        for (int i=1;i<=7;i++) if (isIdValid(getObjectInSlot(v,"rider"+i))) return false;
        return true;
    }
    // Only an orphaned, empty, tagged Swoop can expire independently of its driver.
    public static void bikeLease(obj_id v) throws InterruptedException {
        if (!privateBike(v) || num(v,"escortBike")!=1 || !v.equals(callable.getCallableCD(v))) return;
        obj_id a=ref(v,"pilot");
        if ((!isIdValid(a) || !exists(a)) && emptyBike(v) && destroyObject(v)) return;
        messageTo(v,"ofBikeLease",new script.dictionary(),10f,false);
    }
    private static boolean storeBike(obj_id a,obj_id v) throws InterruptedException {
        if (!ours(a,v)) return false;
        if (isIdValid(getMountId(a))) {
            if (!driving(a,v)) return false;
            stop(a);
            dismountCreature(a);
        }
        if (isIdValid(getMountId(a)) || v.equals(getContainedBy(a)) || !emptyBike(v)) return false;
        if (!destroyObject(v)) return false;
        link(a,"bike",null);
        link(a,"convoy",null);
        setBaseRunSpeed(a,7f);
        return true;
    }
    private static boolean convoy(obj_id a,obj_id g,obj_id first) throws InterruptedException {
        if (!activeRide(first,first) || vehicle.isJetPackVehicle(first) || !getMountsEnabled()
            || pet_lib.isInRestrictedScene(a)) return false;
        obj_id driver=getRiderId(first);
        return eligible(driver,true) && first.equals(getMountId(driver)) &&
            driver.equals(getObjectInSlot(first,"rider")) && g.equals(getGroupObject(driver));
    }
    private static boolean callBike(obj_id a,obj_id g,obj_id first,String issue,boolean moving) throws InterruptedException {
        int now=getCalendarTime();
        // Allow a few ticks to park, fill a seat or board another group member.
        // Unknown scripts, bad control devices and failed permissions stay closed.
        if (!("no passenger space".equals(issue) ||
            ("park within 5 m".equals(issue) && (moving || !doesMountHaveRoom(first)) &&
                (hasObjVar(first,"vehicularTestBed") || hasScript(first,"ai.pet"))))
            || num(a,"off")!=0 || isIdValid(getMountId(a)) || isIdValid(ref(a,"bike")) ||
            !outside(a) || !convoy(a,g,first) || !isInWorldCell(a) || !isInWorldCell(first)) {
            link(a,"bikeWait",null);
            return false;
        }
        if (!first.equals(ref(a,"bikeWait"))) {
            link(a,"bikeWait",first);
            put(a,"bikeAt",now+4);
            return false;
        }
        if (now<num(a,"bikeAt")) return false;
        put(a,"bikeAt",now+12);
        location spot=beside(a,1f);
        if (spot==null) return false;
        obj_id v=createObject(SWOOP,spot);
        if (!privateBike(v) || !emptyBike(v)) return false;
        boolean riding=false;
        try {
            for (String s:new String[]{"systems.vehicle_system.vehicle_base","systems.vehicle_system.vehicle_ping",
                    "systems.combat.credit_for_kills"}) {
                if (hasScript(v,s)) detachScript(v,s);
                if (hasScript(v,s)) return false;
            }
            setWantSawAttackTriggers(v,false);
            pvpSetAttackableOverride(v,false);
            if (!setInvulnerable(v,true) || !isInvulnerable(v) || !setObjVar(v,"denyLoot",1)
                || !callable.setCallableCD(v,v) || !setObjVar(v,"ai.pet.trainedMount",1)
                || couldPetBeMadeMountable(v)!=MSC_CREATURE_MOUNTABLE || !makePetMountable(v)) return false;
            vehicle.initializeVehicle(v);
            setWaterModPercent(v,1f);
            setBaseRunSpeed(v,BIKE_SPEED);
            if (canPutInSlot(a,v,"rider")!=CEC_SUCCESS || !doesMountHaveRoom(v) || !pet_lib.canMount(v,a)) return false;
            link(a,"bike",v);
            link(v,"pilot",a);
            put(v,"escortBike",1);
            resetMotion(a);
            queueClear(a);
            setHibernationDelay(a,30f);
            setHibernationDelay(v,30f);
            if (!mountCreature(a,v) || !driving(a,v)) return false;
            attachScript(v,SCRIPT);
            if (!hasScript(v,SCRIPT) || !messageTo(v,"ofBikeLease",new script.dictionary(),10f,false)) return false;
            setBaseRunSpeed(a,BIKE_SPEED);
            setMovementRun(a);
            if (!follow(a,first,4f,6f)) return false;
            link(a,"convoy",first);
            clearWait(a);
            clearAssist(a);
            riding=true;
            return true;
        } finally {
            if (!riding) {
                if (v.equals(ref(a,"bike"))) storeBike(a,v);
                else if (privateBike(v) && emptyBike(v)) destroyObject(v);
            }
        }
    }
    private static boolean leaveSeat(obj_id a) throws InterruptedException {
        obj_id bike=ref(a,"bike");
        if (isIdValid(bike) && exists(bike)) return storeBike(a,bike);
        if (isIdValid(ref(a,"convoy"))) {
            stop(a);
            setBaseRunSpeed(a,7f);
            link(a,"convoy",null);
            link(a,"bike",null);
        }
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
    private static boolean activeRide(obj_id v,obj_id first) throws InterruptedException {
        return outside(v) && !isDisabled(v) && vehicle.isVehicle(v) && outside(first);
    }
    private static boolean nearbyRide(obj_id v,obj_id first) throws InterruptedException {
        if (!activeRide(v,first)) return false;
        float d=getDistance(v,first);
        return d>=0 && d<=10;
    }
    private static String board(obj_id a,obj_id g,obj_id leader,obj_id v,obj_id first) throws InterruptedException {
        if (!nearbyRide(v,first)) return "no nearby working vehicle";
        obj_id driver=getRiderId(v);
        if (!eligible(driver,true) || getState(driver,STATE_COMBAT)!=0
            || !driver.equals(getObjectInSlot(v,"rider"))) return "waiting for driver";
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
    private static void clearAssist(obj_id a) throws InterruptedException {
        link(a,"ordered",null);
        put(a,"orderEnd",0);
        link(a,"enemy",null);
        link(a,"shooter",null);
        put(a,"lastDamage",0);
        put(a,"blockedShotAt",0);
        put(a,"inbound",0);
        put(a,"lastHitAt",0);
        put(a,"assistSince",0);
        link(a,"second",null);
        put(a,"secondUntil",0);
        put(a,"assistUntil",0);
        put(a,"assistState",0);
    }
    private static String assistStatus(obj_id a) throws InterruptedException {
        if (num(a,"holdFire")==1 && !isIdValid(ref(a,"ordered"))) return "Hold fire confirmed.";
        switch (num(a,"assistState")) {
            case 1: return "Assisting your target.";
            case 2: return "Pausing fire to protect kill credit.";
            case 3: return "Shot blocked. Check range and line of sight.";
            case 4: return "Combat action unavailable. Still following.";
            case 5: return "Waiting for action to recover.";
            case 6: return "The cannon couldn't fire. Still following.";
            case 7: return "Attacking your marked target.";
            case 8: return "Target marked. Waiting on cooldown.";
            case 9: return "Leader down. Covering a group member.";
            case 10: return "Leader down. Standing by for the group.";
            case 11: return "Defending the group.";
            case 12: return "Target locked. Waiting for a clear shot.";
            default: return num(a,"combatWait")==1?"No active PvE target. Still following.":"PvE assist ready.";
        }
    }
    private static obj_id selected(obj_id leader) throws InterruptedException {
        obj_id target=getIntendedTarget(leader);
        return isIdValid(target)?target:getTarget(leader);
    }
    // Lairs are destructible tangibles. Never run creature health, group or pet calls
    // on them. The visible object and the actual spawner must point to one another.
    private static boolean neutral(obj_id o) throws InterruptedException {
        obj_id owner=getOwner(o);
        return (!isIdValid(owner) || o.equals(owner)) && pvpGetAlignedFaction(o)==0
            && !hasObjVar(o,"faction") && !utils.hasScriptVar(o,combat.DAMAGE_REDIRECT);
    }
    private static boolean lair(obj_id o,obj_id fighter) throws InterruptedException {
        String template=getTemplateName(o);
        String root="object/tangible/lair/base/";
        if (template==null || !template.startsWith(root) || !template.endsWith(".iff")
            || !isTangible(o) || !hasScript(o,"systems.npc_lair.lair_destruct")
            || !hasScript(o,"systems.combat.credit_for_kills") || !hasObjVar(o,"poi.baseObject")
            || hasObjVar(o,"lairDestroyed") || isDisabled(o) || isInvulnerable(o)
            || getHitpoints(o)<=0 || getMaxHitpoints(o)<=0 || !neutral(o)) return false;
        obj_id base=getObjIdObjVar(o,"poi.baseObject");
        if (!valid(base) || !"object/tangible/lair/npc_lair.iff".equals(getTemplateName(base))
            || !hasScript(base,"systems.npc_lair.npc_lair") || !neutral(base)
            || !hasObjVar(base,"npc_lair.target") || !o.equals(getObjIdObjVar(base,"npc_lair.target"))
            || !hasObjVar(base,"spawning.target") || !template.equals(getStringObjVar(base,"spawning.target"))) return false;
        if (hasObjVar(base,"objMission") || hasObjVar(base,"objMissionHolder") || hasObjVar(base,"objDestroyer")) {
            if (!hasObjVar(base,"objMission") || !hasObjVar(base,"objMissionHolder") || !hasObjVar(base,"objDestroyer")
                || !fighter.equals(getObjIdObjVar(base,"objMissionHolder"))
                || !fighter.equals(getObjIdObjVar(base,"objDestroyer"))) return false;
        }
        String name=template.substring(root.length());
        if (name.startsWith("objective_"))
            return hasObjVar(base,"npc_lair.isNotCreatureLair") && !hasObjVar(o,"npc_lair.isCreatureLair")
                && (name.equals("objective_power_generator.iff") || name.equals("objective_power_node.iff")
                    || name.equals("objective_power_transformer.iff"));
        return !name.contains("/") && !hasObjVar(base,"npc_lair.isNotCreatureLair")
            && hasObjVar(base,"npc_lair.isCreatureLair") && hasObjVar(o,"npc_lair.isCreatureLair");
    }
    private static String creatureVeto(obj_id npc) throws InterruptedException {
        return creatureVeto(npc,false);
    }
    private static String creatureVeto(obj_id npc,boolean approvedBoss) throws InterruptedException {
        if (!Skynet.independentNpc(npc)) return "I only engage independent PvE enemies.";
        if (isDead(npc) || isIncapacitated(npc) || isInvulnerable(npc) || getHealth(npc)<=0)
            return "That target is down or protected.";
        obj_id owner=getOwner(npc);
        if ((isIdValid(owner) && !npc.equals(owner)) || isIdValid(getGroupObject(npc)) || isIdValid(getMountId(npc)) ||
            vehicle.isVehicle(npc) || pet_lib.isPet(npc) || beast_lib.isBeast(npc))
            return "No pets, mounts, vehicles or group members.";
        if ((!approvedBoss && ai_lib.getDifficultyClass(npc)==ai_lib.DIFFICULTY_BOSS) ||
            utils.hasScriptVar(npc,combat.DAMAGE_REDIRECT) || buff.hasBuff(npc,"bm_shield_master_player"))
            return "Boss or protected target. Holding fire.";
        return null;
    }
    // The same engine permissions apply to every shot, including a standing order.
    private static String veto(obj_id a,obj_id leader,obj_id npc) throws InterruptedException {
        if (!valid(npc) || !sameFiringArea(a,leader,npc) || a.equals(npc) || isPlayer(npc)) return "Select a creature, NPC or active nest.";
        if (isMob(npc)) {
            String reason=creatureVeto(npc,permittedBoss(a,leader,npc));
            if (reason!=null) return reason;
        } else if (!lair(npc,leader)) return "I only attack neutral PvE nests and camp power targets.";
        if (!pvpCanAttack(leader,npc) || factions.ignorePlayer(leader,npc)) return "You can't attack that target.";
        if (!pvpCanAttack(a,npc)) return "I'm not allowed to attack that target.";
        if (pvpWouldAttackCauseAlignedEnemyFlag(a,npc) || pvpWouldAttackCauseAlignedEnemyFlag(leader,npc))
            return "That would flag us. No PvP.";
        return null;
    }
    private static String reach(obj_id a,obj_id leader,obj_id npc) throws InterruptedException {
        float range=getDistance(a,npc), spacing=getDistance(a,leader);
        if (!(range>=0 && range<=64)) return "Get me within 64 meters of the target.";
        if (!(spacing>=0 && spacing<=12)) return "Wait for me to catch up.";
        return canSee(a,npc) && canSee(leader,npc)?null:"I need a clear line of sight.";
    }
    private static void trouble(obj_id a) throws InterruptedException {
        clearAssist(a);
        put(a,"assistState",4);
        put(a,"retryShot",getCalendarTime()+15);
        put(a,"shotErrors",num(a,"shotErrors")+1);
    }
    private static void attackOrder(obj_id a,obj_id leader,obj_id target,boolean group) throws InterruptedException {
        endCover(a);
        put(a,"buttonAfter",0);
        String reply;
        try {
            // The toolbar can submit look-at while the combat system still has an
            // intended target. Validate exactly the clicked object, never retarget
            // an unsafe click to another enemy or accept an unrelated stale ID.
            obj_id intended=getIntendedTarget(leader),look=getTarget(leader);
            obj_id npc=isIdValid(intended)?intended:look;
            if (isIdValid(target) && isIdValid(npc) && !target.equals(intended) && !target.equals(look)) {
                clearAssist(a);
                reply="Target changed. Select one target and press Attack again.";
            } else {
                if (isIdValid(target)) npc=target;
                reply=orderedFire(a,leader,npc,true);
            }
        } catch (RuntimeException | LinkageError failure) {
            trouble(a);
            reply="Combat action unavailable. Still following.";
        }
        speak(a,getGroupObject(a),group,reply);
    }
    private static String orderedFire(obj_id a,obj_id leader,obj_id npc,boolean first) throws InterruptedException {
        int now=getCalendarTime();
        String reason=null;
        if (getState(a,STATE_RIDING_MOUNT)!=0 || isIdValid(getMountId(a)) || isIdValid(getMountId(leader)))
            reason="Dismount first. We both need to be on foot.";
        else if (!crewPlace(a) || num(a,"heavy")!=1 || num(a,"phase")!=FOLLOWING || now<num(a,"retryShot"))
            reason="Cannon unavailable. Still following.";
        else if (!first && now>=num(a,"orderEnd")) reason="Attack order expired.";
        else {
            reason=veto(a,leader,npc);
            if (reason==null) {
                reason=reach(a,leader,npc);
                // Only an already accepted order can wait through a brief obstruction.
                if (!first && reason!=null) {
                    if (num(a,"blockedShotAt")==0) put(a,"blockedShotAt",now);
                    if (now-num(a,"blockedShotAt")<5) {
                        put(a,"assistState",12);
                        return assistStatus(a);
                    }
                }
            }
        }
        if (reason!=null) { clearAssist(a); return reason; }
        put(a,"blockedShotAt",0);
        if (first) {
            clearAssist(a);
            link(a,"ordered",npc);
            put(a,"orderEnd",now+30);
        }
        // A direct order can open combat. It applies to this one target only.
        // Do not grant XP to the leader or change normal NPC credit rules.
        int result=crewShot(a,npc);
        if (result==-1) { clearAssist(a); put(a,"assistState",6); return assistStatus(a); }
        if (result>0) put(a,"shots",num(a,"shots")+1);
        put(a,"assistState",result>0?7:result==-2?5:8);
        return assistStatus(a);
    }
    private static void assist(obj_id a,obj_id leader,obj_id[] members) throws InterruptedException {
        if (num(a,"orderEnd")!=0) {
            orderedFire(a,leader,ref(a,"ordered"),false);
            return;
        }
        if (num(a,"holdFire")!=0 ||
            isIdValid(getMountId(leader)) || isIdValid(getMountId(a)) || !crewPlace(a) ||
            num(a,"phase")!=FOLLOWING || num(a,"heavy")!=1) {
            clearAssist(a);
            return;
        }
        if (getState(leader,STATE_COMBAT)!=0 && assistTarget(a,leader)) return;
        if (getState(leader,STATE_COMBAT)==0) clearAssist(a);
        // An incoming attack is independent of selection. Never scan neutral spawns.
        // Check the assigned escort first, then the other living members and Rannik.
        for (int i=-1;i<=members.length;i++) {
            obj_id ally=i<0?leader:i==members.length?a:members[i];
            if (i>=0 && ally.equals(leader)) continue;
            if (getState(ally,STATE_COMBAT)==0 || isIdValid(getMountId(ally))) continue;
            if (!ally.equals(a) && (!eligible(ally,true) || getDistance(a,ally)>12 || !canSee(a,ally))) continue;
            obj_id authority=ally.equals(a)?leader:ally;
            obj_id attacker=threat(a,ally,"guardThreat"+i,authority);
            if (attacker==null || !creditSafe(attacker,true)) continue;
            supportingFire(a,attacker,true,null);
            if (num(a,"assistState")==1) put(a,"assistState",11);
            return;
        }
    }
    private static boolean assistTarget(obj_id a,obj_id leader) throws InterruptedException {
        obj_id npc=selected(leader);
        if (veto(a,leader,npc)!=null) { clearAssist(a); return false; }
        int dealt=weaponDamage(leader,npc);
        if (dealt<0) { clearAssist(a); return false; }
        int now=getCalendarTime();
        boolean same=npc.equals(ref(a,"enemy")) && leader.equals(ref(a,"shooter"));
        int previous=same?num(a,"lastDamage"):0;
        if (!same || dealt<previous) {
            clearAssist(a);
            link(a,"enemy",npc);
            link(a,"shooter",leader);
            put(a,"assistSince",now);
        }
        // The server timestamps the first hit only. Later increases are stronger
        // evidence. Brief gaps between hits need a still-active, reciprocal fight.
        if (dealt>previous && (same || newFight(npc))) {
            put(a,"assistUntil",now+4);
            put(a,"lastHitAt",now);
        }
        if (isMob(npc) && getState(npc,STATE_COMBAT)!=0 && leader.equals(getHateTarget(npc))
                && pvpCanAttack(npc,leader)) {
            float incoming=getHate(leader,npc);
            int value=incoming>0 && Float.isFinite(incoming)?Float.floatToIntBits(incoming):0;
            if (same && dealt>0 && num(a,"lastHitAt")>0 && now-num(a,"lastHitAt")<=8 &&
                    value>num(a,"inbound")) put(a,"assistUntil",now+4);
            put(a,"inbound",value);
        }
        put(a,"lastDamage",dealt);
        put(a,"assistState",0);
        if (dealt<=0 || now>=num(a,"assistUntil")) return false;
        if (reach(a,leader,npc)!=null) {
            put(a,"assistState",3);
            return false;
        }
        supportingFire(a,npc,false,leader);
        return num(a,"assistState")!=2;
    }
    private static int weaponDamage(obj_id fighter,obj_id npc) throws InterruptedException {
        obj_id gun=getCurrentWeapon(fighter);
        if (!valid(gun)) return -1;
        // The NPC's combat list tracks pet and weapon damage separately. A stale
        // flag, merely targeting, or a pet putting its owner on hate is insufficient.
        // Damage can be recorded before NPC aggro or without hate for an ignored GM.
        int type=hasObjVar(gun,xp.WEAPON_TYPE)?getIntObjVar(gun,xp.WEAPON_TYPE):getWeaponType(gun);
        String kind=xp.getWeaponXpType(type);
        if (kind==null || kind.isEmpty() || xp.PET_DAMAGE.equals(kind) || xp.CREATUREHANDLER.equals(kind)) return -1;
        return utils.getIntScriptVar(npc,xp.VAR_ATTACKER_LIST+"."+fighter+".xp."+kind);
    }
    private static boolean newFight(obj_id npc) throws InterruptedException {
        int age=getGameTime()-utils.getIntScriptVar(npc,xp.VAR_COMBAT_TIMESTAMP);
        return age>=0 && age<=4 && utils.hasScriptVar(npc,xp.VAR_COMBAT_TIMESTAMP);
    }
    private static boolean creditSafe(obj_id npc,boolean defending) throws InterruptedException {
        // The stock XP system can withhold rewards above 65% NPC contribution.
        // Pause before taking another shot once NPCs have done half the damage.
        int tally=utils.getIntScriptVar(npc,xp.VAR_DAMAGE_TALLY), bots=utils.getIntScriptVar(npc,xp.VAR_NPC_DAMAGE);
        // A proven incoming attack may precede the first return shot.
        return bots>=0 && tally>=0 && (tally==0?defending && bots==0:2L*bots<tally);
    }
    private static void supportingFire(obj_id a,obj_id npc,boolean defending,obj_id assisting) throws InterruptedException {
        if (!creditSafe(npc,defending)) {
            put(a,"assistState",2);
            return;
        }
        int result=crewShot(a,npc,assisting);
        put(a,"assistState",result==-2?5:result<0?6:num(a,"cover")==1?9:1);
        if (result>0) put(a,"shots",num(a,"shots")+1);
    }
    // A fresh dispatcher per area cast. A marked attack, a nest, a defensive
    // reaction, or a fight continued for a downed leader never grants splash.
    private obj_id gunner,ally,primary,extra;
    private boolean assistCurrent() throws InterruptedException {
        if (!actor(gunner) || num(gunner,"phase")!=FOLLOWING || num(gunner,"holdFire")!=0 ||
            num(gunner,"orderEnd")!=0 || !eligible(ally,true) || isIdValid(getMountId(ally)) ||
            getState(ally,STATE_COMBAT)==0 || !primary.equals(selected(ally))) return false;
        obj_id g=getGroupObject(ally);
        return isIdValid(g) && g.equals(getGroupObject(gunner)) && sameGroup(gunner,g) &&
            sameRoster(gunner,humans(gunner,ref(gunner,"leader"),true));
    }
    private boolean engaged(obj_id npc) throws InterruptedException {
        return valid(npc) && isMob(npc) && veto(gunner,ally,npc)==null && reach(gunner,ally,npc)==null
            && getState(npc,STATE_COMBAT)!=0 && weaponDamage(ally,npc)>0 && creditSafe(npc,false)
            && needsHeat(gunner,npc);
    }
    private boolean secondTarget(obj_id npc) throws InterruptedException {
        if (!isIdValid(npc) || primary.equals(npc) || !engaged(npc)) return false;
        float gap=getDistance(primary,npc);
        if (!(gap>=0 && gap<=5f) || !(ally.equals(getTarget(npc)) || ally.equals(getHateTarget(npc)))) return false;
        if (newFight(npc)) return true;
        // A second mob's first-hit timestamp expires, too. Keep a bounded sample
        // on the shooter and require the same ally's own damage to increase.
        if (!ally.equals(ref(gunner,"shooter")) || !primary.equals(ref(gunner,"enemy"))) return false;
        int now=getCalendarTime(),damage=weaponDamage(ally,npc);
        if (!npc.equals(ref(gunner,"second"))) {
            if (now<num(gunner,"secondUntil")) return false;
            link(gunner,"second",npc);
            put(gunner,"secondDamage",damage);
            put(gunner,"secondUntil",0);
            return false;
        }
        int old=num(gunner,"secondDamage");
        if (damage!=old) {
            put(gunner,"secondDamage",damage);
            put(gunner,"secondUntil",damage>old?now+4:0);
        }
        return now<num(gunner,"secondUntil");
    }
    public static CrewTravel burnDown(obj_id a,obj_id fighter,obj_id target) throws InterruptedException {
        CrewTravel shot=new CrewTravel();
        shot.gunner=a;
        shot.ally=fighter;
        shot.primary=target;
        if (!shot.assistCurrent() || !shot.engaged(target)) return null;
        obj_id[] nearby=pvpGetTargetsInRange(a,target,5f);
        if (nearby!=null) for (obj_id n:nearby) if (shot.secondTarget(n)) {
            shot.extra=n;
            return shot;
        }
        return null;
    }
    // Intersect the native defender list with the two approved targets. Never
    // hand an unfiltered area list to the hit engine, even if targeting changes.
    @Override public obj_id[] getCombatDefenders(obj_id self,obj_id target,script.combat_engine.weapon_data weapon,
            script.combat_engine.combat_data data,boolean special) throws InterruptedException {
        if (gunner==null || !gunner.equals(self) || !primary.equals(target) || !special ||
            data.attackType!=combat.TARGET_AREA || !BURN_DOWN.equals(data.actionName) || !"no_proc".equals(data.specialLine))
            return null;
        obj_id[] candidates=super.getCombatDefenders(self,target,weapon,data,special);
        if (candidates==null || !assistCurrent() || !engaged(primary) || !secondTarget(extra)) return null;
        boolean first=false,second=false;
        for (obj_id n:candidates) {
            if (primary.equals(n)) first=true;
            if (extra.equals(n)) second=true;
        }
        return first && second?new obj_id[]{primary,extra}:null;
    }
    // Combat support belongs to this bot. It never changes party leadership, the
    // command issuer or the saved membership list. Clear all samples on recovery.
    private static void endCover(obj_id a) throws InterruptedException {
        if (num(a,"cover")==0) return;
        put(a,"cover",0);
        link(a,"support",null);
        link(a,"finish",null);
        for (int i=0;i<num(a,"pcCount");i++) {
            link(a,"focus"+i,null);
            for (int j=0;j<4;j++) link(a,"threat"+i+"_"+j,null);
        }
        clearAssist(a);
        resetMotion(a);
    }
    private static boolean rising(obj_id a,String key,obj_id target,int value,boolean fresh) throws InterruptedException {
        int now=getCalendarTime();
        boolean same=target.equals(ref(a,key)) && now-num(a,key+"At")<=2;
        int last=same?num(a,key+"Value"):0;
        int until=same && value>=last?num(a,key+"Until"):0;
        if (value>last && (same || fresh)) until=now+4;
        link(a,key,target);
        put(a,key+"At",now);
        put(a,key+"Value",value);
        put(a,key+"Until",until);
        return value>0 && now<until;
    }
    private static obj_id threat(obj_id a,obj_id p,String key) throws InterruptedException {
        return threat(a,p,key,p);
    }
    private static obj_id threat(obj_id a,obj_id p,String key,obj_id authority) throws InterruptedException {
        // Only an incoming attack on this survivor. Never scan the surrounding mobs.
        obj_id[] enemies=getHateList(p);
        int seen=0;
        if (enemies!=null) for (int i=0;i<enemies.length && i<32 && seen<4;i++) {
            obj_id n=enemies[i];
            if (!valid(n) || !isMob(n) || isPlayer(n) || getState(n,STATE_COMBAT)==0
                || !p.equals(getHateTarget(n)) || veto(a,authority,n)!=null || !pvpCanAttack(n,p)
                || reach(a,authority,n)!=null || getDistance(a,n)>24) continue;
            float hate=getHate(p,n);
            if (!(hate>0) || !Float.isFinite(hate)) continue;
            // For positive finite floats this encoding preserves order and fractional increases.
            if (rising(a,key+"_"+seen++,n,Float.floatToIntBits(hate),false)) return n;
        }
        return null;
    }
    private static void cover(obj_id a) throws InterruptedException {
        int now=getCalendarTime();
        if (num(a,"cover")==0) {
            put(a,"cover",1);
            // A previously active fight may continue for at most one normal order.
            if (num(a,"holdFire")==0 && num(a,"assistState")==1 && now<num(a,"assistUntil")) {
                link(a,"finish",ref(a,"enemy"));
                put(a,"finishEnd",now+30);
            }
            link(a,"enemy",null);
            put(a,"assistUntil",0);
        }
        obj_id supporter=null,priority=null,attacker=null,victim=null;
        obj_id finish=ref(a,"finish"),ordered=ref(a,"ordered");
        obj_id current=isIdValid(ordered)?ordered:finish;
        if (!isIdValid(ordered) && now>=num(a,"finishEnd")) current=null;
        obj_id continuing=null,anchor=null;
        float near=Float.MAX_VALUE;
        for (int i=0;i<num(a,"pcCount");i++) {
            obj_id p=ref(a,"pc"+i);
            String focus="focus"+i,danger="threat"+i;
            float distance=getDistance(a,p);
            if (down(p) || isIdValid(getMountId(p)) || getState(p,STATE_COMBAT)==0
                || !(distance>=0 && distance<=24) || !canSee(a,p)) {
                link(a,focus,null);
                continue;
            }
            if (distance<near) { anchor=p; near=distance; }
            if (continuing==null && isIdValid(current) && veto(a,p,current)==null && reach(a,p,current)==null)
                continuing=p;
            if (num(a,"holdFire")!=0 || distance>12) continue;
            obj_id n=selected(p);
            if (veto(a,p,n)==null && reach(a,p,n)==null) {
                int dealt=weaponDamage(p,n);
                if (rising(a,focus,n,dealt,newFight(n)) && (priority==null || p.equals(ref(a,"assigned")))) {
                    priority=n;
                    supporter=p;
                }
            } else link(a,focus,null);
            if (priority==null && attacker==null && continuing==null) {
                attacker=threat(a,p,danger);
                if (attacker!=null) victim=p;
            }
        }
        obj_id assisting=continuing!=null?continuing:supporter!=null?supporter:victim!=null?victim:anchor;
        link(a,"support",assisting);
        if (assisting==null) {
            // Wipe, or no nearby survivor currently fighting. Wait for recovery.
            clearAssist(a);
            link(a,"finish",null);
            resetMotion(a);
            put(a,"assistState",10);
            return;
        }
        formation(a,assisting,num(a,"guard")==1?2.5f:4f);
        if (num(a,"off")!=0 || num(a,"heavy")!=1 || !crewPlace(a) || isIdValid(getMountId(a))) return;
        if (continuing!=null && isIdValid(ordered)) {
            orderedFire(a,continuing,ordered,false);
            return;
        }
        if (continuing==null) { link(a,"finish",null); clearAssist(a); }
        if (num(a,"holdFire")!=0) return;
        if (continuing!=null) supportingFire(a,current,false,null);
        else if (priority!=null) supportingFire(a,priority,false,supporter);
        else if (attacker!=null) supportingFire(a,attacker,true,null);
        else put(a,"assistState",10);
    }
    private static boolean travel(obj_id a,obj_id g,obj_id leader,obj_id[] members) throws InterruptedException {
        boolean casualty=down(leader);
        if (!casualty) endCover(a);
        obj_id first=getMountId(leader), current=getMountId(a);
        if (isIdValid(ref(a,"admission")) || !outside(positionOf(a)) || !outside(positionOf(leader))) first=null;
        boolean moving=false;
        if (isIdValid(first)) {
            location park=getLocation(first);
            moving=first.equals(ref(a,"parked")) &&
                dist(first,num(a,"parkX")/10f,num(a,"parkZ")/10f)>1f;
            link(a,"parked",first);
            put(a,"parkX",Math.round(park.x*10));
            put(a,"parkZ",Math.round(park.z*10));
            put(a,"parkTime",getCalendarTime());
        } else if (isIdValid(ref(a,"parked"))) link(a,"parked",null);
        // A lingering flag blocks new rides and recall, never foot formation.
        boolean waiting=getState(a,STATE_COMBAT)!=0;
        for (obj_id member:members) if (getState(member,STATE_COMBAT)!=0) waiting=true;
        put(a,"combatWait",waiting?1:0);
        if (isIdValid(ref(a,"bike")) || isIdValid(ref(a,"convoy"))) {
            if (!casualty && driving(a,current) && outside(current) && !isDisabled(current) &&
                isInvulnerable(current) && isIdValid(first) && first.equals(ref(a,"convoy")) && convoy(a,g,first))
                return true;
            if (!leaveSeat(a)) return true;
            current=null;
        }
        if (isIdValid(current)) {
            clearAssist(a);
            obj_id driver=ref(a,"driver");
            // The vehicles only need to be close when selecting a seat, not while driving.
            if (!casualty && current.equals(ref(a,"vehicle")) && passengerSeat(a,current)>0 && activeRide(current,first)
                && eligible(driver,true) && driver.equals(getRiderId(current)) && driver.equals(getObjectInSlot(current,"rider"))
                && current.equals(getMountId(driver)) && g.equals(getGroupObject(driver))
                && vehicle.mountPermissionCheck(current,a,false)) return true;
        }
        if ((isIdValid(current) || isIdValid(ref(a,"vehicle"))) && !leaveSeat(a)) return true;
        // Independent of fire orders, including Hold Fire and leader incapacitation.
        crewRecovery(a);
        if (casualty) {
            clearWait(a);
            if (backingOff(a)) return true;
            try { cover(a); }
            catch (RuntimeException | LinkageError failure) { trouble(a); }
            return true;
        }
        if (waiting || !isIdValid(first)) clearWait(a);
        else if (getCalendarTime()>=num(a,"nextBoard")) {
            String issue=board(a,g,leader,first,first);
            if (issue==null) { clearAssist(a); return true; }
            for (obj_id p:members) {
                if (num(a,"off")!=0) return false;
                obj_id v=getMountId(p);
                if (!down(p) && isIdValid(v) && !first.equals(v) && p.equals(getRiderId(v)) && board(a,g,leader,v,first)==null) {
                    clearAssist(a);
                    return true;
                }
            }
            if (callBike(a,g,first,issue,moving)) {
                speak(a,g,true,"No seat. I'll follow on my Swoop.");
                return true;
            }
            blocked(a,leader,issue);
        }
        if (num(a,"off")!=0 || isIdValid(getMountId(a))) return false;
        // Vehicle travel and explicit orders still belong to the leader. A downed
        // or mounted assignment pauses until that teammate can fight on foot again.
        obj_id assigned=ref(a,"assigned");
        obj_id escort=!isIdValid(first) && isIdValid(assigned) && eligible(assigned,true)
            && !isIdValid(getMountId(assigned)) && num(a,"orderEnd")==0 ? assigned : leader;
        formation(a,positionOf(escort),isIdValid(first)?2.0f:num(a,"guard")==1?2.5f:4.0f);
        if (num(a,"off")==0 && (waiting || num(a,"orderEnd")!=0 || isIdValid(ref(a,"enemy")))) {
            if (backingOff(a)) return true;
            try { assist(a,escort,members); }
            catch (RuntimeException | LinkageError failure) {
                // A bad engine binding must fail closed without dissolving the party.
                trouble(a);
            }
        }
        return true;
    }
    private static boolean backingOff(obj_id a) throws InterruptedException {
        if (getCalendarTime()>=num(a,"retryShot")) return false;
        put(a,"assistState",4);
        return true;
    }
    private static float distToLeader(obj_id a,obj_id leader) throws InterruptedException {
        location p=getLocation(positionOf(leader));
        return dist(a,p.x,p.z);
    }
    private static location beside(obj_id leader,float radius) throws InterruptedException {
        location p=getLocation(leader);
        for (int i=0;i<8;i++) {
            double theta=i*Math.PI/4;
            float x=p.x+radius*(float)Math.sin(theta),z=p.z-radius*(float)Math.cos(theta);
            float y=getHeightAtLocation(x,z);
            if (!Float.isFinite(y) || Math.abs(y-p.y)>5) continue;
            location dest=new location(x,y,z,p.area);
            if (isValidLocation(dest) && !isBelowWater(dest) && canSee(leader,dest)) return dest;
        }
        return null;
    }
    private static void formation(obj_id a,obj_id leader,float radius) throws InterruptedException {
        if (walkInside(a,leader,radius)) return;
        location p=getLocation(leader),here=getLocation(a);
        float d=dist(a,p.x,p.z);
        // Route to the edge of the formation. A path to the player can finish between ticks.
        if (Math.abs(d-radius)<=0.6f) { resetMotion(a); return; }
        location target=null;
        if (d>0.5f) {
            float x=p.x+(here.x-p.x)*radius/d,z=p.z+(here.z-p.z)*radius/d;
            float y=getHeightAtLocation(x,z);
            if (Float.isFinite(y)) {
                location candidate=new location(x,y,z,p.area);
                if (isValidLocation(candidate) && !isBelowWater(candidate) && canSee(leader,candidate)) target=candidate;
            }
        }
        if (target==null) target=beside(leader,radius);
        if (target==null) resetMotion(a);
        else approach(a,target.x,target.z,0.4f,true);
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
