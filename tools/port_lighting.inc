namespace Components::PortLighting
{
    // On the parked FA-38s the direct sun pass clips the fuselage and
    // wing markings to solid white. Retain the indirect light.
    // Only alter these five draw instances. The material and the wreckage
    // on deck are shared with other objects and must keep their settings.
    static void parkedJets(Game::GfxWorld& world)
    {
        if (world.dpvs.smodelCount != 1048u || !world.dpvs.smodelDrawInsts) return;
        static constexpr float spots[][2] = {
            {-1127.2f, -1219.8f}, {-1561.2f, -1184.8f}, {-2035.2f, -1122.8f},
            {-5112.0f, -721.0f}, {-5489.2f, -713.8f}
        };
        auto* slots = world.dpvs.smodelDrawInsts + 1035;
        for (size_t i = 0; i < std::size(spots); ++i)
        {
            const auto& item = slots[i];
            const auto* model = item.model;
            const auto* origin = item.placement.origin;
            if (!model || !model->name || std::strcmp(model->name, "bo2_mlv_veh_t6_air_fa38_no_cockpit_alt") ||
                model->numsurfs != 16 || !model->materialHandles || item.placement.scale != 1.f ||
                std::abs(origin[0] - spots[i][0]) > 1.f || std::abs(origin[1] - spots[i][1]) > 1.f ||
                std::abs(origin[2] - 139.f) > 1.f || item.primaryLightIndex != 1 ||
                item.reflectionProbeIndex != (i < 3 ? 3 : 7)) return;
            const auto* body = model->materialHandles[0];
            if (!body || !body->info.name || std::strcmp(body->info.name, "mc/bo2_mtl_veh_t6_air_fa38_body_alt") ||
                !body->techniqueSet || !body->techniqueSet->name ||
                std::strcmp(body->techniqueSet->name, "mc_l_sm_r0c0")) return;
        }
        for (size_t i = 0; i < std::size(spots); ++i)
            slots[i].primaryLightIndex = 0;
    }

    // Match the shipped geometry and material before changing a draw surface.
    // Probe 5 reflects the island's dark interior across the sea.
    // Use the existing outside-deck capture without changing any mesh
    // or sharing the selection with the models on deck.
    static void carrier(Game::GfxWorld& world)
    {
        if (world.surfaceCount != 1464u || world.dpvs.staticSurfaceCount != 1464u ||
            !world.dpvs.surfaces || world.draw.vertexCount != 51776u || world.draw.indexCount != 102906u ||
            world.draw.reflectionProbeCount != 15u ||
            !world.draw.reflectionProbeOrigins || !world.draw.reflectionProbes || !world.draw.reflectionProbes[7])
            return;
        auto& water = world.dpvs.surfaces[1456];
        const auto* probe = world.draw.reflectionProbeOrigins[7].origin;
        if (!water.material || !water.material->info.name ||
            std::strcmp(water.material->info.name, "wc/armada_water") ||
            !water.material->techniqueSet || !water.material->techniqueSet->name ||
            std::strcmp(water.material->techniqueSet->name, "wc_water") ||
            water.laf.fields.reflectionProbeIndex != 5 || water.laf.fields.lightmapIndex != 31 ||
            std::abs(probe[0] + 5580.f) > 1.f || std::abs(probe[1] + 1250.f) > 1.f ||
            std::abs(probe[2] - 354.f) > 1.f)
            return;
        water.laf.fields.reflectionProbeIndex = 7;
        parkedJets(world);

        // The direct sun pass clips the metal ledge below the rack to
        // white. Retain the authored texture and baked lighting there.
        auto& rail = world.dpvs.surfaces[788];
        if (rail.material && rail.material->info.name &&
            !std::strcmp(rail.material->info.name, "wc/bo2carrier_t0108") &&
            rail.material->techniqueSet && rail.material->techniqueSet->name &&
            !std::strcmp(rail.material->techniqueSet->name, "wc_l_sm_r0c0") &&
            rail.laf.fields.primaryLightIndex == 1 && rail.laf.fields.reflectionProbeIndex == 8 &&
            rail.laf.fields.lightmapIndex == 0 && rail.laf.fields.flags == 1)
            rail.laf.fields.primaryLightIndex = 0;
    }

    // In this IW3 port a zero luminance texel cuts out the whole sun
    // contribution. A single step above zero keeps the shadow test in
    // the shader. Preserve every nonzero sample and all color data.
    static void creek(Game::GfxWorld& world)
    {
        if (world.surfaceCount != 6580u || world.dpvs.staticSurfaceCount != 6580u ||
            world.draw.vertexCount != 230199u || world.draw.indexCount != 553554u ||
            world.draw.lightmapCount != 2u || !world.draw.lightmaps || !world.dpvs.surfaces)
            return;
        const auto* cliff = world.dpvs.surfaces[3809].material;
        if (!cliff || !cliff->info.name || std::strcmp(cliff->info.name, "wc/ch_cliff02")) return;
        for (int i = 0; i < 2; ++i)
        {
            const auto* image = world.draw.lightmaps[i].primary;
            auto* map = image && !image->delayLoadPixels && image->mapType == 3 ? image->texture.map : nullptr;
            D3DSURFACE_DESC info{};
            D3DLOCKED_RECT rect{};
            if (!map || FAILED(map->GetLevelDesc(0, &info)) || info.Format != D3DFMT_L8 ||
                info.Width != 1024u || info.Height != (i == 0 ? 2048u : 1024u) ||
                !(info.Usage & D3DUSAGE_DYNAMIC) || FAILED(map->LockRect(0, &rect, nullptr, 0))) continue;
            auto* pixels = static_cast<unsigned char*>(rect.pBits);
            if (pixels && rect.Pitch >= 1024)
            {
                for (int y = 0; y < static_cast<int>(info.Height); ++y)
                {
                    auto* row = pixels + y * rect.Pitch;
                    std::replace(row, row + 1024, static_cast<unsigned char>(0), static_cast<unsigned char>(1));
                }
            }
            map->UnlockRect(0);
        }
    }

    static int loaded = 0;
    static void frame()
    {
        if (!Game::CL_IsCgameInitialized() || !Game::cgsArray)
        {
            loaded = 0;
            return;
        }

        const auto* name = Game::cgsArray[0].mapname;
        const int area = !_stricmp(name, "maps/mp/mp_bo2carrier.d3dbsp") ? 1 :
                         !_stricmp(name, "maps/mp/mp_creek.d3dbsp") ? 2 : 0;
        if (!area || loaded == area)
        {
            loaded = area;
            return;
        }
        const auto* fs = *Game::fs_gameDirVar;
        if (!fs || !fs->current.string || (_stricmp(fs->current.string, "mods/mp_bots") &&
                                           _stricmp(fs->current.string, "mods\\mp_bots"))) return;

        const auto* entry = Game::DB_FindXAssetEntry(Game::XAssetType::ASSET_TYPE_GFXWORLD, name);
        auto* world = entry ? entry->asset.header.gfxWorld : nullptr;
        if (!world || !world->name || _stricmp(world->name, name)) return;
        loaded = area;
        if (area == 1) carrier(*world);
        else creek(*world);
    }

    static void init()
    {
        Scheduler::Loop(frame, Scheduler::Pipeline::MAIN);
        Renderer::OnDeviceRecoveryEnd([]()
        {
            Scheduler::Once([]() { loaded = 0; }, Scheduler::Pipeline::MAIN);
        });
    }
}
