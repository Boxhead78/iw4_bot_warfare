// Standalone exercise of the real registration and lookup paths. No game files.
#include <cassert>
#include <cstring>
#include <map>
#include <mutex>
#include <string>
#include <string_view>

#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  struct Dvar { struct Value { const char* string; } current; };
  Dvar dir{{"mods/mp_bots"}};
  Dvar* fs = &dir;
  Dvar** fs_gameDirVar = &fs;

  enum XAssetType { ASSET_TYPE_IMAGE, ASSET_TYPE_MATERIAL };
  struct GfxImage { const char* name; };
  struct MaterialTextureDef
  {
    unsigned nameHash;
    struct Image { GfxImage* image; } u;
  };
  struct GfxStateBits { int state; };
  struct MaterialTechniqueSet { const char* name; };
  struct Material
  {
    struct Info { const char* name; int sortKey, textureAtlasColumnCount, textureAtlasRowCount; } info;
    int textureCount, constantCount, stateBitsCount;
    MaterialTextureDef* textureTable;
    void* constantTable;
    GfxStateBits* stateBitsTable;
    MaterialTechniqueSet* techniqueSet;
  };
  union XAssetHeader { Material* material; GfxImage* image; };
  struct XAssetEntry { int zoneIndex; struct Asset { XAssetHeader header; } asset; };
  XAssetEntry* active[2]{};
  unsigned R_HashString(const char* label) { return !std::strcmp(label, "colorMap") ? 123u : 0u; }
  int db_hashCritSect = 0;
  bool locked = false;
  void Sys_LockRead(int) { assert(!locked); locked = true; }
  void Sys_UnlockRead(int) { assert(locked); locked = false; }
  XAssetEntry* DB_FindXAssetEntry(XAssetType type, const char*)
  {
    assert(locked);
    return active[type];
  }
}

namespace FastFiles
{
  std::string zone = "mod";
  const std::string& Current() { return zone; }
}

namespace AssetHandler
{
  void (*load)(Game::XAssetType, Game::XAssetHeader, const std::string&, bool*) = nullptr;
  Game::XAssetHeader (*get)(Game::XAssetType, const std::string&) = nullptr;
  void OnLoad(decltype(load) handler) { load = handler; }
  void OnFind(Game::XAssetType type, decltype(get) handler)
  {
    assert(type == Game::ASSET_TYPE_MATERIAL);
    get = handler;
  }
}

#include "../weapon_art.inc"

int main()
{
  using namespace Game;
  WeaponArt::install();
  assert(AssetHandler::get && AssetHandler::load);
  const char* key = "bw_obit_osprey";
  GfxImage image{key}, replacement{key};
  MaterialTextureDef texture{123, {&image}};
  MaterialTechniqueSet technique{"2d"};
  GfxStateBits state{7};
  Material original{{key, 34, 1, 1}, 1, 0, 1, &texture, nullptr, &state, &technique};
  auto attempt = [&](Material m, const char* name, bool skip = false) {
    AssetHandler::load(ASSET_TYPE_MATERIAL, {&m}, name, &skip);
    return skip;
  };
  auto lookup = [&]() {
    const auto* result = AssetHandler::get(ASSET_TYPE_MATERIAL, key).material;
    assert(!locked);
    return result;
  };

  for (const auto* allowed : {"card_bw_m14", "hud_bw_xm25", "bw_key_dogs", "bw_badge_ims", key})
    assert(WeaponArt::artwork(allowed));
  for (const auto* other : {"hud_icon", "mc/bw_key_ims", "bw_obit_bad/mesh", "bw_key_x.dds"})
    assert(!WeaponArt::artwork(other));
  assert(!lookup());
  FastFiles::zone = "mp_paris";
  assert(!attempt(original, key));
  FastFiles::zone = "mod";
  dir.current.string = "mods/other";
  assert(!attempt(original, key));
  dir.current.string = "MODS\\mp_bots";
  assert(attempt(original, key, true) && WeaponArt::drawings.empty());
  assert(!attempt(original, "card_bw_other"));
  auto invalid = original;
  invalid.info.sortKey = 12;
  assert(!attempt(invalid, key));
  invalid = original;
  invalid.textureCount = 2;
  assert(!attempt(invalid, key));
  invalid = original;
  invalid.constantCount = 1;
  assert(!attempt(invalid, key));
  invalid = original;
  invalid.stateBitsCount = 2;
  assert(!attempt(invalid, key));
  invalid = original;
  invalid.info.textureAtlasColumnCount = 2;
  assert(!attempt(invalid, key));
  texture.nameHash = 0;
  assert(!attempt(original, key));
  texture.nameHash = 123;
  technique.name = "lit";
  assert(!attempt(original, key));
  technique.name = "2d";
  image.name = "different";
  assert(!attempt(original, key));
  image.name = key;
  assert(WeaponArt::drawings.empty());
  assert(attempt(original, key) && !lookup());
  XAssetEntry loaded{}, ordinary{};
  loaded.asset.header.image = &image;
  active[ASSET_TYPE_IMAGE] = &loaded;
  assert(!lookup());
  loaded.zoneIndex = 5;
  const auto* cached = lookup();
  assert(cached && cached != &original);
  assert(!std::strcmp(cached->info.name, key));
  assert(cached->textureTable != &texture && cached->textureTable->u.image == &image);
  assert(cached->stateBitsTable != &state && cached->stateBitsTable->state == 7);
  state.state = 9;
  texture.u.image = &replacement;
  assert(cached->stateBitsTable->state == 7 && cached->textureTable->u.image == &image);
  ordinary.zoneIndex = 12;
  active[ASSET_TYPE_MATERIAL] = &ordinary;
  assert(!lookup());
  ordinary.zoneIndex = 0;
  assert(lookup() == cached);
  loaded.asset.header.image = &replacement;
  assert(!lookup());
  assert(attempt(original, key) && lookup() == cached && WeaponArt::drawings.size() == 1);
  assert(cached->textureTable->u.image == &replacement && cached->stateBitsTable->state == 9);
  dir.current.string = "";
  assert(!lookup());
  dir.current.string = nullptr;
  assert(!lookup());
  fs = nullptr;
  assert(!lookup() && !attempt(original, key));
  return 0;
}
