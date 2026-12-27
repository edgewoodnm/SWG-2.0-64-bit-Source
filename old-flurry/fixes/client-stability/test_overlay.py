"""Check exact source, mixed line endings, regression boundaries and refusals."""
import argparse

from apply import HEADERS, UNITS, Path, overlay, patch


def require(ok, description):
    if not ok:
        raise AssertionError(description)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--git", action="store_true")
    args = parser.parse_args()
    files = overlay(args.source, args.git)
    require(len(files) == 15, "Expected the complete set")
    for path, spec in UNITS.items():
        for bad in (b"", files[path], files[path] + b"\n"):
            try:
                patch(path, bad, spec)
            except ValueError:
                continue
            raise AssertionError(f"Unexpectedly accepted a different source for {path}")
        if not args.git:
            raw = (args.source / path).read_bytes().replace(b"\r\n", b"\n")
            require(patch(path, raw.replace(b"\n", b"\r\n"), spec) == files[path], path)
    units = {Path(k).name: v.decode("latin1") for k, v in files.items()}
    expectations = {
        "Graphics.cpp": ["oldFlurryClaimRecovery();", "backend == wantedBackend",
                         "ms_finishedGraphicsInstall && !ExitChain::isFataling()"],
        "SetupSharedFoundation.cpp": ["if (oldFlurryRecoveryOwner())"],
        "SwgCuiOptGraphics.cpp": ["case SS_graphicsBackend:  return 3;"],
        "PlayerShipController.cpp": ["->model(motionTime,", "->predict(motionTime,",
                                     "!m_autopilotEngaged", "Game::isSpace()"],
        "CuiPreferences.cpp": ["REGISTER_OPTION(commandButtonOpacity);", "machineSpaceCameraElasticity"],
        "DirectInput.cpp": ["windowsKeyEnabledWhenFullscreen", "windowsKeyEnabledWhenWindowed"],
        "OptionManager.cpp": ["machineDiskMatches(fileName", "mergeMachine(*m_registeredOptionList"],
        "SwgCuiOpt.cpp": ["oldFlurryFinishAfkOptions((*m_optionPages)[OT_afk], m_keepSettings);"],
        "SwgCuiOptAfk.cpp": ["if (accept && s_afkDraft->samePilot())"],
    }
    for key, patterns in expectations.items():
        for token in patterns:
            require(token in units[key], f"Missing {token} in {key}")
    for header in HEADERS:
        require(len(files[header]) > 0, header)
    print("PASS. Exact overlay, source refusal and integration checks.")


if __name__ == "__main__":
    main()
