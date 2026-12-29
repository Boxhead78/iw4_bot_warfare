  // A world reload is one spatial event. The view model has its own
  // notetracks, which IW4 advances with the owner's animation instead.
  namespace WorldReload
  {
    static Game::snd_alias_list_t* resolve(const char* clip, const char phase, const bool fast)
    {
      constexpr std::string_view prefix = "viewmodel_";
      if (!clip) return nullptr;
      std::string_view rest(clip);
      if (!rest.starts_with(prefix)) return nullptr;
      rest.remove_prefix(prefix.size());
      if (rest.empty() || rest.size() > 43) return nullptr;

      char name[52] = "bw_nr_";
      if (fast) name[3] = 'q';
      size_t length = 6;
      for (char c : rest)
      {
        if (c >= 'A' && c <= 'Z') c = static_cast<char>(c + 'a' - 'A');
        if ((c < 'a' || c > 'z') && (c < '0' || c > '9') && c != '_') return nullptr;
        name[length++] = c;
      }
      name[length++] = '_';
      name[length] = phase;
      const auto* entry = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_SOUND, name);
      auto* sound = entry ? entry->asset.header.sound : nullptr;
      if (!sound || sound->count != 1 || !sound->head || !sound->aliasName ||
          std::strcmp(sound->aliasName, name)) return nullptr;
      return sound;
    }

    // Consume a compiled variant inside this entity event only. Leave
    // playback, interruption, occlusion and attenuation to the engine.
    class Event final
    {
      struct Mapping
      {
        Game::snd_alias_list_t** slot;
        Game::snd_alias_list_t* previous;
      };
      Mapping active[4];
      unsigned count = 0;

      void select(Game::snd_alias_list_t*& field, const char* clip, const char phase, const bool fast)
      {
        if (!field || !field->aliasName || std::strncmp(field->aliasName, "bw_", 3)) return;
        if (auto* replacement = resolve(clip, phase, fast))
        {
          active[count++] = {&field, field};
          field = replacement;
        }
      }

    public:
      Event(const int local, const Game::centity_s* actor, const int event, const bool firstPerson)
      {
        // IW4 looks up the original alias again when cancelling a reload.
        // Match the exact sound that this actor started before the switch.
        const bool stop = event == Game::EV_STOP_WEAPON_SOUND || event == Game::EV_PUTAWAY_WEAPON ||
                          event == Game::EV_WEAPON_SWITCH_STARTED;
        if ((!stop && (event < Game::EV_RELOAD || event > Game::EV_RELOAD_END)) || firstPerson ||
            local != 0 || !actor || !actor->nextValid || !Game::cgClientInfo) return;
        const auto& state = actor->nextState;
        const auto who = state.number;
        if (state.eType != Game::ET_PLAYER || who < 0 || who >= static_cast<int>(Game::MAX_CLIENTS)
            || state.clientNum != who || !state.weapon || state.weapon >= Game::BG_GetNumWeapons()) return;
        const auto* cg = Game::CL_GetLocalClientGlobals(local);
        if (!cg || !cg->snap || who == cg->predictedPlayerState.clientNum) return;
        const auto& info = Game::cgClientInfo[who];
        // IW4 may clear the next player snapshot just before delivering
        // stop and putaway for the current one. The entity and its current
        // client identity still have to match. Never start a new sound here.
        if (!info.infoValid || info.clientNum != who || (!info.nextValid && !stop)) return;
        const auto* fs = *Game::fs_gameDirVar;
        const auto* mod = fs ? fs->current.string : nullptr;
        if (!mod || (_stricmp(mod, "mods/mp_bots") && _stricmp(mod, "mods\\mp_bots"))) return;

        const auto* weapon = Game::BG_GetWeaponCompleteDef(state.weapon);
        if (!weapon || !weapon->weapDef || !weapon->szXAnims) return;
        auto& def = *weapon->weapDef;
        const bool fast = (info.perks[0] & (1u << Game::PERK_FASTRELOAD)) != 0;
        if (fast)
        {
          const auto* multiplier = Game::Dvar_FindVar("perk_weapReloadMultiplier");
          if (!multiplier || multiplier->current.value != 0.5f) return;
        }
        const auto* anim = weapon->szXAnims;
        if (stop || event == Game::EV_RELOAD)
          select(def.reloadSound, anim[Game::WEAP_ANIM_RELOAD], 'r', fast);
        if (stop || event == Game::EV_RELOAD_FROM_EMPTY)
          select(def.reloadEmptySound, anim[Game::WEAP_ANIM_RELOAD_EMPTY], 'e', fast);
        if (stop || event == Game::EV_RELOAD_START)
          select(def.reloadStartSound, anim[Game::WEAP_ANIM_RELOAD_START], 's', fast);
        if (stop || event == Game::EV_RELOAD_END)
          select(def.reloadEndSound, anim[Game::WEAP_ANIM_RELOAD_END], 'f', fast);
      }

      ~Event()
      {
        while (count)
        {
          const auto& item = active[--count];
          *item.slot = item.previous;
        }
      }

      Event(const Event&) = delete;
      Event& operator=(const Event&) = delete;
    };
  }
