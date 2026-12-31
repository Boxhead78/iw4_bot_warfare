"""Build the two menu shaders and the runtime include for private IW4x."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

HEADER = "Components/Modules/Briefing.inc"
SHA = "a1c7ccd05b5319b62044f4c48876d56d37a8eecd7cf3d63deaa91a1c10d130d2"
STAGES = {
    "start": ("LandingProgram", "d365dc85dec477eb4acc4a7c40056cdb50c3fdc0f21751faf366fcacb72628df"),
    "orbit": ("OrbitProgram", "b01a6d12d7f5b1c9b87316f993b5ecc278d50fac699a161a55e7a34d69a50e69"),
}


def embed(entry, data):
    label, expected = STAGES[entry]
    if (
        len(data) % 4
        or data[:4] != b"\x00\x03\xff\xff"
        or data[-4:] != b"\xff\xff\x00\x00"
        or sha256(data).hexdigest() != expected
    ):
        raise ValueError(f"Different {entry} shader output. Check compiler and sources.")
    values = struct.unpack(f"<{len(data) // 4}I", data)
    lines = ["static unsigned int " + label + "[] = {"]
    for i in range(0, len(values), 10):
        lines.append("  " + ", ".join("0x%08xu" % w for w in values[i : i + 10]) + ",")
    return "\n".join(lines) + "\n};\n"


def compile_header(parent, fxc=None):
    if fxc is None:
        fxc = shutil.which("fxc.exe")
    if not fxc or not Path(fxc).is_file():
        raise ValueError("Provide the path to the Windows SDK shader compiler with --fxc")
    fxc = Path(fxc).resolve(strict=True)
    source = Path(__file__).with_name("frontend.hlsl").resolve(strict=True)
    code = Path(__file__).with_name("frontend.inc").read_bytes().replace(b"\r\n", b"\n")
    programs = []
    with tempfile.TemporaryDirectory(prefix="menu-shaders-", dir=parent) as tmp:
        for entry in STAGES:
            out = Path(tmp) / (entry + ".bin")
            subprocess.run(
                [fxc, "/nologo", "/T", "ps_3_0", "/E", entry, "/O3", "/Fo", out, source], cwd=tmp, check=True
            )
            programs.append(embed(entry, out.read_bytes()))
    data = ("".join(programs) + "\n").encode("ascii") + code
    if sha256(data).hexdigest() != SHA:
        raise ValueError("Unexpected client menu implementation")
    return data



# Keep an old class preview readable when the optional launchers and
# special secondaries are present. This list only permits their IDs in
# local drafts. The game server still checks its installed inventory.
LEGACY_SPECIAL = frozenset("law72 strela chinalake ballistic crossbow smaw fhj18 m320 xm25".split())
SPECIAL_SECONDARY = LEGACY_SPECIAL | {"crossbow3"}
SPECIAL_PRIMARY = frozenset({"ashield"})
# Distinct mesh selections share the parent unlock and progress. They
# are valid class values but must not lengthen the stored progress block.
SECONDARY_FORMS = frozenset({"smaw2", "knife2"})


def classic_slots(active):
    """Include native CAC rows even if they have no entry in the extra weapon menu."""
    import arsenal_menu
    import arsenal_secondaries
    import classic_rules

    slots = {"primary": {"riotshield"}, "secondary": set(arsenal_secondaries.NATIVE.split())}
    for family, (native, additions) in arsenal_menu.CATEGORIES.items():
        slot = slots[family.rsplit("_", 1)[1]]
        slot.update(native.split())
        slot.update(additions.split())
    slots["secondary"].update(classic_rules.SIDES)
    primary = slots["primary"] & active
    secondary = slots["secondary"] & active
    if primary & secondary or primary | secondary != active:
        raise ValueError("Classic lobby slots disagree with the active weapon list")
    # This selectable appearance shares the unlock and counters of ballistic.
    if "ballistic" in secondary:
        secondary.add("knife2")
    return sorted(primary), sorted(secondary)


def preview_schema(*, classic=False):
    """Only copy menu keys and server-approved identifiers. No free text."""
    import arsenal_menu
    _, weapons, parts, ranks, series, _ = arsenal_menu.catalog()
    groups = {
        "PRIMARY": sorted((set(weapons) - arsenal_menu.SECONDARY) | SPECIAL_PRIMARY),
        "SECONDARY": sorted(arsenal_menu.SECONDARY | SPECIAL_SECONDARY | SECONDARY_FORMS),
        "PART": sorted(set(parts) - {"none"}),
        "REWARD": sorted(series),
        "PAID": sorted(arsenal_menu.PAID),
        "EXPERT": sorted(set(ranks) - arsenal_menu.SECONDARY),
        "FIREARMS": sorted(set(ranks) | SPECIAL_SECONDARY | SPECIAL_PRIMARY),
        "OPTIONAL_PROGRESS": sorted(LEGACY_SPECIAL),
        "OPTIONAL_EXTENSION": sorted((SPECIAL_SECONDARY - LEGACY_SPECIAL) | SPECIAL_PRIMARY),
    }
    if classic:
        import classic_rules as rules
        active = set(rules.RANKS)
        primary, secondary = classic_slots(active)
        ledger = (set(ranks) & active) | set(rules.TIERS)
        sides = set(rules.SIDES)
        groups.update(
            PRIMARY=primary, SECONDARY=secondary,
            REWARD=sorted(rules.KILLS), PAID=sorted(rules.PAID),
            EXPERT=sorted(ledger - arsenal_menu.SECONDARY),
            FIREARMS=sorted(ledger | sides),
            OPTIONAL_PROGRESS=sorted(LEGACY_SPECIAL & sides),
            OPTIONAL_EXTENSION=sorted(sides - LEGACY_SPECIAL),
        )
    source = Path(__file__).with_name("lobby.inc").read_bytes().replace(b"\r\n", b"\n").decode("ascii")
    for group, names in groups.items():
        if not names or not all(n.isascii() and n.replace("_", "").isalnum() and len(n) <= 32 for n in names):
            raise ValueError(f"Unknown lobby key in {group}")
        token = f"@{group}@"
        if source.count(token) != 1:
            raise ValueError(f"Missing lobby group {group}")
        source = source.replace(token, ", ".join(f'"{key}"' for key in names))
    return source.strip()



def extension(name):
    return Path(__file__).with_name(name).read_text(encoding="ascii").rstrip()


def patch_client(data, replacements):
    for before, after in replacements:
        if data.count(before.encode("ascii")) != 1:
            raise ValueError(f"Unrecognized IW4x integration point: {before[:32]}")
        data = data.replace(before.encode("ascii"), after.encode("ascii"))
    return data


def rotation(data):
    """Keep long plans in dedicated-server memory and honor native overrides."""
    include = '#include "Party.hpp"'
    load = "    LoadMapRotation();"
    override = "      ApplyMapRotationCurrent(mapRotationCurrent);"
    reset = """      if (Dedicated::IsEnabled() && Game::Dvar_FindVar("bwl_plan"))
      {
        Game::Dvar_SetFromStringByName("bwl_plan", "");
        Game::Dvar_SetFromStringByName("bwl_pick", "");
      }
