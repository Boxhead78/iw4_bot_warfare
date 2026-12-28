  // IW4 draws the overhead name, rank, title and emblem independently.
  // Empty names still produce a fallback label. Suppress only these
  // presentation sizes while an archived killcam or class picker covers play.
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
        float before = 0.0f;
      };
      static Size sizes[] = {
        {"cg_overheadNamesSize"}, {"cg_overheadRankSize"}, {"cg_overheadIconSize"}, {"cg_overheadTitleSize"}
      };
      for (auto& item : sizes)
      {
        const float prior = item.before;
        item.before = 0.0f;
        const auto* size = Game::Dvar_FindVar(item.key);
        if (!size || size->type != Game::DVAR_TYPE_FLOAT || size->flags != Game::DVAR_NONE ||
            size->domain.value.min > 0.0f) continue;
        if (coveredNow)
        {
          if (!(size->current.value > 0.0f)) continue;
          item.before = size->current.value;
          Game::Dvar_SetFloat(size, 0.0f);
        }
        else if (prior > 0.0f && size->current.value == 0.0f && prior <= size->domain.value.max)
        {
          // Respect changes made elsewhere while this screen was open.
          Game::Dvar_SetFloat(size, prior);
        }
      }
      changed = coveredNow;
    }

    static void update(const int local)
    {
      if (local == 0) setCovered(covered(local));
    }

    static void restore()
    {
      setCovered(false);
    }
  }
