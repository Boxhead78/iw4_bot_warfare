// The front-end party feeders are empty on a dedicated server. Keep IW4's
// player cards, menus, focus and sounds, but bind rows to admitted clients.
namespace PartyList
{
  struct Result
  {
    int sequence{}, score{}, kills{}, deaths{}, assists{}, crew{}, gained{}, promotions{};
    char team{'-'};
  };

  struct Member
  {
    int slot{-1}, rank{}, prestige{}, title{}, emblem{}, y{}, order{};
    std::string name;
    Result result;
    bool same(const Member& other) const
    {
      return slot >= 0 && slot == other.slot && result.sequence == other.result.sequence;
    }
  };

  std::array<Member, 18> seats, display;
  Member pinned;
  int count = 0;
  bool german = false, inspecting = false;

  bool open(Game::UiContext* ui, const char* name)
  {
    auto* entry = Game::Menus_FindByName(ui, name);
    return entry && Game::Menus_MenuIsInStack(ui, entry);
  }

  void translate()
  {
    const auto* language = Game::Dvar_FindVar("loc_language");
    const auto* force = Game::Dvar_FindVar("loc_forceEnglish");
    german = language && language->current.integer == Game::LANGUAGE_GERMAN &&
             (!force || !force->current.enabled);
    publish("bwl_profile", german ? "SPIELERKARTE" : "PLAYER CARD");
    publish("bwl_prestige_hint", german ? "Wechsel im Hauptmen\xC3\xBC" : "Enter Prestige in the main menu");
    const auto caption = [](const char* key, const char* fallback) {
      const auto* label = Localization::Get(key);
      return label && *label && std::string_view(label) != key ? label : fallback;
    };
    publish("bwl_label_score", caption("MPUI_SCORE", german ? "Punkte" : "Score"));
    publish("bwl_label_kills", caption("MPUI_KILLS", german ? "Absch\xC3\xBCsse" : "Kills"));
    publish("bwl_label_assists", caption("MPUI_ASSISTS", "Assists"));
    publish("bwl_label_deaths", caption("MPUI_DEATHS", german ? "Tode" : "Deaths"));
  }

  int focusedRow(Game::menuDef_t* page)
  {
    if (!page || !page->items) return -1;
    constexpr std::string_view prefix = "bwl_person_";
    for (int n = 0; n < page->itemCount; ++n)
    {
      const auto* item = page->items[n];
      if (!item || !item->window.name || (item->window.dynamicFlags[0] & 6) != 6) continue;
      const std::string_view key = item->window.name;
      if (!key.starts_with(prefix)) continue;
      for (int i = 0; i < count; ++i)
        if (key.substr(prefix.size()) == std::to_string(i)) return i;
    }
    return -1;
  }

  void show(const Member& who, int row)
  {
    publish("bwl_card", std::to_string(row));
    publish("bwl_cself", who.slot == Game::cgArray[0].clientNum ? "1" : "0");
    publish("bwl_cname", who.name);
    publish("bwl_crank", std::to_string(who.rank));
    publish("bwl_cprestige", std::to_string(who.prestige));
    publish("bwl_ctitle", std::to_string(who.title));
    publish("bwl_cicon", std::to_string(who.emblem));
    const auto& s = who.result;
    publish("bwl_cscore", std::to_string(s.score));
    publish("bwl_ckills", std::to_string(s.kills));
    publish("bwl_cdeaths", std::to_string(s.deaths));
    publish("bwl_cassists", std::to_string(s.assists));
    std::string progress = "+" + std::to_string(s.gained) + " XP";
    if (s.promotions > 0)
      progress += "   +" + std::to_string(s.promotions) +
        (s.promotions == 1 ? (german ? " Rang" : " Rank") : (german ? " R\xC3\xA4nge" : " Ranks"));
    publish("bwl_cprogress", progress);
  }

