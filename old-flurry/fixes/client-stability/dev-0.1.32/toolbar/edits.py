"""Client session recovery for the pinned x64 upstream tree."""
def once(s,old,new):
    if s.count(old)!=1:raise ValueError("Review changed source around "+old[:60])
    return s.replace(old,new)
QUEUE = """	// The scene is already detached at logout. There is no controller to notify.
	// Keep the sequence counter and cooldowns (keyed by avatar). Late replies
	// must never look like a command submitted by the next character.
	if (!player && ms_installed)
	{
		ms_commandQueue.clear();
		while (!ms_clientOnlyQueue.empty())
			ms_clientOnlyQueue.pop();
		ms_cutoffTime = 0.0f;
		ms_timeUntilPrimaryCommandExecuteCompletes = 0.0;
		ms_timeUntilSecondaryCommandExecuteCompletes = 0.0;
		ms_isSecondaryCommand = false;
		s_commandsAreNowFromToolbar = false;
		s_useCombatTargeting = false;
		return;
	}
"""
def queue(s):
    p=s.index("void ClientCommandQueue::clear()")
    marker="\tif (player)\n\t{\n\t\t// player wants"
    i=s.index(marker,p)
    block=QUEUE
    s=s[:i]+block+s[i:]
    # A client-only action may itself detach a scene. Do not pop an emptied queue.
    old="\t\t\tEntry &e = ms_clientOnlyQueue.front();"
    p=s.index(old)
    j=s.index("\t\t\tms_clientOnlyQueue.pop();",p)
    return s[:p]+"\t\t\tEntry const e = ms_clientOnlyQueue.front();\n\t\t\tms_clientOnlyQueue.pop();"+s[p+len(old):j]+s[j+len("\t\t\tms_clientOnlyQueue.pop();\n"):]
COMBAT="""// Called between the old scene and a new character, on the game thread.
void resetGroundInputForLogin()
{
	s_attemptPrimaryAttack = s_attemptSecondaryAttack = s_repeatPrimaryAttack = false;
	s_secondaryAttackFromToolbar = s_executedSecondaryAttack = false;
	s_attemptWalkForward = s_cancelAutoRun = s_attemptDefaultAction = false;
	s_wantSecondaryAttackLoc = s_secondaryAttackLocValid = false;
	s_secondaryAttackLocCell = NetworkId::cms_invalid;
	s_secondaryAttackLocMinRange = s_secondaryAttackLocMaxRange = 0;
	s_wasPrimaryPostureTransitionTimerUsed = s_wasSecondaryPostureTransitionTimerUsed = false;
	s_postureTransitionTargetNetworkId = NetworkId::cms_invalid;
	s_shotsTillWeaponReload = s_failedTestCodesShownPrimary = s_failedTestCodesShownSecondary = 0;
	s_throttleTimer.setExpireTime(0.0f);
	s_postureTransitionTimer.setExpireTime(0.0f);
	s_weaponReloadTimer.setExpireTime(0.0f);
	s_secondaryActionName.clear();
	s_secondaryActionObject = 0;
	GroundCombatActionManagerX64::s_predictions.clear();
}

"""
def combat(s):
    anchor='using namespace GroundCombatActionManagerNamespace;\n'
    return once(s,anchor,anchor+'\n'+COMBAT)
NETWORK="""	// Zoning on the same connection keeps the current character's combat state.
	static NetworkId previousAvatar = NetworkId::cms_invalid;
	if (firstSceneOnConnection || previousAvatar != objectId)
		resetGroundInputForLogin();
	previousAvatar = objectId;
	firstSceneOnConnection = false;

"""
def network(s):
    a='void GameNetwork::connectConnectionServer('
    s=once(s,a,'extern void resetGroundInputForLogin();\nnamespace { bool firstSceneOnConnection = true; }\n\n'+a)
    i=s.index('\tdisconnectConnectionServer();',s.index(a))
    s=s[:i]+'\tfirstSceneOnConnection = true;\n'+s[i:]
    m='\t//@todo we ONLY support ground scenes now so let all messages regardless of type go through'
    return once(s,m,NETWORK+m)
BIND="""	// The old and new HUD can both receive the same scene notification.
	// Only the active mediator for the displayed scene can reclaim its slots.
	if (isActive() && m_sceneType == Game::getHudSceneType() && Game::getPlayerObject())
	{
		s_activeToolbar = this;
		CuiAction const * const bound = CuiActionManager::findAction(CuiActions::toolbarSlot00);
		if (!m_action || bound != m_action)
		{
			SwgCuiToolbarAction const * const other = dynamic_cast<SwgCuiToolbarAction const *>(bound);
			if (!bound || other)
			{
				if (other)
					CuiActionManager::removeAction(other);
				stopProcessingActions();
				startProcessingActions();
				updateKeyBindings();
			}
		}
	}
"""
def toolbar(s):
    s=once(s,'void SwgCuiToolbar::onSceneChanged(bool const &)\n{\n\ts_activeToolbar = NULL;',"""void SwgCuiToolbar::onSceneChanged(bool const &)
{
	if (isActive() && Game::getPlayer() && m_sceneType == Game::getHudSceneType())
		s_activeToolbar = this;
	else if (s_activeToolbar == this)
		s_activeToolbar = NULL;""")
    p=s.index("void SwgCuiToolbar::update (float deltaTimeSecs)")
    anchor="\tCuiMediator::update (deltaTimeSecs);\n"
    i=s.index(anchor,p)+len(anchor)
    return s[:i]+BIND+s[i:]
changes={'SwgCuiToolbar':toolbar,'ClientCommandQueue':queue,'GroundCombatActionManager':combat,'GameNetwork':network}
def transform(stem,raw):
    return changes[stem](raw.decode('latin1').replace('\r\n','\n')).encode('latin1')
