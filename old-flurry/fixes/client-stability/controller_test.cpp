// Standalone Windows x64 replay. No game data, input injection or real device required.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#define DIRECTINPUT_VERSION 0x0800
#include <windows.h>
#include <dinput.h>
#include <Xinput.h>
#include <objbase.h>
#include <cassert>
#include <cstdio>
#include "controller_core.h"

namespace DirectInputNamespace { HWND ms_window; IDirectInput8A *ms_directInput; }
struct ConfigFile { static bool getKeyBool(char const*,char const*,bool b) { return b; } };
struct ConfigClientDirectInput { static int getUseJoystick() { return 3; } };
namespace Test {
using namespace OfPad;
static DWORD tick=100;
static XINPUT_STATE data={};
static int device=2;
static int pollCount;
static Mode mode=Pilot;
static int down[ActionCount],up[ActionCount];
static float yaw,pitch,angle;
static int povCount,centers,left,right,axisCalls;
static void edge(int key,bool press) {
    if(press) ++down[key]; else ++up[key];
}
static DWORD WINAPI getTime() { return tick; }
static DWORD WINAPI getState(DWORD slot,XINPUT_STATE *v) {
    ++pollCount;
    if(static_cast<int>(slot)!=device) return ERROR_DEVICE_NOT_CONNECTED;
    *v=data;
    return ERROR_SUCCESS;
}
}
namespace IoWinManager {
using namespace Test;
void queueJoystickButtonDown(int slot,int button) { assert(slot==3);edge(Joy0+button,true); }
void queueJoystickButtonUp(int slot,int button) { assert(slot==3);edge(Joy0+button,false); }
void queueKeyDown(int,int key) { edge(key,true); }
void queueKeyUp(int,int key) { edge(key,false); }
void queueMouseButtonDown(int,int button) { edge(Mouse0+button,true); }
void queueMouseButtonUp(int,int button) { edge(Mouse0+button,false); }
void queueJoystickTranslateX(int slot,float v) { assert(slot==3);yaw=v;++axisCalls; }
void queueJoystickTranslateY(int slot,float v) { assert(slot==3);pitch=v;++axisCalls; }
void queueJoystickPOVHatCentered(int slot,int i) { assert(slot==3 && i==0);++centers; }
void queueJoystickPOVHatOffset(int slot,int i,float a) { assert(slot==3 && i==0);++povCount;angle=a; }
void queueMouseTranslateX(int,float f) { right+=int(f); }
void queueMouseTranslateY(int,float f) { left+=int(f); }
}
#define XInputGetState Test::getState
#define GetTickCount Test::getTime
#include "controller_win.h"
#undef GetTickCount
#undef XInputGetState
namespace OfPad { int inputMode() { return Test::mode; } }

