ClassicMapEffects::Append(data);

// IW4 frees front-end zones before map load. The localized files contain
// the menus. The stock ui_mp zone supplies the awards in those menus.
// Leave maps, alternate mods, servers and language changes to IW4.
if (!Dedicated::IsEnabled() && Game::fs_gameDirVar && *Game::fs_gameDirVar)
{
  const auto* fs = (*Game::fs_gameDirVar)->current.string;
  if (fs && (!_stricmp(fs, "mods/mp_bots") || !_stricmp(fs, "mods\\mp_bots")))
  {
    for (auto it = data.begin(); it != data.end(); )
    {
      const auto* id = it->name;
      if (!id || (_stricmp(id, "localized_ui_mp") && _stricmp(id, "iw4x_localized_ui_mp") &&
                  _stricmp(id, "ui_mp")))
      {
        ++it;
        continue;
      }
      if (!g_loadingInitialZones.get<bool>() && Game::DB_GetZoneIndex(id) > 0)
      {
        // Returning to the front end can request the same page set.
        // Preserve any unrelated zone releases on that request.
        if (!it->freeFlags)
        {
          it = data.erase(it);
          continue;
        }
        it->name = nullptr;
        it->allocFlags = 0;
      }
      else it->allocFlags = 1;
      ++it;
    }
  }
}
