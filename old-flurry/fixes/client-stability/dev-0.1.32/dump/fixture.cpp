// Test the injected shortcut with a miniature, sorted command table.
#ifdef NDEBUG
#error Keep assertions enabled for the fixture
#endif
#include <algorithm>
#include <cassert>
#include <cctype>
#include <iostream>
#include <set>
#include <string>
#include <vector>

namespace Unicode
{
    using String = std::string;
    String narrowToWide(const char *s) { return s; }
    String fold(String s)
    {
        for (char &ch : s)
            ch = static_cast<char>(std::tolower(static_cast<unsigned char>(ch)));
        return s;
    }
    bool caseInsensitiveCompare(String a, String b) { return fold(a) == fold(b); }
    String getTrim(String s)
    {
        auto a = s.find_first_not_of(" \t\n");
        return a == String::npos ? String() : s.substr(a, s.find_last_not_of(" \t\n") - a + 1);
    }
}

struct NetworkId { enum { cms_invalid = 0 }; };

struct CommandParser
{
    std::set<std::string> names;
    std::string selected;
    std::string last;
    int calls = 0;
    enum Status { ERR_CMD_NOT_FOUND, QUEUED, DENIED };
    Status status = QUEUED;
    const std::string &getCmd() const { return selected; }
    CommandParser *findParser(std::vector<std::string> const &words, int)
    {
        for (auto const &name : names)
            if (Unicode::fold(name).find(Unicode::fold(words.at(0))) == 0)
            {
                selected = name;
                return this;
            }
        return nullptr;
    }
    Status parse(int, std::string const &input, std::string &result)
    {
        ++calls;
        last = input;
        result = status == DENIED ? "denied" : "checked";
        return status;
    }
};

static bool tryShortcut(CommandParser &table, std::string const &strippedString, std::string &result)
{
    CommandParser *m_commandTableParser = &table;
    std::string const &line = Unicode::getTrim(strippedString);
    std::string const commandToken = line.substr(0, line.find_first_of(" \t\n"));
    std::vector<std::string> tokenVector{commandToken};
    // Simulate the existing exact match stage before the new block.
    auto match = table.findParser(tokenVector, 0);
    if (match && Unicode::caseInsensitiveCompare(commandToken, match->getCmd()))
        return table.parse(NetworkId::cms_invalid, strippedString, result) != CommandParser::ERR_CMD_NOT_FOUND;
    // INSERT_SHORTCUT_HERE
    return false;
}

int main()
{
    CommandParser table;
    table.names = {"dumpObjectInformation", "dumpPausedCommands", "dumpTargetInformation", "dumpZoneInformation"};
    assert(table.findParser({"dump"}, 0)->getCmd() == "dumpObjectInformation");
    assert(table.findParser({"dumpp"}, 0)->getCmd() == "dumpPausedCommands");
    std::string result;
    for (auto word : {"dump", "dUmP", "dumpp", "DUMPP", "dump\t", " dump ", "dumpPausedCommands"})
    {
        table.calls = 0;
        assert(tryShortcut(table, word, result));
        assert(table.calls == 1 && table.last == "dumpPausedCommands");
    }
    for (auto other : {"du", "dum", "dumppp", "dumpO", "dumpPau", "dumpT", "dumpZ", "dump object",
                       "dump 1", "dumpp force", "dump;message", "dump\tsecond", "holonet", "alias dump"})
    {
        table.calls = 0;
        assert(!tryShortcut(table, other, result) && table.calls == 0);
    }
    for (auto full : {"dumpObjectInformation", "dumpTargetInformation", "dumpZoneInformation"})
    {
        table.calls = 0;
        assert(tryShortcut(table, full, result) && table.calls == 1 && table.last == full);
    }
    table.status = CommandParser::DENIED;
    table.calls = 0;
    assert(tryShortcut(table, "dump", result) && result == "denied" && table.calls == 1);
    table.status = CommandParser::ERR_CMD_NOT_FOUND;
    table.calls = 0;
    assert(!tryShortcut(table, "dump", result) && result.empty() && table.calls == 1);
    table.status = CommandParser::QUEUED;
    table.names.erase("dumpPausedCommands");
    table.calls = 0;
    assert(!tryShortcut(table, "dump", result) && table.calls == 0);
    table.names.insert("dumpPausedCommandsExtra");
    assert(!tryShortcut(table, "dump", result) && table.calls == 0);
    table.names.insert("dumpPausedCommands");
    // Mixed-case P sorts ahead of the longer DumpPausedCommands in the native ordered set.
    // A literal lower-case dumpp in the same table would already sort after that command.
    for (auto exact : {"dump", "dumpP"})
    {
        table.names.insert(exact);
        table.calls = 0;
        assert(tryShortcut(table, exact, result) && table.calls == 1 && table.last == exact);
    }
    std::cout << "PASS both spellings, prior matches, command boundaries, unavailable and denied actions.\n";
}
