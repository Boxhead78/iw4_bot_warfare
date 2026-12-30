#include "Controller.hpp"

// The PC picker normally borrows its footer from the main menu. During
// intermission that parent is the ballot, and the full-screen class editor
// has two conditional copies of a column-wide Back row of its own.
namespace Components::ClassFooter
{
  namespace
  {
    constexpr int visible = 4;
    constexpr int focus = 2;
    constexpr int decoration = 0x100000;
    constexpr float inset = 7.f, tail = 13.f, gap = 9.f, edge = 212.f;

    // Own the two menu instances registered on a map. Their localized text,
    // scripts and artwork stay resident in localized_ui_mp. Never write into
    // the zone's menus or the front end's item arrays.
    struct Page
    {
      Game::menuDef_t menu{};
      std::vector<Game::itemDef_s> items;
      std::vector<Game::itemDef_s*> rows;
      int first{};
      Game::itemDef_s keys[2]{};

      void bind(Game::menuDef_t& source, bool replace, const Game::itemDef_s& back)
      {
        menu = source;
        first = menu.itemCount - (replace ? 2 : 0);
        items.resize(menu.itemCount);
        rows.resize(first + 2);
        for (int i = 0; i < menu.itemCount; ++i)
        {
          items[i] = *source.items[i];
          items[i].parent = &menu;
          rows[i] = &items[i];
        }
        menu.items = rows.data();
        for (auto& key : keys)
        {
          key = {};
          key.parent = &menu;
          key.window = back.window;
          key.window.group = nullptr;
          key.window.name = &key == keys ? "bwl_back" : "bwl_select";
          key.window.staticFlags = decoration;
          key.window.dynamicFlags[0] = visible;
          key.fontEnum = back.fontEnum;
          key.textscale = back.textscale;
          key.textAlignMode = back.textAlignMode;
          key.textalignx = -tail;
          key.textStyle = back.textStyle;
        }
      }

      void show(bool enabled)
      {
        if (rows.empty()) return;
        menu.itemCount = enabled ? first + 2 : static_cast<int>(items.size());
        for (int i = first; i < menu.itemCount; ++i)
          rows[i] = enabled ? &keys[i - first] : &items[i];
      }
    };

    Page picker, editor;
    std::string selectText;

    // Stock weapon, equipment and perk actions rebuild both preview slots
    // from the base class. Reapply the same read-only projection used when
    // entering the editor, once on return or on the way to attachments.
    void restorePreview(Game::UiContext* ui, const Page* page)
    {
      static const Game::menuDef_t* last = nullptr;
      const auto* previous = last;
      last = page == &editor ? Game::Menu_GetFocused(ui) : nullptr;
      if (!previous || !last || previous == last || ui->openMenuCount >= 16) return;
      const std::string_view name = last->window.name;
      if (last != &editor.menu && !name.starts_with("popup_primary_attachments") &&
          !name.starts_with("popup_secondary_attachments") &&
          name != "popup_cac_primary_camo" && name != "popup_cac_secondary_camo") return;
      if (Game::Menus_FindByName(ui, "bw_editor_preview"))
        Game::Menus_OpenByName(ui, "bw_editor_preview");
    }

    Page* current(Game::UiContext* ui)
    {
      if (!ui || ui->openMenuCount < 2 || ui->openMenuCount > 16) return nullptr;
      auto* focused = Game::Menu_GetFocused(ui);
      if (!focused || !focused->window.name) return nullptr;
      bool lobby = false, preview = false, editing = false;
      for (int i = 0; i < ui->openMenuCount; ++i)
      {
        const auto* entry = ui->menuStack[i];
        if (!entry || !entry->window.name) continue;
        if (!std::strcmp(entry->window.name, "bw_intermission")) lobby = true;
        if (lobby && entry == &picker.menu) preview = true;
        if (preview && entry == &editor.menu) editing = true;
      }
      if (!preview) return nullptr;
      const std::string_view name = focused->window.name;
      if (!editing) return name == "cac_popup" ? &picker : nullptr;
      // Modal confirmations, renaming and challenge details own their keys.
      if (focused == &editor.menu || name == "bw_paint" || name.starts_with("bw_profile_fit_") ||
          name.starts_with("popup_primary_attachments") ||
          name.starts_with("popup_secondary_attachments") ||
          (name.starts_with("popup_cac_") && !name.starts_with("popup_cac_defaultclasswarning_")))
        return &editor;
      return nullptr;
    }

    bool over(const Game::UiContext& ui, Game::rectDef_s r)
    {
      const auto* placement = Game::ScrPlace_GetViewPlacement(0);
      if (!placement || !ui.isCursorVisible) return false;
      Game::ScrPlace_ApplyRect(placement, &r.x, &r.y, &r.w, &r.h, r.horzAlign, r.vertAlign);
      const float x = Game::ScrPlace_ApplyX(placement, ui.cursor.x, 4);
      const float y = Game::ScrPlace_ApplyY(placement, ui.cursor.y, 4);
      return x >= r.x && x < r.x + r.w && y >= r.y && y < r.y + r.h;
    }

