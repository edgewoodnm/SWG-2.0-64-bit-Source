"""Replay the actual patched selection, reply, cancellation and timeout C++ with fake game objects."""
from pathlib import Path
import subprocess
import sys
import tempfile

import craft


STUBS = r"""
#define _CRT_SECURE_NO_WARNINGS
#include <cassert>
#include <cstdlib>
#include <utility>
#include <vector>
#define DEBUG_FATAL(...)
#define WARNING(...)
#define safe_cast static_cast
using List = std::vector<int>;
enum { FS_none, CANCEL_CRAFTING_SESSION_COMMAND, SELECT_SCHEMATIC_COMMAND };
int s_finalState, stopped, cancelled, selected, notifications;
bool s_canManufacture, s_isBioLinked, s_customizationSet;
List s_slotVector, s_transferToSlotPending, s_removeFromSlotPending, s_slotTransferStatus;
struct Draft { int serverCrc, sharedCrc; };
std::vector<Draft> s_schematicVector;
std::pair<int,int> s_currentDraftSchematicCrc;
struct Object { virtual ~Object() = default; };
struct NetworkId {
    int n;
    static const NetworkId cms_invalid;
    bool operator==(NetworkId b) const { return n == b.n; }
    bool operator!=(NetworkId b) const { return n != b.n; }
    bool isValid() const { return n != 0; }
    Object *getObject() const;
};
const NetworkId NetworkId::cms_invalid = {};
using CachedNetworkId = NetworkId;
struct ManufactureSchematicObject : Object {
    NetworkId id;
    bool ready;
    bool isReadyToCraft() const { return ready; }
    NetworkId getNetworkId() const { return id; }
} mockItem;
Object *NetworkId::getObject() const { return mockItem.id==*this ? &mockItem : nullptr; }
struct TangibleObject : Object { void stopCrafting(){ ++stopped; } } mockTool;
namespace NetworkIdManager { Object *getObjectById(NetworkId id) { return id.n==7 ? &mockTool : nullptr; } }
namespace Game {
    bool loading; float t; NetworkId actor;
    float getElapsedTime(){return t;}
    NetworkId getPlayerNetworkId(){return actor;}
    bool isSceneLoading(){return loading;}
    bool getSinglePlayer(){return false;}
}
namespace Unicode { const char *narrowToWide(const char *s){return s;} const char *emptyString = ""; }
namespace Crafting {
    enum CraftingStage { CS_none, CS_selectDraftSchematic, CS_assembly, CS_experiment };
    CraftingStage stage;
}
struct MessageQueueDraftSlots {
    NetworkId toolId;
    NetworkId getToolId() const { return toolId; }
    NetworkId getManfSchemId() const { return {42}; }
    NetworkId getPrototypeId() const { return {11}; }
    List getSlots() const {return {1};}
    bool canManufacture() const {return true;}
};
struct Controller {} player;
Controller *findController(){return &player;}
namespace ClientCommandQueue {
    void enqueueCommand(int command,NetworkId,const char *) {
        if(command==CANCEL_CRAFTING_SESSION_COMMAND) ++cancelled;
        else { assert(command==SELECT_SCHEMATIC_COMMAND); ++selected; }
    }
}
namespace CuiCraftManagerSimulator { void stopCrafting(){abort();} void requestDraftSlots(){abort();} }
namespace CuiSystemMessageManager { void sendFakeSystemMessage(const char *){++notifications;} }
namespace CuiStringIdsCraft {
    struct Text { const char *localize() const {return "";} };
    Text wait_draft_slots, wait_manf_schem, confirm_cancel, session_ended;
}
namespace Transceivers {
    struct Signal { int count; template<class T> void emitMessage(T){++count;} } draftSlots, sessionEnded;
}
struct Listener;
struct CuiMessageBox {
    enum { GBT_Cancel };
    static CuiMessageBox *createMessageBox(const char *) {static CuiMessageBox box; return &box;}
    static CuiMessageBox *createYesNoBox(const char *) {abort();}
    void addButton(int type,bool def,bool cancel,bool){assert(type==GBT_Cancel && !def && cancel);}
    void setRunner(bool){}
    void connectToMessages(Listener &){}
};
namespace MessageBoxes { CuiMessageBox *waitingDraftSlots, *waitingManfSchem, *confirmCancel; }
struct CuiCraftManager {
    struct Ids { static inline NetworkId craftingTool,craftingToolPending,manufactureSchematic,schematicPrototype; };
    static Crafting::CraftingStage findCurrentStage(){return Crafting::stage;}
    static bool isCrafting(){return Crafting::stage!=Crafting::CS_none;}
    static void stopCrafting(bool,bool=false);
    static void receiveSessionEnded(bool);
    static void requestDraftSlots(int);
    static void receiveDraftSlots(MessageQueueDraftSlots const &);
};
struct UINotificationServer {};
struct UIBaseObject {};
struct UINotification {
    enum Code {Frame};
    virtual void Notify(UINotificationServer *,UIBaseObject *,Code)=0;
    virtual ~UINotification()=default;
};
struct Listener : UINotification {
    void cancelRequest(CuiMessageBox *&box) {box=nullptr;}
"""
REPLAY = r"""
using M=CuiCraftManager;
using Id=M::Ids;
void tick(float t){Game::t=t; s_listener->Notify(nullptr,nullptr,UINotification::Frame);}
void begin(bool direct=false){
    using namespace MessageBoxes;
    assert(!waitingDraftSlots && !waitingManfSchem);
    Crafting::stage=Crafting::CS_selectDraftSchematic;
    Id::craftingTool={7}; Id::craftingToolPending={}; Id::manufactureSchematic={}; Id::schematicPrototype={};
    Game::actor={1}; Game::t=0; Game::loading=false;
    mockItem.id={99}; mockItem.ready=false;
    cancelled=selected=stopped=notifications=0;
    Transceivers::draftSlots.count=Transceivers::sessionEnded.count=0;
    s_schematicVector={{42,9}};
    if(direct) return;
    M::requestDraftSlots(0); M::requestDraftSlots(0);
    assert(selected==1 && waitingDraftSlots);
}
void reply(){Crafting::stage=Crafting::CS_assembly; M::receiveDraftSlots({{7}});}
int main(){
    using namespace MessageBoxes;
    auto &sent=Transceivers::draftSlots.count;
    begin(true); M::receiveDraftSlots({{8}}); assert(!waitingManfSchem && !sent);
    M::receiveDraftSlots({{7}}); assert(waitingManfSchem && !selected);
    mockItem.id={42}; mockItem.ready=true; reply(); assert(!sent && waitingManfSchem);
    onManfSchemReady(mockItem); reply(); assert(sent==1 && !waitingManfSchem && !selected);
    begin(true); mockItem.id={42}; mockItem.ready=true; reply(); reply(); assert(sent==1 && !selected);
    begin(true); reply(); s_listener->endDownload(false); reply();
    assert(!sent && !waitingManfSchem && !selected && stopped==1 && cancelled==1);
    begin(true); Crafting::stage=Crafting::CS_experiment; M::receiveDraftSlots({{7}});
    assert(!waitingManfSchem && !sent);
    begin(true); Id::craftingToolPending={9}; reply(); assert(!waitingManfSchem && !sent);
    begin(true); Game::loading=true; reply(); assert(!waitingManfSchem && !sent);
    begin(); tick(19); M::receiveDraftSlots({{8}}); assert(waitingDraftSlots && !sent);
    reply(); tick(20); assert(waitingManfSchem && !cancelled);
    onManfSchemReady(mockItem); assert(!sent && waitingManfSchem);
    mockItem.id={42}; mockItem.ready=true; onManfSchemReady(mockItem); onManfSchemReady(mockItem); reply(); tick(100);
    assert(sent==1 && !waitingManfSchem && !cancelled);
    begin(); mockItem.id={42}; mockItem.ready=true; reply(); tick(100); assert(sent==1 && !cancelled);
    begin(); reply(); mockItem.id={42}; mockItem.ready=true; tick(20); assert(sent==1 && !cancelled);
    for(bool readyStage:{false,true}) {
        begin(); if(readyStage) reply(); tick(19); assert(!cancelled); tick(20);
        M::stopCrafting(true); reply(); mockItem.id={42}; onManfSchemReady(mockItem); tick(50);
        assert(!sent && cancelled==1 && stopped==1 && notifications==1 && !waitingDraftSlots && !waitingManfSchem);
        begin(); if(readyStage) reply(); s_listener->endDownload(false); tick(25);
        assert(cancelled==1 && stopped==1 && !notifications && !sent);
        begin(); if(readyStage) reply(); M::receiveSessionEnded(false); tick(25);
        assert(!waitingDraftSlots && !waitingManfSchem && !cancelled && !sent);
    }
    begin(); reply(); Game::actor={2}; tick(1); assert(!Id::craftingTool.isValid() && !cancelled && !sent);
    begin(); Id::craftingTool={9}; tick(22); assert(Id::craftingTool.n==9 && !cancelled && !sent);
    begin(); Game::loading=true; tick(1); assert(!cancelled && !waitingDraftSlots);
    begin(); reply(); Crafting::stage=Crafting::CS_experiment; tick(21); assert(!cancelled);
    begin(); reply(); s_transferToSlotPending={1}; tick(21); assert(!cancelled);
    return 0;
}
"""


