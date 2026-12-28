package script;

import java.util.Objects;
import java.util.function.Predicate;
import static script.World.get;

/** Engine signatures used by the compiled Dev scripts. This class is test-only. */
public class base_class {
    public static final int STATE_STUNNED=12, STATE_FROZEN=17;
    public static final int HEALTH=0, ACTION=2, POSTURE_UPRIGHT=0, POSTURE_PRONE=1;
    public static final int DAMAGE_ELEMENTAL_HEAT=32, DAMAGE_ELEMENTAL_COLD=64,
        DAMAGE_ELEMENTAL_ACID=128, DAMAGE_ELEMENTAL_ELECTRICAL=256;
    public static final int STATE_COMBAT=1, STATE_RIDING_MOUNT=27, STATE_MOUNTED_CREATURE=28;
    public static final int COMMAND_PRIORITY_DEFAULT=3, CEC_SUCCESS=0, CEC_SLOT_OCCUPIED=4,
        CEC_NO_SLOT=5, CEC_INVALID_ARRANGEMENT=6, CEC_NOT_FOUND=10;
    public static final int MSC_CREATURE_MOUNTABLE=0;
    public static int getState(obj_id id,int state) {
        if (state==STATE_STUNNED) return get(id).stunned?1:0;
        if (state==STATE_FROZEN) return get(id).frozen?1:0;
        if (state==STATE_COMBAT) return get(id).combat?1:0;
        if (state==STATE_RIDING_MOUNT) return isIdValid(getMountId(id))?1:0;
        if (state==STATE_MOUNTED_CREATURE) return isIdValid(getRiderId(id))?1:0;
        throw new AssertionError("unexpected state "+state);
    }
    public static boolean queueCommand(obj_id actor,int command,obj_id target,String params,int priority) {
        if (!"".equals(params) || priority!=COMMAND_PRIORITY_DEFAULT) throw new AssertionError("unexpected arguments");
        switch(command) {
            case 0x88505D58: return World.invite(actor,target);
            case 0xA99E6807:
                if (!isPlayer(target)) throw new AssertionError("missing expected inviter");
                return World.join(actor,target);
            case 0x5061D654: return World.leave(actor,target);
            default: throw new AssertionError("unexpected command "+command);
        }
    }
    public static boolean getMountsEnabled() {return true;}
    public static boolean queueClear(obj_id id) {
        if (!exists(id) || isPlayer(id) || !"object/creature/npc/base/of_rannik.iff".equals(get(id).template))
            throw new AssertionError("only clear Rannik's queue");
        return true;
    }
    public static boolean getMountsMultiSeaterEnabled() {return true;}
    public static obj_id getRiderId(obj_id id) {return get(id).driver;}
    public static obj_id getMountId(obj_id id) {return get(id).mount;}
    public static obj_id getOwner(obj_id id) {return get(id).master;}
    public static boolean isDisabled(obj_id id) {return get(id).disabled;}
    public static void setAttributeAttained(obj_id id,int attribute) {
        if (!World.privateBike(id) || attribute!=14) throw new AssertionError("expected private vehicle attribute");
        get(id).objVars.put("attrib.vehicle",1);
    }
    public static boolean setWaterModPercent(obj_id id,float value) {
        if (!World.privateBike(id) || !Float.isFinite(value)) throw new AssertionError("unexpected water modifier");
        get(id).waterModPercent=value;
        return true;
    }
    public static float getWaterModPercent(obj_id id) {return get(id).waterModPercent;}
    public static int couldPetBeMadeMountable(obj_id id) {
        return World.privateBike(id) && isInWorldCell(id) ? MSC_CREATURE_MOUNTABLE : 1;
    }
    public static boolean makePetMountable(obj_id id) {
        if (couldPetBeMadeMountable(id)!=MSC_CREATURE_MOUNTABLE || get(id).control!=id || get(id).mountable)
            throw new AssertionError("mount conversion requires a fresh self-controlled Swoop");
        if (World.rejectBike) return false;
        get(id).mountable=get(id).room=true;
        return true;
    }
    public static boolean doesMountHaveRoom(obj_id id) {
        if (!exists(id) || !get(id).room) return false;
        if (World.privateBike(id)) return get(id).mountable && get(id).driver==null;
        for (int i=1;i<=Math.min(7,get(id).passengerSeats);i++)
            if (!isIdValid(getObjectInSlot(id,"rider"+i))) return true;
        return false;
    }
    public static int canPutInSlot(obj_id rider,obj_id mount,String slot) {
        if (!exists(rider) || !exists(mount)) return CEC_NOT_FOUND;
        if (!get(rider).riderSlots) return CEC_INVALID_ARRANGEMENT;
        if ("rider".equals(slot) && World.privateBike(mount))
            return doesMountHaveRoom(mount)?CEC_SUCCESS:CEC_SLOT_OCCUPIED;
        if (!slot.matches("rider[1-7]") || slot.charAt(5)-'0'>get(mount).passengerSeats)
            return CEC_NO_SLOT;
        return get(mount).room && !isIdValid(getObjectInSlot(mount,slot))?CEC_SUCCESS:CEC_SLOT_OCCUPIED;
    }
    public static boolean mountCreature(obj_id rider,obj_id mount) {
        World.mounts++;
        boolean driving=World.privateBike(mount);
        if (isPlayer(rider) || (!driving && !isPlayer(getRiderId(mount))))
            throw new AssertionError("expected bot passenger and human driver");
        if (World.rejectMount || !rider.isAuthoritative() || !mount.isAuthoritative()
            || !isInWorldCell(rider) || !isInWorldCell(mount) || getMountId(rider)!=null
            || isDisabled(mount) || !doesMountHaveRoom(mount)) return false;
        if (driving) {
            World.Entity actor=get(rider),bike=get(mount);
            if (!"object/creature/npc/base/of_rannik.iff".equals(actor.template) || actor.persisted ||
                actor.container!=null || bike.control!=mount || bike.passengerSeats!=0 ||
                !hasObjVar(mount,"ai.pet.trainedMount") || canPutInSlot(rider,mount,"rider")!=CEC_SUCCESS)
                throw new AssertionError("unsafe private driver");
            actor.mount=actor.container=mount;
            actor.slot="rider";
            actor.destination=null;
            bike.driver=rider;
            bike.pos=getLocation(rider);
            return true;
        }
        for (int i=1;i<=7;i++) {
            String slot="rider"+i;
            if (canPutInSlot(rider,mount,slot)!=CEC_SUCCESS) continue;
            World.Entity e=get(rider);
            e.mount=e.container=mount; e.slot=slot; e.destination=null; e.pos=getLocation(mount);
            return true;
        }
        return false;
    }
    public static void dismountCreature(obj_id rider) {
        World.dismounts++;
        obj_id v=getMountId(rider);
        if (World.privateBike(v) && get(v).driver==rider && !isPlayer(rider)
            && get(rider).container==v && "rider".equals(get(rider).slot)) {
            if (get(v).control!=v || World.entities.values().stream().anyMatch(e ->
                e.id!=rider && (e.mount==v || (e.container==v && e.slot.startsWith("rider")))))
                throw new AssertionError("cannot eject other riders");
            World.unseat(get(rider));
            return;
        }
        if (isPlayer(rider) || !get(rider).slot.matches("rider[1-7]"))
            throw new AssertionError("dismount restricted to bot passengers");
        World.unseat(get(rider));
    }
    public static obj_id getMaster(obj_id p) {return get(p).master;}
    public static obj_id[] getGroupMemberIds(obj_id g) {
        return World.entities.values().stream().filter(e->e.group==g).map(e->e.id).toArray(obj_id[]::new);
    }
    public static int getGroupSize(obj_id g) {return getGroupMemberIds(g).length;}
    public static int getPCGroupSize(obj_id g) {
        return (int)World.entities.values().stream().filter(e->e.group==g && e.player).count();
    }
    public static boolean hasSkill(obj_id p,String skill) {return get(p).skills.contains(skill);}
    public static boolean setPosture(obj_id a,int posture) {get(a).posture=posture;return true;}
    public static boolean setLocation(obj_id a,location l) {
        get(a).relocations++;
        // Relocating a seated driver returned success but left the pair in place on Dev.
        if (World.privateBike(get(a).mount)) return true;
        get(a).pos=new location(l);
        return true;
    }
    public static int getHealth(obj_id a){return get(a).health;}
    public static int getMaxHealth(obj_id a){return get(a).maxHealth;}
    public static int getAction(obj_id a){return get(a).action;}
    public static float getRegenRate(obj_id a,int attr) {
        if (attr!=2 || get(a).player) throw new AssertionError("unexpected regeneration target");
        return get(a).actionRate;
    }
    public static void setRegenRate(obj_id a,int attr,float rate) {
        if (attr!=2 || get(a).player || rate!=0f) throw new AssertionError("unexpected regeneration change");
        get(a).actionRate=rate;
    }
    public static int getMaxAction(obj_id a){return get(a).maxAction;}
    public static boolean setMaxAttrib(obj_id a,int attr,int amount) {
        if(attr==0)get(a).maxHealth=amount;else if (attr==2)get(a).maxAction=amount;else return false;
        return true;
    }
    public static boolean setHealth(obj_id a,int hp){get(a).health=hp;return true;}
    public static boolean setAction(obj_id a,int ap){get(a).action=ap;return true;}
    public static void doAnimationAction(obj_id a,String s) {get(a).messages.add(s);}
    // Exercise the admission preflight with one synthetic route only.
    public static int dataTableGetNumRows(String db) {
        return db.equals(script.library.instance.INSTANCE_DATATABLE) ? 1 : 0;
    }
    public static String dataTableGetString(String db,int row,String col) {
        if (dataTableGetNumRows(db)!=1 || row!=0) throw new AssertionError("No test fixture for "+db);
        if ("dungeon".equals(col)) return "training_route";
        if ("key_required".equals(col)) return "training_key";
        throw new AssertionError("Bad column "+col);
    }
    public static boolean isValidLocation(location p) { return !World.noLanding && Float.isFinite(p.y); }
    public static boolean isBelowWater(location p) { return "true".equals(World.config.get("wet")); }
    public static obj_id getPlayerIdFromFirstName(String name) { return World.nameMatch; }
    public static float getFloatObjVar(obj_id id,String key) {return ((Number)get(id).objVars.get(key)).floatValue();}
    public static final int SCRIPT_OVERRIDE=0, SCRIPT_CONTINUE=1, SCRIPT_DEFAULT=2;
    public static String getCurrentSceneName() { return World.scene; }
    public static String getConfigSetting(String section,String key) { return World.config.get(section+"."+key); }
    public static int getStringCrc(String name) { return name.hashCode(); }
    public static float getCommandMaxRange(int crc) {
        for (String name:new String[]{"aiinvite","aifollow","aiguard","aiholdfire","aistatus","aidismiss","airecall","aiattack"})
            if (crc==getStringCrc(name)) return 0f;
        return -1f;
    }
    public static int getGameTime() { return (int)World.now; }
    public static int getCalendarTime() { return (int)World.now; }
    public static boolean isIdValid(obj_id id) { return id!=null && id.getValue()!=0 && get(id)!=null; }
    public static boolean exists(obj_id id) { return get(id)!=null; }
    public static boolean isInWorld(obj_id id) { return exists(id) && get(id).inWorld; }
    public static boolean isInWorldCell(obj_id id) {
        return isInWorld(id) && !isIdValid(get(id).pos.cell);
    }
    public static boolean isPlayer(obj_id id) { return exists(id) && get(id).player; }
    public static boolean isPlayerConnected(obj_id id) { return isPlayer(id) && get(id).connected; }
    public static boolean isMob(obj_id id) { return exists(id) && get(id).mob; }
    public static boolean isTangible(obj_id id) {return exists(id);}
    public static int getHitpoints(obj_id id) {return get(id).health;}
    public static int getMaxHitpoints(obj_id id) {return get(id).maxHealth;}
    public static int pvpGetAlignedFaction(obj_id id) {return get(id).faction;}
    public static obj_id getObjIdObjVar(obj_id id,String key) {return (obj_id)get(id).objVars.get(key);}
    public static String getStringObjVar(obj_id id,String key) {return (String)get(id).objVars.get(key);}
    public static obj_id[] getHateList(obj_id id) {return (obj_id[])get(id).vars.get("hateList");}
    public static obj_id getHateTarget(obj_id id) {return (obj_id)get(id).vars.get("hateTarget");}
    public static float getHate(obj_id id,obj_id enemy) {return ((Number)get(id).vars.getOrDefault("hate",0)).floatValue();}
    public static boolean isDead(obj_id id) { return exists(id) && !get(id).alive; }
    public static boolean isIncapacitated(obj_id id) { return exists(id) && get(id).incapacitated; }
    public static obj_id getGroupObject(obj_id id) { return exists(id) ? get(id).group : null; }
    public static obj_id getGroupLeaderId(obj_id id) { return exists(id) ? get(id).leader : null; }
    public static obj_id getIntendedTarget(obj_id id) { return exists(id) ? get(id).intended : null; }
    public static obj_id getTarget(obj_id id) { return exists(id) ? get(id).target : null; }
    public static boolean isOnHateList(obj_id id,obj_id target) { return exists(id) && get(id).target==target; }
    public static boolean pvpCanAttack(obj_id id,obj_id target) {
        return exists(id) && exists(target) && get(target).attackable && !get(target).vars.containsKey("deny."+id);
    }
    public static obj_id[] pvpGetTargetsInRange(obj_id attacker,obj_id center,float range) {
        // A fixture may supply even stale, duplicate or unsafe results. The crew must filter them.
        if (get(center).vars.containsKey("splash")) {
            obj_id[] supplied=(obj_id[])get(center).vars.get("splash");
            return supplied==null?null:supplied.clone();
        }
        return nearby(getLocation(center),range,e -> e.mob && e.id!=attacker && pvpCanAttack(attacker,e.id));
    }
    public static boolean pvpWouldAttackCauseAlignedEnemyFlag(obj_id id,obj_id target) {
        return get(target).restricted;
    }
    public static int getWeaponType(obj_id id) {
        return exists(id)?(int)get(id).vars.getOrDefault("nativeWeaponType",1):0;
    }
    public static int getEnhancedSkillStatisticModifierUncapped(obj_id id,String name) {
        return get(id).bonuses.getOrDefault(name,0)+get(id).wornMods.getOrDefault(name,0);
    }

