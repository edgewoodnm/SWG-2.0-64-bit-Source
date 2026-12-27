"""Run the original trade helper against synthetic Java objects. No server required."""
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest

from build import ROBES, ROOT, TRADE

HERE = Path(__file__).resolve().parent
STUBS = {
    "script/obj_id.java": """
package script;
public class obj_id {
    public String name, path, row;
    public boolean attached = true, allowDetach = true;
    public java.util.Set<String> vars = new java.util.HashSet<>(
        java.util.Arrays.asList("noTrade", "notrade", "keep"));
}
""",
    "script/dictionary.java": """
package script;
public class dictionary {
    private final String row;
    public dictionary(String text) { row = text; }
    public String getString(String key) { return "scripts".equals(key) ? row : null; }
}
""",
    "script/library/static_item.java": """
package script.library;
import script.dictionary;
import script.obj_id;
public class static_item {
    public static dictionary getMasterItemDictionary(obj_id id) {
        return id.row == null ? null : new dictionary(id.row);
    }
}
""",
    "script/base_script.java": """
package script;
public class base_script {
    protected static final int SCRIPT_CONTINUE = 0;
    protected String getStaticItemName(obj_id id) { return id.name; }
    protected String getTemplateName(obj_id id) { return id.path; }
    protected boolean hasScript(obj_id id, String name) {
        return id.attached && "item.special.nomove".equals(name);
    }
    protected boolean detachScript(obj_id id, String name) {
        if (!id.allowDetach || !hasScript(id, name)) return false;
        id.attached = false;
        return true;
    }
    protected void removeObjVar(obj_id id, String key) { id.vars.remove(key); }
}
""",
    "CheckTrade.java": """
import script.obj_id;
import script.old_flurry.robe_trade;

public class CheckTrade {
    public static void main(String[] args) throws Exception {
        robe_trade rules = new robe_trade();
        int checked = 0;
        for (int i = 1; i < args.length; i += 3) {
            for (int trial = 0; trial <= 6; trial++) {
                obj_id item = new obj_id();
                item.name = trial == 1 ? "unrelated" : args[i];
                item.path = trial == 2 ? "unrelated" : args[i+1];
                item.row = trial == 3 ? null : trial == 4 ? "other" : args[0];
                item.allowDetach = trial != 5;
                item.attached = trial != 6;
                boolean release = trial == 0 && Boolean.parseBoolean(args[i+2]);
                rules.OnAttach(item);
                rules.OnInitialize(item);
                assert item.attached == (trial != 6 && !release);
                assert item.vars.contains("notrade") == !release;
                assert item.vars.contains("noTrade") == !release;
                assert item.vars.contains("keep");
                checked++;
            }
        }
        System.out.println("Synthetic trade cases passed: " + checked);
    }
}
"""}


class Trade(unittest.TestCase):
    def test_java_helper(self):
        path = str(Path(os.environ["JAVA_HOME"]) / "bin") if os.getenv("JAVA_HOME") else None
        javac, java = (shutil.which(tool, path=path) for tool in ("javac", "java"))
        if not javac or not java:
            self.skipTest("Install a JDK 11+ to exercise the Java helper")
        with TemporaryDirectory(dir=HERE) as temp:
            root = Path(temp)
            sources = [HERE / "src/script/old_flurry/robe_trade.java"]
            for name, text in STUBS.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
                sources.append(target)
            subprocess.run([javac, "--release", "11", "-proc:none", "-classpath", temp,
                            "-d", temp, *sources], check=True)
            args = [TRADE]
            for item in ROBES:
                args.extend([item.key, ROOT + item.path + ".iff", str(not item.elder)])
            subprocess.run([java, "-ea", "-cp", temp, "CheckTrade", *args], check=True)


if __name__ == "__main__":
    unittest.main()
