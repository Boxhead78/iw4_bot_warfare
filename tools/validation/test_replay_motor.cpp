// Standalone test of the production replay loop renewal with synthetic voices.
#include <cassert>
#include <cstddef>
#include <cstring>
#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  constexpr unsigned POF_FOLLOW = 2048;
  constexpr int WEAPON_FIRING = 6;
  struct View
  {
    bool snap = true;
    int time = 1200;
    struct State
    {
      int deltaTime = 5000;
      unsigned otherFlags = POF_FOLLOW;
      int killCamClientNum = 3;
      int clientNum = 3;
      struct { int weapon = 1; } weapCommon;
      struct { int weaponState = WEAPON_FIRING; } weapState[2];
    } predictedPlayerState;
  };
  struct Alias { const char* aliasName; };
  struct snd_channel_info_t
  {
    const Alias* alias0;
    int entchannel, playbackId, looptime;
    struct { int handle; } sndEnt;
    char padding[0xa8 - 24];
  };
  struct snd_local_t
  {
    bool Initialized2d;
    char prefix[0x4da4 - 1];
    int looptime;
    char gap[0x62d8 - 0x4da8];
    snd_channel_info_t chaninfo[9];
    int max_2D_channels;
  };
  static View camera;
  static View* cgArray = &camera;
  struct Variable { struct Value { const char* string; } current; };
  static Variable fs{{"mods/mp_bots"}};
  static Variable* entry = &fs;
  static Variable** fs_gameDirVar = &entry;
  static int BG_GetNumWeapons() { return 3; }
  static const char* BG_GetWeaponName(int index)
  {
    assert(index > 0 && index < 3);
    return index == 1 ? "m240_none_none_bwdeathmachine_mp" : "m240_mp";
  }
}

#include "../replay_motor.inc"

int main()
{
  using namespace Game;
  Alias replay{"bw_roll_replay"}, live{"bw_roll_owner"}, empty{nullptr};
  snd_local_t mix{};
  mix.Initialized2d = true;
  mix.max_2D_channels = 8;
  for (auto& lane : mix.chaninfo)
  {
    lane.alias0 = &replay;
    lane.entchannel = 17;
    lane.sndEnt.handle = 3;
  }
  auto* lanes = mix.chaninfo;
  lanes[0].alias0 = &live;
  lanes[1].playbackId = -1;
  lanes[2].entchannel = 25;
  lanes[3].alias0 = nullptr;
  lanes[4].sndEnt.handle = 0;
  lanes[5].alias0 = &empty;
  lanes[6].playbackId = 29;
  auto& player = camera.predictedPlayerState;
  auto check = [&](bool active, int local = 0)
  {
    ++mix.looptime;
    ReplayMotor::update(local, mix);
    for (int i = 0; i < 9; ++i)
      assert((lanes[i].looptime == mix.looptime) == (active && (i == 6 || i == 7)));
  };
  check(false, 1);
  check(true);
  player.weapState[0].weaponState = 0;
  camera.time += 170;
  check(true);
  ++camera.time;
  check(false);
  player.weapState[0].weaponState = WEAPON_FIRING;
  check(true);
  player.deltaTime = 0;
  check(false);
  player.deltaTime = 4000;
  player.weapState[0].weaponState = 0;
  check(false);
  player.weapState[0].weaponState = WEAPON_FIRING;
  check(true);
  player.otherFlags = 0;
  check(false);
  player.otherFlags = POF_FOLLOW;
  player.killCamClientNum = -1;
  check(false);
  player.killCamClientNum = 3;
  player.weapCommon.weapon = 2;
  check(false);
  player.weapCommon.weapon = 3;
  check(false);
  player.weapCommon.weapon = 1;
  fs.current.string = "mods/mp_other";
  check(false);
  fs.current.string = "Mods\\MP_Bots";
  check(true);
  player.weapState[0].weaponState = 0;
  camera.time -= 500;
  check(false);
  player.weapState[0].weaponState = WEAPON_FIRING;
  mix.max_2D_channels = 9;
  check(false);
  mix.max_2D_channels = 8;
  mix.Initialized2d = false;
  check(false);
  mix.Initialized2d = true;
  check(true);
  camera.snap = false;
  check(false);
  cgArray = nullptr;
  check(false);
}
