// A mod-wide particle_cloud_outdoor shader would also replace the program
// supplied by Firing Range. Load each small zone with its own map instead.
namespace ClassicMapEffects
{
  struct Patch
  {
    const char* mapPatch;
    const char* zone;
    const char* file;
  };

  constexpr Patch patches[] = {
    {"patch_mp_bloc", "bw_fx_bloc", "mods/mp_bots/bw_fx_bloc.ff"},
    {"patch_mp_firingrange", "bw_fx_firingrange", "mods/mp_bots/bw_fx_firingrange.ff"}
  };

  bool Active(const char* mod)
  {
    return mod && (!_stricmp(mod, "mods/mp_bots") || !_stricmp(mod, "mods\\mp_bots"));
  }

  std::optional<std::string> Location(std::string_view name, const char* mod)
  {
    if (!name.starts_with("bw_fx_") || !Active(mod)) return std::nullopt;
    if (name.ends_with(".ff")) name.remove_suffix(3);
    for (const auto& patch : patches)
    {
      if (name == patch.zone) return ZoneConvert::UserZoneSearchPath(patch.file);
    }
    return std::nullopt;
  }

  void Append(std::vector<Game::XZoneInfo>& zones)
  {
    if (!Game::fs_gameDirVar || !*Game::fs_gameDirVar ||
        !Active((*Game::fs_gameDirVar)->current.string)) return;

    for (const auto& patch : patches)
    {
      const auto target = std::ranges::find_if(zones, [&](const auto& info)
      {
        return info.name && info.allocFlags && !_stricmp(info.name, patch.mapPatch);
      });
      if (target == zones.end() || !Utils::IO::FileExists(patch.file)) continue;

      // Use the same x86 -> x64 converter as mod.ff. Never send a 32-bit
      // stream to the x64 loader, even if a stale converted copy exists.
      if (const auto error = ZoneConvert::UpdateUserZone(patch.file))
      {
        Logger::PrintError(Game::CON_CHANNEL_ERROR, "Cannot load {}: {}\n", patch.zone, *error);
        continue;
      }
      if (!ZoneConvert::UserZoneSearchPath(patch.file))
      {
        Logger::PrintError(Game::CON_CHANNEL_ERROR, "No converted zone for {}\n", patch.zone);
        continue;
      }
      // Keep the map's allocation group. IW4 frees it at map change.
      zones.push_back({patch.zone, target->allocFlags, 0});
    }
  }
}
