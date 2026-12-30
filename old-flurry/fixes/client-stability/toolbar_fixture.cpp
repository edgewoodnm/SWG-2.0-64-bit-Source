// Compile the extracted C++ against a small instrumented UI, without running the game.
#include <cstdio>
#include <cstdlib>
#include <map>
#include <string>

#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "Failed at %d: %s\n", __LINE__, #expr); std::exit(1); } } while (false)
#define DEBUG_FATAL(expr, message) CHECK(!(expr))
#define WARNING(...) ((void)0)
#define safe_cast static_cast
struct MissingRoot {};
// Trap the original debug precondition instead of dereferencing a null pointer.
#define NOT_NULL(ptr) do { if (!(ptr)) throw MissingRoot{}; } while (false)

static bool s_installed = true, ready = true, exiting = false;
static int managerCalls, lookups, cacheAccesses, pathResolutions;
struct Style {
    int attached = 0;
    void Attach(int) { ++attached; }
};
struct UIImageStyle : Style {} image, macroIcon, fallback;
struct UIButtonStyle : Style {} button, fallbackButton;
using UILowerString = std::string;
struct UIPage {
    Style *GetObjectFromPath(std::string const &path) const {
        ++lookups;
        if (path == "/styles.command.sit") return &image;
        if (path == "/styles.ui.macro") return &macroIcon;
        if (path == "/styles.button") return &button;
        if (path == "/styles.fallback") return &fallback;
        if (path == "/styles.fallbackButton") return &fallbackButton;
        return nullptr;
    }
    bool GetPropertyNarrow(std::string const &path, std::string &redirect) const {
        ++lookups;
        if (path == "/styles.command.alias") redirect = "sit";
        else if (path == "/styles.command.absolute") redirect = "/styles.command.sit";
        return !redirect.empty();
    }
} page;
static UIPage *root = &page;
struct UIManager {
    static bool isUIReady() { return ready; }
    static UIManager &gUIManager() { ++managerCalls; static UIManager manager; return manager; }
    UIPage *GetRootPage() { return root; }
};
struct ExitChain { static bool isRunning() { return exiting; } };
namespace Game { namespace Messages { constexpr int SCENE_CHANGED = 1; } }
struct Message { int type; bool isType(int n) const { return type == n; } };
struct Toolbar {
    int rebuilds = 0;
    bool m_playerIsSetup = true;
    void repopulateSlots() { ++rebuilds; }
    void receive(Message message) {
        #include "toolbar_scene.inc"
    }
};

namespace CuiDragInfoTypes { enum { CDIT_command, CDIT_macro }; }
struct CuiDragInfo {
    int type;
    std::string path;
    bool operator<(CuiDragInfo const &rhs) const { return path < rhs.path; }
};
using ImageStyleCache = std::map<CuiDragInfo, UIImageStyle *>;
using ButtonStyleCache = std::map<CuiDragInfo, UIButtonStyle *>;
ImageStyleCache images;
ButtonStyleCache buttons;
std::map<int, UIImageStyle *> s_fallback;
std::map<int, UIButtonStyle *> s_fallbackButton;
ImageStyleCache &GetImageStyleCache() { ++cacheAccesses; return images; }
ButtonStyleCache &GetButtonStyleCache() { ++cacheAccesses; return buttons; }
UIImageStyle *GetFallback() { ++cacheAccesses; return s_fallback.empty() ? nullptr : s_fallback.at(0); }
UIButtonStyle *GetFallbackButton() { ++cacheAccesses; return s_fallbackButton.empty() ? nullptr : s_fallbackButton.at(0); }
enum StylePath { isl_fallback, isl_fallback_btn, isl_mood, isl_social, isl_ui, isl_commands,
                 isl_jedi, isl_state, isl_posture, isl_music, isl_faction };
