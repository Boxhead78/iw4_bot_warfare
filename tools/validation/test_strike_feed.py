"""Verify the display adapter against synthetic local scripts only."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import strike_feed as feed


class Display(unittest.TestCase):
    base = b"before\r\n\t" + feed.CALL + b"\r\nafter\r\n"

    def test_only_the_feed_call_changes(self):
        with patch.object(feed, "KNOWN", sha256(self.base).hexdigest()):
            data = feed.files(self.base)
        self.assertEqual(set(data), feed.FILES)
        self.assertEqual(data[feed.SOURCE].replace(feed.REPLACE, feed.CALL), self.base)
        self.assertEqual(data[feed.SOURCE].count(feed.REPLACE), 1)
        hook = data[feed.HOOK].decode("ascii")
        self.assertEqual(hook.count("precacheitem("), len(feed.DEVICES))
        for key in (*feed.DEVICES, *feed.HELD):
            name = feed.visual(key)
            self.assertIn(f'level.bw_feed["{key}"] = "{name}";', hook)
            if key in feed.HELD:
                self.assertIn("weapons/mp/" + name, feed.strike_weapons.files())
                continue
            fields = data["weapons/mp/" + name].decode("ascii").split("\\")
            self.assertEqual(fields[0], "WEAPONFILE")
            values = dict(zip(fields[1::2], fields[2::2], strict=True))
            self.assertEqual(values["killIcon"], feed.strike_assets.ICONS[key])
            self.assertEqual(values["inventoryType"], "exclusive")
            self.assertNotIn("gunModel", values)
            self.assertNotIn("damage", values)

    def test_unknown_scripts_keep_the_original_feed(self):
        self.assertEqual(feed.files(None), {})
        self.assertEqual(feed.files(self.base), {})
        for data in (b"", self.base * 2):
            with patch.object(feed, "KNOWN", sha256(data).hexdigest()):
                with self.assertRaises(ValueError):
                    feed.files(data)
        with self.assertRaises(ValueError):
            feed.definition("dogs", "broken\\label")

    def test_both_mounts_must_agree(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as temp:
            path = Path(temp)
            with zipfile.ZipFile(path / "a", "w") as archive:
                archive.writestr(feed.SOURCE, self.base)
            with zipfile.ZipFile(path / "b", "w") as archive:
                archive.writestr(feed.SOURCE, self.base[1:])
            with zipfile.ZipFile(path / "c", "w") as archive:
                archive.writestr("other", b"")
            self.assertEqual(feed.read([path / "a"]), self.base)
            self.assertIsNone(feed.read([path / "c"]))
            for name in ("b", "c"):
                with self.assertRaises(ValueError):
                    feed.read([path / "a", path / name])
