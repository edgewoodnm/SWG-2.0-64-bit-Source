package script.old_flurry;

/**
 * Local decision drills. Inputs are observations from the scenario, never a
 * request to change a player's flags, warp a player, damage a target or board.
 */
final class RannikPlan {
    enum Move {HOLD, FOLLOW, ASSIST_LEADER, CLEAR_CENTER, KEEP_ROOM_STAFFED,
        EVADE, FOCUS_BOMB, FOCUS_REPAIR, HOLD_DAMAGE, BALANCE, BURN, RESET_PAIR,
        FOCUS_SUSTAINER, DEFEND_GENERATOR, FOCUS_COMMANDER, CLEAR_DROIDS, WAIT_FOR_VICTORY,
        COVER_INSTALL, COVER_USE, BREAK_SIGHT, FOCUS_SAPPER, INTERRUPT, WAIT_FOR_ACCESS}
    static final class Scene {
        boolean playerTarget, playerOwned, hostile, leaderTarget, down, leaderInPvp;
        boolean pulse, center, bomb, bombReachable, repair, twins, higher, warning, currentTarget;
        boolean sustain, immune, generator, commander, markedDroid, open, burning, seesColonel;
        boolean sapper, wave, windup;
        int staffedRooms, gapBasisPoints, firstKillAge=-1, status, burstDamage;
        float distance;
    }
    static Move decide(String area,Scene s) {
        if (s.down || s.leaderInPvp || s.playerTarget || s.playerOwned) return Move.HOLD;
        if ("working_droid_factory".equals(area)) {
            if (s.pulse && s.center) return Move.CLEAR_CENTER;
            if (s.pulse && s.staffedRooms<2) return Move.KEEP_ROOM_STAFFED;
            if (s.bomb && !s.bombReachable && s.distance<=7) return Move.EVADE;
        }
        if ("mustafar_volcano".equals(area) && s.warning && !s.currentTarget) return Move.EVADE;
        if ("old_republic_facility".equals(area)) {
            if (!s.open) return Move.WAIT_FOR_ACCESS;
            if (s.status==9) return Move.COVER_INSTALL;
            if (s.status==10) return Move.COVER_USE;
        }
        if ("decrepit_droid_factory".equals(area)) {
            if (s.burning && s.seesColonel) return Move.BREAK_SIGHT;
            if (!s.open) return Move.WAIT_FOR_ACCESS;
        }
        if ("sher_kar_cave".equals(area) && s.wave && s.distance<=12) return Move.EVADE;
        if (!s.hostile || s.immune) return Move.FOLLOW;
        switch(area) {
            case "working_droid_factory":
                if (s.bomb && s.bombReachable) return Move.FOCUS_BOMB;
                if (s.repair) return Move.FOCUS_REPAIR;
                if (s.twins) {
                    if (s.firstKillAge>=15) return Move.RESET_PAIR;
                    if (s.firstKillAge>=0) return Move.BURN;
                    if (s.gapBasisPoints>500) return s.higher?Move.BALANCE:Move.HOLD_DAMAGE;
                }
                break;
            case "mustafar_volcano":
                if (s.sustain) return Move.FOCUS_SUSTAINER;
                break;
            case "mustafar_droid_army":
                if (s.generator && s.distance<=40) return Move.DEFEND_GENERATOR;
                if (s.commander) return Move.FOCUS_COMMANDER;
                return s.markedDroid?Move.CLEAR_DROIDS:Move.WAIT_FOR_VICTORY;
            case "sher_kar_cave":
                if (s.sapper) return Move.FOCUS_SAPPER;
                break;
            case "obiwan_crystal_cave":
                if (s.windup && s.burstDamage>2000) return Move.INTERRUPT;
                break;
            default: break;
        }
        return s.leaderTarget?Move.ASSIST_LEADER:Move.FOLLOW;
    }

    // Solo work is suspended at the confirmed task only. No movement until both group
    // membership and a valid destination are verified. Flight belongs to the human pilot.
    enum State {SOLO, JOINING, WAIT, WARP_NEAR_LEADER, FOLLOW_ASSIST, PASSENGER, ISD}
    State state=State.SOLO;
    long group,leader,ship,instance;
    int checkpoint;
    final GroundTravel ground = new GroundTravel();
    private long lastObservation=-1;
    boolean invite(long party,int completed,boolean invitedByLeader,boolean space) {
        if (state!=State.SOLO || party<=0 || !invitedByLeader || !space) return false;
        group=party;checkpoint=completed;state=State.JOINING;return true;
    }
    void confirm(long party,long currentLeader,boolean onRoster,boolean safeSpot) {
        if (state!=State.JOINING && state!=State.WAIT) return;
        if (party!=group || currentLeader<=0 || !onRoster) {dismiss();return;}
        leader=currentLeader;
        state=safeSpot?State.WARP_NEAR_LEADER:State.WAIT;
    }
    void arrive(long party,long currentLeader,boolean safeSpot) {
        if(state!=State.WARP_NEAR_LEADER) return;
        if(party!=group || leader!=currentLeader || !safeSpot) {state=State.WAIT;return;}
        state=State.FOLLOW_ASSIST;
    }
    boolean startGround(String zone,double x,double z) {
        if (state!=State.FOLLOW_ASSIST || zone==null || zone.isBlank()
            || !Double.isFinite(x) || !Double.isFinite(z) || ground.active()) return false;
        ground.start(zone,x,z);
        return true;
    }
    GroundTravel.Action travel(GroundTravel.Frame frame) {
        if (state!=State.FOLLOW_ASSIST || !ground.fresh(frame,group) || frame.tick<=lastObservation)
            return GroundTravel.Action.HOLD;
        lastObservation=frame.tick;
        if (!frame.roster) {dismiss(); return GroundTravel.Action.HOLD;}
        if (frame.leader!=leader) {
            ground.clear();
            leader=0;
            state=State.WAIT;
            return GroundTravel.Action.HOLD;
        }
        return ground.tick(frame,group,leader);
    }
    Move assist(String area,Scene scene) {
        if (state!=State.ISD && (state!=State.FOLLOW_ASSIST || (ground.active() && !ground.onFoot())))
            return Move.HOLD;
        return decide(area,scene);
    }
    boolean board(long party,long vessel,boolean approved,boolean freeSeat) {
        if (state!=State.FOLLOW_ASSIST || party!=group || vessel<=0 || !approved || !freeSeat
            || !ground.mayTransfer()) return false;
        ground.clear();
        ship=vessel;state=State.PASSENGER;return true;
    }
    boolean enter(long party,long currentLeader,long vessel,long admittedCopy,boolean leaderInside,
                  boolean companionAllowed,boolean room) {
        if (state!=State.PASSENGER || party!=group || leader!=currentLeader || vessel!=ship ||
            admittedCopy<=0 || !leaderInside || !companionAllowed || !room) return false;
        instance=admittedCopy;state=State.ISD;return true;
    }
    int dismiss() {
        ground.clear();
        lastObservation=-1;
        group=leader=ship=instance=0;
        state=State.SOLO;
        return checkpoint;
    }
}
