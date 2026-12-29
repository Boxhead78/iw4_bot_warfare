// Simulate the live HUD list, including video restarts, using no game data.
#include <cassert>
#include <cstring>
#include <iterator>

namespace Game
{
  struct itemDef_s {};
  struct menuDef_t
  {
    struct Window { const char* name; } window;
    int itemCount;
    itemDef_s** items;
  };
  struct Context { menuDef_t* Menus[24]; int menuCount; };
  static Context desktop{};
  static Context* cgDC = &desktop;
}

#include "../operator_panels.inc"

int main()
{
  using namespace Game;
  itemDef_s* content[36]{};
  itemDef_s* revised[36]{};
  menuDef_t views[] = {
    {{"minimap_fullscreen"}, 15, content},
    {{"scorebar_hd"}, 33, content}, {{"scorebar_sd"}, 28, content},
    {{"weaponbar_hd"}, 19, content}, {{"weaponbar_sd"}, 17, content},
    {{"dpad_hd"}, 12, content}, {{"dpad_sd"}, 9, content},
    {{"xpbar_hd"}, 19, content}, {{"xpbar_sd"}, 20, content},
    {{"perks_info_hd"}, 14, content}, {{"perks_info_sd"}, 14, content},
    {{"hud_fullscreen"}, 19, content}, {{"killcam_fullscreen"}, 9, content},
    {{"weaponbar_extra"}, 14, content}, {{"targetmap_fullscreen"}, 13, content},
    {{nullptr}, 15, content}, {{"dpad_hd"}, 5, nullptr}
  };
  int counts[std::size(views)]{};
  for (int i = 0; i < int(std::size(views)); ++i)
  {
    desktop.Menus[i] = &views[i];
    counts[i] = views[i].itemCount;
  }
  desktop.menuCount = int(std::size(views)) + 1;
  for (const bool active : {false, true, true, false, false, true, false})
  {
    OperatorPanels::update(active);
    for (int i = 0; i < int(std::size(views)); ++i)
      assert(views[i].itemCount == ((active && i < 11) ? 0 : counts[i]));
  }
  // Another feature changed a count, a new menu replaced a previous one
  // and a third menu now refers to a different allocation.
  OperatorPanels::update(true);
  views[0].itemCount = 21;
  menuDef_t replacement{{"scorebar_hd"}, 0, revised};
  desktop.Menus[1] = &replacement;
  views[2].items = revised;
  OperatorPanels::update(false);
  assert(views[0].itemCount == 21 && views[1].itemCount == 0);
  assert(replacement.itemCount == 0 && views[2].itemCount == 0);
  views[0].itemCount = 15;
  OperatorPanels::update(true);
  replacement.itemCount = 29;
  OperatorPanels::update(true);
  assert(replacement.itemCount == 0);
  OperatorPanels::update(false);
  assert(replacement.itemCount == 29);
  // A bulk unload empties the context. Reusing an address without an
  // active item array must not revive the preceding map's counts.
  const int num = desktop.menuCount;
  OperatorPanels::update(true);
  desktop.menuCount = 0;
  OperatorPanels::update(false);
  desktop.menuCount = num;
  OperatorPanels::update(false);
  assert(!views[0].itemCount);
  views[0].itemCount = 10;
  for (int bad : {-1, 0, 25})
  {
    desktop.menuCount = bad;
    OperatorPanels::update(true);
    assert(views[0].itemCount == 10);
  }
  cgDC = nullptr;
  OperatorPanels::update(true);
  OperatorPanels::update(false);
}
