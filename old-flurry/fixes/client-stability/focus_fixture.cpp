// Synthetic Win32 and input test doubles. focus_test.py inserts the staged client code.
// No native window, renderer, physical keyboard, mouse or system cursor is used.
#define NOMINMAX
#define WIN32_LEAN_AND_MEAN
#define DIRECTINPUT_VERSION 0x0800
#include <windows.h>
#include <dinput.h>
#ifdef NDEBUG
#error This test requires assertions.
#endif
#include <cassert>
#include <cstdio>
#include <vector>
#include <cstring>
#define PRODUCTION 1
#define IGNORE_RETURN(x) (void)(x)
#define DEBUG_FATAL(x, msg) assert(!(x))
#define NOT_NULL(x) assert((x) != nullptr)
#define FATAL_HR(msg, hr) assert(SUCCEEDED(hr))
using uint32 = unsigned int;

int gameId, launcherId;
HWND ms_window = reinterpret_cast<HWND>(&gameId);
HWND launcher = reinterpret_cast<HWND>(&launcherId);
HWND foreground = launcher, keyboardFocus = launcher;
bool iconic, ms_focused, ms_wasFocusLost, ms_mouseMoveInClient, ms_clickToMove;
bool ms_engineOwnsWindow = true, ms_allowMouseCursorConstrained = true;
RECT ms_mouseCursorConstrainedRect{0, 0, 800, 600};
int clips, releases, warps, gains, losses, moves, positionChanges;
POINT pointerAt{5, 10};
void recordClip(RECT const* r) { if (r) ++clips; else ++releases; }
BOOL readCursor(POINT* p) { *p = pointerAt; return TRUE; }
void recordCursor(int x, int y) { ++warps; pointerAt = {x, y}; }
#define GetForegroundWindow() foreground
#define GetFocus() keyboardFocus
#define IsIconic(w) (iconic)
#define ClipCursor recordClip
#define GetCursorPos readCursor
#define SetCursorPos recordCursor
void ms_translatePointFromGameToScreen(int&, int&) {}
namespace ConfigClientGraphics { bool getConstrainMouseCursorToWindow() { return true; } }
namespace GraphicsNamespace { void constrainMouseCursor(); }
namespace Graphics { void setSystemMouseCursorPosition(int, int); void moveSystemMouseCursorBy(int, int); }
namespace Os {
    bool isFocused();
    bool engineOwnsWindow() { return ms_engineOwnsWindow; }
    bool wasFocusLost() { return ms_wasFocusLost; }
}
namespace DirectInput { void unacquireAllDevices(); void update(); }
void (*ms_acquiredFocusHookFunction)() = GraphicsNamespace::constrainMouseCursor;
void (*ms_acquiredFocusHookFunction2)() = [] { ++gains; };
void (*ms_lostFocusHookFunction)() = [] { ++losses; DirectInput::unacquireAllDevices(); };
void (*ms_windowPositionChangedHookFunction)() = [] { ++positionChanges; };
void updateMousePosition(int, int) { ++moves; }

/* FOCUS_STATE */
/* CURSOR */

// Return 1 for default processing, 0 for a handled message.
int dispatch(UINT uMsg, WPARAM wParam = 0, LPARAM lParam = 0, HWND hwnd = ms_window) {
    switch (uMsg) {
        case WM_SYSCOMMAND:
            switch (wParam & 0xfff0) {
                /* MOVE_COMMAND */
                default: break;
            }
            break;
        /* WINDOW_EVENTS */
        default: break;
    }
    return 1;
}