    public static location getLocation(obj_id id) { return exists(id) ? new location(get(id).pos) : null; }
    public static location getWorldLocation(obj_id id) {
        location p=getLocation(id);
        if (p==null || !isIdValid(p.cell)) return p;
        location building=getLocation(getContainedBy(p.cell));
        return building==null ? null : new location(building.x+p.x,building.y+p.y,building.z+p.z,p.area);
    }
    public static boolean isValidInteriorLocation(location p) {
        return p!=null && getCellName(p.cell)!=null && !World.noLanding &&
            Float.isFinite(p.x) && Float.isFinite(p.y) && Float.isFinite(p.z);
    }
    public static float getHeightAtLocation(float x,float z) { return World.height; }
    public static float getDistance(obj_id a,obj_id b) {
        return World.config.containsKey("openPortal") ? getDistance(getWorldLocation(a),getWorldLocation(b))
            : getDistance(getLocation(a),getLocation(b));
    }
    public static float getDistance(obj_id a,location b) { return getDistance(getLocation(a),b); }
    public static float getDistance(location a,location b) {
        if (a==null || b==null || !Objects.equals(a.area,b.area)) return -1;
        if (a.cell!=b.cell && (isIdValid(a.cell) || isIdValid(b.cell))) return -1;
        float dx=a.x-b.x, dy=a.y-b.y, dz=a.z-b.z;
        return (float)Math.sqrt(dx*dx+dy*dy+dz*dz);
    }
    private static obj_id[] nearby(location pos,float range,Predicate<World.Entity> filter) {
        return World.entities.values().stream().filter(e -> {
            float distance=getDistance(e.pos,pos);
            return e.inWorld && distance>=0 && distance<=range;
        })
            .filter(filter).map(e -> e.id).toArray(obj_id[]::new);
    }
    public static obj_id[] getObjectsInRange(location pos,float range) { return nearby(pos,range,e -> true); }
    public static obj_id[] getNPCsInRange(location pos,float range) { return nearby(pos,range,e -> e.mob && !e.player); }
    public static obj_id[] getPlayerCreaturesInRange(location pos,float range) { return nearby(pos,range,e -> e.player); }
    public static obj_id[] getObjectsInRange(obj_id id,float range) { return getObjectsInRange(getLocation(id),range); }
    public static obj_id[] getNPCsInRange(obj_id id,float range) { return getNPCsInRange(getLocation(id),range); }
    public static obj_id[] getPlayerCreaturesInRange(obj_id id,float range) { return getPlayerCreaturesInRange(getLocation(id),range); }

