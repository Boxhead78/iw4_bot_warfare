// Run from a new, empty working directory. Generate lobby.generated.inc
// with iw4x_frontend.preview_schema() and include that directory with /I.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <algorithm>
#include <cassert>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <map>
#include <string>
#include <vector>

#ifdef NDEBUG
#error Enable assertions for this test
#endif

namespace Game
{
  struct Mod { struct { const char* string; } current; };
  Mod mod{{"mods/mp_bots"}};
  Mod* directory = &mod;
  Mod** fs_gameDirVar = &directory;
  bool uiContext = true;
  bool clientUIActives = true;
  std::map<std::string, std::string> dvars;
  bool Dvar_FindVar(const char* key) { return dvars.contains(key); }
  const char* Dvar_GetVariantString(const char* key) { return dvars.at(key).c_str(); }
  void Dvar_SetFromStringByName(const char* key, const char* value) { dvars[key] = value; }
  unsigned now = 400;
  unsigned Sys_Milliseconds() { return now; }
}

namespace Components::Scheduler
{
  enum class Pipeline { MAIN };
  void Loop(void(*)(), Pipeline) {}
}

#include "lobby.generated.inc"

int main()
{
  namespace fs = std::filesystem;
  using namespace Components::LobbyCards;
  using Game::dvars;
  if (!fs::is_empty(fs::current_path())) return 2;
  fs::create_directories(fs::path(location).parent_path());
  const Cards selection{
    {"bwg_tier", "3"}, {"bwg_dirty", "1"}, {"bwg_x", "hellstorm"},
    {"bwg_y", "dragonfire"}, {"bwg_z", "reaper"}
  };
  const auto good = pack(selection);
  const auto accepts = [](const std::string& bytes)
  {
    Cards decoded;
    return unpack(bytes, decoded) && pack(decoded) == bytes;
  };
  assert(accepts(good));
  assert(valid(Value::Count, "250") && !valid(Value::Count, "251"));
  assert(valid(Value::Tier, "10") && !valid(Value::Tier, "11"));
  assert(valid(Value::Finish, "8") && !valid(Value::Finish, "9"));
  assert(!valid(Value::Tier, "03") && !valid(Value::Count, "-1"));
  assert(!valid(Value::Primary, "python") && !valid(Value::Secondary, "spectre"));
  assert(!valid(Value::Reward, "hellstorm;quit"));
  for (size_t i = 0; i < good.size(); ++i) assert(!accepts(good.substr(0, i)));
  for (auto extra : {"bwu_ims=1", "bwg_dirty=0", "bwh_p0=spectre", "bwa_dirty14=1",
                     "bwa_dirty15=1", "bwk_ims=1", "bwc_spectre=150", "name=player"})
    assert(!accepts(good + extra + "\n"));
  assert(!accepts(std::string(24577, 'a')));
  assert(write("", good));
  std::string bytes;
  assert(read(bytes) && bytes == good);
  assert(!write("", good));
  assert(!write("different", good));
  Game::mod.current.string = "mods/other";
  update();
  assert(dvars.empty());
  Game::mod.current.string = "mods\\mp_bots";
  update();
  assert(dvars == selection);
  dvars["bwu_ims"] = "1";
  dvars["bwu_prestige"] = "3";
  dvars["bwa_connected"] = "1";
  dvars["bwh_ready"] = "0";
  dvars["bwg_dirty"] = "0";
  update();
  assert(read(bytes) && bytes == good);
  for (const auto& [key, type] : schema())
  {
    if (key.starts_with("bwk_") || key.starts_with("bwc_"))
      dvars[key] = type == Value::Tier ? "3" : "0";
  }
  dvars["bwh_x"] = "dragonfire";
  dvars["bwh_y"] = "reaper";
  dvars["bwh_z"] = "ims";
  dvars["bwh_tier"] = "3";
  dvars["bwk_ims"] = "1";
  dvars["bwc_spectre"] = "7";
  dvars["bwh_ready"] = "1";
  dvars["bwa_dirty14"] = "1";
  dvars["bwa_p14"] = "spectre";
  Game::now += 250;
  update();
  assert(read(bytes) && bytes == good); // Partial class.
  for (auto k : {"a", "b", "c", "d"}) dvars[std::string("bwa_") + k + "14"] = "none";
  dvars["bwa_s14"] = "python";
  dvars["bwa_v14"] = "2";
  dvars["bwc_prestige"] = "2";
  Game::now += 250;
  update();
  assert(read(bytes) && bytes == good); // Mixed prestige.
  dvars["bwc_prestige"] = "3";
  Game::now += 250;
  update();
  assert(read(bytes) && bytes != good && accepts(bytes));
  assert(bytes.find("bwu_") == std::string::npos && bytes.find("bwg_") == std::string::npos);
  assert(bytes.find("bwk_ims=1\n") != std::string::npos);
  assert(bytes.find("bwa_p14=spectre\n") != std::string::npos);
  dvars["bwg_dirty"] = "1";
  update();
  assert(read(bytes) && bytes.find("bwg_dirty=1\n") != std::string::npos);
  std::ofstream(pending, std::ios::binary) << "reserved";
  assert(!write(bytes, good));
  assert(fs::file_size(pending) == 8);
  fs::create_hard_link(location, "alias.dat");
  std::string linked;
  assert(!read(linked) && !write(bytes, good));
  fs::remove("alias.dat");
  assert(read(linked) && linked == bytes);
  fs::remove(pending);
  fs::remove(location);
  fs::remove(fs::path(location).parent_path());
  fs::remove("players/mods");
  fs::remove("players");
  assert(fs::is_empty(fs::current_path()));
}
