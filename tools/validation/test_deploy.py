"""Verify two-copy transactions using disposable files and a synthetic local mod."""
from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import deploy


class InstallTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path.cwd())
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.recovery = base / "recovery"
        self.client = base / "client"
        self.server = base / "server"
        self.staging = base / "staging"
        self.staging.mkdir()
        self.roots = [self.client, self.server]
        for root in self.roots:
            path = root / deploy.PACKAGE
            path.parent.mkdir(parents=True)
            with zipfile.ZipFile(path, "x") as z:
                z.writestr("retained.txt", root.name)
            settings = root / deploy.career.MOUNTS[0]
            settings.parent.mkdir(parents=True)
            self.settings = b"".join(f"{key},weapon,0,\n".encode() for key in deploy.career.NATIVE)
            with zipfile.ZipFile(settings, "x") as z:
                z.writestr(deploy.career.UNLOCK, self.settings)
            (root / "iw4x.exe").write_bytes(b"test")
            route = root / deploy.MOD / "scriptdata/waypoints/mp_test_wp.csv"
            route.parent.mkdir(parents=True)
            route.write_text("test")
        (self.server / "Start-Server.ps1").write_text("original")
        (self.server / "userraw").mkdir()
        self.originals = self.contents()
        self.data = base / "source"
        (self.data / "server").mkdir(parents=True)
        for file in deploy.SERVER_FILES:
            (self.data / "server" / Path(file).name).write_text("new script")
        patchers = [
            patch.object(deploy, "ROOT", self.data),
            patch.object(deploy.build, "SOURCES", ()),
            patch.object(deploy, "rotation", return_value={"mp_test": ("stock", ["war"])}),
        ]
        for item in patchers:
            item.start()
            self.addCleanup(item.stop)
        console = redirect_stdout(io.StringIO())
        console.__enter__()
        self.addCleanup(console.__exit__, None, None, None)

    def contents(self):
        return {p: p.read_bytes() for root in self.roots for p in root.rglob("*") if p.is_file()}

    def prepare(self, baseline=None):
        deploy.prepare(self.client, self.server, self.staging, self.recovery, baseline)

    def fake_inventory(self):
        inv = deploy.inventory
        module = self.staging / inv.MODULE
        module.write_bytes(b"synthetic release")
        for root in self.roots:
            (root / inv.MODULE).write_bytes(root.name.encode())
        self.originals = self.contents()
        context = patch.multiple(
            inv, EXECUTABLE=deploy.digest(self.client / "iw4x.exe"), RELEASE=deploy.digest(module),
            ORIGINALS={deploy.digest(root / inv.MODULE) for root in self.roots},
        )
        context.start()
        self.addCleanup(context.stop)
        return module

    def local_assets(self):
        media = {}
        for rel in deploy.frontend_local.FILES:
            p = self.staging / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(("local media " + rel).encode())
            media[rel] = deploy.digest(p)
        switch = patch.object(deploy.frontend_local, "FILES", media)
        switch.start()
        self.addCleanup(switch.stop)
        return media

    def test_paired_briefings_are_client_only_reversible_and_all_or_none(self):
        module = self.fake_inventory()
        media = {}
        for folder in ("", "wide/"):
            rel = deploy.briefings.BASE + folder + "mp_rust.bwi"
            p = self.staging / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(("test projection " + folder).encode("ascii"))
            media[rel] = deploy.digest(p)
        with patch.object(deploy.briefings, "files", return_value=media):
            before = self.contents()
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True,
                           inventory_module=module, local_briefings=self.staging)
            self.assertEqual(self.contents(), before)
            deploy.change(self.recovery, "apply")
            deploy.change(self.recovery, "check")
            for rel, digest in media.items():
                self.assertEqual(deploy.digest(self.client / rel), digest)
                self.assertFalse((self.server / rel).exists())
                with self.assertRaises(ValueError):
                    deploy.check_target("server", rel)
            with self.assertRaises(ValueError):
                deploy.check_target("client", deploy.briefings.BASE + "mp_unrelated.bwi")
            records = [dict(role="client", file=k, before=None, after=v) for k, v in media.items()]
            pair = [dict(role=k, file=deploy.inventory.MODULE, after=deploy.inventory.RELEASE)
                    for k in ("client", "server")]
            for previous in (deploy.inventory.SCOUT_REPORTS, deploy.inventory.BARREL_MOTION):
                older = [dict(row, after=previous) for row in pair]
                deploy.check_menu_set(older + records)
                self.assertIn(previous, deploy.inventory_versions())
                self.assertNotEqual(previous, deploy.inventory.RELEASE)
            for bad in (records, pair + records[:1], pair + records * 2,
                        pair + [dict(row, role="server") for row in records],
                        pair + [dict(row, before="foreign") for row in records],
                        pair + [dict(row, after="damaged") for row in records]):
                with self.assertRaises(ValueError):
                    deploy.check_menu_set(bad)
            deploy.change(self.recovery, "restore")
            self.assertEqual(self.contents(), before)

    def test_existing_lobby_pair_can_upgrade_but_cannot_run_new_cues_alone(self):
        module = self.fake_inventory()
        inv = deploy.inventory
        for root in self.roots:
            (root / inv.MODULE).write_bytes(b"paired lobby without sound references")
        old = deploy.digest(self.client / inv.MODULE)
        field = self.staging / "test-handling.ff"
        field.write_bytes(b"local weapon cues")
        before = self.contents()
        roots = dict(client=self.client, server=self.server)
        for stamp in ("LOCAL_HANDLING_SHA", "LOCAL_TRANSFER_SHA", "LOCAL_SOUND_SHA"):
            with self.subTest(stamp=stamp), patch.object(inv, "MATCH_LOBBY", old), patch.object(
                deploy.field_local, stamp, deploy.digest(field)
            ), patch.object(deploy.field_local, "check_release", return_value=True):
                self.assertEqual(deploy.inventory_plan(roots, module), dict.fromkeys(roots, old))
                with self.assertRaisesRegex(ValueError, "Local weapon cues"):
                    deploy.prepare(self.client, self.server, None, self.recovery,
                                   packages_only=True, local_field=field)
                self.assertFalse(self.recovery.exists())
            self.assertEqual(self.contents(), before)

    def test_theme_upgrades_the_pair_and_restores_without_game_assets(self):
        module = self.fake_inventory()
        media = self.local_assets()
        inv = deploy.inventory
        for root in self.roots:
            (root / inv.MODULE).write_bytes(b"earlier private inventory")
        old = deploy.digest(self.client / inv.MODULE)
        with patch.object(inv, "PREVIOUS", old):
            roots = dict(client=self.client, server=self.server)
            current = deploy.inventory_plan(roots, None)
            self.assertEqual(current, {"client": old, "server": old})
            with self.assertRaisesRegex(ValueError, "qualified menu"):
                deploy.menu_assets(roots, self.staging, current, old)
            before = self.contents()
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True,
                           inventory_module=module, local_menu=self.staging)
            self.assertEqual(self.contents(), before)
            for rel in media:
                (self.staging / rel).unlink()
            for op in ("apply", "check", "apply"):
                deploy.change(self.recovery, op)
            for rel, expected in media.items():
                self.assertEqual(deploy.digest(self.client / rel), expected)
                self.assertFalse((self.server / rel).exists())
            for op in ("restore", "restore"):
                deploy.change(self.recovery, op)
            self.assertEqual(self.contents(), before)

    def test_theme_rejects_missing_changed_or_repurposed_files(self):
        self.fake_inventory()
        media = self.local_assets()
        roots = dict(client=self.client, server=self.server)
        target = deploy.inventory.RELEASE
        current = dict.fromkeys(roots, target)
        entries = deploy.menu_assets(roots, self.staging, current, target)
        self.assertEqual(len(entries), len(media))
        modules = [dict(role=role, file=deploy.inventory.MODULE, before=target, after=target) for role in roots]
        items = [dict(role=role, file=rel, before=None, after=expected) for role, rel, _, expected in entries]
        deploy.check_menu_set(modules + items)
        for forbidden in (items, modules + items[:-1], modules + items * 2,
                          modules + [dict(r, role="server") for r in items],
                          modules + [dict(r, after="changed") for r in items]):
            with self.assertRaises(ValueError):
                deploy.check_menu_set(forbidden)
        for rel in media:
            with self.assertRaises(ValueError):
                deploy.check_target("server", rel)
        rel = next(iter(media))
        other = self.client / rel
        other.parent.mkdir(parents=True)
        other.write_bytes(b"my own theme")
        with self.assertRaisesRegex(ValueError, "unrelated"):
            deploy.menu_assets(roots, self.staging, current, target)
        self.assertEqual(other.read_bytes(), b"my own theme")
        other.unlink()
        (self.staging / rel).write_bytes(b"unrecognized")
        with self.assertRaisesRegex(ValueError, "Unverified"):
            deploy.menu_assets(roots, self.staging, current, target)
        (self.staging / rel).unlink()
        with self.assertRaisesRegex(ValueError, "Unverified"):
            deploy.menu_assets(roots, self.staging, current, target)

    def test_paired_pool_installs_the_script_without_touching_server_settings(self):
        for name in ("bw_maps.csv", "bw_settings.cfg", "bw_rotation.pool", "bw_rotation.cfg"):
            (self.server / "userraw" / name).write_bytes(b"personal")
        with self.assertRaisesRegex(ValueError, "matching inventory"):
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, update_launcher=True)
        module = self.fake_inventory()
        before = self.contents()
        deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True,
                       inventory_module=module, update_launcher=True)
        self.assertEqual(self.contents(), before)
        deploy.change(self.recovery, "apply")
        deploy.change(self.recovery, "check")
        self.assertEqual((self.server / "Start-Server.ps1").read_text(), "new script")
        self.assertFalse((self.client / "Start-Server.ps1").exists())
        for name in ("bw_maps.csv", "bw_settings.cfg", "bw_rotation.pool", "bw_rotation.cfg"):
            self.assertEqual((self.server / "userraw" / name).read_bytes(), b"personal")
        deploy.change(self.recovery, "restore")
        self.assertEqual(self.contents(), before)

    def test_inventory_pair_and_expanded_menu_are_reversible(self):
        module = self.fake_inventory()
        deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, inventory_module=module)
        self.assertEqual(self.originals, self.contents())
        module.unlink()
        for op in ("apply", "check", "apply"):
            deploy.change(self.recovery, op)
        inv = deploy.inventory
        self.assertEqual(deploy.inventory_plan(dict(client=self.client, server=self.server), None),
                         {"client": inv.RELEASE, "server": inv.RELEASE})
        for root in self.roots:
            self.assertEqual((root / inv.MODULE).read_bytes(), b"synthetic release")
            with zipfile.ZipFile(root / deploy.MENU_PACKAGE) as package:
                guns = deploy.build.arsenal_profiles
                self.assertEqual(package.read(guns.PAIR_TABLE), guns.pairing_table(extended=True))
                self.assertTrue(set(guns.weapon_files(extended=True)) <= set(package.namelist()))
        for op in ("restore", "restore"):
            deploy.change(self.recovery, op)
        self.assertEqual(self.originals, self.contents())

    def test_inventory_partial_or_foreign_changes_are_refused(self):
        module = self.fake_inventory()
        inv = deploy.inventory
        roots = dict(client=self.client, server=self.server)
        with self.assertRaises(ValueError):
            deploy.check_target("server", inv.MODULE)
        with self.assertRaises(ValueError):
            deploy.inventory_plan(roots, self.client / inv.MODULE)
        (self.client / inv.MODULE).write_bytes(module.read_bytes())
        with self.assertRaisesRegex(ValueError, "same inventory"):
            deploy.inventory_plan(roots, None)
        (self.client / inv.MODULE).write_bytes(b"unexpected module")
        with self.assertRaisesRegex(ValueError, "Unexpected IW4x"):
            deploy.inventory_plan(roots, module)
        (self.client / inv.MODULE).write_bytes(b"client")
        deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, inventory_module=module)
        plan = self.recovery / "plan.json"
        records = json.loads(plan.read_text())
        record = next(r for r in records["files"] if r["file"] == inv.MODULE)
        record["after"] = "0" * 64
        plan.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "Unexpected IW4x"):
            deploy.change(self.recovery, "apply")
        records["files"].remove(record)
        plan.write_text(json.dumps(records))
        with self.assertRaisesRegex(ValueError, "Incomplete inventory"):
            deploy.change(self.recovery, "apply")
        self.assertEqual(self.originals, self.contents())

    def test_motion_upgrade_roundtrips_an_installed_theme_and_older_inventory_pair(self):
        module = self.fake_inventory()
        media = self.local_assets()
        inv = deploy.inventory
        roots = dict(client=self.client, server=self.server)
        for root in self.roots:
            (root / inv.MODULE).write_bytes(b"previous menu build")
        before = deploy.digest(self.client / inv.MODULE)
        for rel in media:
            target = self.client / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((self.staging / rel).read_bytes())
        snapshot = self.contents()
        with patch.object(inv, "FRONTEND", before):
            self.assertEqual(deploy.inventory_plan(roots, None), dict.fromkeys(roots, before))
            old = [dict(role="client", file=k, before=None, after=v) for k, v in media.items()]
            old += [dict(role=k, file=inv.MODULE, before=inv.PREVIOUS, after=before) for k in roots]
            deploy.check_inventory_pair(roots, old)
            deploy.check_menu_set(old)
            old[-1]["after"] = inv.RELEASE
            with self.assertRaisesRegex(ValueError, "module pair"):
                deploy.check_inventory_pair(roots, old)
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, inventory_module=module)
            self.assertEqual(self.contents(), snapshot)
            for op in ("apply", "check", "apply"):
                deploy.change(self.recovery, op)
            for rel, expected in media.items():
                self.assertEqual(deploy.digest(self.client / rel), expected)
                self.assertFalse((self.server / rel).exists())
            for root in self.roots:
                self.assertEqual(deploy.digest(root / inv.MODULE), inv.RELEASE)
            deploy.change(self.recovery, "restore")
        self.assertEqual(self.contents(), snapshot)

    def test_lobby_update_keeps_the_model_table_pair_available_for_rollback(self):
        module = self.fake_inventory()
        inv = deploy.inventory
        roots = dict(client=self.client, server=self.server)
        for root in self.roots:
            (root / inv.MODULE).write_bytes(b"model tables without lobby preview")
        before = deploy.digest(self.client / inv.MODULE)
        snapshot = self.contents()
        with patch.object(inv, "MODEL_TABLES", before):
            self.assertEqual(deploy.inventory_plan(roots, None), dict.fromkeys(roots, before))
            with self.assertRaisesRegex(ValueError, "lobby preview module"):
                deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
            self.assertFalse(self.recovery.exists())
            self.assertEqual(self.contents(), snapshot)
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, inventory_module=module)
            for op in ("apply", "check"):
                deploy.change(self.recovery, op)
            for root in self.roots:
                self.assertEqual(deploy.digest(root / inv.MODULE), inv.RELEASE)
            deploy.change(self.recovery, "restore")
            self.assertEqual(self.contents(), snapshot)

    def test_expanded_model_tables_require_matching_upgrade_and_retain_saved_rollback(self):
        module = self.fake_inventory()
        inv = deploy.inventory
        roots = dict(client=self.client, server=self.server)
        for root in self.roots:
            (root / inv.MODULE).write_bytes(b"previous equipment release")
        before = deploy.digest(self.client / inv.MODULE)
        snapshot = self.contents()
        with patch.object(inv, "MOTION", before):
            for prior in (inv.PREVIOUS, inv.FRONTEND, inv.MOTION):
                records = [dict(role=role, file=inv.MODULE, before=prior, after=before) for role in roots]
                deploy.check_inventory_pair(roots, records)
            with self.assertRaisesRegex(ValueError, "extended model table"):
                deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
            self.assertFalse(self.recovery.exists())
            self.assertEqual(self.contents(), snapshot)
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, inventory_module=module)
            for op in ("apply", "check"):
                deploy.change(self.recovery, op)
            for root in self.roots:
                self.assertEqual(deploy.digest(root / inv.MODULE), inv.RELEASE)
            deploy.change(self.recovery, "restore")
        self.assertEqual(self.contents(), snapshot)

    def test_private_model_and_weapon_indexes_have_disjoint_configstrings(self):
        inv = deploy.inventory
        self.assertEqual(inv.MODEL_CAPACITY, 2304)
        self.assertEqual((inv.MODEL_CAPACITY - 1).bit_length(), 12)
        # r5562 x64 has 512 native model slots and 1200 lower weapon indexes.
        # The remaining ranges must fit in the gamestate's 13-bit field.
        first = 4139 + inv.CAPACITY - 1200
        models = [1125 + i if i < 512 else first + i - 512 for i in range(inv.MODEL_CAPACITY)]
        self.assertEqual(models[511:513], [1636, 6011])
        self.assertEqual(models[1023:1025], [6522, 6523])
        self.assertEqual(models[-1], 7802)
        rumbles = range(models[-1] + 1, models[-1] + 33)
        indexes = [*range(4139, first), *models, *rumbles]
        self.assertEqual(len(set(indexes)), len(indexes))
        self.assertEqual(max(indexes), 7834)
        self.assertLess(max(indexes), 1 << 13)
        for source in ("ModelCache.hpp", "ModelCache.cpp", "ConfigStrings.hpp", "ConfigStrings.cpp"):
            self.assertIn("Components/Modules/" + source, inv.SOURCES)
        self.assertNotEqual(inv.MOTION, inv.RELEASE)

    def test_scripted_models_use_the_same_width_as_player_attachments(self):
        inv = deploy.inventory
        text = (
            b"// Note that the loop that registers models stops here\n"
            b"    for (const Reference& r : references) {}\n"
            b"      static const std::unordered_set<std::string> fieldsToUpdate = {"
        )
        model = inv.model_tables("ModelCache.cpp", text)
        self.assertIn(b"lerp.u.scriptMover.xModelIndex", model)
        self.assertIn(b"mover->bits != oldBitLength", model)
        self.assertIn(b"Set(&mover->bits, newBitLength)", model)
        self.assertIn(f"PROTOCOL == 0x{inv.PROTOCOL:X}".encode(), model)
        self.assertEqual((inv.MODEL_CAPACITY - 1).bit_length(), 12)
        # One Flag on Matmata formerly sent the low nine bits of the flag ID.
        self.assertEqual(1058 & 511, 34)
        for slot in (34, 511, 512, 1024, 1058, 2048, inv.MODEL_CAPACITY - 1):
            self.assertEqual(slot & ((1 << (inv.MODEL_CAPACITY - 1).bit_length()) - 1), slot)
        with self.assertRaisesRegex(ValueError, "model table"):
            inv.model_tables("ModelCache.cpp", text.replace(b"fieldsToUpdate", b"otherFields"))

    def test_inventory_build_is_bounded_and_excludes_menu_instrumentation(self):
        inv = deploy.inventory
        self.assertEqual(inv.PROTOCOL, 17053)
        self.assertEqual(inv.CAPACITY, 3072)
        self.assertNotIn(inv.RELEASE, inv.ORIGINALS)
        source = Path(inv.__file__).with_name("inventory.inc").read_text()
        self.assertIn(f"PROTOCOL == 0x{inv.PROTOCOL:X}", source)
        self.assertIn("Weapon::WEAPON_LIMIT - 1", source)
        self.assertIn("bits = 12", source)
        self.assertNotIn("bwTestUI", source)
        equipment = Path(inv.__file__).with_name("equipment.inc").read_text(encoding="ascii")
        for token in ("bwTestUI", "BWPOSE", "Logger::", "ready.txt"):
            self.assertNotIn(token, equipment)
        self.assertIn("Game::EF_FIRING", equipment)
        self.assertIn("Game::EV_RELOAD_FROM_EMPTY", equipment)
        self.assertNotEqual(inv.FRONTEND, inv.RELEASE)
        for target in inv.SOURCES:
            with self.assertRaisesRegex(ValueError, "revision"):
                inv.render(target, b"wrong revision")

    def test_apply_and_restore_are_repeatable(self):
        self.prepare()
        self.assertEqual(self.originals, self.contents())
        for _ in range(2):
            for op in ("apply", "check", "apply"):
                deploy.change(self.recovery, op)
            for root in self.roots:
                with zipfile.ZipFile(root / deploy.PACKAGE) as z:
                    self.assertEqual(z.read("retained.txt").decode(), root.name)
            self.assertEqual((self.server / "Start-Server.ps1").read_text(), "new script")
            for op in ("restore", "restore"):
                deploy.change(self.recovery, op)
            self.assertEqual(self.originals, self.contents())

    def test_compact_package_retires_only_the_known_arena_row(self):
        fm = deploy.field_maps
        key = "mp_lab"
        rel = fm.rel(key)
        source = b'{\nmap "mp_lab"\n}\n'
        sample = self.data / "mod.ff"
        sample.write_bytes(b"synthetic test marker")
        original = self.data / "order.txt"
        original.write_bytes(source)
        approved = {key: {"metadata_sha256": deploy.digest(original)}}
        for root in self.roots:
            path = root / rel
            path.parent.mkdir(parents=True)
            path.write_bytes(fm.port(source, key, approved[key]["metadata_sha256"]))
        before = self.contents()
        flags = {"local_field": sample, "packages_only": True}
        with self.assertRaises(ValueError):
            deploy.prepare(self.client, self.server, None, self.recovery, **flags)
        self.assertFalse(self.recovery.exists())
        self.assertEqual(self.contents(), before)
        with patch.object(fm, "rotation", return_value={key: ("port", ["war"])}), \
                patch.object(fm, "read_base", return_value=b"synthetic"), \
                patch.object(deploy, "read_catalog", return_value=approved), \
                patch.object(deploy.field_local, "PUBLIC_SHA", deploy.strike_assets.distribution.digest(deploy.strike_assets.RUNTIME, "mod.ff")), \
                patch.object(deploy.field_local, "LOCAL_SHA", deploy.digest(sample)):
            deploy.prepare(self.client, self.server, None, self.recovery, **flags)
            self.assertEqual(self.contents(), before)
            deploy.change(self.recovery, "apply")
            deploy.change(self.recovery, "check")
            for root in self.roots:
                self.assertEqual((root / rel).read_bytes(), source)
                self.assertEqual((root / deploy.MOD / "mod.ff").read_bytes(), sample.read_bytes())
                with zipfile.ZipFile(root / deploy.MENU_PACKAGE) as archive:
                    self.assertNotIn(fm.BASE, archive.namelist())
                    self.assertIn(b"mp_lab,bw_patrol,", archive.read(fm.TABLE))
                    belt = "weapons/mp/" + deploy.build.strike_weapons.BELT
                    self.assertIn(b"viewmodel_bw_rotary_ads_fire", archive.read(belt))
            deploy.change(self.recovery, "restore")
        self.assertEqual(self.contents(), before)
        with self.assertRaises(ValueError):
            fm.port(source + b"\n", key, approved[key]["metadata_sha256"], compact=True)

    def test_native_shepherd_port_transaction_is_scoped_and_reversible(self):
        fm = deploy.field_maps
        name = "mp_testport"
        metadata = b'{\n\tmap "mp_testport"\n\tgametype "war"\n}\n'
        rel = fm.rel(name)
        for root in self.roots:
            path = root / rel
            path.parent.mkdir(parents=True)
            path.write_bytes(metadata)
        approved = {name: {"metadata_sha256": deploy.digest(self.client / rel)}}
        maps = {key: ("stock", ["war"]) for key in ["mp_rust", *fm.LOCAL]}
        maps[name] = ("port", ["war"])
        base = b'\n'.join(b'{ map "' + key.encode() + b'" }' for key in ["mp_rust", *sorted(fm.LOCAL), "mp_other"])
        original = self.contents()
        with patch.object(fm, "rotation", return_value=maps), patch.object(fm, "read_base", return_value=base), \
                patch.object(fm, "read_catalog", return_value=approved), patch.object(deploy, "read_catalog", return_value=approved):
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True, native_hounds=True)
            self.assertEqual(self.contents(), original)
            for role in ("client", "server"):
                saved = self.recovery / "originals" / role / rel
                self.assertEqual(saved.read_bytes(), metadata)
            deploy.change(self.recovery, "apply")
            deploy.change(self.recovery, "check")
            for root in self.roots:
                with zipfile.ZipFile(root / deploy.MENU_PACKAGE) as archive:
                    self.assertEqual(archive.read(fm.BASE).count(b"dependency"), 1)
                    self.assertIn(b'map "mp_rust"\n    dependency', archive.read(fm.BASE))
                    self.assertNotIn(b"mp_other", archive.read(fm.TABLE))
                    self.assertIn(b"mp_testport,", archive.read(fm.TABLE))
                changed = (root / rel).read_bytes()
                self.assertEqual(changed.replace(fm.ROW, b""), metadata)
                self.assertEqual(fm.port(changed, name, approved[name]["metadata_sha256"]), changed)
                with self.assertRaises(ValueError):
                    fm.port(changed.replace(b"war", b"dom"), name, approved[name]["metadata_sha256"])
            deploy.change(self.recovery, "restore")
        self.assertEqual(self.contents(), original)

    def test_preflight_has_no_side_effects_on_drift(self):
        self.prepare()
        (self.server / "userraw/bw_maps.csv").write_text("another edit")
        prior = self.contents()
        with self.assertRaises(ValueError):
            deploy.change(self.recovery, "apply")
        self.assertEqual(prior, self.contents())

    def test_existing_install_preserves_maps_and_exports_ui_profiles_and_career(self):
        deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
        plan = json.loads((self.recovery / "plan.json").read_text())
        self.assertEqual({(item["role"], item["file"]) for item in plan["files"]}, {
            (role, path) for role in ("client", "server") for path in (deploy.PACKAGE, deploy.MENU_PACKAGE, *deploy.ASSET_PATHS)
        })
        deploy.change(self.recovery, "apply")
        deploy.change(self.recovery, "check")
        for root in self.roots:
            with zipfile.ZipFile(root / deploy.MENU_PACKAGE) as archive:
                profiles = deploy.build.arsenal_profiles
                expected = profiles.weapon_files(extended=False)
                expected[profiles.PAIR_TABLE] = profiles.pairing_table()
                expected.update(deploy.build.arsenal_menu.files())
                # This fixture has no local IW4x macro archive. The built menu
                # must invoke only the original row macros in that case.
                front = deploy.build.arsenal_menu.FRONT
                expected[front] = deploy.build.arsenal_preview.menu(expected[front], None)
                self.assertNotIn(b'BW_HIT_CAC_PRIMARY_WEAPON(', archive.read(front))
                expected.update(deploy.career.files(self.settings))
                expected.update(deploy.field_maps.files())
                expected.update(deploy.build.strike_weapons.files())
                self.assertEqual(archive.namelist(), sorted([deploy.build.MENU, *expected]))
                self.assertFalse((self.client / deploy.FRONTEND).exists())
                self.assertEqual([k for k, v in expected.items() if archive.read(k) != v], [])
            for key, sha in deploy.strike_assets.validate().items():
                self.assertEqual(deploy.version(root / deploy.MOD / key), sha)
            with zipfile.ZipFile(root / deploy.PACKAGE) as archive:
                self.assertEqual(archive.read("retained.txt"), root.name.encode())
        self.assertEqual((self.server / "Start-Server.ps1").read_bytes(),
                         self.originals[self.server / "Start-Server.ps1"])
        deploy.change(self.recovery, "restore")
        self.assertEqual(self.originals, self.contents())

    def test_legacy_frontend_is_scoped_to_the_mod_and_recoverable(self):
        menu = self.client / deploy.MENU_PACKAGE
        deploy.build.build_menu(menu, self.settings)
        front = self.client / deploy.FRONTEND
        front.parent.mkdir(parents=True)
        with zipfile.ZipFile(menu) as old:
            data = old.read(deploy.build.arsenal_menu.FRONT)
        front.write_bytes(data)
        before = self.contents()
        self.prepare()
        for _ in range(2):
            for op in ("apply", "check", "apply"):
                deploy.change(self.recovery, op)
            self.assertFalse(front.exists())
            for op in ("restore", "restore"):
                deploy.change(self.recovery, op)
            self.assertEqual(before, self.contents())

    def test_protects_a_locally_edited_loose_menu(self):
        deploy.build.build_menu(self.client / deploy.MENU_PACKAGE, self.settings)
        front = self.client / deploy.FRONTEND
        front.parent.mkdir(parents=True)
        front.write_bytes(deploy.build.arsenal_menu.HEADER.encode("ascii") + b"// local changes")
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "edited frontend"):
            self.prepare()
        self.assertEqual(before, self.contents())

    def test_strike_feed_never_shadows_a_private_callback(self):
        feed = deploy.build.strike_feed
        sample = b"before\n" + feed.CALL + b"\nafter\n"
        for root in self.roots:
            with zipfile.ZipFile(root / deploy.career.MOUNTS[0], "a") as archive:
                archive.writestr(feed.SOURCE, sample)
        with patch.object(feed, "KNOWN", feed.sha256(sample).hexdigest()):
            foreign = self.client / "userraw" / feed.SOURCE
            foreign.parent.mkdir(parents=True)
            foreign.write_bytes(b"keep this custom file")
            before = self.contents()
            with self.assertRaisesRegex(ValueError, "loose file"):
                self.prepare()
            self.assertEqual(self.contents(), before)
            foreign.unlink()
            with zipfile.ZipFile(self.server / deploy.PACKAGE, "a") as archive:
                archive.writestr(feed.HOOK.upper(), b"private")
            before = self.contents()
            with self.assertRaisesRegex(ValueError, "private mod"):
                deploy.prepare(self.client, self.server, None, self.recovery.with_name("conflict"), packages_only=True)
            self.assertEqual(self.contents(), before)

    def test_unrelated_asset_zone_is_protected(self):
        foreign = self.server / deploy.MOD / "mod.ff"
        foreign.write_bytes(b"other owner's local zone")
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "unrelated mod"):
            self.prepare()
        self.assertEqual(before, self.contents())

    def test_mismatched_progression_blocks_install_before_any_writes(self):
        with zipfile.ZipFile(self.server / deploy.career.MOUNTS[0], "w") as archive:
            archive.writestr(deploy.career.UNLOCK, self.settings + b"other,feature,7,\n")
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
        self.assertEqual(self.contents(), before)

    def test_protects_unrelated_frontend(self):
        path = self.client / deploy.FRONTEND
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("custom user menu")
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "unrelated"):
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
        with self.assertRaises(ValueError):
            deploy.check_target("server", deploy.FRONTEND)
        self.assertEqual(before, self.contents())

    def test_protects_unrelated_package_in_the_menu_slot(self):
        with zipfile.ZipFile(self.client / deploy.MENU_PACKAGE, "x") as archive:
            archive.writestr("other.menu", "another mod")
        before = self.contents()
        with self.assertRaisesRegex(ValueError, "unrelated"):
            deploy.prepare(self.client, self.server, None, self.recovery, packages_only=True)
        self.assertEqual(before, self.contents())

    def test_restore_keeps_independent_changes(self):
        self.prepare()
        deploy.change(self.recovery, "apply")
        (self.server / "Start-Server.ps1").write_text("changed after install")
        prior = self.contents()
        for op in ("check", "restore"):
            with self.assertRaises(ValueError):
                deploy.change(self.recovery, op)
            self.assertEqual(prior, self.contents())

    def test_rollback_rejects_tampered_backup_and_inputs(self):
        self.prepare()
        saved = self.recovery / "originals/server/Start-Server.ps1"
        saved.write_text("not the backup")
        with self.assertRaises(ValueError):
            deploy.change(self.recovery, "apply")
        self.assertEqual(self.contents(), self.originals)

    def test_baseline_and_hard_link_guards(self):
        baseline = self.staging / "baseline.json"
        baseline.write_text(json.dumps([["server", "Start-Server.ps1", "mismatch"]]))
        with self.assertRaises(ValueError):
            self.prepare(baseline)
        self.assertEqual(self.contents(), self.originals)
        (self.staging / "linked").hardlink_to(self.server / "Start-Server.ps1")
        with self.assertRaises(ValueError):
            deploy.protected(self.server, "Start-Server.ps1", writable=True)

    def test_paths_are_scoped(self):
        for name in ("../private.txt", "a////b", "c:/a", "x:secret", "/x", "x\\y"):
            with self.assertRaises(ValueError):
                deploy.protected(self.client, name)
        for name in ("Start-Server.ps1", "userraw/serverbots.cfg", "usermaps/mp_a/mp_b.ff"):
            with self.assertRaises(ValueError):
                deploy.check_target("client", name)
