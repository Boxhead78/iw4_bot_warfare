"""Menu integration, local input contracts and geographic table invariants."""

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import frontend_atlas as atlas
import frontend_local as local
import iw4x_frontend as rendering


class MapTest(unittest.TestCase):
    def test_island_lake_and_hole_do_not_leak_to_neighbors(self):
        def loop(size):
            return np.array(
                [[-size, -size], [-size, size], [size, size], [size, -size], [-size, -size]], dtype=float
            )

        grid = atlas.coverage([loop(6), loop(3), loop(1)], 360, 180)
        self.assertEqual(int(grid.sum()), 144 - 36 + 4)
        self.assertTrue(grid[90, 180] and grid[90, 185])
        self.assertFalse(grid[90, 182] or grid[90, 186])
        with self.assertRaises(ValueError):
            list(atlas.rings(b"broken"))

    def test_city_size_dateline_and_nearest_time_zone(self):
        settlements = [(179, 0, 500000, "west"), (179, 0, 5000, "smaller"), (-90, 0, 3000, "east")]
        points, halo, group = atlas.density(settlements, dict(west=1, east=2, smaller=3), w=120, h=60)
        self.assertGreater(points[30, 119], points[30, 30])
        self.assertGreater(points[30, 30], points[30, 65])
        self.assertEqual(points[30, 65], 0)
        self.assertGreater(halo[30, 0], halo[30, 8])
        self.assertEqual(group[30, -1], 1)
        self.assertEqual(group[30, 0], 1)
        self.assertEqual(group[30, 30], 2)

    def test_offsets_retain_quarter_hours_and_changes_to_the_minute(self):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)
        with patch.object(atlas, "ZoneInfo", return_value=timezone(timedelta(hours=5, minutes=45))):
            self.assertEqual(atlas.offsets("quarter", start, start + timedelta(days=9)), ((0, 151),))
        with patch.object(atlas, "ZoneInfo", return_value=timezone(timedelta(minutes=1))):
            with self.assertRaises(ValueError):
                atlas.offsets("fraction", start, start + timedelta(minutes=1))
        with patch.object(
            atlas,
            "offsets",
            side_effect=lambda name, source=None: ((0, 128), (185, 132)) if name != "c" else ((0, 124),),
        ):
            groups, events = atlas.schedules(["a", "b", "a", "c"])
        self.assertEqual(groups["a"], groups["b"])
        self.assertNotEqual(groups["b"], groups["c"])
        self.assertEqual(events, [(0, 0, 128), (0, 1, 124), (185, 0, 132)])


