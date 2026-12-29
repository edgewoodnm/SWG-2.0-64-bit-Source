"""Build and exercise the station script against a compatible local SWG server script tree."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

tests = Path(__file__).resolve().parent
source = tests.parent / "dsrc/sku.0/sys.server/compiled/game/script/structure/of_warehouse_crafting.java"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("classes", type=Path, help="Compiled server tree containing script/base_script.class")
    args = parser.parse_args()
    api = args.classes.resolve(strict=True)
    if not (api / "script/base_script.class").is_file():
        parser.error("Expected a server tree with compiled scripts")
    jdk = Path(os.environ["JAVA_HOME"]) / "bin" if os.getenv("JAVA_HOME") else Path()
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        compiler = [jdk / "javac", "--release", "11", "-encoding", "UTF-8", "-g:none",
                    "-proc:none", "-implicit:none", "-sourcepath", root / "empty"]
        built, harness = root / "compiled", root / "test"
        built.mkdir()
        harness.mkdir()
        subprocess.run([*compiler, "-cp", api, "-d", built, source], check=True)
        cp = os.pathsep.join(map(str, [harness, built, api]))
        subprocess.run([*compiler, "-cp", cp, "-d", harness, *sorted(tests.glob("*.java"))], check=True)
        subprocess.run([jdk / "java", "-Xverify:all", "-ea", "-cp", cp, "script.TestNativeStations"], check=True)


if __name__ == "__main__":
    main()
