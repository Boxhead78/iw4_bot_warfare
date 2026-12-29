// Client-only mirror of the last accepted class cards and the separate
// pending lobby selections. Only the server grants weapons and rewards.
// This file never contains profile names, GUIDs, raw stats or a point balance.
namespace Components::LobbyCards
{
  namespace
  {
    using Names = std::vector<std::string>;
    using Cards = std::map<std::string, std::string>;
    constexpr auto header = "IW4X-LOBBY-1\n";
    constexpr auto location = L"players\\mods\\mp_bots\\loadouts.dat";
    constexpr auto pending = L"players\\mods\\mp_bots\\loadouts.dat.write";

    enum class Value { Primary, Secondary, Part, Finish, Reward, Flag, Tier, Count, Progress };
    using Fields = std::map<std::string, Value>;

    const Fields& schema()
    {
      static const auto list = []()
      {
        const Names paid{@PAID@};
        const Names expert{@EXPERT@};
        const Names firearms{@FIREARMS@};
        Fields keys;
        for (auto prefix : {"bwh_", "bwg_"})
        {
          for (auto slot : {"x", "y", "z"})
            keys[std::string(prefix) + slot] = Value::Reward;
          keys[std::string(prefix) + "tier"] = Value::Tier;
        }
        keys["bwg_dirty"] = Value::Flag;
        for (const auto& reward : paid) keys["bwk_" + reward] = Value::Flag;
        keys["bwk_prestige"] = Value::Tier;
        keys["bwk_invalid"] = Value::Flag;
        for (const auto& gun : expert) keys["bwc_" + gun] = Value::Count;
        keys["bwc_prestige"] = Value::Tier;
        keys["bwd_prestige"] = Value::Tier;
        for (const auto& gun : firearms)
        {
          keys["bwd_" + gun] = Value::Progress;
          keys["bwq_" + gun] = Value::Progress;
        }
        for (int i = 0; i < 15; ++i)
        {
          const auto index = std::to_string(i);
          for (auto prefix : {"bwh_", "bwa_"})
          {
            const std::string group = prefix;
            keys[group + "p" + index] = Value::Primary;
            keys[group + "s" + index] = Value::Secondary;
            keys[group + "v" + index] = Value::Finish;
            for (auto field : {"a", "b", "c", "d"}) keys[group + field + index] = Value::Part;
          }
          keys["bwa_dirty" + index] = Value::Flag;
        }
        return keys;
      }();
      return list;
    }

    bool valid(Value field, const std::string& value)
    {
      static const Names primary{@PRIMARY@};
      static const Names secondary{@SECONDARY@};
      static const Names parts{@PART@};
      static const Names rewards{@REWARD@};
      if (value.empty() || value.size() > 32) return false;
      const auto allowed = [&](const Names& names)
      {
        return value == "none" || std::find(names.begin(), names.end(), value) != names.end();
      };
      switch (field)
      {
      case Value::Primary: return allowed(primary);
      case Value::Secondary: return allowed(secondary);
      case Value::Part: return allowed(parts);
      case Value::Reward: return allowed(rewards);
      case Value::Flag: return value == "1" || value == "0";
      case Value::Finish: return value == "none" || (value.size() == 1 && value[0] >= '1' && value[0] <= '8');
      case Value::Progress:
        // At most four 6-bit task counts. Numbers used in the UI must
        // survive a round trip through its single-precision expressions.
        return value.size() <= 8 && (value.size() == 1 || value[0] != '0') &&
               value.find_first_not_of("0123456789") == std::string::npos &&
               std::atoi(value.c_str()) <= 0xFFFFFF;
      case Value::Tier:
      case Value::Count:
        if (value.size() > 3 || (value.size() > 1 && value[0] == '0') ||
            value.find_first_not_of("0123456789") != std::string::npos) return false;
        return std::atoi(value.c_str()) <= (field == Value::Tier ? 10 : 250);
      }
      return false;
    }

    // The preview and drafts are independent. If the file was cut off,
    // a fragment must not hide a stock class or replace a complete trio.
    // The last preview before the Classic rifle update had 66 camo
    // counters. Only that exact pair of missing fields may be upgraded.
    // Always check the rest of the snapshot, including pending selections.
    bool classicPreview(const Cards& data)
    {
      return data.contains("bwh_tier") && !data.contains("bwd_prestige") &&
             !data.contains("bwc_m14classic") && !data.contains("bwc_m21classic");
    }

