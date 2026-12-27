  // Private wire format for matching builds only. An ordinary IW4x client
  // must never interpret the longer snapshots as protocol 153.
  static void ExtendInventoryFormat()
  {
    constexpr uint32_t bits = 12;
    static_assert(PROTOCOL == 0x429B);
    static_assert(Weapon::WEAPON_LIMIT == 3072 && Weapon::WEAPON_LIMIT <= (1 << bits));
    static_assert(offsetof(Game::playerState_s, weaponsEquipped) == 0x220);
    static_assert(offsetof(Game::playerState_s, weapCommon) == 0x2A8);
    static_assert(offsetof(Game::usercmd_s, weapon) == 20);
    static_assert(offsetof(Game::usercmd_s, primaryWeaponForAltMode) == 22);
    static_assert(offsetof(Game::usercmd_s, offHandIndex) == 24);

    // Check names and offsets as well as the old size. Entity numbers,
    // unrelated array indexes and wider weapon fields stay unchanged.
    struct Slot
    {
      uintptr_t address;
      std::string_view name;
      intptr_t offset;
    };
    constexpr Slot slots[] = {
      {0x140394FD0, "weapCommon.weapon", 0x2B4},
      {0x140394FE8, "weapCommon.primaryWeaponForAltMode", 0x2B8},
      {0x140395120, "weapCommon.offHandIndex", 0x2A8},
      {0x140395768, "throwbackWeaponIndex", 0x40},
      {0x1403958B8, "actionSlotParam[0]", 0x460},
      {0x140395DC8, "actionSlotParam[1]", 0x464},
      {0x140395870, "actionSlotParam[2]", 0x468},
      {0x140395B88, "actionSlotParam[3]", 0x46C},
      {0x140395270, "cursorHint", 0x194},
      {0x140393F50, "index.item", 0x90}
    };
    for (const auto& slot : slots)
    {
      const auto* field = reinterpret_cast<const Game::NetField*>(slot.address);
      if (field->bits != 11 || field->offset != slot.offset || field->name != slot.name)
        throw std::runtime_error(std::format("Unexpected IW4x inventory field: {}", slot.name));
    }

    // Player state arrays have their own codec, separate from the table.
    // The reader has three inlined loops, one for each of the 15-slot arrays.
    constexpr uintptr_t loops[] = {0x140202B5F, 0x140202FE5, 0x140203478};
    for (const auto address : loops)
    {
      if (Utils::Hook::Get<std::uint32_t>(address) != 0x0BFB8341)
        throw std::runtime_error("Unexpected IW4x inventory reader");
    }
    for (const auto address : loops)
      Utils::Hook::Set<std::uint8_t>(address + 3, bits);

    // Accept only indexes within the actual pool even with a 12-bit field.
    constexpr uint32_t highest = Weapon::WEAPON_LIMIT - 1;
    Utils::Hook::Replace32(0x140202B68, 6, 2047, highest);
    Utils::Hook::Replace32(0x140203481, 6, 2047, highest);
    Utils::Hook::Replace32(0x1402072E1, 6, 11, bits); // clips
    Utils::Hook::Replace32(0x14020771F, 6, 11, bits); // equipped weapons
    Utils::Hook::Replace32(0x1402077F9, 6, 11, bits); // reserve ammo

    // The game writes weapon, off-hand and alternate primary in that order.
    // Use the stock width table and the same codec in each direction.
    constexpr uintptr_t readers[] = {0x140203C8F, 0x140203CBD, 0x140203CEB};
    constexpr uintptr_t writers[] = {0x140204819, 0x140204847, 0x140204875};
    for (const auto address : readers)
    {
      Utils::Hook::Replace32(address, 5, 11, bits);
      Utils::Hook::Displace(address + 13, 6, 0x14042350C, 0x140423510);
    }
    for (const auto address : writers)
      Utils::Hook::Replace32(address, 6, 11, bits);

    for (const auto& slot : slots)
      Utils::Hook::Set(&reinterpret_cast<Game::NetField*>(slot.address)->bits, static_cast<int>(bits));
  }
