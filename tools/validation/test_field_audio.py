"""Synthetic fixtures only. The optional libraries and game archives stay local."""

from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import arsenal_profiles as profiles
import field_audio as sound
import field_local as loc
import field_maps
import strike_notifications as rewards
import strike_weapons as equipment


def unpack(data):
    kind, *parts = data.decode("ascii").split("\\")
    if kind != "WEAPONFILE" or len(parts) % 2:
        raise ValueError("Invalid fixture")
    return dict(zip(parts[::2], parts[1::2]))


class LocalRecordings(unittest.TestCase):
    def test_synthetic_loaded_sound_timing_and_loop_bit(self):
        for channels in (1, 2):
            name = "bw_test"
            sample = struct.pack("<6h", 0, 2000, -10, 0, 345, 0) * channels
            args = dict(channel=11, channels=channels, gain=0.47, near=450, reach=8000, flags=36)
            body = sound.alias(name, sample, **args)
            offsets = 12 + len(name) + 1
            header = struct.unpack_from("<7i7fi4fii3fi", body, offsets)
            self.assertEqual(header[11:13], (450, 8000))
            self.assertEqual(header[14], (11 << 9) | 0x80 | 36)
            held = sound.alias(name, sample, loop=True, **args)
            self.assertEqual(len(body), len(held))
            self.assertEqual(sum(a != b for a, b in zip(body, held)), 1)
            clip = body.index(b"bw_test.wav\0")
            fields = struct.unpack_from("<11i", body, clip - 44)
            self.assertEqual(fields[3:9], (len(sample), 22050, 16, channels, 6, 2 * channels))
            self.assertEqual(body[clip + 12 : clip + 12 + len(sample)], sample)

    def test_native_variations_use_distinct_recordings_and_correct_rates(self):
        takes = tuple(struct.pack("<h", i) * (16 + 2 * i) for i in range(5))
        body = sound.alias("bw_test", takes, channels=2, rate=44100)
        self.assertEqual(struct.unpack_from("<iii", body), (-1, -1, 5))
        for i, take in enumerate(takes):
            token = ("bw_test" + (f"_{i}" if i else "") + ".wav\0").encode("ascii")
            pos = body.index(token)
            self.assertEqual(body.count(token), 1)
            fields = struct.unpack_from("<11i", body, pos - 44)
            self.assertEqual(fields[3:9], (len(take), 44100, 16, 2, 8 + i, 4))
            self.assertEqual(body[pos + len(token):pos + len(token) + len(take)], take)
        zone = loc.payload(sound.fixture({"bw_a": (takes, {}), "bw_b": (takes, dict(rate=48000))}))
        self.assertEqual(struct.unpack_from("<11i", zone, zone.index(b"bw_b_4.wav\0") - 44)[4], 48000)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            sound.fixture({"bw_a": (takes, {}), "bw_a_1": (bytes(8), {})})
        for invalid in ((), takes * 2, (b"\x00",), (None,), (bytes(4), bytes(0))):
            with self.assertRaises(ValueError):
                sound.alias("bw_test", invalid)
        for rate in (0, 96000, 48000.0):
            with self.assertRaises(ValueError):
                sound.alias("bw_test", takes, rate=rate)

    def test_large_stereo_event_does_not_inherit_the_animation_limit(self):
        sample = b"\x3c\x06\x09\xfa" * 46000
        bank = {"bw_first": (sample, dict(channels=2)), "bw_end": (bytes(64), {})}
        zone = loc.payload(sound.fixture(bank))
        self.assertIn(b"bw_first.wav\0" + sample, zone)
        self.assertIn(b"bw_end.wav\0", zone)
        self.assertGreater(struct.unpack_from("<I", zone, 8)[0], len(sample))

    def test_malformed_mix_and_out_of_range_metadata_are_refused(self):
        with self.assertRaises(ValueError):
            sound.fixture({})
        for raw in (b"", b"\0", bytes(33 * 44100)):
            with self.assertRaises(ValueError):
                sound.alias("bw_bad", raw)
        for args in (
            dict(gain=0),
            dict(channel=64),
            dict(flags=1),
            dict(near=3, reach=3),
            dict(channels=5),
            dict(duck=-1),
            dict(pitch=(2.0, 0.9)),
        ):
            with self.assertRaises(ValueError):
                sound.alias("bw_bad", bytes(12), **args)
        with self.assertRaises(ValueError):
            sound.alias("bad/name", bytes(16))

    def test_every_local_map_selects_the_same_acoustic_build(self):
        with self.assertRaises(ValueError):
            field_maps.files(recordings=True)
        a = field_maps.files(compact=True)[field_maps.TABLE].splitlines()
        b = field_maps.files(compact=True, recordings=True)[field_maps.TABLE].splitlines()
        self.assertEqual([x.rsplit(b",", 1)[0] for x in b], a)
        self.assertTrue(all(x.endswith(b",bw_sound") for x in b[1:]))
        self.assertNotIn(b"bw_sound", field_maps.files()[field_maps.TABLE])

    def test_award_aliases_cover_all_new_series_without_replacing_native_cues(self):
        old = b"".join(k + b"," * 11 + b"\n" for k in (b"uav", b"nuke", b"helicopter_minigun"))
        public = rewards.files(old)
        private = rewards.files(old, recordings=True)
        self.assertEqual(public[rewards.STRINGS], private[rewards.STRINGS])
        self.assertTrue(private[rewards.TABLE].startswith(old))
        rows = [s.split(",") for s in private[rewards.TABLE].decode().splitlines()[3:]]
        names = {r[0].removeprefix("bw_earned_"): r[9] for r in rows if r[11] == "splash"}
        cards = [r for r in rows if r[11] == "playercard_splash"]
        self.assertEqual([r[9] for r in cards], ["null", "null"])
        self.assertEqual(len(names), 30)
        self.assertEqual(names.keys(), sound.AWARD_BO.keys() | sound.AWARD_MW.keys() | sound.SHARED.keys())
        self.assertEqual(len({n for n in names.values() if n.startswith("bw_ready_")}), 18)
        self.assertEqual(names["assaultdrone"], "bw_ready_talon")
        self.assertEqual(names["jugger"], names["reconarmor"])
        self.assertNotIn(b"bw_ready_", public[rewards.TABLE])

    def test_reward_events_respect_the_weapon_and_perspective(self):
        with self.assertRaises(ValueError):
            equipment.files(recordings=True)
        for local in (False, True):
            for data in equipment.files(compact=local).values():
                self.assertNotIn(b"bw_roll_", data)
                self.assertNotIn(b"bw_drum_", data)
        data = equipment.files(compact=True, recordings=True)
        parts = [unpack(data["weapons/mp/" + n]) for n in (equipment.BELT, equipment.LAUNCHER)]
        rotor, launcher = parts
        self.assertEqual(rotor["loopFireSoundPlayer"], "bw_roll_owner")
        for suffix, lift in (("", "bw_roll_lift_world"), ("Player", "bw_roll_up")):
            self.assertEqual(rotor["firstRaiseSound" + suffix], lift)
            self.assertEqual(rotor["raiseSound" + suffix], lift)
        notes = rotor["notetrackSoundMap"].splitlines()
        self.assertEqual(notes.count("weap_rpd_raise_plr bw_roll_up"), 1)
        self.assertIn("weap_rpd_drop_plr weap_rpd_drop_plr", notes)
        for name in ("", "weap_rpd_raise_plr weap_smg_raise", "\n".join(notes)):
            with self.assertRaisesRegex(ValueError, "belt draw"):
                sound.apply_reward({"notetrackSoundMap": name}, True)
        self.assertEqual(rotor["stopFireSound"], "bw_tail_world")
        self.assertEqual(rotor["adsFireAnim"], "viewmodel_bw_rotary_ads_fire")
        self.assertEqual(launcher["fireSoundPlayer"], "bw_drum_owner")
        self.assertEqual(launcher["fireSound"], "bw_drum_world")
        self.assertEqual(
            [s.split()[1] for s in launcher["notetrackSoundMap"].splitlines()],
            ["bw_drum_open", "bw_drum_eject", "bw_drum_load", "bw_drum_close"],
        )

    def test_replay_motor_has_a_distinct_loop_on_the_handling_channel(self):
        raw = struct.pack("<2h", 13, -9) * round(22050 * 32 * 0.052)
        args = dict(channels=2, channel=25, loop=True, flags=4, duck=0.9, gain=0.63)
        pcm, mix = sound.replay_motor(raw, args)
        self.assertEqual(pcm, raw)
        self.assertEqual(mix, dict(args, channel=17))
        self.assertTrue(args["loop"])
        self.assertEqual(args["channel"], 25)
        label = "bw_roll_replay"
        data = sound.alias(label, pcm, **mix)
        flags = struct.unpack_from("<7i7fi", data, 13 + len(label))[-1]
        self.assertEqual(flags, (17 << 9) | 0x80 | 4 | 1)
        with self.assertRaisesRegex(ValueError, "cycle"):
            sound.replay_motor(raw[:-4], args)
        for replacement in (dict(loop=False), dict(channels=1)):
            with self.assertRaisesRegex(ValueError, "looped stereo"):
                sound.replay_motor(raw, {**args, **replacement})

    def test_shots_do_not_leak_between_equipment_variants(self):
        public = profiles.weapon_files()
        private = profiles.weapon_files(recordings=True)
        self.assertEqual(set(public), set(private))
        for key, info in profiles.PROFILES.items():
            for attachments in profiles.variants(info):
                name = "weapons/mp/" + profiles.weapon_name(key, attachments)
                before = unpack(public[name])
                after = unpack(private[name])
                if key not in sound.FIRE:
                    self.assertEqual(before, after)
                    continue
                quiet = "silencer" in attachments
                for event in ("fireSound", "lastShotSound"):
                    owner = sound.firearm(key, int(quiet))
                    world = None if quiet else sound.firearm(key, 2)
                    if owner:
                        before[event + "Player"] = owner
                    if world:
                        before[event] = world
                if key == "m1216":
                    notes = before["notetrackSoundMap"]
                    for phase, short in (("clipin", "in"), ("clipout", "out")):
                        namekey = "weap_aa12_" + phase + "_plr"
                        notes = notes.replace(" " + namekey, " bw_feed_" + short)
                    before["notetrackSoundMap"] = notes + "\nweap_spas12_open_plr bw_feed_index"
                self.assertEqual(before, after, name)
