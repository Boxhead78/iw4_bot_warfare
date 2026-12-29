// Standalone regression test. The asset database is an in-memory fixture.
#include <cassert>
#include <cstring>
#include <initializer_list>
#include <limits>
#include <string_view>
#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  enum Slot { WEAP_ANIM_FIRE = 3, WEAP_ANIM_LASTSHOT = 5, WEAP_ANIM_ADS_FIRE = 32, WEAP_ANIM_ADS_LASTSHOT = 33 };
  enum Mode { WEAPON_FIRETYPE_FULLAUTO, WEAPON_FIRETYPE_SINGLESHOT, BURST };
  constexpr int ASSET_TYPE_XANIMPARTS = 2;
  constexpr int WEAPINVENTORY_PRIMARY = 0;
  constexpr int WEAPTYPE_BULLET = 0;
  constexpr int OFFHAND_CLASS_NONE = 0;
  struct Variable { struct Value { const char* string; } current; };
  static Variable fs{{"mods/mp_bots"}};
  static Variable* entry = &fs;
  static Variable** fs_gameDirVar = &entry;
  struct Definition
  {
    int inventoryType{}, weapType{}, offhandClass{};
    bool noDualWield = true, bBoltAction{}, bSegmentedReload{}, altModeSameWeapon{};
    int iFireDelay{};
    Mode fireType = WEAPON_FIRETYPE_FULLAUTO;
  };
  struct WeaponCompleteDef
  {
    Definition* weapDef;
    const char** szXAnims;
    const char* szInternalName;
    int fireAnimLength = 0;
    int iFireTime = 67;
    unsigned altWeaponIndex = 0;
    const char* szAltWeaponName = "";
  };
  struct Parts
  {
    const char* name;
    int numframes = 6;
    float framerate = 30;
    int flags = 0;
    bool isDefault = false;
  };
  struct Entry { struct Asset { struct Header { Parts* parts; } header; } asset; };
  static Parts clips[] = {
    {"viewmodel_bw_h_foo2_00"}, {"viewmodel_bw_h_foo2_01"},
    {"viewmodel_bw_h_foo2_11"}, {"viewmodel_bw_h_foo2_12"}
  };
  static Entry lookup;
  static bool wrongName = false;
  static unsigned reads = 0;

  static Entry* DB_FindXAssetEntry(int kind, const char* label)
  {
    assert(kind == ASSET_TYPE_XANIMPARTS && label);
    ++reads;
    for (auto& clip : clips)
    {
      if (!std::strcmp(label, clip.name))
      {
        lookup.asset.header.parts = wrongName ? &clips[3] : &clip;
        return &lookup;
      }
    }
    return nullptr;
  }
}

#include "../weapon_fire.inc"

