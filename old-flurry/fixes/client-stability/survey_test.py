"""Run in an x64 VS developer shell with the path to the client's src directory.

No game build, network access or source writes. Replay actual original and
overlaid survey methods against a synthetic tree, queue, resource list and map.
"""
from pathlib import Path
from runpy import run_path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
apply = run_path(str(HERE / "survey.py"))["apply"]
PAGE = Path("game/client/library/swgClientUserInterface/src/shared/page/SwgCuiSurvey.cpp")
MANAGER = Path("engine/client/library/clientUserInterface/src/shared/core/CuiSurveyManager.cpp")


def check_input(path):
    src = path.read_text("ascii")
    updated = apply(path.name, src)
    crlf = src.replace("\n", "\r\n")
    assert updated != src
    assert apply(path, crlf) == updated.replace("\n", "\r\n")
    for name, text in (("unknown.cpp", src), (path, updated), (path, src + " "), (path, crlf + "\n")):
        try:
            apply(name, text)
        except ValueError:
            continue
        raise AssertionError("Unexpected source accepted")
    return src, updated


def method(text, sig):
    start = text.index(sig)
    return text[start:text.index("\n}", start) + 2] + "\n"


STUBS = r"""
#define _CRT_SECURE_NO_WARNINGS
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <functional>
#include <map>
#include <string>
#include <tuple>
#include <vector>
#define CHECK(x) do { if (!(x)) { std::printf("FAILED line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)
#define NOT_NULL(x) CHECK(x)
#define IGNORE_RETURN(x) (void)(x)
#define DEBUG_FATAL(x,y) CHECK(!(x))
using std::string;
struct NetworkId {
    int id;
    NetworkId(int n=0):id(n){}
    bool operator==(NetworkId n) const { return id==n.id; }
    bool operator!=(NetworkId n) const { return id!=n.id; }
    bool operator<(NetworkId n) const { return id<n.id; }
    static NetworkId const cms_invalid;
};
NetworkId const NetworkId::cms_invalid(0);
namespace Unicode {
    using String=std::string;
    const String emptyString;
    String narrowToWide(String n){return n;}
    String wideToNarrow(String n){return n;}
}
using Call=std::tuple<string,int,string>;
std::vector<Call> calls;
namespace ClientCommandQueue {
    int enqueueCommand(string name,NetworkId tool,string selected) {
        calls.emplace_back(name,tool.id,selected);
        return 1;
    }
}
struct Label { int localize() const { return id; } int id; };
namespace CuiStringIdsResource { Label survey_notool{1}, survey_noresource{2}; }
namespace CuiStringIds { Label survey_select_resource{3}, survey_nothingfound{4}; }
int lastMessage;
namespace CuiSystemMessageManager { void sendFakeSystemMessage(int i){lastMessage=i;} }
namespace CuiMessageBox { void createInfoBox(int i){lastMessage=i;} }
namespace DataProperties { namespace TypeTree { enum {Text, Selectable, ColorIndex}; } }
struct UIWidget { std::function<void()> pressed; void Press(){pressed();} };
struct UIMessage { enum {LeftMouseDoubleClick}; int Type, MouseCoords; };
struct UIDataSourceContainer {
    string name;
    std::vector<UIDataSourceContainer*> children;
    bool enabled=false;
    void Clear(){for(auto p: children)delete p;children.clear();}
    ~UIDataSourceContainer(){Clear();}
    void Attach(int){}
    void Detach(int){}
    void SetName(string n){name=n;}
    void AddChild(UIDataSourceContainer *p){children.push_back(p);}
    size_t GetChildCount() const {return children.size();}
    string GetName() const {return name;}
    void SetProperty(int key,string value){if(key==DataProperties::TypeTree::Selectable)enabled=(value=="true");}
    bool GetPropertyBoolean(int key,bool & b){b=enabled;return key==DataProperties::TypeTree::Selectable;}
};
struct UITreeView: UIWidget {
    UIDataSourceContainer root, *current=&root;
    long row=-1;
    bool lookup=true;
    std::function<void()> notify;
    std::vector<UIDataSourceContainer*> rows;
    void add(UIDataSourceContainer *node){
        for(auto child:node->children){rows.push_back(child);add(child);}
    }
    void SetDataSourceContainer(UIDataSourceContainer *node){
        current=node;
        rows.clear();
        if(node)add(node);
    }
    UIDataSourceContainer *GetDataSourceContainer(){return current;}
    UIDataSourceContainer *GetDataSourceContainerAtRow(long i){
        return i>=0 && size_t(i)<rows.size()?rows[size_t(i)]:nullptr;
    }
    void SelectRow(long i){row=i;if(notify)notify();}
    void RemoveRowSelection(long i){if(i>=0){SelectRow(-1);if(notify)notify();}}
    long GetLastSelectedRow(){return row;}
    bool FindDataNodeByDataSource(UIDataSourceContainer &node,int &i){
        auto it=std::find(rows.begin(),rows.end(),&node);
        i=int(it-rows.begin());
        return lookup && it!=rows.end();
    }
    bool GetRowFromPoint(int at,long &i,void*){i=at;return at>=-1;}
    void SetAllRowsExpanded(bool){}
    void ScrollToRow(int){}
};
struct ResourceClassObject {
    string getResourceClassName(){return "group";}
    ResourceClassObject getFriendlyName(){return *this;}
    string localize(){return "group";}
    ResourceClassObject* getParent(){return nullptr;}
} category;
struct ResourceListForSurveyMessage {
    struct DataItem {string resourceName;NetworkId resourceId;string parentClassName="group";};
    NetworkId tool;
    std::vector<DataItem> items;
    NetworkId getSurveyToolId() const{return tool;}
    auto const& getData() const{return items;}
    string getType() const{return "mineral";}
};
struct Object {} icon;
namespace ResourceTypeManager {
    void setTypeInfo(NetworkId,string,string){}
    ResourceClassObject* findTypeParent(NetworkId){return &category;}
    NetworkId findTypeByName(string){return 1;}
    void findTypeParent(NetworkId,string& name){name="group";}
}
namespace ResourceIconManager {Object* getObjectForClass(string){return &icon;}}
struct Viewer {
    Object* value=nullptr;
    void setObject(Object* o){value=o;}
    void setViewDirty(bool){}
    void setCameraForceTarget(bool){}
    void recomputeZoom(){}
};
struct UIBaseObject {struct DetachFunctor {DetachFunctor(int){} void operator()(int){} };};
struct UIPage { void SetVisible(bool){} void Clear(){} void SetText(string){} };
struct Point {float x,z;};
struct SurveyMessage {
    struct DataItem {Point m_location;float m_efficiency;};
    std::vector<DataItem> items;
    auto const& getData()const{return items;}
};
const float thresholdMin=0.1f, mapBuffer=1.333f;
class SwgCuiSurvey {
public:
    UIWidget button,sample, *m_surveyButton=&button,*m_getCoreSampleButton=&sample;
    UITreeView tree,*m_resourceTree=&tree;
    Viewer viewer,*m_viewer=&viewer;
    UIPage ui,*m_resourceType=&ui,*m_rangeText=&ui,*m_hereIcon=&ui;
    std::vector<NetworkId> m_resources;
    std::vector<int> m_resourceIcons;
    std::vector<UIPage*> m_icons;
    std::map<string,UIDataSourceContainer*> m_resourceTreeMapping;
    NetworkId m_surveyTool;
    string m_resourceName;
    int m_range=0,m_surveyLoc=0;
    float m_minEfficiency=0,m_maxEfficiency=0;
    bool m_hasSurvey=false,m_mapDirty=false;
    SwgCuiSurvey(){
        tree.notify=[this](){OnGenericSelectionChanged(&tree);};
        button.pressed=[this](){OnButtonPressed(&button);};
        sample.pressed=[this](){OnButtonPressed(&sample);};
    }
    void OnButtonPressed(UIWidget*);
    void OnGenericSelectionChanged(UIWidget*);
    bool OnMessage(UIWidget*,const UIMessage&);
    void setResourceData(const ResourceListForSurveyMessage&);
    void setSurveyData(const SurveyMessage&);
    void clearPoints();
    int getRange(const std::vector<SurveyMessage::DataItem>&) const;
    int getDataCenterPoint(const std::vector<SurveyMessage::DataItem>& items){CHECK(!items.empty());return 0;}
    std::pair<float,float> getDataEfficiencyRange(const std::vector<SurveyMessage::DataItem>& items){
        CHECK(!items.empty());return {0.f,1.f};
    }
    void addSurveyIcon(Point,float){m_icons.push_back(&ui);}
};
"""

