"""Synthetic data for delayed-projectile alias and isolated playback checks."""

import io
from pathlib import Path
import struct
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import field_audio
import field_local
from validation import weapon_projectile_cues as flight

WEAPON = {"flight": "bw_flight", "shots": ["bw_last", "bw_shot"]}


def arsenal(*rows):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for i, row in enumerate(rows):
            archive.writestr(f"weapons/mp/item_{i}", row)
    data.seek(0)
    return data


def sound(time, slot, voice, name, duration):
    return f"BWCUE78 {time} {slot} {voice} {name} 3 0 -1 {duration} 0.4 1 0 1"


class ProjectileSounds(unittest.TestCase):
    def test_only_custom_grenade_flights_are_repeated(self):
        weapon = r"WEAPONFILE\weaponType\grenade\projectileSound\bw_flight\fireSoundPlayer\bw_shot"
        result = flight.records(arsenal(
            weapon.replace("grenade", "projectile"),
            weapon.replace("bw_flight", "stock"),
            weapon + r"\lastShotSoundPlayer\bw_last" + "\\",
            r"WEAPONFILE\guidedMissileType\None\guidedMissileType\None",
        ))
        self.assertEqual(result, {"item_2": WEAPON})

    def test_conflicting_definition_cannot_hide_a_flight(self):
        with self.assertRaisesRegex(ValueError, "Ambiguous"):
            flight.records(arsenal(r"WEAPONFILE\projectileSound\bw_bad\projectileSound\bw_good"))
        for bad in ("other", r"WEAPONFILE\missing"):
            with self.assertRaises(ValueError):
                flight.records(arsenal(bad))

    def test_each_take_loops(self):
        label = "bw_flight"
        sample = struct.pack("<3h", 0, 3, 0)
        data = field_audio.fixture({label: ((sample, sample), dict(loop=True, flags=4))})
        linked = field_local.payload(data)
        self.assertEqual(flight.takes(linked, label), 2)
        second = linked.index(label.encode() + b"\0") + len(label) + 1 + flight.ALIAS.size
        with self.assertRaisesRegex(ValueError, "Invalid flight list"):
            flight.takes(linked[:second + 1], label)
        edited = bytearray(linked)
        edited[second + struct.calcsize("<7i7f")] &= 0xfe
        with self.assertRaisesRegex(ValueError, "take 2"):
            flight.takes(edited, label)

    def test_no_alias_guessing(self):
        body = field_audio.alias("bw_flight", bytes(16), loop=True)
        for data in (b"", body + body, body[:8] + bytes(4) + body[12:]):
            with self.assertRaises(ValueError):
                flight.takes(data, "bw_flight")

    def test_periodic_snapshots_do_not_count_as_restarts(self):
        lines = [
            sound(100, 8, 41, "bw_last", 510),
            sound(190, 10, 0, "bw_flight", 0),
            sound(301, 8, 41, "bw_last", 510),
            "BWSTOP78 611 8 41",
            sound(902, 10, 0, "bw_flight", 0),
            "BWSTOP78 1711 10 0",
        ]
        self.assertEqual(flight.single_shot(lines, WEAPON), {"delay_ms": 90, "lifetime_ms": 1521})
        with self.assertRaisesRegex(ValueError, "got 1 and 2"):
            flight.single_shot(lines + [sound(1800, 10, 0, "bw_flight", 0)], WEAPON)

    def test_several_voices_and_missing_flight_fail(self):
        shot = sound(100, 0, 41, "bw_shot", 500)
        moving = sound(191, 8, 42, "bw_flight", 600)
        duplicate = sound(214, 9, 43, "bw_flight", 600)
        with self.assertRaisesRegex(ValueError, "got 1 and 2"):
            flight.single_shot([shot, moving, duplicate], WEAPON)
        with self.assertRaisesRegex(ValueError, "got 1 and 0"):
            flight.single_shot([shot], WEAPON)
        with self.assertRaisesRegex(ValueError, "Not an active flight"):
            flight.single_shot([shot, moving], WEAPON)

    def test_loop_must_stop_on_the_same_channel(self):
        lines = [sound(100, 0, 41, "bw_shot", 500), sound(110, 8, 0, "bw_flight", 0)]
        for end in ("", "BWSTOP78 310 9 0", "BWSTOP78 310 8 1", "BWSTOP78 10 8 0"):
            with self.assertRaisesRegex(ValueError, "No recorded end of flight"):
                flight.single_shot(lines + [end], WEAPON)

    def test_inactive_or_early_voice_does_not_count(self):
        shot = sound(100, 0, 41, "bw_shot", 500)
        cue = sound(110, 8, 0, "bw_flight", 0)
        for bad in (cue.replace("0.4", "nan"), cue.replace("0.4", "0"), cue.replace("3 0 -1", "3 1 -1")):
            with self.assertRaisesRegex(ValueError, "Inactive sound"):
                flight.single_shot([shot, bad], WEAPON)
        with self.assertRaisesRegex(ValueError, "Not an active flight"):
            flight.single_shot([sound(90, 8, 0, "bw_flight", 0), shot], WEAPON)


if __name__ == "__main__":
    unittest.main()
