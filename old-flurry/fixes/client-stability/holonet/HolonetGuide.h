// Experimental x64 Dev client only. This lookup returns plain chat text.
#ifndef INCLUDED_OldFlurry_HolonetGuide_H
#define INCLUDED_OldFlurry_HolonetGuide_H

#include <string>

namespace OldFlurryHolonet
{
    struct Stop
    {
        char const * name;
        char const * terms;
        char const * waypoint;
        char const * guide;
    };

    // ASCII only. Do not include text entered by the player in the response.
    inline std::string fold(std::string const &text)
    {
        std::string out;
        bool gap = false;
        for (char ch : text)
        {
            if (ch == '\'')
                continue;
            if (ch >= 'A' && ch <= 'Z')
                ch = static_cast<char>(ch - 'A' + 'a');
            if ((ch >= 'a' && ch <= 'z') || (ch >= '0' && ch <= '9'))
            {
                if (gap && !out.empty())
                    out.push_back(' ');
                out.push_back(ch);
                gap = false;
            }
            else
                gap = true;
        }
        return out;
    }

    inline bool matches(std::string const &query, std::string const &haystack)
    {
        std::string::size_type start = 0;
        for (;;)
        {
            std::string::size_type const end = query.find(' ', start);
            if (haystack.find(query.substr(start, end - start)) == std::string::npos)
                return false;
            if (end == std::string::npos)
                return true;
            start = end + 1;
        }
    }

    inline std::string lookup(std::string const &input)
    {
        static Stop const stops[] = {
#include "HolonetRows.inc"
        };
        if (input.size() > 80)
            return "HoloNet accepts up to 80 characters.\n";

        std::string const query = fold(input);
        if (query.empty() || query == "help")
            return "Try /holonet demo or /holonet demo south.\n"
                   "Enter the /waypoint line in chat to add it to your datapad.\n";
        unsigned int seen = 0;
        std::string text;
        for (Stop const &stop : stops)
        {
            std::string const index = std::string(stop.terms) + " " + stop.waypoint;
            if (!matches(query, fold(index)))
                continue;
            if (seen++ == 3)
            {
                text += "More matches available. Add a planet or a name.\n";
                break;
            }
            text += stop.name;
            text += "\n";
            text += stop.waypoint;
            text += "\nhttps://example.invalid/wiki/#";
            text += stop.guide;
            text += "\n";
        }
        if (text.empty())
            return "No matching Old Flurry waypoint. Try /holonet help.\n";
        return text;
    }
}
#endif
