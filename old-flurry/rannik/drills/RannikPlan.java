package script.old_flurry;

/**
 * Local decision drills. Inputs are observations from the scenario, never a
 * request to change a player's flags, warp a player, damage a target or board.
 */
final class RannikPlan {
    enum Move {HOLD, FOLLOW, ASSIST_LEADER}
    static final class Scene {
        boolean playerTarget, playerOwned, hostile, leaderTarget, down, leaderInPvp, immune;
    }
    static Move decide(Scene s) {
        if (s==null || s.down || s.leaderInPvp || s.playerTarget || s.playerOwned) return Move.HOLD;
        return s.hostile && !s.immune && s.leaderTarget ? Move.ASSIST_LEADER : Move.FOLLOW;
    }

    // Wait for confirmed membership and a safe destination. A human pilots the ship.
    enum State {SOLO, JOINING, WAIT, WARP_NEAR_LEADER, FOLLOW_ASSIST, PASSENGER, ISD}
    State state=State.SOLO;
    long group,leader,ship,instance;
    final GroundTravel ground = new GroundTravel();
    private long lastObservation=-1;
    boolean invite(long party,boolean invitedByLeader,boolean space) {
        if (state!=State.SOLO || party<=0 || !invitedByLeader || !space) return false;
        group=party;state=State.JOINING;return true;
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
    Move assist(Scene scene) {
        if (state!=State.ISD && (state!=State.FOLLOW_ASSIST || (ground.active() && !ground.onFoot())))
            return Move.HOLD;
        return decide(scene);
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
    void dismiss() {
        ground.clear();
        lastObservation=-1;
        group=leader=ship=instance=0;
        state=State.SOLO;
    }
}
