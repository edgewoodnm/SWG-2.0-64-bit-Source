package script.old_flurry;

import script.base_script;
import script.dictionary;
import script.location;
import script.obj_id;
import script.menu_info;
import script.menu_info_types;
import script.library.sui;
import script.library.utils;
import script.library.instance;
import script.library.armor;
import script.library.buff;
import script.library.hue;
import script.library.factions;
import script.library.combat;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashSet;
import java.util.Map;
import java.util.Set;

/**
 * Transient practice range and opt-in crew trials. Only the separate crew
 * template may request native party membership or occupy a passenger seat.
 */
public final class qa_commando extends base_script {
    public static final String SCRIPT = "old_flurry.qa_commando";
    private static final String P = "of.range.v1.";
    private static final String ACTOR = "object/creature/npc/base/human_base_male.iff";
    // Mounted actors can be absent from spatial queries. The actor owns its
    // reservation. Temporary mirrors can deny duplicate invites during a handoff,
    // but are never sufficient to authorize a command or accept an invite.
    private static final Map<String,Set<obj_id>> crews=new HashMap<>();
    private static final Map<obj_id,obj_id[]> claims=new HashMap<>();
    private static final Map<obj_id,Integer> crewTicks=new HashMap<>();
    private static final Set<String> armed=new HashSet<>();
    private static final Map<String,String> crewEnd=new HashMap<>();
    private static synchronized Set<obj_id> localCrews() throws InterruptedException {
        String scene=getCurrentSceneName();
        Set<obj_id> local=crews.get(scene);
        if (local==null) {
            local=new LinkedHashSet<>();
            crews.put(scene,local);
        }
        // An existing but temporarily non-authoritative actor still has its reservation.
        for (Iterator<obj_id> it=local.iterator();it.hasNext();) {
            obj_id a=it.next();
            if (!isIdValid(a) || !exists(a)) {
                it.remove();
                claims.remove(a);
                crewTicks.remove(a);
            }
        }
        return local;
    }
    private static synchronized boolean registered(obj_id a) throws InterruptedException {
        String scene=getCurrentSceneName();
        Set<obj_id> local=crews.get(scene);
        return armed.contains(scene) && local!=null && local.contains(a);
    }
    public static synchronized void reservationChanged(obj_id a) throws InterruptedException {
        obj_id leader=ref(a,"leader");
        if (!isIdValid(leader)) claims.remove(a);
        else claims.put(a,new obj_id[]{leader,ref(a,"group")});
    }
    // Last local crew event only. Never retain player names, IDs or coordinates.
    private static synchronized void endReason(obj_id a,String reason) throws InterruptedException {
        if (CrewTravel.actor(a) && num(a,"reason")==0) {
            put(a,"reason",1);
            crewEnd.put(getCurrentSceneName(),reason+" | phase "+num(a,"phase")+" | HP "+getHealth(a)+" | combat "+getState(a,STATE_COMBAT));
        }
    }
    private static final String DUMMY = "object/mobile/tcg_target_dummy.iff";
    private static final String SHIRT = "object/tangible/wearables/shirt/shirt_s03.iff";
    private static final String SUIT = "object/tangible/wearables/armor/mandalorian/armor_mandalorian_";
    private static final String[] PIECES = {"chest_plate","leggings","bicep_l","bicep_r","bracer_l","bracer_r","gloves","shoes","belt","helmet"};
    private static final String[] SLOTS = {"chest2","pants1","bicep_l","bicep_r","bracer_upper_l","bracer_upper_r","gloves","shoes","utility_belt","hat"};
    private static final String[] BUILDER = {"buildabuff_inspiration","me_buff_health_2","me_buff_action_3","me_buff_strength_3",
        "me_buff_agility_3","me_buff_precision_3","me_buff_melee_gb_1","me_buff_ranged_gb_1","of_buff_def_9","frogBuff",
        "of_focus_fire_6","of_tactical_drop_6","banner_buff_commando","banner_buff_smuggler","banner_buff_medic",
        "banner_buff_officer","banner_buff_spy","banner_buff_bounty_hunter","banner_buff_force_sensitive"};
    private static final String[] INSPIRATION = {"kinetic","energy","action_cost_reduction","dodge","strength","constitution","stamina","precision",
        "agility","luck","critical_hit","healing","healer","reactive_go_with_the_flow","flush_with_success","reactive_second_chance"};
    private static final String CREDIT = "systems.combat.credit_for_kills";
    private static final String BAG = "object/tangible/inventory/creature_inventory.iff";
    private static final String MISSIONS = "object/tangible/mission_bag/mission_bag.iff";
    private static final String WORLD = "tatooine";
    // Explicit outdoor worlds only. A new process or a staff stop requires standby.
    private static final Set<String> GROUND=Set.of("dungeon1","adventure1",
        "corellia","dantooine","dathomir","endor","hoth",
        "kashyyyk_main","lok","mustafar","naboo","rori","talus","tatooine","yavin4");
    private static boolean groundScene(String name) {
        return name!=null && GROUND.contains(name);
    }
    public static boolean rangeScene() throws InterruptedException {
        return WORLD.equals(getCurrentSceneName());
    }
    private static final String CALLSIGN = "Rannik";
    private static final String NAME = Skynet.label(CALLSIGN);
    private static final int LIFETIME = 1800;
    private static final int SOLO=0, FOLLOW=1, HOLD=2, ASSIST=3, PASSIVE=4, FOCUS_A=5, FOCUS_B=6;
    private static final String[] MODES = {"Patrol", "Follow", "Hold", "Follow + Assist", "Passive", "Focus A", "Focus B"};
    private static final String[] COMMANDS = {
        "Request escort (follow + assist)", "Follow only", "Hold position", "Follow + assist my practice target",
        "Passive follow", "Focus target A", "Focus target B", "Dismiss", "Auto element",
        "Heat", "Cold", "Acid", "Electrical", "Status"
    };
    private static final String[] ELEMENTS = {"Auto","Heat","Cold","Acid","Electrical"};
    private static final int[] TYPES = {0,DAMAGE_ELEMENTAL_HEAT,DAMAGE_ELEMENTAL_COLD,
        DAMAGE_ELEMENTAL_ACID,DAMAGE_ELEMENTAL_ELECTRICAL};
    private static final String[] MOVES = {"Ready","Single shot","Critical beam","Fragmentation grenade","Recover","It Burns!","Burn Down!","Heal 4","Riddle Armor"};
    // Ordered builds. The offline packer checks every rank against both source tables.
    // These are local decisions on the practice actor, never skills granted to an account.
    private static final String HEAVY_PLAN = "enhanced_precision:2 enhanced_constitution:2 position_secured:1 imp_position_secured:3 focus_beam:1 burst_fire:2 tibanna_gas:4 on_target:4 lethal_beam:1 base_of_operations:1 enhanced_fuel_cans:4 powered_armor:4 pinpoint_shielding:4 deflective_armor:4 stand_fast:1 riddle_armor:1 imp_riddle_armor:1 stim_armor:1 imp_stand_fast:3 diagnostic_armor:1";
    private static final String GRENADE_PLAN = "enhanced_constitution:2 enhanced_stamina:2 blast_radius:4 strong_arm:4 packed_explosives:4 short_fuse:1";
    private static final String[] ABILITIES = {"co_hw_dm_6","co_hw_dm_crit_6","co_dm_8","co_del_ae_dm_3","co_hw_dot","co_ae_hw_dot","co_sh_3","co_riddle_armor"};
    private static final int[] COOLDOWNS = {3,12,3,15,2,2,12,13};
    private static final int[] COSTS = {2060,2574,2223,2440,85,180,1150,200};
    private static final int BREAK_VALUE=600, BREAK_LIMIT=5, BREAK_DURATION=18;