def fixture(source):
    def function(signature):
        start = source.index(signature)
        return source[start:source.index('\n}', start)+2] + '\n'

    begin = source.index('        // Only watch selection')
    end = source.index('\n\t\t//---', begin)
    result = STUBS + source[begin:end] + '\n} listener;\nListener *s_listener=&listener;\n'
    for name in ('requestDraftSlots', 'receiveDraftSlots', 'receiveSessionEnded', 'stopCrafting'):
        result += function('void CuiCraftManager::' + name + ' ')
    start = source.index('void onManfSchemReady')
    return result + source[start:source.index('\n\t\t} //lint', start)] + '\n}\n' + REPLAY


def main(path):
    if path.is_dir():
        path /= 'src/engine/client/library/clientUserInterface/src/shared/core/CuiCraftManager.cpp'
    original = path.read_bytes().decode('latin1').replace('\r\n', '\n')
    patched = craft.apply(path.name, original)
    crlf = lambda text: text.replace('\n', '\r\n')
    assert craft.apply(path.name, crlf(original)) == crlf(patched)
    for bad in (original + ' ', original.replace('\n', '\r\n', 1), patched):
        try:
            craft.apply(path.name, bad)
        except ValueError:
            pass
        else:
            raise AssertionError('Unexpected input accepted')
    with tempfile.TemporaryDirectory(prefix='craft-replay-') as tmp:
        Path(tmp, 'craft.cpp').write_text(fixture(patched), encoding='latin1')
        subprocess.run(['cl', '/nologo', '/EHsc', '/std:c++17', '/W4', '/WX', '/O2', '/MT',
                        'craft.cpp', '/Fe:craft.exe'], cwd=tmp, check=True)
        subprocess.run([str(Path(tmp, 'craft.exe'))], check=True, cwd=tmp)
    print('PASS UI and macro selection, slot and schematic waits, timeout, cancellation, ready races, stale replies and session isolation')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
