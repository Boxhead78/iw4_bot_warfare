    // The local launcher passes a session id, never a path or a command.
    // Let explicit administrator overrides and non-dedicated games retain
    // the native rotation path.
    const auto* poolId = Game::Dvar_FindVar("bwl_pool");
    const auto* fs = *Game::fs_gameDirVar;
    const auto* game = fs ? fs->current.string : nullptr;
    if (Dedicated::IsEnabled() && game && (!_stricmp(game, "mods/mp_bots") || !_stricmp(game, "mods\\mp_bots")) &&
        poolId && !SVRandomMapRotation.get<bool>() && !*SVMapRotation->current.string)
    {
      const std::string ticket = Game::Dvar_GetVariantString("bwl_pool");
      if (!ticket.empty())
      {
        static std::optional<MatchPool::Pool> pool;
        static std::string owner;
        try
        {
          if (!pool)
          {
            if (!DedicatedRotation.empty()) throw std::runtime_error("Competing server rotation commands");
            std::ifstream input("userraw/bw_rotation.pool", std::ios::binary);
            auto entries = MatchPool::readPlan(input, ticket);
            pool.emplace(std::move(entries), std::random_device{}());
            // Use IW4x's addGametype/addMap backing list for map membership,
            // server status and the native vote command. Never stream a long
            // rotation through a dvar or the console's command buffer.
            for (const auto& entry : pool->entries())
            {
              DedicatedRotation.addEntry("gametype", entry.preferred);
              DedicatedRotation.addEntry("map", entry.map);
            }
            owner = ticket;
            Logger::Print("Match rotation ready: {} maps, {} native entries\n",
                          pool->entries().size(), DedicatedRotation.getEntriesSize());
          }
          if (owner != ticket) throw std::runtime_error("Rotation changed during the session");
          const std::string requested = Game::Dvar_FindVar("bwl_pick") ? Game::Dvar_GetVariantString("bwl_pick") : "";
          const auto next = pool->take(requested);
          const auto& row = pool->entries()[next.id];
          const auto& target = pool->entries()[pool->choices().front().id];
          if (!requested.empty() && requested != pool->card(next))
            Logger::Warning(Game::CON_CHANNEL_SERVER, "Discarded a stale map ballot\n");
          Game::Dvar_SetFromStringByName("bwl_pick", "");
          Game::Dvar_SetFromStringByName("bwl_plan", pool->offer(next).c_str());
          Game::Dvar_SetFromStringByName("bots_before_usermap", target.port ? row.map.c_str() : "-");
          Logger::Print("Match rotation #{}: {} {} (cycle {}, {} available)\n",
                        pool->played(), row.map, next.mode, pool->cycle(), pool->available());
          RotationData selection;
          selection.setHandler("gametype", ApplyGametype);
          selection.setHandler("map", ApplyMap);
          selection.addEntry("gametype", next.mode);
          selection.addEntry("map", row.map);
          ClearNextMap();
          Game::Dvar_SetStringByName("ui_gametype", next.mode.c_str());
          ApplyRotation(selection);
        }
        catch (const std::exception& error)
        {
          Logger::PrintError(Game::CON_CHANNEL_ERROR, "Match rotation rejected: {}\n", error.what());
        }
        return;
      }
    }
