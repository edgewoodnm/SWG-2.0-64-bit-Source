// Small stand-ins for the client state touched by the injected blocks.
#ifdef NDEBUG
#error Enable assertions
#endif
#include <cassert>
#include <iostream>
#include <queue>
#include <string>
#include <vector>

struct NetworkId
{
    enum { cms_invalid = -1 };
    NetworkId(int id) : value(id) {}
    bool operator!=(NetworkId const &rhs) const { return value != rhs.value; }
    int value;
};
namespace GroundCombatActionManagerX64 { std::vector<int> s_predictions{1, 2}; }
struct Timer
{
    float value = 1.f;
    void setExpireTime(float t) { value = t; }
};
Timer s_throttleTimer, s_postureTransitionTimer, s_weaponReloadTimer;
NetworkId s_postureTransitionTargetNetworkId(77), s_secondaryAttackLocCell(88);
bool s_attemptPrimaryAttack = true, s_attemptSecondaryAttack = true, s_repeatPrimaryAttack = true;
bool s_secondaryAttackFromToolbar = true, s_executedSecondaryAttack = true;
bool s_attemptWalkForward = true, s_cancelAutoRun = true, s_attemptDefaultAction = true;
bool s_wantSecondaryAttackLoc = true, s_secondaryAttackLocValid = true;
bool s_wasPrimaryPostureTransitionTimerUsed = true, s_wasSecondaryPostureTransitionTimerUsed = true;
int s_secondaryAttackLocMinRange = 1, s_secondaryAttackLocMaxRange = 2;
int s_shotsTillWeaponReload = 5, s_failedTestCodesShownPrimary = 6, s_failedTestCodesShownSecondary = 7;
int s_secondaryActionObject = 3;
std::string s_secondaryActionName = "occupied";
// COMBAT

bool firstSceneOnConnection = true;
static void scene(NetworkId objectId)
{
// NETWORK
}

bool ms_installed = true;
bool ms_isSecondaryCommand = true, s_commandsAreNowFromToolbar = true, s_useCombatTargeting = true;
float ms_cutoffTime = 5.f;
double ms_timeUntilPrimaryCommandExecuteCompletes = 3, ms_timeUntilSecondaryCommandExecuteCompletes = 2;
std::queue<int> ms_clientOnlyQueue;
std::vector<int> ms_commandQueue{9};
int standardCalls = 0;
static void clear(bool player)
{
// QUEUE
    if (player)
        ++standardCalls;
}

struct CuiAction { virtual ~CuiAction() = default; };
struct SwgCuiToolbarAction : CuiAction {};
struct CuiActions { enum { toolbarSlot00 = 0 }; };
struct CuiActionManager
{
    static CuiAction const *boundSlot;
    static CuiAction const *findAction(int) { return boundSlot; }
    static void removeAction(CuiAction const *a)
    {
        assert(a && a == boundSlot);
        boundSlot = nullptr;
    }
};
CuiAction const *CuiActionManager::boundSlot = nullptr;
struct Game
{
    static bool ready;
    static bool getPlayer() { return ready; }
    static bool getPlayerObject() { return ready; }
    static int getHudSceneType() { return 1; }
};
bool Game::ready = true;
struct Hud;
Hud *s_activeToolbar = nullptr;
struct Hud
{
    int m_sceneType = 1;
    bool active = true;
    int renewals = 0;
    SwgCuiToolbarAction action;
    SwgCuiToolbarAction *m_action = nullptr;
    bool isActive() const { return active; }
    void stopProcessingActions() { m_action = nullptr; }
    void startProcessingActions()
    {
        assert(!CuiActionManager::boundSlot);
        CuiActionManager::boundSlot = m_action = &action;
    }
    void updateKeyBindings() { ++renewals; }
    void refresh()
    {
// BIND
    }
};

int main()
{
    scene(4);
    assert(!firstSceneOnConnection && GroundCombatActionManagerX64::s_predictions.empty());
    assert(!s_attemptPrimaryAttack && !s_repeatPrimaryAttack && !s_attemptSecondaryAttack);
    assert(!s_secondaryActionObject && s_secondaryActionName.empty() && s_throttleTimer.value == 0.f);
    s_attemptPrimaryAttack = true;
    scene(4);
    assert(s_attemptPrimaryAttack);
    scene(5);
    assert(!s_attemptPrimaryAttack);
    firstSceneOnConnection = true;
    s_attemptPrimaryAttack = true;
    scene(5);
    assert(!s_attemptPrimaryAttack);
    ms_clientOnlyQueue.push(10);
    clear(true);
    assert(standardCalls == 1 && !ms_clientOnlyQueue.empty() && !ms_commandQueue.empty());
    ms_installed = false;
    clear(false);
    assert(!ms_commandQueue.empty());
    ms_installed = true;
    clear(false);
    assert(standardCalls == 1 && ms_clientOnlyQueue.empty() && ms_commandQueue.empty());
    assert(ms_cutoffTime == 0.f && !ms_isSecondaryCommand && !s_commandsAreNowFromToolbar && !s_useCombatTargeting);
    Hud current, stale;
    stale.refresh();
    assert(s_activeToolbar == &stale && stale.renewals == 1);
    stale.active = false;
    current.refresh();
    assert(s_activeToolbar == &current && current.renewals == 1 && CuiActionManager::boundSlot == &current.action);
    stale.refresh();
    current.refresh();
    assert(current.renewals == 1 && stale.renewals == 1);
    CuiAction foreign;
    CuiActionManager::boundSlot = &foreign;
    current.refresh();
    assert(CuiActionManager::boundSlot == &foreign && current.renewals == 1);
    CuiActionManager::boundSlot = nullptr;
    current.m_sceneType = 2;
    current.refresh();
    assert(!CuiActionManager::boundSlot);
    current.m_sceneType = 1;
    Game::ready = false;
    current.refresh();
    assert(!CuiActionManager::boundSlot);
    Game::ready = true;
    current.refresh();
    assert(CuiActionManager::boundSlot == &current.action && current.renewals == 2);
    std::cout << "PASS detached queue, character and connection transitions, zoning and HUD action ownership.\n";
}