    public static int num(obj_id a,String k) throws InterruptedException {
        return utils.hasScriptVar(a,P+k) ? utils.getIntScriptVar(a,P+k) : 0;
    }
    public static void put(obj_id a,String k,int n) throws InterruptedException {
        utils.setScriptVar(a,P+k,n);
    }
    public static obj_id ref(obj_id a,String k) throws InterruptedException {
        return utils.hasScriptVar(a,P+k) ? utils.getObjIdScriptVar(a,P+k) : null;
    }
    public static void link(obj_id a,String k,obj_id value) throws InterruptedException {
        if (isIdValid(value)) utils.setScriptVar(a,P+k,value);
        else if (utils.hasScriptVar(a,P+k)) utils.removeScriptVar(a,P+k);
    }
    public static boolean valid(obj_id o) throws InterruptedException {
        return isIdValid(o) && exists(o) && o.isAuthoritative();
    }
    private static boolean marked(obj_id o,String template) throws InterruptedException {
        return valid(o) && !isPlayer(o) && num(o,"created")==1 &&
            (template.equals(getTemplateName(o)) || (ACTOR.equals(template) && CrewTravel.actor(o)));
    }
    private static boolean owned(obj_id actor,obj_id target) throws InterruptedException {
        return marked(target,DUMMY) && Skynet.independentNpc(target) && actor.equals(ref(target,"source"));
    }
    public static boolean outside(obj_id o) throws InterruptedException {
        if (!valid(o) || !isInWorld(o)) return false;
        location p=getLocation(o);
        return p!=null && groundScene(p.area) &&
            p.area.equals(getCurrentSceneName()) && !isIdValid(p.cell) &&
            Float.isFinite(p.x) && Float.isFinite(p.y) && Float.isFinite(p.z);
    }
    public static float dist(obj_id a,float x,float z) throws InterruptedException {
        location p=getLocation(a);
        return (float)Math.hypot(p.x-x,p.z-z);
    }
    private static location ground(float x,float z) throws InterruptedException {
        return new location(x,getHeightAtLocation(x,z),z,getCurrentSceneName());
    }
    private static boolean enabled() throws InterruptedException {
        return groundScene(getCurrentSceneName()) &&
            "true".equalsIgnoreCase(getConfigSetting("GameServer","enableRannikTrial"));
    }
    // Optional staff practice range. Ordinary player dispatch has no fixed spawn point.
    // A missing or malformed range configuration never supplies fallback coordinates.
    private static float coordinate(String key) throws InterruptedException {
        String value=getConfigSetting("GameServer",key);
        if (value==null) return Float.NaN;
        try {
            int n=Integer.parseInt(value.trim());
            return n>=-8100 && n<=8100?n:Float.NaN;
        } catch (NumberFormatException invalid) {return Float.NaN;}
    }
    private static float homeX() throws InterruptedException {return coordinate("rannikRangeX");}
    private static float homeZ() throws InterruptedException {return coordinate("rannikRangeZ");}
    private static boolean rangeConfigured() throws InterruptedException {
        return rangeScene() && Float.isFinite(homeX()) && Float.isFinite(homeZ());
    }
    public static boolean atRange(obj_id o,float radius) throws InterruptedException {
        return rangeConfigured() && outside(o) && dist(o,homeX(),homeZ())<=radius;
    }
    private static boolean devSite() throws InterruptedException {
        if (!rangeConfigured() || !enabled()) return false;
        String marker=getConfigSetting("GameServer","rannikRangeMarker");
        if (marker==null || !marker.startsWith("object/static/") || !marker.endsWith(".iff")) return false;
        float x=homeX(), z=homeZ();
        location origin=ground(x,z);
        if (!Float.isFinite(origin.y) || !isValidLocation(origin) || isBelowWater(origin)) return false;
        obj_id[] near=getObjectsInRange(new location(x-16,origin.y,z+9,WORLD),5);
        int found=0;
        if (near!=null) for (obj_id id:near) {
            if (valid(id) && marker.equals(getTemplateName(id)) && dist(id,x-16,z+9)<0.25f &&
                    Math.abs(getLocation(id).y-origin.y)<0.25f) found++;
        }
        if (found!=1) return false;
        for(int dx=-16;dx<=0;dx++) for(int dz=0;dz<=2;dz++) {
            if (!(Math.abs(getHeightAtLocation(x+dx,z+dz)-origin.y)<0.25)) return false;
        }
        return true;
    }
    // Only called synchronously on a new raw NPC before activating its script.
    // Never clear a player container or enumerate and delete its items.
    private static boolean stripEmptyDefault(obj_id a,String slot,String template) throws InterruptedException {
        obj_id bag=getObjectInSlot(a,slot);
        if (!isIdValid(bag)) return true;
        if (!valid(bag) || isPlayer(bag) || isObjectPersisted(bag) || !template.equals(getTemplateName(bag))
            || !a.equals(getContainedBy(bag))) return false;
        if (getNumItemsIn(bag)!=0) return false;
        return destroyObject(bag) && !isIdValid(getObjectInSlot(a,slot));
    }
    private static boolean isolated(obj_id a) throws InterruptedException {
        return (!isIdValid(getGroupObject(a)) || CrewTravel.expectGroup(a)) && !isIdValid(getObjectInSlot(a,"inventory"))
            && !isIdValid(getObjectInSlot(a,"mission_bag")) && hasObjVar(a,"denyLoot") && getIntObjVar(a,"denyLoot")==1;
    }
    private static boolean protect(obj_id o) throws InterruptedException {
        if (!(marked(o,ACTOR) || marked(o,DUMMY)) || isObjectPersisted(o) ||
            !stripEmptyDefault(o,"inventory",BAG) || !stripEmptyDefault(o,"mission_bag",MISSIONS)) return false;
        setWantSawAttackTriggers(o,false);
        pvpSetAttackableOverride(o,false);
        if (hasScript(o,CREDIT)) detachScript(o,CREDIT);
        boolean dummy=marked(o,DUMMY);
        // The neutral NPC attackable override alone does not reject player weapons.
        // Use the engine's primary and splash defender filter, leaving PvE damage on.
        if (CrewTravel.actor(o)) {
            factions.setIgnorePlayer(o);
            if (!utils.hasScriptVar(o,factions.IGNORE_PLAYER)) return false;
        }
        setInvulnerable(o,dummy);
        return !isObjectPersisted(o) && !hasScript(o,CREDIT) && !hasScript(o,"ai.ai")
            && isInvulnerable(o)==dummy && setObjVar(o,"denyLoot",1) && isolated(o);
    }
    private static boolean safe(obj_id o) throws InterruptedException {
        return (outside(o) || (CrewTravel.actor(o) && (CrewTravel.crewPlace(o) || outside(getMountId(o)))))
            && isInvulnerable(o)==DUMMY.equals(getTemplateName(o)) && !isDead(o) && !isIncapacitated(o)
            && !isObjectPersisted(o) && !hasScript(o,CREDIT) && !hasScript(o,"ai.ai") && isolated(o);
    }
    // No transfers even during a confirmed crew ride.
    public int OnAboutToReceiveItem(obj_id self,obj_id source,obj_id who,obj_id item) throws InterruptedException {
        return (marked(self,ACTOR) || marked(self,DUMMY) || num(self,"boundWeapon")==1 ||
            num(self,"escortBike")==1) ? SCRIPT_OVERRIDE : SCRIPT_CONTINUE;
    }
    public int OnAboutToLoseItem(obj_id self,obj_id dest,obj_id who,obj_id item) throws InterruptedException {
        return marked(self,ACTOR) && valid(item) && self.equals(ref(item,"source")) ? SCRIPT_OVERRIDE : SCRIPT_CONTINUE;
    }
    public int OnAboutToBeTransferred(obj_id self,obj_id dest,obj_id who) throws InterruptedException {
        return num(self,"boundWeapon")==1 || num(self,"escortBike")==1 ? SCRIPT_OVERRIDE : SCRIPT_CONTINUE;
    }
    public int ofBikeLease(obj_id self,dictionary args) throws InterruptedException {
        CrewTravel.bikeLease(self);
        return SCRIPT_CONTINUE;
    }
    private static void removeTarget(obj_id a,int i) throws InterruptedException {
        obj_id d=ref(a,"target"+i);
        if (owned(a,d)) destroyObject(d);
        link(a,"target"+i,null);
    }
    private static void retire(obj_id a) throws InterruptedException {
        if (!marked(a,ACTOR)) return;
        put(a,"off",1);
        if (CrewTravel.actor(a) && !CrewTravel.detached(a)) return;
        stop(a);
        removeTarget(a,1);
        removeTarget(a,2);
        // The slotted weapon is contained by the transient actor.
        destroyObject(a);
    }
    private static boolean fit(obj_id a,int choice) throws InterruptedException {
        BotLoadout spec=loadout(a);
        obj_id w=ref(a,"gear");
        if (!valid(w) || isObjectPersisted(w) || !a.equals(getContainedBy(w)) || !w.equals(getCurrentWeapon(a)) ||
            !w.equals(getHeldWeapon(a)) || !w.equals(getObjectInSlot(a,"hold_r")) ||
            !hasScript(w,SCRIPT) || num(w,"boundWeapon")!=1 || !a.equals(ref(w,"source")) ||
            spec==null || !spec.weapon.equals(getTemplateName(w))) return false;
        int element=TYPES[choice];
        if (getWeaponElementalType(w)!=element || getWeaponElementalValue(w)!=25) {
            if (!setWeaponElementalDamage(w,element,25)) return false;
        }
        if (getWeaponElementalType(w)!=element || getWeaponElementalValue(w)!=25) return false;
        put(a,"element",choice);
        return true;
    }
    private static BotLoadout loadout(obj_id a) throws InterruptedException {
        BotLoadout spec=BotLoadout.bySet("commando",num(a,"setId"));
        return spec!=null && spec.heavy()==(num(a,"heavy")==1)?spec:null;
    }
    private static boolean suit(obj_id a,obj_id bag,BotLoadout spec) throws InterruptedException {
        if (!BotGear.wear(a,bag,spec,SHIRT,"chest1","shirt")) return false;
        int painted=0;
        for(int i=0;i<PIECES.length;i++) {
            if (!BotGear.wear(a,bag,spec,SUIT+PIECES[i]+".iff",SLOTS[i],"plate"+i)) return false;
            obj_id p=ref(a,"plate"+i);
            boolean leather=i==6 || i==8;
            if (!hue.setColor(p,1,leather?96:163)) return false;
            if (!leather && !hue.setColor(p,2,i==9?159:i==7?96:6)) return false;
            painted++;
        }
        put(a,"painted",painted);
        utils.setScriptVar(a,armor.SCRIPTVAR_CACHED_GENERAL_PROTECTION,6000);
        return utils.getIntScriptVar(a,armor.SCRIPTVAR_CACHED_GENERAL_PROTECTION)==6000;
    }
    private static boolean maintain(obj_id a) throws InterruptedException {
        if (!marked(a,ACTOR) || !safe(a)) return false;
        BotLoadout spec=loadout(a);
        if (spec==null || !BotGear.check(a,spec,SHIRT,"chest1","shirt") ||
            !BotGear.check(a,spec,spec.weapon,"hold_r","gear")) return false;
        for(int i=0;i<PIECES.length;i++) {
            if (!BotGear.check(a,spec,SUIT+PIECES[i]+".iff",SLOTS[i],"plate"+i)) return false;
        }
        if (!BotGear.refresh(a,spec)) return false;
        int[] values=new int[INSPIRATION.length];
        java.util.Arrays.fill(values,15);
        utils.setScriptVar(a,"performance.buildabuff.buffComponentKeys",INSPIRATION);
        utils.setScriptVar(a,"performance.buildabuff.buffComponentValues",values);
        utils.setScriptVar(a,"performance.buildabuff.player",a);
        for (String key:BUILDER) if (!buff.hasBuff(a,key)) buff.applyBuff(a,key,7200f);
        int count=0;
        for (String key:BUILDER) if (buff.hasBuff(a,key)) count++;
        put(a,"buffs",count);
        put(a,"checkGear",getCalendarTime()+5);
        return true;
    }
    private static boolean plan(obj_id a,boolean heavy) throws InterruptedException {
        int spent=0;
        for (String entry:(heavy?HEAVY_PLAN:GRENADE_PLAN).split(" ")) {
            String[] pair=entry.split(":");
            int ranks=Integer.parseInt(pair[1]);
            if (ranks<1 || spent+ranks>45) return false;
            for (int r=1;r<=ranks;r++) put(a,"expertise_co_"+pair[0]+"_"+r,++spent);
        }
        put(a,"points",spent);
        return spent==(heavy?45:17);
    }
    // Use the loaded server catalog, including custom rows. Only the fresh transient actor
    // gets keys. Personal run records, player keys and the global lockout table are untouched.
    private static boolean giveCrewKeys(obj_id a) throws InterruptedException {
        if (!marked(a,ACTOR) || !safe(a) || isPlayer(a) || isIdValid(ref(a,"leader"))) return false;
        String db=instance.INSTANCE_DATATABLE;
        int rows=dataTableGetNumRows(db);
        if (rows<=0) return false;
        for(int row=0;row<rows;row++) {
            String name=dataTableGetString(db,row,"dungeon"), key=dataTableGetString(db,row,"key_required");
            if (name==null || !name.matches("[a-zA-Z0-9_]+") || key==null) return false;
            if ("none".equals(key)) continue;
            if (!key.matches("[a-zA-Z0-9_]+")) return false;
            instance.flagPlayerForInstance(a,key);
            if (!name.equals(key)) instance.flagPlayerForInstance(a,name);
            if (!hasObjVar(a,instance.PLAYER_INSTANCE_PROTECTED+"."+key) ||
                !hasObjVar(a,instance.PLAYER_INSTANCE_PROTECTED+"."+name)) return false;
        }
        put(a,"eligible",rows);
        return true;
    }
    // Read-only preflight, never a native player entry request. The future transport adapter
    // must first confirm the exact instance, leader admission and available crew capacity.
    public static boolean crewEligible(obj_id a,obj_id leader,String dungeon) throws InterruptedException {
        return enabled() && marked(a,ACTOR) && safe(a) && num(a,"eligible")>0 &&
            num(a,"down")==0 && num(a,"await")==0 &&
            num(a,"paused")==0 && num(a,"off")==0 && num(a,"expiry")>getCalendarTime() &&
            retained(a,leader) && isIdValid(ref(a,"group")) && dungeon!=null && dungeon.matches("[a-zA-Z0-9_]+")
            && instance.isFlaggedForInstance(a,dungeon);
    }
    private static boolean startTrial(BotLoadout spec,boolean crew,location start,obj_id caller) throws InterruptedException {
        boolean heavy=spec.heavy();
        String template=crew?CrewTravel.TEMPLATE:ACTOR;
        obj_id a=createObject(template,start);
        if (!valid(a) || isPlayer(a) || !template.equals(getTemplateName(a))) return false;
        boolean ok=false;
        try {
            put(a,"created",1);
            if (crew) put(a,"crew",1);
            if (crew && isIdValid(caller)) {
                put(a,"privateDispatch",1);
                link(a,"leader",caller);
                if (!CrewTravel.bindVisit(a,caller)) return false;
            }
            if (!marked(a,ACTOR) || isObjectPersisted(a) || !setObjVar(a,"denyLoot",1) ||
                !setLevel(a,90) || getLevel(a)!=90 || !Skynet.enroll(a,CALLSIGN)) return false;
            // Only the fresh NPC's empty bag stages gear. Strip it before the first event or invite.
            obj_id bag=getObjectInSlot(a,"inventory");
            if (!isIdValid(bag)) bag=createObject(BAG,a,"inventory");
            if (!valid(bag) || isObjectPersisted(bag) || !BAG.equals(getTemplateName(bag)) ||
                !a.equals(getContainedBy(bag)) || getNumItemsIn(bag)!=0) return false;
            put(a,"setId",spec.setId);
            put(a,"attachmentLimit",BotGear.attachmentLimit());
            setBaseWalkSpeed(a,2f);
            setBaseRunSpeed(a,7f);
            if (!(getBaseWalkSpeed(a)>0 && getBaseRunSpeed(a)>0)) return false;
            put(a,"heavy",heavy?1:0);
            if (!plan(a,heavy)) return false;
            // Range baselines, before builder effects. Never change a player's pools.
            if (!setMaxAttrib(a,HEALTH,10000) || !setMaxAttrib(a,ACTION,12000) ||
                !setHealth(a,10000) || !setAction(a,12000) || !suit(a,bag,spec)) return false;
            put(a,"expiry",getCalendarTime()+LIFETIME);
            if (!BotGear.jewelry(a,bag,spec) || !BotGear.wear(a,bag,spec,spec.weapon,"hold_r","gear") ||
                !protect(a) || (!crew && !giveCrewKeys(a))) return false;
            obj_id w=ref(a,"gear");
            if (!w.equals(getCurrentWeapon(a))) setCurrentWeapon(a,w);
            if (!fit(a,1) || !maintain(a)) return false;
            // The NPC's native rate can read back correctly without refilling
            // the bar. Give this transient actor exactly one recovery source.
            if (crew) {
                setRegenRate(a,ACTION,0f);
                put(a,"actionTick",getCalendarTime());
            }
            attachScript(a,SCRIPT);
            ok=hasScript(a,SCRIPT) && schedule(a,1);
            if (ok && crew) {
                localCrews().add(a);
                crewEnd.put(getCurrentSceneName(),"Active");
                armed.add(getCurrentSceneName());
            }
            return ok;
        } finally {
            if (!ok) destroyObject(a);
        }
    }
    /** One staff-only ServerConsole entry point, no player-supplied IDs or command hook. */
    public String inspect(String action) throws InterruptedException {
        synchronized (qa_commando.class) {return control(action);}
    }
    private static String control(String action) throws InterruptedException {
        String scene=getCurrentSceneName();
        boolean field=!rangeScene();
        if (!groundScene(scene) || action==null) return "Wrong scene or action";
        String op=action.trim();
        if ("availability".equals(op)) return enabled() && armed.contains(scene)?"Crew on call":"Crew paused";
        if ("off".equals(op)) armed.remove(scene);
        if ("standby".equals(op) && enabled() && "Offline".equals(control("status"))) {
            armed.add(scene);
            return "Crew on call";
        }
        if ("last".equals(op)) return crewEnd.getOrDefault(scene,"No crew trial");
        if ("commands".equals(op)) {
            int loaded=0;
            for (String name:new String[]{"aiinvite","aifollow","aiguard","aiholdfire","aistatus","aidismiss","airecall","aiattack"})
                if (getCommandMaxRange(getStringCrc(name))==0f) loaded++;
            return "Crew commands "+loaded+"/8";
        }
        if (field && !"status".equals(op) && !"off".equals(op)) return "Wrong scene or action";
        // Fixed practice actors and dummies belong only to the optional training range.
        Set<obj_id> active=new LinkedHashSet<>(localCrews());
        obj_id[] list=rangeConfigured()?getNPCsInRange(ground(homeX(),homeZ()),100):new obj_id[0];
        if (list==null) {
            // A failed spatial lookup must never authorize another spawn or a hot reload.
            if (!("status".equals(op) || "off".equals(op)) || active.isEmpty()) return "Range unavailable";
            list=new obj_id[0];
        }
        int count=0;
        obj_id bot=null;
        boolean unknown=false;
        for(obj_id o:list) if (marked(o,ACTOR)) {
            bot=o;
            count++;
            active.remove(o);
            if ("off".equals(op)) {endReason(o,"Staff stop");retire(o);}
        }
        for (obj_id crew:active) {
            if (!marked(crew,ACTOR) || !CrewTravel.actor(crew)) {unknown=true;continue;}
            bot=crew;
            count++;
            if ("off".equals(op)) {endReason(bot,"Staff stop");retire(bot);}
        }
        if (unknown) return "Crew state unavailable";
        if ("off".equals(op)) {
            for(obj_id o:list) if (marked(o,DUMMY) && Skynet.independentNpc(o) && !marked(ref(o,"source"),ACTOR)) destroyObject(o);
            if (count>1 && !localCrews().isEmpty()) return "Crew stopping. Waiting for safe dismount and roster removal.";
            if (marked(bot,ACTOR) && CrewTravel.actor(bot)) return CrewTravel.status(bot);
            return "Stopped "+count;
        }
        if (count>1) return "Crew actors active: "+count;
        if ("status".equals(op)) return bot==null?"Offline":status(bot);
        if ("pause".equals(op) || "resume".equals(op)) {
            if (bot==null) return "Offline";
            if (CrewTravel.actor(bot)) {
                if ("pause".equals(op)) retire(bot);
                return marked(bot,ACTOR)?CrewTravel.status(bot):"Offline";
            }
            put(bot,"paused","pause".equals(op)?1:0);
            link(bot,"pending",null);
            resetMotion(bot);
            return status(bot);
        }
        boolean crew="crew".equals(op) || op.startsWith("crew-");
        String build="crew".equals(op)?"heavy":op.replaceFirst("^crew-","");
        BotLoadout spec=BotLoadout.select("commando",build);
        if (spec==null) return "Unknown action";
        if (bot!=null) return "Already running";
        if (!devSite()) return "Dev site unavailable";
        return startTrial(spec,crew,ground(homeX(),homeZ()),null)?"Started "+op:"Setup failed";
    }
    private static synchronized boolean schedule(obj_id a,int delay) throws InterruptedException {
        int seq=num(a,"sequence")+1;
        put(a,"sequence",seq);
        dictionary d=new dictionary();
        d.put("seq",seq);
        boolean queued=messageTo(a,"ofCommandoTick",d,delay,false);
        if (queued && CrewTravel.actor(a)) crewTicks.put(a,seq);
        return queued;
    }
    private static synchronized void deferCrewTick(obj_id a,dictionary data) throws InterruptedException {
        Set<obj_id> list=crews.get(getCurrentSceneName());
        Integer seq=crewTicks.get(a);
        if (list==null || !list.contains(a) || seq==null || data.getInt("seq")!=seq) return;
        // Retry only the issued token, even if staff have stopped this scene.
        // Once authority returns, the normal tick rechecks expiry, roster and stop.
        // Do not access actor script variables or perform actions during the gap.
        if (!messageTo(a,"ofCommandoTick",data,1,false)) crewTicks.put(a,-seq);
    }
    private static synchronized void recoverCrewTimer(obj_id a) throws InterruptedException {
        Integer token=crewTicks.get(a);
        if (token==null || token>=0 || !valid(a) || !CrewTravel.actor(a) || num(a,"sequence")!=-token) return;
        if (!schedule(a,1)) {
            endReason(a,"Timer failed");
            retire(a);
        }
    }

