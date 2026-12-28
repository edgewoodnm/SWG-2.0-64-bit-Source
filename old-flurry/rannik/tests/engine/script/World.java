package script;

import java.lang.reflect.Method;
import java.util.*;

/** Single-threaded fake engine. Movement uses straight paths unless the test pins an entity. */
public final class World {
    public static final String SWOOP="object/mobile/vehicle/speederbike_swoop.iff";
    public static int bonusLimit;
    public static String refuseSlot;
    public static boolean refuseSet;
    public static final Map<obj_id,Entity> entities = new LinkedHashMap<>();
    public static final Map<obj_id,Page> pages = new LinkedHashMap<>();
    public static final List<Shot> shots = new ArrayList<>();
    // Real-engine dispatch attempts that succeeded, separate from range visuals.
    public static final List<String> attacks = new ArrayList<>();
    public static final int RANGE_X=1000, RANGE_Z=2000;
    public static final String RANGE_MARKER="object/static/fixture/range_marker.iff";
    public static final PriorityQueue<Event> events = new PriorityQueue<>(
        Comparator.comparingDouble((Event event) -> event.time).thenComparingLong(event -> event.order));
    public static final Map<String,String> config = new HashMap<>();
    public static String scene;
    public static int removedBags;
    public static float height;
    public static double now;
    // Queue acceptance, delivery and the roster transition are independent.
    public static boolean rejectInvite,rejectJoin,rejectLeave,rejectMount,rejectBike;
    public static boolean dropInvite,dropJoin,dropLeave,dropCallbacks;
    public static int invites,joins,leaves,mounts,dismounts,partyLimit;
    public static float inviteDelay,joinDelay,leaveDelay;
    private static int nextPage;
    private static long nextId, sequence;
    public static obj_id nameMatch;
    public static boolean noLanding;
    public static final java.util.List<String> speech=new java.util.ArrayList<>();
    static { reset(); }

    public static final class Entity {
        public obj_id id,group,leader,target,intended,weapon,container,facing,master;
        public obj_id driver,mount,control;
        public obj_id pendingInviter;
        private boolean accepting;
        private obj_id invitedGroup;
        private boolean formedForSolo;
        public boolean riderSlots;
        // The engine tracks provenance independently of script variables supplied by the NPC.
        boolean privateBike;
        public boolean mountable,initialized;
        public float waterModPercent,hibernationDelay;
        public obj_id followTarget;
        float followNear,followFar;
        boolean closing;
        public int passengerSeats=1;
        public boolean room,disabled,combat,restricted,jetpack;
        public int faction;
        public final Set<String> buffs=new HashSet<>(), skills=new HashSet<>();
        public final Map<String,Integer> bonuses=new HashMap<>(), wornMods=new HashMap<>();
        public String staticName;
        public int staticVersion,sockets,setActivations,consumed;
        public int health,maxHealth,action,maxAction,posture;
        public boolean stunned,frozen;
        public float actionRate;
        public String name="",template,slot="";
        public float walkSpeed,runSpeed;
        public int level=1,element,elementValue;
        public boolean alive=true,connected=true,inWorld=true,visible=true,mob=true,authoritative=true;
        public boolean stuck,invulnerable,persisted,player,incapacitated,attackable,sawAttack,running;
        public location pos,destination;
        public final Map<String,obj_id> cells=new LinkedHashMap<>();
        public int roomIndex, relocations;
        public obj_id instanceController;
        private float instanceRadius;
        public boolean permissionsPublic=true;
        public final Set<obj_id> allowed=new HashSet<>(), banned=new HashSet<>();
        public final List<location> routes=new ArrayList<>();
        public final List<Integer> crossings=new ArrayList<>();
        public final Set<String> scripts = new LinkedHashSet<>();
        public final Map<String,Object> vars = new HashMap<>(), objVars = new HashMap<>(), bindings = new LinkedHashMap<>();
        public final List<String> messages = new ArrayList<>();
    }
    public static final class Event {
        public obj_id receiver;
        public String method;
        public dictionary params;
        public double time;
        private Runnable operation;
        private long order;
    }
    public static final class Page {
        public int id;
        public obj_id owner,player;
        public String prompt,title,callback;
        public String[] options;
    }
    public static final class Shot {
        public obj_id client,source,target;
        public String template,sourceHardpoint,targetHardpoint;
        public float speed,expiration;
        public boolean trail;
        public int r,g,b,a;
        public double time;
    }

