"""Synthetic tests for the owner and bystander sound audit."""

import io
import struct
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_audio
from validation import weapon_sound_space as mix


def arsenal(*rows):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for i, row in enumerate(rows):
            archive.writestr(f"weapons/mp/w{i}_mp", "WEAPONFILE\\" + row)
    return data


def sound(alias, bus, variants=1):
    return field_audio.alias(alias, tuple(b"\x01\x00" * 120 for _ in range(variants)), channel=bus)


def runtime():
    return [f"BWBUS92 {number} {item[0]} {item[1]} 0 1 32 1 0" for number, item in mix.CHANNELS.items()]


class WeaponChannels(unittest.TestCase):
    def test_find_both_perspectives_including_markers(self):
        rows = mix.bindings(
            arsenal(
                r"raiseSound\bw_remote\firstRaiseSound\bw_remote\raiseSoundPlayer\bw_owner",
                "notetrackSoundMap\\start bw_plr\nmag bw_owner\\putawaySound\\weap_putaway_npc\\",
            )
        )
        self.assertEqual(mix.groups(rows), ({"bw_remote"}, {"bw_owner"}, {"bw_owner", "bw_plr"}))
        self.assertEqual(rows["bw_remote"], {"raiseSound", "firstRaiseSound"})

    def test_refuse_shared_owner_marker_or_field_even_across_weapons(self):
        for key in ("firstRaiseSoundPlayer\\bw_lift", "notetrackSoundMap\\start bw_lift"):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "shared"):
                mix.groups(mix.bindings(arsenal("raiseSound\\bw_lift", key)))

    def test_corrupt_bindings_do_not_reduce_coverage(self):
        for raw in (
            "reloadSound\\a\\reloadSound\\b",
            "emptyFireSound",
            "notetrackSoundMap\\start",
            r"raiseSound\bw_bad value",
            "fireSound\\stock",
        ):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                mix.bindings(arsenal(raw))

    def test_each_local_and_remote_take(self):
        uses = {"bw_world": {"reloadSound"}, "bw_owner": {"reloadSoundPlayer"}}
        good = sound("bw_world", 16, 4) + sound("bw_owner", 17, 2)
        report = mix.verify(uses, good)
        self.assertEqual((report["takes"], report["channels"]), (6, {16: 4, 17: 2}))
        for remote, owner in ((17, 17), (16, 16), (25, 17), (16, 3)):
            with (
                self.subTest(remote=remote, owner=owner),
                self.assertRaisesRegex(ValueError, "Wrong channel"),
            ):
                mix.verify(uses, sound("bw_world", remote) + sound("bw_owner", owner))

    def test_reject_one_bad_take_in_a_variant_list(self):
        uses = {"bw_world": {"reloadEmptySound"}}
        data = bytearray(sound("bw_world", 16, 4))
        start, _ = mix.records(data, uses)["bw_world"][2]
        struct.pack_into("<i", data, start + 56, (17 << 9) | 0x80)
        with self.assertRaisesRegex(ValueError, "take 3"):
            mix.verify(uses, data)

    def test_linked_list_must_be_unique_complete_and_audible(self):
        uses = {"bw_near": {"emptyFireSound"}}
        body = sound("bw_near", 16)
        offset, _ = mix.records(body, uses)["bw_near"][0]
        silent = bytearray(body)
        struct.pack_into("<f", silent, offset + 28, 0)
        for data in (b"", body + body, body[: offset + 30], silent):
            with self.subTest(size=len(data)), self.assertRaises(ValueError):
                mix.verify(uses, data)

    def test_loaded_buses_and_take_count_must_match(self):
        uses = {"bw_near": {"raiseSound"}}
        body = sound("bw_near", 16)
        lines = runtime() + ["BWCHANNEL bw_near 1 16 0 0"]
        self.assertEqual(mix.verify(uses, body, lines)["aliases"], 1)
        for trace in (
            lines[:-1],
            lines[1:],
            runtime() + ["BWCHANNEL bw_near 1 17"],
            runtime() + ["BWCHANNEL bw_near 2 16"],
            lines + ["BWBUS92 16 reload2d 0"],
            lines + ["BWCHANNEL bw_near 2 16"],
        ):
            with self.subTest(row=trace[-1]), self.assertRaises(ValueError):
                mix.verify(uses, body, trace)

    def test_separate_animation_layer_does_not_replace_a_world_cue(self):
        for alias, bus in mix.LAYER.items():
            uses = {alias: {mix.NOTES}}
            self.assertEqual(mix.verify(uses, sound(alias, bus))["notes"], 1)
            with self.assertRaisesRegex(ValueError, "Wrong channel"):
                mix.verify(uses, sound(alias, 16 if bus == 3 else 3))
            with self.assertRaisesRegex(ValueError, "Wrong channel"):
                mix.verify({alias: {"raiseSoundPlayer", mix.NOTES}}, sound(alias, bus))

    def test_new_markers_require_a_local_channel(self):
        uses = {"bw_gear": {mix.NOTES}}
        self.assertEqual(mix.verify(uses, sound("bw_gear", 17))["notes"], 1)
        for bus in mix.WORLD:
            with self.assertRaisesRegex(ValueError, "Wrong channel"):
                mix.verify(uses, sound("bw_gear", bus))


if __name__ == "__main__":
    unittest.main()
