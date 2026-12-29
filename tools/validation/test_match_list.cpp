// Standalone intermission input checks. No IW4x installation required.
#include <cassert>
#include <cstring>
#include <string_view>

namespace Game
{
  enum { K_MWHEELDOWN = 205, K_MWHEELUP, K_PGDN = 163, K_PGUP, K_HOME, K_END };
  enum { KEYCATCH_UI = 16, PM_INTERMISSION = 5, CA_ACTIVE = 9 };
  static struct { int keyCatchers; } clientState{KEYCATCH_UI};
  static auto* clientUIActives = &clientState;
  static int connection = CA_ACTIVE;
  static int CL_GetLocalClientConnectionState(int slot) { assert(slot == 0); return connection; }
  static struct { int* snap; struct { int pm_type; } predictedPlayerState; }
    snapshot{&connection, {PM_INTERMISSION}};
  static auto* cgArray = &snapshot;
  static struct { struct { const char* string; } current; } fs{{"mods/mp_bots"}};
  static auto* mounted = &fs;
  static auto** fs_gameDirVar = &mounted;
  struct Window { const char* name; int dynamicFlags[1]; };
  struct Button { Window window; int type; };
  struct Action { int eventHandlerCount; };
  struct Key { int key; Action* action; Key* next; };
  struct Menu { Window window; int itemCount; Button** items; Key* onKey; };
  static struct Ui { int openMenuCount; Menu* menuStack[16]; Menu* focused; } context{};
  static auto* uiContext = &context;
  static Menu* Menu_GetFocused(Ui* ui) { return ui->focused; }
  static int received = 0, lastKey = 0;
  static bool UI_KeyEvent(int local, int key, int down)
  {
    assert(local == 0 && down);
    ++received;
    lastKey = key;
    // A native handler may return false after advancing its cursor.
    return false;
  }
}

#include "../match_list.inc"

int main()
{
  using namespace Game;
  Button row{{"bw_key_bw_pick_m27", {6}}, 6};
  Button* items[] = {nullptr, &row};
  Action action{1};
  Key handler{K_MWHEELDOWN, &action, nullptr};
  Key other{200, &action, &handler};
  Menu board{{"bw_intermission", {4}}, 0, nullptr, nullptr};
  Menu classes{{"bw_class_editor", {4}}, 0, nullptr, nullptr};
  Menu list{{"bw_list_assault_primary", {6}}, 2, items, &other};
  context = {3, {&board, &classes, &list}, &list};

  for (int key : {K_MWHEELDOWN, K_MWHEELUP, K_PGDN, K_PGUP, K_HOME, K_END})
  {
    handler.key = key;
    int before = received;
    assert(MatchList::handle(0, key, 1));
    assert(!MatchList::handle(0, key, 0));
    assert(received == before + 1 && lastKey == key);
  }
  handler.key = K_MWHEELDOWN;
  int saved = received;
  auto ignored = [] { assert(!MatchList::handle(0, K_MWHEELDOWN, 1)); };
  for (int key : {1, 9, 13, 27, 154, 155, 161, 162, 167, 168, 200, 201})
    assert(!MatchList::handle(0, key, 1));
  assert(!MatchList::handle(1, K_MWHEELDOWN, 1));
  for (int flags : {0, 1, 8, 17, 24, 32, 48, 80})
  {
    clientState.keyCatchers = flags;
    ignored();
  }
  clientState.keyCatchers = KEYCATCH_UI;
  connection = 0; ignored(); connection = CA_ACTIVE;
  snapshot.predictedPlayerState.pm_type = 0; ignored(); snapshot.predictedPlayerState.pm_type = PM_INTERMISSION;
  snapshot.snap = nullptr; ignored(); snapshot.snap = &connection;
  cgArray = nullptr; ignored(); cgArray = &snapshot;
  fs.current.string = "mods/other"; ignored();
  fs.current.string = nullptr; ignored();
  fs.current.string = "MODS\\mp_bots";
  mounted = nullptr; ignored(); mounted = &fs;
  uiContext = nullptr; ignored(); uiContext = &context;
  for (int count : {-1, 0, 1, 2, 17}) { context.openMenuCount = count; ignored(); }
  context.openMenuCount = 3;
  context.menuStack[0] = nullptr; ignored(); context.menuStack[0] = &board;
  context.focused = nullptr; ignored(); context.focused = &list;
  context.menuStack[2] = &classes; ignored(); context.menuStack[2] = &list;
  list.window.name = "popup_options"; ignored(); list.window.name = "bw_assault";
  list.items = nullptr; ignored(); list.items = items;
  list.itemCount = 1; ignored(); list.itemCount = 2;
  row.window.dynamicFlags[0] = 4; ignored();
  row.window.dynamicFlags[0] = 2; ignored(); row.window.dynamicFlags[0] = 7;
  row.type = 1; ignored(); row.type = 6;
  row.window.name = "bw_offer_reaper"; ignored(); row.window.name = "bw_key_bw_scroll_down";
  handler.key = K_MWHEELUP; ignored(); handler.key = K_MWHEELDOWN;
  handler.action = nullptr; ignored(); handler.action = &action;
  action.eventHandlerCount = 0; ignored(); action.eventHandlerCount = 1;
  assert(received == saved);
  assert(MatchList::handle(0, K_MWHEELDOWN, 1));
  assert(received == saved + 1);
}
