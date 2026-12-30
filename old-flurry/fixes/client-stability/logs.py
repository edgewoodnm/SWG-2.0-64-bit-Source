"""Overlay just the two existing diagnostic sinks. Keep the prior focus fixes."""
from hashlib import sha256
from pathlib import PureWindowsPath


FILES = ("GameNetwork.cpp", "Os.cpp")
# Native networking and the previously verified focus build of Os.cpp.
PINS = {
    "GameNetwork.cpp": "c8d1700682a4a3e4b49267a7a7baaef3074786c24fb36c9a8eebdd4252a75879",
    "Os.cpp": "4a61bb6dba7efdf446deb84867baf8a6cfdc3b4f94d2c6f02659f6f0a53425b3",
}


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError("Review session log anchor " + old[:64])
    return src.replace(old, new)


def replace_to(src, first, last, new):
    begin = src.index(first)
    end = src.index(last, begin)
    return once(src, src[begin:end], new)


def network(src):
    anchor = "namespace GameNetworkX64Stats\n{"
    src = once(src, anchor, '#include "session_log.h"\n\n' + anchor)
    return replace_to(src, "\tvoid writeLine(char const * text, bool truncate)",
                      "\tvoid update(ConnectionServerConnection", r'''	void writeLine(char const * text, bool)
	{
		SYSTEMTIME t;
		GetLocalTime(&t);
		char line[1024];
		if (_snprintf_s(line, sizeof(line), _TRUNCATE, "%02d:%02d:%02d  %s",
			t.wHour, t.wMinute, t.wSecond, text) >= 0)
			OfSessionLog::write(OfSessionLog::Netstats, line);
	}

''')


def watchdog(src):
    anchor = "namespace OsWatchdogNamespace\n{"
    src = once(src, anchor, '#include "session_log.h"\n\n' + anchor)
    src = once(src, "// SwgClient_x64_watchdog.log;", "// the process-specific watchdog log;")
    src = replace_to(src, "\tchar   ms_logPath[MAX_PATH]", "\tvoid formatAddress(",
                     r'''
	void writeLine(char const * text)
	{
		OfSessionLog::write(OfSessionLog::Watchdog, text);
	}

''')
    return replace_to(src, "\t\tGetCurrentDirectoryA(sizeof(ms_logPath)", "\t\tif (!DuplicateHandle(", "")


def apply(relpath, text):
    name = PureWindowsPath(relpath).name
    src = text.replace("\r\n", "\n")
    if "\r" in src or ("\r\n" in text and "\n" in text.replace("\r\n", "")):
        raise ValueError("Unexpected line endings in " + name)
    if name not in PINS or sha256(src.replace("\n", "\r\n").encode("ascii")).hexdigest() != PINS[name]:
        raise ValueError("Review session logging input " + name)
    updated = (network if name == FILES[0] else watchdog)(src)
    return updated.replace("\n", "\r\n") if "\r\n" in text else updated



def main():
    """Generate a separate opt-in overlay without changing an existing profile."""
    from argparse import ArgumentParser
    from pathlib import Path
    from apply import overlay, read_source, verify, write_new

    parser = ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Separate client checkout containing src/")
    parser.add_argument("--git", action="store_true", help="Read the pinned local Git revision")
    parser.add_argument("--out", type=Path, help="New output directory, otherwise check in memory")
    args = parser.parse_args()
    files = overlay(args.source, args.git, craft_survey=True)
    net = "src/engine/client/library/clientGame/src/shared/network/GameNetwork.cpp"
    os = "src/engine/shared/library/sharedFoundation/src/win32/Os.cpp"
    files[net] = read_source(args.source, net, args.git)
    header = Path(__file__).with_name("session_log.h").read_bytes().replace(b"\r\n", b"\n")
    verify("session_log.h", header, "db9374f9b0ea9819d88dee74d4c95418e7f49fb6d1cbdfae31e9d4ee69898fb1")
    for name, expected in (
        (net, "b52e1b22d3a72cf4f21f9b60ed8587c2eb161f9137fc309f914baed388493ce0"),
        (os, "01214dd3c0c0525b0c7038c70a9e31ec92f4ca36d84df56757bbfb2e7f4d1291"),
    ):
        src = files[name].replace(b"\r\n", b"\n").decode("ascii")
        files[name] = verify(name, apply(name, src).encode("ascii"), expected)
        files[name.rsplit("/", 1)[0] + "/session_log.h"] = header
    if args.out:
        write_new(args.out, files)
    print("Verified the Dev QA 0.1.29 overlay plus experimental per-process logging.")


if __name__ == "__main__":
    main()
