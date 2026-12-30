"""Bound the two pre-assembly waits in the verified Windows client."""
from hashlib import sha256
from pathlib import PureWindowsPath

SOURCE = '390d16199bd6a8ed9c7d285f9df09f15c9fc4c41df50757f2053c45d7f6da034'
FILES = ('CuiCraftManager.cpp',)

WATCH = r"""
        // Only watch selection -> slots -> synchronized schematic. Never retry
        // a command, move ingredients, or time out assembly and manufacture.
        typedef CuiCraftManager::Ids Ids;
        enum Phase { idle, slotsPending, readyPending };
        Phase phase = idle;
        NetworkId owner, toolId;
        float deadline = 0.f;

        void watch(Phase next, CuiMessageBox *box)
        {
            phase = next;
            owner = Game::getPlayerNetworkId();
            toolId = Ids::craftingTool;
            deadline = Game::getElapsedTime() + 20.f;
            box->addButton(CuiMessageBox::GBT_Cancel, false, true, true);
        }

        bool current(Phase expected) const
        {
            return phase == expected && Ids::craftingTool == toolId &&
                   owner == Game::getPlayerNetworkId() && !Game::isSceneLoading();
        }

        bool acceptSlots() const
        {
            if (phase != idle) return current(slotsPending);
            // A slash command can select a draft without opening the UI runner.
            // The caller also verifies the reply's tool ID before changing state.
            Crafting::CraftingStage const stage = CuiCraftManager::findCurrentStage();
            return Ids::craftingTool.isValid() && !Ids::craftingToolPending.isValid() &&
                   !Ids::manufactureSchematic.isValid() && !Ids::schematicPrototype.isValid() &&
                   !Game::isSceneLoading() && Game::getPlayerNetworkId().isValid() &&
                   (stage == Crafting::CS_selectDraftSchematic || stage == Crafting::CS_assembly);
        }

        void clearDownload()
        {
            if (phase == idle) return;
            phase = idle;
            cancelRequest(MessageBoxes::waitingDraftSlots);
            cancelRequest(MessageBoxes::waitingManfSchem);
        }

        void abandonDownload()
        {
            if (phase == idle) return;
            if (Ids::craftingTool == toolId)
            {
                Ids::manufactureSchematic = NetworkId::cms_invalid;
                Ids::schematicPrototype = NetworkId::cms_invalid;
                Ids::craftingTool = NetworkId::cms_invalid;
            }
            clearDownload();
        }

        void endDownload(bool timeout)
        {
            if (phase == idle) return;
            if (!current(phase))
            {
                abandonDownload();
                return;
            }
            clearDownload();
            Crafting::CraftingStage const stage = CuiCraftManager::findCurrentStage();
            if (stage != Crafting::CS_selectDraftSchematic && stage != Crafting::CS_assembly)
            {
                if (stage == Crafting::CS_none) CuiCraftManager::receiveSessionEnded(false);
                return;
            }
            if (!s_transferToSlotPending.empty() || !s_removeFromSlotPending.empty()) return;
            Ids::manufactureSchematic = NetworkId::cms_invalid;
            Ids::schematicPrototype = NetworkId::cms_invalid;
            CuiCraftManager::stopCrafting(true, true);
            if (timeout)
                CuiSystemMessageManager::sendFakeSystemMessage(Unicode::narrowToWide(
                    "Schematic download timed out. Reopen your crafting tool to try again."));
        }

        void Notify(UINotificationServer *, UIBaseObject *, UINotification::Code) override
        {
            if (phase == idle) return;
            if (!current(phase))
            {
                abandonDownload();
                return;
            }
            if (Game::getElapsedTime() < deadline) return;
            // The ready signal may have arrived before its slot message.
            if (phase == readyPending)
            {
                ManufactureSchematicObject const * const item =
                    dynamic_cast<ManufactureSchematicObject const *>(Ids::manufactureSchematic.getObject());
                if (item && item->isReadyToCraft())
                {
                    clearDownload();
                    Transceivers::draftSlots.emitMessage(s_slotVector);
                    return;
                }
            }
            endDownload(true);
        }

"""

CANCEL = """
                    if (cmsg->getButtonType() == CuiMessageBox::GBT_Cancel &&
                        (abm->getMessageBox() == MessageBoxes::waitingDraftSlots ||
                         abm->getMessageBox() == MessageBoxes::waitingManfSchem))
                    {
                        endDownload(false);
                        return;
                    }
"""

# One-based coordinates, number of original lines removed, insertion.
EDITS = (
    (53, 0, '#include "UIClock.h"\n'),
    (285, 1, '    struct Listener : public MessageDispatch::Receiver, public UINotification\n'),
    (308, 0, WATCH),
    (337, 0, CANCEL),
    (390, 0, '            if (!Game::getSinglePlayer() && (!s_listener || !s_listener->current(Listener::readyPending))) return;\n'),
    (392, 0, '                if (s_listener) s_listener->clearDownload();\n'),
    (423, 0, '    UIClock::gUIClock().ListenPerFrame(s_listener);\n'),
    (433, 0, '    UIClock::gUIClock().StopListening(s_listener);\n    s_listener->abandonDownload();\n'),
    (442, 1, '    if (!normalExit || (s_listener->phase != Listener::idle && !isCrafting()))\n'),
    (444, 0, '        s_listener->abandonDownload();\n'),
    (466, 0, '    if (s_listener->phase != Listener::idle) return;\n'),
    (521, 0, '    if (!Game::getSinglePlayer() && !s_listener->acceptSlots()) return;\n'),
    (542, 0, '            s_listener->clearDownload();\n'),
    (550, 0, '        if (!Game::getSinglePlayer()) s_listener->watch(Listener::readyPending, MessageBoxes::waitingManfSchem);\n'),
    (897, 0, '    if (s_listener->phase != Listener::idle) return;\n'),
    (915, 0, '        s_listener->watch(Listener::slotsPending, MessageBoxes::waitingDraftSlots);\n'),
    (1282, 0, '    s_listener->clearDownload();\n'),
    # The draft window closes again next frame on SessionEnded.
    (1320, 1, '    if (!Ids::craftingTool.isValid() && (!isCrafting() || !Ids::craftingToolPending.isValid()))\n'),
    (1325, 1, """        s_listener->clearDownload();
        NetworkId const id = Ids::craftingTool.isValid() ? Ids::craftingTool : Ids::craftingToolPending;
        TangibleObject * const tool = dynamic_cast<TangibleObject *>(NetworkIdManager::getObjectById(id));
"""),
)


def apply(relpath, text):
    if PureWindowsPath(relpath).name not in FILES:
        raise ValueError('Unexpected crafting unit')
    eol = '\r\n' if '\r\n' in text else '\n'
    src = text.replace(eol, '\n')
    if '\r' in src or (eol != '\n' and '\n' in text.replace(eol, '')):
        raise ValueError('Mixed line endings')
    if sha256(src.encode('latin1')).hexdigest() != SOURCE:
        raise ValueError('Unexpected crafting source')
    lines = src.splitlines(True)
    for line, count, insert in reversed(EDITS):
        lines[line-1:line-1+count] = [insert]
    return ''.join(lines).replace('\n', eol)