    private static boolean spawnTarget(obj_id a,int i) throws InterruptedException {
        if (!rangeConfigured()) return false;
        location site=ground(homeX()-(i==1?13:16),homeZ()+(i==1?2:0));
        if (!Float.isFinite(site.y)) return false;
        obj_id d=createObject(DUMMY,site);
        if (!valid(d) || isPlayer(d) || !DUMMY.equals(getTemplateName(d))) return false;
        boolean ok=false;
        try {
            link(d,"source",a);
            put(d,"created",1);
            put(d,"expiry",num(a,"expiry"));
            link(a,"target"+i,d);
            int weak=1+(num(a,"rounds")*2+i-1)%4;
            put(d,"weak",weak);
            // B exercises the PvE armor debuff. Never set an actual world target's armor.
            put(d,"protection",i==2 && num(a,"heavy")==1?3000:0);
            put(d,"hp",num(a,"heavy")==1?30000:110);
            String label="[AI] Range "+(i==1?"A":"B");
            if (!protect(d) || !owned(a,d) || !setName(d,label+" - "+ELEMENTS[weak])) return false;
            attachScript(d,SCRIPT);
            ok=hasScript(d,SCRIPT) && messageTo(d,"ofTargetWatch",new dictionary(),7,false);
            return ok;
        } finally {
            if (!ok) destroyObject(d);
        }
    }
    public int ofTargetWatch(obj_id d,dictionary data) throws InterruptedException {
        if (!marked(d,DUMMY) || !Skynet.independentNpc(d)) return SCRIPT_CONTINUE;
        obj_id a=ref(d,"source");
        if (!enabled() || !marked(a,ACTOR) || !hasScript(a,SCRIPT) || !safe(d)
            || getCalendarTime()>=num(d,"expiry") ||
            !(d.equals(ref(a,"target1")) || d.equals(ref(a,"target2"))) ||
            !messageTo(d,"ofTargetWatch",new dictionary(),7,false)) destroyObject(d);
        return SCRIPT_CONTINUE;
    }
    public static void resetMotion(obj_id a) throws InterruptedException {
        stop(a);
        put(a,"anchor",0);
        put(a,"stalls",0);
        if (num(a,"pathRetry")!=0) put(a,"pathRetry",0);
    }
    // Crew retries on foot after a pause. Unattended range and solo drills still stop on repeated stalls.
    public static boolean approach(obj_id a,float x,float z,float radius,boolean run) throws InterruptedException {
        float distance=dist(a,x,z);
        if(distance<=radius) {resetMotion(a);return true;}
        int now=getCalendarTime();
        if (now<num(a,"pathRetry")) return false;
        location p=getLocation(a);
        if (num(a,"anchor")==0 || now-num(a,"anchor")>=5) {
            if (num(a,"anchor")!=0) {
                float moved=dist(a,num(a,"lastX")/10f,num(a,"lastZ")/10f);
                put(a,"stalls",moved<0.6f?num(a,"stalls")+1:0);
            }
            put(a,"lastX",Math.round(p.x*10));
            put(a,"lastZ",Math.round(p.z*10));
            put(a,"anchor",now);
            if (num(a,"stalls")>=3) {
                resetMotion(a);
                if (CrewTravel.actor(a)) put(a,"pathRetry",now+5);
                else put(a,"off",1);
                return false;
            }
            if (num(a,"stalls")>0) {
                stop(a);
                put(a,"repaths",num(a,"repaths")+1);
                if (num(a,"stalls")==2) {
                    walkLeg(a,ground(p.x+1,p.z-1));
                    return false;
                }
            }
        }
        if (run) setMovementRun(a); else setMovementWalk(a);
        // Short legs avoid asking the pathfinder for a planet-scale path.
        float scale=Math.min(1f,32f/distance);
        walkLeg(a,ground(p.x+scale*(x-p.x),p.z+scale*(z-p.z)));
        return false;
    }
    private static void walkLeg(obj_id a,location end) throws InterruptedException {
        if (CrewTravel.actor(a) && (!Float.isFinite(end.y) || !isValidLocation(end) || isBelowWater(end))) {
            resetMotion(a);
            return;
        }
        pathTo(a,end);
    }
    private static boolean human(obj_id p) throws InterruptedException {
        return outside(p) && isPlayer(p) && isPlayerConnected(p) && !isDead(p) && !isIncapacitated(p);
    }
    private static boolean canLead(obj_id p) throws InterruptedException {
        if (!human(p) || dist(p,homeX(),homeZ())>24) return false;
        obj_id group=getGroupObject(p);
        return !isIdValid(group) || p.equals(getGroupLeaderId(group));
    }
    private static boolean retained(obj_id a,obj_id p) throws InterruptedException {
        if (!canLead(p) || !p.equals(ref(a,"leader"))) return false;
        obj_id group=getGroupObject(p), held=ref(a,"group");
        return isIdValid(group)?group.equals(held):!isIdValid(held);
    }
    private static void release(obj_id a) throws InterruptedException {
        link(a,"leader",null);
        link(a,"group",null);
        put(a,"mode",SOLO);
        put(a,"override",0);
        put(a,"patrol",0);
        resetMotion(a);
    }
    private static String status(obj_id a) throws InterruptedException {
        BotLoadout spec=loadout(a);
        String summary=NAME+" | "+Skynet.GUILD+" | PvE only | 90 | "+(num(a,"heavy")==1?"Heavy Weapons":"Grenadier")
            +" | "+(spec==null?"Invalid loadout":spec.title+(buff.hasBuff(a,spec.fullBonus())?" 5/5":" bonus inactive"))
            +" | Basic +"+num(a,"attachmentLimit")+"/"+BotLoadout.POWER
            +" | "+num(a,"points")+"/45 | "+ELEMENTS[num(a,"element")]+" | Instances "+num(a,"eligible")
            +(num(a,"paused")!=0?" | PAUSED":"");
        if (CrewTravel.actor(a)) return summary+" | "+CrewTravel.status(a);
        return summary+" | "+(num(a,"down")!=0?"Down":MODES[num(a,"mode")])+" | HP "+getHealth(a)+" | Buffs "+num(a,"buffs")+"/19"
            +" | "+MOVES[num(a,"move")]+" | Targets "+num(a,"wins")+" | Patrols "+num(a,"rounds")
            +" | Repaths "+num(a,"repaths")+" | Last "+(num(a,"cast")==0?"none":ABILITIES[num(a,"cast")-1]);
    }
    private static boolean usable(obj_id a,obj_id p) throws InterruptedException {
        if (!enabled() || !marked(a,ACTOR) || !safe(a) || !human(p) || num(a,"off")!=0) return false;
        float r=getDistance(a,p);
        return r>=0 && r<=8 && canSee(p,a);
    }
    public int OnObjectMenuRequest(obj_id self,obj_id player,menu_info menu) throws InterruptedException {
        if (usable(self,player)) menu.addRootMenu(menu_info_types.ITEM_USE,null);
        return SCRIPT_CONTINUE;
    }
    public int OnObjectMenuSelect(obj_id self,obj_id player,int item) throws InterruptedException {
        if (item!=menu_info_types.ITEM_USE || !usable(self,player)) return SCRIPT_CONTINUE;
        if (num(self,"down")!=0) {medic(self,player);return SCRIPT_CONTINUE;}
        if (num(self,"paused")==1) {
            sendSystemMessage(player,status(self),null);
            return SCRIPT_CONTINUE;
        }
        String key=P+"orders";
        if (sui.hasPid(player,key)) {
            forceCloseSUIPage(sui.getPid(player,key));
            sui.removePid(player,key);
        }
        boolean crew=CrewTravel.actor(self);
        String prompt=crew?"Target a PvE creature, NPC or neutral nest. Use /aiAttack or say Rannik attack. Hold Fire cancels. No loot or PvP.":
            "Practice range only. Solo players and group leaders can request an escort.";
        int pid=sui.listbox(self,player,status(self)+"\n"+prompt,
            sui.OK_CANCEL,CALLSIGN+" | "+Skynet.GUILD+" | Dev range",crew?CrewTravel.MENU:COMMANDS,"ofOrders",true,true);
        if (pid>=0) {
            sui.setPid(player,pid,key);
            link(player,"dispatch",self);
        }
        return SCRIPT_CONTINUE;
    }
    private static boolean commandable(obj_id a) throws InterruptedException {
        return enabled() && marked(a,ACTOR) && CrewTravel.actor(a) && Skynet.member(a) &&
            hasScript(a,SCRIPT) && num(a,"off")==0 && num(a,"expiry")>getCalendarTime() && safe(a);
    }
    // Checked under the same lock on all three invite paths, including a native
    // callback for an idle range actor while another actor has a pending join.
    public static synchronized boolean canReserve(obj_id selected,obj_id leader) throws InterruptedException {
        if (!enabled() || !armed.contains(getCurrentSceneName()) || !valid(leader) || !isPlayer(leader)) return false;
        Set<obj_id> list=localCrews();
        if (isIdValid(selected) && !list.contains(selected)) return false;
        obj_id group=getGroupObject(leader);
        for (obj_id a:list) {
            if (!valid(a)) {
                obj_id[] claim=claims.get(a);
                if (claim==null || a.equals(selected) || leader.equals(claim[0])
                    || (isIdValid(group) && (group.equals(claim[1])
                    || (valid(claim[0]) && group.equals(getGroupObject(claim[0])))))) return false;
                continue;
            }
            if (!marked(a,ACTOR) || !CrewTravel.actor(a)) return false;
            obj_id owner=ref(a,"leader");
            if (a.equals(selected)) {
                if (!commandable(a) || num(a,"phase")!=0 || (isIdValid(owner) && !leader.equals(owner))) return false;
                continue;
            }
            if (leader.equals(owner) || (isIdValid(group) && (group.equals(ref(a,"group"))
                    || group.equals(getGroupObject(a)) || (valid(owner) && group.equals(getGroupObject(owner)))))) return false;
        }
        return true;
    }
    public static synchronized obj_id callCrew(obj_id leader) throws InterruptedException {
        if (!canReserve(null,leader)) return null;
        Set<obj_id> list=localCrews();
        if (rangeScene()) {
            // Respect a pre-positioned staff trial and never overlap a solo exercise.
            for (obj_id a:list)
                if (valid(a) && num(a,"phase")==0 && num(a,"privateDispatch")==0) return commandable(a)?a:null;
            if (list.isEmpty() && !"Offline".equals(control("status"))) return null;
        }
        location start=CrewTravel.rendezvous(leader);
        if (start==null || !startTrial(BotLoadout.select("commando","heavy"),true,start,leader)) return null;
        return crewForCommand(leader);
    }
    public static synchronized obj_id crewForCommand(obj_id leader) throws InterruptedException {
        if (!enabled() || !valid(leader) || !isPlayer(leader)) return null;
        obj_id found=null;
        for (obj_id a:new LinkedHashSet<>(localCrews())) {
            recoverCrewTimer(a);
            if (!valid(a) || !leader.equals(ref(a,"leader"))) continue;
            if (found!=null || !commandable(a)) return null;
            found=a;
        }
        return found;
    }
    // Staff diagnostics have no player context. Never choose between crews.
    // All player commands must use the requester-bound lookup above.
    public static synchronized obj_id crewForCommand() throws InterruptedException {
        if (!enabled()) return null;
        Set<obj_id> local=localCrews();
        if (local.size()!=1) return null;
        obj_id a=local.iterator().next();
        return commandable(a)?a:null;
    }
    public int OnHearSpeech(obj_id self,obj_id speaker,String text) throws InterruptedException {
        if (self.equals(crewForCommand(speaker))) CrewTravel.listen(self,speaker,text,false);
        return SCRIPT_CONTINUE;
    }
    public int ofCrewInvited(obj_id a,dictionary params) throws InterruptedException {
        if (params==null || !CrewTravel.actor(a) || !Skynet.member(a) || !marked(a,ACTOR)
            || num(a,"off")!=0 || num(a,"expiry")<=getCalendarTime()) return SCRIPT_CONTINUE;
        obj_id p=params.getObjId("leader");
        if (usable(a,p) || (a.equals(crewForCommand(p)) && CrewTravel.namedFor(a,p)))
            CrewTravel.invited(a,p,params.getObjId("party"));
        else if (num(a,"phase")==0) put(a,"off",1);
        return SCRIPT_CONTINUE;
    }
    public int ofOrders(obj_id a,dictionary params) throws InterruptedException {
        if (params==null) return SCRIPT_CONTINUE;
        obj_id p=sui.getPlayerId(params);
        String key=P+"orders";
        if (!valid(p) || !isPlayer(p) || !sui.hasPid(p,key) || sui.getPid(p,key)!=params.getInt("pageId")
            || !a.equals(ref(p,"dispatch"))) return SCRIPT_CONTINUE;
        sui.removePid(p,key);
        link(p,"dispatch",null);
        if (!usable(a,p) || num(a,"paused")==1 || num(a,"down")!=0 ||
            sui.getIntButtonPressed(params)!=sui.BP_OK) return SCRIPT_CONTINUE;
        int row;
        try { row=sui.getListboxSelectedRow(params); }
        catch (NumberFormatException badRow) {return SCRIPT_CONTINUE;}
        if (CrewTravel.actor(a)) {
            CrewTravel.order(a,p,row);
            return SCRIPT_CONTINUE;
        }
        if (row<0 || row>=COMMANDS.length) return SCRIPT_CONTINUE;
        if (row==13) {sendSystemMessage(p,status(a),null);return SCRIPT_CONTINUE;}
        if (row==0 && canLead(p) && num(a,"mode")==SOLO) {
            link(a,"leader",p);
            link(a,"group",getGroupObject(p));
            put(a,"mode",ASSIST);
            resetMotion(a);
        } else if (!retained(a,p)) {
            sendSystemMessage(p,NAME+" | Request an escort first as a solo player or group leader. Only one escort at a time.",null);
            return SCRIPT_CONTINUE;
        } else if (row==7) release(a);
        else if (row>=8) {
            put(a,"override",row-8);
            if (row>8 && !fit(a,row-8)) {retire(a);return SCRIPT_CONTINUE;}
        } else if (row>0) {
            resetMotion(a);
            put(a,"mode",row);
        }
        sendSystemMessage(p,status(a),null);
        return SCRIPT_CONTINUE;
    }
    private static boolean usableTarget(obj_id a,obj_id d) throws InterruptedException {
        if (!owned(a,d) || !safe(d) || !hasScript(d,SCRIPT) || num(d,"hp")<=0) return false;
        return dist(d,homeX(),homeZ())<20;
    }
    private static boolean inReach(obj_id a,obj_id d) throws InterruptedException {
        if (!usableTarget(a,d) || !canSee(a,d)) return false;
        float distance=getDistance(a,d);
        return distance>=0 && distance<=28;
    }
    private static void visual(obj_id a,obj_id d,int element) throws InterruptedException {
        faceTo(a,d);
        obj_id[] nearby=getPlayerCreaturesInRange(a,48f);
        if (nearby==null) return;
        for(obj_id p:nearby) if(human(p)) {
            int rgb=new int[]{0,0xff692e,0x76e3ff,0x84ff33,0xad8aff}[element];
            createClientProjectileObjectToObject(p,"object/weapon/ranged/pistol/shared_pistol_dl44.iff",
                a,"hold_r",d,"root",30f,4f,true,rgb>>16,(rgb>>8)&255,rgb&255,255);
            break;
        }
    }
    private static void hit(obj_id a,int index,int damage) throws InterruptedException {
        obj_id d=ref(a,"target"+index);
        if (!inReach(a,d)) return;
        int remaining=num(d,"hp")-damage;
        if (remaining>0) {put(d,"hp",remaining);return;}
        // Resolve a practice knockout only once across direct damage and periodic ticks.
        put(d,"hp",0);
        put(a,"wins",num(a,"wins")+1);
        put(a,"done"+index,1);
        removeTarget(a,index);
    }
    private static int armorBreaks(obj_id d) throws InterruptedException {
        return num(d,"breakUntil")>getCalendarTime()?num(d,"breaks"):0;
    }
    // The nonnegative branch of combat.convertProtectionToPercent for practice shots.
    public static int directDamage(int raw,int armorValue,int breaks) {
        int p=Math.max(0,armorValue-BREAK_VALUE*Math.min(BREAK_LIMIT,breaks));
        float reduction=p<=2000?p/10000f:0.2f+(p-2000f)/(10000f+p-2000f);
        return Math.round(raw*(1f-reduction));
    }
    private static void directHit(obj_id a,int slot,int raw) throws InterruptedException {
        obj_id target=ref(a,"target"+slot);
        if (usableTarget(a,target)) hit(a,slot,directDamage(raw,num(target,"protection"),armorBreaks(target)));
    }
    // Only the trial dummies receive simulated damage. Both DoT forms share one timer.
    private static void applyDot(obj_id a,int slot,int element) throws InterruptedException {
        obj_id d=ref(a,"target"+slot);
        if (!inReach(a,d)) return;
        int now=getCalendarTime();
        if (num(d,"until")<=now || num(d,"burnType")!=element) {
            put(d,"stacks",0);
            put(d,"pulse",now+2);
        }
        put(d,"burnType",element);
        put(d,"stacks",Math.min(10,num(d,"stacks")+1));
        put(d,"until",now+15);
    }
    private static void pulse(obj_id a,int i) throws InterruptedException {
        obj_id d=ref(a,"target"+i);
        if (!usableTarget(a,d) || num(d,"stacks")==0) return;
        int now=getCalendarTime();
        if (now>=num(d,"until")) {put(d,"stacks",0);return;}
        if (now<num(d,"pulse")) return;
        put(d,"pulse",now+2);
        hit(a,i,350*num(d,"stacks"));
    }
    private static boolean spend(obj_id a,int ability) throws InterruptedException {
        int now=getCalendarTime(),cost=COSTS[ability];
        String key="timer"+(ability==5?4:ability);
        if (now<num(a,key) || now<num(a,"global") || getAction(a)<cost || !setAction(a,getAction(a)-cost)) return false;
        put(a,key,now+COOLDOWNS[ability]);
        put(a,"global",now+1);
        put(a,"cast",ability+1);
        put(a,"uses"+ability,num(a,"uses"+ability)+1);
        return true;
    }
    private static final int CREW_REGEN=300;
    private static void recoverAction(obj_id a) throws InterruptedException {
        int now=getCalendarTime(),last=num(a,"actionTick");
        if (now<=last) return;
        put(a,"actionTick",now);
        if (getRegenRate(a,ACTION)!=0f) {
            setRegenRate(a,ACTION,0f);
            return;
        }
        int current=getAction(a),limit=getMaxAction(a);
        // No banking full-pool time or granting a burst after a server stall.
        if (last>0 && current>=0 && current<limit)
            setAction(a,Math.min(limit,current+Math.min(3,now-last)*CREW_REGEN));
    }
    private static final int LIGHT_COST=343;
    private static boolean canCast(obj_id a) throws InterruptedException {
        return CrewTravel.actor(a) && !isDead(a) && !isIncapacitated(a) && getHealth(a)>1
            && !isIdValid(getMountId(a)) && getState(a,STATE_RIDING_MOUNT)==0
            && getState(a,STATE_STUNNED)==0 && getState(a,STATE_FROZEN)==0;
    }
    private static obj_id crewWeapon(obj_id a) throws InterruptedException {
        obj_id w=getCurrentWeapon(a);
        if (!valid(w) || !w.equals(ref(a,"gear")) || utils.hasScriptVar(w,"objOwner") ||
            getEnhancedSkillStatisticModifierUncapped(a,"attack_override_by_buff")!=0) return null;
        if (!utils.hasScriptVar(w,"dctWeaponStats")) script.library.weapons.setWeaponData(w);
        return utils.hasScriptVar(w,"dctWeaponStats")?w:null;
    }
    private static boolean healDue(obj_id a,int now) throws InterruptedException {
        return getHealth(a)*100L<=getMaxHealth(a)*60L && now>=num(a,"timer6") && now>=num(a,"healRetry");
    }
    public static void crewRecovery(obj_id a) throws InterruptedException {
        int now=getCalendarTime();
        if (!canCast(a) || !healDue(a,now) || now<num(a,"global") || getAction(a)<COSTS[6]) return;
        // The real self heal has its own action charge, reductions and animation.
        // Never compensate a rejected cast with a synthetic heal or free action.
        put(a,"healRetry",now+3);
        put(a,"healFailed",1);
        try {
            String name=ABILITIES[6];
            script.combat_engine.combat_data data=script.combat_engine.getCombatData(name);
            obj_id w=crewWeapon(a);
            if (!valid(w) || data==null || !name.equals(data.actionName) || data.hitType!=combat.HEAL ||
                data.validTarget!=combat.VALID_TARGET_NONE || data.attackType!=combat.SINGLE_TARGET ||
                data.commandType!=combat.RIGHT_CLICK_SPECIAL || data.actionCost!=COSTS[6] ||
                data.attribute!=HEALTH || data.addedDamage!=3500 || !"co_heal".equals(data.specialLine)) return;
            put(a,"global",now+1);
            put(a,"timer6",now+COOLDOWNS[6]);
            if (new script.systems.combat.combat_base().combatStandardAction(name,a,a,w,"",data,false)) {
                put(a,"heals",num(a,"heals")+1);
                put(a,"healFailed",0);
            }
        } catch (RuntimeException | LinkageError failure) {
            // A failed cast must not disband the group or interrupt travel.
            put(a,"healRetry",now+COOLDOWNS[6]);
        }
    }
    static final String FIRE="co_hw_dot_fire_5", BURN_DOWN="co_ae_hw_dot_fire_5";
    // Read the actual defender effect. An accepted cast may miss or be resisted.
    public static boolean needsHeat(obj_id a,obj_id target) throws InterruptedException {
        if (!valid(target) || !isMob(target) || isPlayer(target)) return false;
        if (!buff.hasBuff(target,FIRE)) return true;
        return a.equals(buff.getBuffCaster(target,FIRE)) &&
            (buff.getBuffStackCount(target,FIRE)<10 || buff.getBuffTimeRemaining(target,FIRE)<=5f);
    }
    public static String fireReport(obj_id a) throws InterruptedException {
        obj_id t=ref(a,"lastBurn");
        if (!valid(t) || !isMob(t) || isPlayer(t) || !buff.hasBuff(t,FIRE) || !a.equals(buff.getBuffCaster(t,FIRE))) return "";
        return (num(a,"lastArea")==1?" Burn Down!":" It Burns!")+" Heat "+buff.getBuffStackCount(t,FIRE)+"/10.";
    }
    // The range drill simulates damage. Crew actions use engine costs, hit rolls,
    // resistances, buff ownership, stack limits, expiry and periodic damage.
    // Direct NPC casts can pass *heavy_wpn to a client that has no matching
    // playback entry. The targeted fire action animates the shooter and
    // lets the client select the bolt from the equipped Lava Cannon.
    public static void cannonPlayback(script.combat_engine.combat_data data) {
        String action="co_hw_dm_1".equals(data.actionName)?"fire_1_single_light":"fire_1_single_medium";
        data.animDefault=action;
        data.anim_heavyweapon=action;
    }
    public static int crewShot(obj_id a,obj_id enemy) throws InterruptedException {
        return crewShot(a,enemy,null);
    }
    public static int crewShot(obj_id a,obj_id enemy,obj_id assisting) throws InterruptedException {
        int now=getCalendarTime();
        if (now<num(a,"global") || num(a,"heavy")!=1 || !canCast(a)) return 0;
        if (healDue(a,now)) return getAction(a)<COSTS[6]?-2:0;
        if (!valid(enemy) || isPlayer(enemy)) return -1;
        int available=getAction(a)-COSTS[6];
        boolean beam=now>=num(a,"timer0"), lethal=now>=num(a,"timer1");
        // Open with Focused Beam and, when affordable, Lethal Beam. Then give
        // the shared two-second burn priority, weaving beams between applications.
        boolean opening=num(a,"timer0")==0 || (num(a,"timer1")==0 && available>=COSTS[1]);
        boolean burn=!opening && now>=num(a,"timer4") && needsHeat(a,enemy);
        CrewTravel area=null;
        int ability;
        if (burn && available>=COSTS[4]) {
            if (isIdValid(assisting) && available>=COSTS[5])
                area=CrewTravel.burnDown(a,assisting,enemy);
            ability=area==null?4:5;
        } else if (lethal && available>=COSTS[1] && num(a,"timer0")!=0) ability=1;
        else if (beam) ability=0;
        else if (isIdValid(assisting) && isMob(enemy) && num(a,"assistSince")>0 && now-num(a,"assistSince")>=4 &&
                now>=num(a,"timer7") && available>=COSTS[7]+COSTS[4]) ability=7;
        else return burn || lethal?-2:0;
        // Leave room for Heal 4. Both Focused Beam ranks use timer0.
        boolean light=ability==0 && available<COSTS[0];
        int cost=light?LIGHT_COST:COSTS[ability];
        if (available<cost) return -2;
        obj_id weapon=crewWeapon(a);
        if (!valid(weapon)) return -1;
        String name=light?"co_hw_dm_1":ABILITIES[ability];
        if (burn) {
            if (getWeaponElementalType(weapon)!=DAMAGE_ELEMENTAL_HEAT || getWeaponElementalValue(weapon)!=25) return -1;
            name=script.library.heavyweapons.getHeavyWeaponDotName(a,weapon,area==null);
            if (!(area==null?FIRE:BURN_DOWN).equals(name)) return -1;
        }
        script.combat_engine.combat_data data=script.combat_engine.getCombatData(name);
        if (data==null || data.commandType!=combat.RIGHT_CLICK_SPECIAL ||
            data.attackType!=(area==null?combat.SINGLE_TARGET:combat.TARGET_AREA) || data.attack_rolls!=1 ||
            data.hitType!=-1 || data.validTarget!=combat.VALID_TARGET_STANDARD ||
            data.actionCost!=cost || !name.equals(data.actionName)) return -1;
        if (burn && (!FIRE.equals(data.buffNameTarget) || !ABILITIES[ability].equals(data.specialLine) ||
            data.addedDamage!=(area==null?1000:600) || data.percentAddFromWeapon!=0.5f ||
            (area!=null && (data.coneLength!=5f || data.maxRange!=64f)))) return -1;
        if (ability==7 && (!"armor_break".equals(data.buffNameTarget) || !"co_riddle_armor".equals(data.specialLine)
            || data.percentAddFromWeapon!=0.75f || data.addedDamage!=0)) return -1;
        // Only this cast's copy changes. Defender buffs resolve before the proc gate.
        data.specialLine="no_proc";
        cannonPlayback(data);
        faceTo(a,enemy);
        put(a,"global",now+1);
        put(a,"timer"+(burn?4:ability),now+COOLDOWNS[ability]);
        script.systems.combat.combat_base engine=area==null?new script.systems.combat.combat_base():area;
        if (!engine.combatStandardAction(name,a,enemy,weapon,"",data,false)) return -1;
        if (burn) {
            link(a,"lastBurn",enemy);
            put(a,"lastArea",area==null?0:1);
        }
        return 1;
    }
    private static void engage(obj_id a,int slot) throws InterruptedException {
        obj_id d=ref(a,"target"+slot);
        if (!inReach(a,d)) return;
        int element=num(a,"override");
        if (element==0) element=num(d,"weak");
        if (!fit(a,element)) {put(a,"off",1);return;}
        int other=3-slot;
        obj_id second=ref(a,"target"+other);
        float separation=usableTarget(a,second)?getDistance(d,second):-1;
        boolean pair=separation>=0 && separation<=5 && inReach(a,second);
        boolean heavy=num(a,"heavy")==1;
        // A second element in commandoDot_5 would displace our previous stack on that target.
        if (heavy && pair && num(second,"stacks")>0 && num(second,"until")>getCalendarTime()
                && num(second,"burnType")!=element) pair=false;
        if (heavy && num(a,"expertise_co_focus_beam_1")==0) {put(a,"off",1);return;}
        int move;
        if (heavy && (num(d,"burnType")!=element || num(d,"stacks")<10 || num(d,"until")-getCalendarTime()<=3) && spend(a,pair?5:4)) {
            move=pair?6:5;
            visual(a,d,element);
            applyDot(a,slot,element);
            if (pair) applyDot(a,other,element);
            directHit(a,slot,pair?600:1000);
            if (pair) directHit(a,other,600);
        } else if (heavy && num(a,"expertise_co_riddle_armor_1")>0 && num(d,"protection")>0 &&
                (armorBreaks(d)<BREAK_LIMIT || num(d,"breakUntil")-getCalendarTime()<=4) && spend(a,7)) {
            move=8;
            visual(a,d,element);
            directHit(a,slot,750);
            if (usableTarget(a,d)) {
                put(d,"breaks",Math.min(BREAK_LIMIT,armorBreaks(d)+1));
                put(d,"breakUntil",getCalendarTime()+BREAK_DURATION);
            }
        } else {
            boolean talent=num(a,heavy?"expertise_co_lethal_beam_1":"expertise_co_short_fuse_1")>0;
            boolean special=talent && (heavy || pair) && spend(a,heavy?1:3);
            if (!special && !spend(a,heavy?0:2)) return;
            move=special?(heavy?2:3):1;
            visual(a,d,element);
            int damage=heavy?(special?2100:2340):(special?56:30)+(num(d,"weak")==element?14:0);
            directHit(a,slot,damage);
            if (move==3 && pair) directHit(a,other,32);
        }
        put(a,"move",move);
        put(a,"casts"+move,num(a,"casts"+move)+1);
        // Fixed post-mitigation incoming practice damage, never applied to a player.
        setHealth(a,Math.max(1,getHealth(a)-(heavy?430:680)));
    }
    private static boolean wiped(obj_id a) throws InterruptedException {
        obj_id leader=ref(a,"leader"),g=ref(a,"group");
        if (num(a,"mode")==SOLO) return true;
        if (!utils.hasScriptVar(a,P+"group")) return valid(leader) && isPlayer(leader)
            && !isIdValid(getGroupObject(leader)) && isPlayerConnected(leader) && isDead(leader);
        if (!valid(g)) return false;
        obj_id[] members=getGroupMemberIds(g);
        if (members==null || members.length!=getGroupSize(g)) return false;
        int humans=0;
        for (obj_id p:members) {
            if (!valid(p)) return false; // Unknown never means dead.
            if (!isPlayer(p)) continue;
            if (!g.equals(getGroupObject(p)) || !isPlayerConnected(p) || !isDead(p)) return false;
            humans++;
        }
        return humans>0;
    }
    private static boolean recover(obj_id a,boolean clone) throws InterruptedException {
        if (clone && (!wiped(a) || !devSite() || !setLocation(a,ground(homeX(),homeZ())))) return false;
        if (!setPosture(a,POSTURE_UPRIGHT) || !setHealth(a,clone?getMaxHealth(a):getMaxHealth(a)/2)) return false;
        put(a,"down",0);
        put(a,clone?"clones":"revives",num(a,clone?"clones":"revives")+1);
        put(a,"move",0);
        put(a,"await",clone && num(a,"mode")!=SOLO?1:0);
        if (num(a,"mode")!=SOLO) put(a,"mode",ASSIST);
        if (!maintain(a)) put(a,"off",1);
        return true;
    }
    // Dev drill for a Medic using the actor's radial. Native player revive skips NPCs.
    private static void medic(obj_id a,obj_id p) throws InterruptedException {
        obj_id group=ref(a,"group");
        if (!usable(a,p) || num(a,"paused")!=0 || num(a,"down")==0 || !valid(group) ||
            !group.equals(getGroupObject(p)) || !hasSkill(p,"class_medic_phase2_05") ||
            getCalendarTime()<num(a,"medicReady")) return;
        if (recover(a,false)) put(a,"medicReady",getCalendarTime()+300);
    }
    private static boolean survival(obj_id a) throws InterruptedException {
        int now=getCalendarTime();
        if (num(a,"down")==0 && getHealth(a)<=1) {
            resetMotion(a);
            link(a,"pending",null);
            put(a,"down",now);
            setPosture(a,POSTURE_PRONE);
        }
        if (num(a,"down")!=0) {
            if (now-num(a,"down")>=6 && wiped(a)) recover(a,true);
            return false;
        }
        if (num(a,"await")!=0) {
            obj_id g=ref(a,"group");
            obj_id p=valid(g)?getGroupLeaderId(g):ref(a,"leader");
            if (!canLead(p) || (valid(g) && !g.equals(getGroupObject(p)))) return false;
            link(a,"leader",p);
            put(a,"await",0);
        }
        if (now>=num(a,"checkGear") && !maintain(a)) {put(a,"off",1);return false;}
        setAction(a,Math.min(getMaxAction(a),getAction(a)+800));
        if (getHealth(a)*100<=getMaxHealth(a)*60 && spend(a,6)) {
            setHealth(a,Math.min(getMaxHealth(a),getHealth(a)+3500));
            doAnimationAction(a,"heal_self");
            put(a,"move",7);
            return false;
        }
        return true;
    }