int polls, acquires, drops, resets, keyDowns, keyUps, toggles, menuTaps;
int rawDrains, rawDiscards, rawReports;
bool ms_installed = true, ms_suspended, ms_sendInputReset;
namespace DebugKey { void lostFocus() {} }
namespace IoWinManager {
    void queueInputReset() { ++resets; }
    void queueKeyDown(int, int) { ++keyDowns; }
    void queueKeyUp(int, int) { ++keyUps; }
}
namespace ForceFeedbackEffectTemplate { void update() {} }
struct KeyboardAPI {
    bool acquired = true;
    std::vector<DIDEVICEOBJECTDATA> queue;
    void press(DWORD key, bool down = true) {
        DIDEVICEOBJECTDATA e{};
        e.dwOfs = key;
        e.dwData = down ? 0x80 : 0;
        queue.push_back(e);
    }
    HRESULT GetDeviceData(DWORD, DIDEVICEOBJECTDATA* buffer, DWORD* count, DWORD) {
        ++polls;
        if (!acquired) return DIERR_NOTACQUIRED;
        assert(queue.size() <= *count);
        *count = static_cast<DWORD>(queue.size());
        for (auto const& e : queue) *buffer++ = e;
        queue.clear();
        return DI_OK;
    }
    HRESULT Acquire() { ++acquires; acquired = true; return DI_OK; }
    HRESULT Unacquire() { ++drops; acquired = false; queue.clear(); return DI_OK; }
} api;
struct Device {
    int m_nextEventIndex = 0, m_eventCount = 0, m_maxBufferedEventCount = 16;
    DIDEVICEOBJECTDATA m_eventData[16]{};
    KeyboardAPI* m_directInputDevice = &api;
    virtual ~Device() = default;
    virtual bool update();
    virtual void submitEvent() = 0;
    virtual void unacquire();
    int getRemainingEventCount();
    uint32 getNextEventSequenceNumber();
};
struct KeyboardDevice : Device {
    DWORD m_menuKey = DIK_LCONTROL;
    bool m_mayHaveAltEnter = false, m_mayHaveMenuTap = false;
    DWORD m_translationTable[256]{};
    void (*m_toggleWindowedModeFunction)() = [] { ++toggles; };
    void (*m_requestDebugMenuFunction)() = [] { ++menuTaps; };
    void (*m_screenShotFunction)() = nullptr;
    KeyboardDevice() { for (DWORD i = 0; i < 256; ++i) m_translationTable[i] = i; }
    void unacquire() override;
    void submitEvent() override;
} keyboard;
struct Mouse {
    bool isRaw() const { return true; }
    void drainRawInput(bool discard) { ++rawDrains; if (discard) ++rawDiscards; }
    void handleRawReport(RAWMOUSE const&) { ++rawReports; }
} mouse;
Mouse* ms_mouseDevice = &mouse;
UINT fakeReport(HRAWINPUT, UINT, void* buffer, UINT* size, UINT) {
    assert(*size >= sizeof(RAWINPUT));
    RAWINPUT raw{};
    raw.header.dwType = RIM_TYPEMOUSE;
    std::memcpy(buffer, &raw, sizeof(raw));
    return sizeof(raw);
}
#define GetRawInputData fakeReport
namespace DirectInputNamespace {
    struct JoystickDevice : Device { int getJoystickNumber() { return 0; } };
    void swgX64DrainRawMouse();
    void swgX64RawInputMessage(LPARAM);
}
template<class T> T safe_cast(Device* d) { return static_cast<T>(d); }
int ms_numberOfJoysticksAvailable;
DirectInputNamespace::JoystickDevice* ms_joystickDevice[1];
using Devices = std::vector<Device*>;
Devices ms_devices{&keyboard};
/* DEVICES */

