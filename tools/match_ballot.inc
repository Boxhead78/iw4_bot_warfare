    // Some clients reject scriptMenuResponse during intermission. Forward
    // only one bounded ballot index on the sender's own entity. Eligibility,
    // map selection, the per-player tally and the deadline stay in script.
    ClientCommand::Add("bwballot", [](Game::gentity_s* ent, const Command::ServerParams* args)
    {
      if (!ent || !ent->client || args->size() != 2 || ent->client->ps.pm_type != Game::PM_INTERMISSION) return;
      const auto* mod = *Game::fs_gameDirVar;
      const auto* fs = mod ? mod->current.string : nullptr;
      if (!fs || (_stricmp(fs, "mods/mp_bots") && _stricmp(fs, "mods\\mp_bots"))) return;
      const auto* token = args->get(1);
      if (!token || token[0] < '0' || token[0] > '2' || token[1]) return;
      const auto name = Game::SL_GetString("bwl_ballot", 0);
      Game::Scr_AddInt(token[0] - '0');
      Game::Scr_Notify(ent, static_cast<std::uint16_t>(name), 1);
      Game::SL_RemoveRefToString(name);
    });
