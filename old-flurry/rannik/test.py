"""Compile the project against its synthetic Java harness. No network or server needed."""
from pathlib import Path
from tempfile import TemporaryDirectory
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def jdk(tool):
    home = os.environ.get("JAVA_HOME")
    binary = shutil.which(tool, path=str(Path(home) / "bin") if home else None)
    if not binary:
        raise SystemExit("Install a JDK 11+ and set JAVA_HOME or add its bin directory to PATH.")
    return binary


def main():
    sources = [str(p.relative_to(ROOT)) for d in ("src", "drills", "tests")
               for p in sorted((ROOT / d).rglob("*.java"))]
    with TemporaryDirectory(prefix=".test-", dir=ROOT) as out:
        print("Offline simulation using synthetic fixtures. No server or game assets.", flush=True)
        subprocess.run([jdk("javac"), "--release", "11", "-encoding", "UTF-8", "-proc:none",
                        "-classpath", out, "-d", out, *sources], cwd=ROOT, check=True)
        subprocess.run([jdk("java"), "-ea", "-Xverify:all", "-cp", out,
                        "script.old_flurry.RangeTest"], cwd=ROOT, check=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as err:
        sys.exit(err.returncode)