void raw() {
    DirectInputNamespace::swgX64DrainRawMouse();
    DirectInputNamespace::swgX64RawInputMessage(0);
}
void returnToGame(WPARAM activation) {
    foreground = ms_window;
    iconic = false;
    assert(dispatch(WM_ACTIVATE, activation) == 1);
    keyboardFocus = ms_window;
    dispatch(WM_SETFOCUS);
    assert(Os::isFocused());
}
int main() {
    using GraphicsCursorNamespace::flushSystemMouseCursorPosition;
    // Setup, click prediction and a delayed activation while the launcher is active.
    GraphicsNamespace::constrainMouseCursor();
    assert(dispatch(WM_MOUSEACTIVATE, 0, HTCLIENT) == 1);
    assert(dispatch(WM_ACTIVATE, WA_ACTIVE) == 0);
    dispatch(WM_SETFOCUS);
    dispatch(WM_ACTIVATEAPP, TRUE);
    dispatch(WM_EXITSIZEMOVE);
    dispatch(WM_MOUSEMOVE);
    assert(!Os::isFocused() && gains == 0 && clips == 0 && moves == 0 && positionChanges == 1);
    returnToGame(WA_CLICKACTIVE);
    assert(gains == 1 && clips == 1);
    dispatch(WM_MOUSEMOVE);
    assert(moves == 1);
    raw();
    assert(rawDrains == 1 && rawDiscards == 0 && rawReports == 1);
    ms_wasFocusLost = false;
    Graphics::setSystemMouseCursorPosition(20, 25);
    flushSystemMouseCursorPosition();
    assert(warps == 1 && pointerAt.x == 20);
    api.press(DIK_LMENU);
    DirectInput::update();
    assert(keyDowns == 1 && keyboard.m_mayHaveAltEnter);
    int const pollsAtSwitch = polls;
    // The OS switches first. The game's queued activation messages arrive much later.
    Graphics::moveSystemMouseCursorBy(4, 3);
    foreground = keyboardFocus = launcher;
    assert(!Os::isFocused());
    GraphicsNamespace::constrainMouseCursor();
    flushSystemMouseCursorPosition();
    dispatch(WM_MOUSEMOVE);
    assert(warps == 1 && moves == 1 && clips == 1);
    DirectInput::update();
    assert(polls == pollsAtSwitch);
    dispatch(WM_ACTIVATE, MAKEWPARAM(WA_INACTIVE, 1));
    dispatch(WM_KILLFOCUS);
    dispatch(WM_ACTIVATEAPP, FALSE);
    assert(!ms_focused && !keyboard.m_mayHaveAltEnter && drops == 1 && losses == 1 && releases == 1);
    for (int frame = 0; frame < 240; ++frame) {
        DirectInput::update();
        raw();
        Graphics::setSystemMouseCursorPosition(0, 0);
        flushSystemMouseCursorPosition();
    }
    assert(polls == pollsAtSwitch && acquires == 0 && resets == 1 && warps == 1);
    assert(rawDrains == 241 && rawDiscards == 240 && rawReports == 1);
    // Ignore stale input on reacquisition. Enter alone must leave the display alone.
    api.press(DIK_TAB);
    returnToGame(WA_ACTIVE);
    DirectInput::update();
    assert(resets == 2 && acquires == 1 && keyDowns == 1 && gains == 2);
    api.press(DIK_RETURN);
    DirectInput::update();
    assert(keyDowns == 2 && toggles == 0);
    for (DWORD alt : {DIK_LMENU, DIK_RMENU}) {
        api.press(alt);
        api.press(DIK_RETURN);
        api.press(alt, false);
        DirectInput::update();
    }
    assert(toggles == 2 && keyUps == 2);
    // Focus loss and return in one frame must not flush a stale cursor warp.
    ms_wasFocusLost = false;
    Graphics::setSystemMouseCursorPosition(400, 300);
    dispatch(WM_KILLFOCUS);
    assert(!Os::isFocused());
    dispatch(WM_SETFOCUS);
    flushSystemMouseCursorPosition();
    assert(Os::isFocused() && warps == 1);
    ms_wasFocusLost = false;
    Graphics::moveSystemMouseCursorBy(2, 3);
    flushSystemMouseCursorPosition();
    assert(warps == 2 && pointerAt.x == 22 && pointerAt.y == 28);
    // A title bar drag may end either in the game or on another desktop.
    dispatch(WM_SYSCOMMAND, SC_MOVE);
    assert(!Os::isFocused());
    dispatch(WM_EXITSIZEMOVE);
    assert(Os::isFocused());
    dispatch(WM_SYSCOMMAND, SC_MOVE);
    foreground = keyboardFocus = nullptr;
    dispatch(WM_EXITSIZEMOVE);
    assert(!ms_focused && positionChanges == 3);
    foreground = ms_window;
    iconic = true;
    dispatch(WM_ACTIVATE, MAKEWPARAM(WA_ACTIVE, 1));
    dispatch(WM_SETFOCUS);
    assert(!ms_focused);
    returnToGame(WA_ACTIVE);
    dispatch(WM_ACTIVATEAPP, FALSE);
    assert(!ms_focused);
    ms_suspended = true;
    returnToGame(WA_CLICKACTIVE);
    int const before = polls;
    DirectInput::update();
    raw();
    assert(polls == before && rawReports == 1);
    ms_suspended = false;
    DirectInput::update();
    raw();
    assert(polls > before && rawReports == 2);
    std::puts("PASS simulated activation, stale events, 240 background frames, raw mouse, cursor, resets, Alt+Enter and return");
}