"""
    return patch_client(data, [
        [include, include + "\n\n" + extension("rotation_pool.inc")],
        [load, extension("rotation_apply.inc") + "\n\n" + load],
        [override, reset + override],
    ])


def bots(data):
    ctor = "  Bots::Bots()\n  {"
    return patch_client(data, [
        ['#include "Bots.hpp"', '#include "Bots.hpp"\n#include "ClientCommand.hpp"'],
        [ctor, ctor + "\n" + extension("match_ballot.inc")],
        ["      BotDataIndex %= botNames.size();\n      const auto index = BotDataIndex++;",
         extension("match_identity.inc")],
    ])


def menu(data):
    headers = ('#include "OAT/Shim.hpp"\n#include "Briefing.inc"\n\n' + preview_schema()
               + "\n\n" + extension("matchroom.inc") + "\n\n" + extension("briefing_projection.inc")
               + "\n\n" + extension("intermission_art.inc") + "\n\n" + extension("port_lighting.inc")
               + "\n\n" + extension("scout_reports.inc") + "\n\n" + extension("scout_compass.inc"))
    unload = "    Game::menuDef_t* replacement = isRemoval ? nullptr : OverridenMenus[name];"
    return patch_client(data, [
        ['#include "OAT/Shim.hpp"', headers],
        [
            "      if (std::strcmp(menu->window.name, name) == 0)\n      {\n        return menu;",
            "      if (std::strcmp(menu->window.name, name) == 0)\n      {\n"
            "        // The text menu loader stores decodeEffect times but omits the enable flag.\n"
            "        if (menu->items && ((std::strcmp(name, \"bw_marks\") == 0 && menu->itemCount == 2) ||\n"
            "            (std::strcmp(name, \"bw_weaponlevel\") == 0 && menu->itemCount == 3)))\n"
            "        {\n"
            "          for (int line = 0; line < menu->itemCount; ++line)\n"
            "          {\n"
            "            auto* item = menu->items[line];\n"
            "            if (item && item->textExp && item->fxLetterTime > 0) item->decayActive = true;\n"
            "          }\n"
            "        }\n"
            "        return menu;",
        ],
        [
            "    if (Dedicated::IsEnabled()) return;",
            "    if (Dedicated::IsEnabled()) return;\n    FrontEnd::init();\n    LobbyCards::init();"
            "\n    MatchRoom::init();\n    IntermissionArt::init();"
        "\n    PortLighting::init();\n    ScoutReports::init();",
        ],
        [
            "      return std::move(f.getBuffer());",
            "      FrontEnd::adapt(file, f.getBuffer());\n      IntermissionArt::adapt(file, f.getBuffer());"
            "\n      return std::move(f.getBuffer());",
        ],
        [
            "      return Game::DB_FindXAssetHeader(Game::ASSET_TYPE_MATERIAL, name.data()).material;",
            "      if (auto* material = FrontEnd::find(name)) return material;\n"
            "      return Game::DB_FindXAssetHeader(Game::ASSET_TYPE_MATERIAL, name.data()).material;",
        ],
        [unload, unload + '\n    if (name == "connect") IntermissionArt::release(replacement);'],
        ["    CheckMenus();", '    FrontEnd::walk();\n    IntermissionArt::walk(OverridenMenus.contains("connect") ?'
         ' OverridenMenus.at("connect") : nullptr);\n    CheckMenus();'],
    ])


STARTUP = r"""    // A +set fs_game "" can have no registered dvar at this point.
    // Read the same startup commands as Com_StartupVariable, including
    // an empty token, and leave the actual setting to the native code.
    const auto explicitMod = []()
    {
      for (int i = 0; i < *Game::com_numConsoleLines; ++i)
      {
        Game::Cmd_TokenizeString(Game::com_consoleLines[i]);
        Command::ClientParams args;
        const bool chosen = args.size() >= 2 && !_stricmp(args[1], "fs_game")
          && (!_stricmp(args[0], "set") || !_stricmp(args[0], "seta"));
        Game::Cmd_EndTokenizedString();
        if (chosen) return true;
      }
      return false;
    };

    // Client-only initial default. Never reassert a mod during a filesystem
    // restart. Respect every command-line fs_game, including an empty one.
    static bool initial = true;
    if (std::exchange(initial, false) && !Dedicated::IsEnabled()
        && !Flags::HasFlag("iw4x_legacydemo") && !Game::Dvar_FindVar("fs_game")
        && !Game::Dvar_FindVar("fs_basepath") && !Game::Dvar_FindVar("fs_homepath")
        && !explicitMod())
    {
      std::ifstream file("userraw/briefing/start.txt");
      std::string mode;
      std::error_code ec;
      if (std::getline(file, mode) && mode == "mods/mp_bots"
          && std::filesystem::is_regular_file("mods/mp_bots/z_svr_bots.iwd", ec)
          && std::filesystem::is_regular_file("mods/mp_bots/bw_arsenal.iwd", ec)
          && std::filesystem::is_regular_file("mods/mp_bots/bw_assets.iwd", ec)
          && std::filesystem::is_regular_file("mods/mp_bots/mod.ff", ec))
        Game::Dvar_SetCommand("fs_game", "mods/mp_bots");
    }
