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

    std::string arenaName(std::istream& source, const std::string& map)
    {
      std::string line, name, declared;
      while (std::getline(source, line))
      {
        std::istringstream row(line);
        std::string key, value;
        if (!(row >> std::quoted(key))) continue;
        if (key == "}")
        {
          if (declared == map) return name;
          name.clear();
          declared.clear();
        }
        else if (key == "{")
        {
          name.clear();
          declared.clear();
        }
        else if (row >> std::quoted(value))
        {
          if (key == "map") declared = value;
          if (key == "longname") name = value;
        }
      }
      return declared == map ? name : std::string{};
    }

    bool titleKey(const std::string& value)
    {
      return value.starts_with("MPUI_") || value.starts_with("PATCH_");
    }

    std::string translatedTitle(std::string value)
    {
      if (titleKey(value))
      {
        const auto* translated = Localization::Get(value.c_str());
        if (!translated || !*translated) return {};
        value = std::string(translated);
      }
      if (value.size() < 2 || value.size() > 63 || titleKey(value) || value.starts_with("mp_") ||
          std::any_of(value.begin(), value.end(), [](unsigned char ch){ return ch < 32 || ch == 127; }))
        return {};
      return value;
    }

    std::string title(const std::string& map)
    {
      if (const auto* label = Localization::LocalizeMapName(map.c_str()))
      {
        if (auto result = translatedTitle(label); !result.empty()) return result;
      }

      // On a port, UI_LoadArenas can contain only the mounted map.
      // Resolve both unmounted ports and stock candidates from the
      // installed files without opening their fastfiles or changing maps.
      std::ifstream input(Maps::GetArenaPath(map), std::ios::binary | std::ios::ate);
      if (input && input.tellg() >= 0 && input.tellg() <= 262144)
      {
        input.seekg(0);
        if (auto result = translatedTitle(arenaName(input, map)); !result.empty()) return result;
      }
      FileSystem::File stock("mp/basemaps.arena");
      if (stock.exists())
      {
        std::istringstream rows(stock.getBuffer());
        if (auto result = translatedTitle(arenaName(rows, map)); !result.empty()) return result;
      }
      // DLC localization can be unavailable until the zone loads.
      // Match the native English display names when no translation exists.
      static const std::map<std::string, std::string> dlc{
        {"mp_abandon", "Carnival"}, {"mp_compact", "Salvage"}, {"mp_complex", "Bailout"},
        {"mp_fuel2", "Fuel"}, {"mp_storm", "Storm"}, {"mp_strike", "Strike"},
        {"mp_trailerpark", "Trailer Park"}, {"mp_vacant", "Vacant"}
      };
      if (const auto found = dlc.find(map); found != dlc.end()) return found->second;
      auto readable = map.substr(3);
      std::replace(readable.begin(), readable.end(), '_', ' ');
      if (!readable.empty() && readable.front() >= 'a' && readable.front() <= 'z')
        readable.front() = static_cast<char>(readable.front() - 'a' + 'A');
      return readable;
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

    // Scrolling can move several visible rows without another mouseEnter.
    // The engine then keeps the hover bit on the previous item. Identify the
    // focused proxy and test its real button in the current screen placement.
    bool pointerOverRow(const Game::UiContext& ui, const Game::menuDef_t& menu)
    {
      if (!ui.isCursorVisible || !menu.items) return false;
      constexpr int focus = 2;
      constexpr int visible = 4;
      constexpr std::string_view prefix = "bw_key_";
      std::string_view button;
      for (int i = 0; i < menu.itemCount; ++i)
      {
        const auto* item = menu.items[i];
        if (!item || item->type != 6 || !item->window.name ||
            (item->window.dynamicFlags[0] & (focus | visible)) != (focus | visible)) continue;
        const std::string_view name = item->window.name;
        if (!name.starts_with(prefix)) continue;
        if (!button.empty()) return false;
        button = name.substr(prefix.size());
      }
      if (button.empty()) return false;
      const auto* placement = Game::ScrPlace_GetViewPlacement(0);
      if (!placement) return false;
      const float x = Game::ScrPlace_ApplyX(placement, ui.cursor.x, 4);
      const float y = Game::ScrPlace_ApplyY(placement, ui.cursor.y, 4);
      for (int i = 0; i < menu.itemCount; ++i)
      {
        const auto* item = menu.items[i];
        if (!item || item->type != 1 || !item->window.name ||
            !(item->window.dynamicFlags[0] & visible) || button != item->window.name) continue;
        auto rect = item->window.rect;
        Game::ScrPlace_ApplyRect(placement, &rect.x, &rect.y, &rect.w, &rect.h, rect.horzAlign, rect.vertAlign);
        return x >= rect.x && x < rect.x + rect.w && y >= rect.y && y < rect.y + rect.h;
      }
      return false;
    }

    // Opening a popup under the cursor can run mouseEnter before its
    // onOpen reset. Use the actual hit flag for this click. Keep menu
    // actions, eligibility and focus with IW4's own handler.
    void checkRowHit(bool scrolling)
    {
      auto* ui = Game::uiContext;
      if (!ui || ui->openMenuCount < 1 || ui->openMenuCount > 16 || !LobbyCards::active()) return;
      const auto* menu = Game::Menu_GetFocused(ui);
      if (!menu || !menu->window.name) return;
      const std::string_view name = menu->window.name;
      if (scrolling)
      {
        if (!name.starts_with("bw_") && !name.starts_with("popup_cac_")) return;
        int* target = nullptr;
        int row = -1;
        for (auto& var : ui->localVars.table)
        {
          if (var.type != Game::UILOCALVAR_INT || !var.name) continue;
          const std::string_view key = var.name;
          if (key == "bwListTarget") target = &var.u.integer;
          if (key == "bwListRow") row = var.u.integer;
        }
        if (target) *target = row != -1 && pointerOverRow(*ui, *menu) ? row : -1;
        return;
      }
      if (!name.starts_with("bw_")) return;
      constexpr int mouseOver = 1;
      constexpr int visible = 4;
      bool hit = false;
      for (int i = 0; ui->isCursorVisible && i < menu->itemCount; ++i)
      {
        const auto* item = menu->items[i];
        if (!item || item->type != 1 || !item->window.name ||
            !std::string_view(item->window.name).starts_with("bw_")) continue;
        if ((item->window.dynamicFlags[0] & (mouseOver | visible)) == (mouseOver | visible))
        {
          hit = true;
          break;
        }
      }
      for (auto& var : ui->localVars.table)
      {
        if (var.type == Game::UILOCALVAR_INT && var.name && std::string_view(var.name) == "bwShortPointer")
        {
          var.u.integer = hit ? 1 : 0;
          return;
        }
      }
    }

    // Short lists have no viewport to move. Advance the focused menu's
    // own cursor so hidden rows, focus actions and previews stay in sync.
    void moveRow(Game::keyNum_t key)
    {
      auto* ui = Game::uiContext;
      if (!ui || ui->openMenuCount < 1 || ui->openMenuCount > 16 || !LobbyCards::active()) return;
      auto* menu = Game::Menu_GetFocused(ui);
      if (!menu || !menu->window.name || !std::string_view(menu->window.name).starts_with("bw_")) return;
      if (key == Game::K_DOWNARROW) Game::Menu_SetNextCursorItem(ui, menu, 0);
      else Game::Menu_SetPrevCursorItem(ui, menu, 0);
    }

    // The listener can still hear long-range world effects during the vote.
    // Use a free native volume layer only while the board is on screen.
    // Keep menu, radio, music and countdown on their normal 2D channels.
    void roomSound(bool live)
    {
      static_assert(offsetof(Game::snd_local_t, channelVolGroups) == 0x4034);
      static_assert(offsetof(Game::snd_local_t, channelvol) == 0x4c48);
      static_assert(offsetof(Game::snd_local_t, entchannel_count) == 0x62d0);
      static_assert(sizeof(Game::snd_entchannel_info_t) == 80);
      static constexpr int layer = 2;
      static int owned = 0;
      static float levels[64]{};
      auto& mix = *reinterpret_cast<Game::snd_local_t*>(0x1465143B0);
      auto& group = mix.channelVolGroups[layer];
      const int count = mix.entchannel_count;
      if (!mix.Initialized2d || !mix.Initialized3d || count < 1 || count > 64 ||
          !mix.channelVolGroups[0].active || !mix.channelvol)
      {
        owned = 0;
        return;
      }

      bool ours = owned == count && group.active;
      for (int i = 0; ours && i < count; ++i)
        ours = group.channelvol[i].goalvolume == levels[i];
      if (!live)
      {
        if (ours)
        {
          using ClearVolumes = void(*)(int, int);
          reinterpret_cast<ClearVolumes>(0x140243AD0)(layer, 80);
        }
        owned = 0;
        return;
      }
      if (group.active)
      {
        if (!ours) owned = 0;
        return;
      }

      for (int i = 0; i < count; ++i)
      {
        const float base = mix.channelVolGroups[0].channelvol[i].goalvolume;
        if (!(base >= 0.f && base <= 4.f)) return;
        levels[i] = mix.entchaninfo[i].is3d ? 0.f : base;
      }

      using SetVolumes = void(*)(int, const float*, int);
      reinterpret_cast<SetVolumes>(0x140247A20)(layer, levels, 100);
      owned = count;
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
      roomSound(live);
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
          // Mouse events and IW4's idle test use the system tick. The UI
          // clock can be several seconds behind after loading a zone.
          ui->cursor.lastMoveTime = Game::Sys_Milliseconds();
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
    Command::Add("bwCheckRowHit", [](const Command::Params* params)
    {
      if (params->size() == 1) checkRowHit(false);
      else if (params->size() == 2 && std::string_view(params->get(1)) == "list") checkRowHit(true);
    });
    Command::Add("bwNextRow", [](const Command::Params*) { moveRow(Game::K_DOWNARROW); });
    Command::Add("bwPrevRow", [](const Command::Params*) { moveRow(Game::K_UPARROW); });
    Scheduler::Loop(frame, Scheduler::Pipeline::MAIN);
  }
}
