"""Check six guarded source edits and execute their added code in a standalone fixture."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import apply_login as patch

t = patch.edits
once = t.once


def extract(s,a,z):
    start=s.index(a)
    return s[start:s.index(z,start+len(a))]

def simulation(files):
    fixture_path = t.PREVIOUS / "fixture.cpp"
    fixture = fixture_path.read_text(encoding="ascii")
    assert patch.sha256(fixture.encode("ascii")).hexdigest() == "c5b8a5953b63a26932ddad64c14d0e305095acb2cd7cd21ee98908df92753d5d"
    template=fixture.split('int main()')[0]
    for stem,block in [('ClientCommandQueue',t.QUEUE),('ClientCommandQueue',t.QUEUE_HELPER),
                       ('GameNetwork',t.NETWORK),('GroundCombatActionManager',t.COMBAT),
                       ('CuiRadialMenuManager',t.MENUS),('SwgCuiToolbar',t.HUD_HELPER),
                       ('SwgCuiToolbar',t.BIND),('ConnectionServerConnection',t.OPEN),
                       ('ConnectionServerConnection',t.CLOSE),('ConnectionServerConnection',t.DESTROY)]:
        assert files[stem].count(block)==1,(stem,block[:40])
    template=once(template,'// COMBAT',t.COMBAT+'\n'+t.DECLS)
    template=once(template,'// NETWORK',t.NETWORK)
    template=once(template,'// QUEUE',t.QUEUE)
    template=once(template,'// BIND',t.BIND)
    template=once(template,'static int getHudSceneType() { return 1; }','enum { ST_ground=1 }; static int sceneType; static int getHudSceneType() { return sceneType; }')
    template=once(template,'static void clear(bool player)','extern bool s_clearingPreviousLogin;\nstatic void clear(bool player)')
    template=once(template,'struct Hud;',r"""
int Game::sceneType=1;
struct ClientCommandQueue { static void clear() { ::clear(Game::ready); } };
"""+t.QUEUE_HELPER.replace('namespace { bool s_clearingPreviousLogin = false; }','bool s_clearingPreviousLogin = false;')+t.HUD_HELPER+r"""
struct ClientObject { int id; };
std::string const s_objectKey = "obj";
int selections=0;
struct GroundCombatActionManager {
    static void setCurrentSecondaryAction(std::string const &name, ClientObject *item) {
        ++selections;
        s_secondaryActionName=name;
        s_secondaryActionObject=item?item->id:0;
    }
};
struct Hud;""")
    onscene=extract(files['SwgCuiToolbar'],'void SwgCuiToolbar::onSceneChanged','void SwgCuiToolbar::onCurrentWeaponChanged')
    template=once(template,'    void refresh()',onscene.replace('SwgCuiToolbar::','')+r"""
    std::string slotContents="ability";
    ClientObject *object=nullptr;
    int m_defaultActionSlot=1, displayed=0;
    float m_warmupTimer=1, m_warmupMaxTimer=2, m_executeTimer=3, m_executeMaxTimer=4;
    std::string getActionString(int) { return slotContents; }
    std::string getCommandName(int) { return slotContents; }
    ClientObject *getObjectFromSlot(int) { return object; }
    bool canBeSlotted(ClientObject *item) { return item && item->id>0; }
    void clearCommandDisplayStates(){ ++displayed; }
    void refresh()""")
    r=files['CuiRadialMenuManager']
    lookup=extract(r[r.index('const float currentTime = Game::getElapsedTime ();',r.index('bool findOrRequestCache')):],
                   'const CacheMap::iterator it = s_cacheMap.find (id);','if (Game::getSinglePlayer ())')
    assert 's_pendingResponses.push_back(responseInfo);' in lookup
    template+=r"""
