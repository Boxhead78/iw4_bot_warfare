"""Synthetic tests for the optional, local hand animation layer."""

from __future__ import annotations

import hashlib
import struct
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import itertools

import field_bolt
import field_cadence
import field_contacts
import field_feed
import field_local
import field_transfer
from field_classic_pose import Reel


def assembly(kind=1, key="viewmodel_bw_h_example_01"):
    reel = Reel()
    if kind == 2:
        reel.slot("another_tag")
    weapon = reel.slot("tag_weapon")
    magazine = reel.slot("tag_clip")
    event = reel.slot("bw_cf_112" if kind == 1 else "local_sample")
    head = bytearray(88)
    struct.pack_into("<ff", head, 40, 30, 1)
    clip = field_bolt.Clip(
        head=bytes(head),
        frames=30,
        notes=[(event, kind / 4)],
        rotations={weapon: None, magazine: None},
        positions={
            weapon: None,
            magazine: [(0, (0.0, 0.0, 0.0)), (14, (0.0, 0.0, -float(kind))), (30, (0.0, 0.0, 0.0))],
        },
    )
    reel.store(key, clip)
    return reel, clip


def accepted(folder: Path, reel, key="viewmodel_bw_h_example_01"):
    data = reel.fixture()
    plan = (f"profile,action,target,magazine,iw4_event\nexample,raiseAnim,{key},,\n").encode("ascii")
    (folder / "motions.ff").write_bytes(data)
    (folder / "motions.csv").write_bytes(plan)
    return patch.multiple(
        field_transfer, ANIMATIONS=hashlib.sha256(data).hexdigest(), BINDINGS=hashlib.sha256(plan).hexdigest()
    )


