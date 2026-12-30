"""Dev QA 0.1.29. Each transform checks the original LF digest before editing."""
import craft
import survey

CORE = "src/engine/client/library/clientUserInterface/src/shared/core/"
PAGE = "src/game/client/library/swgClientUserInterface/src/shared/page/"

UNITS = {
    CORE + "CuiCraftManager.cpp": (craft.apply, "de8d37c85e1e2d41e8b2eb0e68cbf1804fc9aec07ebd853ff7df448af567eaec"),
    CORE + "CuiSurveyManager.cpp": (survey.apply, "e7c03aed3e12b3767164a9ddec0a56ba74c95d9115acbd7b2d3188d4a86c60dc"),
    PAGE + "SwgCuiSurvey.cpp": (survey.apply, "4789eccd52aeca16b559b4db49728aab670c916f99fa592ef9db830f34c4427f"),
}