#include <map>
struct ObjectMenuCacheData {
    int clientData=0,combinedData=0,sequence=0,lastCounter=0,lastCondition=0;
    float timestamp=0; bool ok=false,responsePending=false;
};
struct PendingResponseInfo { int networkId=0,sequence=0; float timestamp=0; };
typedef std::map<int,ObjectMenuCacheData> CacheMap;
CacheMap s_cacheMap;
std::vector<PendingResponseInfo> s_pendingResponses;
std::vector<int> s_pendingServerNotifications;
enum { GTM_None=0 };
int s_object=4,s_groundTargetMenuSelection=7,s_groundTargetMode=1,s_sequenceActive=3,s_sequenceGlobal=11;
NetworkId s_groundTargetTokenId(8);
struct Tangible { int getCount() const {return 0;} int getCondition() const {return 0;} };
int calls=0,combinedData=0,sequence=0;
bool requestMenu(int id,int clientData) {
    bool retval=false;
    Tangible *tangible=nullptr;
    const float currentTime=20,expireSeconds=30;
"""+lookup+r"""
    ++s_sequenceGlobal;
    ++calls;
    return retval;
}
"""+t.MENUS
    net=files['GameNetwork']
    emit=files['ConnectionServerConnection']
    template+=r"""
#define DEBUG_FATAL(test, arg) assert(!(test))
#define DEBUG_REPORT_LOG(test,arg) ((void)0)
#define WARNING(test,arg) ((void)0)
namespace Archive { struct ByteStream { int payload=0; void clear(){payload=0;} }; }
struct GameNetworkMessage { int id; void pack(Archive::ByteStream &stream) const {stream.payload=id;} };
int closed=0,cleaned=0,drained=0;
struct Event { void emitMessage(bool) {++closed;} };
namespace Transceivers { Event connectionServerConnectionChanged; }
struct MessageConnectionCallback { explicit MessageConnectionCallback(const char *) {} };
struct ConnectionServerConnection;
struct GameNetwork {
    std::string m_centralServerName;
    ConnectionServerConnection *m_connectionServer=nullptr;
    void receiveConnectionServerConnectionClosed();
    void send(const GameNetworkMessage &,bool);
} network;
GameNetwork *s_instance=&network;
struct GameNetworkConnection { void onConnectionClosed(){++cleaned;} };
"""+t.OWNER+r"""
struct ConnectionServerConnection : GameNetworkConnection {
    bool deferred=true;
    std::vector<int> received;
    ConnectionServerConnection(){
"""+t.OPEN+r"""
        network.m_connectionServer=this;
    }
    ~ConnectionServerConnection(){
"""+t.DESTROY+r"""
    }
    void emitMessage(MessageConnectionCallback const &){network.receiveConnectionServerConnectionClosed();}
    bool isDeferringIncomingPackets() const {return deferred;}
    void endDeferringIncomingPackets(bool){deferred=false; ++drained;}
    void send(Archive::ByteStream const &out,bool){received.push_back(out.payload);}
    void onConnectionClosed();
    void beforePatchClose();
};
"""
    for a in ['void GameNetwork::send(const GameNetworkMessage','void GameNetwork::receiveConnectionServerConnectionClosed ()']:
        template+=extract(net,a,'\n}')+'\n}\n'
    close=extract(emit,'void ConnectionServerConnection::onConnectionClosed()','\n}')+'\n}\n'
    template+=close+once(close,t.CLOSE,'').replace('ConnectionServerConnection::onConnectionClosed()', 'ConnectionServerConnection::beforePatchClose()')
    template+=r"""
