  // Match the exact, live camera socket. Keep ordinary turrets, attached
  // weapons, stock aircraft and unrelated mods on the engine path.
  namespace OperatorCamera
  {
    static bool linked(const int local)
    {
      if (local != 0) return false;
      const auto* cg = Game::CL_GetLocalClientGlobals(local);
      if (!cg || !cg->snap) return false;
      const auto& player = cg->predictedPlayerState;
      const int socket = player.linkWeaponEnt;
      if (socket <= 0 || socket >= 2047 || !(player.linkFlags & 4)) return false;

      const auto* variable = *Game::fs_gameDirVar;
      const auto* mod = variable ? variable->current.string : nullptr;
      if (!mod || (_stricmp(mod, "mods/mp_bots") && _stricmp(mod, "mods\\mp_bots"))) return false;
      const auto* entity = Game::CG_GetEntity(local, socket);
      if (!entity || !entity->nextValid || entity->nextState.number != socket ||
          entity->nextState.eType != Game::ET_SCRIPTMOVER) return false;
      const auto* object = Game::Com_GetClientDObj(socket, local);
      if (!object || object->numModels != 1 || !object->models) return false;
      const auto* mount = object->models[0];
      return mount && mount->name && !std::strcmp(mount->name, "bw_operator_eye");
    }
  }