CASES = r"""
int main(){
    using Manager=CuiSurveyManager;
    Manager::install();
    SwgCuiSurvey ui;
    auto all=[&](){
        calls.clear();
        ui.button.Press();ui.sample.Press();
        Manager::doSurvey();Manager::doGetSample();
    };
    auto allowed=[&](int tool,string name){
        all();
        CHECK(calls.size()==4);
        CHECK(calls[0]==Call("requestSurvey",tool,name));
        CHECK(calls[1]==Call("requestCoreSample",tool,name));
        CHECK(calls[2]==calls[0] && calls[3]==calls[1]);
    };
    auto blocked=[&](){
        all(); CHECK(calls.empty()); CHECK(ui.m_resourceName.empty());
        if (!OLD) CHECK(ui.viewer.value==nullptr);
    };
    ui.setResourceData({1,{{"Copper",20},{"Iron",21}}});
    blocked();
    ui.tree.SelectRow(2);
    allowed(1,"Iron");
    ui.setResourceData({2,{{"Fresh",30}}});
    blocked();
    ui.tree.SelectRow(1);
    allowed(2,"Fresh");
    ui.setResourceData({1,{{"Iron",21},{"Copper",20}}});
    CHECK(ui.tree.row==1);
    allowed(1,"Iron");
    ui.setResourceData({1,{{"Copper",20}}});
    CHECK(ui.tree.row==-1);
#if OLD
    allowed(1,"Iron");
    std::puts("PASS reproduced stale resource on original survey/sample buttons and hotkeys");
#else
    blocked();
    CHECK(lastMessage==2);
    CHECK(Manager::getDefaultResourceForTool(1).empty());
    CHECK(Manager::getDefaultResourceForTool(2)=="Fresh");
    ui.tree.SelectRow(1);
    allowed(1,"Copper");
    calls.clear();
    for(int at:{0,-1,-2,2})ui.OnMessage(&ui.tree,{UIMessage::LeftMouseDoubleClick,at});
    CHECK(calls.empty());
    ui.OnMessage(&ui.tree,{UIMessage::LeftMouseDoubleClick,1});
    CHECK(calls.size()==1 && calls[0]==Call("requestSurvey",1,"Copper"));
    ui.tree.SelectRow(0);blocked();
    ui.tree.SelectRow(1);ui.tree.SelectRow(-1);blocked();
    ui.tree.SelectRow(1);ui.tree.SelectRow(99);blocked();
    ui.tree.SelectRow(1);ui.setResourceData({1,{}});blocked();
    ui.setResourceData({1,{{"Copper",20}}});blocked();
    ui.tree.SelectRow(1);ui.tree.lookup=false;
    ui.setResourceData({1,{{"Copper",20}}});blocked();
    ui.tree.lookup=true;
    ui.tree.SelectRow(1);
    ui.setResourceData({1,{{"Copper",0},{"",22}}});blocked();
    ui.setResourceData({0,{{"Copper",20}}});ui.tree.SelectRow(1);blocked();
    CHECK(lastMessage==1);
    Manager::setDefaultResourceForTool(1,"group");
    ui.setResourceData({1,{{"Copper",20}}});blocked();
    ui.setResourceData({2,{{"Fresh",30}}});allowed(2,"Fresh");
    ui.tree.notify={};
    ui.setResourceData({2,{{"Other",31},{"Fresh",30}}});allowed(2,"Fresh");
    ui.tree.row=1;
    calls.clear();ui.button.Press();ui.sample.Press();CHECK(calls.empty());
    ui.tree.row=2;Manager::setCurrentTool(1);
    ui.button.Press();ui.sample.Press();CHECK(calls.empty());
    Manager::setCurrentTool(2);allowed(2,"Fresh");
    ui.setSurveyData({{{{0,0},0.5f},{{50,50},0.6f}}});
    CHECK(ui.m_hasSurvey && ui.m_mapDirty && ui.m_icons.size()==2);
    ui.setSurveyData({{}});
    CHECK(!ui.m_hasSurvey && !ui.m_mapDirty && ui.m_icons.empty() && lastMessage==4);
    ui.setSurveyData({{{{0,0},0.7f}}});CHECK(!ui.m_hasSurvey && lastMessage==4);
    ui.setSurveyData({{{{1,1},0.8f},{{50,50},0.6f}}});CHECK(ui.m_hasSurvey);
    ui.setResourceData({2,{{"Other",31}}});
    CHECK(!ui.m_hasSurvey && ui.m_icons.empty());blocked();
    std::puts("PASS refreshed lists, per-tool memory, buttons, shortcuts, double-click, invalid rows and survey result guards");
#endif
    Manager::remove();
}
"""


