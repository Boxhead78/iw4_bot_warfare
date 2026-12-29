// Client-side bindings for the private, language-specific dispatcher bank.
// All storage referenced by the mixer has process lifetime. No game asset is edited.
namespace DispatchVoice
{
  constexpr std::string_view prefix = "bw_call_";
  constexpr std::string_view speakers[] = { @SPEAKERS@ };
  constexpr std::string_view lines[] = { @LINES@ };

  struct Record
  {
    std::string_view label;
    unsigned deSize, deChecksum, enSize, enChecksum;
    std::string_view recording;
  };
  constexpr Record records[] = {
@BANK@
  };

  static const Record* lookup(const std::string& id)
  {
    const auto* row = std::lower_bound(std::begin(records), std::end(records), id,
      [](const Record& r, std::string_view name){ return r.label < name; });
    return row == std::end(records) || row->label != id ? nullptr : row;
  }

  static bool verified(const std::filesystem::path& path, const Record* row, const char* locale)
  {
    if (!row || !*locale) return false;
    const auto size = *locale == 'd' ? row->deSize : row->enSize;
    const auto checksum = *locale == 'd' ? row->deChecksum : row->enChecksum;
    std::error_code ec;
    if (!std::filesystem::is_regular_file(path, ec) || std::filesystem::file_size(path, ec) != size)
      return false;
    std::ifstream input(path, std::ios::binary);
    std::vector<unsigned char> data(size);
    return input.read(reinterpret_cast<char*>(data.data()), size) &&
           crc32(0, data.data(), size) == checksum;
  }

  static bool accepts(std::string_view label)
  {
    if (!label.starts_with(prefix) || label.size() > 63) return false;
    label.remove_prefix(prefix.size());
    const auto marker = label.find("_1mc_");
    if (marker == std::string_view::npos) return false;
    const auto role = label.substr(0, marker);
    const auto line = label.substr(marker + 5);
    return std::ranges::find(speakers, role) != std::end(speakers)
        && std::ranges::find(lines, line) != std::end(lines);
  }

  struct Entry
  {
    Game::snd_alias_list_t list{};
    Game::snd_alias_t take{};
    Game::SoundFile file{};
    Game::SndCurve curve{};
    Game::SpeakerMap map{};
    Game::LoadedSound silent{};
    std::string name, folder, leaf, group, curveName, mapName;

    void bind(const std::string& id, const std::string& sample, const char* locale, const Game::snd_alias_t& base)
    {
      name = id;
      list = {name.c_str(), &take, 1};
      take = base;
      take.aliasName = name.c_str();
      take.subtitle = take.secondaryAliasName = take.chainAliasName = nullptr;
      if (base.mixerGroup)
      {
        group = base.mixerGroup;
        take.mixerGroup = group.c_str();
      }
      if (base.volumeFalloffCurve)
      {
        curve = *base.volumeFalloffCurve;
        curveName = curve.filename ? curve.filename : "";
        curve.filename = curveName.c_str();
        take.volumeFalloffCurve = &curve;
      }
      if (base.speakerMap)
      {
        map = *base.speakerMap;
        mapName = map.name ? map.name : "";
        map.name = mapName.c_str();
        take.speakerMap = &map;
      }
      take.soundFile = &file;
      file.exists = 1;
      folder = std::string("bw_dispatch/") + locale;
      const auto* record = lookup(sample);
      if (record) leaf = std::string(record->recording) + ".wav";
      if (verified(std::filesystem::path("userraw/sound") / folder / leaf, record, locale))
      {
        file.type = Game::SAT_STREAMED;
        file.u.streamSnd.filename.info.raw = {folder.c_str(), leaf.c_str()};
        return;
      }

      // No default beep, wrong-language fallback or request to the server.
      static char quiet[4410]{};
      file.type = Game::SAT_LOADED;
      take.flags.type = Game::SAT_LOADED;
      take.volMin = take.volMax = 0;
      silent.name = name.c_str();
      silent.sound.data = quiet;
      silent.sound.info = {1, quiet, sizeof(quiet), 22050, 16, 1, sizeof(quiet) / 2, 2, nullptr};
      file.u.loadSnd = &silent;
    }
  };

  static Game::XAssetHeader find(Game::XAssetType type, const std::string& id)
  {
    Game::XAssetHeader result{};
    if (id.size() < prefix.size() || _strnicmp(id.c_str(), prefix.data(), prefix.size())) return result;
    const auto name = Utils::String::ToLower(id);
    // IW3 teams share the recorded MW2 lines, but have their own mixer aliases.
    auto sample = name;
    if (name.starts_with("bw_call_iw3_"))
    {
      const auto role = std::string_view(name).substr(12, 2);
      if (role != "us" && role != "uk" && role != "ab" && role != "ru") return result;
      sample.erase(prefix.size(), 4);
    }
    if (!accepts(sample)) return result;
    const auto* fs = *Game::fs_gameDirVar;
    const auto* game = fs ? fs->current.string : nullptr;
    if (!game || (_stricmp(game, "mods/mp_bots") && _stricmp(game, "mods\\mp_bots"))) return result;
    const auto lang = Game::SEH_GetCurrentLanguage();
    const char* locale = lang == Game::LANGUAGE_GERMAN ? "de" : (lang == Game::LANGUAGE_ENGLISH ? "en" : "");
    // The local stock alias defines the channel, mixer group, voice priority,
    // master/duck behaviour, speaker routing, gain, pitch and dry/wet flags.
    const auto boundary = name.find("_1mc_") + 5;
    const auto event = std::string_view(name).substr(boundary);
    const auto source = name.substr(prefix.size(), boundary - prefix.size()) +
        (event.starts_with("ready_") ? "achieve_apache" :
         event.starts_with("friendly_") ? "use_apache" : "enemy_apache");
    const auto* profile = AssetHandler::FindOriginalAsset(type, source.c_str()).sound;
    if (!profile || !profile->head || !profile->count || !profile->aliasName
        || _stricmp(profile->aliasName, source.c_str())
        || profile->head->flags.type != Game::SAT_STREAMED || profile->head->flags.channel != 35) return result;
    static std::mutex guard;
    static std::map<std::pair<std::string, std::string>, Entry> cache;
    std::scoped_lock lock(guard);
    auto [it, fresh] = cache.try_emplace(std::make_pair(locale, name));
    if (fresh) it->second.bind(name, sample, locale, *profile->head);
    result.sound = &it->second.list;
    return result;
  }
}
