"""Synthetic dry runs for the local sound assembler. No game recordings."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_audio
import field_reload as mix


def fake_plan():
    fields = {"reloadSound": "bw_g1", "reloadTime": "2", "reloadEmptySound": "bw_g1", "reloadEmptyTime": "3"}
    data = {
        "BWBIND": {"one": {"9": "viewmodel_ak47_reload", "10": "viewmodel_ak47_reload"}},
        "BWFIELD": {"one": ["-"] * 10 + ["bw_g1", "-", "bw_g1"]},
        "BWLOOK": {"one": {"release": "bw_g2", "slide": "bw_g3"}},
        "BWCLIP": {"viewmodel_ak47_reload": [("release", 0.125), ("slide", 0.75)]},
    }
    return fields, data


def click(samples):
    return mix.Sample(samples, 0.32, 16, 12, 570, 4, 0.7)


class TimingTests(unittest.TestCase):
    def test_distinct_actions_and_rates_for_one_clip(self):
        fields, tables = fake_plan()
        plans = mix.actions([("one", fields)], tables)
        self.assertEqual(len(plans), 4)
        self.assertEqual(plans["bw_nr_ak47_reload_r"].seconds, 2)
        empty = plans["bw_qr_ak47_reload_e"]
        self.assertEqual(empty.seconds, 3)
        self.assertEqual(empty.markers, (("bw_g2", 0.125), ("bw_g3", 0.75)))
        self.assertEqual(len({mix.alias("viewmodel_demo", s, True) for s in mix.ACTIONS}), 4)

    def test_reject_stale_or_ambiguous_live_bindings(self):
        fields, tables = fake_plan()
        tables["BWBIND"]["other"] = tables["BWBIND"]["one"]
        tables["BWFIELD"]["other"] = tables["BWFIELD"]["one"]
        tables["BWLOOK"]["other"] = tables["BWLOOK"]["one"]
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            mix.actions([("one", fields), ("other", dict(fields, reloadTime="1.5"))], tables)
        for key, val in (("reloadSound", "bw_stale"), ("reloadTime", "nan"), ("reloadTime", "0")):
            with self.assertRaises(ValueError):
                mix.actions([("one", {**fields, key: val})], tables)
        tables["BWLOOK"]["one"].pop("slide")
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            mix.actions([("one", fields)], tables)

    def test_allow_only_recognized_owner_layer(self):
        fields, tables = fake_plan()
        notes = tables["BWCLIP"]["viewmodel_ak47_reload"]
        notes.insert(0, ("weap_m79_lift_plr", 0.0))
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            mix.actions([("one", fields)], tables)
        tables["BWCLIP"]["viewmodel_m79_reload"] = notes
        tables["BWBIND"]["one"] = {"9": "viewmodel_m79_reload", "10": "viewmodel_m79_reload"}
        plans = mix.actions([("one", fields)], tables)
        self.assertEqual(len(plans), 2)
        self.assertTrue(all(len(item.markers) == 2 for item in plans.values()))

    def test_markers_move_without_shifting_the_recordings_pitch(self):
        pulse = np.array([0.22, -0.15, 0.42, -0.33, 0.16, 0.15, -0.09, 0.01])
        recordings = {"orig": click(np.pad(pulse, (0, 1000))), "note": click(pulse)}
        plan = mix.Sequence("orig", 2.0, (("note", 0.25), ("note", 0.75)))
        for fast in (True, False):
            (pcm,), meta = mix.render(plan, recordings, fast)
            data = np.frombuffer(pcm, dtype="<i2").astype(float) / 32768
            frames = mix.RATE * (1 if fast else 2)
            for x in (0.25, 0.75):
                i = round(frames * x)
                np.testing.assert_allclose(data[i : i + len(pulse)], pulse * 0.86 / 0.42, atol=0.00002)
            self.assertEqual(np.count_nonzero(data), 2 * len(pulse))
            self.assertLess(float(np.max(np.abs(data))), 0.87)
            self.assertEqual((meta["channel"], meta["near"], meta["reach"], meta["duck"]), (16, 12, 570, 0.7))
            self.assertAlmostEqual(
                mix.power(data) * meta["gain"], mix.power(recordings["orig"].pcm) * 0.32, places=5
            )

    def test_clip_tail_and_bolt_on_last_frame(self):
        samples = {"base": click(np.full(2400, 0.3)), "note": click(np.full(4000, 0.45))}
        plan = mix.Sequence("base", 0.2, (("note", 1.0),))
        (pcm,), _ = mix.render(plan, samples, True)
        values = np.frombuffer(pcm, dtype="<i2")
        self.assertEqual(len(values), round(mix.RATE * 0.18))
        self.assertEqual(values[-1], 0)
        self.assertEqual(values[round(mix.RATE * 0.1) - 1], 0)
        self.assertGreater(values[round(mix.RATE * 0.1)], 0)
        with self.assertRaises(ValueError):
            mix.power(np.zeros(25))

    def test_reject_wrong_action_and_incomplete_sample(self):
        for name in ("fire", "viewmodel_", "viewmodel_bad/name", "viewmodel_" + "a" * 44):
            with self.assertRaises(ValueError):
                mix.alias(name, "", True)
        with self.assertRaises(ValueError):
            mix.alias("viewmodel_ok", "Unknown", True)
        with self.assertRaisesRegex(ValueError, "Missing linked"):
            mix.samples(b"", {"bw_dummy"})

    def test_read_linked_mono_only(self):
        name = "bw_demo"
        tone = np.tile(np.array([300, -200], dtype="<i2"), 100)
        raw = field_audio.alias(name, tone.tobytes(), channel=16)
        start = 12 + len(name) + 1
        end = start + mix.weapon_sound_space.ALIAS.size
        part = raw[end + 12 : end + 12 + 44 + len(field_audio._sample_name(name, 0)) + tone.nbytes]
        rows = raw[:end]
        linked = part + rows
        self.assertEqual(mix.samples(linked, {name})[name].channel, 16)
        for corrupt in (part[:16] + bytes(4) + part[20:] + rows, part[:-2] + rows, part + linked):
            with self.assertRaises(ValueError):
                mix.samples(corrupt, {name})


if __name__ == "__main__":
    unittest.main()