    Game::itemDef_s* selection(const Game::menuDef_t& menu)
    {
      if (!menu.items) return nullptr;
      const auto index = menu.cursorItem[0];
      auto* row = index >= 0 && index < menu.itemCount ? menu.items[index] : nullptr;
      for (int i = 0; i < menu.itemCount; ++i)
      {
        auto* item = menu.items[i];
        if (item && (item->window.dynamicFlags[0] & focus)) return item;
      }
      if (!row || !(row->window.dynamicFlags[0] & visible)) return nullptr;
      if (row->action || !row->window.name) return row;
      // Scrolling lists keep the visible button and the keyboard action
      // separate. Only its exact partner owns the unlock and commit logic.
      constexpr std::string_view prefix = "bw_key_";
      for (int i = 0; i < menu.itemCount; ++i)
      {
        auto* item = menu.items[i];
        if (!item || item->type != Game::ITEM_TYPE_LISTBOX || !item->window.name) continue;
        const std::string_view name = item->window.name;
        if (name.starts_with(prefix) && name.substr(prefix.size()) == row->window.name) return item;
      }
      return nullptr;
    }
  }

  void prepare(std::vector<Game::menuDef_t*>& pages)
  {
    const auto find = [&](const char* name) {
      return std::find_if(pages.begin(), pages.end(), [&](const auto* p) {
        return !std::strcmp(p->window.name, name);
      });
    };
    auto list = find("cac_popup_preview"), edit = find("menu_cac_assault");
    if (list == pages.end() || edit == pages.end() || (*edit)->itemCount < 2) return;
    for (auto* p : {*list, *edit})
      for (int i = 0; i < p->itemCount; ++i)
        if (!p->items[i]) return;
    auto** last = (*edit)->items + (*edit)->itemCount - 2;
    for (const auto* item : {last[0], last[1]})
      if (!item->text || std::strcmp(item->text, "@PLATFORM_BACK_CAPS") ||
          item->type != Game::ITEM_TYPE_BUTTON || !item->window.background) return;
    picker.bind(**list, false, *last[0]);
    editor.bind(**edit, true, *last[0]);
    *list = &picker.menu;
    *edit = &editor.menu;
  }

  void update(Game::UiContext* ui)
  {
    auto* page = current(ui);
    picker.show(page == &picker);
    editor.show(page == &editor);
    restorePreview(ui, page);
    if (!page) return;

    const auto* force = Game::Dvar_FindVar("loc_forceEnglish");
    const int language = force && force->current.enabled ? Game::LANGUAGE_ENGLISH : Game::SEH_GetCurrentLanguage();
    if (language == Game::LANGUAGE_GERMAN) selectText = "AUSW\xC4HLEN";
    else if (language == Game::LANGUAGE_ENGLISH || language == Game::LANGUAGE_BRITISH) selectText = "SELECT";
    else selectText = Game::UI_SafeTranslateString("MENU_ACCEPT");
    if (const auto* glyph = Controller::PlatformString("PLATFORM_UI_SELECTBUTTON"))
      selectText.append("    ").append(glyph);
    else selectText += " ^0- ^3ENTER^7";

    // Match the native right edge and bottom safe-area anchor. Only the
    // lettering plus a small inset belongs to each button, never the gap.
    const auto& original = editor.items[editor.first];
    auto* placement = Game::ScrPlace_GetViewPlacement(0);
    auto* font = placement ? Game::UI_GetFontHandle(placement, original.fontEnum, original.textscale) : nullptr;
    if (!font) return;
    auto& keys = page->keys;
    keys[0].text = "@PLATFORM_BACK_CAPS";
    keys[1].text = selectText.c_str();
    const char* text[] = { Game::UI_SafeTranslateString(keys[0].text + 1), keys[1].text };
    const auto measure = [&](int i, float scale) {
      return static_cast<float>(Game::UI_TextWidth(text[i], 0, font, scale));
    };
    float scale = original.textscale;
    const float available = edge - 2.f * inset - tail - gap;
    const float total = measure(0, scale) + measure(1, scale);
    if (total > available) scale *= (available - 2.f) / total;
    float right = edge + tail;
    for (int i = 0; i < 2; ++i)
    {
      auto& key = keys[i];
      key.textscale = scale;
      const float width = inset + tail + measure(i, scale);
      key.window.rect = key.window.rectClient = {right - width, -20.f, width, 20.f, 1, 3};
      right -= width + gap;
      key.window.backColor[3] = over(*ui, key.window.rect) ? 1.f : 0.f;
    }
  }

  bool handle(Game::UiContext* ui, int key)
  {
    auto* page = current(ui);
    if (!page || page->rows[page->first] != &page->keys[0]) return false;
    auto* menu = Game::Menu_GetFocused(ui);
    if (key == Game::K_MOUSE1)
    {
      const auto& back = page->keys[0].window.rect;
      if (over(*ui, back))
      {
        Game::Menu_HandleKey(ui, menu, Game::K_ESCAPE, 1);
        return true;
      }
      if (!over(*ui, page->keys[1].window.rect))
      {
        // The space between the captions must not dismiss a popup via
        // outOfBoundsClick. Keep the usual behavior everywhere else.
        return over(*ui, {back.x - gap, back.y, gap, back.h, back.horzAlign, back.vertAlign});
      }
    }

    // Leaving the row clears the mouse focus bit but preserves cursorItem.
    // Send Enter through the actual menu so locks and the scrolling weapon
    // lists still use their own key and action handlers.
    auto* row = selection(*menu);
    if (!row || !row->action || (row->window.staticFlags & decoration) ||
        !(row->window.dynamicFlags[0] & visible)) return key == Game::K_MOUSE1;
    const bool restore = !(row->window.dynamicFlags[0] & focus);
    if (key != Game::K_MOUSE1 && !restore) return false;
    row->window.dynamicFlags[0] |= focus;
    Game::Menu_HandleKey(ui, menu, Game::K_ENTER, 1);
    if (restore) row->window.dynamicFlags[0] &= ~focus;
    return true;
  }
}
