"""Offline replay in an x64 MSVC developer shell.

python -I -B logs_test.py <GameNetwork.cpp> <focus-fixed Os.cpp>

The test builds three translation units in a disposable directory. No game
installation, launcher, network connection, or diagnostic from a player is used.
"""
import datetime as dt
from pathlib import Path
import re
from runpy import run_path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
apply = run_path(str(HERE / "logs.py"))["apply"]
STREAMS = ("netstats", "watchdog", "actions")
MARKER = b"previous session\r\n"


def patched(path):
    src = path.read_text(encoding="ascii")
    out = apply(path, src)
    crlf = src.replace("\n", "\r\n")
    assert apply(path.name, crlf) == out.replace("\n", "\r\n")
    assert '#include "session_log.h"' in out
    assert "SwgClient_x64_netstats.log" not in out and "ms_logPath" not in out
    if path.name == "Os.cpp":
        assert src[src.index("\tvoid formatAddress("):src.index("\tvoid start()")] in out
        assert src[src.index("\t\tif (!DuplicateHandle(", src.index("\tvoid start()")):] in out
    for name, text in ((path, src + " "), (path, crlf + "\n"), ("other.cpp", src), (path, out)):
        try:
            apply(name, text)
        except ValueError:
            continue
        raise AssertionError("Unexpected source accepted")
    start = out.index("\tvoid writeLine(")
    return out[start:out.index("\n\t}", start) + 3]


DRIVER = r"""
#include "session_log.h"
#include <thread>
#include <atomic>
#include <cstdlib>
namespace Stats { void writeLine(char const *, bool); }
namespace Watch { void writeLine(char const *); }
int main(int argc, char** argv)
{
    if (argc != 2) return 1;
    FILETIME created, stopped, kernel, user;
    if (!GetProcessTimes(GetCurrentProcess(), &created, &stopped, &kernel, &user))
        return 2;
    unsigned long long ticks = (static_cast<unsigned long long>(created.dwHighDateTime) << 32) |
        created.dwLowDateTime;
    printf("%llu\n", ticks);
    fflush(stdout);
    if (getchar() != 'g') return 3;
    using namespace OfSessionLog;
    if (!strcmp(argv[1], "late"))
    {
        Watch::writeLine("first");
        puts("ready");
        fflush(stdout);
        if (getchar() != 'g') return 4;
        write(Actions, "collision");
        Stats::writeLine("normal", true);
        return 0;
    }
    if (!strcmp(argv[1], "cap"))
    {
        char line[2047];
        memset(line, 'a', sizeof(line)-1);
        line[sizeof(line)-1]=0;
        for (int i=0; i<4100; ++i)
            write(Actions, line);
        write(Actions, "too late");
        Watch::writeLine("unaffected");
        return 0;
    }
    std::atomic<bool> go(false);
    std::thread workers[8];
    for (int i=0; i<8; ++i)
    {
        workers[i]=std::thread([&,i](){
            while (!go.load()) SwitchToThread();
            if (i==0)
            {
                Stats::writeLine(argv[1], true);
                Stats::writeLine("data", false);
                Stats::writeLine("repeat", true);
            }
            else if (i==1)
            {
                Watch::writeLine(argv[1]);
                Watch::writeLine("watch");
            }
            else
            {
                for (int n=0; n<100; ++n)
                {
                    char line[80];
                    sprintf_s(line, sizeof(line), "%s-%d-%d", argv[1], i, n);
                    SetLastError(7701);
                    write(Actions, line);
                    if (GetLastError()!=7701) std::abort();
                }
            }
        });
    }
    go.store(true);
    for (auto & t: workers) t.join();
    char huge[4096];
    memset(huge, 'b', sizeof(huge)-1);
    huge[sizeof(huge)-1]=0;
    write(Actions, huge);
    write(Actions, NULL);
    write(Actions, "");
    write(Count, "invalid");
    return 0;
}
"""


def compile_test(folder, network, os_source):
    shutil.copyfile(HERE / "session_log.h", folder / "session_log.h")
    (folder / "driver.cpp").write_text(DRIVER, encoding="ascii")
    for unit, path in (("Stats", network), ("Watch", os_source)):
        body = '#include "session_log.h"\nnamespace ' + unit + ' {\n' + patched(path) + '\n}\n'
        (folder / (unit + ".cpp")).write_text(body, encoding="ascii")
    subprocess.run(["cl", "/nologo", "/std:c++14", "/EHsc", "/O2", "/MT", "/W4", "/WX",
                    "/Zc:threadSafeInit-", "/DWIN32_LEAN_AND_MEAN", "/DNOMINMAX",
                    "driver.cpp", "Stats.cpp", "Watch.cpp", "/Fe:tester.exe"],
                   cwd=folder, check=True, timeout=60)
    print("PASS pin checks, LF/CRLF, focus preservation and MSVC multi-unit build")