    bool complete(const Cards& data, bool allowOlder = false)
    {
      size_t used = 0;
      if (data.contains("bwh_tier"))
      {
        const bool legacy = allowOlder && classicPreview(data);
        // Old snapshots and servers without the optional weapon set have
        // none of these pairs. If any pair is present require the entire
        // group. The final field count rejects a missing first counter.
        static const Names extra{@OPTIONAL_PROGRESS@};
        static const Names additions{@OPTIONAL_EXTENSION@};
        const bool extended = data.contains("bwd_" + extra.front());
        const bool latest = data.contains("bwd_" + additions.front());
        if (latest && !extended) return false;
        for (const auto& [key, type] : schema())
        {
          // Previously saved previews have no weapon ledger. Once a
          // server publishes one, require every field and the same tier.
          const bool progress = key.starts_with("bwd_") || key.starts_with("bwq_");
          if (progress && !data.contains("bwd_prestige")) continue;
          if (progress && !extended &&
              std::find(extra.begin(), extra.end(), key.substr(4)) != extra.end()) continue;
          if (progress && !latest &&
              std::find(additions.begin(), additions.end(), key.substr(4)) != additions.end()) continue;
          if (legacy && (key == "bwc_m14classic" || key == "bwc_m21classic")) continue;
          if (!progress && !key.starts_with("bwk_") && !key.starts_with("bwc_")) continue;
          if (!data.contains(key)) return false;
          if (type == Value::Tier && data.at(key) != data.at("bwh_tier")) return false;
          ++used;
        }
      }
      for (const std::string group : {"bwh_", "bwg_"})
      {
        if (!data.contains(group + "tier")) continue;
        for (auto part : {"x", "y", "z"})
          if (!data.contains(group + part)) return false;
        used += 4;
        if (group == "bwg_")
        {
          if (!data.contains("bwg_dirty") || data.at("bwg_dirty") != "1") return false;
          ++used;
        }
      }
      for (int i = 0; i < 15; ++i)
      {
        const auto index = std::to_string(i);
        for (const std::string group : {"bwh_", "bwa_"})
        {
          if (!data.contains(group + "p" + index)) continue;
          if (group == "bwa_")
          {
            const auto key = "bwa_dirty" + index;
            if (!data.contains(key) || data.at(key) != "1") return false;
            ++used;
          }
          else if (!data.contains("bwh_tier")) return false;
          for (auto field : {"p", "a", "b", "s", "c", "d", "v"})
          {
            if (!data.contains(group + field + index)) return false;
            ++used;
          }
        }
      }
      return used > 0 && used == data.size();
    }

    bool unpack(const std::string& bytes, Cards& cards)
    {
      if (bytes.size() > 24576 || !bytes.starts_with(header)) return false;
      size_t at = std::strlen(header);
      while (at < bytes.size())
      {
        const size_t end = bytes.find('\n', at);
        if (end == std::string::npos || end - at > 80) return false;
        const size_t mid = bytes.find('=', at);
        if (mid >= end) return false;
        const auto key = bytes.substr(at, mid - at);
        const auto val = bytes.substr(mid + 1, end - mid - 1);
        const auto& fields = schema();
        const auto it = fields.find(key);
        if (it == fields.end() || !valid(it->second, val) || !cards.emplace(key, val).second) return false;
        at = end + 1;
      }
      return complete(cards, true);
    }

    std::string pack(const Cards& cards)
    {
      std::string out = header;
      for (const auto& [key, val] : cards) out.append(key).append("=").append(val).append("\n");
      return out;
    }

    bool direct(bool& exists)
    {
      for (auto part : {L"players", L"players\\mods", L"players\\mods\\mp_bots"})
      {
        const auto attrs = GetFileAttributesW(part);
        if (attrs == INVALID_FILE_ATTRIBUTES || !(attrs & FILE_ATTRIBUTE_DIRECTORY) ||
            (attrs & FILE_ATTRIBUTE_REPARSE_POINT)) return false;
      }
      const auto attrs = GetFileAttributesW(location);
      exists = attrs != INVALID_FILE_ATTRIBUTES;
      if (!exists) return GetLastError() == ERROR_FILE_NOT_FOUND;
      if (attrs & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) return false;
      std::error_code ec;
      return std::filesystem::hard_link_count(location, ec) == 1 && !ec;
    }

    bool read(std::string& data)
    {
      data.clear();
      bool exists{};
      if (!direct(exists)) return false;
      if (!exists) return true;
      std::ifstream input(location, std::ios::binary | std::ios::ate);
      const std::streamoff length = input.tellg();
      if (!input || length < 1 || length > 24576) return false;
      data.resize(static_cast<size_t>(length));
      return static_cast<bool>(input.seekg(0).read(data.data(), length));
    }