class TransferTests(unittest.TestCase):
    def test_external_opt_in_and_release_compatibility(self):
        for stamp in (field_local.LOCAL_HANDLING_SHA, field_local.LOCAL_TRANSFER_SHA):
            self.assertTrue(field_local.is_handling(stamp))
        self.assertNotEqual(field_local.LOCAL_HANDLING_SHA, field_local.LOCAL_TRANSFER_SHA)
        for stamp in (field_local.LOCAL_AUDIO_SHA, field_local.LOCAL_CLASSIC_SHA, field_local.PUBLIC_SHA, ""):
            self.assertFalse(field_local.is_handling(stamp))
        with tempfile.TemporaryDirectory() as d:
            base = Path(d).resolve()
            (base / "inputs").mkdir()
            (base / "game").mkdir()
            out = base / "build"
            for flags in ({}, {"handling": True}):
                with self.assertRaises(ValueError):
                    field_local.make_local(
                        base / "game", base / "none", out, motions=base / "inputs", **flags
                    )
                self.assertFalse(out.exists())

    def test_rotated_indices_and_current_events(self):
        dest, old = assembly()
        new, candidate = assembly(2)
        result = field_transfer.remap(dest, new, old, candidate)
        self.assertEqual(result.notes, old.notes)
        self.assertEqual(result.positions[dest.lookup["tag_clip"]][1][1][2], -2.0)
        self.assertEqual(set(result.positions), set(old.positions))
        self.assertNotIn("another_tag", dest.lookup)

    def test_bad_timing_or_rig(self):
        dest, old = assembly()
        new, candidate = assembly(2)
        for index in (16, 40, 44):
            changed = bytearray(candidate.head)
            changed[index] ^= 1
            with self.assertRaisesRegex(ValueError, "timing"):
                field_transfer.remap(dest, new, old, replace(candidate, head=changed))
        with self.assertRaisesRegex(ValueError, "timing"):
            field_transfer.remap(dest, new, old, replace(candidate, frames=29))
        with self.assertRaisesRegex(ValueError, "joints"):
            field_transfer.remap(dest, new, old, replace(candidate, positions={}))
        new.slots[new.lookup["tag_clip"]] = "bad_arm"
        with self.assertRaisesRegex(ValueError, "joints"):
            field_transfer.remap(dest, new, old, candidate)

    def test_overlay_no_duplicate_clips_or_cues(self):
        old, clip = assembly()
        donor, _ = assembly(2)
        key = next(iter(old.actions))
        stable = "viewmodel_bw_h_unchanged_00"
        old.store(stable, clip)
        before = old.actions.copy()
        slots = old.slots.copy()
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d).resolve()
            with accepted(folder, donor):
                with self.assertRaisesRegex(ValueError, "Missing"):
                    field_transfer.preflight(folder)
                path = folder / field_cadence.COMPILED
                path.parent.mkdir(parents=True)
                path.write_bytes(b"synthetic")
                with self.assertRaisesRegex(ValueError, "Unreviewed"):
                    field_transfer.preflight(folder)
                with patch.object(
                    field_cadence, "COMPILED_SHA", hashlib.sha256(path.read_bytes()).hexdigest()
                ):
                    field_transfer.preflight(folder)
                profiles = {"example": {"clips": {"raiseAnim": key}}}
                with self.assertRaisesRegex(ValueError, "missing"):
                    field_transfer.apply(old, {}, folder)
                with self.assertRaisesRegex(ValueError, "target"):
                    field_transfer.apply(old, {"unexpected": profiles["example"]}, folder)
                self.assertEqual(old.actions, before)
                info = field_transfer.apply(old, profiles, folder)
                self.assertEqual(
                    info,
                    {"profiles": 1, "actions": 1, "sounds": 1, "contact": [], "retimed": 0, "additional": {}},
                )
                self.assertEqual(old.actions[stable], before[stable])
                self.assertNotEqual(old.actions[key], before[key])
                self.assertEqual(old.slots, slots)
                blob = old.actions[key]
                unpacked = field_bolt.decode(SimpleNamespace(b=blob, slots=slots), blob[:88], len(key) + 89)
                self.assertEqual(unpacked.notes, clip.notes)
                self.assertAlmostEqual(unpacked.positions[old.lookup["tag_clip"]][1][1][2], -2.0, places=4)
                for name in ("motions.csv", "motions.ff"):
                    p = folder / name
                    data = p.read_bytes()
                    p.write_bytes(data + b"?")
                    with self.assertRaisesRegex(ValueError, "Unreviewed"):
                        field_transfer.apply(old, profiles, folder)
                    p.write_bytes(data)

    def test_fore_end_travels_with_the_support_hand(self):
        reel, clip = assembly()
        fixed = {
            "tag_weapon": (0.0, 0.0, 0.0),
            "j_shoulder_le": (0.0, 0.0, 0.0),
            "j_elbow_le": (7.0, 1.0, 1.0),
            "j_wrist_le": (6.0, -1.0, -1.0),
            "j_index_le_0": (1.0, 0.0, 0.0),
        }
        poses = {reel.slot(k): [(0, v)] for k, v in fixed.items()}
        pump = reel.slot("j_pump")
        poses[pump] = [(0, (0.0, 0.0, 0.0)), (15, (-3.0, 0.0, 0.0)), (30, (0.0, 0.0, 0.0))]
        clip = replace(clip, positions=poses, rotations={k: None for k in poses})
        source = field_feed.Motion(reel, clip)
        result = field_contacts.follow_pump(source)
        step = field_feed.Motion(reel, result)
        self.assertEqual(step.source.notes, clip.notes)
        self.assertEqual(step.source.positions[pump], clip.positions[pump])
        self.assertEqual(result.frames, clip.frames)
        for t in step.frames:
            grip = field_feed.sub(field_contacts.hand.wrist(step, t, "le"), step.p("j_pump", t))
            for actual, expected in zip(grip, (13.0, 0.0, 0.0), strict=True):
                self.assertAlmostEqual(actual, expected, places=3)

    def test_incomplete_arm_cannot_follow_pump(self):
        reel, clip = assembly()
        with self.assertRaisesRegex(ValueError, "left arm"):
            field_contacts.follow_pump(field_feed.Motion(reel, clip))

    def test_repeaters_share_the_loading_pose_on_both_boundaries(self):
        def step(z):
            reel, clip = assembly()
            keys = (
                "tag_weapon",
                "tag_clip",
                "j_shoulder_le",
                "j_shoulder_ri",
                "tag_weapon_right",
                "j_sleeveanim_front_01_ri",
            )
            clip = replace(
                clip,
                rotations={reel.slot(k): None for k in keys},
                positions={
                    reel.slot(k): [(0, (0.0, 0.0, z)), (15, (0.0, 0.0, -2.0)), (30, (0.0, 0.0, z + 1))]
                    for k in keys
                },
            )
            return field_feed.Motion(reel, clip)

        sequence = {"reloadStartAnim": step(1.0), "reloadAnim": step(3.0), "reloadEndAnim": step(6.0)}
        with patch.object(field_contacts, "relocate"):
            done = field_contacts.three_part(sequence, sequence, "ksg12")
        a, b, c = (field_contacts.animated(sequence[k], done[k]) for k in sequence)
        for key in a.names:
            self.assertEqual(a.p(key, 0), sequence["reloadStartAnim"].p(key, 0))
            self.assertEqual(c.p(key, 30), sequence["reloadEndAnim"].p(key, 30))
            for x, y in ((a, b), (b, b), (b, c)):
                self.assertEqual(x.p(key, 30), y.p(key, 0))
                self.assertEqual(x.r(key, 30), y.r(key, 0))

    def test_unknown_mechanism_and_times_fail_closed(self):
        reel, clip = assembly()
        pose = field_feed.Motion(reel, clip)
        with self.assertRaisesRegex(ValueError, "mechanism"):
            field_contacts.match_feed(pose, pose, "example", "unsupported", 14)
        with self.assertRaisesRegex(ValueError, "duration"):
            field_contacts.match_feed(pose, pose, "example", "tube", 31)
        with self.assertRaisesRegex(ValueError, "belt"):
            field_contacts.belt_posture(pose, pose, 23)
        with self.assertRaisesRegex(ValueError, "MSR"):
            field_contacts.msr(pose, 48)

    def test_motion_phase_maps_both_sides_of_the_latch(self):
        sample = {
            "source_frames": 95,
            "iw4_frames": 80,
            "magazine": "source-magazine",
            "source_event": 51,
            "iw4_event": 43,
        }
        points = [field_cadence.relative(sample, f) for f in range(96)]
        self.assertEqual(points[0], 0)
        self.assertEqual(points[-1], 1)
        self.assertEqual(points[50], 42 / 80)
        self.assertEqual(points[51], 43 / 80)
        self.assertTrue(all(x < y for x, y in itertools.pairwise(points)))
        sample["magazine"] = "target-magazine"
        self.assertEqual(field_cadence.relative(sample, 51), 43 / 80)
        self.assertAlmostEqual(field_cadence.relative(sample, 25.5), 21.5 / 80)
        with self.assertRaises(ValueError):
            field_cadence.relative(sample, 96)
        with self.assertRaises(ValueError):
            field_cadence.relative(dict(sample, iw4_event=0), 25)

    def test_separate_magazine_release_and_single_shell(self):
        note = {
            "profile": "hamr",
            "action": "reloadAnim",
            "magazine": "target-magazine",
            "iw4_frames": 60,
            "source_frames": 80,
            "iw4_event": 40,
            "source_event": 50,
        }
        moves = [("fly_mp7_mag_out", 8), ("fly_hamr_mag_out", 24), ("fly_hamr_mag_in", 50)]
        clicks = field_cadence.index_notes(note, moves)
        self.assertNotEqual(clicks[0][0], clicks[1][0])
        self.assertAlmostEqual(clicks[-1][1], 38 / 60)
        start = dict(note, profile="ksg", action="reloadStartAnim", magazine="")
        self.assertEqual(field_cadence.index_notes(start, [("fly_ksg_shell_in", 30)]), [])
        loop = dict(note, profile="ksg", magazine="tube", iw4_frames=26, iw4_event=15)
        self.assertAlmostEqual(field_cadence.index_notes(loop, [("fly_ksg_shell_in", 50)])[0][1], 11 / 26)
        with self.assertRaises(ValueError):
            field_cadence.index_notes(note, [("unreviewed_marker", 2)])

    def test_world_remix_keeps_the_registered_slot(self):
        import field_classic_mix
        import numpy as np

        mix = field_classic_mix.Bank(None)
        x = 0.25 * np.sin(np.arange(3400).reshape(-1, 1) * 0.08)
        a = mix.add(("test", 1), x, (1, 1), ["test"], "note")
        with self.assertRaisesRegex(ValueError, "registered"):
            mix.world("u", "reload", [(a, 0.3)], 1800, replace=True)
        pair = mix.world("u", "reload", [(a, 0.3)], 1800)
        original = mix.streams.copy()
        changed = mix.world("u", "reload", [(a, 0.5)], 1800, replace=True)
        self.assertEqual(pair, changed)
        self.assertEqual(len(mix.mapping), 2)
        self.assertEqual(mix.streams[a], original[a])
        self.assertNotEqual(mix.streams[pair], original[pair])


if __name__ == "__main__":
    unittest.main()
