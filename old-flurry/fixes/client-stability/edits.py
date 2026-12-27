"""Old Flurry additions only. Indexed against the original LF-normalized source.

Each tuple holds a one-based line, zero-based byte column, number of bytes
to replace, and the inserted text. Replacement spans use LF for each newline.
"""
from pathlib import Path

BASE = "0dc21e65c213a429628aaf3d51f2a6625c108737"
HERE = Path(__file__).resolve().parent


def block(name):
    return (HERE / "blocks" / name).read_text(encoding="ascii")


# Relative path, SHA-256 before and after, and edits in original coordinates.
UNITS = {
    "src/engine/client/library/clientUserInterface/src/shared/core/CuiPreferences.cpp": (
        "7c7bae8fe662ed922d713d6d2facff162134cdf03dda4d5891874d15c6be6493",
        "f2f5d3eced0ae507a4df7659965ef0592d127248928e3e6c946ae4fd01b5bd27",
        [
            (757, 0, 0, '\tREGISTER_OPTION(commandButtonOpacity);\n\tms_commandButtonOpacity = std::max(0.0f, std::min(ms_commandButtonOpacity, 1.0f));\n'),
            (762, 0, 41, block("camera_fallback.inc")),
        ],
    ),
    "src/engine/client/library/clientDirectInput/src/win32/DirectInput.cpp": (
        "f4118fc7d6e9e4a4ffea702bf334ab9690bad521a0ad1be5ad86d1f5b0a5cf5c",
        "9d4c5a370c96d0d2bb9dd5edeb0138e1cdaccc268483c59f3d89b04f074ebda4",
        [
            (22, 0, 0, '#include "sharedUtility/LocalMachineOptionManager.h"\n'),
            (123, 0, 84, ''),
            (318, 0, 0, '\tbool ms_windowsKeyEnabledWhenFullscreen;\n\tbool ms_windowsKeyEnabledWhenWindowed;\n'),
            (493, 0, 84, ''),
            (509, 0, 196, ''),
            (532, 60, 0, 's'),
            (532, 94, 0, 's'),
            (707, 9, 0, 's'),
            (716, 2, 0, 's'),
            (727, 9, 0, 's'),
            (736, 2, 0, 's'),
            (1949, 0, 0, block("windows_keys.inc")),
        ],
    ),
    "src/engine/client/library/clientGraphics/src/win32/Graphics.cpp": (
        "e7830ac9b5c3f6703b34031db093092d54a5e0b97eefa7242c3e17a852043f66",
        "003cbee6e272e528b32c9cbf78c0e6bc78581319b50ad6045bceab90046772bb",
        [
            (53, 0, 0, 'extern bool oldFlurryRecoveryOwner();\nextern void oldFlurryClaimRecovery();\n\n'),
            (55, 0, 0, '\tbool ms_finishedGraphicsInstall = false;\n'),
            (109, 64, 1, '4'),
            (388, 0, 0, '\toldFlurryClaimRecovery();\n\tint const initialBackend = wantedBackend;\n'),
            (389, 0, 0, '\tif (oldFlurryRecoveryOwner())\n'),
            (394, 57, 0, 'backend == wantedBackend && '),
            (395, 28, 1, '> 0 ? 2 :'),
            (422, 0, 0, '\tif (oldFlurryRecoveryOwner())\n'),
            (447, 5, 0, 'oldFlurryRecoveryOwner() && wantedBackend == initialBackend && '),
            (457, 0, 0, '\tif (oldFlurryRecoveryOwner())\n'),
            (542, 0, 0, '\tif (oldFlurryRecoveryOwner())\n'),
            (586, 0, 0, '\tms_finishedGraphicsInstall = true;\n'),
            (602, 0, 1, '\tif (oldFlurryRecoveryOwner() && ms_finishedGraphicsInstall && !ExitChain::isFataling())\n    {\n        IGNORE_RETURN(DeleteFileA(cms_graphicsStartMarker));\n        '),
            (603, 0, 1, '        '),
            (604, 0, 0, '    }\n'),
            (605, 0, 1, '    '),
            (1300, 5, 0, 'oldFlurryRecoveryOwner() && '),
        ],
    ),
    "src/engine/shared/library/sharedUtility/src/shared/OptionManager.cpp": (
        "2d668edf0386582bbdd03f73cf35e7fc2a42aec76f83d147b8d81c517cbfd6c6",
        "d82e882f11654116a87d2166fb970c94ff2fc5ef2080a38103b2a7edb2cfa5fa",
        [
            (41, 0, 0, block("machine_merge.inc") + "\n"),
            (153, 0, 0, '    if (s_machineOwner==this)\n    {\n        delete s_machineValues;\n        s_machineValues=nullptr;\n        s_machineOwner=nullptr;\n    }\n\n'),
            (172, 0, 1, '\tif (!s_machineOwner && !strcmp(fileName, "local_machine_options.iff") && m_registeredOptionList->empty())\n    {\n        s_machineOwner=this;\n        s_machineValues=new MachineValues;\n    }\n\n    '),
            (214, 0, 0, block("machine_save.inc")),
            (264, 0, 0, '    if (s_machineOwner==this)\n        s_machineValues->push_back(machineValue(option));\n'),
            (278, 0, 0, '    if (s_machineOwner==this)\n        s_machineValues->push_back(machineValue(option));\n'),
            (292, 0, 0, '    if (s_machineOwner==this)\n        s_machineValues->push_back(machineValue(option));\n'),
            (306, 0, 0, '    if (s_machineOwner==this)\n        s_machineValues->push_back(machineValue(option));\n'),
            (321, 0, 0, '    if (s_machineOwner==this)\n        s_machineValues->push_back(machineValue(option));\n'),
        ],
    ),
    "src/engine/client/library/clientGame/src/shared/controller/PlayerShipController.cpp": (
        "873fbb1c92340e40270f6d049178838ff459b163745e0b6eaa62849de7bd52d0",
        "837633e1cf797a5a08b4c74cb199db8a13264f1379a9601c466a6a928cb6b011",
        [
            (57, 0, 0, '#include "sharedObject/AlterScheduler.h"\n#include "flight_step.h"\n'),
            (751, 0, 2, block("pilot_step.inc") + " " * 8),
            (751, 29, 11, 'motionTime'),
            (802, 37, 11, 'motionTime'),
        ],
    ),
    "src/engine/shared/library/sharedFoundation/src/win32/SetupSharedFoundation.cpp": (
        "a7ff15839cce32ffff556c7e39527b9fcbf2f6cb21d95ae064d17f10ab953a61",
        "b1844ad13ff0cfcbbeb4b24001b80ab25ba9552ce9dbd1256f75a4dfc3234bed",
        [
            (40, 0, 0, '\n#include "recovery_owner.h"\n'),
            (158, 0, 0, '\t\tif (oldFlurryRecoveryOwner())\n\t\t{\n'),
            (188, 0, 0, '\n\t\t}\n'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/core/SwgCuiManager.cpp": (
        "eca3c9927cc9012abfdaa971e0ca784cf6c3067f5683e855980d5082d80a4357",
        "8180e313aed4b806e3078e4bd1cc2b3985c6b66167d0debdc1cded3ee141ffd3",
        [
            (59, 0, 0, '#include "sharedUtility/LocalMachineOptionManager.h"\n'),
            (322, 0, 0, '\t\t\t\t\t\t\t// Missing profile keys must not inherit the previous pilot\'s camera.\n\t\t\t\t\t\t\tCuiPreferences::setSpaceCameraElasticity(LocalMachineOptionManager::findFloat(\n\t\t\t\t\t\t\t\t"ClientUserInterface", "spaceCameraElasticity", CuiPreferences::getSpaceCameraElasticityDefault()));\n'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOpt.cpp": (
        "81322c30c1b44490d6e9963979f16a3ecc19cf69fb3fad1673c05dfad6a4adb2",
        "8899ef07939b08a4625825ab587c964e4bc680d770aef9bfc91db47dd9de04be",
        [
            (37, 0, 0, '\nvoid oldFlurryFinishAfkOptions(SwgCuiOptBase const *, bool);\n'),
            (176, 0, 0, '\toldFlurryFinishAfkOptions((*m_optionPages)[OT_afk], false);\n'),
            (222, 0, 0, '\toldFlurryFinishAfkOptions((*m_optionPages)[OT_afk], m_keepSettings);\n'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptAfk.cpp": (
        "774ea8becee3a9559a0f5597ba1641207057cfc00ef14b228402426e72bf1fd3",
        "3528794ec17b5cb4d73cff045e145bdc4e1667eab490972eca032189a479723a",
        [
            (17, 0, 0, block("afk_draft.inc") + "\n"),
            (49, 0, 0, '\toldFlurryFinishAfkOptions(this, false);\n'),
            (65, 0, 1, '    '),
            (66, 0, 544, block("afk_refresh.inc")),
            (90, 0, 835, ''),
            (112, 0, 1, '    '),
            (113, 0, 384, block("afk_reset.inc")),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptControls.cpp": (
        "d4ebf951c61b1d832f223e9122b13166b6abb44d91a3d48d978f8299579482fa",
        "1e4ded15c4b36005aef37c55ae4f323f2c8619dc548162fbf84ea8792f275faf",
        [
            (63, 0, 0, '\n\tfloat getCockpitCameraZoomMultiplierDefault() { return 1.5f; }\n'),
            (181, 160, 4, 'False'),
            (189, 126, 3, 'Zero'),
            (193, 122, 21, 'getCockpitCameraZoomMultiplierDefault'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptGraphics.cpp": (
        "bc23fc2d9e42af2c880b83f367fdf1e9aa9272b2ce2d1bd0b89621f6a6537be8",
        "068655d26e5778d20a819e57fdfc76fd06cad47c5c524a4f98443a23b95e9040",
        [
            (202, 35, 1, '3'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptMisc.cpp": (
        "de26feeeef8556e66ef04a22e545104b2043cc3aaca55af079936a873abe2e8c",
        "3164c739755079d2b912bf5f7e7fe55338fd1df4e39464b9b0cbfa649d4b9e55",
        [
            (61, 25, 19, 'CF_none'),
        ],
    ),
    "src/game/client/library/swgClientUserInterface/src/shared/page/SwgCuiOptUi.cpp": (
        "5d8fec8844bac4865edc4cfd5cf00f66aad272671f460f663d48340e8bec90d3",
        "a766aac2e0879867ceda74254904d65e483a5a0566da22ac278ee3933abb8f1e",
        [
            (17, 0, 0, '#include "clientDirectInput/ConfigClientDirectInput.h"\n'),
            (105, 25, 24, 'STM_none'),
            (241, 116, 8, 'ConfigClientDirectInput::getWindowsKeyEnabledWhenWindowed'),
            (244, 120, 23, 'ConfigClientDirectInput::getWindowsKeyEnabledWhenFullscreen'),
            (291, 122, 44, 'SwgCuiOptBase::getTrue'),
        ],
    ),
}

# New headers are included from their neighboring implementation files.
HEADERS = {
    "src/engine/client/library/clientGame/src/shared/controller/flight_step.h":
        "4e0a3a4b4031a333139ad925de2de687b07ba7bae1c098f8fcbf33558b22da19",
    "src/engine/shared/library/sharedFoundation/src/win32/recovery_owner.h":
        "da69ca2c7efbfbd655fc4e01af7c0cd881eb9fbd1913606b4ca4f7c9d35885fb",
}
