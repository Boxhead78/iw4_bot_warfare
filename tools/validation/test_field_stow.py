"""Check stow repair independently from the player's files and the IW4 runtime."""

import sys
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import field_stow as fs
from field_bolt import Clip


def path_for(uid):
    return next(name for name, (key, _) in fs.targets().items() if key == uid)


def fixture(uid, **changes):
    events = fs.MARKERS.get(uid, ("",) * 3)
    sound_map = "\n".join(f"{e} {e}" for e in sorted(set(filter(None, events))))
    fields = {
        "putawaySound": "weap_putaway",
        "notetrackSoundMap": sound_map,
        "quickDropTime": "0.24",
        "raiseSoundPlayer": "original",
        "clipSize": "24",
    }
    for k, event in zip(fs.ANIMS, events, strict=True):
        fields[k] = fs.QUICK[uid][0] if uid in fs.QUICK and not event else k
    fields.update(changes)
    return ("WEAPONFILE" + "".join(f"\\{key}\\{val}" for key, val in fields.items())).encode("ascii")


class StowTests(unittest.TestCase):
    def test_explicit_matrix(self):
        files = fs.targets()
        self.assertEqual(len(files), 501)
        kinds = Counter(
            "track" if uid in fs.QUICK else "world" if uid in fs.MARKERS else "both"
            for uid, _ in files.values()
        )
        self.assertEqual(kinds, {"both": 475, "world": 13, "track": 13})
        for path, (uid, source) in files.items():
            raw = fixture(uid)
            out = fs.update(path, raw)
            self.assertNotEqual(raw, out, path)
            self.assertEqual(fs.update(path, out), out, path)
            fields = fs._parse(out, uid)[1]
            self.assertEqual(fields["putawaySound"], fs.SOURCES[source][0])
            self.assertEqual(
                fields.get("putawaySoundPlayer"), None if uid in fs.MARKERS else fs.SOURCES[source][1]
            )
            self.assertEqual(fields["raiseSoundPlayer"], "original")
            self.assertEqual(fields["quickDropTime"], "0.24")
            self.assertEqual(fields["clipSize"], "24")

    def test_repair_does_not_change_base_or_adjacent_files(self):
        for name in (
            "m4_mp",
            "ak47classic_bad_mp",
            "peacekeeper_mp",
            "bwfeed_gunship_mp",
            "m4_none_none_bwm4commando_mp.bak",
            "ak47classic_acog_reflex_mp",
        ):
            self.assertEqual(fs.update("weapons/mp/" + name, b"untouched"), b"untouched")

    def test_only_empty_quick_drop_gets_an_event(self):
        for uid, (quick, _, source) in fs.QUICK.items():
            original = fixture(uid)
            fields = fs._parse(original, uid)[1]
            events = {fields[k]: [e] if e else [] for k, e in zip(fs.ANIMS, fs.MARKERS[uid], strict=True)}
            path = path_for(uid)
            fs.verify(path, original, events, fitted=False)
            out = fs.update(path, original)
            new = fs._parse(out, uid)[1]
            self.assertFalse(new.get("putawaySoundPlayer"))
            self.assertNotEqual(new["dropAnim"], quick)
            self.assertEqual(new["emptyDropAnim"] == quick, uid == "law72")
            with self.assertRaises(ValueError):
                fs.verify(path, out, events, fitted=True)
            events[quick] = [fs.SOURCES[source][1]]
            fs.verify(path, out, events, fitted=True)
            self.assertTrue(new["notetrackSoundMap"].startswith(fields["notetrackSoundMap"] + "\n"))
            events[quick] *= 2
            with self.assertRaises(ValueError):
                fs.verify(path, out, events, fitted=True)

    def test_no_owner_double_playback_on_complete_markers(self):
        for uid in ("deathmachine", "warmachine", "m60e4"):
            raw = fixture(uid)
            out = fs.update(path_for(uid), raw)
            self.assertEqual(
                raw.replace(b"weap_putaway", fs.SOURCES[fs.targets()[path_for(uid)][1]][0].encode()), out
            )

    def test_legacy_fields_kept_verbatim(self):
        uid = "ak74u"
        base = fixture(uid, putawaySoundPlayer="")
        raw = base + b"\\guidedMissileType\\None" * 2 + b"\\"
        out = fs.update(path_for(uid), raw)
        self.assertTrue(out.endswith(b"\\guidedMissileType\\None" * 2 + b"\\"))
        self.assertEqual(fs.update(path_for(uid), out), out)
        with self.assertRaises(ValueError):
            fs.update(path_for(uid), raw[:-5] + b"other\\")

    def test_unknown_bindings_duplicate_and_wrong_animation_fail_closed(self):
        uid = "law72"
        for raw in (
            fixture(uid, putawaySound="unrelated"),
            fixture(uid, putawaySoundPlayer="already_present"),
            fixture(uid, quickDropAnim="changed"),
            fixture(uid, emptyDropAnim=""),
            fixture(uid, notetrackSoundMap="old1 old1"),
            fixture(uid, notetrackSoundMap="bw_sp_000 bw_sp_000\nbw_sp_000 bw_sp_000"),
            fixture(uid, notetrackSoundMap="bw_sp_000 bw_sp_000" + "".join(f"\na{i} x" for i in range(15))),
            fixture(uid) + b"\\putawaySound\\new",
            fixture(uid) + b"\\unknown",
            b"wrong",
        ):
            with self.assertRaises(ValueError):
                fs.update(path_for(uid), raw)

    def test_complete_references_required_on_reapplication(self):
        raw = fixture("m4classic")
        for broken in (
            raw.replace(b"weap_putaway", b"bw_stow_mw"),
            fixture("m4classic", notetrackSoundMap="bw_cf_071 bw_cf_071\nbw_stow_mw_plr bw_stow_mw_plr"),
        ):
            with self.assertRaises(ValueError):
                fs.update(path_for("m4classic"), broken)

    def test_repack_only_silent_clips(self):
        bank = Mock()
        bank.slot.side_effect = lambda name: {
            "end": 1,
            "tag_body": 5,
            "bw_stow_bo_plr": 7,
            "bw_stow_mw_plr": 8,
        }[name]
        zone = SimpleNamespace(slots=["", "end", "tag_body"])

        def read(_, name):
            size = next(n for key, n, src in fs.QUICK.values() if key == name)
            return Clip(b"same", size, [(1, 1.0)], {2: [1]}, {2: [3]})

        fs.add_markers(bank, zone, read)
        self.assertEqual(bank.store.call_count, 3)
        for call in bank.store.call_args_list:
            label, a = call.args
            self.assertEqual(a.head, b"same")
            self.assertEqual(a.rotations, {5: [1]})
            self.assertEqual(a.positions, {5: [3]})
            self.assertEqual(a.notes, [(8 if "m4classic" in label else 7, 0), (1, 1)])
        for frames, veto in [(15, [(1, 1)]), (8, [(2, 0), (1, 1)])]:
            with self.assertRaises(ValueError):
                fs.add_markers(
                    bank, zone, lambda *_, frames=frames, veto=veto: Clip(b"", frames, veto, {}, {})
                )

    def test_quiet_short_gear_and_separate_mixer_routes(self):
        import field_audio
        import numpy as np

        inputs = Mock()

        def example(*args):
            rate = args[2]
            self.assertEqual(rate, 22050)
            frequency = 100 + 50 * inputs.wave.call_count
            return np.sin(np.arange(rate // 2) * frequency * (2 * np.pi / rate))[:, None]

        inputs.wave.side_effect = example
        bank = fs.render(inputs)
        self.assertEqual(inputs.wave.call_count, 6)
        for group in ("mw", "bo"):
            world, player = fs.SOURCES[group]
            samples, spatial = bank[world]
            self.assertEqual(samples, bank[player][0])
            self.assertEqual(len(set(samples)), 3)
            self.assertEqual(spatial["channel"], 3)
            self.assertEqual(bank[player][1]["channel"], 17)
            for pcm in samples:
                self.assertEqual(len(pcm), 2 * round(22050 * 0.32))
                self.assertEqual(pcm[:2] + pcm[-2:], bytes(4))
                self.assertLess(np.max(np.abs(np.frombuffer(pcm, "<i2").astype(int))), 29000)
            self.assertTrue(field_audio.alias(world, samples, **spatial))

    def test_repeated_takes_and_cut_off_source_fail(self):
        import numpy as np

        fake = Mock()
        for size in (110, 11025):
            fake.wave.return_value = np.sin(np.arange(size) * 0.17)[:, None]
            with self.assertRaises(ValueError):
                fs.render(fake)


if __name__ == "__main__":
    unittest.main()