  void input(bool live, bool previous, Game::UiContext* ui, Game::menuDef_t* board)
  {
    if (!live) return;
    if (!previous)
    {
      translate();
      // The game sets this after its final replay. Consume once per match.
      // F1 remains independent of the automatic opening preference.
      if (read("ui_opensummary") == "1" && read("bwl_report") != "0" &&
          Game::Menus_FindByName(ui, "popup_summary") && !open(ui, "popup_summary") &&
          ui->openMenuCount < 14 && Game::Menu_GetFocused(ui) == board)
      {
        Game::Menus_OpenByName(ui, "popup_summary");
        if (open(ui, "popup_summary")) publish("ui_opensummary", "0");
      }
    }
    const bool child = open(ui, "popup_callsign") || open(ui, "bw_barracks") ||
                       open(ui, "popup_summary") || open(ui, "cac_popup") || open(ui, "bw_loadouts");
    publish("bwl_editing", child ? "1" : "0");
    if (open(ui, "bw_player"))
    {
      // A mouse click can open this popup on the same frame as the hover.
      if (!inspecting)
      {
        inspecting = true;
        const int cursor = board->cursorItem[0];
        if (cursor >= 0 && cursor < board->itemCount && board->items && board->items[cursor] &&
            board->items[cursor]->window.name)
          for (int i = 0; i < count; ++i)
            if (board->items[cursor]->window.name == "bwl_person_" + std::to_string(i))
              pinned = display[i];
      }
      if (pinned.slot >= 0) show(pinned, -1);
      else Game::Menus_CloseRequest(ui, Game::Menus_FindByName(ui, "bw_player"));
      return;
    }
    inspecting = false;
    const int row = !child && Game::Menu_GetFocused(ui) == board ? focusedRow(board) : -1;
    if (row < 0)
    {
      pinned = {};
      publish("bwl_card", "-1");
    }
    else
    {
      pinned = display[row];
      show(pinned, row);
    }
  }

  // This is a fixed-size scoreboard for one game, unrelated to the map
  // pool. Reject incomplete or duplicate records. Display identities and
  // artwork always come from local IW4 client records.
  std::array<Result, 18> results()
  {
    std::array<Result, 18> data{};
    const auto packet = read("bwl_people");
    if (packet.empty() || packet.size() > 1000) return data;
    std::istringstream input(packet);
    int slot;
    while (input >> std::ws && !input.eof())
    {
      if (!(input >> slot) || slot < 0 || slot >= 18 || data[slot].sequence) return {};
      auto& s = data[slot];
      if (!(input >> s.sequence >> s.score >> s.kills >> s.deaths >> s.assists >>
          s.crew >> s.gained >> s.promotions >> s.team) || s.sequence < 1 || s.crew < 0 ||
          s.gained < 0 || s.gained > 5652500 || s.promotions < 0 || s.promotions > 99 ||
          std::string_view("-abr").find(s.team) == std::string_view::npos) return {};
    }
    return data;
  }

