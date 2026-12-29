  // cgDC holds the live in-game menus. The corresponding assets in the
  // database can be different objects. Only suspend the on-foot panels.
  // Leave message, hit feedback, scoreboard and replay menus in place.
  namespace OperatorPanels
  {
    struct Panel
    {
      const char* name;
      Game::menuDef_t* menu = nullptr;
      Game::itemDef_s** items = nullptr;
      int count = 0;
    };

    static void update(const bool flying)
    {
      static bool changed = false;
      if (!flying && !changed) return;
      static Panel panels[] = {
        {"minimap_fullscreen"},
        {"weaponbar_hd"}, {"weaponbar_sd"}, {"dpad_hd"}, {"dpad_sd"},
        {"xpbar_hd"}, {"xpbar_sd"}, {"scorebar_hd"}, {"scorebar_sd"},
        {"perks_info_hd"}, {"perks_info_sd"}
      };
      auto* ui = Game::cgDC;
      if (!ui || ui->menuCount <= 0 || ui->menuCount > int(std::size(ui->Menus)))
      {
        for (auto& panel : panels) panel = { panel.name };
        changed = false;
        return;
      }
      for (int i = 0; i < ui->menuCount; ++i)
      {
        auto* menu = ui->Menus[i];
        if (!menu || !menu->window.name || !menu->items) continue;
        for (auto& panel : panels)
        {
          if (std::strcmp(menu->window.name, panel.name)) continue;
          if (flying && menu->itemCount > 0)
          {
            panel = { panel.name, menu, menu->items, menu->itemCount };
            menu->itemCount = 0;
          }
          // Look up current menus first. A restart can replace or free
          // an entire set. Never write via a pointer held across a load.
          else if (!flying && menu == panel.menu && menu->items == panel.items && !menu->itemCount)
          {
            menu->itemCount = panel.count;
          }
          break;
        }
      }
      if (!flying)
      {
        for (auto& panel : panels) panel = { panel.name };
      }
      changed = flying;
    }
  }
