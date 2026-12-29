  // A local loop needs a fresh stamp on every rendered frame. The camera
  // cut can change the sound owner before a server stop reaches this client.
  // Never start a voice here. Renew only the replay layer dispatched for
  // the recorded burst, leaving release and eviction to the native mixer.
  namespace ReplayMotor
  {
    static void update(const int local, Game::snd_local_t& mix)
    {
      static_assert(offsetof(Game::snd_local_t, chaninfo) == 0x62d8);
      static_assert(offsetof(Game::snd_local_t, looptime) == 0x4da4);
      static_assert(sizeof(Game::snd_channel_info_t) == 0xa8);
      static int owner = -1;
      static int fired = -1;
      if (local != 0) return;
      const auto* cg = Game::cgArray;
      if (!cg || !cg->snap || !mix.Initialized2d || mix.max_2D_channels < 1 || mix.max_2D_channels > 8)
      {
        fired = -1;
        return;
      }
      const auto& state = cg->predictedPlayerState;
      if (state.deltaTime <= 0 || !(state.otherFlags & Game::POF_FOLLOW)
          || unsigned(state.killCamClientNum) >= 18 || unsigned(state.clientNum) >= 18)
      {
        fired = -1;
        return;
      }
      const auto* fs = *Game::fs_gameDirVar;
      const auto* game = fs ? fs->current.string : nullptr;
      const auto index = state.weapCommon.weapon;
      const auto* name = index && index < Game::BG_GetNumWeapons() ? Game::BG_GetWeaponName(index) : nullptr;
      if (!game || (_stricmp(game, "mods/mp_bots") && _stricmp(game, "mods\\mp_bots")) ||
          !name || std::strcmp(name, "m240_none_none_bwdeathmachine_mp"))
      {
        fired = -1;
        return;
      }
      if (owner != state.clientNum || fired > cg->time) fired = -1;
      owner = state.clientNum;
      if (state.weapState[0].weaponState == Game::WEAPON_FIRING) fired = cg->time;
      if (fired < 0 || cg->time - fired > 170) return;

      for (int i = 0; i < mix.max_2D_channels; ++i)
      {
        auto& lane = mix.chaninfo[i];
        if (lane.playbackId >= 0 && lane.entchannel == 17 && lane.sndEnt.handle == owner &&
            lane.alias0 && lane.alias0->aliasName && !std::strcmp(lane.alias0->aliasName, "bw_roll_replay"))
          lane.looptime = mix.looptime;
      }
    }
  }
