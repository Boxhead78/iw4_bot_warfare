  // Bind the action text on the local client. The server sees a reference,
  // never the user's key or language preferences.
  namespace OperatorPrompts
  {
    static void select()
    {
      const auto* fs = *Game::fs_gameDirVar;
      const auto* name = fs ? fs->current.string : nullptr;
      if (!name || (_stricmp(name, "mods/mp_bots") && _stricmp(name, "mods\\mp_bots"))) return;
      const auto* language = Game::Dvar_FindVar("loc_language");
      const auto* force = Game::Dvar_FindVar("loc_forceEnglish");
      const bool german = language && language->current.integer == 2 && !(force && force->current.enabled);
      struct Entry { const char* key; const char* english; const char* de; };
      static constexpr Entry text[] = {
        {"BW_PILOT_SPLIT", "[{+attack}] Split", "[{+attack}] Teilen"},
        {"BW_PILOT_DETONATE", "[{+attack}] Detonate", "[{+attack}] Sprengen"},
        {"BW_PILOT_MARK", "[{+attack}] Mark", "[{+attack}] Markieren"},
        {"BW_PILOT_FIRE", "[{+attack}] Fire", "[{+attack}] Feuer"},
        {"BW_PILOT_BOOST", "[{+toggleads_throw}] Boost", "[{+toggleads_throw}] Schub"},
        {"BW_PILOT_ROCKETS", "[{+toggleads_throw}] Rockets", "[{+toggleads_throw}] Raketen"},
        {"BW_PILOT_MOVE", "[{+forward}] [{+back}] Move", "[{+forward}] [{+back}] Bewegen"},
        {"BW_PILOT_EXIT", "[{+melee}] Exit", "[{+melee}] Verlassen"},
        {"BW_PILOT_RESERVE", "Missiles  ", "Raketen  "},
      };
      for (const auto& line : text)
      {
        const auto* label = german ? line.de : line.english;
        const auto* previous = Localization::Get(line.key);
        if (!previous || std::strcmp(previous, label)) Localization::Set(line.key, label);
      }
    }
  }
