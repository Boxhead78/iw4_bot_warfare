  // A held weapon follows the soldier's torso. First-person fire tracks
  // restart on each shot. Keep the barrel motor independent of both.
  namespace Presentation
  {
    struct Joint
    {
      // Each player has independent joint transforms. Mesh,
      // inverse bind, material and collision data stay with the asset.
      Game::XModel shadow{};
      short rotations[20][4]{};
      float position[20][3]{};
      float seat[3]{};
      int shaft = -1;
      int carrier = -1;

      bool attach(Game::XModel*& part, const bool belt)
      {
        if (part == &shadow) return shaft >= 0;
        if (part->numRootBones != 1 || part->numBones != (belt ? 20 : 6)
          || !part->boneNames || !part->quats || !part->trans || !part->parentList) return false;
        int idx = -1, packet = -1;
        for (int j = 1; j < part->numBones; ++j)
        {
          const auto* tag = Game::SL_ConvertToString(static_cast<Game::scr_string_t>(part->boneNames[j]));
          if (tag && !std::strcmp(tag, belt ? "tag_barrel_rotate" : "j_front_end_reload")) idx = j - 1;
          if (!belt && tag && !std::strcmp(tag, "j_grenade_round")) packet = j - 1;
        }
        if (idx < 0 || part->parentList[idx] != idx + 1) return false;
        const auto* base = &part->quats[4 * idx];
        if (base[0] || base[1] || base[2] || base[3] != 32767) return false;
        if (!belt)
        {
          if (packet < 0 || part->parentList[packet] != packet + 1) return false;
          const auto* load = &part->quats[4 * packet];
          if (load[0] || load[1] || load[2] || load[3] != 32767) return false;
        }
        carrier = packet;
        shaft = idx;
        shadow = *part;
        std::memcpy(rotations, part->quats, (part->numBones - 1) * sizeof(rotations[0]));
        shadow.quats = rotations[0];
        if (carrier >= 0)
        {
          std::memcpy(position, part->trans, (part->numBones - 1) * sizeof(position[0]));
          std::memcpy(seat, position[carrier], sizeof(seat));
          shadow.trans = position[0];
        }
        part = &shadow;
        return true;
      }

      void rotate(const int axis, const float halfAngle)
      {
        rotations[shaft][axis] = static_cast<short>(std::lround(32767.f * std::sin(halfAngle)));
        rotations[shaft][3] = static_cast<short>(std::lround(32767.f * std::cos(halfAngle)));
      }

      void swing(const float halfAngle, const int elapsed)
      {
        rotate(1, halfAngle);
        if (carrier < 0) return;

        // The carried prop is a seated six-round loader. While the
        // breech is open the support hand travels down to the belt
        // and back. Keep the loader coaxial until it clears the bores.
        struct Sample { int time; float draw, x, y, z, tilt; };
        static constexpr Sample track[] = {
          {0, 0, 0, 0, 0, 0},
          {235, 0, 0, 0, 0, 0},
          {314, 3.48f, 0, 0, 0, 0},
          {363, 3.53f, -1.32f, 1.99f, -.06f, .036f},
          {412, 3.61f, -3.69f, 3.85f, -.82f, .076f},
          {468, 3.61f, -5.59f, 5.12f, -1.72f, .108f},
          {575, 3.75f, -8.67f, 6.63f, -2.57f, .174f},
          {685, 3.75f, -9.15f, 6.91f, -2.67f, .169f},
          {819, 3.75f, -6.89f, 7.29f, -3.45f, .154f},
          {957, 3.75f, -5.89f, 6.41f, -4.25f, .106f},
          {1030, 3.75f, -4.81f, 5.87f, -4.06f, .093f},
          {1114, 3.57f, -.61f, 3.86f, -3.88f, .062f},
          {1178, 3.49f, .69f, 1.22f, -1.84f, .029f},
          {1227, 3.45f, .47f, .53f, -.44f, .012f},
          {1274, 3.22f, 0, 0, 0, 0},
          {1410, .24f, 0, 0, 0, 0},
          {1497, 0, 0, 0, 0, 0}
        };
        auto pose = track[0];
        if (elapsed > 0 && elapsed < track[std::size(track) - 1].time)
        {
          for (std::size_t n = 1; n < std::size(track); ++n)
          {
            const auto& a = track[n - 1];
            const auto& b = track[n];
            if (elapsed > b.time) continue;
            const float t = static_cast<float>(elapsed - a.time) / static_cast<float>(b.time - a.time);
            const auto mix = [t](float u, float v) { return u + t * (v - u); };
            pose = {elapsed, mix(a.draw, b.draw), mix(a.x, b.x), mix(a.y, b.y), mix(a.z, b.z), mix(a.tilt, b.tilt)};
            break;
          }
        }
        const auto* pivot = &position[shaft][0];
        const float dx = seat[0] - pivot[0] - pose.draw;
        const float dz = seat[2] - pivot[2];
        const float c = std::cos(2.f * halfAngle), s = std::sin(2.f * halfAngle);
        position[carrier][0] = pivot[0] + c * dx + s * dz + pose.x;
        position[carrier][1] = seat[1] + pose.y;
        position[carrier][2] = pivot[2] - s * dx + c * dz + pose.z;
        rotations[carrier][1] = static_cast<short>(std::lround(32767.f * std::sin(halfAngle + pose.tilt)));
        rotations[carrier][3] = static_cast<short>(std::lround(32767.f * std::cos(halfAngle + pose.tilt)));
      }
    };

    struct Action
    {
      Joint barrel, drum;
      float offset = 0.f;
      int stamp = -1;
      int start = -1;
      int stop = -1;
      int sequence = -1;
      int weapon = -1;

      void rest()
      {
        if (weapon == -1) return;
        if (barrel.shaft >= 0) barrel.rotate(0, 0.f);
        if (drum.shaft >= 0) drum.swing(0.f, 0);
        weapon = -1;
        start = stop = -1;
        offset = 0.f;
      }

      // Measure phase in milliseconds at the rated speed (six shots per
      // turn). A release finishes on a 60-degree detent. Keep that sector
      // at rest and on the next press, including a press during rundown.
      float phase(const int now) const
      {
        if (start < 0 || stop < start || now < start) return 0.f;
        const float coast = static_cast<float>(std::clamp(now - stop - 40, 0, 140));
        if (coast == 0.f) return offset + static_cast<float>(now - start);
        const float length = offset + static_cast<float>(stop - start + 40);
        const float target = std::round((length + 70.f) / 52.f) * 52.f;
        const float t = coast / 140.f;
        return length + t * (1.f - t) * (1.f - t) * 140.f + t * t * (3.f - 2.f * t) * (target - length);
      }

      void spin(const int now)
      {
        // A slow frame while firing is still part of the same burst.
        if (stop < 0 || stop != stamp)
        {
          offset = std::fmod(phase(now), 312.f);
          start = now;
        }
        stop = now;
      }

      void sample(const Game::entityState_s& state, int now, bool belt)
      {
        if (stamp < 0 || stamp > now || now - stamp > 500 || state.weapon != weapon)
        {
          rest();
          sequence = state.eventSequence;
          weapon = state.weapon;
        }
        // Only consume new events in the four-element replicated ring.
        const int events = state.eventSequence;
        if (events != sequence)
        {
          const auto count = std::min(4u, (static_cast<unsigned>(events) - static_cast<unsigned>(sequence)) & 255u);
          for (auto k = count; k > 0; --k)
          {
            const auto code = state.events[(static_cast<unsigned>(events) - k) & 3u] & 255;

            if (!belt && (code == Game::EV_RELOAD || code == Game::EV_RELOAD_FROM_EMPTY || code == Game::EV_RELOAD_START))
              start = now;
            if (!belt && (code == Game::EV_PUTAWAY_WEAPON || code == Game::EV_WEAPON_SWITCH_STARTED
                || code == Game::EV_FIRE_WEAPON || code == Game::EV_FIRE_WEAPON_LASTSHOT)) start = -1;
          }
          sequence = events;
        }
        if (belt && (state.lerp.eFlags & Game::EF_FIRING)) spin(now);
        stamp = now;
      }

      float angle(const int now, const bool belt) const
      {
        if (start < 0 || start > now) return 0.f;
        if (belt) return std::fmod(phase(now), 312.f) * (3.14159265f / 312.f);
        const int since = now - start;

        // Open the breech, hold while the loader is exchanged and close
        // before the weapon returns to aim. The server still owns ammo.
        const float fraction = static_cast<float>(since) / 2400.f;
        const float ramp = std::clamp(std::min((fraction - .053f) / .062f, (.897f - fraction) / .058f), 0.f, 1.f);
        return ramp * ramp * (3.f - 2.f * ramp) * -.391f;
      }
    };

    static void viewBarrel(const int local)
    {
      static Action current;
      static int owner = -1;
      const auto* cg = Game::CL_GetLocalClientGlobals(local);
      const auto& ps = cg->predictedPlayerState;
      const auto index = ps.weapCommon.weapon;
      const auto* spec = index && index < Game::BG_GetNumWeapons()
        ? Game::BG_GetWeaponCompleteDef(index) : nullptr;
      if (!spec || !spec->szInternalName || std::strcmp(spec->szInternalName, "m240_none_none_bwdeathmachine_mp"))
      {
        current.rest();
        return;
      }
      const auto now = cg->time;
      if (current.weapon != static_cast<int>(index) || owner != ps.clientNum
          || current.stamp > now || now - current.stamp > 500)
      {
        current.rest();
        owner = ps.clientNum;
        current.weapon = static_cast<int>(index);
      }
      if (ps.weapState[0].weaponState == Game::WEAPON_FIRING) current.spin(now);
      current.stamp = now;
      auto* obj = Game::Com_GetClientDObj(Game::CG_WeaponDObjHandle(0), local);
      if (!obj || obj->locked || !obj->models || obj->numModels < 1 || obj->numModels > 32) return;
      for (int j = 0; j < obj->numModels; ++j)
      {
        auto& model = obj->models[j];
        if (!model || !model->name || std::strcmp(model->name, "viewmodel_bw_rotary")) continue;
        if (current.barrel.attach(model, true))
          current.barrel.rotate(0, current.angle(now, true));
        break;
      }
    }

    static void update(const int local)
    {
      if (local != 0) return;
      const auto* cg = Game::CL_GetLocalClientGlobals(local);
      if (!cg || !cg->snap) return;
      const auto* variable = *Game::fs_gameDirVar;
      const auto* mod = variable ? variable->current.string : nullptr;
      if (!mod || (_stricmp(mod, "mods/mp_bots") && _stricmp(mod, "mods\\mp_bots"))) return;
      viewBarrel(local);
      static Action units[Game::MAX_CLIENTS];
      const auto count = Game::BG_GetNumWeapons();
      for (int i = 0; i < static_cast<int>(Game::MAX_CLIENTS); ++i)
      {
        auto& current = units[i];
        auto* entity = Game::CG_GetEntity(local, i);
        const auto& state = entity->nextState;
        const bool held = entity->nextValid && state.number == i && state.eType == Game::ET_PLAYER &&
          state.weapon && state.weapon < count;
        const auto* spec = held ? Game::BG_GetWeaponCompleteDef(state.weapon) : nullptr;
        const auto* name = spec ? spec->szInternalName : nullptr;
        const bool belt = name && !std::strcmp(name, "m240_none_none_bwdeathmachine_mp");
        if (!belt && (!name || std::strcmp(name, "m79_none_none_bwwarmachine_mp")))
        {
          current.rest();
          continue;
        }
        current.sample(state, cg->time, belt);
        auto* obj = Game::Com_GetClientDObj(i, local);
        if (!obj || obj->locked || !obj->models || obj->numModels < 1 || obj->numModels > 32) continue;
        auto& axis = belt ? current.barrel : current.drum;
        for (int j = 0; j < obj->numModels; ++j)
        {
          auto& model = obj->models[j];
          if (!model || !model->name ||
              std::strcmp(model->name, belt ? "weapon_bw_rotary" : "weapon_bw_cylinder")) continue;
          if (axis.attach(model, belt))
          {
            const float theta = current.angle(cg->time, belt);
            if (belt) axis.rotate(0, theta);
            else axis.swing(theta, current.start < 0 ? 0 : cg->time - current.start);
          }
          break;
        }
      }
    }
  }
