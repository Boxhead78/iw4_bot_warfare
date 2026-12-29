// Standalone checks for the exact port fingerprints, including nearby objects
// that share a material or model with an affected surface. No game files.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstring>
#include <vector>

#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

struct D3DSURFACE_DESC { int Format; unsigned Width, Height, Usage; };
struct D3DLOCKED_RECT { int Pitch; void* pBits; };
constexpr int D3DFMT_L8 = 50;
constexpr unsigned D3DUSAGE_DYNAMIC = 512;
static bool FAILED(int result) { return result < 0; }

namespace Game
{
    struct Technique { const char* name; };
    struct Material { struct { const char* name; } info; Technique* techniqueSet; };
    struct Model { const char* name; int numsurfs; Material** materialHandles; };
    struct Instance
    {
        Model* model;
        struct { float origin[3]; float scale; } placement;
        int primaryLightIndex, reflectionProbeIndex;
    };
    struct Surface
    {
        Material* material;
        struct { struct { int reflectionProbeIndex, lightmapIndex, primaryLightIndex, flags; } fields; } laf;
    };
    struct Probe { float origin[3]; };
    struct Texture
    {
        D3DSURFACE_DESC desc;
        std::vector<unsigned char> data;
        int locks = 0;
        int unlocks = 0;
        int GetLevelDesc(unsigned, D3DSURFACE_DESC* out) { *out = desc; return 0; }
        int LockRect(unsigned, D3DLOCKED_RECT* out, void*, int)
        {
            ++locks;
            *out = {1032, data.data()};
            return 0;
        }
        void UnlockRect(unsigned) { ++unlocks; }
    };
    struct Image { bool delayLoadPixels; int mapType; struct { Texture* map; } texture; };
    struct Lightmap { Image* primary; };
    struct GfxWorld
    {
        const char* name;
        unsigned surfaceCount;
        struct { unsigned staticSurfaceCount, smodelCount; Surface* surfaces; Instance* smodelDrawInsts; } dpvs;
        struct
        {
            unsigned vertexCount, indexCount, reflectionProbeCount;
            Probe* reflectionProbeOrigins;
            int** reflectionProbes;
            unsigned lightmapCount;
            Lightmap* lightmaps;
        } draw;
    };
    struct Dvar { struct { const char* string; } current; };
    struct Cgs { const char* mapname; };
    static Cgs current{};
    static Cgs* cgsArray = &current;
    static Dvar dir{{"mods/mp_bots"}};
    static Dvar* fs = &dir;
    static Dvar** fs_gameDirVar = &fs;
    enum class XAssetType { ASSET_TYPE_GFXWORLD };
    struct Entry { struct { struct { GfxWorld* gfxWorld; } header; } asset; };
    static Entry asset{};
    static Entry* DB_FindXAssetEntry(XAssetType, const char*) { return &asset; }
    static bool CL_IsCgameInitialized() { return current.mapname != nullptr; }
}

namespace Components::Scheduler
{
    enum class Pipeline { MAIN };
    static void (*tick)();
    static void Loop(void (*fn)(), Pipeline) { tick = fn; }
    static void Once(void (*fn)(), Pipeline) { fn(); }
}
namespace Components::Renderer
{
    static void (*recover)();
    static void OnDeviceRecoveryEnd(void (*fn)()) { recover = fn; }
}

#include "../port_lighting.inc"

