"""Synthetic tests of draw cue ownership, without any mounted weapon data."""

import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import field_draw as draw


def sample(key):
    item = draw.PROFILES[key]
    slots = dict(zip(draw.SLOTS, draw.clips(key), strict=True))
    events = {clip: draw.expected(key, slot) for slot, clip in slots.items()}
    sounds = sorted({n for notes in events.values() for n in notes})
    fields = {
        **slots,
        "raiseSound": "bw_cf_" + item.remote,
        "raiseSoundPlayer": "bw_cf_" + item.local,
        "firstRaiseSound": "bw_cf_" + item.remote,
        "other": "unrelated",
        "notetrackSoundMap": "\n".join(f"{n} {n}" for n in sounds),
    }
    data = "\\".join(["WEAPONFILE", *(part for pair in fields.items() for part in pair)]).encode()
    return data, events


class DrawTests(unittest.TestCase):
    def test_owner_only_and_idempotent(self):
        names = draw.targets()
        self.assertEqual(len(names), 57)
        for path, key in names.items():
            with self.subTest(path=path):
                data, events = sample(key)
                fixed = draw.update(path, data, events)
                old = b"\\raiseSoundPlayer\\bw_cf_" + draw.PROFILES[key].local.encode()
                self.assertEqual(fixed, data.replace(old, b"\\raiseSoundPlayer\\"))
                self.assertEqual(draw.update(path, fixed, events), fixed)
        self.assertEqual(draw.update("weapons/mp/m4_mp", b"native", {}), b"native")

    def test_no_silent_or_wrong_animation_even_on_second_pass(self):
        for key in draw.PROFILES:
            path = next(p for p, v in draw.targets().items() if v == key)
            data, events = sample(key)
            for raw in (data, draw.update(path, data, events)):
                for name in events:
                    for m in ([], ["generic"], 2 * list(events[name])):
                        with self.subTest(key=key, clip=name), self.assertRaises(ValueError):
                            draw.update(path, raw, {**events, name: m})
                for broken in (
                    raw.replace(b"\\quickRaiseAnim\\", b"\\unknown\\"),
                    raw.replace(b"\\firstRaiseSound\\", b"\\firstRaiseSound\\bad"),
                    raw.replace(b"\\raiseSoundPlayer\\", b"\\raiseSoundPlayer\\incorrect"),
                    raw + b"\\raiseSound\\also",
                    raw + b"\\firstRaiseSoundPlayer\\fallback",
                    raw + b"\\orphan",
                    raw.replace(b" bw_cf_", b" wrong_", 1),
                ):
                    with self.assertRaises(ValueError):
                        draw.update(path, broken, events)

    def test_only_empty_quick_tracks_receive_an_existing_lift(self):
        bank = Mock()
        names = ["joint", "end", "bw_cf_071", "bw_cf_101"]
        bank.slot.side_effect = names.index
        source = SimpleNamespace(slots=names)

        def read(zone, clip):
            self.assertIs(source, zone)
            regular = clip.endswith("_5")
            notes = [(1, 1.0)]
            if regular:
                notes.insert(0, (2 if "m4classic" in clip else 3, 0.0))
            return SimpleNamespace(
                head=b"meta",
                frames=13 if regular else 23,
                notes=notes,
                rotations={0: "R"},
                positions={0: "T"},
            )

        draw.add_markers(bank, source, read)
        self.assertEqual(bank.store.call_count, 2)
        for call, which in zip(bank.store.call_args_list, ("m4classic", "g36c"), strict=True):
            clip, data = call.args
            self.assertEqual(clip, draw.clips(which)[2])
            self.assertEqual(data.frames, 23)
            self.assertEqual(data.rotations, {0: "R"})
            self.assertEqual(data.positions, {0: "T"})
            self.assertEqual(data.notes, [(2 if which == "m4classic" else 3, 0.0), (1, 1.0)])

        def changed(zone, name):
            clip = read(zone, name)
            if clip.frames == 23:
                clip.notes.insert(0, (2, 0.0))
            return clip

        with self.assertRaises(ValueError):
            draw.add_markers(bank, source, changed)
