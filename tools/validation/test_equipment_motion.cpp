// Standalone regression test for the exact presentation code. No IW4 data.
#include <algorithm>
#include <array>
#include <cassert>
#include <cmath>
#include <cstring>
#include <iterator>

#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  using scr_string_t = unsigned short;
  enum { MAX_CLIENTS = 2, EF_FIRING = 512, ET_PLAYER = 1, EV_RELOAD = 18, EV_RELOAD_FROM_EMPTY,
    EV_RELOAD_START, EV_PUTAWAY_WEAPON = 26, EV_WEAPON_SWITCH_STARTED = 28, EV_FIRE_WEAPON = 30,
    EV_FIRE_WEAPON_LASTSHOT, WEAPON_FIRING = 6 };

  struct XModel
  {
    const char* name;
    int numRootBones, numBones;
    scr_string_t* boneNames;
    short* quats;
    float* trans;
    unsigned char* parentList;
  };

  struct entityState_s
  {
    int number{}, weapon{}, eType{}, eventSequence{}, events[4]{};
    struct { int eFlags{}; } lerp;
  };
  struct Entity { bool nextValid{}; entityState_s nextState; };
  struct Object { bool locked{}; XModel** models{}; int numModels{}; };
  struct Spec { const char* szInternalName; };
  struct Config { struct { const char* string; } current; };
  struct PlayerState
  {
    int clientNum{};
    struct { int weapon{}; } weapCommon;
    struct { int weaponState{}; } weapState[2];
  };
  struct Scene { int time{}; bool snap{}; PlayerState predictedPlayerState; };

  static Spec types[]{{""}, {"m240_none_none_bwdeathmachine_mp"}, {"m79_none_none_bwwarmachine_mp"}, {"m79_mp"}};
  static Config mod{{"mods/mp_bots"}};
  static Config* variable = &mod;
  static auto fs_gameDirVar = &variable;
  static Scene scene;
  static Entity players[MAX_CLIENTS];
  static Object objects[MAX_CLIENTS + 1];

  const char* SL_ConvertToString(scr_string_t t)
  {
    static const char* tags[] = {"unused", "tag_barrel_rotate", "j_front_end_reload", "j_grenade_round"};
    return tags[t];
  }
  auto* CL_GetLocalClientGlobals(int) { return &scene; }
  int BG_GetNumWeapons() { return static_cast<int>(std::size(types)); }
  auto* CG_GetEntity(int, int i) { return &players[i]; }
  auto* BG_GetWeaponCompleteDef(int i) { return &types[i]; }
  int CG_WeaponDObjHandle(int) { return MAX_CLIENTS; }
  auto* Com_GetClientDObj(int i, int) { return &objects[i]; }
}

#include "../equipment.inc"

struct Fixture
{
  short rotations[80]{};
  float positions[60]{};
  unsigned char parents[20]{};
  Game::scr_string_t names[20]{};
  Game::XModel model;

  explicit Fixture(bool belt) : model{belt ? "weapon_bw_rotary" : "weapon_bw_cylinder", 1, belt ? 20 : 6,
                                      names, rotations, positions, parents}
  {
    for (int i = 0; i < 19; ++i)
    {
      parents[i] = static_cast<unsigned char>(i + 1);
      rotations[4 * i + 3] = 32767;
    }
    names[3] = belt ? 1 : 2;
    if (!belt)
    {
      names[4] = 3;
      positions[6] = -2.811f;
      positions[8] = -1.162f;
      positions[9] = -5.397f;
      positions[11] = .012f;
    }
  }
};

static void render(int time)
{
  Game::scene.time = time;
  Presentation::update(0);
}

