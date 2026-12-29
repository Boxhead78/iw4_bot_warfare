  // IW4 draws the overhead name, rank, title and emblem independently.
  // Empty names still produce a fallback label. Only change presentation
  // sizes in the local view during pilot views, replays and class selection.
  // Leave team HUD elements, recorded snapshots and the YOU arrow alone.
  namespace ReplayLabels
  {
    static bool covered(const int localClientNum)
    {
      const auto* cg = Game::cgArray;
      if (localClientNum != 0 || !cg || !cg->snap) return false;
      const auto* fs = *Game::fs_gameDirVar;
      const auto* game = fs ? fs->current.string : nullptr;
      if (!game || (_stricmp(game, "mods/mp_bots") && _stricmp(game, "mods\\mp_bots"))) return false;

      const auto* ui = Game::uiContext;
      if (ui && ui->openMenuCount > 0 && ui->openMenuCount <= 16)
      {
        const auto* menu = ui->menuStack[ui->openMenuCount - 1];
        if (menu && menu->window.name && !_stricmp(menu->window.name, "changeclass")) return true;
      }

      const auto& state = cg->predictedPlayerState;
      if (state.deltaTime <= 0 || !(state.otherFlags & Game::POF_FOLLOW)
          || unsigned(state.killCamClientNum) >= 18) return false;
      const auto* summary = Game::Dvar_GetVariantString("ui_opensummary");
      return summary && !std::strcmp(summary, "0");
    }

    static void setCovered(const bool coveredNow)
    {
      static bool changed = false;
      if (coveredNow == changed) return;
      struct Size
      {
        const char* key;
        float hidden = 0.0f;
        float before = 0.0f;
      };
      static Size sizes[] = {
        {"cg_overheadNamesSize"}, {"cg_overheadRankSize"}, {"cg_overheadIconSize"}, {"cg_overheadTitleSize"},
        // IW4 requires strictly positive waypoint dimensions. A hundredth
        // of a UI unit stays below a pixel even on the widest tested view.
        {"waypointIconWidth", .01f}, {"waypointIconHeight", .01f},
        {"waypointOffscreenPointerWidth", .01f}, {"waypointOffscreenPointerHeight", .01f}
      };
      for (auto& item : sizes)
      {
        const float prior = item.before;
        item.before = 0.0f;
        const auto* size = Game::Dvar_FindVar(item.key);
        if (!size || size->type != Game::DVAR_TYPE_FLOAT || size->flags != Game::DVAR_NONE ||
            size->domain.value.min > item.hidden || size->domain.value.max < item.hidden) continue;
        if (coveredNow)
        {
          if (!(size->current.value > item.hidden)) continue;
          item.before = size->current.value;
          Game::Dvar_SetFloat(size, item.hidden);
        }
        else if (prior > item.hidden && size->current.value == item.hidden && prior <= size->domain.value.max)
        {
          // Respect changes made elsewhere while this screen was open.
          Game::Dvar_SetFloat(size, prior);
        }
      }
      changed = coveredNow;
    }

    static void update(const int local, const bool flight = false)
    {
      if (local == 0) setCovered(flight || covered(local));
    }

    static void restore()
    {
      setCovered(false);
    }
  }