def replay(root):
    if not __debug__:
        raise RuntimeError("Enable assertions for replay")
    if (root / "src" / PAGE).is_file():
        root = root / "src"
    pages = check_input(root / PAGE)
    managers = check_input(root / MANAGER)
    h = (root / MANAGER.with_suffix(".h")).read_text("ascii")
    h = h[h.index("class CuiSurveyManager"):h.index("};") + 2]
    h = h.replace("stdmap<NetworkId, Unicode::String>::fwd", "std::map<NetworkId, Unicode::String>")
    compiler = shutil.which("cl") or shutil.which("g++") or shutil.which("clang++")
    if not compiler:
        raise RuntimeError("Run in an x64 Visual Studio developer shell or install a C++14 compiler")
    with TemporaryDirectory(prefix="survey-test-") as tmp:
        for i, (page, mgr) in enumerate(zip(pages, managers)):
            cpp = STUBS + h + "\n" + mgr[mgr.index("\nNetworkId "):]
            if i:
                cpp += method(page, "static Unicode::String selectedSurveyLeaf")
            for name in ("void OnButtonPressed", "void OnGenericSelectionChanged", "bool OnMessage",
                         "void setResourceData", "void setSurveyData", "void clearPoints", "int getRange"):
                body = method(page, name.replace(" ", " SwgCuiSurvey::"))
                if name == "void setResourceData":
                    # Both versions of the stock tree builder shadow the loop iterator.
                    body = ("#ifdef _MSC_VER\n#pragma warning(push)\n#pragma warning(disable:4456)\n#endif\n"
                            + body + "#ifdef _MSC_VER\n#pragma warning(pop)\n#endif\n")
                cpp += body
            cpp += "#define OLD " + str(1 - i) + "\n" + CASES
            (Path(tmp) / "test.cpp").write_text(cpp, encoding="ascii")
            args = (["/nologo", "/EHsc", "/std:c++14", "/W4", "/WX", "test.cpp", "/Fe:test.exe"]
                    if Path(compiler).stem.lower() == "cl" else
                    ["-std=c++14", "-Wall", "-Wextra", "-Werror", "test.cpp", "-o", "test.exe"])
            subprocess.run([compiler, *args], cwd=tmp, timeout=60, check=True)
            subprocess.run([str(Path(tmp) / "test.exe")], cwd=tmp, timeout=10, check=True)


if __name__ == "__main__":
    replay(Path(sys.argv[1]))
