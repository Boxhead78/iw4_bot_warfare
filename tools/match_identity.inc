      // A returning test client can only reuse an index from this process'
      // immutable name list. No names or connect-string fragments come from
      // dvars. Ordinary additions keep the server's next unused list entry.
      BotDataIndex %= botNames.size();
      auto index = BotDataIndex;
      bool reused = false;
      const auto* fs = *Game::fs_gameDirVar;
      const auto* mod = fs ? fs->current.string : nullptr;
      if (mod && (!_stricmp(mod, "mods/mp_bots") || !_stricmp(mod, "mods\\mp_bots")) &&
          Game::Dvar_FindVar("bwl_return") && Game::Dvar_FindVar("bwl_seat"))
      {
        const auto* value = Game::Dvar_GetVariantString("bwl_return");
        if (value && value[0] >= '1' && value[0] <= '9')
        {
          char* end = nullptr;
          const auto request = std::strtoul(value, &end, 10);
          if (*end == '\0' && request > 0 && request <= botNames.size())
          {
            index = request - 1;
            reused = true;
          }
        }
        // A very small name list or a long server session can wrap the
        // cursor while an earlier bot is still present in the lobby.
        if (!reused && *Game::sv_maxclients && Game::svs_clients)
        {
          const auto slots = std::clamp((*Game::sv_maxclients)->current.integer, 0, 18);
          for (std::size_t tried = 0; tried < botNames.size() && tried <= 18; ++tried)
          {
            bool taken = false;
            for (int i = 0; i < slots; ++i)
            {
              const auto& player = Game::svs_clients[i];
              if (player.header.state < Game::CS_CONNECTED) continue;
              if (_strnicmp(player.name, botNames[index].first.c_str(), sizeof(player.name) - 1) == 0)
              {
                taken = true;
                break;
              }
            }
            if (!taken) break;
            index = (index + 1) % botNames.size();
          }
          BotDataIndex = index;
        }
        Game::Dvar_SetFromStringByName("bwl_return", "0");
        Game::Dvar_SetFromStringByName("bwl_seat", std::to_string(index + 1).c_str());
      }
      if (!reused) ++BotDataIndex;
