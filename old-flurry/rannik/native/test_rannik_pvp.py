"""Compile the actual guard additions from rannik-pvp.patch with synthetic actors."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess

PATCH = Path(__file__).with_name("rannik-pvp.patch")
TEMPLATE = "object/creature/npc/base/of_rannik.iff"


def fixture():
    blocks = {}
    path = None
    for line in PATCH.read_text(encoding="ascii").splitlines():
        if line.startswith("+++ b/"):
            path = line[6:].split("/")[-1]
            blocks[path] = []
        elif line.startswith("+"):
            blocks[path].append(line[1:])
        elif line.startswith("-") and not line.startswith("--- a/"):
            raise ValueError("The companion guards should only add code")
    if set(blocks) != {"PvpRuleSetNormal.cpp", "PvpRuleSetBattlefield.cpp"}:
        raise ValueError("Expected both ground attack rules")
    text = """#include <cassert>
#include <cstdio>
#include <string>
struct Actor {
    bool player;
    const char* name;
    const Actor* master=nullptr;
    const char* getObjectTemplateName() const { return name; }
};
namespace PvpInternal {
    bool isPlayer(Actor const& who) { return who.player; }
}
"""
    for mode in ("Normal", "Battlefield"):
        added = blocks["PvpRuleSet"+mode+".cpp"]
        if added[0] != "#include <cstring>" or "\n".join(added).count(TEMPLATE) != 1:
            raise ValueError(mode+" guard changed, check includes and template")
        text += added[0] + "\n"
        text += "bool " + mode + "(Actor const& actor, Actor const& target, bool previous) {\n"
        if mode == "Normal":
            text += """    bool const actorIsPlayer = PvpInternal::isPlayer(actor);
    bool const targetIsPlayer = PvpInternal::isPlayer(target);
"""
        text += "\n".join(added[1:]) + "\n    return previous;\n}\n"
    return text + """
int main() {
    const std::string templateName("object/creature/npc/base/of_rannik.iff");
    Actor human{true,"player"}, crew{false,templateName.c_str()};
    Actor pet{false,"controlled",&human}, wild{false,"rancor"}, wildPet{false,"controlled",&wild};
    Actor other{false,"object/creature/npc/base/human_base_male.iff"};
    Actor decoy{false,"object/creature/npc/base/of_rannik.iff.extra"}, unknown{false,nullptr};
    Actor named{true,templateName.c_str()};
    int count=0;
    for (auto rule : {Normal,Battlefield}) {
        // Pet rules delegate with the owner's identity. The third argument
        // stands in for the outcome of all pre-existing checks.
        for (auto left : {human,crew,pet,wild,wildPet,other,decoy,unknown,named})
        for (auto right : {human,crew,pet,wild,wildPet,other,decoy,unknown,named})
        for (bool previous : {false,true}) {
            auto const& actor=left.master?*left.master:left;
            auto const& target=right.master?*right.master:right;
            const bool aIsCrew=!actor.player && actor.name==crew.name;
            const bool bIsCrew=!target.player && target.name==crew.name;
            const bool blocked=(aIsCrew && target.player) || (bIsCrew && actor.player);
            if (rule(actor,target,previous)!=(previous && !blocked)) return 1;
            ++count;
        }
    }
    std::printf("PASS %d player and companion rule combinations\\n",count);
}
"""


def check(compiler=None, env=None, cwd=None):
    tool = compiler or os.environ.get("CXX") or shutil.which("c++") or shutil.which("clang++") or shutil.which("cl")
    if not tool:
        raise SystemExit("Put a C++17 compiler on PATH or set CXX to its executable.")
    with TemporaryDirectory(dir=cwd) as folder:
        src = Path(folder)/"guard.cpp"
        src.write_text(fixture(), encoding="ascii")
        exe = Path(folder)/("guard.exe" if os.name=="nt" else "guard")
        if Path(tool).stem.lower()=="cl":
            options = ["/nologo","/std:c++17","/EHsc","/W4","/WX",str(src),"/Fe:"+str(exe)]
        else:
            options = ["-std=c++17","-Wall","-Wextra","-Werror",str(src),"-o",str(exe)]
        subprocess.run([tool,*options],cwd=folder,env=env,check=True)
        return subprocess.check_output([exe],cwd=folder,env=env,text=True).strip()


if __name__=="__main__":
    print(check())