int main()
{
  using namespace Game;
  Fixture gun(true), launcher(false);
  XModel* parts[]{&gun.model, &gun.model};
  for (int i = 0; i < MAX_CLIENTS; ++i)
  {
    objects[i] = {false, &parts[i], 1};
    players[i].nextValid = true;
    players[i].nextState = {i, 1, ET_PLAYER};
  }
  auto& player = players[0].nextState;
  render(80);  // no active snapshot
  assert(parts[0] == &gun.model);
  scene.snap = true;
  mod.current.string = "mods/another";
  render(90);
  assert(parts[0] == &gun.model);
  mod.current.string = "mods\\mp_bots";
  objects[0].locked = true;
  render(100);
  assert(parts[0] == &gun.model);
  objects[0].locked = false;
  player.lerp.eFlags = EF_FIRING;
  render(150);
  render(202);
  assert(parts[0] != parts[1] && parts[0] != &gun.model);
  assert(std::abs(parts[0]->quats[8] - 16384) <= 1);
  assert(!gun.rotations[8] && !parts[1]->quats[8]);
  player.lerp.eFlags = 0;
  render(264);
  assert(parts[0]->quats[8] != 0);
  render(383);
  // Finishing the coast holds the sector reached after about 162 ms,
  // both when the trigger stays released and at the next press.
  const short stopped = parts[0]->quats[8];
  assert(std::abs(stopped - 32767) <= 1);
  render(400);
  assert(parts[0]->quats[8] == stopped);
  player.lerp.eFlags = EF_FIRING;
  render(404);
  assert(parts[0]->quats[8] == stopped);
  player.lerp.eFlags = 0;

  // Projection and third-person instances never write to the source
  // model. Bone transforms keep advancing across repeated fire events.
  Fixture view(true);
  view.model.name = "viewmodel_bw_rotary";
  XModel* visible = &view.model;
  objects[MAX_CLIENTS] = {false, &visible, 1};
  auto& state = scene.predictedPlayerState;
  state.weapCommon.weapon = 1;
  state.weapState[0].weaponState = WEAPON_FIRING;
  render(404);
  assert(visible != &view.model && !visible->quats[8]);
  for (int tick = 1; tick <= 15; ++tick)
  {
    render(404 + tick * 52);
    const float half = 3.14159265f * static_cast<float>(tick % 6) / 6.f;
    assert(std::abs(visible->quats[8] - 32767.f * std::sin(half)) < 1.f);
    assert(std::abs(visible->quats[11] - 32767.f * std::cos(half)) < 1.f);
    assert(!view.rotations[8] && !gun.rotations[8]);
  }
  state.weapState[0].weaponState = 0;
  render(1214);
  render(1264);
  const auto slowing = visible->quats[11];
  state.weapState[0].weaponState = WEAPON_FIRING;
  render(1265);
  assert(std::abs(visible->quats[11] - slowing) < 400);
  render(1465); // a slow frame with the trigger held
  assert(visible->quats[8] != 0 && visible->quats[11] != slowing);
  state.clientNum = 1;
  render(1470);
  assert(!visible->quats[8]);
  render(1522);
  assert(std::abs(visible->quats[8] - 16384) <= 1);
  state.weapCommon.weapon = 3;
  render(1530);
  assert(!visible->quats[8]);
  state.weapCommon.weapon = 1;
  render(1580);
  render(1632);
  assert(visible->quats[8]);
  render(1600); // killcam rewind
  assert(!visible->quats[8]);
  state.weapCommon.weapon = 0;
  state.weapState[0].weaponState = 0;
  objects[MAX_CLIENTS] = {};

  player.weapon = 2;
  parts[0] = &launcher.model;
  player.eventSequence = 255;
  player.events[2] = EV_RELOAD;
  render(410);
  assert(parts[0] != &launcher.model && !parts[0]->quats[9]);
  player.eventSequence = 0;  // sequence wraps in the replicated ring
  player.events[3] = EV_RELOAD_FROM_EMPTY;
  render(430);
  render(830);
  assert(parts[0]->quats[9] < -10000 && parts[0]->trans[10] > 3.f);
  assert(!launcher.rotations[9] && !launcher.positions[10]);
  // The engine rebuilds the combined player object on some torso changes.
  parts[0] = &launcher.model;
  render(1120);
  assert(parts[0] != &launcher.model && parts[0]->trans[10] > 5.f);
  render(1520);
  render(1927);
  assert(parts[0]->quats[9] && !parts[0]->trans[10]);
  render(2400);
  render(2700);
  assert(!parts[0]->quats[9] && !parts[0]->quats[13]);
  for (int j = 0; j < 15; ++j) assert(std::abs(launcher.positions[j] - parts[0]->trans[j]) < .0001f);

  player.events[0] = EV_RELOAD;
  player.eventSequence = 1;
  render(2710);
  render(3010);
  assert(parts[0]->quats[9]);
  player.events[1] = EV_WEAPON_SWITCH_STARTED;
  player.eventSequence = 2;
  render(3030);
  assert(!parts[0]->quats[9]);
  player.events[2] = EV_RELOAD_START;
  player.eventSequence = 3;
  render(3050);
  render(3350);
  assert(parts[0]->quats[9]);
  render(3010);  // replay rewind
  assert(!parts[0]->quats[9]);
  player.weapon = 3;
  parts[0] = &launcher.model;
  render(3100);
  assert(parts[0] == &launcher.model);
  player.weapon = 2;
  launcher.parents[3] = 1;
  render(3200);
  assert(parts[0] == &launcher.model);
  player.weapon = BG_GetNumWeapons();
  render(3300);
  assert(parts[0] == &launcher.model && !launcher.rotations[9] && !launcher.positions[10]);
}
