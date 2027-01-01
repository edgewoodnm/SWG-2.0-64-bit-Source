"""Check the read-only storage patch against sys.server/compiled/game. --java uses a JDK."""
import argparse
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
module = runpy.run_path(str(HERE / "storage.py"))
patch_storage = module["patch_storage"]
LIBRARY, TERMINAL = module["LIBRARY"], module["TERMINAL"]
HOUSE = module["HOUSE"]


def check_sources(server, scratch):
    doc = json.loads((HERE.parent / "bindings.json").read_bytes())
    assert doc["capacity"] == 8000 and doc["objects"][0]["object"].encode() == HOUSE
    before = {key: (server / key).read_bytes() for key in (LIBRARY, TERMINAL)}
    patched = patch_storage(server)
    assert patched.keys() == before.keys()
    guards = []
    for key, count in ((LIBRARY, 2), (TERMINAL, 3)):
        assert before[key] == (server / key).read_bytes(), "input changed"
        lines = patched[key].splitlines(keepends=True)
        original = before[key].splitlines(keepends=True)
        changed = [(a, b) for a, b in zip(original, lines, strict=True) if a != b]
        assert len(changed) == count
        for a, b in changed:
            assert a.rstrip()[:-1] in b and b.count(HOUSE) == 1
            guards.append(b.strip().decode("ascii")[4:-1])
        (scratch / key).parent.mkdir(parents=True)
        (scratch / key).write_bytes(patched[key])
    assert patch_storage(scratch) == patched
    for key in before:
        (scratch / key).write_bytes(b"// local change\n" + before[key].replace(b"\r\n", b"\n"))
    assert patch_storage(scratch) == {
        key: b"// local change\n" + content.replace(b"\r\n", b"\n") for key, content in patched.items()
    }
    for key in before:
        path = scratch / key
        saved = path.read_bytes()
        for name, _, _ in module["_METHODS"][key]:
            path.write_bytes(saved.replace(name.encode() + b"(", name.encode() + b"Changed("))
            try:
                patch_storage(scratch)
            except ValueError:
                pass
            else:
                raise AssertionError(f"Unexpected {name} shape accepted")
        path.write_bytes(saved)
    return guards


def check_java(scratch, guards):
    # Compile the package's capacity script and the actual guarded predicates
    # against a tiny stand-in for object variables and the native item limit.
    src = scratch / "fixture"
    src.mkdir()
    files = {
        "obj_id.java": "package script; public class obj_id { public String template; }",
        "dictionary.java": "package script; public class dictionary {}",
        "base_script.java": """
package script;
import java.util.HashMap;
public class base_script {
    public static final int SCRIPT_CONTINUE = 0;
    static final HashMap<String,Integer> vars = new HashMap<>();
    static int base, retries;
    public static String getTemplateName(obj_id id) { return id.template; }
    public static int getPobBaseItemLimit(obj_id id) { return base; }
    public static int getIntObjVar(obj_id id, String key) { return vars.getOrDefault(key, 0); }
    public static boolean setObjVar(obj_id id, String key, int v) { vars.put(key, v); return true; }
    public static boolean hasObjVar(obj_id id, String key) { return vars.containsKey(key); }
    public static void removeObjVar(obj_id id, String key) { vars.remove(key); }
    public static void messageTo(obj_id id, String method, dictionary p, float delay, boolean save) {
        assert method.equals("retryResidenceStorage");
        retries++;
    }
    public static void LOG(String channel, String text) { throw new AssertionError(text); }
}
""",
        "Check.java": """
package script;
public class Check extends base_script {
    static class player_structure {
        static final String OBJVAR_STRUCTURE_STORAGE_INCREASE = "structureChange.storageIncrease";
    }
    static boolean isIdValid(obj_id id) { return id != null; }
    public static void main(String[] args) throws Exception {
        var script = new script.structure.of_republic_residence_capacity();
        obj_id structure = new obj_id(), terminal = new obj_id();
        String extra = player_structure.OBJVAR_STRUCTURE_STORAGE_INCREASE;
        String override = "structure.capacity_override";
        int increaseAmount = 1;
        for (boolean fixed : new boolean[]{false, true}) {
            structure.template = fixed ? args[0] : "ordinary.iff";
            for (boolean expanded : new boolean[]{false, true}) {
                vars.clear();
                if (expanded) vars.put(extra, 50);
                boolean[] result = { PREDICATES };
                boolean allow = expanded && !fixed;
                assert result[0] == !fixed && result[1] == !fixed;
                assert result[2] == allow && result[3] == !allow && result[4] == allow;
            }
            vars.clear();
            base = 0;
            script.OnAttach(structure);
            if (!fixed) { assert vars.isEmpty() && retries == 0; continue; }
            assert retries == 1 && vars.get(override) == 8000;
            base = 500;
            script.retryResidenceStorage(structure, null);
            assert vars.get(extra) == 7500;
            vars.put(extra, 9000);
            script.OnInitialize(structure);
            assert vars.get(extra) == 7500;
            base = 8000;
            script.OnInitialize(structure);
            assert !vars.containsKey(extra);
        }
    }
}
""".replace("PREDICATES", ",\n".join(guards)),
    }
    for name, source in files.items():
        (src / name).write_text(source, encoding="utf-8")
    script = HERE.parent / "of_republic_residence_capacity.java"
    subprocess.run(["javac", "-proc:none", "-d", ".", *files, str(script)], cwd=src, check=True)
    subprocess.run(["java", "-ea", "-cp", ".", "script.Check", HOUSE.decode()], cwd=src, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("server", type=Path)
    parser.add_argument("--java", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without Python optimization so assertions are enabled.")
    with TemporaryDirectory() as tmp:
        checks = check_sources(args.server, Path(tmp))
        print("Storage source guards, idempotence and mismatch checks passed.")
        if args.java:
            check_java(Path(tmp), checks)
            print("Java storage predicates and simulated capacity checks passed.")
