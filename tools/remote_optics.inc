  // A weapon view normally looks out of a full-size aircraft. IW4 sets a
  // near plane of 100 units there. With a lens on a wheeled chassis that
  // would remove the road, posts and fences directly ahead of the driver.
  // Limit the change to this view in the completed frame. Keep the saved
  // projection settings and stock vehicle, player and spectator cameras.
  static void FrameRemoteLens(const int local)
  {
    if (local != 0) return;
    auto* cg = Game::CL_GetLocalClientGlobals(local);
    if (!cg || !cg->snap || cg->refdef.view.zNear != 100.0f) return;
    const auto& player = cg->predictedPlayerState;
    const int socket = player.linkWeaponEnt;
    if (socket <= 0 || socket >= 2047 || !(player.linkFlags & 4)) return;

    const auto* variable = *Game::fs_gameDirVar;
    const auto* mod = variable ? variable->current.string : nullptr;
    if (!mod || (_stricmp(mod, "mods/mp_bots") && _stricmp(mod, "mods\\mp_bots"))) return;
    const auto* entity = Game::CG_GetEntity(local, socket);
    if (!entity || !entity->nextValid || entity->nextState.number != socket ||
        entity->nextState.eType != Game::ET_SCRIPTMOVER) return;
    const auto* object = Game::Com_GetClientDObj(socket, local);
    if (!object || object->numModels != 1 || !object->models) return;
    const auto* mount = object->models[0];
    if (!mount || !mount->name || std::strcmp(mount->name, "bw_operator_eye")) return;
    cg->refdef.view.zNear = 8.0f;
  }
