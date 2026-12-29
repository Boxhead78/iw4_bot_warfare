// Standalone test of the runtime selector. No engine files or audio.
#include <cassert>
#include <cstddef>
#include <initializer_list>
#include <cstring>
#include <string>
#include <string_view>
#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  constexpr int MAX_CLIENTS = 18, ET_PLAYER = 1, PERK_FASTRELOAD = 2, ASSET_TYPE_SOUND = 11;
  enum Event { EV_STOP_WEAPON_SOUND = 2, EV_RELOAD = 18, EV_RELOAD_FROM_EMPTY, EV_RELOAD_START, EV_RELOAD_END,
               EV_PUTAWAY_WEAPON = 26, EV_WEAPON_SWITCH_STARTED = 28 };
  enum Slot { WEAP_ANIM_RELOAD = 9, WEAP_ANIM_RELOAD_EMPTY, WEAP_ANIM_RELOAD_START, WEAP_ANIM_RELOAD_END };
  struct centity_s
  {
    int nextValid = 1;
    struct State { int number = 1, clientNum = 1, eType = ET_PLAYER; unsigned weapon = 2; } nextState;
  };
  struct Globals
  {
    bool snap = true;
    struct Player { int clientNum = 3; } predictedPlayerState;
  };
  struct Client
  {
    int nextValid = 1, infoValid = 1, clientNum = 1;
    unsigned perks[2] = {};
  };
  struct Variable { struct Value { const char* string = "mods/mp_bots"; float value = 0.5f; } current; };
  struct snd_alias_list_t { const char* aliasName; bool head = true; unsigned count = 1; };
  struct Definition
  {
    snd_alias_list_t *reloadSound, *reloadEmptySound, *reloadStartSound, *reloadEndSound;
  };
  struct Weapon { Definition* weapDef; const char** szXAnims; };
  struct Entry { struct Asset { struct Header { snd_alias_list_t* sound; } header; } asset; };
  static Globals localGlobals;
  static Client players[MAX_CLIENTS];
  static Client* cgClientInfo = players;
  static Variable file, multiplier;
  static Variable* entry = &file;
  static auto fs_gameDirVar = &entry;
  static const char* anims[13] = {};
  static snd_alias_list_t original{"bw_field"}, pickup{"bw_qr_m40a3_reload_r"};
  static Definition gun{&original, &original, &original, &original};
  static Weapon weapon{&gun, anims};
  static bool mounted = true, available = true;
  static Entry soundAsset{{{&pickup}}};
  static std::string requested;

  static Entry* DB_FindXAssetEntry(int type, const char* name)
  {
    assert(type == ASSET_TYPE_SOUND);
    requested = name;
    return mounted ? &soundAsset : nullptr;
  }
  static Globals* CL_GetLocalClientGlobals(int local) { assert(local == 0); return &localGlobals; }
  static unsigned BG_GetNumWeapons() { return 3; }
  static Weapon* BG_GetWeaponCompleteDef(unsigned index) { assert(index == 2); return &weapon; }
  static Variable* Dvar_FindVar(const char* key)
  {
    assert(!std::strcmp(key, "perk_weapReloadMultiplier"));
    return available ? &multiplier : nullptr;
  }
}

#include "../world_reload.inc"

int main()
{
  using namespace Game;
  centity_s actor;
  auto& player = players[1];
  auto& state = actor.nextState;
  snd_alias_list_t** const fields[] = {&gun.reloadSound, &gun.reloadEmptySound, &gun.reloadStartSound, &gun.reloadEndSound};
  auto check = [&](int selected = -1) {
    for (int j = 0; j < 4; ++j) assert(*fields[j] == (selected == j ? &pickup : &original));
  };
  const auto quiet = [&] {
    requested.clear();
    const WorldReload::Event scope(0, &actor, EV_RELOAD, false);
    check();
  };
  for (int i = 9; i <= 12; ++i) anims[i] = "viewmodel_M40a3_reload";
  for (int mode = 0; mode < 2; ++mode)
  {
    player.perks[0] = 0x2080000u | (mode ? 4u : 0u);
    players[3].perks[0] = mode ? 0u : 4u;
    for (int phase = 0; phase < 4; ++phase)
    {
      std::string alias = mode ? "bw_qr_m40a3_reload_" : "bw_nr_m40a3_reload_";
      alias.push_back("resf"[phase]);
      pickup.aliasName = alias.c_str();
      requested.clear();
      {
        const WorldReload::Event scope(0, &actor, EV_RELOAD + phase, false);
        check(phase);
        assert(requested == alias);
      }
      check();
      for (int stop : {EV_STOP_WEAPON_SOUND, EV_PUTAWAY_WEAPON, EV_WEAPON_SWITCH_STARTED})
      {
        const WorldReload::Event cancel(0, &actor, stop, false);
        check(phase);
      }
      check();
      player.nextValid = 0;
      {
        const WorldReload::Event cancel(0, &actor, EV_STOP_WEAPON_SOUND, false);
        check(phase);
        player.infoValid = 0;
      }
      check();
      {
        const WorldReload::Event gone(0, &actor, EV_STOP_WEAPON_SOUND, false);
        check();
      }
      player.nextValid = player.infoValid = 1;
    }
  }
  pickup.aliasName = "bw_qr_m40a3_reload_r";
  requested.clear();
  {
    const WorldReload::Event a(0, &actor, EV_RELOAD, true);
    const WorldReload::Event b(0, &actor, EV_RELOAD_END + 1, false);
    const WorldReload::Event c(1, &actor, EV_RELOAD, false);
    const WorldReload::Event d(0, nullptr, EV_RELOAD, false);
    check();
    assert(requested.empty());
  }
  state.clientNum = 0; quiet(); state.clientNum = 1;
  actor.nextValid = 0; quiet(); actor.nextValid = 1;
  localGlobals.snap = false; quiet(); localGlobals.snap = true;
  player.infoValid = 0; quiet(); player.infoValid = 1;
  player.nextValid = 0; quiet(); player.nextValid = 1;
  player.clientNum = 7; quiet(); player.clientNum = 1;
  localGlobals.predictedPlayerState.clientNum = 1; quiet(); localGlobals.predictedPlayerState.clientNum = 3;
  state.weapon = 3; quiet(); state.weapon = 2;
  state.eType = 3; quiet(); state.eType = ET_PLAYER;
  state.number = -1; quiet(); state.number = MAX_CLIENTS; quiet(); state.number = 1;
  file.current.string = "mods/other"; quiet(); file.current.string = "MODS\\mp_bots";
  multiplier.current.value = 0.75f; quiet(); multiplier.current.value = 0.5f;
  available = false; quiet(); available = true;
  original.aliasName = "weap_m4carbine_reload_npc"; quiet(); original.aliasName = "bw_field";
  assert(requested.empty());
  mounted = false; quiet(); mounted = true;
  pickup.count = 2; quiet(); pickup.count = 1;
  pickup.head = false; quiet(); pickup.head = true;
  pickup.aliasName = "bw_qr_unrelated"; quiet();
  anims[9] = "viewmodel_reload/clip"; quiet(); assert(requested.empty());
  anims[9] = nullptr; quiet();
  auto limit = "viewmodel_" + std::string(43, 'x');
  anims[9] = limit.c_str(); quiet(); assert(requested == "bw_qr_" + std::string(43, 'x') + "_r");
  limit.push_back('y');
  anims[9] = limit.c_str(); quiet(); assert(requested.empty());
}