int main()
{
  using namespace Game;
  const char* actions[34]{};
  const auto reset = [&]()
  {
    actions[WEAP_ANIM_FIRE] = clips[0].name;
    actions[WEAP_ANIM_LASTSHOT] = clips[1].name;
    actions[WEAP_ANIM_ADS_FIRE] = clips[2].name;
    actions[WEAP_ANIM_ADS_LASTSHOT] = clips[3].name;
  };
  reset();
  Definition def;
  constexpr const char* name = "p90_acog_fmj_bwfoo2_mp";
  const WeaponCompleteDef base{&def, actions, name};
  auto check = [&](WeaponCompleteDef gun, int expected)
  {
    const auto cadence = gun.iFireTime;
    ProfileFire::repair(gun.szInternalName, &gun);
    assert(gun.iFireTime == cadence && gun.fireAnimLength == expected);
    ProfileFire::repair(gun.szInternalName, &gun);
    assert(gun.iFireTime == cadence && gun.fireAnimLength == expected);
  };
  check(base, 200);
  assert(reads == 4);
  actions[WEAP_ANIM_LASTSHOT] = actions[WEAP_ANIM_FIRE];
  check(base, 200);
  reset();
  def.fireType = WEAPON_FIRETYPE_SINGLESHOT;
  for (auto& v : clips) { v.numframes = 7; v.framerate = 24; }
  check(base, 291);
  for (auto& v : clips) { v.numframes = 5; v.framerate = 30; }
  check(base, 166);
  for (auto& v : clips) { v.numframes = 15; v.framerate = 30; }
  check(base, 500);
  for (auto& v : clips) v.numframes = 16;
  check(base, 0);
  for (auto& v : clips) v.numframes = 6;
  for (auto& v : clips)
  {
    const Parts keep = v;
    v.flags = 1; check(base, 0); v = keep;
    v.isDefault = true; check(base, 0); v = keep;
    v.numframes = 0; check(base, 0); v = keep;
    v.numframes = 7; check(base, 0); v = keep;
    v.framerate = 29; check(base, 0); v = keep;
  }
  for (float r : {0.f, 241.f, std::numeric_limits<float>::quiet_NaN(), std::numeric_limits<float>::infinity()})
  {
    for (auto& v : clips) v.framerate = r;
    check(base, 0);
  }
  for (auto& v : clips) v.framerate = 30;
  wrongName = true; check(base, 0); wrongName = false;
  for (auto index : {WEAP_ANIM_FIRE, WEAP_ANIM_LASTSHOT, WEAP_ANIM_ADS_FIRE, WEAP_ANIM_ADS_LASTSHOT})
  {
    actions[index] = nullptr; check(base, 0);
    actions[index] = "viewmodel_bw_h_foo2_96"; check(base, 0);
    actions[index] = "viewmodel_bw_h_foo2_"; check(base, 0);
    actions[index] = "viewmodel_bw_h_foo2_1x"; check(base, 0);
    actions[index] = "viewmodel_bw_h_foo22_00"; check(base, 0);
    reset();
  }

  auto gun = base;
  gun.iFireTime = 200; check(gun, 0);
  gun.iFireTime = 0; check(gun, 0);
  gun = base; gun.fireAnimLength = 10; check(gun, 10);
  gun = base; gun.szAltWeaponName = "secondary"; check(gun, 0);
  gun = base; gun.altWeaponIndex = 2; check(gun, 0);
  gun = base; gun.weapDef = nullptr; check(gun, 0);
  gun = base; gun.szXAnims = nullptr; check(gun, 0);
  gun = base; gun.szInternalName = nullptr; check(gun, 0);
  gun = base;
  ProfileFire::repair(name, nullptr);
  ProfileFire::repair("glock_none_none_bwfoo2_mp", &gun);
  assert(!gun.fireAnimLength);
  for (const auto invalid : {"p90_mp", "alt_none_none_bwfoo2_mp", "gl_none_none_bwfoo2_mp",
      "p90__none_bwfoo2_mp", "p90_none_none_bw_mp", "p90_none_none_bwfoo2_mp_",
      "p90_none_akimbo_bwfoo2_mp", "p90_dual_none_bwfoo2_mp", "p90_gl_none_bwfoo2_mp",
      "p90_none_shotgun_bwfoo2_mp", "p90_m203_none_bwfoo2_mp", "p90_masterkey_none_bwfoo2_mp",
      "p90_alt_fmj_bwfoo2_mp", "p90_fmj_none_bwfoo2_sp", "p90_FMJ_none_bwfoo2_mp"})
  {
    gun.szInternalName = invalid;
    check(gun, 0);
  }
  def.fireType = BURST; check(base, 0); def = {};
  def.offhandClass = 1; check(base, 0); def = {};
  def.weapType = 3; check(base, 0); def = {};
  def.inventoryType = 1; check(base, 0); def = {};
  def.noDualWield = false; check(base, 0); def = {};
  def.bBoltAction = true; check(base, 0); def = {};
  def.bSegmentedReload = true; check(base, 0); def = {};
  def.altModeSameWeapon = true; check(base, 0); def = {};
  def.iFireDelay = 1; check(base, 0); def = {};
  fs.current.string = "mods/other"; check(base, 0);
  entry = nullptr; check(base, 0);
  entry = &fs; fs.current.string = "MODS\\mp_bots"; check(base, 200);
}
