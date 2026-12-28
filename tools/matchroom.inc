#include "Maps.hpp"
#include <iomanip>

// Read the actual server roster from the same client records as the
// scoreboard. Only lightweight display data is held while the lobby is open.
namespace Components::MatchRoom
{
  namespace
  {
    std::string read(const std::string& key)
    {
      if (!Game::Dvar_FindVar(key.c_str())) return {};
      const auto* data = Game::Dvar_GetVariantString(key.c_str());
      return data ? data : "";
    }

    void publish(const std::string& key, const std::string& text)
    {
      if (read(key) != text) Game::Dvar_SetFromStringByName(key.c_str(), text.c_str());
    }

    std::string title(const std::string& map)
    {
      const auto* label = Localization::LocalizeMapName(map.c_str());
      if (label && label[0] && label[1] && map != label) return label;

      // A port not mounted yet may have no entry in UI_LoadArenas.
      // Read only its local title. Preserve punctuation such as U-Turn.
      std::ifstream input(Maps::GetArenaPath(map), std::ios::binary | std::ios::ate);
      if (!input || input.tellg() > 262144) return map;
      input.seekg(0);
      std::string line, name, declared;
      while (std::getline(input, line))
      {
        std::istringstream row(line);
        std::string key, value;
        if (!(row >> key >> std::quoted(value))) continue;
        if (key == "map") declared = value;
        else if (key == "longname") name = value;
      }
      if (declared != map || name.empty() || name.size() > 63 ||
          std::any_of(name.begin(), name.end(), [](unsigned char ch){ return ch < 32 || ch == 127; }))
        return map;
      if (name.starts_with("MPUI_") || name.starts_with("PATCH_"))
      {
        const auto* translated = Localization::Get(name.c_str());
        if (translated && *translated) return translated;
      }
      return name;
    }

    std::map<std::string, std::pair<std::string, std::string>> titles;

    void label(const std::string& suffix)
    {
      const auto map = read("bwl_map" + suffix);
      const auto mode = read("bwl_mode" + suffix);
      if (!map.starts_with("mp_") || map.size() > 40 || mode.empty() || mode.size() > 12 ||
          (map + mode).find_first_not_of("abcdefghijklmnopqrstuvwxyz_0123456789") != std::string::npos) return;
      auto& entry = titles[suffix];
      if (entry.first != map) entry = {map, title(map)};
      publish("bwl_location" + suffix, entry.second);
      const auto* gameLabel = Game::UI_LocalizeGameType(mode.c_str());
      publish("bwl_game" + suffix, gameLabel && *gameLabel ? std::string(gameLabel) : mode);
    }

    void captions()
    {
      const auto* language=Game::Dvar_FindVar("loc_language");
      const auto* force=Game::Dvar_FindVar("loc_forceEnglish");
      const bool de=language && language->current.integer==Game::LANGUAGE_GERMAN &&
                    (!force || !force->current.enabled);
      publish("bwl_heading",de ? "SPIELOBBY" : "MATCH LOBBY");
      publish("bwl_players",de ? "SPIELER" : "PLAYERS");
      publish("bwl_prompt",de ? "KARTENWAHL" : "VOTE FOR MAP");
      publish("bwl_result",de ? "GEWINNER" : "NEXT MAP");
      publish("bwl_random",de ? "Zufall" : "Random");
      publish("bwl_clock",de ? "Spiel startet in" : "Game starting in");
      publish("bwl_packages",de ? "Abschussserien" : "Killstreak Rewards");
    }

    // The engine can drop a second client command within a short burst.
    // Retry just the most recent card, only while the server's own echo
    // disagrees. Never send text supplied by a dvar to the command buffer.
    void checkVote(bool live, unsigned now)
    {
      static int pending = -1;
      static unsigned since = 0;
      static int retries = 0;
      const auto goal = read("bwl_request");
      const auto options = read("bwl_options");
      if (!live || read("bwl_locked") != "0" || goal.size() != 1 || goal[0] < '0' || goal[0] > '2' ||
          options.size() != 1 || options[0] <= goal[0] || options[0] > '3')
      {
        if (pending >= 0) publish("bwl_request", "-1");
        pending = -1;
        return;
      }
      const int current = goal[0] - '0';
      if (current != pending)
      {
        pending = current;
        since = now;
        retries = 0;
      }
      // Allow the echo of a preceding click to arrive before clearing
      // the request, including a fast change back to the original choice.
      if (now - since < 1150) return;
      if (read("bwl_mine") == goal || retries >= 2)
      {
        publish("bwl_request", "-1");
        pending = -1;
        return;
      }
      constexpr const char* votes[] = {"cmd bwballot 0\n", "cmd bwballot 1\n", "cmd bwballot 2\n"};
      Game::Cbuf_AddText(0, votes[current]);
      since = now;
      ++retries;
    }

