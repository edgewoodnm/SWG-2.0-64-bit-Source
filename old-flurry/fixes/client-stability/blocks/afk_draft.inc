#include "clientGame/Game.h"
#include "sharedFoundation/NetworkId.h"

namespace
{
    // The Options mediator owns these widgets across tab changes. Never save
    // a staged value against a different pilot or overwrite a newer /afk edit.
    struct AfkDraft
    {
        SwgCuiOptBase const *page;
        UICheckbox *enabled;
        UIComboBox *minutes;
        UIText *response;
        bool wasEnabled;
        int wasMinutes;
        Unicode::String wasResponse;
        std::string login, cluster;
        NetworkId pilot;
        bool valid;

        AfkDraft(SwgCuiOptBase const *owner, UICheckbox *check, UIComboBox *combo, UIText *text)
            : page(owner), enabled(check), minutes(combo), response(text),
              wasEnabled(false), wasMinutes(0), valid(false)
        {
            Unicode::String name;
            valid=Game::getPlayerPath(login,cluster,name,pilot);
        }

        bool samePilot() const
        {
            Unicode::String name;
            std::string who, where;
            NetworkId id;
            return valid && Game::getPlayerPath(who,where,name,id) &&
                   login==who && cluster==where && pilot==id;
        }

        void showMinutes(int value)
        {
            for (int i=0; i<minutes->GetItemCount(); ++i)
            {
                std::string item;
                if (minutes->GetIndexName(i,item) && atoi(item.c_str())==value)
                {
                    minutes->SetSelectedIndex(i);
                    break;
                }
            }
        }

        void refresh(bool opening)
        {
            bool const on=AwayFromKeyBoardManager::isAutoAwayFromKeyBoardEnabled();
            int const delay=AwayFromKeyBoardManager::getAutomaticAwayFromKeyBoardMinutes();
            auto const &message=AwayFromKeyBoardManager::getAutomaticResponseMessage();
            if (opening || wasEnabled!=on)
                enabled->SetChecked(on);
            minutes->SetEnabled(enabled->IsChecked());
            if (opening || wasMinutes!=delay)
                showMinutes(delay);
            if (opening || wasResponse!=message)
                response->SetLocalText(message);
            wasEnabled=on;
            wasMinutes=delay;
            wasResponse=message;
        }

        void accept()
        {
            if (wasEnabled==AwayFromKeyBoardManager::isAutoAwayFromKeyBoardEnabled() &&
                enabled->IsChecked()!=wasEnabled)
                AwayFromKeyBoardManager::setAutoAwayFromKeyBoardEnabled(enabled->IsChecked());
            std::string item;
            int const idx=minutes->GetSelectedIndex();
            if (wasMinutes==AwayFromKeyBoardManager::getAutomaticAwayFromKeyBoardMinutes() &&
                idx>=0 && minutes->GetIndexName(idx,item) && atoi(item.c_str())!=wasMinutes)
                AwayFromKeyBoardManager::setAutomaticAwayFromKeyBoardMinutes(atoi(item.c_str()));
            auto const &message=response->GetLocalText();
            if (wasResponse==AwayFromKeyBoardManager::getAutomaticResponseMessage() && message!=wasResponse)
            {
                if (message==AwayFromKeyBoardManager::getAutomaticResponseMessageDefault())
                    AwayFromKeyBoardManager::setAutomaticResponseMessage(Unicode::emptyString);
                else
                    AwayFromKeyBoardManager::setAutomaticResponseMessage(Unicode::getTrim(message));
            }
        }
    };

    AfkDraft *s_afkDraft=nullptr;
}

void oldFlurryFinishAfkOptions(SwgCuiOptBase const *page, bool accept)
{
    if (!s_afkDraft || s_afkDraft->page!=page)
        return;
    if (accept && s_afkDraft->samePilot())
        s_afkDraft->accept();
    delete s_afkDraft;
    s_afkDraft=nullptr;
}
