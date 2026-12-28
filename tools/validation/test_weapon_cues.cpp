// Standalone test. cl /std:c++20 /EHsc /permissive- /W4 /WX test_weapon_cues.cpp
#include <array>
#include <atomic>
#include <cassert>
#include <cstdio>
#include <string_view>

namespace Game
{
  unsigned short nextSlot = 0;
  unsigned holds = 0;

  unsigned short SL_GetString(const char*, unsigned user)
  {
    assert(user == 4);
    return nextSlot;
  }

  void SL_AddRefToString(unsigned short value)
  {
    assert(value != 0 && value == nextSlot);
    ++holds;
  }
}

static unsigned short resolve(const char* text)
{
#include "../weapon_cues.inc"
}

int main()
{
  assert(resolve("bw_cf_008") == 0);
  Game::nextSlot = 1;
  for (const char* alias : {"", "weap_old", "tag_sight", "bw_cf_", "bw_cf_07", "bw_cf_0080",
                           "bw_cf_12345", "bw_cf_03a", "bw_cf_123 ", "bw_cf_12-3", "ui_connect"})
    assert(resolve(alias) == 1);
  assert(Game::holds == 0);

  const auto load = []()
  {
    for (unsigned i = 0; i != 10000; ++i)
    {
      Game::nextSlot = static_cast<unsigned short>(1 + i);
      char alias[16]{};
      const int length = std::snprintf(alias, sizeof(alias), "bw_cf_%03u", i);
      assert(length == (i < 1000 ? 9 : 10));
      assert(resolve(alias) == Game::nextSlot);
      assert(resolve(alias) == Game::nextSlot);
    }
  };
  load();
  load();
  assert(Game::holds == 10000);
  Game::nextSlot = 16000;
  assert(resolve("bw_cf_969") == 16000);
  assert(resolve("bw_cf_969") == 16000);
  assert(Game::holds == 10001);
  std::puts("10000 local cue names checked, no duplicate holds on reuse");
}