static void carrier()
{
    using namespace Game;
    using namespace Components;
    Technique glint{"mc_l_sm_r0c0"}, sea{"wc_water"}, metal{"wc_l_sm_r0c0"};
    Material fuselage{{"mc/bo2_mtl_veh_t6_air_fa38_body_alt"}, &glint};
    Material ocean{{"wc/armada_water"}, &sea}, rail{{"wc/bo2carrier_t0108"}, &metal};
    Material* panel = &fuselage;
    Model jet{"bo2_mlv_veh_t6_air_fa38_no_cockpit_alt", 16, &panel};
    std::vector<Instance> instances(1048);
    std::vector<Surface> surfaces(1464);
    Probe probes[15]{};
    probes[7] = {{-5580, -1250, 354}};
    int exterior = 1;
    int* references[15]{};
    references[7] = &exterior;
    surfaces[1456] = {&ocean, {{5, 31, 1, 0}}};
    surfaces[788] = {&rail, {{8, 0, 1, 1}}};
    GfxWorld world{"maps/mp/mp_bo2carrier.d3dbsp", 1464, {1464, 1048, surfaces.data(), instances.data()},
                   {51776, 102906, 15, probes, references, 0, nullptr}};
    instances[1035] = {&jet, {{-1127, -1220, 139}, 1}, 1, 3};
    instances[1036] = {&jet, {{-1561, -1185, 139}, 1}, 1, 3};
    instances[1037] = {&jet, {{-2035, -1123, 139}, 1}, 1, 3};
    instances[1038] = {&jet, {{-5112, -721, 139}, 1}, 1, 7};
    instances[1039] = {&jet, {{-5489, -714, 139}, 1}, 1, 7};
    instances[1034] = instances[1035];
    instances[1040] = instances[1039];
    const auto unchanged = [&] {
        for (int i = 1034; i <= 1040; ++i) assert(instances[i].primaryLightIndex == 1);
    };
    auto& last = instances[1039];
    last.model = nullptr;
    PortLighting::parkedJets(world);
    unchanged();
    last.model = &jet;
    jet.materialHandles = nullptr;
    PortLighting::parkedJets(world);
    unchanged();
    jet.materialHandles = &panel;
    last.placement.origin[2] = 50;
    PortLighting::parkedJets(world);
    unchanged();
    last.placement.origin[2] = 139;
    world.dpvs.smodelCount = 1040;
    PortLighting::parkedJets(world);
    unchanged();
    world.dpvs.smodelCount = 1048;
    asset.asset.header.gfxWorld = &world;
    current.mapname = world.name;
    dir.current.string = "mods/other";
    Scheduler::tick();
    unchanged();
    dir.current.string = "mods/mp_bots";
    probes[7].origin[2] = 201;
    Scheduler::tick();
    unchanged();
    assert(surfaces[1456].laf.fields.reflectionProbeIndex == 5);
    probes[7].origin[2] = 354;
    Renderer::recover();
    Scheduler::tick();
    Renderer::recover();
    Scheduler::tick();
    assert(surfaces[1456].laf.fields.reflectionProbeIndex == 7);
    assert(surfaces[788].laf.fields.primaryLightIndex == 0);
    for (int i = 1034; i <= 1040; ++i)
    {
        const auto& item = instances[i];
        assert(item.primaryLightIndex == (i == 1034 || i == 1040 ? 1 : 0));
        assert(item.reflectionProbeIndex == (i < 1038 ? 3 : 7));
        assert(item.model == &jet && *item.model->materialHandles == &fuselage);
    }
    asset.asset.header.gfxWorld = nullptr;
    current.mapname = nullptr;
    Scheduler::tick();
}

static void creek()
{
    using namespace Game;
    using namespace Components;
    Material cliff{{"wc/ch_cliff02"}, nullptr};
    std::vector<Surface> surfaces(6580);
    surfaces[3809].material = &cliff;
    Texture first{{D3DFMT_L8, 1024, 2048, D3DUSAGE_DYNAMIC}, std::vector<unsigned char>(1032 * 2048, 0)};
    first.data[10] = 143;
    Texture other{{D3DFMT_L8, 1024, 1024, 0}, {}};
    Image a{false, 3, {&first}}, b{false, 3, {&other}};
    Lightmap lights[2]{{&a}, {&b}};
    GfxWorld world{"maps/mp/mp_creek.d3dbsp", 6580, {6580, 0, surfaces.data(), nullptr},
                   {230199, 553554, 0, nullptr, nullptr, 2, lights}};
    asset.asset.header.gfxWorld = &world;
    current.mapname = world.name;
    Scheduler::tick();
    Scheduler::tick();
    assert(first.locks == 1 && first.unlocks == 1 && !other.locks);
    assert(first.data[0] == 1 && first.data[10] == 143 && first.data[1024] == 0);
    assert(first.data[1032 * 2047 + 1023] == 1 && first.data.back() == 0);
    asset.asset.header.gfxWorld = nullptr;
    current.mapname = nullptr;
    Scheduler::tick();
}

int main()
{
    Components::PortLighting::init();
    carrier();
    creek();
}
