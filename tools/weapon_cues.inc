      const auto slot = static_cast<unsigned short>(Game::SL_GetString(text, 4));
      // Raw weapons stay cached after the loader releases its strings.
      // Keep one reference per local cue for the lifetime of that cache.
      // Reusing an alias on another variant or map must not add another.
      const std::string_view key(text);
      if (slot && (key.size() == 9 || (key.size() == 10 && key[6] != '0'))
          && key.starts_with("bw_cf_") && key.find_first_not_of("0123456789", 6) == std::string_view::npos)
      {
        static std::array<std::atomic<unsigned short>, 10000> retained{};
        unsigned index = 0;
        for (const char digit : key.substr(6))
          index = index * 10 + static_cast<unsigned>(digit - '0');
        if (retained[index].exchange(slot, std::memory_order_relaxed) != slot)
          Game::SL_AddRefToString(slot);
      }
      return slot;
