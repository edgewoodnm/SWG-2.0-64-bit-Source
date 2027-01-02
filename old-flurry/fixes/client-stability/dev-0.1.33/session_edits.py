"""Reapply the public toolbar edits and isolate the next character session."""
from pathlib import Path
from hashlib import sha256
import runpy

PREVIOUS = Path(__file__).resolve().parent.parent / "dev-0.1.32/toolbar"
src = PREVIOUS / "edits.py"
if sha256(src.read_bytes().replace(b"\r\n", b"\n")).hexdigest() != "2b35c3ab63b7f82242acad1b98f0ecef88c3249970cde889b029971b8a061626":
    raise ValueError("Expected the original public Dev QA 0.1.32 toolbar overlay")
soft = runpy.run_path(str(src))
once=soft['once']
COMBAT=soft['COMBAT']
QUEUE=once(soft['QUEUE'],'if (!player && ms_installed)','if (!player && ms_installed && s_clearingPreviousLogin)')
QUEUE_HELPER="""namespace { bool s_clearingPreviousLogin = false; }
void resetDetachedQueueForLogin()
{
	// Never send a remove-all to a newly attached player.
	if (Game::getPlayer())
		return;
	s_clearingPreviousLogin = true;
	ClientCommandQueue::clear();
	s_clearingPreviousLogin = false;
}

"""
MENUS="""void resetObjectMenusForLogin()
{
	// The old requests and their retries belong to the departed controller.
	// Do not rewind the global request sequence.
	s_cacheMap.clear();
	s_pendingResponses.clear();
	s_pendingServerNotifications.clear();
	s_sequenceActive = 0;
	s_object = 0;
	s_groundTargetMode = GTM_None;
	s_groundTargetTokenId = NetworkId::cms_invalid;
	s_groundTargetMenuSelection = 0;
}

"""
NETWORK=once(soft['NETWORK'],'\t\tresetGroundInputForLogin();',"""	{
		resetDetachedQueueForLogin();
		resetGroundInputForLogin();
		resetObjectMenusForLogin();
		resetToolbarForLogin();
	}""")
DECLS="""extern void resetGroundInputForLogin();
extern void resetDetachedQueueForLogin();
extern void resetObjectMenusForLogin();
extern void resetToolbarForLogin();"""
HUD_HELPER="""namespace
{
	bool s_resetGroundDisplay = false;
	bool s_resetSpaceDisplay = false;
	bool s_restoreSelectedGroundAction = false;
}
void resetToolbarForLogin()
{
	s_resetGroundDisplay = s_resetSpaceDisplay = true;
	s_restoreSelectedGroundAction = true;
}

"""
RESTORE="""		bool & resetDisplay = m_sceneType == Game::ST_ground ? s_resetGroundDisplay : s_resetSpaceDisplay;
		if (resetDisplay)
		{
			resetDisplay = false;
			clearCommandDisplayStates();
			m_warmupTimer = m_warmupMaxTimer = m_executeTimer = m_executeMaxTimer = 0.0f;
		}
		if (m_sceneType == Game::ST_ground && s_restoreSelectedGroundAction)
		{
			// A reused HUD still has a selection, but combat state was reset.
			// Never run an action or write the player's settings here.
			std::string const selected = getActionString(m_defaultActionSlot);
			ClientObject * const item = selected == s_objectKey ? getObjectFromSlot(m_defaultActionSlot) : 0;
			if (selected != s_objectKey || item)
			{
				s_restoreSelectedGroundAction = false;
				if (!selected.empty() && (selected != s_objectKey || canBeSlotted(item)))
					GroundCombatActionManager::setCurrentSecondaryAction(getCommandName(m_defaultActionSlot), item);
			}
		}
"""
BIND=once(soft['BIND'],'\t\ts_activeToolbar = this;',RESTORE+'\t\ts_activeToolbar = this;')
OWNER="""namespace { ConnectionServerConnection const *s_newestClusterConnection = 0; }
"""
OPEN="""	s_newestClusterConnection = this;
"""
DESTROY="""	if (s_newestClusterConnection == this)
		s_newestClusterConnection = 0;
"""
CLOSE="""	// NetworkHandler may deliver a deferred close after the replacement opened.
	// Keep the base cleanup above. Only the current connection may end the session.
	if (s_newestClusterConnection != this)
		return;
	s_newestClusterConnection = 0;
"""
def transform(stem,raw):
    text=raw.decode('latin1').replace('\r\n','\n')
    if stem in soft['changes']:
        text=soft['changes'][stem](text)
    if stem=='ClientCommandQueue':
        a='void ClientCommandQueue::clear()\n{'
        text=once(once(text,a,QUEUE_HELPER+a),soft['QUEUE'],QUEUE)
    elif stem=='GameNetwork':
        text=once(once(text,'extern void resetGroundInputForLogin();',DECLS),soft['NETWORK'],NETWORK)
    elif stem=='SwgCuiToolbar':
        a='void SwgCuiToolbar::update (float deltaTimeSecs)'
        text=once(once(text,a,HUD_HELPER+a),soft['BIND'],BIND)
    elif stem=='CuiRadialMenuManager':
        a='void CuiRadialMenuManager::install ()'
        text=once(text,a,MENUS+a)
    elif stem=='ConnectionServerConnection':
        a='ConnectionServerConnection::ConnectionServerConnection('
        text=once(text,a,OWNER+a)
        for anchor,extra in [('m_deferredPackets(0)\n{\n',OPEN),
                             ('ConnectionServerConnection::~ConnectionServerConnection()\n{\n',DESTROY),
                             ('\tGameNetworkConnection::onConnectionClosed();\n',CLOSE)]:
            text=once(text,anchor,anchor+extra)
    else:
        assert stem=='GroundCombatActionManager'
    return text.encode('latin1')
