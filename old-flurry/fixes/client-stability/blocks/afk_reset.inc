    if (confirmed && s_afkDraft && s_afkDraft->page==this && s_afkDraft->samePilot())
    {
        bool const on=AwayFromKeyBoardManager::isAutoAwayFromKeyBoardEnabledDefault();
        m_checkBoxAutoAwayFromKeyboardEnabled->SetChecked(on);
        m_comboAwayFromKeyBoard->SetEnabled(on);
        s_afkDraft->showMinutes(AwayFromKeyBoardManager::getAutomaticAwayFromKeyBoardMinutesDefault());
        m_textAwayFromKeyBoardAutomaticResponse->SetLocalText(AwayFromKeyBoardManager::getAutomaticResponseMessageDefault());
    }
