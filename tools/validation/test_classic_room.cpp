// Standalone C++20 test for the production Classic intermission adapter.
// No game assets, player data or connection required.
#include <algorithm>
#include <array>
#include <cassert>
#include <cstring>
#include <map>
#include <sstream>
#include <string>
#include <string_view>

namespace Game
{
  struct Window { const char* name; int dynamicFlags[1]; };
  struct Button { Window window; };
  struct menuDef_t { int itemCount; Button** items; int cursorItem[1]; };
  struct UiContext { int openMenuCount; };
  struct Player
  {
    bool infoValid;
    char name[32];
    int clientNum, rank, prestige, playerCardTitle, playerCardIcon, score;
  };
  Player cgClientInfo[18]{};
  struct { int clientNum; } cgArray[1]{};
  constexpr int LANGUAGE_GERMAN = 2;
  struct Var { struct { int integer; bool enabled; } current; };
  Var* Dvar_FindVar(const char*) { return nullptr; }
  menuDef_t popup{}, report{};
  menuDef_t* focus{};
  unsigned opened{};
  menuDef_t* Menus_FindByName(UiContext*, std::string_view key)
  {
    if (key == "bw_player") return &popup;
    return key == "popup_summary" ? &report : nullptr;
  }
  bool Menus_MenuIsInStack(UiContext*, menuDef_t* m) { return focus == m; }
  void Menus_OpenByName(UiContext* ui, const char* key) { ++opened; focus = Menus_FindByName(ui, key); }
  void Menus_CloseRequest(UiContext*, menuDef_t* m) { assert(m == focus); focus = nullptr; }
  menuDef_t* Menu_GetFocused(UiContext*) { return focus; }
  void Menu_SetNextCursorItem(UiContext*, menuDef_t* m, int) { ++m->cursorItem[0]; }
}

namespace Localization { const char* Get(const char* key) { return key; } }
static std::map<std::string, std::string> values, titles;
static std::string read(const std::string& k) { return values[k]; }
static void publish(const std::string& k, const std::string& v) { values[k] = v; }
static void label(const char*) {}
#ifndef _MSC_VER
static std::size_t strnlen_s(const char* buf, std::size_t n) { return strnlen(buf, n); }
#endif
#include "../classic_room.inc"

int main()
{
  using namespace PartyList;
  Game::Button first{{"bwl_person_0", {4}}}, second{{"bwl_person_1", {6}}};
  Game::Button* rows[]{&first, &second};
  Game::menuDef_t board{2, rows, {1}};
  Game::UiContext ui{1};
  Game::focus = &board;
  const std::string all(18, '1');
  for (int i = 0; i < 18; ++i)
  {
    auto& p = Game::cgClientInfo[i];
    p = {true, "Player", i, 99-i, 6, 40+i, 4+i, 250};
    p.name[6] = char('A'+i);
  }
  const auto roster = [](int changed = 0) {
    std::ostringstream data;
    for (int i = 0; i < 18; ++i)
    {
      const auto crew = (i == 0 || i == 8) ? 4 : 0;
      data << i << " " << (i == 0 && changed ? 19 : i+1) << " " << 1000+i
           << " 11 4 3 " << crew << " 1700 2 " << (i == 16 ? 'r' : i % 2 ? 'b' : 'a') << " ";
    }
    return data.str();
  };
  for (const char* bad : {"18 1 1 1 0 0 0 99 0 a", "0 1 1 1 0 0 0 99 0 a 0 1",
                          "0 1 1 1 0 0 0 99 0 a trailing", "-1", "3 0 1 1 0 0 0 99 0 a",
                          "4 2 3 2 1 0 0 0 0 x", "0 1 1 1 0 0 1 20 100 r"})
  {
    values["bwl_people"] = bad;
    for (auto item : results()) assert(!item.sequence);
  }
  values["bwl_people"] = roster();
  values["ui_opensummary"] = "1";
  values["bwl_report"] = "1";
  Game::cgArray[0].clientNum = 17;
  input(true, false, &ui, &board);
  assert(Game::focus == &Game::report && read("ui_opensummary") == "0");
  Game::focus = &board;
  input(true, true, &ui, &board);
  assert(Game::opened == 1 && read("bwl_editing") == "0");
  update(true, all, &ui, &board);
  assert(count == 18 && display[0].slot == 17 && display[1].slot == 0 && display[2].slot == 8);
  assert(read("bwl_name17") == "PlayerQ" && read("bwl_score0") == "1017");
  input(true, true, &ui, &board);
  assert(read("bwl_cname") == "PlayerA" && read("bwl_cscore") == "1000");
  assert(read("bwl_cprogress") == "+1700 XP   +2 Ranks");
  assert(read("bwl_compact") == "1");
  assert(std::stoi(read("bwl_card_y")) >= display[17].y + 16 + 4);
  assert(std::stoi(read("bwl_card_y")) + 40 <= 370);
  assert(read("bwl_cself") == "0");
  show(display[0], 0);
  assert(read("bwl_cself") == "1");
  input(true, true, &ui, &board);
  assert(read("bwl_cself") == "0");
  Game::focus = &Game::popup;
  input(true, true, &ui, &board);
  assert(pinned.slot == 0);
  values["bwl_teams"] = "1";
  values["bwl_locked"] = "1";
  update(true, all, &ui, &board);
  assert(display[0].slot == 17 && read("bwl_first") == "AXIS" && read("bwl_second") == "ALLIES");
  assert(display[17].result.team == 'r' && display[17].y+16 <= 364);
  assert(Game::focus == &Game::popup && pinned.slot == 0);
  // A new player in the same slot cannot inherit an open card.
  values["bwl_people"] = roster(1);
  update(true, all, &ui, &board);
  assert(!Game::focus && pinned.slot == -1);
  values["bwl_teams"] = "0";
  update(true, all, &ui, &board);
  assert(display[17].result.team == 'r' && read("bwl_reserve_y") != "0");
  assert(read("bwl_first_y") == "0" && read("bwl_second_y") == "0");
  values["bwl_locked"] = "0";
  update(true, all, &ui, &board);
  assert(read("bwl_reserve_y") == "0");
  const auto admitted = std::string("0") + std::string(17, '1');
  update(true, admitted, &ui, &board);
  assert(count == 17 && read("bwl_name17").empty());
  Game::cgClientInfo[8].infoValid = false;
  update(true, admitted, &ui, &board);
  assert(count == 17); // confirmed slot retained during a port load
  update(false, "", &ui, nullptr);
  assert(count == 0 && read("bwl_card") == "-1" && read("bwl_name0").empty());
  Game::focus = &board;
  values["bwl_report"] = "0";
  values["ui_opensummary"] = "1";
  input(true, false, &ui, &board);
  assert(Game::opened == 1); // no phantom report on a late join
}