std::string GetStylePath(StylePath path) {
    ++pathResolutions;
    if (path == isl_fallback) return "/styles.fallback";
    if (path == isl_fallback_btn) return "/styles.fallbackButton";
    if (path == isl_ui) return "/styles.ui.";
    return "/styles.other.";
}
struct CuiIconManager {
    static int getActiveStyleMapIndex() { return 0; }
    static std::string findIconPath(CuiDragInfo const &info) { ++pathResolutions; return info.path; }
    static std::string findButtonPath(CuiDragInfo const &) { ++pathResolutions; return "/styles.button"; }
    static UIImageStyle *getFallback();
    static UIButtonStyle *getFallbackButton();
    static UIImageStyle *findIconImageStyle(std::string const &, bool);
    static UIImageStyle *findIconImageStyle(CuiDragInfo const &);
    static UIButtonStyle *findButtonStyle(CuiDragInfo const &);
    static UIImageStyle *findIcon(std::string const &);
};
#include "toolbar_methods.inc"

using Icons = CuiIconManager;
constexpr Message scene{Game::Messages::SCENE_CHANGED};
const CuiDragInfo command{CuiDragInfoTypes::CDIT_command, "/styles.command.sit"};
const CuiDragInfo macro{CuiDragInfoTypes::CDIT_macro, "/styles.ui.macro"};
const CuiDragInfo missing{CuiDragInfoTypes::CDIT_command, "/styles.command.unknown"};

void normalUse() {
    Toolbar bar;
    bar.receive(Message{2});
    CHECK(bar.rebuilds == 0 && bar.m_playerIsSetup);
    bar.receive(scene);
    bar.receive(scene);
    CHECK(bar.rebuilds == 2 && !bar.m_playerIsSetup);
    CHECK(Icons::findIconImageStyle(command) == &image);
    CHECK(Icons::findButtonStyle(command) == &button);
    CHECK(Icons::findIconImageStyle(missing) == &fallback);
    CHECK(Icons::getFallbackButton() == &fallbackButton);
    int before = lookups;
    CHECK(Icons::getFallback() == &fallback && Icons::getFallbackButton() == &fallbackButton);
    CHECK(Icons::findIconImageStyle(command) == &image && Icons::findButtonStyle(command) == &button);
    CHECK(lookups == before && image.attached == 1 && button.attached == 1);
    CHECK(Icons::findIcon("macro") == &macroIcon);
    CHECK(Icons::findIconImageStyle(macro) == &macroIcon && !images.count(macro));
    CHECK(Icons::findIconImageStyle("/styles.command.alias", true) == &image);
    CHECK(Icons::findIconImageStyle("/styles.command.absolute", true) == &image);
    CHECK(Icons::findIconImageStyle("/styles.space.command.sit", true) == &image);
    CHECK(!Icons::findIconImageStyle("/styles.space.command.sit", false));
}

void unavailable() {
    managerCalls = lookups = cacheAccesses = pathResolutions = 0;
    if (!ready || !root) {
        Toolbar bar;
        bar.receive(scene);
        CHECK(!bar.rebuilds && !bar.m_playerIsSetup);
    }
    CHECK(!Icons::findIconImageStyle(command));
    CHECK(!Icons::findIconImageStyle(macro));
    CHECK(!Icons::findIconImageStyle(command.path, true));
    CHECK(!Icons::findButtonStyle(command));
    CHECK(!Icons::getFallback() && !Icons::getFallbackButton());
    CHECK(!Icons::findIcon("macro"));
    CHECK(!lookups && !cacheAccesses && !pathResolutions);
    if (!ready || !s_installed) CHECK(!managerCalls);
}

int main() {
    normalUse();
    Toolbar bar;
    managerCalls = 0;
    exiting = true;
    bar.receive(scene);
#if FIXED
    CHECK(!bar.rebuilds && bar.m_playerIsSetup && !managerCalls);
    ready = false;
    bar.receive(scene);
    CHECK(!bar.rebuilds && !managerCalls);
    exiting = false;
    unavailable();
    ready = true;
    root = nullptr;
    unavailable();
    root = &page;
    s_installed = false;
    unavailable();
    s_installed = true;
    normalUse();
    std::puts("PASS shutdown, missing manager/root, removed icon manager, cache safety and normal use");
#else
    CHECK(bar.rebuilds == 1);
    root = nullptr;
    CHECK(Icons::findIconImageStyle(command) == &image);
    bool trapped = false;
    try { Icons::findIconImageStyle(macro); } catch (MissingRoot const &) { trapped = true; }
    CHECK(trapped);
    std::puts("PASS original rebuilds during shutdown, returns stale cached icon and reaches null root");
#endif
}