def start(exe, cwd, mode):
    proc = subprocess.Popen([str(exe), mode], cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        ticks = int(proc.stdout.readline())
        created = dt.datetime(1601, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(microseconds=ticks // 10)
        stem = f"SwgClient_x64_{created:%Y%m%d-%H%M%S}-{proc.pid}"
        return proc, stem
    except BaseException:
        proc.kill()
        proc.wait()
        raise


def signal(proc):
    proc.stdin.write(b"g")
    proc.stdin.flush()


def finish(proc):
    remaining, _ = proc.communicate(timeout=20)
    assert proc.returncode == 0 and not remaining


def verify(folder, stem, tag):
    stats, watch, actions = [(folder / f"{stem}_{kind}.log").read_bytes() for kind in STREAMS]
    assert watch == f"{tag}\r\nwatch\r\n".encode("ascii")
    assert re.fullmatch(rb"\d\d:\d\d:\d\d  " + tag.encode("ascii") +
                        rb"\r\n\d\d:\d\d:\d\d  data\r\n\d\d:\d\d:\d\d  repeat\r\n", stats)
    assert sorted(actions.split(b"\r\n")) == sorted([b""] + [
        f"{tag}-{i}-{n}".encode("ascii") for i in range(2, 8) for n in range(100)])


def test(exe, cwd):
    folder = exe.parent
    untouched = set()
    expected = set()

    def reserve(name):
        with (folder / name).open("xb") as file:
            file.write(MARKER)
        untouched.add(name)

    for old in (*STREAMS, "profile", "graphics", "20010101-010101-1_actions"):
        reserve(f"SwgClient_x64_{old}.log")
    workers = []
    try:
        for i in range(5):
            tag = f"session{i}"
            proc, stem = start(exe, cwd, tag)
            workers.append((proc, stem, tag))
        # Simulate a PID reused in the same second with just one old log.
        reserve(workers[0][1] + "_actions.log")
        for proc, _, _ in workers:
            signal(proc)
        for i, (proc, stem, tag) in enumerate(workers):
            finish(proc)
            if i == 0:
                stem += "-1"
            verify(folder, stem, tag)
            expected.update(f"{stem}_{kind}.log" for kind in STREAMS)
        print("PASS five simultaneous processes, 40 threads, UTC stems, PID reuse and line isolation")

        proc, stem = start(exe, cwd, "late")
        workers.append((proc, stem, "late"))
        signal(proc)
        assert proc.stdout.readline().strip() == b"ready"
        # A stalled client can remain open while the player copies the log.
        assert (folder / (stem + "_watchdog.log")).read_bytes() == b"first\r\n"
        reserve(stem + "_actions.log")
        signal(proc)
        finish(proc)
        assert (folder / (stem + "_watchdog.log")).read_bytes() == b"first\r\n"
        expected.update(f"{stem}_{kind}.log" for kind in STREAMS[:2])

        proc, stem = start(exe, cwd, "blocked")
        workers.append((proc, stem, "blocked"))
        for i in range(16):
            reserve(stem + (f"-{i}" if i else "") + "_netstats.log")
        signal(proc)
        finish(proc)
        print("PASS live readback, late file collision and unavailable stem fail harmlessly")

        proc, stem = start(exe, cwd, "cap")
        workers.append((proc, stem, "cap"))
        signal(proc)
        finish(proc)
        assert (folder / (stem + "_actions.log")).read_bytes() == (b"a" * 2046 + b"\r\n") * 4096
        assert (folder / (stem + "_watchdog.log")).read_bytes() == b"unaffected\r\n"
        expected.update(f"{stem}_{kind}.log" for kind in STREAMS[1:])
        assert all((folder / name).read_bytes() == MARKER for name in untouched)
        assert {p.name for p in folder.glob("*.log")} == expected | untouched
        assert not list(cwd.iterdir())
        print("PASS 8 MiB cap, legacy logs untouched, Unicode game directory and independent working directory")
    finally:
        for proc, _, _ in workers:
            if proc.poll() is None:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 3:
        raise RuntimeError(__doc__)
    with TemporaryDirectory(prefix="session-check-") as directory:
        root = Path(directory)
        compile_test(root, Path(sys.argv[1]), Path(sys.argv[2]))
        game, cwd = root / "Game \u6e2c\u8a66", root / "elsewhere"
        game.mkdir()
        cwd.mkdir()
        exe = game / "tester.exe"
        shutil.copyfile(root / "tester.exe", exe)
        test(exe, cwd)
