// Test-only translation unit. Include the generated headless copy of the panel implementation.
#ifdef NDEBUG
#error Keep assertions enabled
#endif
#include "test_reader.cpp"
#include <cassert>
#include <iostream>

int main()
{
    using namespace HoloPanel;
    Panel panel;
    assert(panel.load() && panel.data.size() == 5);
    assert(panel.art && panel.counts[0] == 5 && panel.counts[1] == 2);
    panel.visible = 3;
    panel.view.query = L"north DEMO";
    panel.filter();
    assert(panel.hits.size() == 1 && panel.current()->f[0] == L"Demo North");
    assert(panel.current()->f[7].find(L"\v## Arrival\v") != S::npos);
    panel.view.query = L"beacon";
    panel.filter();
    assert(panel.hits.size() == 2);
    panel.view.query = L"Flight school";
    panel.filter();
    assert(panel.hits.size() == 1 && panel.current()->f[2] == L"Guides,Space");
    for (int i = 1; i < tabCount; ++i)
    {
        panel.view.tab = i;
        panel.filter();
        bool const chosen = S(tabs[i]) == L"Guides" || S(tabs[i]) == L"Space";
        assert(bool(panel.current()) == chosen);
    }
    panel.view.tab = 1;
    panel.filter();
    assert(panel.hits.empty() && !panel.current());
    panel.view.query = L"South 33";
    panel.filter();
    assert(panel.hits.size() == 1 && panel.current()->f[4] == L"/waypoint sample 33 7 -44 Demo South");
    panel.view.query.clear();
    panel.view.pos = 99;
    panel.filter();
    assert(panel.hits.size() == 2 && panel.view.pos == 1);
    std::cout << "PASS synthetic RCDATA, search, tab membership, detail text and selection bounds.\n";
}
