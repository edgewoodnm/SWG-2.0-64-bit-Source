// Old Flurry gamepad mapping. Uses only game input events, never desktop input.
// Included after the DirectInput scan codes. Controller Y is positive down.
#include <cmath>

namespace OfPad {
enum Mode { Inactive, Ground, Pilot, Pointer };
enum Button {
    South=1, East=2, West=4, North=8, L1=16, R1=32, L2=64, R2=128,
    View=256, Menu=512, L3=1024, R3=2048, Up=4096, Right=8192, Down=16384, Left=32768
};
struct Sample {
    float x, y, lookX, lookY;
    unsigned buttons;
};
inline float magnitude(float x) { return x<0 ? -x : x; }
inline bool neutral(Sample const &s) {
    return !s.buttons && magnitude(s.x)<.24f && magnitude(s.y)<.24f &&
           magnitude(s.lookX)<.24f && magnitude(s.lookY)<.24f;
}

// An input stays pressed until its last source lets go. Physical-only events
// pass straight through, including key repeats and left-handed mouse swaps.
enum { Mouse0=256, Mouse1, Joy0, Joy1, Joy2, ActionCount };
struct Latch {
    bool physical[ActionCount], pad[ActionCount];
    bool physicalEdge(int action, bool down) {
        if (action<0 || action>Mouse1) return true;
        physical[action]=down;
        return !pad[action];
    }
    template<class Sink>
    void set(Sink &out,int action,bool down) {
        if (pad[action]==down) return;
        pad[action]=down;
        if (!physical[action]) out.edge(action,down);
    }
};

struct Mapper {
    Latch latch;
    Mode last;
    bool armed;
    float lastX,lastY,lastLook,subX,subY;
    bool looking;
    unsigned directions;
    // Never repeat a direction on every jittering sample. InputMap maintains
    // hat repeats, including continuous pan. Zero radians is straight up.
    int hat;
    template<class Sink>
    void axes(Sink &out,float x,float y,int nextHat) {
        if (x || lastX) out.axis(0,x);
        if (y || lastY) out.axis(1,y);
        lastX=x; lastY=y;
        if (nextHat>=0) {
            if (!looking || hat!=nextHat) out.pov(nextHat);
            looking=true;
            hat=nextHat;
        } else if (looking) {
            out.pov(-1);
            looking=false;
        }
    }
    template<class Sink>
    void release(Sink &out) {
        for(int n=0;n<ActionCount;++n) if(latch.pad[n]) latch.set(out,n,false);
        axes(out,0,0,-1);
        subX=subY=0;
        directions=0;
        last=Inactive;
        armed=false;
    }
    static float curve(float v) {
        float a=(magnitude(v)-.18f)/.82f;
        if(a<=0) return 0;
        return (v<0 ? -a : a)*a;
    }
    void walk(float amount,unsigned direction) {
        if(amount>((directions&direction) ? .29f : .43f)) directions|=direction;
        else directions&=~direction;
    }
    template<class Sink>
    void step(Sink &out, Mode mode, Sample const &s, float seconds) {
        if (last!=mode) {
            release(out);
            last=mode;
        }
        if (mode==Inactive) return;
        // Suppress buttons held across login, a mode switch, reconnect or Alt+Tab.
        if(!armed) {
            armed=neutral(s);
            return;
        }
        unsigned const b=s.buttons;
        bool const pilot=mode==Pilot;
        bool const ground=mode==Ground;
        bool const pointer=mode==Pointer;
        if(pilot) {
            float const r2=s.lookX*s.lookX+s.lookY*s.lookY;
            int h=-1;
            if(r2>(looking ? .09f : .16f)) {
                float const a=std::atan2(s.lookX,-s.lookY);
                h=(static_cast<int>(std::floor(a*1.273239545f+.5f))+8)%8;
            }
            // SWG applies its own joystick dead zone, sensitivity and pitch inversion.
            axes(out,magnitude(s.x)>.065f?s.x:0.f,magnitude(s.y)>.065f?s.y:0.f,h);
        } else {
            // Ground camera and menus share SWG's relative mouse path. Keep
            // fractional movement at high FPS and limit jumps after a stall.
            float const dt=seconds<0 ? 0 : (seconds>.05f?.05f:seconds);
            float const speed=pointer?960.f:720.f;
            subX+=curve(s.lookX)*dt*speed;
            subY+=curve(s.lookY)*dt*speed;
            int const x=static_cast<int>(subX), y=static_cast<int>(subY);
            if(x || y) out.move(x,y);
            subX-=static_cast<float>(x); subY-=static_cast<float>(y);
            if(ground) {
                walk(-s.y,Up); walk(s.y,Down);
                walk(-s.x,Left); walk(s.x,Right);
            }
        }
        // Each binding is evaluated once so two owners never cancel each other.
        unsigned const move=pilot ? b : directions;
        latch.set(out, DIK_W, (move&Up) && !(move&Down));
        latch.set(out, DIK_S, (move&Down) && !(move&Up));
        latch.set(out, DIK_Q, pilot ? (b&L1) && !(b&R1) : (move&Left)!=0);
        latch.set(out, DIK_E, pilot ? (b&R1) && !(b&L1) : (move&Right)!=0);
        latch.set(out, DIK_TAB, (pilot && (b&South)) || (ground && (b&West)));
        latch.set(out, DIK_ESCAPE, (b&Menu) || (!pilot && (b&East)));
        latch.set(out, DIK_SPACE, ground && (b&South));
        latch.set(out, DIK_T, pilot && (b&North));
        latch.set(out, DIK_B, pilot && (b&West));
        latch.set(out, DIK_M, pilot && (b&L3));
        latch.set(out, DIK_NUMPAD5, pilot && (b&R3));
        latch.set(out, DIK_HOME, pilot && (b&Right) && !(b&Left));
        latch.set(out, DIK_END, pilot && (b&Left) && !(b&Right));
        latch.set(out, DIK_LMENU, (b&View)!=0);
        latch.set(out, Joy0, pilot && (b&R2));
        latch.set(out, Joy1, pilot && (b&L2));
        latch.set(out, Joy2, pilot && (b&East));
        latch.set(out, Mouse0, (ground && (b&R2)) || (pointer && (b&South)));
        latch.set(out, Mouse1, ground && (b&L2));
        unsigned const hotkeys[]={Up,Right,Down,Left,L1,R1,North};
        for(int i=0;i<7;++i) latch.set(out,DIK_1+i,ground && (b&hotkeys[i]));
    }
};
} // namespace OfPad

