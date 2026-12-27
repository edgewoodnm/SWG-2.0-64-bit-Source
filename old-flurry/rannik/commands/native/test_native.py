"""Run with Python 3. Use --emit-cpp for a standalone C++14 routing test."""
import re
import sys
import unittest
from pathlib import Path


PATCH = Path(__file__).with_name('ai-command-browser.patch').read_text(encoding='ascii')
CHANGES = '\n'.join(line[1:] for line in PATCH.splitlines()
                    if line.startswith('+') and not line.startswith('+++'))


def fragment(start, end):
    pos = CHANGES.index(start)
    return CHANGES[pos:CHANGES.index(end, pos) + len(end)]


class NativePatchTest(unittest.TestCase):
    def test_scope(self):
        paths = re.findall(r'^\+\+\+ b/(.*)$', PATCH, flags=re.M)
        self.assertEqual(len(paths), 5)
        self.assertEqual({Path(name).name for name in paths}, {
            'SwgCuiCommandBrowser.h', 'SwgCuiCommandBrowser.cpp',
            'CuiSystemMessageManagerData.h', 'CuiSystemMessageManager.cpp', 'SwgCuiChatWindow.cpp'})
        for path in paths:
            self.assertTrue(path.startswith(('src/game/client/', 'src/engine/client/')))
            self.assertNotIn('..', Path(path).parts)

    def test_shared_command_list(self):
        for marker in ('Crc::normalizeAndCalculate("ai")', '"@ui_command:command_tab_ai"',
                       'm_tabType = TT_ai;', 'm_tabType == TT_ai ||',
                       'TabNames::ai : TabNames::combat', 'return tabType == SwgCuiCommandBrowser::TT_ai;'):
            self.assertEqual(CHANGES.count(marker), 1, marker)
        self.assertIn('command.m_visibleToClients < 2', PATCH)
        self.assertNotIn('CDIT_macro', CHANGES)

    def test_network_route(self):
        self.assertIn('const ChatSystemMessage msg (ri);', PATCH)
        self.assertIn('CuiSystemMessageManager::receiveSystemMessage (msg);', PATCH)
        self.assertIn('F_groupCompanion = 0x100u;', CHANGES)
        self.assertEqual(CHANGES.count('Transceivers::received.emitMessage(reply);'), 1)
        self.assertIn('Data::F_groupCompanion | Data::F_chatBoxOnly', CHANGES)
        self.assertEqual(CHANGES.count('appendTextToChannel('), 1)
        self.assertIn('ChannelId(CT_group)', CHANGES)
        self.assertIn('TT_chatChannelGroup', CHANGES)
        self.assertIn('else if ((msg.flags & CuiSystemMessageManagerData::F_quest)', CHANGES)
        self.assertNotIn('sendFakeSystemMessage', CHANGES)
        self.assertNotIn('onChatRoomMessageReceived', CHANGES)

    def test_commands_remain_data_driven(self):
        # Adding Warp to Me or a future row must not require a new hardcoded name list.
        for name in ('aiInvite', 'aiFollow', 'aiGuard', 'aiHoldFire', 'aiStatus', 'aiDismiss', 'aiRecall', 'aiAttack'):
            self.assertNotIn(name, CHANGES)
        branch = fragment('if (command.m_displayGroup == s_displayGroupAi)', 'TT_ai;')
        self.assertEqual(' '.join(branch.split()),
                         'if (command.m_displayGroup == s_displayGroupAi) return tabType == SwgCuiCommandBrowser::TT_ai;')

    def test_fragments_present(self):
        self.assertIn('isCompanionReply(ChatSystemMessage', harness())


def harness():
    # Compile the new branches themselves against tiny stand-ins. No game files needed.
    route = fragment('bool isCompanionReply(', '\n\t}')
    group = fragment('if (command.m_displayGroup == s_displayGroupAi)', 'TT_ai;')
    return r'''
#include <cassert>
#include <iostream>
#include <string>
#ifdef NDEBUG
#error Enable assertions for this test
#endif
namespace Unicode {
    using String = std::string;
    String narrowToWide(const char * value) { return value; }
}
struct CreatureObject {
    bool grouped;
    CreatureObject const & getGroup() const { return *this; }
    bool isValid() const { return grouped; }
};
namespace Game {
    CreatureObject const * active = nullptr;
    CreatureObject const * getPlayerCreature() { return active; }
}
struct ChatSystemMessage {
    enum { PERSONAL = 0, F_chatBoxOnly = 2 };
    int flags;
    std::string text, oob;
    int getFlags() const { return flags; }
    std::string const & getMessage() const { return text; }
    std::string const & getOutOfBand() const { return oob; }
};
''' + route + '''
namespace SwgCuiCommandBrowser { enum Tab { TT_ai, TT_other, TT_combat }; }
struct Command { int m_displayGroup; };
bool isForPage(Command command, SwgCuiCommandBrowser::Tab tabType) {
    int const s_displayGroupAi = 99;
''' + group + '''
    return tabType == SwgCuiCommandBrowser::TT_other;
}
int main() {
    using namespace SwgCuiCommandBrowser;
    assert(isForPage({99}, TT_ai));
    assert(!isForPage({99}, TT_other));
    assert(!isForPage({99}, TT_combat));
    assert(!isForPage({10}, TT_ai));
    assert(isForPage({10}, TT_other));
    CreatureObject player{false};
    ChatSystemMessage msg {0, "[AI] Rannik - Following.", ""};
    assert(!isCompanionReply(msg));
    Game::active = &player;
    assert(!isCompanionReply(msg));
    player.grouped = true;
    for (int flag = 0; flag <= 255; ++flag) {
        msg.flags = flag;
        assert(isCompanionReply(msg) == (flag == 0 || flag == 2));
    }
    assert(!isCompanionReply({0, "[AI] Rannik - Following.", "quest"}));
    assert(!isCompanionReply({0, "[AI] Rannik - ", ""}));
    assert(!isCompanionReply({0, "[ai] Rannik - Following.", ""}));
    assert(!isCompanionReply({0, "Player [AI] Rannik - Following.", ""}));
    assert(!isCompanionReply({0, "[AI] Other - Following.", ""}));
    assert(!isCompanionReply({0, "Normal system message", ""}));
    std::cout << "AI category isolation and personal reply routing passed" << std::endl;
}
'''


if __name__ == '__main__':
    if sys.argv[1:] == ['--emit-cpp']:
        print(harness())
    else:
        unittest.main()
