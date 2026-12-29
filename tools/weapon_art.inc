  // IW4's sorted world surfaces use a 12-bit material index. Reserve that
  // table for the map and its models. These flat, one-image drawings only
  // travel through the two-dimensional menu, weapon and obituary paths.
  namespace WeaponArt
  {
    struct Drawing
    {
      Game::Material material{};
      Game::MaterialTextureDef texture{};
      Game::GfxStateBits state{};
    };

    // Cached raw weapons retain the address of their HUD material through
    // level changes. Keep each node stable and rebind its contents when the
    // mod is loaded again. The database continues to own the GPU resources.
    static std::map<std::string, Drawing> drawings;
    static std::mutex guard;

    static bool enabled()
    {
      const auto* fs = *Game::fs_gameDirVar;
      const auto* path = fs ? fs->current.string : nullptr;
      return path && (!_stricmp(path, "mods/mp_bots") || !_stricmp(path, "mods\\mp_bots"));
    }

    static bool artwork(const std::string_view name)
    {
      if (!(name.starts_with("card_bw_") || name.starts_with("hud_bw_") ||
            name.starts_with("bw_badge_") || name.starts_with("bw_key_") ||
            name.starts_with("bw_obit_"))) return false;

      return name.find_first_not_of("abcdefghijklmnopqrstuvwxyz_0123456789") == std::string_view::npos;
    }

    static bool flat(const Game::Material* m, const std::string_view name)
    {
      if (!m || !m->info.name || m->info.name != name || m->info.sortKey != 34 ||
          m->info.textureAtlasColumnCount != 1 || m->info.textureAtlasRowCount != 1 ||
          m->textureCount != 1 || m->constantCount || m->stateBitsCount != 1 ||
          !m->textureTable || !m->stateBitsTable || !m->techniqueSet ||
          !m->techniqueSet->name || std::strcmp(m->techniqueSet->name, "2d")) return false;

      const auto& texture = m->textureTable[0];
      if (texture.nameHash != Game::R_HashString("colorMap")) return false;
      const auto* image = texture.u.image;
      return image && image->name && name == image->name;
    }

    static void collect(Game::XAssetType type, Game::XAssetHeader header,
                        const std::string& name, bool* skip)
    {
      if (type != Game::ASSET_TYPE_MATERIAL || !skip || *skip || !artwork(name) ||
          !enabled() || FastFiles::Current() != "mod" || !flat(header.material, name)) return;

      std::scoped_lock lock(guard);
      const auto it = drawings.try_emplace(name).first;
      auto& card = it->second;
      card.material = *header.material;
      card.texture = header.material->textureTable[0];
      card.state = header.material->stateBitsTable[0];
      card.material.info.name = it->first.c_str();
      card.material.textureTable = &card.texture;
      card.material.constantTable = nullptr;
      card.material.stateBitsTable = &card.state;
      *skip = true;
    }

    static Game::XAssetHeader find(Game::XAssetType type, const std::string& name)
    {
      Game::XAssetHeader result{};
      if (type != Game::ASSET_TYPE_MATERIAL || !artwork(name) || !enabled()) return result;

      // A lookup while switching mods must not return a reference to a
      // previous image. Do not synthesize default assets on these probes.
      Game::Sys_LockRead(Game::db_hashCritSect);
      const auto* entry = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_IMAGE, name.c_str());
      const auto* ordinary = Game::DB_FindXAssetEntry(type, name.c_str());
      if (entry && entry->zoneIndex && (!ordinary || !ordinary->zoneIndex))
      {
        std::scoped_lock lock(guard);
        const auto it = drawings.find(name);
        if (it != drawings.end() && it->second.texture.u.image == entry->asset.header.image)
          result.material = &it->second.material;
      }
      Game::Sys_UnlockRead(Game::db_hashCritSect);
      return result;
    }

    static void install()
    {
      AssetHandler::OnLoad(collect);
      AssetHandler::OnFind(Game::ASSET_TYPE_MATERIAL, find);
    }
  }