  void update(bool live, const std::string& admitted, Game::UiContext* ui, Game::menuDef_t* board)
  {
    const int oldCount = count;
    const auto selected = pinned;
    const int position = live ? focusedRow(board) : -1;
    count = 0;
    int me = -1;
    if (live)
    {
      for (auto k : {"a", "b", "next"}) label(k);
      const auto local = Game::cgArray[0].clientNum;
      const auto records = results();
      const bool locked = read("bwl_locked") == "1";
      const bool teams = locked && read("bwl_teams") == "1";
      const auto phase = read("bwl_phase");
      std::string status = read("bwl_clock");
      if (phase == "wait") status = german ? "Warte auf Spieler" : "Waiting for players";
      if (phase == "fill") status = german ? "Spieler werden gesucht" : "Finding players";
      if (phase == "teams") status = german ? "Teams werden gebildet" : "Balancing teams";
      publish("bwl_status", status);
      const auto first = local >= 0 && local < 18 && records[local].team == 'b' ? 'b' : 'a';
      const auto second = first == 'a' ? 'b' : 'a';
      // Do not withdraw confirmed slots when the transport of a port is
      // released after the vote and before the next loading screen.
      for (int i = 0; i < 18; ++i)
      {
        auto& seat = seats[i];
        if (admitted.size() == 18 && admitted[i] != '1')
        {
          seat = {};
          continue;
        }
        const auto& member = Game::cgClientInfo[i];
        if (records[i].sequence && records[i].sequence != seat.result.sequence) seat = {};
        if (member.infoValid && member.name[0] && member.clientNum == i)
        {
          seat.slot = i;
          seat.name.assign(member.name, strnlen_s(member.name, sizeof(member.name)));
          std::erase_if(seat.name, [](unsigned char ch){ return ch < 32 || ch == 127; });
          seat.rank = std::clamp(member.rank, 0, 99);
          seat.prestige = std::clamp(member.prestige, 0, 10);
          seat.title = member.playerCardTitle < 1024 ? int(member.playerCardTitle) : 0;
          seat.emblem = member.playerCardIcon < 1024 ? int(member.playerCardIcon) : 0;
          if (!records[i].sequence) seat.result.score = member.score;
        }
        if (records[i].sequence) seat.result = records[i];
        if (seat.slot < 0 || seat.name.empty()) continue;
        seat.order = seat.result.sequence;
        display[count++] = seat;
      }
      // Keep friends contiguous even when their transport slots are not.
      for (int i = 0; i < count; ++i)
        if (display[i].result.crew)
          for (int j = 0; j < count; ++j)
            if (display[i].result.crew == display[j].result.crew)
              display[i].order = std::min(display[i].order, display[j].result.sequence);
      const auto group = [&](const Member& person) {
        // A smaller free-for-all also has a reserve, but no factions.
        if (!teams) return locked && person.result.team == 'r' ? 2 : 0;
        return person.result.team == first ? 0 : person.result.team == second ? 1 : 2;
      };
      std::stable_sort(display.begin(), display.begin() + count, [&](const Member& a, const Member& b) {
        if (group(a) != group(b)) return group(a) < group(b);
        if (a.slot == local || b.slot == local) return a.slot == local && b.slot != local;
        if (a.order != b.order) return a.order < b.order;
        return a.result.sequence < b.result.sequence;
      });
      const auto side = [&](char which) {
        return which == 'a' ? (german ? "ALLIIERTE" : "ALLIES") : (german ? "ACHSE" : "AXIS");
      };
      publish("bwl_first", side(first));
      publish("bwl_second", side(second));
      publish("bwl_reserve", "RESERVE");
      // Leave space for a full callsign without covering the count or
      // adjacent names when the mouse crosses the first or last slot.
      const bool compact = count >= 17;
      publish("bwl_compact", compact ? "1" : "0");
      int y = 33;
      int before = -1;
      int headers[3]{};
      int follow = -1;
      for (int i = 0; i < count; ++i)
      {
        auto& item = display[i];
        const int part = group(item);
        if ((teams || part == 2) && part != before)
        {
          headers[part] = y;
          y += 14;
        }
        before = part;
        item.y = y;
        y += compact ? 16 : 18;
        if (local == item.slot) me = i;
        if (item.same(selected)) follow = i;
        const auto key = std::to_string(i);
        publish("bwl_y" + key, std::to_string(item.y));
        publish("bwl_name" + key, item.name);
        publish("bwl_rank" + key, std::to_string(item.rank));
        publish("bwl_prestige" + key, std::to_string(item.prestige));
        publish("bwl_score" + key, std::to_string(item.result.score));
        publish("bwl_group" + key, std::to_string(item.result.crew));
      }
      publish("bwl_card_y", std::to_string(y + 6));
      publish("bwl_first_y", std::to_string(headers[0]));
      publish("bwl_second_y", std::to_string(headers[1]));
      publish("bwl_reserve_y", std::to_string(headers[2]));
      if (open(ui, "bw_player") && selected.slot >= 0 && follow < 0)
      {
        Game::Menus_CloseRequest(ui, Game::Menus_FindByName(ui, "bw_player"));
        pinned = {};
      }
      if (position >= 0 && follow >= 0 && follow != position && Game::Menu_GetFocused(ui) == board)
      {
        const auto name = "bwl_person_" + std::to_string(follow);
        for (int i = 1; i < board->itemCount; ++i)
          if (board->items[i] && board->items[i]->window.name && name == board->items[i]->window.name)
          {
            board->cursorItem[0] = i - 1;
            Game::Menu_SetNextCursorItem(ui, board, 0);
            break;
          }
      }
    }
    else
    {
      seats = {};
      display = {};
      pinned = {};
      inspecting = false;
      titles.clear();
      publish("bwl_editing", "0");
      publish("bwl_card", "-1");
    }
    for (int n = count; n < oldCount; ++n)
    {
      const auto key = std::to_string(n);
      for (auto prefix : {"bwl_name", "bwl_rank", "bwl_prestige", "bwl_score", "bwl_group", "bwl_y"})
        publish(prefix + key, "");
    }
    publish("bwl_me", std::to_string(me));
    publish("bwl_count", std::to_string(count));
  }
}