    public static obj_id createObject(String template,location pos) { return World.create(template,pos); }
    public static obj_id createObject(String template,obj_id owner,String slot) {
        if (!exists(owner)) return null;
        obj_id id=World.spawn(template,get(owner).pos);
        get(id).container=owner; get(id).inWorld=false;
        get(id).slot=slot.isEmpty() && template.startsWith("object/weapon/")?"hold_r":slot;
        return id;
    }
    public static obj_id getObjectInSlot(obj_id owner,String slot) {
        if ("rider".equals(slot) && exists(owner)) return get(owner).driver;
        return World.entities.values().stream().filter(e -> owner==e.container && slot.equals(e.slot))
            .map(e->e.id).findFirst().orElse(null);
    }
    public static int getNumItemsIn(obj_id id) {
        return (int)World.entities.values().stream().filter(e -> e.container==id).count();
    }
    public static obj_id getHeldWeapon(obj_id id) {return getObjectInSlot(id,"hold_r");}
    public static void setBaseWalkSpeed(obj_id id,float speed) {get(id).walkSpeed=speed;}
    public static void setBaseRunSpeed(obj_id id,float speed) {get(id).runSpeed=speed;}
    public static float getBaseWalkSpeed(obj_id id) {return get(id).walkSpeed;}
    public static float getBaseRunSpeed(obj_id id) {return get(id).runSpeed;}
    public static boolean destroyObject(obj_id id) {
        if (exists(id) && "object/creature/npc/base/of_rannik.iff".equals(get(id).template)
            && (isIdValid(get(id).group) || isIdValid(get(id).mount)))
            throw new AssertionError("cannot destroy a crew actor before leaving vehicle and group");
        if (exists(id) && (get(id).template.startsWith("object/mobile/vehicle/") || get(id).privateBike)) {
            if (!World.privateBike(id) || get(id).driver!=null || get(id).container!=null ||
                World.entities.values().stream().anyMatch(e->e.mount==id || e.container==id))
                throw new AssertionError("cannot destroy an occupied, foreign or player vehicle");
        }
        if (exists(id) && ("inventory".equals(get(id).slot) || "mission_bag".equals(get(id).slot))) World.removedBags++;
        if (World.entities.remove(id)==null) return false;
        for (World.Entity e:new java.util.ArrayList<>(World.entities.values()))
            if (e.container==id) destroyObject(e.id);
        World.events.removeIf(event -> event.receiver==id);
        return true;
    }
    public static String getTemplateName(obj_id id) { return exists(id) ? get(id).template : null; }
    public static boolean isObjectPersisted(obj_id id) { return exists(id) && get(id).persisted; }
    public static obj_id getContainedBy(obj_id id) { return exists(id) ? get(id).container : null; }
    public static obj_id getCellId(obj_id id,String name) {
        return exists(id) ? get(id).cells.get(name) : null;
    }
    public static String getCellName(obj_id cell) {
        obj_id building=getContainedBy(cell);
        if (!exists(building)) return null;
        for (String key:get(building).cells.keySet())
            if (cell.equals(getCellId(building,key))) return key;
        return null;
    }
    public static boolean permissionsIsAllowed(obj_id target,obj_id who) {
        if (!exists(who) || !get(who).mob) return false;
        if (target==null || target==obj_id.NULL_ID) return true;
        if (!exists(target)) return false;
        World.Entity area=get(target);
        if (area.cells.isEmpty() && getCellName(target)==null) return false;
        return area.permissionsPublic ? !area.banned.contains(who) : area.allowed.contains(who);
    }
    public static boolean equip(obj_id weapon,obj_id owner) { return equip(weapon,owner,""); }
    public static boolean equip(obj_id item,obj_id owner,String slot) {
        if (slot.isEmpty()) slot="hold_r";
        if (!exists(owner) || !exists(item) || get(owner).player || slot.equals(World.refuseSlot)) return false;
        if (getObjectInSlot(owner,slot)!=null || get(item).container!=getObjectInSlot(owner,"inventory")) return false;
        get(item).container=owner; get(item).inWorld=false; get(item).slot=slot;
        get(item).bonuses.forEach((key,value)->get(owner).wornMods.merge(key,value,Integer::sum));
        return !"hold_r".equals(slot) || setCurrentWeapon(owner,item);
    }
    public static int getSkillModSockets(obj_id item) {return get(item).sockets;}
    public static boolean setSkillModSockets(obj_id item,int n) {
        World.Entity e=get(item);
        if (n==0 && e.sockets==1 && e.bonuses.size()==3) e.consumed++;
        else if (n!=1 || e.sockets!=0 || !e.bonuses.isEmpty()) return false;
        e.sockets=n;
        return true;
    }
    public static int getSkillModBonus(obj_id item,String key) {return get(item).bonuses.getOrDefault(key,0);}
    public static dictionary getSkillModBonuses(obj_id item) {return new dictionary(get(item).bonuses);}
    public static boolean setSkillModBonus(obj_id item,String key,int n) {
        World.Entity e=get(item);
        if (e.persisted || e.player || e.mob || !"inventory".equals(get(e.container).slot) ||
            e.bonuses.size()>=3 || e.bonuses.containsKey(key)) throw new AssertionError("invalid attachment target");
        e.bonuses.put(key,Math.min(n,World.bonusLimit));
        return true;
    }
    public static String getStaticItemName(obj_id id) {return get(id).staticName;}
    public static void setStaticItemName(obj_id id,String name) {get(id).staticName=name;}
    public static void setStaticItemVersion(obj_id id,int n) {get(id).staticVersion=n;}
    public static boolean setCurrentWeapon(obj_id id,obj_id weapon) { get(id).weapon=weapon; return true; }
    public static obj_id getCurrentWeapon(obj_id id) { return exists(id) ? get(id).weapon : null; }
    public static int getLevel(obj_id id) { return get(id).level; }
    public static boolean setLevel(obj_id id,int level) { get(id).level=level; return true; }
    public static int getWeaponElementalType(obj_id id) { return get(id).element; }
    public static int getWeaponElementalValue(obj_id id) { return get(id).elementValue; }
    public static boolean setWeaponElementalDamage(obj_id id,int type,int value) {
        get(id).element=type; get(id).elementValue=value; return true;
    }
    public static boolean hasScript(obj_id id,String name) { return exists(id) && get(id).scripts.contains(name); }
    public static int attachScript(obj_id id,String name) { return World.attach(id,name); }
    public static boolean detachScript(obj_id id,String name) { return World.detach(id,name); }
    public static boolean setInvulnerable(obj_id id,boolean value) { get(id).invulnerable=value; return true; }
    public static boolean isInvulnerable(obj_id id) { return exists(id) && get(id).invulnerable; }
    public static void pvpSetAttackableOverride(obj_id id,boolean value) { get(id).attackable=value; }
    public static void setWantSawAttackTriggers(obj_id id,boolean value) { get(id).sawAttack=value; }
    public static boolean setObjVar(obj_id id,String key,int value) { get(id).objVars.put(key,value); return true; }
    public static boolean hasObjVar(obj_id id,String key) { return exists(id) && get(id).objVars.containsKey(key); }
    public static int getIntObjVar(obj_id id,String key) { return (int)get(id).objVars.getOrDefault(key,0); }
    public static boolean setName(obj_id id,String name) { get(id).name=name; return true; }
    public static boolean setHibernationDelay(obj_id id,float delay) {
        if ((!World.privateBike(id) && !"object/creature/npc/base/of_rannik.iff".equals(get(id).template))
            || isPlayer(id) || !Float.isFinite(delay) || delay<0)
            throw new AssertionError("unexpected hibernation change");
        get(id).hibernationDelay=delay;
        return true;
    }
    public static boolean follow(obj_id id,obj_id target,float near,float far) {
        World.Entity actor=get(id);
        if (isPlayer(id) || !World.privateBike(actor.mount) || get(actor.mount).driver!=id ||
            !Float.isFinite(near) || !Float.isFinite(far) || near<0 || near>far)
            throw new AssertionError("expected a private driver and valid following distances");
        if (!isInWorld(target) || id==target || actor.mount==target || getDistance(id,target)<0) return false;
        if (actor.followTarget!=target) actor.closing=false;
        actor.followTarget=target;
        actor.followNear=near; actor.followFar=far; actor.destination=null;
        return true;
    }
    public static void stop(obj_id id) {
        get(id).destination=null;
        get(id).followTarget=null;
        get(id).closing=false;
    }
    public static void setMovementWalk(obj_id id) { get(id).running=false; }
    public static void setMovementRun(obj_id id) { get(id).running=true; }
    public static void pathTo(obj_id id,location pos) {
        stop(id);
        get(id).routes.add(new location(pos));
        get(id).destination=new location(pos);
    }
    public static boolean faceTo(obj_id id,obj_id target) { get(id).facing=target; return true; }
    public static boolean canSee(obj_id id,obj_id target) {
        return exists(id) && exists(target) && get(target).visible && get(id).visible && getDistance(id,target)>=0;
    }
    public static boolean canSee(obj_id id,location pos) { return exists(id) && get(id).visible && getDistance(id,pos)>=0; }
    public static boolean createClientProjectileObjectToObject(obj_id client,String template,obj_id source,String from,
            obj_id target,String to,float speed,float expiration,boolean trail,int r,int g,int b,int a) {
        World.Shot shot=new World.Shot();
        shot.time=World.now; shot.client=client; shot.template=template;
        shot.source=source; shot.sourceHardpoint=from; shot.target=target; shot.targetHardpoint=to;
        shot.speed=speed; shot.expiration=expiration; shot.trail=trail;
        shot.r=r; shot.g=g; shot.b=b; shot.a=a;
        return World.shots.add(shot);
    }
    public static void sendSystemMessage(obj_id player,String text,String channel) { get(player).messages.add(text); }
    public static boolean messageTo(obj_id receiver,String method,dictionary params,float delay,boolean persistent) {
        return World.schedule(receiver,method,params,delay);
    }
    public static boolean forceCloseSUIPage(int pid) { return World.pages.values().removeIf(page -> page.id==pid); }
}
