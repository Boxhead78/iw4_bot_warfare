// Check the compiled-in nameplate decision without a renderer or a profile.
#include <cassert>
#include <cstring>
#ifndef _WIN32
#include <strings.h>
#define _stricmp strcasecmp
#endif

namespace Game
{
  constexpr unsigned POF_FOLLOW = 16;
  struct View
  {
    bool snap;
    struct State { int deltaTime; unsigned otherFlags; int killCamClientNum; } predictedPlayerState;
  };
  struct Variable { struct Value { const char* string; } current; };
  struct Menu { struct Window { const char* name; } window; };
  struct Context { int openMenuCount; const Menu* menuStack[16]; };
  static View camera{true, {2200, POF_FOLLOW, 0}};
  static View* cgArray = &camera;
  static Variable fs{{"mods/mp_bots"}};
  static Variable* entry = &fs;
  static Variable** fs_gameDirVar = &entry;
  static Menu change{{"changeclass"}};
  static Menu other{{"scoreboard"}};
  static Context context{0, {&change, &other}};
  static Context* uiContext = &context;
  static const char* summary = "0";

  static const char* Dvar_GetVariantString(const char* key)
  {
    assert(!std::strcmp(key, "ui_opensummary"));
    return summary;
  }

  constexpr unsigned DVAR_NONE = 0;
  constexpr int DVAR_TYPE_FLOAT = 1;
  struct Scale
  {
    const char* key;
    struct Current { float value; } current;
    int type = DVAR_TYPE_FLOAT;
    unsigned flags = DVAR_NONE;
    struct Bounds { struct Range { float min, max; } value; } domain = {{0.f, 100.f}};
  };
  static Scale sizes[] = {
    {"cg_overheadNamesSize", {.72f}}, {"cg_overheadRankSize", {.3f}},
    {"cg_overheadIconSize", {1.6f}}, {"cg_overheadTitleSize", {.9f}},
    {"waypointIconWidth", {36.f}}, {"waypointIconHeight", {35.f}},
    {"waypointOffscreenPointerWidth", {25.f}}, {"waypointOffscreenPointerHeight", {12.f}}
  };
  static unsigned writes = 0;
  static Scale* Dvar_FindVar(const char* key)
  {
    for (auto& item : sizes)
      if (item.key && !std::strcmp(item.key, key)) return &item;
    return nullptr;
  }
  static void Dvar_SetFloat(const Scale* item, float value)
  {
    assert(item && item->type == DVAR_TYPE_FLOAT && !item->flags);
    assert(value >= item->domain.value.min && value <= item->domain.value.max);
    Dvar_FindVar(item->key)->current.value = value;
    ++writes;
  }
}

#include "../replay_labels.inc"

static void expect(bool visible, int local = 0)
{
  assert(ReplayLabels::covered(local) == !visible);
}

int main()
{
  using namespace Game;
  auto& state = camera.predictedPlayerState;
  for (int i = 4; i < 8; ++i) sizes[i].domain.value.min = 1.1754944e-38f;
  ReplayLabels::update(1);
  assert(!writes);
  ReplayLabels::update(0);
  ReplayLabels::update(0);
  for (int i = 0; i < 4; ++i) assert(sizes[i].current.value == 0.f);
  for (int i = 4; i < 8; ++i) assert(sizes[i].current.value == .01f);
  assert(writes == 8);
  ReplayLabels::restore();
  ReplayLabels::restore();
  assert(writes == 16);
  assert(sizes[4].current.value == 36.f && sizes[5].current.value == 35.f);
  assert(sizes[6].current.value == 25.f && sizes[7].current.value == 12.f);
  assert(sizes[0].current.value == .72f && sizes[1].current.value == .3f);
  assert(sizes[2].current.value == 1.6f && sizes[3].current.value == .9f);
  ReplayLabels::update(0);
  sizes[0].current.value = 1.5f;
  sizes[7].current.value = 18.f;
  camera.snap = false;
  ReplayLabels::update(0);
  assert(writes == 30 && sizes[0].current.value == 1.5f && sizes[7].current.value == 18.f);
  assert(sizes[4].current.value == 36.f && sizes[5].current.value == 35.f);
  camera.snap = true;
  sizes[0].flags = 4;
  sizes[1].type = 0;
  sizes[2].domain.value.min = .25f;
  sizes[3].key = nullptr;
  sizes[4].domain.value.min = .25f;
  sizes[5].current.value = .009f;
  sizes[6].flags = 4;
  sizes[7].type = 0;
  ReplayLabels::update(0);
  ReplayLabels::restore();
  assert(writes == 30);
  sizes[4].domain.value.min = .00001f;
  ReplayLabels::update(0);
  assert(sizes[4].current.value == .01f);
  state.deltaTime = 0;
  ReplayLabels::update(0, true);
  assert(sizes[4].current.value == .01f && writes == 31);
  ReplayLabels::update(0, false);
  assert(sizes[4].current.value == 36.f && writes == 32);
  state.deltaTime = 2200;

  expect(false);
  expect(true, 1);
  summary = "1"; expect(true);
  summary = nullptr; expect(true);
  summary = "0";
  for (int i = -1; i < 20; ++i)
  {
    state.killCamClientNum = i;
    expect(i < 0 || i >= 18);
  }
  state.killCamClientNum = 17;
  state.otherFlags = 0; expect(true);
  state.otherFlags = POF_FOLLOW | 2;
  state.deltaTime = 0; expect(true);
  state.deltaTime = -2; expect(true);
  state.deltaTime = 1; expect(false);
  state.deltaTime = 0;
  context.openMenuCount = 1; expect(false);
  context.openMenuCount = 2; expect(true);
  context.openMenuCount = 16; expect(true);
  context.menuStack[15] = &change; expect(false);
  context.openMenuCount = 17; expect(true);
  context.openMenuCount = -1; expect(true);
  context.openMenuCount = 1;
  change.window.name = nullptr; expect(true);
  change.window.name = "ChangeClass"; expect(false);
  uiContext = nullptr; expect(true);
  uiContext = &context;
  fs.current.string = "Mods\\MP_Bots"; expect(false);
  fs.current.string = "mods/mp_bots_dev"; expect(true);
  fs.current.string = ""; expect(true);
  fs.current.string = nullptr; expect(true);
  fs.current.string = "mods/mp_bots";
  entry = nullptr; expect(true);
  entry = &fs;
  camera.snap = false; expect(true);
  cgArray = nullptr; expect(true);
}