void connectionTest(){
    {
        ConnectionServerConnection a,b;
        a.beforePatchClose();
        network.send({1},true);
        network.send({2},true);
        assert(!network.m_connectionServer && b.received.empty() && closed==1);
    }
    cleaned=closed=drained=0;
    {
        ConnectionServerConnection a,b,c;
        b.onConnectionClosed();
        a.onConnectionClosed();
        assert(cleaned==2 && drained==2 && !closed && network.m_connectionServer==&c);
        network.send({1},true);  // toolbar stand-in
        network.send({2},true);  // typed command stand-in
        network.send({3},false); // movement stand-in
        assert((c.received==std::vector<int>{1,2,3}));
        c.onConnectionClosed();
        assert(closed==1 && !network.m_connectionServer && drained==3);
        c.onConnectionClosed();
        assert(closed==1 && cleaned==4);
    }
    assert(!s_newestClusterConnection);
    ConnectionServerConnection normal;
    normal.onConnectionClosed();
    assert(closed==2 && !network.m_connectionServer);
    std::cout << "PASS delayed close control loses sends, replacement delivers all three, ordinary close and buffer cleanup preserved.\n";
}
int main(){
    connectionTest();
    Game::ready=false;
    ms_clientOnlyQueue.push(9);
    clear(false);
    assert(!ms_commandQueue.empty() && !ms_clientOnlyQueue.empty());
    requestMenu(42,7);
    s_pendingServerNotifications.push_back(11);
    s_pendingResponses.clear(); // playerless update on the login screen
    requestMenu(42,7);
    assert(calls==1 && s_pendingResponses.empty() && s_cacheMap.at(42).responsePending);
    scene(4);
    assert(ms_commandQueue.empty() && ms_clientOnlyQueue.empty() && standardCalls==0);
    assert(!s_attemptPrimaryAttack && !s_attemptSecondaryAttack && !s_repeatPrimaryAttack);
    assert(!s_attemptWalkForward && !s_cancelAutoRun && !s_secondaryActionObject);
    assert(!ms_isSecondaryCommand && !s_commandsAreNowFromToolbar && !s_useCombatTargeting);
    assert(ms_cutoffTime==0 && ms_timeUntilPrimaryCommandExecuteCompletes==0 && ms_timeUntilSecondaryCommandExecuteCompletes==0);
    assert(s_secondaryActionName.empty() && GroundCombatActionManagerX64::s_predictions.empty());
    assert(s_cacheMap.empty() && s_pendingServerNotifications.empty() && s_sequenceGlobal==12 && !s_sequenceActive);
    assert(!s_groundTargetMenuSelection && !s_object && !s_groundTargetMode);
    requestMenu(42,7); requestMenu(42,7);
    assert(calls==2 && s_pendingResponses.size()==1 && s_cacheMap.at(42).sequence==12);
    std::cout << "PASS detached queue and object-menu control, fresh request once with new sequence, no old selection.\n";
    Hud stale,active;
    active.refresh();
    assert(!s_activeToolbar && !selections);
    Game::ready=true;
    stale.refresh();
    stale.active=false;
    active.onSceneChanged(true); stale.onSceneChanged(true);
    assert(s_activeToolbar==&active);
    active.refresh(); stale.refresh(); active.refresh();
    assert(active.renewals==1 && stale.renewals==1 && CuiActionManager::boundSlot==&active.action);
    assert(selections==1 && s_secondaryActionName=="ability" && stale.displayed==1);
    CuiAction foreign;
    CuiActionManager::boundSlot=&foreign;
    active.refresh();
    assert(CuiActionManager::boundSlot==&foreign && active.renewals==1);
    CuiActionManager::boundSlot=nullptr;
    active.refresh();
    assert(active.renewals==2 && CuiActionManager::boundSlot==&active.action);
    ms_commandQueue.push_back(6); ms_clientOnlyQueue.push(23); s_attemptPrimaryAttack=true;
    clear(true); resetDetachedQueueForLogin();
    assert(standardCalls==1 && !ms_commandQueue.empty());
    Game::ready=false;
    clear(false);
    scene(4);
    assert(s_attemptPrimaryAttack && !ms_commandQueue.empty() && !ms_clientOnlyQueue.empty() && s_cacheMap.size()==1);
    Game::ready=true; active.refresh();
    assert(selections==1 && active.displayed==0);
    std::cout << "PASS inactive HUD, missing and foreign bindings, attached clear and same-session zoning.\n";
    for(int pass=0;pass<100;++pass){
        Game::ready=false;
        firstSceneOnConnection=(pass%2==0);
        ms_commandQueue.push_back(10);
        ms_clientOnlyQueue.push(3);
        s_attemptPrimaryAttack=true;
        scene(4+((pass+1)/2)%2);
        assert(!s_attemptPrimaryAttack && ms_commandQueue.empty() && ms_clientOnlyQueue.empty() && s_secondaryActionName.empty());
        assert(s_cacheMap.empty() && standardCalls==1);
        Game::ready=true;
        active.slotContents=(pass%2==0)?"heal":"guard";
        active.refresh(); active.refresh();
        assert(s_secondaryActionName==active.slotContents && active.displayed==pass+1 && selections==pass+2);
        assert(!active.m_executeTimer && !active.m_warmupTimer && !active.m_executeMaxTimer && !active.m_warmupMaxTimer);
    }
    Game::ready=false; firstSceneOnConnection=true; scene(4); Game::ready=true;
    Hud space;
    space.m_sceneType=Game::sceneType=2; space.refresh();
    assert(space.displayed==1 && s_restoreSelectedGroundAction);
    Game::sceneType=1; active.slotContents=s_objectKey; active.refresh();
    assert(s_restoreSelectedGroundAction && s_secondaryActionName.empty());
    ClientObject item{27}; active.object=&item; active.refresh(); active.refresh();
    assert(!s_restoreSelectedGroundAction && s_secondaryActionObject==27 && selections==102);
    std::cout << "PASS 100 alternating same-avatar reconnects and changed-avatar returns, ground/space separation and deferred slot restore.\n";
}
"""
    return template

def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("--git", action="store_true")
    cli.add_argument("--compiler", default="cl" if os.name == "nt" else "c++")
    args = cli.parse_args()
    units = patch.build(args.source, args.git)
    assert len(units) == 6
    for name, result in units.items():
        base = patch.read_unit(args.source, name, args.git).replace(b"\r\n", b"\n")
        assert patch.transform(name, base.replace(b"\n", b"\r\n")) == result
        for bad in (b"", result, base + b" "):
            try:
                patch.transform(name, bad)
            except ValueError:
                continue
            raise AssertionError("Accepted changed input for " + name)
    files = {Path(n).stem: raw.decode("latin1") for n, raw in units.items()}
    queue = files["ClientCommandQueue"]
    drain = queue[queue.index("void ClientCommandQueue::executeClientCommands()"):]
    assert drain.index("Entry const e =") < drain.index("ms_clientOnlyQueue.pop();") < drain.index("m_cppHook")
    network = files["GameNetwork"]
    login = network[network.index("void GameNetwork::connectConnectionServer("):]
    assert login.index("firstSceneOnConnection = true;") < login.index("disconnectConnectionServer();")
    assert "else if (s_activeToolbar == this)" in files["SwgCuiToolbar"]
    fixture = simulation(files)
    with TemporaryDirectory() as d:
        scratch = Path(d)
        out = scratch / "export"
        patch.export(args.source, out, units)
        assert {f.relative_to(out).as_posix(): f.read_bytes() for f in out.rglob("*") if f.is_file()} == units
        (scratch / "run.cpp").write_bytes(fixture.encode("ascii"))
        exe = "run.exe" if os.name == "nt" else "run"
        if Path(args.compiler).stem.lower() in ("cl", "clang-cl"):
            flags = ["/nologo", "/W4", "/WX", "/EHsc", "/MT", "/std:c++14", "run.cpp", "/Fe:" + exe]
        else:
            flags = ["-std=c++14", "-Wall", "-Wextra", "-Werror", "run.cpp", "-o", exe]
        subprocess.run([args.compiler, *flags], cwd=scratch, check=True, timeout=90)
        subprocess.run([str(scratch / exe)], cwd=scratch, check=True, timeout=20)


if __name__ == "__main__":
    main()