    bool write(const std::string& old, const std::string& data)
    {
      // Another client or an interrupted write must never be overwritten.
      std::string check;
      if (data.size() > 24576 || !read(check) || check != old) return false;
      const auto handle = CreateFileW(pending, GENERIC_WRITE, 0, nullptr, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, nullptr);
      if (handle == INVALID_HANDLE_VALUE) return false;
      DWORD written = 0;
      const auto bytes = static_cast<DWORD>(data.size());
      const bool stored = WriteFile(handle, data.data(), bytes, &written, nullptr) && written == bytes;
      const bool closed = CloseHandle(handle) != FALSE;
      if (stored && closed && read(check) && check == old &&
          MoveFileExW(pending, location, (old.empty() ? 0u : MOVEFILE_REPLACE_EXISTING) | MOVEFILE_WRITE_THROUGH))
        return true;
      DeleteFileW(pending);
      return false;
    }

    bool active()
    {
      const auto* variable = *Game::fs_gameDirVar;
      const auto* name = variable ? variable->current.string : nullptr;
      return name && (!_stricmp(name, "mods/mp_bots") || !_stricmp(name, "mods\\mp_bots"));
    }

    std::string value(const std::string& key)
    {
      if (!Game::Dvar_FindVar(key.c_str())) return {};
      const auto* text = Game::Dvar_GetVariantString(key.c_str());
      return text ? text : "";
    }

    void collect(Cards& data, const std::string& key)
    {
      const auto& fields = schema();
      auto pos = fields.find(key);
      if (pos == fields.end()) return;
      const auto val = value(key);
      if (valid(pos->second, val)) data[key] = val;
    }

    // Only copy full sets. A partially received server snapshot leaves
    // the previous local snapshot alone until the next complete update.
    bool series(Cards& data, const std::string& prefix)
    {
      for (auto part : {"tier", "x", "y", "z"})
      {
        const auto key = prefix + part;
        collect(data, key);
        if (!data.contains(key)) return false;
      }
      return true;
    }

    bool custom(Cards& data, const std::string& prefix, const std::string& index)
    {
      for (auto field : {"p", "a", "b", "s", "c", "d", "v"})
      {
        const auto key = prefix + field + index;
        collect(data, key);
        if (!data.contains(key)) return false;
      }
      return true;
    }

    bool capture(Cards& data)
    {
      if (!value("bwh_tier").empty())
      {
        if (!series(data, "bwh_")) return false;
        for (const auto& pair : schema())
        {
          const auto& key = pair.first;
          if (key.starts_with("bwk_") || key.starts_with("bwc_") ||
              key.starts_with("bwd_") || key.starts_with("bwq_")) collect(data, key);
        }
      }
      if (value("bwg_dirty") == "1")
      {
        if (!series(data, "bwg_")) return false;
        data["bwg_dirty"] = "1";
      }
      for (int i = 0; i < 15; ++i)
      {
        const auto index = std::to_string(i);
        if (!value("bwh_p" + index).empty() && !custom(data, "bwh_", index)) return false;
        if (value("bwa_dirty" + index) == "1")
        {
          if (!custom(data, "bwa_", index)) return false;
          data["bwa_dirty" + index] = "1";
        }
      }
      return true;
    }

    void update()
    {
      if (!active()) return;
      static bool loaded = false;
      static bool disabled = false;
      static std::string last;
      if (disabled) return;

      if (!loaded)
      {
        loaded = true;
        bool exists{};
        if (!direct(exists))
        {
          // A first launch can create the mod profile after the menu.
          loaded = false;
          return;
        }
        Cards restored;
        if (!read(last) || (!last.empty() && (!unpack(last, restored) || pack(restored) != last)))
        {
          disabled = true;
          return;
        }
        if (classicPreview(restored))
        {
          restored.emplace("bwc_m14classic", "0");
          restored.emplace("bwc_m21classic", "0");
        }
        if (value("bwa_connected") != "1")
          for (const auto& [key, val] : restored)
            if (value(key).empty()) Game::Dvar_SetFromStringByName(key.c_str(), val.c_str());
      }

      static unsigned int checked = 0;
      const auto now = static_cast<unsigned int>(Game::Sys_Milliseconds());
      // A confirmed change to the trio can be followed immediately by Quit.
      // Poll only its dirty flag on ordinary frames.
      static bool wasPending = false;
      const bool draft = value("bwg_dirty") == "1";
      if (now - checked < 200 && draft == wasPending) return;
      wasPending = draft;
      checked = now;
      if (value("bwa_connected") == "1" && value("bwh_ready") != "1") return;
      Cards snapshot;
      if (!capture(snapshot) || snapshot.empty()) return;
      auto data = pack(snapshot);
      if (data == last || !complete(snapshot)) return;
      if (write(last, data)) last = std::move(data);
      else disabled = true;
    }
  }

  void init()
  {
    Scheduler::Loop([]()
    {
      if (!Game::uiContext || !Game::clientUIActives) return;
      update();
    }, Scheduler::Pipeline::MAIN);
  }
}
