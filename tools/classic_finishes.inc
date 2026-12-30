  // The four mounted IW4x weapons have only one authored model. Reuse its
  // skeleton, LODs and animations for each paint slot. Give the painted
  // views their own material arrays, never edit the shared base XModel.
  namespace MountedFinishes
  {
    struct Finish
    {
      Game::XModel model{};
      std::array<Game::Material*, 256> surfaces{};
    };

    static bool coat(const Game::Material* material)
    {
      if (!material || !material->info.name) return false;
      const std::string_view name = material->info.name;
      if (!name.starts_with("mc/")) return false;
      for (const auto* detail : {"lens", "glass", "dot_sight", "reflex", "reticle", "acog",
                                 "eotech", "holo", "scope", "optic", "hands", "sleeve",
                                 "skin", "glove", "bullet", "brass", "rounds", "ammo", "shell",
                                 "decal", "alpha", "tracer", "muzzle", "ember", "fx_"})
      {
        if (name.find(detail) != std::string_view::npos) return false;
      }
      return true;
    }

    static void apply(const char* name, Game::WeaponCompleteDef* gun)
    {
      if (!name || !gun || !gun->weapDef || !WeaponArt::enabled()) return;
      const std::string_view key = name;
      if (!key.starts_with("ak47classic_") && !key.starts_with("ak74u_") &&
          !key.starts_with("dragunov_") && !key.starts_with("peacekeeper_")) return;

      constexpr std::array<const char*, 8> paints = {
        "mc/bw_paint_woodland", "mc/bw_paint_desert", "mc/bw_paint_arctic", "mc/bw_paint_digital",
        "mc/bw_paint_red_urban", "mc/bw_paint_red_tiger", "mc/bw_paint_blue_tiger", "mc/bw_paint_orange_fall"
      };
      std::array<Game::Material*, paints.size()> materials{};
      for (size_t i = 0; i < paints.size(); ++i)
      {
        const auto* ref = paints[i];
        auto* m = Game::DB_FindXAssetHeader(Game::ASSET_TYPE_MATERIAL, ref).material;
        if (m && m->info.name && !_stricmp(m->info.name, ref)) materials[i] = m;
      }

      // The database owns all GPU objects. Stable storage lasts through
      // weapon changes, dropped weapons, spectating and replay playback.
      static std::map<std::string, std::array<Finish, paints.size()>> models;
      static std::mutex guard;
      std::scoped_lock lock(guard);
      for (auto** slots : {gun->weapDef->gunXModel, gun->weapDef->worldModel})
      {
        if (!slots || !slots[0] || !slots[0]->name || !slots[0]->materialHandles) continue;
        const auto* source = slots[0];
        auto& variants = models[source->name];
        for (size_t i = 0; i < paints.size(); ++i)
        {
          if (!materials[i]) continue;
          auto& variant = variants[i];
          variant.model = *source;
          for (size_t j = 0; j < source->numsurfs; ++j)
          {
            auto* original = source->materialHandles[j];
            variant.surfaces[j] = coat(original) ? materials[i] : original;
          }
          variant.model.materialHandles = variant.surfaces.data();
          slots[i + 1] = &variant.model;
        }
      }
    }
  }
