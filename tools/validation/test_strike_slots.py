"""Check the binding inventory and key visibility without mounting game data."""

import json
import re
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import strike_slots as slots

MAIN = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")


class SlotTests(unittest.TestCase):
    def test_only_scripted_rewards_and_the_shared_airframe_need_a_binding(self):
        sources = [MAIN, *[p.read_text("ascii") for p in (ROOT / "maps/mp/bots").glob("_bw_*.gsc")]]
        registry = re.compile(r'register\( "(\w+)", "(?:assault|support)", \d+, "[^"]+", "[^"]+", "(\w*)"')
        records = registry.findall("\n".join(sources))
        target = [key for key, native in records if not native or key == "osprey"]
        self.assertCountEqual(target, slots.ORDER)
        self.assertEqual(len(slots.NAMES), len(set(slots.NAMES.values())))
        self.assertNotIn("chopper", slots.NAMES)
        with self.assertRaises(ValueError):
            slots.texture("predator")

    def test_clear_margins_and_independent_art(self):
        names = set()
        shapes = set()
        for key in slots.ORDER:
            with self.subTest(key=key):
                image = slots.texture(key)
                self.assertEqual(image[:4], b"IWi\x08")
                self.assertEqual(struct.unpack_from("<3H", image, 10), (64, 64, 1))
                self.assertEqual(struct.unpack_from("<4I", image, 16), (len(image),) * 4)
                self.assertEqual(len(image), 32 + 64 * 64 * 4)
                cells = list(struct.iter_unpack("4B", image[32:]))
                self.assertTrue(all(b == g == r for b, g, r, _ in cells))
                self.assertFalse(
                    any(
                        a
                        for i, (_, _, _, a) in enumerate(cells)
                        if min(i % 64, i // 64, 63 - i % 64, 63 - i // 64) < 4
                    )
                )
                self.assertGreater(sum(a >= 200 and r >= 210 for _, _, r, a in cells), 123)
                self.assertGreater(sum(a >= 100 and r < 60 for _, _, r, a in cells), 150)
                shapes.add(bytes(r >= 170 and a >= 128 for _, _, r, a in cells))
                names.add(image)
        self.assertEqual(len(names), len(slots.ORDER))
        self.assertEqual(len(shapes), len(slots.ORDER))

    def test_zone_and_precache_match(self):
        with tempfile.TemporaryDirectory() as path:
            target = Path(path).resolve() / "trial"
            order = ["material,retain"]
            textures = slots.prepare(target, order)
            self.assertEqual(order, ["material,retain", *("material," + n for n in slots.NAMES.values())])
            with self.assertRaises(ValueError):
                slots.prepare(target, [])
            with self.assertRaises(ValueError):
                slots.prepare(target / "dup", order)
            sample = b'init()\n{\n\tlevel.bw_feed = [];\n\tlevel.bw_feed["old"] = "untouched";\n}\n'
            bound = slots.bind(sample)
            self.assertTrue(bound.endswith(sample))
            self.assertTrue(bound.startswith(b"main()\n"))
            self.assertNotIn(b"precacheshader", bound)
            self.assertEqual(MAIN.count("precacheshader( badge );"), 1)
            self.assertIn("badge = actionIcon( offer );", MAIN)
            with self.assertRaises(ValueError):
                slots.bind(bound)
            with self.assertRaises(ValueError):
                slots.bind(sample[1:])
            for uid, name in slots.NAMES.items():
                with self.subTest(uid=uid):
                    self.assertEqual(bound.count(f'level.bw_actionIcons["{uid}"] = "{name}";'.encode()), 1)
                    self.assertIn("images/" + name + ".iwi", textures)
                    material = json.loads((target / "raw/materials" / (name + ".json")).read_text("ascii"))
                    self.assertEqual(material["textures"][0]["image"], name)

    def test_slot_ownership_and_cleanup(self):
        ui = MAIN[MAIN.index("\nhidePrompt()\n") : MAIN.index("\nstartMoab( id )\n")]
        for token in (
            "setactionslot(",
            "giveweapon(",
            "takeweapon(",
            "newclienthudelem(",
            "settext(",
            "setshader(",
        ):
            self.assertNotIn(token, ui.lower())
        for token in ("meterPart(", "self.bw_lastPrompt", "self.bw_readyIcon", "self.bw_meter"):
            self.assertNotIn(token, MAIN)
        self.assertIn('self getweaponhudiconoverride( "actionslot4" ) == self.bw_actionIcon', ui)
        self.assertIn("native.bw_osprey", ui)
        self.assertIn("active != self.bw_actionIcon", ui)
        self.assertIn("queue[queue.size - 1].id", ui)
        self.assertIn("self isUsingRemote()", ui)
        self.assertIn("level.hardcoreMode", ui)
        self.assertIn('self.sessionstate != "playing"', ui)
        self.assertIn('self notifyonplayercommand( "bw_call", "+actionslot 4" )', MAIN)
        self.assertIn('self.pers["bw_ready"] = queue;\n\tself updatePrompt();', MAIN)
        self.assertIn("victim hidePrompt();", MAIN)
        self.assertIn("player hidePrompt();", MAIN)


if __name__ == "__main__":
    unittest.main()
