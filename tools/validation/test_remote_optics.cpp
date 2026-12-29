// Exercise the exact render guard without a launcher or player profile.
#include <cassert>
#include <cstring>
#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  constexpr int ET_SCRIPTMOVER = 6;
  struct Camera
  {
    struct View { float zNear; };
    struct Refdef { View view; } refdef;
    struct Player { int linkWeaponEnt, linkFlags; } predictedPlayerState;
    bool snap;
  };
  struct Variable
  {
    struct Value { const char* string; } current;
  };
  struct Entity
  {
    bool nextValid;
    struct State { int number, eType; } nextState;
  };
  struct Model { const char* name; };
  struct Object { int numModels; Model** models; };
  static Camera running{{{100.0f}}, {155, 4}, true};
  static Camera* cg = &running;
  static Entity subject{true, {155, ET_SCRIPTMOVER}};
  static Entity* linked = &subject;
  static Variable game{{"mods/mp_bots"}};
  static Variable* entry = &game;
  static Variable** fs_gameDirVar = &entry;
  static Model eye{"bw_operator_eye"};
  static Model* item = &eye;
  static Object model{1, &item};
  static Object* object = &model;
  static Camera* CL_GetLocalClientGlobals(int local) { assert(local == 0); return cg; }
  static Entity* CG_GetEntity(int local, int id) { assert(local == 0 && id == 155); return linked; }
  static Object* Com_GetClientDObj(int id, int local) { assert(id == 155 && local == 0); return object; }
}

#include "../operator_camera.inc"
#include "../remote_optics.inc"

template<typename T, typename V>
static void ordinary(T& field, const V& mismatch)
{
  const auto saved = field;
  field = mismatch;
  assert(!OperatorCamera::linked(0));
  FrameRemoteLens(0);
  assert(Game::running.refdef.view.zNear == 100.0f);
  field = saved;
}

int main()
{
  using namespace Game;
  assert(!OperatorCamera::linked(1));
  assert(OperatorCamera::linked(0));
  FrameRemoteLens(1);
  assert(running.refdef.view.zNear == 100.0f);
  ordinary(cg, nullptr);
  ordinary(running.snap, false);
  ordinary(running.predictedPlayerState.linkWeaponEnt, -1);
  ordinary(running.predictedPlayerState.linkWeaponEnt, 0);
  ordinary(running.predictedPlayerState.linkWeaponEnt, 2047);
  ordinary(running.predictedPlayerState.linkWeaponEnt, 2048);
  ordinary(running.predictedPlayerState.linkFlags, 0);
  ordinary(entry, nullptr);
  ordinary(game.current.string, nullptr);
  ordinary(game.current.string, "mods/other");
  ordinary(linked, nullptr);
  ordinary(subject.nextValid, false);
  ordinary(subject.nextState.number, 151);
  ordinary(subject.nextState.eType, 1);
  ordinary(object, nullptr);
  ordinary(model.numModels, 0);
  ordinary(model.numModels, 2);
  ordinary(model.models, nullptr);
  ordinary(item, nullptr);
  ordinary(eye.name, nullptr);
  ordinary(eye.name, "vehicle_apache_mp");
  ordinary(eye.name, "bw_operator_eye_backup");
  running.refdef.view.zNear = 0.0f;
  FrameRemoteLens(0);
  assert(running.refdef.view.zNear == 0.0f);
  running.refdef.view.zNear = 100.0f;
  FrameRemoteLens(0);
  assert(running.refdef.view.zNear == 8.0f);
  game.current.string = "Mods\\MP_Bots";
  running.refdef.view.zNear = 100.0f;
  FrameRemoteLens(0);
  assert(running.refdef.view.zNear == 8.0f);
}
