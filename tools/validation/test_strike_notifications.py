"""The mod's extension must leave stock splash row indices intact."""
from pathlib import Path
import tempfile
import sys
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import strike_notifications as notes


class Notices(unittest.TestCase):
    base = b"uav,a,b,,1,0,1,1,1,sound,,killstreak\r\nnuke,,,,,,,,,,,\r\nhelicopter_minigun,,,,,,,,,,,"

    def test_build_extends_without_overwriting_existing_ids(self):
        for body in (self.base, self.base + b"\r\n"):
            files = notes.files(body)
            self.assertEqual(set(files), notes.FILES)
            self.assertTrue(files[notes.TABLE].startswith(body))
            rows = files[notes.TABLE].decode("ascii").splitlines()[3:]
            labels = files[notes.STRINGS].decode("ascii")
            self.assertIn('REFERENCE "BW_REWARD_N"', labels)
            awards = files[notes.weapon_awards.TABLE].decode("ascii").splitlines()
            self.assertEqual(len(rows), 32 + len(awards))
            self.assertTrue(all(s.split(",")[0] == t.split(",")[0] for s, t in zip(rows[32:], awards)))
            self.assertTrue(all(s.endswith(",bw_marks") for s in rows[32:]))
            rows = rows[:32]
            cards = [r.split(",") for r in rows[-2:]]
            self.assertEqual([r[0] for r in cards], ["bw_used_osprey", "bw_destroyed_osprey"])
            for fields in cards:
                self.assertEqual(len(fields), 12)
                self.assertEqual(fields[1:3], [fields[0].upper()] * 2)
                self.assertEqual(fields[9:], ["null", "", "playercard_splash"])
                self.assertIn(f'REFERENCE "{fields[1]}"', labels)
            self.assertIn('LANG_ENGLISH "Osprey Gunner"', labels)
            rows = rows[:-2]
            generated = {k for k in notes.strike_assets.ICONS if k not in ("paint", "marksman")}
            for line in rows:
                cells = line.split(",")
                self.assertEqual(len(cells), 12)
                key = cells[0].removeprefix("bw_earned_")
                generated.remove(key)
                self.assertEqual(cells[3], notes.strike_assets.ICONS[key])
                self.assertEqual(cells[-1], "splash")
                self.assertIn('REFERENCE "' + cells[2] + '"', labels)
            self.assertFalse(generated)

    def test_downlevel_installations_and_mismatch(self):
        self.assertEqual(notes.files(None), {})
        self.assertIsNone(notes.matching([None, None]))
        for different in (None, self.base[:-1]):
            with self.assertRaises(ValueError):
                notes.matching([self.base, different])
        for bad in (b"", self.base[6:], self.base + b"\nforeign", notes.files(self.base)[notes.TABLE],
                    self.base + b"\nBW_Used_Osprey,,,,,,,,,,,", self.base + b"\nbw_destroyed_osprey,,,,,,,,,,,"):
            with self.assertRaises(ValueError):
                notes.files(bad)

    def test_duplicate_mounts_are_checked_byte_for_byte(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            root = Path(temp)
            for path in notes.career.MOUNTS:
                archive = root / path
                archive.parent.mkdir(parents=True, exist_ok=True)
                with zipfile.ZipFile(archive, "x") as f:
                    f.writestr(notes.TABLE, self.base)
            self.assertEqual(notes.local(root), self.base)
            with zipfile.ZipFile(archive, "w") as f:
                f.writestr(notes.TABLE, self.base + b"\r\n")
            with self.assertRaises(ValueError):
                notes.local(root)
