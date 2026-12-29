  // The stock aircraft near plane would hide the road, posts and fences
  // in front of a small vehicle. Preserve all unrelated camera settings.
  static void FrameRemoteLens(const int local)
  {
    if (!OperatorCamera::linked(local)) return;
    auto& nearPlane = Game::CL_GetLocalClientGlobals(local)->refdef.view.zNear;
    if (nearPlane == 100.0f) nearPlane = 8.0f;
  }
