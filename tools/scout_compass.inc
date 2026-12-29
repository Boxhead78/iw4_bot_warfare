namespace Components::ScoutReports
{
  static Game::CG_CompassDrawEnemies_t nativeEnemies{};

  static void draw(const int client, Game::CompassType type, const Game::rectDef_s* parent,
                   const Game::rectDef_s* rect, float* color)
  {
    nativeEnemies(client, type, parent, rect, color);
    if (client || !rect || !parent || !color || color[3] <= 0.f ||
        !Game::cgArray || !Game::cgsArray || !Game::scrPlaceView) return;
    if (type != Game::COMPASS_TYPE_PARTIAL && type != Game::COMPASS_TYPE_FULL) return;
    const auto* fs = *Game::fs_gameDirVar;
    if (!fs || !fs->current.string || (_stricmp(fs->current.string, "mods/mp_bots") &&
                                       _stricmp(fs->current.string, "mods\\mp_bots"))) return;
    const auto& cg = Game::cgArray[client];
    const auto& ps = cg.predictedPlayerState;
    if (!cg.snap || ps.clientNum != cg.clientNum || ps.pm_type != Game::PM_NORMAL ||
        ps.radarBlocked || (Game::cgsArray[client].hardcore && !ps.radarEnabled)) return;
    const auto* key = Game::Dvar_FindVar("bw_radar_contacts");
    if (!key) return;
    const auto* data = Game::Dvar_GetVariantString("bw_radar_contacts");
    if (!data || !*data || *data == '0') return;
    Sweep sweep{};
    if (!decode(data, sweep) || cg.time < sweep.time || cg.time - sweep.time > 5000) return;

    const bool full = type == Game::COMPASS_TYPE_FULL;
    const auto* rotation = Game::Dvar_FindVar("compassRotation");
    const auto* range = Game::Dvar_FindVar("compassMaxRange");
    if (!full && !range) return;
    Compass plane{ps.origin[0], ps.origin[1], ps.viewangles[1], rect->w, rect->h,
                  range ? range->current.value : 0.f};
    if (full || (rotation && !rotation->current.enabled))
      plane.degrees = static_cast<float>(sweep.north) * .01f;
    if (full)
    {
      if (!sweep.centered || !(cg.compassMapWorldSize[1] > 0.f)) return;
      plane.x = static_cast<float>(sweep.x);
      plane.y = static_cast<float>(sweep.y);
      plane.range = cg.compassMapWorldSize[0];
      const float ratio = plane.range / cg.compassMapWorldSize[1];
      if (!(ratio > 0.f)) return;
      plane.width = std::min(rect->w, rect->h * ratio);
      plane.height = plane.width / ratio;
    }

    // Same centered rotation and screen placement used by the engine's
    // drawing helpers. Use only a position and optional sampled heading.
    using DrawPic = void(*)(float, float, float, float, float, float, float, float, float,
                            const float*, Game::Material*);
    const auto drawPic = reinterpret_cast<DrawPic>(0x14001C050);
    Game::Material* icons[2]{};
    for (int i = 0; i < sweep.count; ++i)
    {
      const auto& sample = sweep.marks[i];
      const int arrow = sample.angle >= 0 ? 1 : 0;
      const float size = arrow ? 14.f : 11.f;
      Stamp mark{};
      if (!project(plane, sample, cg.time - sweep.time, size * .5f, mark)) continue;
      auto*& icon = icons[arrow];
      if (!icon)
      {
        const auto* item = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_MATERIAL,
            arrow ? "compassping_friendly_mp" : "compassping_enemy");
        if (!item || !item->asset.header.material) continue;
        icon = item->asset.header.material;
      }
      float x = rect->x + .5f * (rect->w - plane.width - size) + mark.x;
      float y = rect->y + .5f * (rect->h - plane.height - size) + mark.y;
      float w = size, h = size;
      Game::ScrPlace_ApplyRect(Game::scrPlaceView, &x, &y, &w, &h, rect->horzAlign, rect->vertAlign);
      const float tint[4]{1.f, .2f, .14f, color[3] * mark.alpha};
      drawPic(x, y, w, h, 0.f, 0.f, 1.f, 1.f, mark.angle, tint, icon);
    }
  }

  static void init()
  {
    nativeEnemies = Game::CG_CompassDrawEnemies;
    Game::CG_CompassDrawEnemies = draw;
  }
}