    private static void rangeStep(obj_id a) throws InterruptedException {
        int mode=num(a,"mode");
        obj_id leader=ref(a,"leader");
        if (mode!=SOLO && !retained(a,leader)) {
            // Re-read the leader on promotion. Never carry a focus target to a different leader.
            obj_id group=ref(a,"group");
            obj_id promoted=isIdValid(group)? getGroupLeaderId(group) : null;
            if (valid(leader) && isIdValid(group) && leader.equals(promoted) &&
                (isDead(leader) || isIncapacitated(leader))) {resetMotion(a);return;}
            if (!isIdValid(promoted) || promoted.equals(leader) || !canLead(promoted)
                || !group.equals(getGroupObject(promoted))) {release(a);return;}
            link(a,"leader",promoted);
            put(a,"mode",ASSIST);
            put(a,"override",0);
            resetMotion(a);
            return;
        }
        if (dist(a,homeX(),homeZ())>32) {put(a,"off",1);return;}
        if (num(a,"rest")>getCalendarTime()) {
            setHealth(a,Math.min(getMaxHealth(a),getHealth(a)+1000));
            return;
        }
        pulse(a,1); pulse(a,2);
        if (mode==SOLO && num(a,"patrol")<2) {
            int leg=num(a,"patrol");
            if (approach(a,homeX()-(leg==0?4:9),homeZ(),0.8f,false)) put(a,"patrol",leg+1);
            return;
        }
        if (num(a,"done1")+num(a,"done2")==2) {
            put(a,"rounds",num(a,"rounds")+1);
            put(a,"done1",0); put(a,"done2",0);
            put(a,"move",4);
            put(a,"recoveries",num(a,"recoveries")+1);
            put(a,"rest",getCalendarTime()+6);
            put(a,"patrol",0);
            if (mode==FOCUS_A || mode==FOCUS_B) put(a,"mode",ASSIST);
            resetMotion(a);
            return;
        }
        for(int i=1;i<=2;i++) {
            if (num(a,"done"+i)!=0) continue;
            obj_id old=ref(a,"target"+i);
            if (!usableTarget(a,old)) {
                if (utils.hasScriptVar(a,P+"target"+i)) {
                    removeTarget(a,i);
                    put(a,"loss",num(a,"loss")+1);
                    if (num(a,"loss")>3) {put(a,"off",1);return;}
                }
                if (!spawnTarget(a,i)) {put(a,"off",1);return;}
            }
        }
        if (mode==HOLD) {resetMotion(a);return;}
        if (mode!=SOLO) {
            location p=getLocation(leader);
            if (!approach(a,p.x,p.z,3,true)) return;
            if (mode==PASSIVE || mode==FOLLOW) return;
        }
        obj_id chosen=null;
        if (mode==ASSIST) {
            chosen=getIntendedTarget(leader);
            if (!isIdValid(chosen)) chosen=getTarget(leader);
            if (!usableTarget(a,chosen)) return;
        }
        int slot=0;
        float min=Float.MAX_VALUE;
        for(int i=1;i<=2;i++) {
            if ((mode==FOCUS_A && i!=1) || (mode==FOCUS_B && i!=2)) continue;
            obj_id d=ref(a,"target"+i);
            if (!usableTarget(a,d) || (mode==ASSIST && !d.equals(chosen)) || !canSee(a,d)) continue;
            float r=getDistance(a,d);
            if (r>=0 && r<min) {min=r;slot=i;}
        }
        if (slot!=0) {put(a,"blocked",0);engage(a,slot);}
        else if (mode==SOLO) {
            put(a,"blocked",num(a,"blocked")+1);
            if (num(a,"blocked")==3) {put(a,"patrol",0);resetMotion(a);}
            if (num(a,"blocked")>=6) put(a,"off",1);
        } else if (mode==FOCUS_A || mode==FOCUS_B) put(a,"mode",ASSIST);
    }
    private static String crewStop(obj_id a) throws InterruptedException {
        if (num(a,"off")!=0) return "Stop requested";
        if (!enabled()) return "Trial disabled";
        if (!registered(a)) return "Crew registration lost";
        if (num(a,"expiry")<=getCalendarTime()) return "Trial expired";
        if (isDead(a) || isIncapacitated(a) || getHealth(a)<=1) return "Down or incapacitated";
        if (!safe(a)) {
            if (hasScript(a,CREDIT)) return "Kill credit script attached";
            if (hasScript(a,"ai.ai")) return "Autonomous AI attached";
            if (!isolated(a)) return "Group or inventory isolation failed";
            return "Actor safety check failed";
        }
        if (!Skynet.member(a) || getLevel(a)!=90) return "Actor identity changed";
        if (!utils.hasScriptVar(a,factions.IGNORE_PLAYER)) factions.setIgnorePlayer(a);
        if (!fit(a,num(a,"element"))) return "Weapon check failed";
        if (num(a,"checkGear")<=getCalendarTime() && !maintain(a)) return "Equipment check failed";
        recoverAction(a);
        if (!CrewTravel.step(a)) return "Roster or travel guard";
        return num(a,"off")!=0?"Travel stopped":null;
    }
    public int ofCommandoTick(obj_id a,dictionary data) throws InterruptedException {
        if (data==null) return SCRIPT_CONTINUE;
        if (isIdValid(a) && exists(a) && !a.isAuthoritative()) {
            deferCrewTick(a,data);
            return SCRIPT_CONTINUE;
        }
        if (!marked(a,ACTOR) || data.getInt("seq")!=num(a,"sequence")) return SCRIPT_CONTINUE;
        if (CrewTravel.actor(a)) {
            String reason="Crew tick interrupted";
            try {
                reason=crewStop(a);
            } finally {
                if (reason!=null) {endReason(a,reason);retire(a);}
                if (marked(a,ACTOR) && !schedule(a,1)) {endReason(a,"Timer failed");retire(a);}
            }
            return SCRIPT_CONTINUE;
        }
        boolean queued=false;
        try {
            if (!rangeConfigured() || !enabled() || !safe(a) || !Skynet.member(a) || getLevel(a)!=90 || num(a,"expiry")<=getCalendarTime()
                || num(a,"off")!=0 || !fit(a,num(a,"element"))) return SCRIPT_CONTINUE;
            boolean paused=num(a,"paused")!=0;
            if (!paused && survival(a)) rangeStep(a);
            if (num(a,"off")==0) queued=schedule(a,paused?5:1);
        } finally {
            if (!queued) retire(a);
        }
        return SCRIPT_CONTINUE;
    }
    public int OnDestroy(obj_id self) throws InterruptedException {
        synchronized(qa_commando.class) {
            String scene=getCurrentSceneName();
            Set<obj_id> list=crews.get(scene);
            claims.remove(self);
            crewTicks.remove(self);
            if (list!=null && list.remove(self) && num(self,"reason")==0) crewEnd.put(scene,"Destroyed outside crew tick");
        }
        if (marked(self,ACTOR)) {removeTarget(self,1);removeTarget(self,2);}
        return SCRIPT_CONTINUE;
    }
}
