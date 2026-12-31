"""Check the generated intermission without mounted assets or a real profile."""

from pathlib import Path
import re
import sys
import unittest

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))

import classic_menu
import classic_release
import classic_room
import match_menu


MARKERS = b"\r\n".join(f"MENU_CHOICE_NEWICON_VIS({i}, when( saw{i}() ) )".encode() for i in (1, 2, 3))
BARRACKS = b'''menuDef { name "menu_online_barracks" fullscreen 1
MENU_PARTY_STATUS_STRING
open "menu_challenges"; open "menu_records"; open "popup_customtitle"; open "popup_customclan";
MENU_CHOICE_HORIZONTAL_LINE(4)
open "stats_reset"; open "stats_unlock";
itemDef { BUTTON_BASE(6, prestige) open "prestige_reset1"; }
MENU_CHOICE_NEWICON_VIS(5, when( ready() ) )
MENU_ITEM_PLAYERCARD
}'''


def item(menu, name):
    return menu.split(f'name "{name}"', 1)[1].split('itemDef', 1)[0]


class ClassicRoom(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.menu = classic_room.menu(MARKERS).decode("ascii")

    def test_native_entries_and_rank_guards(self):
        for row, target in (("class", "bw_class_editor"), ("streaks", "popup_callsign"), ("barracks", "bw_barracks")):
            button = item(self.menu, "bwl_" + row)
            self.assertIn(f'open "{target}"', button)
            self.assertEqual('!isitemunlocked("cac")' in button, row != "barracks")
        for i in range(1, 4):
            self.assertEqual(self.menu.count(f'saw{i}()'), 1)
        self.assertIn('getplayerdata("experience")', self.menu)
        self.assertIn('getplayerdata("prestige")', self.menu)
        with self.assertRaises(ValueError):
            classic_room.menu(MARKERS.splitlines()[0])

    def test_ballots_and_bottom_keys(self):
        for i, suffix in enumerate("abc"):
            key = item(self.menu, "bwl_choice_" + suffix)
            self.assertIn(f'cmd bwballot {i}', key)
            self.assertIn('bwl_locked', key)
            self.assertIn(f'dvarint("bwl_options") > {i}', key)
        self.assertEqual(self.menu.count('cmd bwballot'), 3)
        self.assertIn("execKeyInt 167 { " + classic_room.REPORT, self.menu)
        self.assertIn(classic_room.REPORT, item(self.menu, "button_summary"))
        self.assertIn('open "popup_leavegame";', item(self.menu, "back"))
        for key in ("button_summary", "back"):
            self.assertRegex(item(self.menu, key), r'rect -?\d+ -?\d+ \d+ 20 1 3 ')

    def test_click_targets_follow_all_compact_rows(self):
        self.assertEqual(re.findall(r'name "bwl_person_(\d+)"', self.menu), list(map(str, range(18))))
        self.assertLess(self.menu.count('itemDef'), 256)
        for i in range(18):
            row = item(self.menu, f"bwl_person_{i}")
            self.assertIn(f'dvarint("bwl_count") > {i}', row)
            self.assertIn(f'exp rect y ( dvarint("bwl_y{i}") )', row)
            self.assertIn('exp rect h ( 18 - 2 * dvarint("bwl_compact") )', row)
            self.assertIn('open "bw_player";', row)
        self.assertIn('!dvarint("bwl_locked")', classic_room.SELECTED)
        card = classic_room.player().decode("ascii").lower()
        for term in ('bwl_cscore', 'bwl_ckills', 'bwl_cassists', 'bwl_cdeaths', 'bwl_cprogress',
                     'cardtitletable.csv', 'cardicontable.csv', 'rankicontable.csv',
                     'bwl_cself', 'getplayercardinfo(1,1,0)', 'getplayercardinfo(2,1,0)'):
            self.assertIn(term, card)
        for term in ('setplayerdata', 'stats_unlock', 'stats_reset', 'changeteam', 'cmd ', 'invite', 'muteplayer'):
            self.assertNotIn(term, card)

    def test_local_barracks_only(self):
        local = classic_menu.match_barracks(BARRACKS)
        self.assertIn(b'fullscreen 0 popup', local)
        self.assertIn(b'bwl_prestige_hint', local)
        self.assertIn(b'MENU_ITEM_PLAYERCARD', local)
        self.assertIn(b'xpbar_xpfill', local)
        self.assertIn(b'getplayerdata("experience")', local)
        self.assertNotIn(b'setplayerdata', local.lower())
        self.assertNotIn(b'BUTTON_BASE', local)
        self.assertNotIn(b'MENU_PARTY_STATUS_STRING', local)
        for term in (b'stats_reset', b'stats_unlock', b'prestige_reset1'):
            self.assertIn(term, BARRACKS)
            self.assertNotIn(term, local)
            with self.assertRaises(ValueError):
                classic_menu.match_barracks(BARRACKS.replace(term, b'other'))

    def test_reject_incomplete_distribution(self):
        src = TOOLS.parent / "maps/mp/bots"
        scripts = {"maps/mp/bots/" + f: (src / f).read_bytes()
                   for f in ("_bw_match.gsc", "_bw_roster.gsc", "_bot.gsc")}
        assets = {
            classic_menu.BARRACKS: BARRACKS,
            classic_menu.ROOM_BARRACKS: classic_menu.match_barracks(BARRACKS),
            classic_menu.ROOM_PLAYER: classic_room.player(),
            match_menu.PATH: self.menu.encode(),
        }
        classic_release.check_room(assets, scripts)
        for path, key in ((match_menu.PATH, b'bwl_person_17'), (match_menu.PATH, b'cmd bwballot 2'),
                          (classic_menu.ROOM_BARRACKS, b'bwl_prestige_hint'),
                          (classic_menu.BARRACKS, b'prestige_reset1'),
                          (classic_menu.ROOM_PLAYER, b'bwl_cself'),
                          (classic_menu.ROOM_PLAYER, b'bwl_cassists'), (classic_menu.BARRACKS, b'stats_unlock')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                classic_release.check_room({**assets, path: assets[path].replace(key, b'other')}, scripts)
        with self.assertRaises(ValueError):
            classic_release.check_room(assets, {**scripts, "maps/mp/bots/_bw_roster.gsc": b''})


if __name__ == "__main__":
    unittest.main()
