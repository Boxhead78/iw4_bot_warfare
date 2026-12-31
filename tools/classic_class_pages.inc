// Keep the installed localized class, report and player pages available on a map.
// The front end registers them itself. A match builds a different UI list.
// Never replace one of the disk overrides (including the mixed gun lists).
if (allowStrayMenus && LobbyCards::active())
{
  auto* ui = Game::uiContext;
  if (ui && Game::Menus_FindByName(ui, "bw_class_editor"))
  {
    // The localized UI zone outlives the map. A map change can discard
    // the stack without running onClose on e.g. cac_popup_preview. IW4
    // still paints a visible window even when nothing owns its input.
    // Clear only the detached popups we import, never the active editor,
    // the regular changeclass page or any class data.
    const auto attach = [ui](Game::menuDef_t* page)
    {
      constexpr int focus = 2, visible = 4;
      if (ui->openMenuCount >= 0 && static_cast<std::size_t>(ui->openMenuCount) <= ARRAYSIZE(ui->menuStack) &&
          !Game::Menus_MenuIsInStack(ui, page))
        page->window.dynamicFlags[0] &= ~(focus | visible);
      ui->Menus[ui->menuCount++] = page;
    };
    constexpr const char* pages[] = {
      "cac_popup_preview", "menu_cac_assault", "pc_rename", "popup_cac_template",
      "popup_cac_defaultclasswarning_assault", "popup_cac_defaultclasswarning_spec_ops",
      "popup_cac_defaultclasswarning_heavy_gunner", "popup_cac_defaultclasswarning_demolitions",
      "popup_cac_defaultclasswarning_sniper", "popup_cac_weapon_secondary",
      "popup_primary_attachments", "popup_secondary_attachments",
      "popup_primary_attachments_bling", "popup_secondary_attachments_bling",
      "popup_cac_secondary_camo", "popup_cac_bling", "popup_cac_equipment", "popup_cac_extra",
      "popup_cac_perk1", "popup_cac_perk2", "popup_cac_perk3", "popup_cac_deathstreak",
      "menu_challenge_details", "menu_challenge_detail_popup", "popup_summary", "page_summary",
      "page_highlights", "page_progress", "page_scoreboard", "page_unlocks_weapons",
      "page_unlocks_emblems", "page_unlocks_features", "page_unlocks_perks", "page_unlocks_titles"
    };
    std::vector<Game::menuDef_t*> pending;
    const int base = Game::DB_GetZoneIndex("localized_ui_mp");
    const int patch = Game::DB_GetZoneIndex("iw4x_localized_ui_mp");
    bool complete = true;
    for (const auto* name : pages)
    {
      if (Game::Menus_FindByName(ui, name)) continue;
      const auto* entry = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_MENU, name);
      auto* page = entry ? entry->asset.header.menu : nullptr;
      const int zone = entry ? static_cast<unsigned char>(entry->zoneIndex) : 0;
      if (zone == 0 || (zone != base && zone != patch) || !page || !page->window.name ||
          _stricmp(page->window.name, name) || !page->items || page->itemCount < 1)
      {
        Logger::PrintError(Game::CON_CHANNEL_UI, "Missing class menu {}\n", name);
        complete = false;
        break;
      }
      pending.push_back(page);
    }
    if (complete && ui->menuCount >= 0 &&
        static_cast<std::size_t>(ui->menuCount) + pending.size() <= ARRAYSIZE(ui->Menus))
    {
      for (auto* page : pending) attach(page);
    }
    else if (complete)
    {
      Logger::PrintError(Game::CON_CHANNEL_UI, "Not enough UI slots for Create a Class\n");
    }

    // These are optional outside the intermission. Never lose class editing
    // just because a language or an IW4x patch lacks one of the child pages.
    constexpr const char* social[] = {
      "menu_playercard_title_popup", "menu_playercard_icon_popup", "callsign_popup_preview",
      "menu_challenges", "menu_records", "popup_challenge_weapon_primary",
      "popup_challenge_weapon_secondary", "popup_challenge_machinepistols_secondary",
      "popup_challenge_handgun_secondary"
    };
    for (const auto* name : social)
    {
      if (Game::Menus_FindByName(ui, name)) continue;
      const auto* entry = Game::DB_FindXAssetEntry(Game::ASSET_TYPE_MENU, name);
      auto* page = entry ? entry->asset.header.menu : nullptr;
      const int zone = entry ? static_cast<unsigned char>(entry->zoneIndex) : 0;
      if (zone <= 0 || (zone != base && zone != patch && zone != Game::DB_GetZoneIndex("patch_mp") &&
            zone != Game::DB_GetZoneIndex("iw4x_patch_mp")) ||
          !page || !page->window.name || _stricmp(page->window.name, name) || !page->items ||
          page->itemCount < 1 || ui->menuCount < 0 ||
          static_cast<std::size_t>(ui->menuCount) >= ARRAYSIZE(ui->Menus))
      {
        Logger::PrintError(Game::CON_CHANNEL_UI, "Missing lobby menu {}\n", name);
        continue;
      }
      attach(page);
    }
  }
}
