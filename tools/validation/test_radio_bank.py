"""Speech data stays private. Exercise the file and game contracts with synthetic PCM."""
from __future__ import annotations

import csv
import io
import re
from hashlib import sha256
import struct
import sys
import tempfile
import unittest
import warnings
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build
import radio_bank as bank
import radio_client
import strike_radio

RADIO_PATH = "maps/mp/bots/_bw_radio.gsc"
GSC = (ROOT / RADIO_PATH).read_text(encoding="ascii")
CLIENT = (ROOT / "tools/radio_voice.inc").read_text(encoding="ascii")


def pcm(serial: int, frames: int = 12100) -> bytes:
    header = struct.pack("<4sI4s4sIHHIIHH4sI", b"RIFF", frames * 2 + 36, b"WAVE",
                         b"fmt ", 16, 1, 1, bank.RATE, bank.RATE * 2, 2, 16, b"data", frames * 2)
    return header + struct.pack("<hH", 4096, serial) + bytes(2 * frames - 4)


class BankContract(unittest.TestCase):
    def setUp(self):
        self.rows = bank.index()

    def test_exact_coverage(self):
        self.assertEqual(bank.LOCALES, ("de", "en"))
        self.assertEqual(set(bank.ROLES), set(
            "us ns uk ab ru pg iw5_us iw5_ru iw5_uk iw5_ic iw5_pc iw5_fr iw5_af".split()))
        self.assertEqual(len(bank.EVENTS), 86)
        self.assertEqual(len(self.rows), 13 * 86)
        self.assertEqual(len(strike_radio.REWARDS), 30)
        for role in bank.ROLES:
            for event in ("ready", "friendly", "enemy"):
                for reward in strike_radio.REWARDS:
                    name = f"bw_call_{role}_1mc_{event}_{reward}"
                    permitted = event != "enemy" or reward not in ("ims", "stealthhelo", "trap", "vest")
                    self.assertEqual(name in self.rows, permitted, name)
                    if permitted:
                        self.assertEqual(len(self.rows[name]), 2)
                        self.assertLessEqual(len(name), 63)

    def test_stock_groups_stay_within_one_role_and_event(self):
        self.assertEqual(len(bank.recordings()), 468)
        groups = {}
        for label in bank.LABELS:
            clip = bank.recording(label)
            prefix = label.split("_1mc_")[0] + "_1mc_" + label.split("_1mc_")[1].split("_")[0] + "_"
            self.assertTrue(clip.startswith(prefix))
            self.assertEqual(groups.setdefault(clip, self.rows[label]), self.rows[label])
        self.assertEqual(len(set(groups.values())), len(groups))
        shared = "bw_call_us_1mc_enemy_dogs"
        other = "bw_call_us_1mc_enemy_mortar"
        self.assertEqual(bank.recording(shared), bank.recording(other))
        with self.assertRaises(ValueError):
            bank.validate({**self.rows, other: self.rows["bw_call_us_1mc_enemy_advanced"]})

    def test_duplicates_and_missing_rows(self):
        a, b = bank.LABELS[:2]
        de, en = self.rows[a]
        for pair in ((de, de), (self.rows[b][0], en), (de, bank.Sample(2, 123))):
            with self.assertRaises(ValueError):
                bank.validate({**self.rows, a: pair})
        self.rows.pop(a)
        with self.assertRaises(ValueError):
            bank.timing(self.rows)

    def test_durations_use_the_longer_translation_and_round_up(self):
        durations = dict(csv.reader(io.StringIO(bank.timing().decode("ascii"))))
        self.assertEqual(set(durations), set(self.rows))
        self.assertTrue(any(int(ms) > 2030 for ms in durations.values()))
        for name, pair in self.rows.items():
            value = int(durations[name])
            longest = max(r.frames for r in pair) * 1000
            self.assertLess((value - 1) * bank.RATE, longest)
            self.assertGreaterEqual(value * bank.RATE, longest)
            self.assertLessEqual(value, 32000)

    def test_native_variants_may_outlast_the_native_slot(self):
        rows = list(csv.reader(io.StringIO(bank.native_timing().decode("ascii"))))
        self.assertEqual(len(rows), len(dict(rows)))
        self.assertTrue(all(2950 < int(ms) <= 32000 for name, ms in rows))
        self.assertGreater(int(dict(rows)["uk_1mc_achieve_carepackage"]), 3000)
        self.assertIn("playLeaderDialogOnPlayer", GSC)
        self.assertIn("duration + 100", GSC)
        self.assertIn('self.leaderDialogActive = packet.line;', GSC)
        self.assertIn("self releaseDialog( packet );", GSC)
        self.assertIn("self.leaderDialogQueue[0]", GSC)

    def test_malformed_pcm_and_duration_extremes(self):
        data = pcm(77)
        self.assertEqual(bank.inspect(data, "valid").frames, 12100)
        self.assertEqual(bank.inspect(pcm(5, bank.MAX_FRAMES), "long").duration, 32000)
        for value in (data[:-1], data + b"\0", data[:44] + bytes(len(data) - 44),
                      b"MPEG" + data[4:], pcm(2, 11024), pcm(2, bank.MAX_FRAMES + 1),
                      data[:22] + b"\x02" + data[23:], data[:24] + b"\0" + data[25:]):
            with self.assertRaises(ValueError):
                bank.inspect(value, "bad")

    def test_start_deadline_is_independent_of_active_duration(self):
        self.assertIn("msg.limit = now + life;", GSC)
        self.assertIn("now > packet.limit", GSC)
        playback = GSC.split("self playlocalsound( packet.line );", 1)[1]
        self.assertIn("now + packet.duration + 50", playback)
        self.assertNotIn("packet.limit", playback)
        self.assertNotIn("2.03", GSC)
        self.assertNotIn('playlocalsound( "bw_radio_', GSC)
        self.assertIn('self.pers["deaths"] == packet.life', GSC)
        self.assertIn('self.sessionstate != "playing"', GSC)
        self.assertIn("self voicePrefix() == packet.voice", GSC)
        self.assertIn("!level.gameEnded", GSC)
        self.assertIn('self endon( "disconnect" );', GSC)
        self.assertIn('self.bw_call.event == "ready_" + id', GSC)
        self.assertIn("self stoplocalsound( packet.line );", GSC)

    def test_local_dispatch_preconditions(self):
        self.assertIn("Game::SEH_GetCurrentLanguage()", CLIENT)
        self.assertIn('Game::LANGUAGE_ENGLISH ? "en" : ""', CLIENT)
        self.assertIn('Game::LANGUAGE_GERMAN ? "de"', CLIENT)
        self.assertIn('if (!row || !*locale) return false;', CLIENT)
        self.assertIn("file_size(path, ec) != size", CLIENT)
        self.assertIn("crc32(0, data.data(), size) == checksum", CLIENT)
        self.assertIn("take.volMin = take.volMax = 0", CLIENT)
        self.assertIn("take = base;", CLIENT)
        self.assertIn("flags.channel != 35", CLIENT)
        self.assertIn("Game::SAT_STREAMED", CLIENT)
        self.assertIn('"_1mc_"', CLIENT)
        self.assertIn('getsubstr( voice, 0, 4 ) == "iw3_"', GSC)
        self.assertIn("sample.erase(prefix.size(), 4)", CLIENT)
        for role in ("us", "uk", "ab", "ru"):
            self.assertIn(f'role != "{role}"', CLIENT)
        for term in ("radio_trace", "language-test", "TestDesktop", "GetProcessWindowStation"):
            self.assertNotIn(term, CLIENT)
        with self.assertRaises(ValueError):
            radio_client.render(b"not the supported revision")

    def test_inventory_and_radio_preserve_the_same_entry_count(self):
        import iw4x_inventory as inv

        original = (b"constexpr size_t gameCount = 37000;\n"
                    b"constexpr size_t count = 49332;\n"
                    b"  thread_local int AssetHandler::BypassState = 0;\n"
                    b"    AssetHandler::ReallocateEntryPool();\n"
                    b"    if (type == Game::ASSET_TYPE_STRINGTABLE && !AssetHandler::HasThreadBypass())\n")
        expected = original.replace(b"49332", b"61440")
        pins = tuple(sha256(data).hexdigest() for data in (original, expected))
        self.assertEqual(inv.SOURCES[inv.ENTRY_SOURCE][0], radio_client.ORIGINAL)
        with mock.patch.dict(inv.SOURCES, {inv.ENTRY_SOURCE: pins}):
            for newline in (b"\n", b"\r\n"):
                source = original.replace(b"\n", newline)
                expanded = inv.render(inv.ENTRY_SOURCE, source)
                self.assertEqual(expanded, expected.replace(b"\n", newline))
                combined = radio_client.render(expanded)
                self.assertIn(b"constexpr size_t gameCount = 37000;" + newline, combined)
                self.assertEqual(combined.count(b"constexpr size_t count = 61440;" + newline), 1)
                self.assertEqual(combined.count(b"DispatchVoice::find"), 1)
                for bad in (expanded + b" ", combined):
                    with self.assertRaises(ValueError):
                        radio_client.render(bad)
                with self.assertRaises(ValueError):
                    inv.render(inv.ENTRY_SOURCE, expanded)
            for capacity in (49332, 65535, 65536):
                with mock.patch.object(inv, "ENTRY_CAPACITY", capacity):
                    with self.assertRaisesRegex(ValueError, "entry capacity"):
                        inv.render(inv.ENTRY_SOURCE, original)

    def test_private_client_generation_matches_all_local_files(self):
        # A minimal, synthetic handler keeps upstream client code out of the tests.
        template = (b"  thread_local int AssetHandler::BypassState = 0;\n"
                    b"    AssetHandler::ReallocateEntryPool();\n"
                    b"    if (type == Game::ASSET_TYPE_STRINGTABLE && !AssetHandler::HasThreadBypass())\n")
        with mock.patch.object(radio_client, "ORIGINAL", sha256(template).hexdigest()):
            raw = radio_client.render(template)
            windows = radio_client.render(template.replace(b"\n", b"\r\n"))
            with self.assertRaises(ValueError):
                radio_client.render(raw)
        self.assertEqual(raw.replace(b"\n", b"\r\n"), windows)
        code = raw.decode("ascii")
        for marker in ("@BANK@", "@LINES@", "@SPEAKERS@"):
            self.assertNotIn(marker, code)
        self.assertEqual(code.count("AssetHandler::OnFind(Game::ASSET_TYPE_SOUND, DispatchVoice::find)"), 1)
        self.assertIn('!_strnicmp(name, "bw_call_", 8)', code)
        self.assertIn("!AssetHandler::HasThreadBypass()", code)
        entries = re.findall(r'\{"(bw_call_[a-z0-9_]+)", (\d+)u, 0x([a-f0-9]+)u, '
                             r'(\d+)u, 0x([a-f0-9]+)u, "(bw_call_[a-z0-9_]+)"\}', code)
        self.assertEqual([entry[0] for entry in entries], list(bank.LABELS))
        for name, de_bytes, de_crc, en_bytes, en_crc, leaf in entries:
            self.assertEqual(leaf, bank.recording(name))
            de, en = self.rows[name]
            self.assertEqual((int(de_bytes), int(de_crc, 16)), (de.frames * 2 + 44, de.checksum))
            self.assertEqual((int(en_bytes), int(en_crc, 16)), (en.frames * 2 + 44, en.checksum))

    def test_native_clock_rejects_bad_variants_and_unbounded_delays(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "native.csv"
            entry = "iw5_fr_1mc_use_heli,3050\n"
            for bad in (entry + entry, "", "us_1mc_x,2950\n", "ru_1mc_x,32001\n",
                        "us_1mc_x,-1\n", "../wrong,3500\n", "bw_call_us_1mc_enemy_dogs,3900\n"):
                path.write_bytes(bad.encode("ascii"))
                with self.assertRaises(ValueError):
                    bank.native_timing(path)
            path.write_bytes(entry.encode("ascii"))
            self.assertEqual(bank.native_timing(path), entry.encode("ascii"))

    def test_packaging_writes_only_the_clocks_and_code(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            base = folder / "base.iwd"
            output = folder / "play.iwd"
            with zipfile.ZipFile(base, "x") as archive:
                archive.writestr("maps/mp/editor-note.txt", b"retain")
                archive.writestr(bank.TABLE, b"obsolete")
            build.build(output, base)
            with zipfile.ZipFile(output) as product:
                self.assertEqual(product.read("maps/mp/editor-note.txt"), b"retain")
                self.assertEqual(product.read(RADIO_PATH), (ROOT / RADIO_PATH).read_bytes())
                self.assertEqual(product.read(bank.TABLE), bank.timing())
                self.assertEqual(product.read(bank.NATIVE_TABLE), bank.native_timing())
                self.assertFalse(any(k.endswith(".wav") or "radio_probe" in k for k in product.namelist()))
            for entry in ("scripts/mp/bw_radio_probe.gsc", bank.PREFIX + "de/test.wav"):
                with zipfile.ZipFile(base, "w") as archive:
                    archive.writestr(entry, b"private")
                with self.assertRaises(ValueError):
                    build.build(folder / "bad.iwd", base)

    def test_archive_roundtrip_and_negative_controls(self):
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            # Exercise the actual archive code with a small test bank.
            names = ("bw_call_us_1mc_ready_gunship", "bw_call_us_1mc_ready_advanced",
                     "bw_call_us_1mc_enemy_dogs")
            index = folder / "index.csv"
            for language, locale in enumerate(bank.LOCALES):
                place = folder / locale
                place.mkdir()
                for serial, name in enumerate(names, 1):
                    (place / (bank.recording(name) + ".wav")).write_bytes(pcm(language * 100 + serial))
            with mock.patch.object(bank, "LABELS", names):
                bank.catalogue(folder, index)
                rows = bank.index(index)
                out = folder / "private.zip"
                bank.pack(folder, "de", out, rows)
                self.assertEqual(bank.verify(out, "de", rows), len(names))
                for other in ("en", "fr"):
                    with self.assertRaises(ValueError):
                        bank.verify(out, other, rows)
                with self.assertRaises(ValueError):
                    bank.pack(folder, "de", out, rows)
                path = folder / "de" / (bank.recording(names[1]) + ".wav")
                path.write_bytes(pcm(102))
                conflict = folder / "wrong.zip"
                with self.assertRaises(ValueError):
                    bank.pack(folder, "de", conflict, rows)
                self.assertFalse(conflict.exists())
                path.unlink()
                with self.assertRaises(ValueError):
                    bank.pack(folder, "de", conflict, rows)
                with zipfile.ZipFile(out) as product:
                    items = [(k, product.read(k)) for k in product.namelist()]
                first, payload = items[0]
                corrupt = payload[:-1] + b"\x01"
                for batch in (items[:-1], items + items[:1], [(first, corrupt), *items[1:]],
                              [(first, pcm(101)), *items[1:]], [(first, items[1][1]), *items[1:]]):
                    with warnings.catch_warnings(), zipfile.ZipFile(conflict, "w") as archive:
                        warnings.simplefilter("ignore", UserWarning)
                        for name, source in batch:
                            archive.writestr(name, source)
                    with self.assertRaises(ValueError):
                        bank.verify(conflict, "de", rows)


if __name__ == "__main__":
    unittest.main()