    public static void reset() {
        attacks.clear(); combat_engine.unsafe=false;
        nameMatch=null; noLanding=false; speech.clear();
        bonusLimit=100;
        refuseSlot=null;
        refuseSet=false;
        entities.clear(); pages.clear(); events.clear(); shots.clear(); config.clear();
        config.put("GameServer.enableRannikTrial","true");
        config.put("GameServer.rannikRangeX",Integer.toString(RANGE_X));
        config.put("GameServer.rannikRangeZ",Integer.toString(RANGE_Z));
        config.put("GameServer.rannikRangeMarker",RANGE_MARKER);
        config.put("GameServer.maxObjectSkillModBonus","100");
        config.put("GameServer.maxSocketSkillModBonus","35");
        scene="tatooine"; height=5; now=1000; nextId=100_000; nextPage=1; sequence=0; removedBags=0;
        rejectInvite=rejectJoin=rejectLeave=rejectMount=rejectBike=false;
        dropInvite=dropJoin=dropLeave=dropCallbacks=false;
        invites=joins=leaves=mounts=dismounts=0;
        partyLimit=8; inviteDelay=leaveDelay=0.2f; joinDelay=2f;
    }
    public static Entity get(obj_id id) { return entities.get(id); }

    // Each synthetic copy has a circular map footprint. New actors inherit
    // the same spatial controller and buildout name as the humans there.
    public static void bindInstance(obj_id controller,String area,float radius) {
        Entity copy=get(controller);
        copy.vars.put("buildoutArea",area);
        copy.instanceController=controller;
        copy.instanceRadius=radius;
    }
    private static void bindSpawn(Entity actor) {
        location pos=actor.pos;
        if (get(pos.cell)!=null) {
            Entity building=get(get(pos.cell).container);
            if (building==null) return;
            pos=building.pos;
        }
        for (Entity area:entities.values()) {
            if (area.instanceRadius<=0 || !area.pos.area.equals(pos.area) ||
                Math.hypot(area.pos.x-pos.x,area.pos.z-pos.z)>area.instanceRadius) continue;
            if (actor.instanceController!=null) throw new AssertionError("overlapping synthetic instance areas");
            actor.instanceController=area.id;
            actor.vars.put("buildoutArea",area.vars.get("buildoutArea"));
        }
    }
    private static Entity add(long id,String template,location pos) {
        Entity e = new Entity();
        e.id=obj_id.getObjId(id); e.template=template; e.pos=new location(pos);
        bindSpawn(e);
        if (entities.putIfAbsent(e.id,e) != null) throw new IllegalArgumentException("duplicate id "+id);
        return e;
    }
    public static obj_id player(long id,float x,float z) {
        Entity e=add(id,"object/creature/player/human_male.iff",new location(x,height,z));
        e.player=true; e.persisted=true; e.riderSlots=true;
        return e.id;
    }
    public static obj_id spawn(String template,float x,float z) {
        return spawn(template,new location(x,height,z));
    }
    static obj_id spawn(String template,location pos) {
        while (entities.containsKey(obj_id.getObjId(nextId))) ++nextId;
        Entity e=add(nextId++,template,pos);
        e.mob=!template.startsWith("object/") || template.startsWith("object/creature/") || template.startsWith("object/mobile/");
        // A player-style arrangement is a precondition of the crew template only.
        e.riderSlots=template.equals("object/creature/npc/base/of_rannik.iff");
        if (SWOOP.equals(template)) {
            e.passengerSeats=0;
            e.scripts.add("systems.vehicle_system.vehicle_base");
            e.scripts.add("systems.vehicle_system.vehicle_ping");
            e.scripts.add("systems.combat.credit_for_kills");
        } else if (template.startsWith("object/mobile/") || template.equals("object/creature/npc/base/human_base_male.iff")
            || template.equals("object/creature/npc/base/of_rannik.iff")) {
            e.scripts.add("systems.combat.credit_for_kills");
            base_class.createObject("object/tangible/inventory/creature_inventory.iff",e.id,"inventory");
            base_class.createObject("object/tangible/mission_bag/mission_bag.iff",e.id,"mission_bag");
        }
        return e.id;
    }
    static obj_id create(String template,location pos) {
        obj_id id=spawn(template,pos);
        get(id).privateBike=SWOOP.equals(template);
        return id;
    }
    public static boolean privateBike(obj_id id) {
        Entity e=get(id);
        return e!=null && e.privateBike && SWOOP.equals(e.template) && !e.player && !e.persisted
            && e.authoritative && e.master==null && e.group==null && (e.control==null || e.control==id);
    }
    public static obj_id group(obj_id leader,obj_id...members) {
        obj_id id=spawn("object/group.iff",0,0);
        get(id).inWorld=false; get(id).leader=leader;
        get(leader).group=id;
        for (obj_id member:members) get(member).group=id;
        return id;
    }
    private static boolean defer(obj_id receiver,String label,float delay,Runnable operation) {
        if (get(receiver)==null || delay<0 || !Float.isFinite(delay)) return false;
        Event event=new Event();
        event.receiver=receiver; event.method=label; event.operation=operation;
        event.time=now+delay; event.order=sequence++;
        return events.add(event);
    }
    private static boolean canInvite(obj_id leader,obj_id group) {
        Entity human=get(leader);
        return human!=null && human.player && human.connected && human.authoritative &&
            human.alive && !human.incapacitated && !human.combat && human.group==group &&
            (group==null ? partyLimit>=2 : get(group)!=null && get(group).leader==leader &&
                base_class.getGroupSize(group)<partyLimit);
    }
    private static boolean canJoin(obj_id bot) {
        Entity e=get(bot);
        return e!=null && e.authoritative && e.mob && !e.player && e.alive &&
            !e.incapacitated && !e.combat && e.group==null && !e.accepting;
    }
    private static void groupCallback(obj_id bot,String method,obj_id party) {
        if (dropCallbacks || get(bot)==null) return;
        for (Object receiver:new ArrayList<>(get(bot).bindings.values())) {
            try {
                Method callback=receiver.getClass().getMethod(method,obj_id.class,obj_id.class);
                callback.invoke(receiver,bot,party);
            } catch (NoSuchMethodException ignored) {
                // A polling-only script does not subscribe to roster callbacks.
            } catch (ReflectiveOperationException ex) {throw new AssertionError(method,ex);}
        }
    }
    public static boolean invite(obj_id leader,obj_id bot) {
        invites++;
        if (rejectInvite || get(leader)==null || get(bot)==null || get(bot).player) return false;
        obj_id party=get(leader).group;
        return dropInvite || defer(bot,"C++InviteToGroupReq",inviteDelay,()->{
            if (canInvite(leader,party) && canJoin(bot) && get(bot).pendingInviter==null) {
                get(bot).pendingInviter=leader;
                get(bot).invitedGroup=party;
                if (!dropCallbacks && get(bot).template.equals("object/creature/npc/base/of_rannik.iff")) {
                    dictionary signal=new dictionary();
                    signal.put("leader",leader);
                    signal.put("party",party);
                    schedule(bot,"ofCrewInvited",signal,0);
                }
            }
        });
    }
    static boolean join(obj_id bot,obj_id expected) {
        joins++;
        if (rejectJoin || get(bot)==null || get(bot).player) return false;
        if (!canJoin(bot) || expected==null || get(bot).pendingInviter!=expected) return true;
        obj_id leader=get(bot).pendingInviter, party=get(bot).invitedGroup;
        get(bot).pendingInviter=get(bot).invitedGroup=null;
        get(bot).accepting=true;
        return dropJoin || defer(bot,"C++GroupJoinInviterInfoReq",joinDelay,()->{
            if (get(bot)==null) return;
            get(bot).accepting=false;
            if (!canInvite(leader,party) || !canJoin(bot)) return;
            if (party==null) {
                obj_id created=group(leader,bot);
                get(created).formedForSolo=true;
            } else get(bot).group=party;
            groupCallback(bot,"OnAddedToGroup",get(bot).group);
        });
    }
    static boolean leave(obj_id bot,obj_id party) {
        leaves++;
        if (rejectLeave || get(bot)==null || get(bot).player || get(party)==null ||
            get(bot).group!=party || get(party).leader==bot) return false;
        return dropLeave || defer(bot,"GroupLeave",leaveDelay,()->{
            if (get(bot)==null || get(party)==null || get(bot).group!=party || get(party).leader==bot) return;
            get(bot).group=null;
            obj_id leader=get(party).leader;
            if (get(party).formedForSolo && base_class.getGroupSize(party)==1 &&
                get(leader)!=null && get(leader).group==party) {
                get(leader).group=null;
                entities.remove(party);
            }
            groupCallback(bot,"OnRemovedFromGroup",party);
        });
    }
    public static obj_id vehicle(obj_id driver,float x,float z) {
        if (!base_class.isPlayer(driver) || get(driver).mount!=null) throw new AssertionError("driver unavailable");
        obj_id v=spawn("object/mobile/vehicle/landspeeder_lava_skiff.iff",x,z);
        Entity ride=get(v);
        // Player control devices create a vehicle with this marker, not an ai.pet script.
        ride.objVars.put("vehicularTestBed",1);
        ride.objVars.put("ai.pet.trainedMount",1);
        ride.scripts.add("systems.vehicle_system.vehicle_base");
        ride.room=true; ride.driver=ride.master=driver;
        ride.control=spawn("object/intangible/vehicle/landspeeder_lava_skiff_pcd.iff",x,z);
        get(ride.control).inWorld=false;
        get(ride.control).objVars.put("ai.pet.trainedMount",1);
        get(driver).mount=v;
        return v;
    }
    static void unseat(Entity passenger) {
        Entity ride=get(passenger.mount);
        if (ride!=null) {
            passenger.pos=new location(ride.pos);
            if (ride.driver==passenger.id) ride.driver=null;
        }
        passenger.mount=passenger.container=null;
        passenger.slot=""; passenger.destination=null; passenger.followTarget=null;
    }
    // Environment event. Production scripts are never allowed to drive this through dismountCreature.
    public static void driverExit(obj_id mount) {
        Entity v=get(mount);
        if (v==null) return;
        for (Entity e:entities.values()) if (e.mount==mount) unseat(e);
        v.driver=null;
    }
    public static void move(obj_id id,float x,float z) {
        Entity e=get(id);
        e.pos.x=x; e.pos.z=z; e.destination=null;
    }
    public static void bind(obj_id id,Object instance) {
        String name=instance.getClass().getName();
        if (name.startsWith("script.")) name=name.substring(7);
        get(id).scripts.add(name);
        get(id).bindings.put(name,instance);
    }
    static int attach(obj_id id,String name) {
        Entity e=get(id);
        if (e==null) return 0;
        if (!e.scripts.add(name)) return 1;
        try {
            Object script=Class.forName("script."+name).getConstructor().newInstance();
            e.bindings.put(name,script);
            return invoke(script,"OnAttach",id,null);
        } catch (ClassNotFoundException ignored) {
            // Engine-provided scripts outside the prototype have no simulated behavior.
            return 1;
        } catch (ReflectiveOperationException ex) { throw new AssertionError(name,ex); }
    }
    static boolean detach(obj_id id,String name) {
        Entity e=get(id);
        if (e==null || !e.scripts.remove(name)) return false;
        Object script=e.bindings.remove(name);
        if (script!=null) invoke(script,"OnDetach",id,null);
        return true;
    }
    private static int invoke(Object script,String method,obj_id id,dictionary params) {
        try {
            Class<?>[] signature = params==null ? new Class<?>[]{obj_id.class} :
                new Class<?>[]{obj_id.class,dictionary.class};
            Method callback=script.getClass().getMethod(method,signature);
            Object result=params==null ? callback.invoke(script,id) : callback.invoke(script,id,params);
            return result instanceof Integer ? (int)result : 1;
        } catch (NoSuchMethodException ignored) { return 1; }
        catch (ReflectiveOperationException ex) { throw new AssertionError(method+" on "+id,ex); }
    }
    private static void deliver(obj_id id,String method,dictionary params) {
        Entity e=get(id);
        if (e==null) return;
        for (Object receiver:new ArrayList<>(e.bindings.values()))
            if (invoke(receiver,method,id,params)==0) break;
    }
    static boolean schedule(obj_id receiver,String method,dictionary params,float delay) {
        if (get(receiver)==null) return false;
        Event event=new Event();
        event.receiver=receiver; event.method=method;
        event.params=params==null ? new dictionary() : new dictionary(params);
        event.time=now+Math.max(0,delay); event.order=sequence++;
        return events.add(event);
    }
    // Continuous follow is an approximation. Dev moved the pair together only with both awake.
    private static void drive(Entity actor,double seconds) {
        Entity bike=get(actor.mount),anchor=get(actor.followTarget);
        if (!privateBike(actor.mount) || bike.driver!=actor.id || actor.container!=actor.mount
            || anchor==null || !anchor.inWorld || !anchor.alive || !actor.inWorld || !bike.inWorld
            || actor.stuck || bike.stuck || !actor.alive || !bike.alive || bike.disabled
            || actor.hibernationDelay<=0 || bike.hibernationDelay<=0 || seconds<=0) return;
        float distance=base_class.getDistance(actor.pos,anchor.pos);
        if (distance<=actor.followNear) {actor.closing=false; return;}
        if (distance>actor.followFar) actor.closing=true;
        if (!actor.closing) return;
        double step=Math.min(distance-actor.followNear,seconds*bike.runSpeed);
        if (step<=0) return;
        actor.pos.x+=(anchor.pos.x-actor.pos.x)*step/distance;
        actor.pos.y+=(anchor.pos.y-actor.pos.y)*step/distance;
        actor.pos.z+=(anchor.pos.z-actor.pos.z)*step/distance;
        bike.pos=new location(actor.pos);
        if (step>=distance-actor.followNear) actor.closing=false;
    }
    // Identity-rotated fixtures model adjacent portals. Crossing a portal
    // consumes normal movement time and can be blocked independently by the fixture.
    private static boolean cross(Entity e,location from,location to) {
        Entity old=get(from.cell),next=get(to.cell);
        if (old==null && next==null) return false;
        Entity b=get((old==null?next:old).container);
        if (b==null || b.cells.isEmpty() || (next!=null && next.container!=b.id) ||
                Math.abs((old==null?0:old.roomIndex)-(next==null?0:next.roomIndex))!=1) return false;
        if (next!=null && (!base_class.permissionsIsAllowed(b.id,e.id)
                || !base_class.permissionsIsAllowed(next.id,e.id))) return false;
        int sign=old==null?-1:next==null?1:0;
        from.x+=sign*b.pos.x;
        from.y+=sign*b.pos.y;
        from.z+=sign*b.pos.z;
        from.cell=to.cell;
        e.crossings.add(next==null?0:next.roomIndex);
        return true;
    }
    private static void travel(double time) {
        for (Entity e:entities.values()) {
            location from=e.pos,to=e.destination;
            // Neither pathTo(rider) nor pathTo(occupied Swoop) moves the pair.
            if (to==null || e.stuck || !e.alive || !e.inWorld || e.mount!=null || (e.privateBike && e.driver!=null)) continue;
            float distance=base_class.getDistance(from,to);
            if (distance<0 && cross(e,from,to)) distance=base_class.getDistance(from,to);
            if (distance<0) continue;
            double step=(time-now)*(e.running ? e.runSpeed : e.walkSpeed);
            if (distance <= step) { e.pos=to; e.destination=null; }
            else {
                from.x+=(to.x-from.x)*step/distance;
                from.y+=(to.y-from.y)*step/distance;
                from.z+=(to.z-from.z)*step/distance;
            }
        }
        for (Entity e:entities.values()) if (!e.player && e.mount!=null && get(e.mount)!=null) {
            // Calling setLocation on an occupied private bike moves only the bike on Dev.
            if (!get(e.mount).privateBike) e.pos=new location(get(e.mount).pos);
            else if (e.followTarget!=null) drive(e,time-now);
        }
        now=time;
    }
    public static void advance(float seconds) {
        if (!Float.isFinite(seconds) || seconds<0) throw new IllegalArgumentException("time");
        double end=now+seconds;
        int budget=100000;
        while (!events.isEmpty() && events.peek().time<=end) {
            if (--budget==0) throw new AssertionError("runaway timer");
            Event event=events.remove();
            travel(Math.max(now,event.time));
            if (event.operation!=null) event.operation.run();
            else deliver(event.receiver,event.method,event.params);
        }
        travel(end);
    }

    public static int open(obj_id owner,obj_id player,String prompt,String title,String[] options,String callback) {
        Page page=new Page();
        page.owner=owner; page.player=player; page.prompt=prompt; page.title=title;
        page.options=options.clone(); page.callback=callback; page.id=nextPage++;
        pages.put(player,page);
        return page.id;
    }
    public static void reply(obj_id player,int row,boolean ok) {
        Page page=pages.remove(player);
        if (page==null) throw new AssertionError("no dialog for "+player);
        dictionary params=new dictionary();
        params.put("player",player);
        params.put("pageId",page.id);
        params.put("buttonPressed",ok ? "Ok" : "Cancel");
        params.put("List.lstList.SelectedRow",Integer.toString(row));
        deliver(page.owner,page.callback,params);
    }
}
