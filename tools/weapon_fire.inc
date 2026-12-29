  // A raw definition can omit the compiled duration of its last shot.
  // With a zero duration the dry trigger can repeat at the firing interval
  // even though the hand is still in the last-shot animation. Keep the
  // existing interval between live rounds and restore only the missing hold.
  namespace ProfileFire
  {
    static bool validToken(const std::string_view value)
    {
      return !value.empty() && value.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789") == value.npos;
    }

    static std::string_view profile(std::string_view name)
    {
      std::string_view fields[4];
      for (auto& field : fields)
      {
        const auto end = name.find('_');
        if (end == name.npos) return {};
        field = name.substr(0, end);
        if (!validToken(field)) return {};
        name.remove_prefix(end + 1);
      }
      if (name != "mp" || fields[0] == "alt" || fields[0] == "gl"
          || !fields[3].starts_with("bw") || fields[3].size() == 2) return {};
      for (const auto blocked : {"akimbo", "gl", "shotgun", "m203", "masterkey", "alt", "dual"})
        if (fields[1] == blocked || fields[2] == blocked) return {};
      return fields[3].substr(2);
    }

    static bool ownAction(std::string_view label, const std::string_view id)
    {
      constexpr std::string_view prefix = "viewmodel_bw_h_";
      if (!label.starts_with(prefix)) return false;
      label.remove_prefix(prefix.size());
      if (!label.starts_with(id)) return false;
      label.remove_prefix(id.size());
      return label.size() > 1 && label.front() == '_' && label.find_first_not_of("0123456789", 1) == label.npos;
    }

    // Only use a complete, unambiguous hip and ADS pair. Different
    // last-shot timing, empty names or a shared fallback clip require
    // a weapon-specific review.
    static void repair(const char* name, Game::WeaponCompleteDef* gun)
    {
      if (!gun || !name || !gun->weapDef || !gun->szXAnims || !gun->szInternalName
          || gun->fireAnimLength != 0 || gun->iFireTime <= 0 || gun->altWeaponIndex
          || (gun->szAltWeaponName && *gun->szAltWeaponName)) return;

      const auto* fs = *Game::fs_gameDirVar;
      const auto* game = fs ? fs->current.string : nullptr;
      if (!game || (_stricmp(game, "mods/mp_bots") && _stricmp(game, "mods\\mp_bots"))) return;
      const auto id = profile(name);
      if (id.empty() || std::string_view(name) != gun->szInternalName) return;
      const auto& def = *gun->weapDef;
      if (def.inventoryType != Game::WEAPINVENTORY_PRIMARY || def.weapType != Game::WEAPTYPE_BULLET
          || def.offhandClass != Game::OFFHAND_CLASS_NONE || !def.noDualWield || def.bBoltAction
          || def.bSegmentedReload || def.altModeSameWeapon || def.iFireDelay
          || (def.fireType != Game::WEAPON_FIRETYPE_FULLAUTO && def.fireType != Game::WEAPON_FIRETYPE_SINGLESHOT)) return;

      int frames = 0;
      float rate = 0;
      for (const auto index : {Game::WEAP_ANIM_FIRE, Game::WEAP_ANIM_LASTSHOT,
                               Game::WEAP_ANIM_ADS_FIRE, Game::WEAP_ANIM_ADS_LASTSHOT})
      {
        const char* const label = gun->szXAnims[index];
        if (!label || !ownAction(label, id)) return;
        const auto* entry = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_XANIMPARTS, label);
        const auto* clip = entry ? entry->asset.header.parts : nullptr;
        if (!clip || !clip->name || clip->isDefault || clip->flags || !clip->numframes
            || std::string_view(label) != clip->name || !(clip->framerate >= 1 && clip->framerate <= 240)) return;
        if (frames && (frames != clip->numframes || rate != clip->framerate)) return;
        frames = clip->numframes;
        rate = clip->framerate;
      }

      const double duration = 1000.0 * frames / rate;
      if (duration >= 501.0) return;
      const int millis = static_cast<int>(duration);
      if (millis > gun->iFireTime) gun->fireAnimLength = millis;
    }
  }