int main() {
    using namespace OfPad;
    using namespace Test;
    XINPUT_GAMEPAD &p=data.Gamepad;
    start();
    assert(active() && detected()==1 && xbox==2);
    DIDEVICEINSTANCEA ps={};
    ps.guidProduct.Data1=MAKELONG(0x054c,0x0ce6);
    assert(modern(&ps));
    assert(isSony(MAKELONG(0x054c,0x0ce6)) && isSony(MAKELONG(0x054c,0x0df2)));
    assert(!isSony(MAKELONG(0x054c,0x05c4)) && !isSony(0));
    update(true);
    assert(mapper.armed);
    p.sThumbLX=16384; p.sThumbLY=32767; p.sThumbRX=32767;
    p.bRightTrigger=255; p.bLeftTrigger=80; p.wButtons=XINPUT_GAMEPAD_LEFT_SHOULDER|XINPUT_GAMEPAD_DPAD_UP;
    for(int i=0;i<120;++i) { tick+=8;update(true); }
    assert(yaw==.5f && pitch==-1.f && axisCalls==240);
    assert(angle>1.57f && angle<1.58f && povCount==1);
    assert(down[Joy0]==1 && down[Joy1]==1 && down[DIK_W]==1 && down[DIK_Q]==1);
    assert(!down[Mouse0] && !down[DIK_1]);
    search(true); search(true); update(true);
    assert(down[Joy0]==1 && !up[Joy0]);
    // Background, input reset, and resume holding fire must not replay the shot.
    int const polls=pollCount;
    for(int i=0;i<100;++i) update(false);
    assert(pollCount==polls && !yaw && !pitch && centers==1);
    assert(up[Joy0]==1 && up[Joy1]==1 && up[DIK_W]==1 && up[DIK_Q]==1);
    reset(); update(true); assert(!mapper.armed && down[Joy0]==1);
    p=XINPUT_GAMEPAD(); update(true);
    p.bRightTrigger=255; update(true); reset(); assert(up[Joy0]==2);
    p=XINPUT_GAMEPAD(); update(true);
    p.wButtons=XINPUT_GAMEPAD_A|XINPUT_GAMEPAD_B|XINPUT_GAMEPAD_X|XINPUT_GAMEPAD_Y|
        XINPUT_GAMEPAD_RIGHT_SHOULDER|XINPUT_GAMEPAD_DPAD_DOWN;
    update(true);
    assert(down[DIK_TAB] && down[Joy2] && down[DIK_B] && down[DIK_T] && down[DIK_E] && down[DIK_S]);
    p=XINPUT_GAMEPAD(); update(true);
    p.bRightTrigger=255; update(true);
    device=-1; update(true);
    assert(!active() && detected()==0 && up[Joy0]==3);
    device=0; tick+=1500; update(true);
    assert(active() && xbox==0 && !mapper.armed);
    assert(down[Joy0]==3);
    // Sony order, both triggers, centred POV and the hat's eight compass points.
    DIJOYSTATE js={};
    js.lX=js.lY=js.lZ=js.lRz=32768;
    js.rgdwPOV[0]=0xffffffff;
    assert(neutral(fromSony(js)));
    unsigned const mapping[]={West,South,East,North,L1,R1,L2,R2,View,Menu,L3,R3};
    for(unsigned i=0;i<12;++i) {
        js.rgbButtons[i]=128;
        assert(fromSony(js).buttons==mapping[i]);
        js.rgbButtons[i]=0;
    }
    js.lY=0;js.lX=65535;js.lZ=32768;js.lRz=65535;
    js.rgbButtons[7]=128;js.rgbButtons[6]=128;
    js.rgdwPOV[0]=31500;
    Sample s=fromSony(js);
    assert(s.x==1 && s.y==-1 && s.lookX==0 && s.lookY==1 && s.buttons==(Up|Left|L2|R2));
    mapper.step(events,Pilot,Sample(),0);
    mapper.step(events,Pilot,s,.016f);
    assert(yaw==1 && pitch==-1 && angle>3.14f && angle<3.15f && down[Joy0]==4 && down[Joy1]==2);
    mapper.step(events,Inactive,s,0);
    assert(up[Joy0]==4 && up[Joy1]==2 && !yaw && !pitch && centers==2);
    // On-foot and pointer controls. Hardware and pad can hold the same binding.
    mode=Ground;p=XINPUT_GAMEPAD();update(true);
    physical(DIK_W,true); physicalMouse(0,true);
    int const n=down[DIK_W],mu=up[Mouse0],ku=up[DIK_W];
    p.sThumbLY=20000; p.sThumbLX=-20000; p.bRightTrigger=255;
    p.wButtons=XINPUT_GAMEPAD_A|XINPUT_GAMEPAD_Y|XINPUT_GAMEPAD_DPAD_RIGHT;
    update(true);
    assert(down[DIK_W]==n && down[DIK_2]==1 && down[DIK_7]==1 && down[DIK_SPACE]==1);
    physical(DIK_W,false); physicalMouse(0,false);
    assert(up[DIK_W]==ku && up[Mouse0]==mu);
    p.sThumbLY=12000;update(true);assert(up[DIK_W]==ku);
    p=XINPUT_GAMEPAD(); update(true);
    assert(up[DIK_W]==ku+1 && up[Mouse0]==mu+1);
    p.sThumbRX=32767; tick+=5000;update(true);
    assert(right<=36 && right>=35);
    mode=Pointer;update(true);assert(!mapper.armed);
    p=XINPUT_GAMEPAD();update(true);p.sThumbRY=32767;
    p.wButtons=XINPUT_GAMEPAD_A|XINPUT_GAMEPAD_DPAD_RIGHT;tick+=10;update(true);
    assert(left<=-9 && down[DIK_2]==1 && down[Mouse0]==2);
    mode=Inactive;update(true);assert(up[Mouse0]==mu+2);
    for(int i=0;i<ActionCount;++i) assert(up[i]==down[i]);
    stop(); assert(!active() && detected()==-1);
    std::puts("PASS Xbox + DualSense mapping, both triggers, analog flight, POV, throttle, roll, targeting, ground, toolbar, pointer, overlap, reset, focus, scan and reconnect");
}

