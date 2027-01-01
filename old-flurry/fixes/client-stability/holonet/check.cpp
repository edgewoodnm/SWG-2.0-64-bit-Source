// Compile with assertions enabled. No game headers or network access needed.
#include "HolonetGuide.h"
#include <cassert>
#include <iostream>

#ifdef NDEBUG
#error The lookup test needs assertions enabled.
#endif

int main()
{
    using namespace OldFlurryHolonet;
    assert(lookup("") == lookup("HELP"));
    assert(lookup(" : ") == lookup(""));
    assert(lookup("NORTH, demo").find("https://example.invalid/wiki/#north") != std::string::npos);
    assert(lookup("Riders").find("Demo West") != std::string::npos);
    assert(lookup("South 33").find("sample 33 7 -44") != std::string::npos);
    assert(lookup("tower observation").find("Demo North") != std::string::npos);
    assert(lookup("tower observation").find("Demo South") == std::string::npos);
    assert(lookup("demo").find("More matches") != std::string::npos);
    assert(lookup("demo").find("Demo East") == std::string::npos);
    assert(lookup("demo east").find("Demo East") != std::string::npos);
    assert(lookup(std::string(80, 'x')).find("No matching") == 0);
    assert(lookup(std::string(81, 'x')).find("80 characters") != std::string::npos);
    assert(lookup("Echo Test Do Not Reflect").find("Echo Test") == std::string::npos);
    std::cout << "PASS local lookup with synthetic destinations.\n";
}
