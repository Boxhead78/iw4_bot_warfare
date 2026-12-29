// An active intermission scoreboard processes wheel and page keys before
// the popup's list handlers. Let the focused IW4 list process its own key
// exactly once. Keep key-up, console, chat and normal match input intact.
namespace MatchList
{
  static bool handle(int localClientNum, int key, int down)
  {
    if (!down || localClientNum != 0) return false;
    switch (key)
    {
    case Game::K_MWHEELDOWN: case Game::K_MWHEELUP:
    case Game::K_PGDN: case Game::K_PGUP:
    case Game::K_HOME: case Game::K_END:
      break;
    default:
      return false;
    }

    if (!Game::clientUIActives || Game::clientUIActives[0].keyCatchers != Game::KEYCATCH_UI ||
        Game::CL_GetLocalClientConnectionState(0) != Game::CA_ACTIVE || !Game::cgArray ||
        !Game::cgArray[0].snap || Game::cgArray[0].predictedPlayerState.pm_type != Game::PM_INTERMISSION)
      return false;
    const auto* fs = *Game::fs_gameDirVar;
    const auto* game = fs ? fs->current.string : nullptr;
    if (!game || (_stricmp(game, "mods/mp_bots") && _stricmp(game, "mods\\mp_bots"))) return false;

    auto* ui = Game::uiContext;
    if (!ui || ui->openMenuCount < 2 || ui->openMenuCount > 16) return false;
    const auto* menu = Game::Menu_GetFocused(ui);
    if (!menu || menu != ui->menuStack[ui->openMenuCount - 1] || !menu->window.name ||
        !std::string_view(menu->window.name).starts_with("bw_") || !menu->items) return false;
    bool board = false;
    for (int i = 0; i + 1 < ui->openMenuCount; ++i)
    {
      const auto* parent = ui->menuStack[i];
      if (parent && parent->window.name && std::string_view(parent->window.name) == "bw_intermission")
        board = true;
    }
    if (!board) return false;
    constexpr int focus = 2, visible = 4;
    for (int i = 0; i < menu->itemCount; ++i)
    {
      const auto* item = menu->items[i];
      if (!item || item->type != 6 || !item->window.name ||
          (item->window.dynamicFlags[0] & (focus | visible)) != (focus | visible) ||
          !std::string_view(item->window.name).starts_with("bw_key_")) continue;
      for (auto k = menu->onKey; k; k = k->next)
      {
        if (k->key != key || !k->action || k->action->eventHandlerCount <= 0) continue;
        Game::UI_KeyEvent(localClientNum, key, down);
        return true;
      }
    }
    return false;
  }
}
