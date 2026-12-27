    if (!isActive())
        return;
    bool const opening=!s_afkDraft || s_afkDraft->page!=this || !s_afkDraft->samePilot();
    if (opening)
    {
        delete s_afkDraft;
        s_afkDraft=new AfkDraft(this,m_checkBoxAutoAwayFromKeyboardEnabled,
            m_comboAwayFromKeyBoard,m_textAwayFromKeyBoardAutomaticResponse);
    }
    s_afkDraft->refresh(opening);
