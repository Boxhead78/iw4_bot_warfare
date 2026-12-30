"""Produce the matching private x64 inventory source changes for IW4x r5562.

Use a separate, clean upstream checkout. No binary or game files are fetched.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import subprocess

import iw4x_frontend

REVISION = "269806c267a97e4cf45728ab478a4d39e63f0f44"
EXECUTABLE = "76218b4965cb91de4577883effd77086dc6a51a7317e77275301a10b7b39bfde"
ORIGINALS = frozenset({
    "16d3252d9f974fd4a997d3921554d8a26b20bb1d266c6f1aed706dba4c4f611b",  # r5510
    "107f79604bd448cdab743fda361439d9ac1e9d8e5dc60056009c119c376f88d7",  # r5550
    "ed16e5ac936e5e489909b8d8ce6bdebf22c91b0caa37ae42caac567f33f1fdd0",  # r5562
})
# The module is local. A rebuild with a different compiler needs its own
# qualification. Never admit a test build with input simulation.
PREVIOUS = "1f53b53e54ed4ce35569d4d45c9e8111aa23c6457626477b237b03fa2e9ae1a0"
FRONTEND = "f2658233e936617c5ffabb6a55ea870c766311be884686d22c43ea6dbd3314c7"
MOTION = "8af21f89a4cff58d1abcc1061b3dcec70b4420efdcb9d55bc62dcf98fdc4e817"
MODEL_TABLES = "a63a488a7864bfb7dc6c96ab4b494174629a46caa89355e1e714f9ffc89b8f17"
PROFILE_CACHE = "27bd464dcb4bca83000b4ecfa2493697f5a4e855f5ae1cd54de81365e3b2eb99"
MATCH_LOBBY = "53928aba792175dc127e0bf5cbba133588a8ca7f4368b1bb62634f77edf8fdc0"
WEAPON_CUES = "975d81ea77574b8006da11bb460ab17f9eca3d0b8b73b69b19bcad5be1d9711c"
ROTATION = "3ab38a641ee048bc6d09beb304f94a7bd0dd7a5a9cc44fc59fabb2de6baa8601"
SERVICE_RECORD = "e97925d2e74b1ea9cf296b0048f019d2a6d6d0b45cd6a1558aaf9f016a20e5fd"
SCOUT_REPORTS = "83c913c504da1a4508e6a5e4e4c0ab0294cc9ee92e7d35ed774233816520f4b5"
BARREL_MOTION = "f337b173acb967726dafa944a1947efe74b8f53b24b7cd2b38eca428b9f1eee9"
REPLAY_MOTOR = "43f5caf443589ca212b6d5aa976804c6a0a889873e418e0fa366c3887a26ead6"
REMOTE_OPTICS = "20713f36802f29525c31a99925266853b1919809c9c693ac20105c826a21b14d"
RELEASE = "2da7bce12fd0e57f18143d78e1c45a7b44fd3bb9c7d4108711ffab951e061a33"
PROTOCOL = 0x429D
CAPACITY = 3072
MODULE = "iw4x.dll"
# Asset references use 16-bit indices. This is separate from the per-type
# limits and from the network representation of weapons and models.
ENTRY_CAPACITY = 61440
ENTRY_SOURCE = "Components/Modules/AssetHandler.cpp"
SOURCES = {
    ENTRY_SOURCE: (
        "04ab17ae170889ef8addde3fe40ebdbec58a6961725121c5badcd273ffb0d2b1",
        "1f5ac20e5765ad217fca466032d34e04b05fc211e792892b8aec341d06200fc1",
    ),
    "Components/Modules/ModelCache.hpp": (
        "a8b16b49f17949d291c665a2d8ccf7ac8b382a630284a51fd24d5043d9475e8f",
        "181f6c1ef7bcd0388954a629e7f4bc47614b265947dd27083284af6e1ad5e237",
    ),
    "Components/Modules/ModelCache.cpp": (
        "b77651dfffbd6bd3a3a7daa7ef2f38bb90301d1b652f2fc54f7f67829f891e47",
        "552b6a08c4d9f7ceb39859e5b6e32156b163c576107ea6c68ee1a002af235481",
    ),
    "Components/Modules/ConfigStrings.hpp": (
        "41ae220cbf2d5ad24a98a6d2d65650215e5fe2368b2ee3a7e33b271a43c19181",
        "530a41f77849b063411fc6881a0157143260e8ad8024a9ec015edfa45ba1dd5e",
    ),
    "Components/Modules/ConfigStrings.cpp": (
        "756539035b8b8a3d7536c50e118f9d7362497794131552cd9364c1202d95e5ca",
        "a6302a44af18d5f8dd62f8980d845bdb7ba78b766174de12a9e24e51cd9188a9",
    ),
    "Components/Modules/Console.cpp": (
        "47c7ead0cd7df6c280640d6267d186b336df5d09a12847f61becc5d299de3e07",
        "899beed7fc92709823c3c11e4e50744b53b0f606c93e4f5aba5d723e6e9c5c89",
    ),
    "Components/Modules/Party.cpp": (
        "5647c6f20815a7f1f031b9fce275c8ca1293ba1173063cc47319fa7377f44648",
        "c74877076fed26ca88e933d28cfd7f5aa60088503f1884ff0acb6efe66ea7164",
    ),
    "Components/Modules/Rumble.cpp": (
        "d1851f2a7f5d02f7bb59c94306600b3e1e6bfa44b62887c34128cb1e397b7483",
        "8d7ca1f0fe5b462e22a28b2b93d9c3d2c28bdcdff22de292ec40daa67b74d855",
    ),
    "Components/Modules/Debug.cpp": (
        "61b51606685c088f2918ace3659623ac48b6ad916ade40cd0ec6ab1bdc56ff22",
        "4829cf5462bb065d473df1c3f569602a3f068635888a887d195962d65bc46bfb",
    ),
    "Components/Modules/FileSystem.cpp": (
        "9c7cb9222e383a0ac2bea873090204d85756fe7979c762634d6e8f373ad05a9f",
        "10a9e86e33878847e3c68333ec28e25e8e53d2960092eed0027957811f18ec62",
    ),
    "Components/Modules/Bots.cpp": (
        "12d8ecf484d732b5454d28ed88461e40780c70a0818f90340842bcaf4afcaffd",
        "bca52a3841f83d34aa0626b02d64b4a1ecff2f838eec90d2ae60ff251dffdccd",
    ),
    "Components/Modules/MapRotation.cpp": (
        "2c0169f79a7509b9dfd9163e8018b8cc37affea7f1b243242d1126d2a3b99b82",
        "2117759efff2749125bca1097d5ec30734e0beccd1d118127a2d9f70bdc4bd2c",
    ),
    "Components/Modules/Menus.cpp": (
        "79a592ec9ee81eb3cce1a4082126c98096123d236ae2e97fc45dc665cdfc9400",
        "9372a3f4e566273372d9f020ba1b8aae73b23c1e1a599a25457c11b284f380e5",
    ),
    "Components/Modules/Weapon.cpp": (
        "1419d12371d4b452032f8eee4b07a45d6c098ee2556e20f94de5ca9c685ae7cd",
        "92e6206dc4a74befa7aef1d424f56af94d1990f6f0da98468d296bbd0a24e76d",
    ),
    "Components/Modules/Weapon.hpp": (
        "d447253c78ac9e8f881acec79529ea8d6cd95bf971f28cad67c1855409aa95cc",
        "6fe7134dcd737883d6d8c37456d9de9f9dc2c489eba0f8733d070e390dd406e1",
    ),
    "Game/Structs.hpp": (
        "8859d716ff282f8a993a67e86571bd5dad3078b2885ef45f8a4aac5bb1e172e8",
        "d42ff96f31feec529b2e976ec6624a4ccd20ba9774563e2074cad4efa611001b",
    ),
}


MODEL_CAPACITY = 2304


def model_tables(name: str, data: bytes) -> bytes:
    """Give each possible model exactly one configstring in the paired build."""
    if name.endswith("ModelCache.hpp"):
        a = data.index(b"    // Double the limit")
        b = data.index(b"    static_assert(std::bit_width", a)
        return data[:a] + (
            b"    // The model search must stop at the end of the transmitted slots.\n"
            b"    // The independent weapon slots belong to a different index space.\n"
            b"    static const int G_MODELINDEX_LIMIT = " + str(MODEL_CAPACITY).encode("ascii") + b";\n"
            b"    static const int ADDITIONAL_GMODELS = G_MODELINDEX_LIMIT - BASE_GMODEL_COUNT;\n\n"
        ) + data[b:]
    if name.endswith("ModelCache.cpp"):
        a = data.index(b" Note that the loop that registers")
        b = data.index(b"    for (const Reference& r", a)
        data = data[:a] + (
            b" Both registration loops must reach the high slots on\n"
            b"    // initial connect as well as after a level change.\n"
        ) + data[b:]
        for base in (b"CachedModels", b"GameModels"):
            tail = base[:1].lower() + base[1:] + b" + (r.target - " + base + b")"
            data = data.replace(tail, tail + b" +\n"
                                b"                            (r.target == " + base +
                                b" + BaseModelsSize ? ADDITIONAL_GMODELS * sizeof(Game::XModel*) : 0)")
        # Scripted props have their own model field outside clientState.
        # Both endpoints must use the same width, including high indexes on
        # a level change. Keep the upstream legacy/demo early returns.
        marker = b"      static const std::unordered_set<std::string> fieldsToUpdate = {"
        if data.count(marker) != 1:
            raise ValueError("Unexpected client-state model table")
        data = data.replace(marker, (
            b"      static_assert(PROTOCOL == 0x429D);\n"
            b"      static_assert(offsetof(Game::entityState_s, lerp) + offsetof(Game::LerpEntityState, u) + 4 == 0x58);\n"
            b"      auto* mover = reinterpret_cast<Game::NetField*>(0x140393868);\n"
            b"      if (mover->offset != 0x58 || mover->bits != oldBitLength || !mover->name ||\n"
            b'          std::string_view(mover->name) != "lerp.u.scriptMover.xModelIndex")\n'
            b'        throw std::runtime_error("Unexpected IW4x script model field");\n'
            b"      Utils::Hook::Set(&mover->bits, newBitLength);\n\n" + marker
        ))
        return data
    if name.endswith("ConfigStrings.hpp"):
        a = data.index(b"    // Our configstrings")
        b = data.index(b"    static const int BASEGAME_MAX_CONFIGSTRINGS", a)
        data = data[:a] + b"    // Private paired protocol. Ranges below have inclusive last indexes.\n" + data[b:]
        data = data.replace(b"EXTRA_MODELCACHE_FIRST + ModelCache::ADDITIONAL_GMODELS;",
                            b"EXTRA_MODELCACHE_FIRST + ModelCache::ADDITIONAL_GMODELS - 1;")
        marker = b"    static_assert(EXTRA_WEAPONS_LAST >"
        return data.replace(marker, (
            b"    static_assert(Game::CS_MODELS_LAST - Game::CS_MODELS + 1 == ModelCache::BASE_GMODEL_COUNT);\n"
            b"    static_assert(EXTRA_MODELCACHE_LAST - EXTRA_MODELCACHE_FIRST + 1 + ModelCache::BASE_GMODEL_COUNT\n"
            b"                  == ModelCache::G_MODELINDEX_LIMIT);\n"
            b"    static_assert(RUMBLE_LAST + 1 == MAX_CONFIGSTRINGS);\n"
            + marker
        ))
    if name.endswith("ConfigStrings.cpp"):
        a = data.index(b"    // Note that RUMBLE_LAST")
        b = data.index(b"\n  }", a)
        return data[:a] + b"    return index >= 0 && index < RUMBLE_CONFIGSTRINGS_COUNT;" + data[b:]
    raise ValueError(f"Unknown table source: {name}")


def snippet(name: str) -> bytes:
    return Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n").rstrip()


def render(name: str, original: bytes) -> bytes:
    """Check normalized input AND output. Retain the checkout line endings."""
    before, after = SOURCES[name]
    data = original.replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != before:
        raise ValueError(f"Unexpected IW4x source revision in {name}")
    if name.endswith(("ModelCache.cpp", "ModelCache.hpp", "ConfigStrings.cpp", "ConfigStrings.hpp")):
        data = model_tables(name, data)
    elif name == ENTRY_SOURCE:
        if not 49332 < ENTRY_CAPACITY < 65535:
            raise ValueError("Invalid asset entry capacity")
        # Use IW4x's existing allocator. Its free list and final element
        # are both derived from this constant.
        data = data.replace(b"constexpr size_t count = 49332;",
                            f"constexpr size_t count = {ENTRY_CAPACITY};".encode("ascii"))
    elif name.endswith("FileSystem.cpp"):
        data = iw4x_frontend.startup(data)
    elif name.endswith("Console.cpp"):
        marker = b"bool Console_CL_ConsoleKeyEvent(int localClientNum, int key, int down)"
        data = data.replace(marker, snippet("match_list.inc") + b"\n\n" + marker)
        data = data.replace(b"  return Game::CL_ConsoleKeyEvent(localClientNum, key, down);",
                            b"  return Game::CL_ConsoleKeyEvent(localClientNum, key, down) ||\n"
                            b"         MatchList::handle(localClientNum, key, down);")
    elif name.endswith("Party.cpp"):
        data = iw4x_frontend.connect(data)
    elif name.endswith("Rumble.cpp"):
        # The existing receiver callback runs after the camera update and
        # before the renderer consumes the current frame's view definition.
        lens = snippet("operator_camera.inc") + b"\n\n" + snippet("remote_optics.inc")
        method = b"  void Rumble::CG_SetRumbleReceiver()"
        finish = b"    // R_EndDobjScene"
        data = data.replace(method, lens + b"\n\n" + method)
        data = data.replace(finish, b"    FrameRemoteLens(localClientIndex);\n\n" + finish)
        # A replicated player can acquire a fresh weapon model while
        # snapshots are processed. Set its joint poses after that refresh
        # and before IW4 computes the firing tags for the current frame.
        extra = Path(__file__).with_name("equipment.inc").read_bytes().replace(b"\r\n", b"\n").rstrip()
        begin = b"  // Note that on x64 CG_UpdateEntInfo()"
        draw = b"  int Rumble::CG_UpdateEntInfo_Hk(int localClientNum)\n  {"
        data = data.replace(begin, extra + b"\n\n" + begin)
        data = data.replace(draw, draw + b"\n    Presentation::update(localClientNum);")
        event = b"  void Rumble::CG_EntityEvent_Hk("
        forward = b"    Utils::Hook::Call<void(int, Game::centity_s*, int, bool)>(0x1400ACF79)"
        data = data.replace(event, snippet("world_reload.inc") + b"\n\n" + event)
        data = data.replace(forward,
                            b"    const WorldReload::Event reload(localClientNum, cent, event, isPlayerView);\n" +
                            forward)
    elif name.endswith("Debug.cpp"):
        data = iw4x_frontend.scoreboard(data)
        marker = b"  // And then CG_AddLagometerFrameInfo()"
        head = b'#include "Debug.hpp"'
        data = data.replace(head, head + b'\n#include "Localization.hpp"')
        additions = b"\n\n".join(snippet(n) for n in (
            "operator_camera.inc", "operator_panels.inc", "operator_prompts.inc",
            "replay_labels.inc", "replay_motor.inc",
        ))
        data = data.replace(marker, additions + b"\n\n" + marker)
        tick = b"    Game::CG_AddLagometerFrameInfo(&Game::cgArray[localClientNum]);"
        view = (b"\n    if (localClientNum == 0)\n    {\n"
                b"      const bool flight = OperatorCamera::linked(localClientNum);\n"
                b"      OperatorPanels::update(flight);\n"
                b"      ReplayLabels::update(localClientNum, flight);\n    }\n")
        audio = b"    ReplayMotor::update(localClientNum, *reinterpret_cast<Game::snd_local_t*>(0x1465143B0));"
        data = data.replace(tick, tick + view + audio)
        start = b"    Events::OnDvarInit(CL_InitDebugDvars);"
        reset = b"OperatorPanels::update(false); ReplayLabels::restore();"
        data = data.replace(start, start + b"\n    Events::OnCLDisconnected([](bool) { " + reset + b" });"
                            b"\n    Events::OnCGameInit([]() { " + reset + b" OperatorPrompts::select(); });")
    elif name.endswith("Bots.cpp"):
        data = iw4x_frontend.bots(data)
    elif name.endswith("MapRotation.cpp"):
        data = iw4x_frontend.rotation(data)
    elif name.endswith("Menus.cpp"):
        data = iw4x_frontend.menu(data)
    elif name.endswith("Weapon.cpp"):
        source = b"      return static_cast<unsigned short>(Game::SL_GetString(text, 4));"
        cues = Path(__file__).with_name("weapon_cues.inc").read_bytes().replace(b"\r\n", b"\n")
        data = data.replace(source, cues.rstrip())
        shot = Path(__file__).with_name("weapon_fire.inc").read_bytes().replace(b"\r\n", b"\n").rstrip()
        scope = b"namespace Components\n{"
        art = Path(__file__).with_name("weapon_art.inc").read_bytes().replace(b"\r\n", b"\n").rstrip()
        head = b'#include "Weapon.hpp"'
        data = data.replace(head, head + b'\n#include "AssetHandler.hpp"\n#include "FastFiles.hpp"')
        setup = b"  Weapon::Weapon()\n  {"
        data = data.replace(setup, setup + b"\n    WeaponArt::install();")
        data = data.replace(scope, scope + b"\n" + art + b"\n" + shot + b"\n")
        ready = b"      FixRawWeaponRumbles(weapon->weapon, header.weapon);"
        data = data.replace(ready, ready + b"\n      ProfileFire::repair(name, weapon->weapon);")
        extra = Path(__file__).with_name("inventory.inc").read_bytes().replace(b"\r\n", b"\n")
        data = data.replace(b"  void Weapon::PatchLimit()", extra.rstrip() + b"\n\n  void Weapon::PatchLimit()")
        data = data.replace(b"      PatchLimit();\n",
                            b'      PatchLimit();\n      if (!Flags::HasFlag("iw4x_legacydemo"))\n'
                            b'        ExtendInventoryFormat();\n')
    elif name.endswith("Weapon.hpp"):
        data = data.replace(b"WEAPON_LIMIT = 2400;", f"WEAPON_LIMIT = {CAPACITY};".encode("ascii"))
    else:
        data = data.replace(b"#define PROTOCOL 0x99", f"#define PROTOCOL 0x{PROTOCOL:X}".encode("ascii"))
    if sha256(data).hexdigest() != after:
        raise ValueError(f"Unexpected inventory implementation in {name}")
    return data.replace(b"\n", b"\r\n") if b"\r\n" in original else data


def prepare_source(checkout: Path, fxc: Path | None = None):
    root = checkout.resolve(strict=True)

    def git(*args):
        return subprocess.check_output(["git", "-C", str(root), *args]).decode("utf-8").strip()

    if (git("rev-parse", "HEAD") != REVISION or git("status", "--porcelain")
            or Path(git("rev-parse", "--show-toplevel")).resolve() != root):
        raise ValueError("Provide a clean checkout of the pinned IW4x revision")
    writes = {}
    for name in SOURCES:
        path = root / "src" / name
        if path.resolve(strict=True) != path or path.stat().st_nlink != 1:
            raise ValueError("Use direct, independent source files")
        writes[path] = render(name, path.read_bytes())
    include = root / "src" / iw4x_frontend.HEADER
    if include.resolve() != include or include.exists() or include.is_symlink():
        raise ValueError("Provide a clean checkout without a menu include")
    header = iw4x_frontend.compile_header(root, fxc)
    with include.open("xb") as f:
        f.write(header)
    for path, data in writes.items():
        path.write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--fxc", type=Path, help="Path to Windows SDK fxc.exe for the menu shaders")
    flags = parser.parse_args()
    prepare_source(flags.checkout, flags.fxc)