"""


def startup(data):
    marker = b'    Com_StartupVariable("fs_game");'
    if data.count(marker) != 1 or b"userraw/briefing/start.txt" in data:
        raise ValueError("Unrecognized IW4x initial mod selection")
    return data.replace(marker, marker + b"\n\n" + STARTUP.encode("ascii"))


CONNECT_WAIT = r"""    // With +connect the ten-second storage request can expire before
    // IW4 has loaded the mod that owns the requested profile. Delay the
    // connection, leaving the existing read, timeout and validation intact.
    static std::optional<std::pair<Network::Address, bool>> opening;
    const auto botProfile = []()
    {
      const auto* variable = *Game::fs_gameDirVar;
      const auto* game = variable ? variable->current.string : nullptr;
      return game && (!_stricmp(game, "mods/mp_bots") || !_stricmp(game, "mods\\mp_bots"));
    };
    const auto loaded = []()
    {
      return FastFiles::Ready() && FastFiles::ModZoneIndex() >= 0 &&
             Game::uiContext && Game::uiContext->openMenuCount > 0;
    };
    if (opening)
    {
      opening = std::make_pair(target, downloadOnly);
      return;
    }
    if (botProfile() && !Game::LiveStorage_DoWeHaveStats(0) && !loaded())
    {
      opening = std::make_pair(target, downloadOnly);
      Scheduler::Schedule([botProfile, loaded, start = unsigned(Game::Sys_Milliseconds())]
      {
        if (!botProfile())
        {
          opening.reset();
          return true;
        }
        if (!loaded())
        {
          if (unsigned(Game::Sys_Milliseconds()) - start <= 60'000u)
            return false;
          opening.reset();
          ConnectError("Unable to read your stats.");
          return true;
        }
        const auto choice = *opening;
        opening.reset();
        Connect(choice.first, choice.second);
        return true;
      }, Scheduler::Pipeline::MAIN);
      return;
    }

"""

REPLAY_DISPLAY = r"""    // A spectator can still have IW4's team scoreboard over the last
    // shot. Suppress both the painted rows and the separate modal header
    // only during archived playback with the summary explicitly closed.
    const auto* cg = Game::cgArray;
    const auto* variable = *Game::fs_gameDirVar;
    const auto* game = variable ? variable->current.string : nullptr;
    // The match lobby takes over from the intermission scoreboard after
    // the replay and results. Do not let a scores key release replace it.
    if (localClientNum == 0 && cg && cg->snap &&
        cg->predictedPlayerState.pm_type == Game::PM_INTERMISSION &&
        game && (!_stricmp(game, "mods/mp_bots") || !_stricmp(game, "mods\\mp_bots")) &&
        Game::Dvar_FindVar("bwl_active") && std::string_view(Game::Dvar_GetVariantString("bwl_active")) == "1")
    {
      ScoreboardDrawn = false;
      return 0;
    }
    if (cg && cg->predictedPlayerState.deltaTime > 0 &&
        (cg->predictedPlayerState.otherFlags & Game::POF_FOLLOW) &&
        unsigned(cg->predictedPlayerState.killCamClientNum) < 18 &&
        game && (!_stricmp(game, "mods/mp_bots") || !_stricmp(game, "mods\\mp_bots")))
    {
      const auto* playing = Game::Dvar_GetVariantString("bw_final_view");
      const bool finalView = playing && !_stricmp(playing, "1");
      const auto* summary = Game::Dvar_GetVariantString("ui_opensummary");
      if (finalView && summary && !_stricmp(summary, "0"))
      {
        if (auto* ui = Game::uiContext; ui && ui->openMenuCount > 0 && ui->openMenuCount <= 16)
        {
          auto* menu = ui->menuStack[ui->openMenuCount - 1];
          if (menu && menu->window.name && !_stricmp(menu->window.name, "scoreboard"))
          {
            Game::Menus_CloseRequest(ui, menu);
          }
        }
        ScoreboardDrawn = false;
        return 0;
      }
    }
"""


def insert_before(data, marker, extra):
    code = extra.encode("ascii")
    if data.count(marker) != 1 or code in data:
        raise ValueError("Unrecognized or already updated IW4x client source")
    return data.replace(marker, code + marker)


def connect(data):
    return insert_before(data, b"    // We send our stats to the server while connecting", CONNECT_WAIT)


def scoreboard(data):
    return insert_before(data, b"    const auto r = Utils::Hook::Call<int(int)>(0x1400E3F20)(localClientNum);", REPLAY_DISPLAY)
