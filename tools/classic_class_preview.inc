// Both routes use the unmodified localized class pages. Their stock footer,
// mouse hit areas, input hints and key handlers belong to the game.
namespace Components::MatchClasses
{
  namespace
  {
    // Hidden ballot rows lose focus while a popup is open. IW4 remembers
    // the cursor index, but a second click without mouse motion otherwise
    // has no focused target. Let IW4 select the returning row exactly once.
    void resumeBallot(Game::UiContext* ui)
    {
      static std::string_view origin;
      auto* page = ui && ui->openMenuCount > 0 && ui->openMenuCount <= 16
        ? Game::Menu_GetFocused(ui) : nullptr;
      if (!page || !page->window.name)
      {
        origin = {};
        return;
      }
      const std::string_view name = page->window.name;
      if (name == "cac_popup") origin = "bwl_class";
      if (name == "bw_loadouts" || name == "popup_callsign") origin = "bwl_streaks";
      if (name == "bw_barracks") origin = "bwl_barracks";
      if (name == "page_summary") origin = "button_summary";
      if (name != "bw_intermission" || origin.empty()) return;

      const auto expected = origin;
      origin = {};
      const int index = page->cursorItem[0];
      if (!page->items || index <= 0 || index >= page->itemCount) return;
      const auto* row = page->items[index];
      constexpr int visible = 4, focus = 2;
      if (!row || !row->window.name || row->window.name != expected ||
          !(row->window.dynamicFlags[0] & visible)) return;
      for (int i = 0; i < page->itemCount; ++i)
        if (page->items[i] && (page->items[i]->window.dynamicFlags[0] & focus)) return;
      page->cursorItem[0] = index - 1;
      Game::Menu_SetNextCursorItem(ui, page, 0);
    }

    const Game::menuDef_t* activePage(Game::UiContext* ui)
    {
      if (!ui || ui->openMenuCount < 3 || ui->openMenuCount > 16 || !LobbyCards::active()) return nullptr;
      const auto* focused = Game::Menu_GetFocused(ui);
      if (!focused || !focused->window.name) return nullptr;

      constexpr std::string_view path[] = { "cac_popup", "cac_popup_preview", "menu_cac_assault" };
      std::size_t next = 0;
      for (int i = 0; i < ui->openMenuCount && next < ARRAYSIZE(path); ++i)
      {
        const auto* page = ui->menuStack[i];
        if (page && page->window.name && page->window.name == path[next]) ++next;
      }
      if (next != ARRAYSIZE(path)) return nullptr;
      const std::string_view name = focused->window.name;
      if (name == "menu_cac_assault" || name == "bw_paint" || name.starts_with("bw_profile_fit_") ||
          name.starts_with("popup_primary_attachments") || name.starts_with("popup_secondary_attachments") ||
          (name.starts_with("popup_cac_") && !name.starts_with("popup_cac_defaultclasswarning_")))
        return focused;
      return nullptr;
    }
  }

  // Stock weapon, equipment and perk actions rebuild both preview slots from
  // the base class. Reapply the same read-only projection used when entering
  // the editor, once on return or on the way to attachments or camouflage.
  void refreshPreview()
  {
    auto* ui = Game::uiContext;
    static const Game::menuDef_t* last = nullptr;
    const auto* previous = last;
    last = activePage(ui);
    if (!previous || !last || previous == last || ui->openMenuCount >= 16) return;
    const std::string_view name = last->window.name;
    if (name != "menu_cac_assault" && !name.starts_with("popup_primary_attachments") &&
        !name.starts_with("popup_secondary_attachments") &&
        name != "popup_cac_primary_camo" && name != "popup_cac_secondary_camo") return;
    if (Game::Menus_FindByName(ui, "bw_editor_preview"))
      Game::Menus_OpenByName(ui, "bw_editor_preview");
  }
}
