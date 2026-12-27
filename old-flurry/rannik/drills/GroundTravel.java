package script.old_flurry;

/** Offline ground transport for a single confirmed companion. No player commands or persistent objects. */
final class GroundTravel {
    static final String SKIFF = "object/mobile/vehicle/landspeeder_lava_skiff.iff";
    static final double SPEED = 17.9, GAP = 4, BOARD_RANGE = 5;
    enum Action { HOLD, ON_FOOT, BOARD_LEADER, BOARD_GROUP, RIDE, CALL_SKIFF, FOLLOW, DISEMBARK }
    enum Route { BLOCKED, CLEAR, LAVA }

    // Observations for one second, supplied by the group drill. Unknown permissions default to false.
    static final class Frame {
        final long tick, party, leader;
        final String zone;
        long leaderMount=-1; // zero means confirmed on foot
        double leaderX=Double.NaN, leaderZ=Double.NaN;
        double landingX=Double.NaN, landingZ=Double.NaN;
        boolean roster, leaderReady, pvp, down, combat, vehiclesAllowed, safeGround;
        Route route = Route.BLOCKED;
        Vehicle[] offers = {};
        Frame(long tick, long party, long leader, String zone) {
            this.tick=tick; this.party=party; this.leader=leader; this.zone=zone;
        }
    }

    // A group ride is an observation of a human driver's vehicle, never a grant of control.
    // The private skiff has no public seat, deed, control device, storage or transferable owner.
    static final class Vehicle {
        final long id, party, driver;
        final String zone, template;
        final boolean lavaSafe;
        private final GroundTravel owner;
        private GroundTravel passenger;
        private int condition=100;
        double x=Double.NaN,z=Double.NaN;
        int freeSeats;
        boolean permitted, mountable, onLeaderRoute, inPvp;
        Vehicle(long id, long party, long driver, String zone, String template, boolean lavaSafe) {
            this.id=id; this.party=party; this.driver=driver; this.zone=zone;
            this.template=template; this.lavaSafe=lavaSafe; owner=null;
        }
        private Vehicle(GroundTravel bot,Frame f) {
            id=party=driver=0; owner=bot; template=SKIFF; zone=f.zone;
            lavaSafe=true; x=bot.x; z=bot.z;
        }
        int condition() {return condition;}
        void hit(int damage) {
            if (owner==null && damage>0) condition=Math.max(0,condition-damage);
        }
        boolean hasPassenger(GroundTravel bot) {return passenger!=null && passenger==bot;}
        private boolean suitable(Frame f) {
            return owner==null && id>0 && party==f.party && driver>0 && !inPvp && permitted
                && onLeaderRoute && condition>0 && f.zone.equals(zone) && Double.isFinite(x)
                && Double.isFinite(z) && (f.route!=Route.LAVA || lavaSafe);
        }
        private boolean board(GroundTravel bot, Frame f) {
            // Recheck at the seat, including any capacity lost since the offer was recorded.
            if (!suitable(f) || !mountable || freeSeats<=0 || passenger!=null || bot.ride!=null
                || Math.hypot(x-bot.x,z-bot.z)>BOARD_RANGE) return false;
            --freeSeats;
            passenger=bot;
            return true;
        }
    }

    private Vehicle ride;
    private boolean onFoot, mayTransfer;
    private long lastTick=-1;
    private String zone;
    private double x,z;
    Vehicle vehicle() {return ride;}
    boolean active() {return zone!=null;}
    boolean onFoot() {return onFoot && ride==null;}
    boolean mayTransfer() {return !active() || (onFoot() && mayTransfer);}
    boolean fresh(Frame frame,long party) {
        return active() && frame!=null && frame.tick>lastTick && frame.party==party;
    }
    double x() {return x;}
    double z() {return z;}

    void start(String scene,double atX,double atZ) {
        clear();
        zone=scene; x=atX; z=atZ;
    }
    void clear() {
        leave();
        zone=null; lastTick=-1; onFoot=mayTransfer=false;
    }
    private void leave() {
        if (ride!=null && ride.hasPassenger(this)) {
            ride.passenger=null;
            ++ride.freeSeats;
        }
        ride=null;
    }
    private boolean aboard(Frame f) {
        if (f.offers==null || !ride.hasPassenger(this) || !ride.suitable(f)) return false;
        for (Vehicle v:f.offers) if (v==ride) return true;
        return false;
    }
    private Action sit(Vehicle v,Action action) {
        ride=v; x=v.x; z=v.z;
        return action;
    }
    private Action follow(Frame f) {
        double dx=f.leaderX-x, dz=f.leaderZ-z, distance=Math.hypot(dx,dz);
        double gap=GAP;
        // The normal following gap may end over lava when the leader stops at the bank.
        // Use an observed clear landing, then wait for separate confirmation of solid ground.
        if (!f.safeGround && f.leaderMount==0 && distance<=GAP+0.01 && f.route==Route.LAVA) {
            dx=f.landingX-x; dz=f.landingZ-z; distance=Math.hypot(dx,dz); gap=0;
            if (distance>GAP) return Action.HOLD;
        }
        if (!Double.isFinite(distance) || distance<=gap) return Action.HOLD;
        double scale=Math.min(SPEED,distance-gap)/distance;
        x+=dx*scale; z+=dz*scale;
        ride.x=x; ride.z=z;
        return Action.FOLLOW;
    }

    Action tick(Frame f,long party,long leader) {
        if (!fresh(f,party) || f.leader!=leader) return Action.HOLD;
        lastTick=f.tick;
        onFoot=mayTransfer=false;
        if (!f.roster || !zone.equals(f.zone) || f.down || !f.vehiclesAllowed) {
            leave();
            return Action.HOLD;
        }
        if (ride!=null && ride.owner==null) {
            if (!aboard(f)) leave();
            else {x=ride.x; z=ride.z;}
        }
        if (!f.leaderReady || f.pvp || f.leaderMount<0 || !Double.isFinite(f.leaderX)
            || !Double.isFinite(f.leaderZ) || f.offers==null) {
            if (f.safeGround || (ride!=null && ride.owner==null)) leave();
            return Action.HOLD;
        }
        if (f.route==Route.BLOCKED || f.route==null ||
            (f.route==Route.LAVA && !"mustafar".equals(zone))) return Action.HOLD;
        boolean needRide=f.leaderMount>0 || f.route==Route.LAVA;
        if (f.safeGround && (!needRide || f.combat)) {
            onFoot=true;
            mayTransfer=!f.combat;
            if (ride==null) return f.combat ? Action.HOLD : Action.ON_FOOT;
            leave();
            return Action.DISEMBARK;
        }
        if (f.combat) return Action.HOLD;
        if (ride!=null) {
            if (ride.owner==this) return follow(f);
            return Action.RIDE;
        }
        if (!needRide) return Action.HOLD;
        if (f.safeGround) {
            // The leader can be a passenger too. Use the occupied mount ID, not vehicle ownership.
            for (boolean first:new boolean[]{true,false}) {
                for (Vehicle v:f.offers) {
                    if (v!=null && (v.id==f.leaderMount)==first && v.board(this,f))
                        return sit(v,first ? Action.BOARD_LEADER : Action.BOARD_GROUP);
                }
            }
        }
        // An unexpected loss over lava can trigger recovery without boarding a stranger's ride.
        if (!f.safeGround && f.route!=Route.LAVA) return Action.HOLD;
        ride=new Vehicle(this,f);
        return Action.CALL_SKIFF;
    }
}
