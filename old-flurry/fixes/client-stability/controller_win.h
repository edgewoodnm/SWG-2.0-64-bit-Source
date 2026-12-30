// Poll one pad per foreground game. Keep legacy joysticks on their original path.
#include <Xinput.h>
#include <objbase.h>
#pragma comment(lib, "xinput9_1_0.lib")
#pragma comment(lib, "ole32.lib")

namespace OfPad {
int inputMode(); // defined in the client's Controls mediator
static Mapper mapper={};
static bool enabled=false, comOwned=false;
static IDirectInputDevice8A *sony=0;
static DWORD xbox=XUSER_MAX_COUNT;
static UINT hidCount=0;
static DWORD lastSearch=0, lastTick=0;
static bool retry=false;

struct Events {
    int slot;
    void edge(int action,bool down) const {
        if (action>=Joy0) {
            if (down) IoWinManager::queueJoystickButtonDown(slot,action-Joy0);
            else IoWinManager::queueJoystickButtonUp(slot,action-Joy0);
        } else if (action>=Mouse0) {
            if (down) IoWinManager::queueMouseButtonDown(0,action-Mouse0);
            else IoWinManager::queueMouseButtonUp(0,action-Mouse0);
        } else {
            if (down) IoWinManager::queueKeyDown(0,action);
            else IoWinManager::queueKeyUp(0,action);
        }
    }
    void axis(int direction,float amount) const {
        if(direction==0) IoWinManager::queueJoystickTranslateX(slot,amount);
        else IoWinManager::queueJoystickTranslateY(slot,amount);
    }
    void pov(int direction) const {
        if(direction<0) IoWinManager::queueJoystickPOVHatCentered(slot,0);
        else IoWinManager::queueJoystickPOVHatOffset(slot,0,static_cast<float>(direction)*.7853981633974483f);
    }
    void move(int x,int y) const {
        if(x) IoWinManager::queueMouseTranslateX(0,static_cast<float>(x));
        if(y) IoWinManager::queueMouseTranslateY(0,static_cast<float>(y));
    }
};
static Events events={};
static void physical(int action,bool down) {
    if (!enabled || mapper.latch.physicalEdge(action,down))
        events.edge(action,down);
}
static void physicalMouse(int button,bool down) {
    if(button<2) physical(Mouse0+button,down);
    else if(down) IoWinManager::queueMouseButtonDown(0,button);
    else IoWinManager::queueMouseButtonUp(0,button);
}
static float unit(long v) {
    return v<=-32768?-1.f:(v>=32767?1.f:static_cast<float>(v)/32768.f);
}
static Sample fromXbox(XINPUT_GAMEPAD const &p) {
    Sample s={unit(p.sThumbLX),-unit(p.sThumbLY),unit(p.sThumbRX),-unit(p.sThumbRY),0};
    static WORD const keys[]={XINPUT_GAMEPAD_A,XINPUT_GAMEPAD_B,XINPUT_GAMEPAD_X,XINPUT_GAMEPAD_Y,
        XINPUT_GAMEPAD_LEFT_SHOULDER,XINPUT_GAMEPAD_RIGHT_SHOULDER,0,0,
        XINPUT_GAMEPAD_BACK,XINPUT_GAMEPAD_START,XINPUT_GAMEPAD_LEFT_THUMB,XINPUT_GAMEPAD_RIGHT_THUMB,
        XINPUT_GAMEPAD_DPAD_UP,XINPUT_GAMEPAD_DPAD_RIGHT,XINPUT_GAMEPAD_DPAD_DOWN,XINPUT_GAMEPAD_DPAD_LEFT};
    for(unsigned i=0;i<16;++i) if(p.wButtons&keys[i]) s.buttons|=1u<<i;
    if(p.bLeftTrigger>XINPUT_GAMEPAD_TRIGGER_THRESHOLD) s.buttons|=L2;
    if(p.bRightTrigger>XINPUT_GAMEPAD_TRIGGER_THRESHOLD) s.buttons|=R2;
    return s;
}
static Sample fromSony(DIJOYSTATE const &p) {
    Sample s={unit(p.lX-32768),unit(p.lY-32768),unit(p.lZ-32768),unit(p.lRz-32768),0};
    // Sony's standard Windows HID report supplies digital L2/R2 as well as axes.
    static unsigned const buttons[]={West,South,East,North,L1,R1,L2,R2,View,Menu,L3,R3};
    for(unsigned i=0;i<12;++i) if(p.rgbButtons[i]&128) s.buttons|=buttons[i];
    static unsigned const hat[]={Up,Up|Right,Right,Right|Down,Down,Down|Left,Left,Left|Up};
    if(p.rgdwPOV[0]<36000) s.buttons|=hat[((p.rgdwPOV[0]+2250)/4500)%8];
    return s;
}
static bool isSony(DWORD product) {
    return product==MAKELONG(0x054c,0x0ce6) || product==MAKELONG(0x054c,0x0df2);
}
static void closeSony() {
    if(sony) {
        sony->Unacquire();
        sony->Release();
        sony=0;
    }
}
static bool openSony(LPCDIDEVICEINSTANCEA info) {
    using namespace DirectInputNamespace;
    IDirectInputDevice8A *device=0;
    if(FAILED(ms_directInput->CreateDevice(info->guidInstance,&device,0))) return false;
    bool ok=SUCCEEDED(device->SetDataFormat(&c_dfDIJoystick)) &&
            SUCCEEDED(device->SetCooperativeLevel(ms_window,DISCL_FOREGROUND|DISCL_NONEXCLUSIVE));
    static DWORD const sticks[]={DIJOFS_X,DIJOFS_Y,DIJOFS_Z,DIJOFS_RZ};
    for(unsigned i=0;ok && i<4;++i) {
        DIPROPRANGE range={};
        range.diph.dwSize=sizeof(range);
        range.diph.dwHeaderSize=sizeof(range.diph);
        range.diph.dwHow=DIPH_BYOFFSET;
        range.diph.dwObj=sticks[i];
        range.lMax=65535;
        ok=SUCCEEDED(device->SetProperty(DIPROP_RANGE,&range.diph)) ||
            (SUCCEEDED(device->GetProperty(DIPROP_RANGE,&range.diph)) && range.lMin==0 && range.lMax==65535);
    }
    if(ok) sony=device;
    else device->Release();
    return ok;
}
static BOOL CALLBACK findSony(LPCDIDEVICEINSTANCEA info,LPVOID) {
    if(isSony(info->guidProduct.Data1) && openSony(info)) return DIENUM_STOP;
    return DIENUM_CONTINUE;
}
static bool modern(LPCDIDEVICEINSTANCEA info) {
    if(!enabled) return false;
    if(isSony(info->guidProduct.Data1)) return true;
    // XInput exposes a second DirectInput interface. Ignore only that interface,
    // identified by its IG_ path. Do not classify flight sticks by axis count.
    IDirectInputDevice8A *d=0;
    if(FAILED(DirectInputNamespace::ms_directInput->CreateDevice(info->guidInstance,&d,0))) return false;
    DIPROPGUIDANDPATH path={};
    path.diph.dwSize=sizeof(path);
    path.diph.dwHeaderSize=sizeof(path.diph);
    path.diph.dwHow=DIPH_DEVICE;
    HRESULT const hr=d->GetProperty(DIPROP_GUIDANDPATH,&path.diph);
    d->Release();
    if(FAILED(hr)) return false;
    for(unsigned i=0;i+2<MAX_PATH && path.wszPath[i];++i) {
        WCHAR const *w=path.wszPath+i;
        if((w[0]=='I'||w[0]=='i') && (w[1]=='G'||w[1]=='g') && w[2]=='_') return true;
    }
    return false;
}
static bool active() { return sony!=0 || xbox<XUSER_MAX_COUNT; }
int detected() { return !enabled?-1:(sony?2:(xbox<XUSER_MAX_COUNT?1:0)); }
static void lost() {
    mapper.release(events);
    closeSony();
    xbox=XUSER_MAX_COUNT;
    retry=true;
}
static void search(bool forceSony) {
    if(!enabled) return;
    lastSearch=GetTickCount();
    UINT count=0;
    if(GetRawInputDeviceList(0,&count,sizeof(RAWINPUTDEVICELIST))!=static_cast<UINT>(-1)) {
        forceSony=forceSony || count!=hidCount;
        hidCount=count;
    }
    XINPUT_STATE xs={};
    for(DWORD i=0;i<XUSER_MAX_COUNT;++i) {
        if(XInputGetState(i,&xs)==ERROR_SUCCESS) {
            if(xbox!=i) lost();
            xbox=i;
            retry=false;
            return;
        }
    }
    if(xbox<XUSER_MAX_COUNT) lost();
    if(forceSony || retry) {
        if(sony) lost();
        DirectInputNamespace::ms_directInput->EnumDevices(DI8DEVCLASS_GAMECTRL,findSony,0,DIEDFL_ATTACHEDONLY);
    }
    retry=false;
}
static void start() {
    enabled=ConfigFile::getKeyBool("ClientDirectInput","modernGamepads",true);
    if(!enabled) return;
    comOwned=SUCCEEDED(CoInitializeEx(0,COINIT_APARTMENTTHREADED));
    events.slot=ConfigClientDirectInput::getUseJoystick();
    lastTick=GetTickCount();
    search(true);
}
static void stop() {
    closeSony();
    xbox=XUSER_MAX_COUNT;
    mapper=Mapper();
    enabled=false;
    if(comOwned) CoUninitialize();
    comOwned=false;
}
static void reset() {
    if(!enabled) return;
    mapper.release(events);
    mapper.latch=Latch();
    if(sony) sony->Unacquire();
}
static void update(bool foreground) {
    if(!enabled) return;
    DWORD const now=GetTickCount();
    DWORD const elapsed=now-lastTick;
    lastTick=now;
    if(!foreground) {
        if(mapper.last!=Inactive) mapper.release(events);
        return;
    }
    if(!active() && now-lastSearch>=1250u) search(false);
    Sample sample={};
    if(xbox<XUSER_MAX_COUNT) {
        XINPUT_STATE xs={};
        if(XInputGetState(xbox,&xs)!=ERROR_SUCCESS) { lost(); lastSearch=now; return; }
        sample=fromXbox(xs.Gamepad);
    } else if(sony) {
        DIJOYSTATE js={};
        HRESULT h=sony->Poll();
        if(SUCCEEDED(h)) h=sony->GetDeviceState(sizeof(js),&js);
        if(h==DIERR_INPUTLOST || h==DIERR_NOTACQUIRED) {
            h=sony->Acquire();
            if(SUCCEEDED(h)) h=sony->Poll();
            if(SUCCEEDED(h)) h=sony->GetDeviceState(sizeof(js),&js);
        }
        if(FAILED(h)) { lost(); lastSearch=now; return; }
        sample=fromSony(js);
    } else return;
    mapper.step(events,static_cast<Mode>(inputMode()),sample,static_cast<float>(elapsed)*.001f);
}
} // namespace OfPad

