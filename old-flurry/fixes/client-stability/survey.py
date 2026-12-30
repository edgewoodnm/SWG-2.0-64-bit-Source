"""Validate each tool's selection against the latest survey list. No source writes."""
from hashlib import sha256
from pathlib import PureWindowsPath


PINS = {
    "SwgCuiSurvey.cpp": "e70e86ad246792ae2b4333268ade91e81d70e6a3d505af5fe04af9e48455c919",
    "CuiSurveyManager.cpp": "c53f3b9febdf7f56c70cfd32ef719418e285fae6dc60057c8595f349fff822ae",
}
FILES = tuple(PINS)


def once(src, old, new):
    if src.count(old) != 1:
        raise ValueError("Review survey patch anchor " + old[:60])
    return src.replace(old, new)


def replace_to(src, first, last, new):
    return once(src, src[src.index(first):src.index(last, src.index(first))], new)


def manager(src):
    anchor = "\tm_toolToResourceMap[toolId] = resourceName;"
    return once(src, anchor, """\tif (toolId == NetworkId::cms_invalid)
\t\treturn;
\tif (resourceName.empty())
\t{
\t\tm_toolToResourceMap.erase(toolId);
\t\treturn;
\t}
""" + anchor)


def survey(src):
    # Resolve both actions through the same cache as the HUD shortcuts. A tree
    # can select a category programmatically when its children collapse.
    start = 'void SwgCuiSurvey::OnButtonPressed(UIWidget *context)\n{'
    cut = '\t\t\t\tNetworkId res = ResourceTypeManager::findTypeByName'
    src = replace_to(src, start, cut, """static Unicode::String selectedSurveyLeaf(UITreeView & tree)
{
\tUIDataSourceContainer * const node = tree.GetDataSourceContainerAtRow(tree.GetLastSelectedRow());
\tbool selectable = false;
\tif (!node || node->GetChildCount() ||
\t\t!node->GetPropertyBoolean(DataProperties::TypeTree::Selectable, selectable) || !selectable)
\t\treturn Unicode::emptyString;
\treturn Unicode::narrowToWide(node->GetName());
}

""" + start + """
\tif (context != m_surveyButton && context != m_getCoreSampleButton)
\t\treturn;
\tif (m_surveyTool == NetworkId::cms_invalid || m_surveyTool != CuiSurveyManager::getCurrentTool() ||
\t\tm_resourceName.empty() || m_resourceName != selectedSurveyLeaf(*m_resourceTree) ||
\t\tm_resourceName != CuiSurveyManager::getDefaultResourceForTool(m_surveyTool))
\t{
\t\tCuiMessageBox::createInfoBox(CuiStringIds::survey_select_resource.localize());
\t\treturn;
\t}
\tif (context == m_surveyButton)
\t{
\t\tclearPoints();
\t\tCuiSurveyManager::doSurvey();
\t}
\telse
\t\tCuiSurveyManager::doGetSample();
}

void SwgCuiSurvey::OnGenericSelectionChanged (UIWidget * context)
{
\tif (context != m_resourceTree || m_surveyTool == NetworkId::cms_invalid ||
\t\tm_surveyTool != CuiSurveyManager::getCurrentTool())
\t\treturn;
\tUnicode::String const selected = selectedSurveyLeaf(*m_resourceTree);
\tif (selected != m_resourceName)
\t\tclearPoints();
\tm_resourceName = selected;
\tCuiSurveyManager::setDefaultResourceForTool(m_surveyTool, selected);
\tif (selected.empty())
\t{
\t\tm_viewer->setObject(NULL);
\t\treturn;
\t}
""")
    # Retain the client's existing icon and camera behavior.
    icon = src[src.index(cut):src.index('\n\t\t\t}', src.index(cut))]
    src = once(src, icon + '\n\t\t\t}\n\t\t}\n\t}', '\n'.join(line[3:] for line in icon.split('\n')))
    src = once(src, 'ResourceTypeManager::findTypeByName(Unicode::narrowToWide(dsc->GetName()))',
               'ResourceTypeManager::findTypeByName(selected)')
    src = once(src, '\t\tif(context == m_resourceTree)\n\t\t\tm_surveyButton->Press();',
               """\t\tlong row = -1;
\t\tif (context == m_resourceTree && m_resourceTree->GetRowFromPoint(msg.MouseCoords, row, 0) &&
\t\t\trow >= 0 && row == m_resourceTree->GetLastSelectedRow())
\t\t\tm_surveyButton->Press();""")

    # Suppress callbacks until the old rows have gone and the new model is
    # attached. Restore only the same tool's still-present resource leaf.
    src = once(src, '\tm_resources.clear();', """\tNetworkId const incomingTool = message.getSurveyToolId();
\tUnicode::String const remembered = CuiSurveyManager::getDefaultResourceForTool(incomingTool);
\tif (incomingTool != m_surveyTool || incomingTool == NetworkId::cms_invalid)
\t{
\t\tclearPoints();
\t\tm_resourceName.clear();
\t\tm_viewer->setObject(NULL);
\t}
\tm_surveyTool = NetworkId::cms_invalid;
\tm_resources.clear();""")
    src = replace_to(src, '\tm_surveyTool = message.getSurveyToolId();', '\tUIDataSourceContainer* lastResource', '')
    src = once(src, '\t\tResourceTypeManager::setTypeInfo(',
               '\t\tif (d.resourceId == NetworkId::cms_invalid || d.resourceName.empty())\n\t\t\tcontinue;\n\t\tResourceTypeManager::setTypeInfo(')
    src = once(src, 'if(currentRes == m_resourceName)', 'if (resourceParents.empty() && currentRes == remembered)')
    src = replace_to(src, '\tm_resourceTree->RemoveRowSelection(', '\tif(lastResource)', '\tm_resourceTree->SelectRow(-1);\n')
    end = '\t\t\tm_resourceTree->ScrollToRow(row);\n\t\t}\n\t}'
    src = once(src, end, end + """
\tm_surveyTool = incomingTool;
\tCuiSurveyManager::setCurrentTool(m_surveyTool);
\tOnGenericSelectionChanged(m_resourceTree);""")

    # Empty results otherwise dereference begin(), and a point grid of zero
    # width leaves the map coordinate conversion dividing by zero.
    src = once(src, '\tint baseRange = getRange(data);', """\tint const baseRange = data.empty() ? 0 : getRange(data);
\tif (baseRange <= 0)
\t{
\t\tCuiSystemMessageManager::sendFakeSystemMessage(CuiStringIds::survey_nothingfound.localize());
\t\treturn;
\t}""")
    src = once(src, '\tm_icons.clear();', """\tm_icons.clear();
\tm_hasSurvey = false;
\tm_mapDirty = false;
\tm_hereIcon->SetVisible(false);
\tm_rangeText->Clear();""")
    return src


def apply(relpath, text):
    name = PureWindowsPath(relpath).name
    src = text.replace("\r\n", "\n")
    if "\r" in src or ("\r\n" in text and "\n" in text.replace("\r\n", "")):
        raise ValueError("Mixed or unsupported line endings")
    if name not in PINS or sha256(src.encode("utf-8")).hexdigest() != PINS[name]:
        raise ValueError("Review unexpected survey source " + name)
    result = (survey if name == FILES[0] else manager)(src)
    return result.replace("\n", "\r\n") if "\r\n" in text else result