class LandingTest(unittest.TestCase):
    def test_preview_schema_excludes_command_keys_and_uses_the_installed_catalogue(self):
        import arsenal_menu
        source = rendering.preview_schema()
        for key in ("bwu_", "playerdata", "bw_sync", "scriptMenuResponse", "DVAR_ARCHIVE", "bwDeferred"):
            self.assertNotIn(key, source)
        for marker in ("PRIMARY", "SECONDARY", "PART", "REWARD", "PAID", "EXPERT"):
            self.assertNotIn(f"@{marker}@", source)
        for name in set(arsenal_menu.catalog()[1]) | set(arsenal_menu.catalog()[4]):
            self.assertIn(f'"{name}"', source)
        self.assertIn("CREATE_NEW", source)
        self.assertIn("FILE_ATTRIBUTE_REPARSE_POINT", source)
        self.assertIn("hard_link_count", source)
        self.assertIn('value("bwh_ready") != "1"', source)
        self.assertIn('value("bwg_dirty") == "1"', source)
        with patch.object(arsenal_menu, "PAID", {"unsafe key"}):
            with self.assertRaisesRegex(ValueError, "lobby key"):
                rendering.preview_schema()

    def test_optional_progress_and_weapon_slots_are_separate(self):
        source = rendering.preview_schema()
        expected = set("law72 strela chinalake ballistic crossbow smaw fhj18 m320 xm25".split())

        def identifiers(name):
            body = source.split(f"Names {name}{{", 1)[1].split("}", 1)[0]
            return {key.strip().strip('"') for key in body.split(",")}

        self.assertEqual(identifiers("extra"), expected)
        self.assertEqual(identifiers("additions"), {"crossbow3", "ashield"})
        forms = {"smaw2", "knife2"}
        self.assertTrue(forms <= identifiers("secondary"))
        for group in ("firearms", "primary", "parts", "expert", "rewards", "extra", "additions"):
            self.assertFalse(forms & identifiers(group))
        expected.add("crossbow3")
        for group in ("firearms", "primary"):
            self.assertIn("ashield", identifiers(group))
        for group in ("secondary", "parts", "expert", "rewards"):
            self.assertNotIn("ashield", identifiers(group))
        for group in ("firearms", "secondary"):
            self.assertTrue(expected <= identifiers(group))
        for group in ("primary", "parts", "expert", "rewards"):
            self.assertFalse(expected & identifiers(group))

    def test_gain_belongs_to_the_local_theme_only(self):
        src = Path(rendering.__file__).with_name("frontend.inc").read_text(encoding="ascii")
        step = src.split("void selectTrack()", 1)[1].split("bool loadTables()", 1)[0]
        self.assertIn('Game::ASSET_TYPE_SOUND,"music_mainmenu_mp"', step)
        self.assertIn("if(stream.name != local)", step)
        for group in ("Min", "Max"):
            field = "list->head->vol" + group
            before = "before" + group
            self.assertLess(step.index("if(stream.name != local)"), step.index(before + " = " + field))
            self.assertIn("std::min(" + before + " * 2.f, 1.f)", step)
            self.assertLess(step.index("if(stream.name == local)"), step.index(field + " = " + before))
        self.assertNotIn("snd_volume", step)

    def test_release_excludes_debug_input_and_clock_overrides(self):
        file = Path(rendering.__file__)
        driver = file.with_name("frontend.inc").read_text(encoding="ascii")
        shader = file.with_name("frontend.hlsl").read_text(encoding="ascii")
        for marker in ("BWSCENE", "bwTestUI", "bwDeferred", "bwuicheck", "demoPose", "snd_volume"):
            self.assertNotIn(marker, driver + shader)
        for marker in (
            "music_mainmenu_mp",
            "bw_frontend.wav",
            "OnDeviceRecoveryEnd",
            "mods/mp_bots",
            "briefing_orbit",
            "briefing_landing",
            "menu_xboxlive_privatelobby",
            "logo_cod2",
        ):
            self.assertIn(marker, driver)
        self.assertIn("clockAndLens.y + (cell.a*255.-128.)*.25", shader)
        self.assertEqual(set(rendering.STAGES), {"start", "orbit"})
        self.assertEqual(len(local.FILES), 5)
        self.assertEqual(
            sha256(local.CREDITS.encode()).hexdigest(), local.FILES["userraw/briefing/Credits.txt"]
        )
        self.assertIn("GeoNames", local.CREDITS)
        self.assertIn("creativecommons.org/licenses/by/4.0", local.CREDITS)
        self.assertIn("Natural Earth", local.CREDITS)

    def test_default_is_client_only_and_yields_to_explicit_and_later_choices(self):
        marker = b'    Com_StartupVariable("fs_game");'
        changed = rendering.startup(marker)
        self.assertTrue(changed.startswith(marker))
        for token in (
            "std::exchange(initial, false)",
            "!Dedicated::IsEnabled()",
            "!explicitMod()",
            "Game::Cmd_EndTokenizedString()",
            'Game::Dvar_FindVar("fs_game")',
            "userraw/briefing/start.txt",
            "mods/mp_bots/mod.ff",
            "mods/mp_bots/bw_assets.iwd",
            "mods/mp_bots/bw_arsenal.iwd",
            "mods/mp_bots/z_svr_bots.iwd",
        ):
            self.assertIn(token.encode(), changed)
        self.assertNotIn(b"BWSCENE", changed)
        self.assertEqual(changed.count(b"Game::Dvar_SetCommand"), 1)
        self.assertEqual(local.FILES["userraw/briefing/start.txt"], sha256(b"mods/mp_bots\n").hexdigest())
        for wrong in (b"", marker * 2, changed):
            with self.assertRaises(ValueError):
                rendering.startup(wrong)

    def test_loading_does_not_consume_the_connection_timeout(self):
        original = b"    // We send our stats to the server while connecting\n"
        patch = rendering.connect(original)
        self.assertIn(b"botProfile() && !Game::LiveStorage_DoWeHaveStats(0) && !loaded()", patch)
        self.assertIn(b"FastFiles::ModZoneIndex() >= 0", patch)
        self.assertIn(b"Game::uiContext->openMenuCount > 0", patch)
        self.assertIn(b"opening = std::make_pair(target, downloadOnly)", patch)
        self.assertIn(b"Connect(choice.first, choice.second);", patch)
        self.assertIn(b"if (!botProfile())", patch)
        self.assertEqual(patch.count(b"opening.reset();"), 3)
        self.assertNotIn(b"LiveStorage_ReadStats", patch)
        self.assertNotIn(b"BWJOIN", patch)
        self.assertTrue(patch.endswith(original))
        for bad in (patch, original * 2, b""):
            with self.assertRaises(ValueError):
                rendering.connect(bad)

    def test_round_replay_only_dismisses_the_native_scoreboard(self):
        marker = b"    const auto r = Utils::Hook::Call<int(int)>(0x1400E3F20)(localClientNum);\n"
        patch = rendering.scoreboard(marker)
        for condition in (b"POF_FOLLOW", b"deltaTime > 0", b"killCamClientNum",
                          b"ui_opensummary", b"bw_final_view", b"mods/mp_bots", b'"scoreboard"'):
            self.assertIn(condition, patch)
        self.assertIn(b"Menus_CloseRequest(ui, menu);", patch)
        self.assertNotIn(b"Menus_CloseAll", patch)
        self.assertNotIn(b"BWBOARD", patch)
        self.assertTrue(patch.endswith(marker))
        for bad in (patch, marker * 2, b""):
            with self.assertRaises(ValueError):
                rendering.scoreboard(bad)

    def test_reject_other_menus_shaders_and_incomplete_local_packages(self):
        with self.assertRaises(ValueError):
            rendering.menu(b"unrecognized")
        with self.assertRaises(ValueError):
            rendering.embed("orbit", b"\0\3\xff\xff\xff\xff\0\0")
        with self.assertRaises(ValueError):
            local.publish({}, None)
        with self.assertRaises(ValueError):
            local.publish(dict.fromkeys(local.FILES, b"wrong"), None)
        with self.assertRaises(ValueError):
            local.checked(Path(__file__), "0" * 64)
