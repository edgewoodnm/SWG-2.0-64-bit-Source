package script.old_flurry;
import script.*;
import static script.World.*;
import java.util.*;

public class RangeTest {
    static final qa_commando api=new qa_commando();
    static final String P="of.range.v1.",MARKER=RANGE_MARKER;
    static obj_id a;
    static int checks;
    static void check(boolean ok,String why) {
        if(!ok) throw new AssertionError(why+" time="+now+" actor="+(a!=null&&get(a)!=null?"present":"gone"));
        checks++;
    }
    static int n(String key) {return (int)get(a).vars.getOrDefault(P+key,0);}
    static obj_id ref(String key) {return (obj_id)get(a).vars.get(P+key);}
    static obj_id named(String name) {
        return entities.values().stream().filter(e->e.name.equals(name)).findFirst().orElseThrow().id;
    }
    static void setup(String mode) throws Exception {
        reset();
        spawn(MARKER,RANGE_X-16,RANGE_Z+9);
        check(api.inspect(mode).startsWith("Started"),"start");
        a=named("[AI] Rannik <SKYNT>");
        check(Skynet.member(a) && api.inspect("status").contains("Skynet | PvE only"),"shared guild on "+mode);
        check(get(a).level==90 && !get(a).player && !get(a).persisted && !get(a).invulnerable,"vulnerable NPC");
        check(!get(a).scripts.contains("systems.combat.credit_for_kills") && (int)get(a).objVars.get("denyLoot")==1,"loot guard");
        check(ref("gear")==get(a).weapon && get(ref("gear")).container==a && get(ref("gear")).element==32,"loadout");
        check(api.inspect("heavy").equals("Already running"),"one trial");
    }
    static void order(obj_id p,int row) throws Exception {
        api.OnObjectMenuSelect(a,p,menu_info_types.ITEM_USE);
        check(pages.containsKey(p) && pages.get(p).options.length==14,"open orders");
        reply(p,row,true);
    }
    static void guild() throws Exception {
        setup("heavy");
        check(Skynet.TAG.length()<=5 && Skynet.label("Scout").equals("[AI] Scout <SKYNT>"),"guild tag for future roles");
        obj_id human=player(91,RANGE_X,RANGE_Z);
        get(human).name=get(a).name;
        check(!Skynet.member(human) && !Skynet.enroll(human,"Scout") && !Skynet.independentNpc(human)
                && get(human).vars.isEmpty(),"a label cannot grant membership or change a player");
        check(!Skynet.enroll(a,"Scout") && !Skynet.independentNpc(a),"already affiliated");
        order(human,0);
        advance(1);
        obj_id d=ref("target1");
        check(!Skynet.member(d) && Skynet.independentNpc(d),"range target outside guild");
        get(d).master=human;
        check(!Skynet.enroll(d,"Scout") && !Skynet.independentNpc(d),"controlled object excluded");
        api.inspect("off");
        check(get(d)!=null && get(human)!=null && !Skynet.member(a),"off preserves players and pets");
        System.out.println("PASS Skynet <SKYNT> bot affiliation, display and player isolation");
    }
    static void bounds() throws Exception {
        reset();
        check(api.inspect("heavy").equals("Dev site unavailable"),"no marker");
        spawn(MARKER,RANGE_X-16,RANGE_Z+9);
        for(String key:new String[]{"GameServer.rannikRangeX","GameServer.rannikRangeZ"}) {
            String original=config.remove(key);
            check(api.inspect("crew").equals("Dev site unavailable"),"missing range coordinate");
            for(String invalid:new String[]{"","NaN","1.5","-8101","8101","2147483648"}) {
                config.put(key,invalid);
                check(api.inspect("crew").equals("Dev site unavailable"),"malformed or out-of-range coordinate");
            }
            config.put(key,original);
        }
        config.remove("GameServer.rannikRangeMarker");
        check(api.inspect("crew").equals("Dev site unavailable"),"marker setting required");
        config.put("GameServer.rannikRangeMarker",MARKER);
        config.put("wet","true");
        check(api.inspect("crew").equals("Dev site unavailable"),"dry ground required");
        config.remove("wet");
        check(entities.size()==1 && events.isEmpty(),"failed practice starts leave no actors or timers");
        scene="naboo";
        check(api.inspect("heavy").startsWith("Wrong"),"world");
        scene="tatooine";
        height=7;
        check(api.inspect("heavy").equals("Dev site unavailable"),"terrain");
        height=5;
        check(api.inspect("launch 0 0").equals("Unknown action"),"closed command set");
        setup("heavy");
        advance(15);
        config.remove("GameServer.enableRannikTrial");
        advance(9);
        check(entities.size()==1 && events.isEmpty(),"disable cleans");
        setup("heavy");
        advance(1805);
        check(entities.size()==1 && events.isEmpty(),"TTL");
        System.out.println("PASS scene, terrain, marker, command allowlist, singleton, shutdown and timed expiry");
    }
    static void patrol(String build) throws Exception {
        setup(build);
        boolean heavy=build.equals("heavy");
        int spent=heavy?45:17;
        check(n("points")==spent && n("expertise_co_"+(heavy?"diagnostic_armor_1":"short_fuse_1"))==spent,"branch end");
        if (heavy) check(n("expertise_co_lethal_beam_1")==20 && n("expertise_co_enhanced_fuel_cans_4")==25,"Assault before defense");
        check(n("expertise_co_"+(heavy?"short_fuse_1":"lethal_beam_1"))==0,"exclusive builds");
        int[] clock=new int[8],uses=new int[8], delays={3,12,3,15,2,2,12,13};
        Set<Integer> loaded=new HashSet<>();
        for(int i=0;i<140;i++){
            advance(1);
            for (int k=0;k<8;k++) if(n("uses"+k)!=uses[k]) {
                int channel=k==5?4:k;
                check(++uses[k]==n("uses"+k) && n("cast")==k+1,"one ability");
                check(now>=clock[channel],"shared and individual timers");
                clock[channel]=(int)now+delays[k];
                check(k==6 || heavy==(k!=2 && k!=3),"weapon eligibility");
            }
            loaded.add(get(ref("gear")).element);
            check(events.size()<=3,"bounded timers");
            check(entities.size()<=21,"bounded objects");
        }
        check(n("rounds")>=3 && n("wins")>=6 && n("recoveries")>0,"autonomous loops");
        check(loaded.equals(Set.of(32,64,128,256)),"all elements");
        check(build.equals("heavy")?n("casts2")>0 && n("casts3")==0:n("casts3")>0 && n("casts2")==0,"build locks");
        check(shots.isEmpty(),"no audience, no effects");
        System.out.println("PASS unattended "+build+" after 140 seconds | "+api.inspect("status"));
        api.inspect("off");
        check(entities.size()==1 && events.isEmpty(),"manual stop");
    }
    static void solo() throws Exception {
        setup("heavy");
        obj_id p=player(20,RANGE_X,RANGE_Z);
        order(p,0);
        check(ref("leader")==p && ref("group")==null,"solo request");
        order(p,2);
        move(p,RANGE_X-26,RANGE_Z);
        advance(2);
        check(ref("leader")==null && n("mode")==0,"outside leash");
        move(p,RANGE_X-2,RANGE_Z);
        order(p,0);
        get(p).incapacitated=true;
        advance(1);
        check(n("mode")==0,"incapacitation");
        get(p).incapacitated=false;
        order(p,0);
        group(p);
        advance(1);
        check(n("mode")==0,"group changed");
        advance(48);
        check(n("rounds")>0,"resumes practice");
        api.inspect("off");
        System.out.println("PASS solo escort, leash, incapacitation, group change and independent return");
    }
    static void commands() throws Exception {
        setup("grenadier");
        obj_id leader=player(11,RANGE_X,RANGE_Z), peer=player(12,RANGE_X,RANGE_Z);
        obj_id grp=group(leader,peer);
        order(peer,0);
        check(n("mode")==0,"nonleader denied");
        api.OnObjectMenuSelect(a,leader,menu_info_types.ITEM_USE);
        reply(leader,0,false);
        check(n("mode")==0,"cancel");
        api.OnObjectMenuSelect(a,leader,menu_info_types.ITEM_USE);
        move(leader,RANGE_X-476,RANGE_Z-51);
        reply(leader,0,true);
        check(n("mode")==0,"range recheck");
        move(leader,RANGE_X,RANGE_Z);
        order(leader,0);
        check(ref("leader")==leader && get(a).group==null && get(leader).group==grp,"link without slot");
        order(peer,7);
        check(ref("leader")==leader,"dismiss protection");
        move(leader,RANGE_X-9,RANGE_Z);
        advance(4);
        check(get(a).pos.x<RANGE_X-5 && shots.isEmpty(),"follow");
        order(leader,2);
        float x=get(a).pos.x;
        move(leader,RANGE_X-2,RANGE_Z); // Beyond the three-metre follow deadband.
        advance(4);
        check(get(a).pos.x==x,"hold");
        order(leader,4);
        advance(4);
        check(get(a).pos.x>RANGE_X-6 && shots.isEmpty(),"passive follow");
        for(int i=1;i<=4;i++) {
            order(leader,8+i);
            check(get(ref("gear")).element==(16<<i),"manual element");
        }
        order(leader,8);
        check(n("override")==0,"auto element");
        obj_id fake=spawn("object/mobile/tcg_target_dummy.iff",RANGE_X-13,RANGE_Z+2);
        order(leader,3);
        for(obj_id bad:new obj_id[]{peer,leader,fake,a}) {
            get(leader).intended=bad;
            advance(4);
            check(shots.isEmpty(),"foreign target");
        }
        obj_id d=ref("target2");
        get(leader).intended=d;
        get(d).visible=false;
        advance(4);
        check(shots.isEmpty(),"no line of sight");
        get(d).visible=true;
        advance(1);
        check(shots.size()==1 && shots.get(0).target==d,"assist");
        order(leader,5);
        advance(1);
        check(shots.size()==2 && shots.get(1).target!=d,"focus and cooldown");
        check(n("uses2")==1 && n("uses3")==1,"independent grenade and rifle timers");
        check(get(fake)!=null && get(fake).vars.isEmpty(),"no bystanders");
        get(grp).leader=peer;
        advance(1);
        check(n("mode")==3 && ref("leader")==peer,"promotion restores follow and assist");
        order(leader,7);
        check(ref("leader")==peer,"former leader cannot dismiss");
        order(peer,7);
        check(n("mode")==0,"dismiss");
        order(peer,0);
        get(peer).connected=false;
        advance(2);
        check(n("mode")==0 && get(a).group==null,"logout");
        api.inspect("off");
        check(get(fake)!=null && get(leader).group==grp && get(peer).group==grp,"preserve group and unrelated actor");
        System.out.println("PASS requester validation, escort, hold, passive, assist, focus, dismissal, line of sight, cooldown and rewards isolation");
    }
    static void helperOnly() throws Exception {
        setup("grenadier");
        obj_id w=ref("gear");
        check(removedBags==2 && base_class.getNumItemsIn(a)==17 && base_class.getHeldWeapon(a)==w,"equipped gear only");
        check(base_class.getObjectInSlot(a,"inventory")==null && base_class.getObjectInSlot(a,"mission_bag")==null,"no inventory");
        obj_id leader=player(31,RANGE_X,RANGE_Z), ally=player(32,RANGE_X,RANGE_Z);
        obj_id g=group(leader,ally);
        obj_id loot=base_class.createObject("object/tangible/test_loot.iff",ally,"test");
        get(loot).persisted=true;
        get(g).objVars.put("nextLooter",ally);
        get(leader).objVars.put("credits",600);
        check(api.OnAboutToReceiveItem(a,ally,ally,loot)==base_class.SCRIPT_OVERRIDE,"no gifts");
        check(api.OnAboutToLoseItem(a,leader,leader,w)==base_class.SCRIPT_OVERRIDE,"no taking equipment");
        check(api.OnAboutToBeTransferred(w,leader,leader)==base_class.SCRIPT_OVERRIDE,"weapon stays bound");
        check(api.OnAboutToReceiveItem(leader,ally,ally,loot)==base_class.SCRIPT_CONTINUE,"players unaffected");
        order(leader,0);
        check(n("mode")==3 && api.inspect("status").contains("Follow + Assist"),"default order");
        move(leader,RANGE_X-9,RANGE_Z);
        advance(4);
        check(shots.isEmpty() && get(a).pos.x<RANGE_X-5 && removedBags==6,"close distance, no target");
        obj_id first=ref("target1"), second=ref("target2");
        get(leader).intended=first;
        advance(1);
        check(shots.size()==1 && shots.get(0).target==first,"automatic assist");
        get(leader).intended=second;
        advance(3);
        check(shots.size()==2 && shots.get(1).target==second,"target switch");
        get(leader).intended=null;
        advance(8);
        check(shots.size()==2,"cleared target");
        get(ally).intended=first;
        advance(3);
        check(shots.size()==2,"ignore nonleader");
        get(g).leader=ally;
        advance(5);
        check(ref("leader")==ally && shots.size()>=3 && shots.get(2).target==first,"assist promoted leader");
        check(get(a).group==null && get(g).objVars.get("nextLooter")==ally && get(loot).container==ally &&
            (int)get(leader).objVars.get("credits")==600,"no group slot, credits or loot changes");
        get(a).group=g;
        advance(2);
        check(get(a)==null && get(loot).container==ally && get(leader).group==g,"unexpected roster admission stops trial");
        setup("heavy");
        get(a).objVars.remove("denyLoot");advance(2);
        check(get(a)==null,"missing loot guard");
        setup("heavy");
        get(ref("gear")).slot="back";advance(2);
        check(get(a)==null,"unequipped weapon");
        System.out.println("PASS equipped only, no inventory, transfer refusal, automatic assist, leader changes and human loot isolation");
    }
    static void recovery() throws Exception {
        setup("heavy");
        get(a).stuck=true;
        advance(8);
        check(n("repaths")>0,"retry");
        get(a).stuck=false;
        advance(7);
        obj_id lost=ref("target2");
        check(lost!=null,"live target");
        base_class.destroyObject(lost);
        int before=n("wins");
        advance(1);
        check(ref("target2")!=lost && n("loss")==1 && n("wins")==before,"replace only lost actor, no credit");
        api.inspect("pause");
        advance(16);
        check(n("wins")==before,"pause");
        api.inspect("resume");advance(40);
        check(n("rounds")>0,"resume");
        base_class.destroyObject(ref("gear"));
        advance(2);
        check(get(a)==null,"lost gear");
        setup("grenadier");get(a).stuck=true;advance(20);
        check(get(a)==null,"fail closed on repeated stall");
        setup("grenadier");advance(7);
        base_class.destroyObject(a);
        advance(9);
        check(entities.size()==1,"orphan watchdog");
        System.out.println("PASS stalled path, target loss, no phantom credit, pause and resume, weapon loss and orphan cleanup");
    }
    static void survival() throws Exception {
        setup("heavy");
        check(get(ref("gear")).template.endsWith("/som_lava_cannon.iff"),"lava cannon");
        check((int)get(a).vars.get(script.library.armor.SCRIPTVAR_CACHED_GENERAL_PROTECTION)==6000 && n("painted")==10,"gear and cap");
        for(int i=0;i<10;i++){
            obj_id plate=ref("plate"+i);
            check(get(plate).container==a && get(plate).template.contains("/armor/mandalorian/"),"Mandalorian plate");
            boolean leather=get(plate).template.endsWith("gloves.iff") || get(plate).template.endsWith("belt.iff");
            check((int)get(plate).vars.get("color1")==(leather?96:163),"red plate or black leather");
            check(leather?!get(plate).vars.containsKey("color2"):(int)get(plate).vars.get("color2")==
                (get(plate).template.endsWith("helmet.iff")?159:get(plate).template.endsWith("shoes.iff")?96:6),"black trim");
            check(api.OnAboutToBeTransferred(plate,a,a)==base_class.SCRIPT_OVERRIDE,"bound plate");
        }
        check(get(a).buffs.size()==20 && get(a).buffs.contains("frogBuff") && !get(a).invulnerable,"builder and set buffs");
        get(a).buffs.clear();
        obj_id leader=player(71,RANGE_X,RANGE_Z), medic=player(72,RANGE_X,RANGE_Z), stranger=player(73,RANGE_X,RANGE_Z);
        obj_id g=group(leader,medic);
        order(leader,0);
        get(a).health=4500;advance(1);
        check(get(a).health==8000 && get(a).action==10850 && n("uses6")==1,"normal self heal and cost");
        get(a).health=2200;
        advance(11);
        check(n("uses6")==1 && get(a).buffs.size()==20 && get(leader).buffs.isEmpty(),"cooldown and buff repair");
        advance(1);
        check(get(a).health==5700 && n("uses6")==2,"self heal ready after 12s");
        get(leader).alive=false;
        advance(2);
        check(ref("group")==g,"leader death must not reset group");
        get(a).health=1;advance(2);
        check(n("down")>0,"downed");
        get(stranger).skills.add("class_medic_phase2_05");
        api.OnObjectMenuSelect(a,stranger,menu_info_types.ITEM_USE);
        api.OnObjectMenuSelect(a,medic,menu_info_types.ITEM_USE);
        advance(42);
        check(n("clones")==0 && n("revives")==0 && n("down")!=0,"nonmedic and outsider refused, last member alive");
        get(medic).skills.add("class_medic_phase2_05");
        get(leader).alive=true;
        api.OnObjectMenuSelect(a,medic,menu_info_types.ITEM_USE);
        check(n("revives")==1 && n("down")==0 && get(a).health==5000,"medic drill");
        get(a).health=1;advance(2);
        api.OnObjectMenuSelect(a,medic,menu_info_types.ITEM_USE);
        check(n("down")!=0 && n("revives")==1,"revive cooldown");
        get(leader).alive=false;get(medic).incapacitated=true;
        advance(14);
        check(n("clones")==0 && n("down")!=0,"incapacitation is not death");
        get(medic).incapacitated=false;get(medic).connected=false;
        advance(8);
        check(n("clones")==0,"offline is not dead");
        get(medic).connected=true;get(medic).alive=false;
        advance(2);
        check(n("clones")==1 && n("await")==1 && get(a).health==10000 && ref("group")==g,"last death confirms wipe");
        move(leader,RANGE_X-9,RANGE_Z); get(leader).alive=true; advance(4);
        check(n("clones")==1 && n("mode")==3 && get(a).pos.x<RANGE_X-4,"rally to returning leader");
        api.inspect("off");
        System.out.println("PASS 10 bound plates, 19 actor buffs, heal cooldown, Medic drill and last-member wipe rule");
    }
    static void dotAndPve() throws Exception {
        setup("heavy");
        obj_id p=player(81,RANGE_X,RANGE_Z), rival=player(82,RANGE_X,RANGE_Z);
        order(p,0);advance(1);
        obj_id d=ref("target1"),other=ref("target2");
        get(p).intended=rival;get(p).target=d;
        advance(8);
        check(shots.isEmpty(),"player target suppresses fallback");
        get(p).intended=d; get(d).master=rival;
        advance(1);
        check(shots.isEmpty() && get(rival).health==0,"player-owned object rejected");
        d=ref("target1");get(p).intended=d;
        advance(1);
        check(n("uses5")==1 && (int)get(d).vars.get(P+"stacks")==1 && (int)get(other).vars.get(P+"stacks")==1,"area opening");
        get(other).visible=false;
        advance(1);
        check(n("uses4")==0,"no single-target bypass");
        advance(1);
        check(n("uses4")==1 && (int)get(d).vars.get(P+"stacks")==2 && (int)get(d).vars.get(P+"pulse")==now+2,"shared burn stack and independent pulse");
        get(p).intended=rival;
        int fired=shots.size();advance(17);
        check(shots.size()==fired && (int)get(d).vars.get(P+"stacks")==0,"stacks expire, no player assist");
        check(shots.stream().noneMatch(s->s.target==rival || s.target==p),"never target a player");
        api.inspect("off");
        System.out.println("PASS Burn Down!, It Burns!, shared cooldown, pulses, expiration and PvP refusal");
    }
    static void armoredTarget() throws Exception {
        setup("heavy");
        obj_id p=player(81,RANGE_X,RANGE_Z);
        order(p,0);
        advance(1);
        obj_id first=ref("target1"),second=ref("target2");
        get(first).vars.put(P+"hp",600000);
        get(second).vars.put(P+"hp",600000);
        get(p).intended=first;
        advance(3);
        check((int)get(first).vars.get(P+"stacks")==2 && n("uses7")==0,"stack on unarmored target");
        get(p).intended=second;
        advance(1);
        check(n("uses7")==1 && (int)get(second).vars.get(P+"breaks")==1,"armor debuff between burns");
        advance(1);
        check(n("uses4")==1 && (int)get(second).vars.get(P+"burnType")==2 &&
            (int)get(second).vars.get(P+"stacks")==1,"cold switch replaces same caster's heat");
        check((int)get(first).vars.get(P+"burnType")==1 && (int)get(first).vars.get(P+"stacks")==2,
            "single shot protects neighbor's heat stack");
        int max=0, count=1, next=(int)now-1+13;
        for(int t=0;t<90;t++) {
            advance(1);
            int stacks=(int)get(second).vars.get(P+"stacks");
            int breaks=(int)get(second).vars.get(P+"breaks");
            check(stacks<=10 && breaks<=5,"effect caps");
            if(n("uses7")!=count) {
                check(now>=next && n("uses7")==++count,"Riddle Armor base timer");
                next=(int)now+13;
            }
            max=Math.max(stacks,max);
        }
        check(max==10 && (int)get(second).vars.get(P+"breaks")==5,"sustained stack caps");
        check(qa_commando.directDamage(1000,3000,0)==709 && qa_commando.directDamage(1000,3000,5)==1000 &&
              qa_commando.directDamage(1000,3000,6)==1000,"armor conversion and bound");
        get(p).intended=null;
        advance(20);
        get(p).intended=second;
        advance(2);
        check(n("cast")==7 && n("uses7")==count,"low health prioritizes Heal 4 over Riddle Armor");
        advance(2);
        check(n("uses7")==count+1 && (int)get(second).vars.get(P+"breaks")==1,"expired armor reduction restarts");
        api.inspect("off");
        System.out.println("PASS Riddle Armor, 45-point build, burn cap, element change and splash protection");
    }
    public static void main(String[] args) throws Exception {
        guild();bounds();patrol("heavy");patrol("grenadier");commands();solo();helperOnly();recovery();
        survival();dotAndPve();armoredTarget();
        NativeCrewTest.run();
        LoadoutTest.run();
        CrewDrill.run();
        System.out.println("PASS "+checks+" assertions");
    }
}