    void frame()
    {
      static bool wasOpen = false;
      static unsigned now = 0;
      const auto t = static_cast<unsigned>(Game::Sys_Milliseconds());
      if (!wasOpen)
      {
        if (t - now < 100) return;
        now = t;
      }
      auto* ui = Game::uiContext;
      const bool ready = Game::CL_GetLocalClientConnectionState(0)==Game::CA_ACTIVE &&
                         ui && ui->openMenuCount >= 0 && ui->openMenuCount <= 16 && LobbyCards::active() &&
                         Game::cgArray && Game::cgArray[0].snap && Game::cgClientInfo &&
                         Game::cgArray[0].predictedPlayerState.pm_type == Game::PM_INTERMISSION;
      const bool wanted = ready && read("bwl_active") == "1";
      auto* board = wanted ? Game::Menus_FindByName(ui, "bw_intermission") : nullptr;
      if (board)
      {
        if (auto* score = Game::Menus_FindByName(ui, "scoreboard"); score && Game::Menus_MenuIsInStack(ui, score))
          Game::Menus_CloseRequest(ui, score);
        if (!Game::Menus_MenuIsInStack(ui, board))
        {
          captions();
          Game::Menus_OpenByName(ui, "bw_intermission");
        }
      }
      const bool live = board && Game::Menus_MenuIsInStack(ui, board);
      // Opening the menu alone leaves IW4 in UIMENU_SCOREBOARD. In that
      // state the game recenters the mouse even with KEYCATCH_UI set.
      auto* info = Game::uiInfoArray;
      if (live && info && &info->uiDC == ui && (!wasOpen ||
          info->currentMenuType == Game::UIMENU_SCOREBOARD || info->currentMenuType == Game::UIMENU_NONE))
        info->currentMenuType = Game::UIMENU_SCRIPT_POPUP;
      if (!live && wasOpen)
      {
        if (info && &info->uiDC == ui && info->currentMenuType == Game::UIMENU_SCRIPT_POPUP &&
            (ui->openMenuCount == 0 || read("bwl_open") == "1"))
          info->currentMenuType = Game::UIMENU_NONE;
        publish("bwl_active", "0");
      }
      if (live && !Game::Key_IsCatcherActive(0, Game::KEYCATCH_CONSOLE | Game::KEYCATCH_CHAT))
      {
        if (!Game::Key_IsCatcherActive(0, Game::KEYCATCH_UI))
          Game::Key_SetCatcher(0, Game::KEYCATCH_UI);
        if (!wasOpen)
        {
          if (ui->cursor.x == 0.f && ui->cursor.y == 0.f)
          {
            ui->cursor.x = 320.f;
            ui->cursor.y = 240.f;
          }
          ui->cursor.lastMoveTime = ui->realTime;
        }
        ui->isCursorVisible = 1;
      }
      // A transport slot can appear in cgClientInfo while the map is
      // still loading. Publish only players admitted by the server.
      static std::string admitted;
      const auto seats = live ? read("bwl_slots") : std::string{};
      // The winner's photograph changes immediately. Publish its two
      // captions in that same frame, even when the roster is unchanged.
      const bool newResult = live && !titles.contains("next") && !read("bwl_mapnext").empty();
      if ((!wasOpen && !live) || (wasOpen && live && !newResult &&
          t - now < 150 && seats == admitted)) return;
      admitted = seats;
      now = t;
      checkVote(live, t);
      wasOpen = live;
      // A port releases its bot transports before the loading screen
      // takes over. Keep confirmed rows until withdrawal or menu exit.
      struct Seat { std::string name; int rank{}, prestige{}; };
      static std::array<Seat, 18> seatsBySlot{};
      if (!live)
      {
        seatsBySlot = {};
        titles.clear();
      }
      int rows = 0;
      int me = -1;
      if (live)
      {
        for (auto k : {"a", "b", "next"}) label(k);
        const auto local = Game::cgArray[0].clientNum;
        for (int pass = 0; pass < 2; ++pass)
        {
          for (int i = 0; i < 18; ++i)
          {
            if ((local == i) != (pass == 0)) continue;
            auto& seat = seatsBySlot[i];
            if (admitted.size() == 18 && admitted[i] != '1')
            {
              seat = {};
              continue;
            }
            const auto& member = Game::cgClientInfo[i];
            if (member.infoValid && member.name[0] && member.clientNum == i)
            {
              seat.name.assign(member.name, strnlen_s(member.name, sizeof(member.name)));
              std::erase_if(seat.name, [](unsigned char ch) { return ch < 32 || ch == 127; });
              seat.rank = std::clamp(member.rank, 0, 99);
              seat.prestige = std::clamp(member.prestige, 0, 10);
            }
            else if (admitted.size() != 18) seat = {};
            if (seat.name.empty()) continue;
            const auto key = std::to_string(rows);
            publish("bwl_name" + key, seat.name);
            publish("bwl_rank" + key, std::to_string(seat.rank));
            publish("bwl_prestige" + key, std::to_string(seat.prestige));
            if (i == local) me = rows;
            ++rows;
          }
        }
      }
      for (int n = rows; n < 18; ++n)
      {
        const auto key = std::to_string(n);
        for (auto prefix : {"bwl_name", "bwl_rank", "bwl_prestige"}) publish(prefix + key, "");
      }
      publish("bwl_me", std::to_string(me));
      publish("bwl_count", std::to_string(rows));
    }
  }

  void init()
  {
    Scheduler::Loop(frame, Scheduler::Pipeline::MAIN);
  }
}
