"""Install a verified Bot Warfare release into two local IW4x copies, with rollback."""
from __future__ import annotations

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shutil
import uuid
import zipfile

import psutil

import briefings
import build
import career
import field_maps
import field_local
import frontend_local
import iw4x_inventory as inventory
import paired_release
import strike_assets
from port_adapters import PORTS, make_local_adapter
from stage_ports import ROOT, SUFFIXES, digest, is_link, read_catalog, rotation

MOD = "mods/mp_bots"
PACKAGE = MOD + "/z_svr_bots.iwd"
MENU_PACKAGE = MOD + "/" + build.MENU_IWD
FRONTEND = "userraw/" + build.arsenal_menu.FRONT
ASSET_PATHS = tuple(MOD + "/" + key for key in strike_assets.FILES)
# Published release hashes only. A mod.ff from a different mod must survive.
PREVIOUS_ASSETS = {
    "mod.ff": {"c4ad9ba9f0016ba15585b7edb05aa904b1f550c0384e3738434f709a86293507",
               "cbcac7eb0ef69adfa948d70f3534ff40edc2fb6e67251ef17fcabb639be79767",
               "715eb7811a95375b007a868ad540cfe47c8a5025ecaa3b5b9404da174e553d67",
               "b63e81ab17761696ba4664a9a8eb0ac0d41504bf50c95f4d948bf1f41ae4f367",
               "808cdf61123751e17d4c3df5bfa1063ec1a39153dd2329453cb1d2f5cc42d153",
               "cf6e9ffe675d4887d2505864c4d847b70ce4df9f4893605217b90f3b42d87c96",
               "36fa15cb7addbd08e5cf716c586602ad4910b8291e2ace08b3300b9ecc004131",
               "5dde17f7a3e2ae18125ab780941ac1c32b42b5da8b78a58e70b378fb909f2d3c",
               "759cbbebc9d053991d9ed3f191aa155664ab06a276bf690a7a16638dbaab3fda",
               "a17314f4e6a233bf175a68e77d0fd22358cb05dc0b87843cd63ccc44945f8b00",
               "2c38ede8e1b8d96a6eb54992569485dbe09aefe371796b260fb42d6cfccb42b5",
               "75829069f4b692898c1a33a918aa62edccd1e055020c8ffca3c802d133827af1",
               "126fa3db4d59803c2598fe398cfe6ab4afaae6c64c12364f95c641f4388ddbda",
               "c33e7a848cfd344abdb5ffdad6942c723b1d8b062e01293a1caa772b18bf318d",
               "eae7442eae42f42dcb1f652fc6a87f3ffd50c46cb0306bee7302978f910ef8a7",
               "b21eb629b51f0367be3cf29ffb0ee3321719d7f41535245630f4d7096a4a4096",
               "9e603acd9af731130303c0e999dfa837676eebdab3c435788790105c13527c90",
               "c2d23b1c23f193530880426cbef7b9c0da8701dd4ffd8684213d6a0eab1bcab9",
               "24d1c18a8c986314b46de6a9a45fd6ce618c32e459fe08c0515fbdd54ac2bc36",
               "fa6d165e949767fce024c52087a6da899b0d1fa2de8cc0607f7a854c565839ee",
               "5783f6e49470e204b025b19d3ad2203e808cb42a648e452662a364380c060a4d",
               "bd8a92020e5053f4b4e65a74afee52f16c97aa4f24d0dfaad232a1db8fe32de1",
               "5443ff0c92ca664e03b68239e998791689e8cc41653850176a32c766dbddc0bf"},
    "bw_assets.iwd": {"171b8d8951dbfae2dfc58a854be087f8f6264554b60ebeba6e1f36672d50e35a",
                      "1da377b1323cb062ff18dd620935c99e53dad598cf1a4dbd4e7371bb1084b9c8",
                      "31ad0cbe5766fc9a70230325bb57c5fec3614fa64892c1fba3d46b826e9f9bee",
                      "4d075e750142095a90c658195e3a083f1672eca26bb71eeb10caa66d6ba57c7b",
                      "eddb1de421ff5a807441af35ae8baf9fd5383c35d6bd572953ac9c43712669ff",
                      "6c42e2e1895ffa9652c4fc7674f40e707509a127e9cde1e0af39e578ae896725",
                      "dccebed2f5fc1032b00587af8c10001136309eba5a6274fe1ee9c739cf0c4c36",
                      "a57fbd94a68323f4e34f6b3415d8e8c23557268445954601095f381f6c0e3835",
                      "8b9a9a0e47267275c83537f9bc153c2c7be1c8f5031c02146655693cbfae7308",
                      "78930aa96f376e26ef9327c62d9e49b1540946784e1cac5f632f8b7ab4069d6d",
                      "295452f6f768b825f136e77b10b719637960165ae9974682aeadc0ec99ef700e",
                      "b05f8d0258ae0be477f4a227bd0af20a0a6a25139d89a959bc900a9698676c9c",
                      "a5459b108ce8f6292aee1919a3e8f2a2dfd71d970f18102e4de8e853675f0f12",
                      "4e41d3c545e67f198d751279b743ea78f3cdc274bfd8ddeea8bce4322d591955",
                      "a54e21c6bd8630317b059ae5aa2dc5880e3c26405f8ff3c1ebdde0ca792698ec",
                      "f50b55b7f46acce0529f9b296c07d2403b5ba860993db6a769406e1a4c7906b6",
                      "9a707d63fcc0a137ef7e9c0cc399e5da0d843252efdb8466939e285fb302f34d"},
}
# Accept known previous menu packages without replacing unrecognized local edits.
PREVIOUS_UI = {
    # Before the original M14 and M21 were separated from the Mk 14.
    "e3af78f7b7011602b9a15894e8160c3b27464baa299ee3b046575d4a4bfb0d20",
    # Class focus and spawn music, before the full local handling pass.
    "26c5c97b611a032c43879e7379c4c27ed1e828570aa650f3290a3e9281dff80f",
    # Last two-sided package before the intermission menu was added.
    "a4e33077d59ccbf08e7abd706a88f1a64b70594da68a1ec11d525d822eed9483",
    "f130c94406cf4ee886bb195192dc1cc3e9eb7e4931d1e92e117a3e9b8add3f4b",
    "a42caf88e77d0fa975c61293c95c4822d94f0f4f6a30881b1e68ac985fb8db0b",
    "6803ae81d20121e658823eec439c22756657684d093e9a82a472079d042cb58b",
    "0e43ed8e5439d109e9fcc7a4fd3f3425c4b5d8a917aa8594dc04374067550404",
    "c7677a5a4c2d2597c78fec9fc9807af16bf0bb7e0108c8c20c887cd7cc0e47b7",
    "5147bfb398387ca7ef033b0370f30c7aed560cf3e2f99caa4f1a202e95dc4968",
    "ba5b94feb8c791729f97725a443654463f2af1bb74fb27dbdb9f1bb79f76efc9",
    "fc28ce8f9ad5a9719b5ea7b9f22f7971505c30e389204000760d28ca901b17c4",
    "c27f1183fde4846700dc148df66da26ad080763fa6e25cc223012908b37b4f8b",
    "5732bb6eabedc8af07b445bb0c01ed611d3aff090b65aba6a90a435980cedad0",
    "158a4f5a98f951e3ce6f43692a35afb77776558c017ab1dd18f8eddaa0b34b27",
    "793e68673aaf2ba65c29449f392b6b65c510c245a7e8afad1c5bb59df593adce",
    "6600a22b0ff4ef224c89695ec243fb95a3b0c2696477846534e0296fd8b4e55c",
    "85b6159d60700b122e66b046be53f1bb7912f2d5117c5a9b5906051198648ea9",
    "7ec4358d5af2915305d5e150a148beeb06a16b4a41d25b6d2d8c303d73369986",
}
SERVER_FILES = ("Start-Server.ps1", "userraw/bw_settings.cfg", "userraw/bw_maps.csv")


def protected(root: Path, relative: str, *, writable=False):
    """Reject arbitrary paths, alternate streams, symlinks, junctions and shared destinations."""
    items = relative.split("/")
    if not all(re.fullmatch(r"[a-zA-Z0-9._-]+", key) and key not in (".", "..") for key in items):
        raise ValueError(f"Invalid installation path {relative}")
    path = root
    for part in items:
        path /= part
        if os.path.lexists(path) and is_link(path):
            raise ValueError(f"Refusing a linked path: {path}")
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Path outside installation: {relative}")
    if path.exists() and (not path.is_file() or (writable and path.stat().st_nlink != 1)):
        raise ValueError(f"Unexpected or shared destination: {path}")
    return path


def ensure_idle(roots):
    if set(roots) != {"client", "server"} or len(set(roots.values())) != 2:
        raise ValueError("Provide two separate installations")
    games = set()
    for path in roots.values():
        if not path.is_dir() or is_link(path) or not (path / "iw4x.exe").is_file():
            raise ValueError(f"Missing game or unexpected root {path}")
        games.add((path / "iw4x.exe").resolve())
    for proc in psutil.process_iter(["name", "exe"]):
        if (proc.info["name"] or "").lower() == "iw4x.exe" and proc.info["exe"]:
            if Path(proc.info["exe"]).resolve() in games:
                raise RuntimeError("The selected game or server is in use")


def version(path):
    return digest(path) if path.is_file() else None


def copy_checked(source: Path | tuple[Path, ...], dest: Path, expected: str, previous=None):
    """Write on the same volume and verify before publishing the replacement."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    temp = dest.with_name(dest.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        with temp.open("xb") as out:
            for path in source if isinstance(source, tuple) else (source,):
                with path.open("rb") as src:
                    shutil.copyfileobj(src, out, length=1048576)
            out.flush()
            os.fsync(out.fileno())
        if digest(temp) != expected:
            raise OSError(f"Source changed while preparing {dest.name}")
        if version(dest) != previous:
            raise OSError(f"Destination changed after backup: {dest}")
        if previous is None and os.name == "nt":
            temp.rename(dest)
        else:
            temp.replace(dest)
    finally:
        if temp.is_file() and not is_link(temp):
            temp.unlink()


def verify_port(src: Path, row):
    hashes = dict(row["sha256"])
    hashes[src.name + ".arena"] = row["metadata_sha256"]
    if "clean_archive_sha256" in row:
        hashes[src.name + ".iwd"] = row["clean_archive_sha256"]
    if not src.is_dir() or is_link(src) or {p.name for p in src.iterdir()} != set(hashes):
        raise ValueError(f"Unexpected port contents: {src}")
    for name in hashes:
        if version(protected(src, name)) != hashes[name]:
            raise ValueError(f"Unexpected release file: {name}")
    return hashes


def menu_versions():
    """Recognize previous installed pairs for backup verification and rollback."""
    return {inventory.RELEASE, inventory.REMOTE_OPTICS, inventory.REPLAY_MOTOR, inventory.BARREL_MOTION, inventory.SCOUT_REPORTS,
            inventory.SERVICE_RECORD,
            inventory.ROTATION, inventory.WEAPON_CUES, inventory.MATCH_LOBBY, inventory.PROFILE_CACHE,
            inventory.MODEL_TABLES, inventory.MOTION, inventory.FRONTEND}


def inventory_versions():
    return menu_versions() | {inventory.PREVIOUS}


def inventory_plan(roots, source):
    """Expand only with one qualified module on both sides of the connection."""
    current = {role: version(protected(root, inventory.MODULE)) for role, root in roots.items()}
    active = [value in inventory_versions() for value in current.values()]
    if source is None and not any(active):
        return {}
    if source is None and (not all(active) or len(set(current.values())) != 1):
        raise ValueError("Both IW4x installations must use the same inventory protocol")
    if source is not None and (is_link(source) or version(source) != inventory.RELEASE):
        raise ValueError("Unqualified inventory module")
    for role, root in roots.items():
        check_inventory_version(root, current[role], inventory.RELEASE if source else current[role])
    return current


def check_inventory_version(root, before, after):
    if (after not in inventory_versions()
            or before not in inventory.ORIGINALS | inventory_versions()
            or version(protected(root, "iw4x.exe")) != inventory.EXECUTABLE):
        raise ValueError("Unexpected IW4x executable or inventory module")


def check_inventory_pair(roots, records):
    modules = [r for r in records if r["file"].lower() == inventory.MODULE]
    if not modules:
        return
    if len(modules) != 2 or {r["role"] for r in modules} != set(roots):
        raise ValueError("Incomplete inventory module transaction")
    for row in modules:
        check_inventory_version(roots[row["role"]], row["before"], row["after"])
    if len({r["after"] for r in modules}) != 1:
        raise ValueError("Unexpected IW4x module pair")


def menu_assets(roots, source, modules, target, *, maps=False):
    """Plan a complete, verified local theme. Leave unrecognized files untouched."""
    if source is None:
        return []
    if not modules or target != inventory.RELEASE:
        raise ValueError("Select the qualified menu module for the local theme")
    if is_link(source) or not source.is_dir():
        raise ValueError("Provide a direct local menu staging directory")
    items = []
    files = briefings.files() if maps else frontend_local.FILES
    for rel, expected in files.items():
        src = protected(source.resolve(strict=True), rel)
        if version(src) != expected:
            raise ValueError(f"Unverified menu source: {rel}")
        old = version(protected(roots["client"], rel, writable=True))
        if old is not None and old != expected:
            raise ValueError(f"Refusing to overwrite an unrelated local file: {rel}")
        items.append(("client", rel, src, expected))
    return items


def check_menu_set(records):
    check_media(records, frontend_local.FILES, menu_versions())
    if any(row["file"].startswith(briefings.BASE) for row in records):
        check_media(records, briefings.files(), {inventory.RELEASE, inventory.REMOTE_OPTICS,
                                                 inventory.REPLAY_MOTOR,
                                                 inventory.BARREL_MOTION,
                                                 inventory.SCOUT_REPORTS, inventory.SERVICE_RECORD,
                                                 inventory.ROTATION,
                                                 inventory.WEAPON_CUES, inventory.MATCH_LOBBY})


def check_media(records, files, versions):
    media = [row for row in records if row["file"] in files]
    if not media:
        return
    if (len(media) != len(files) or {r["file"] for r in media} != set(files)
            or any(r["role"] != "client" or r["after"] != files[r["file"]]
                   or r["before"] not in (None, r["after"]) for r in media)
            or sum(r["file"] == inventory.MODULE and r["after"] in versions
                   for r in records) != 2):
        raise ValueError("Unexpected local menu transaction")


def check_target(role, rel, *, inventory_pair=False):
    if inventory_pair and role == "client" and rel in paired_release.VOICE_PATHS:
        return
    if inventory_pair and role in ("client", "server") and rel == inventory.MODULE:
        return
    if role == "client" and (rel == FRONTEND or rel in frontend_local.FILES or
                             (rel.startswith(briefings.BASE) and rel in briefings.files())):
        return
    if role == "server" and rel in SERVER_FILES:
        return
    if rel in (PACKAGE, MENU_PACKAGE, *ASSET_PATHS) or re.fullmatch(MOD + r"/scriptdata/waypoints/mp_[a-z0-9_]+_wp\.csv", rel):
        return
    parts = rel.split("/")
    if (len(parts) == 3 and parts[0] == "usermaps" and re.fullmatch(r"mp_[a-z0-9_]+", parts[1])
            and parts[2] in {parts[1] + s for s in SUFFIXES}):
        return
    raise ValueError(f"Unmanaged installation path: {rel}")


def prepare_hounds(roots, staging, work, entries, *, compact=False):
    """Prepare a matched pair. No game files are modified in this step."""
    bases = {field_maps.read_base([protected(root, p) for p in career.MOUNTS],
                                  protected(root, field_maps.ZONE)) for root in roots.values()}
    if len(bases) != 1:
        raise ValueError("Client and server map catalogues differ")
    for name, row in read_catalog().items():
        rel = field_maps.rel(name)
        if staging:
            paths = [protected(staging, rel)]
        else:
            paths = [protected(root, rel, writable=True) for root in roots.values()]
        updated = {field_maps.port(p.read_bytes(), name, row["metadata_sha256"], compact=compact) for p in paths}
        if len(updated) != 1:
            raise ValueError(f"Inconsistent port metadata for {name}")
        src = protected(work, "packages/" + rel)
        src.parent.mkdir(parents=True, exist_ok=True)
        with src.open("xb") as target:
            target.write(updated.pop())
        checksum = digest(src)
        for role in roots:
            entries.append((role, rel, src, checksum))
    return None if compact else bases.pop()


def prepare(client, server, staging, work, baseline=None, *, packages_only=False, native_hounds=False,
            local_field=None, inventory_module=None, local_menu=None, local_briefings=None, update_launcher=False,
            local_set=None, local_voices=None):
    if (local_set is None) != (local_voices is None):
        raise ValueError("Provide the complete local set and both language archives together")
    paired = None
    if local_set is not None:
        if not packages_only or native_hounds or local_field or inventory_module is None:
            raise ValueError("Paired inventory requires packages-only mode and the matching module")
        paired = paired_release.sources(local_set, local_voices, inventory.RELEASE)
    compact = local_field is not None or paired is not None
    recordings = classic = handling = False
    if local_field is not None:
        if native_hounds:
            raise ValueError("Choose either local assets or legacy map dependencies")
        recordings = field_local.check_release(local_field)
        local_digest = digest(local_field)
        handling = recordings and field_local.is_handling(local_digest)
        classic = handling or (recordings and local_digest == field_local.LOCAL_CLASSIC_SHA)
    if (staging is None) != packages_only:
        raise ValueError("Provide either map staging or packages-only mode")
    if any(is_link(p) for p in (client, server, staging, work) if p is not None and p.exists()):
        raise ValueError("Use direct installation and staging directories")
    roots = dict(client=client.resolve(strict=True), server=server.resolve(strict=True))
    ensure_idle(roots)
    modules = inventory_plan(roots, inventory_module)
    target_module = inventory.RELEASE if inventory_module else modules.get("client")
    if update_launcher and (not packages_only or target_module != inventory.RELEASE):
        raise ValueError("A launcher update requires packages-only mode and the matching inventory pair.")
    if handling and target_module != inventory.RELEASE:
        raise ValueError("Local weapon cues require the reviewed module on client and server.")
    if modules and target_module == inventory.MODEL_TABLES:
        raise ValueError("This menu needs the lobby preview module on both sides. Supply --inventory-module.")
    if modules and target_module != inventory.RELEASE:
        raise ValueError("This arsenal needs the extended model table and remote camera on both sides. Supply --inventory-module.")
    if paired:
        for role, root in roots.items():
            previous = {key: version(protected(root, MOD + "/" + key, writable=True)) for key in paired}
            matched = {paired_release.PREVIOUS_MODULE: paired_release.PREVIOUS,
                       paired_release.MODULE: paired_release.ASSETS}
            if previous != matched.get(modules[role]) or protected(root, FRONTEND).exists():
                raise ValueError("Unexpected local inventory or loose class menu")
    local_items = menu_assets(roots, local_menu, modules, target_module)
    local_items.extend(menu_assets(roots, local_briefings, modules, target_module, maps=True))
    if staging is not None:
        staging = staging.resolve(strict=True)
    work = work.resolve()
    if any(path.anchor != work.anchor for path in roots.values()):
        raise ValueError("Prepare recovery data on the installation volume")
    if any(work.is_relative_to(p) or p.is_relative_to(work) for p in [ROOT, staging, *roots.values()] if p is not None):
        raise ValueError("Use a new private transaction directory separate from the game and project")
    work.mkdir(parents=True, exist_ok=False)
    initial = {}
    if baseline:
        initial = {(role, rel): sha for role, rel, sha in json.loads(baseline.read_text())}
    catalog = {} if packages_only else read_catalog()
    plans = {} if packages_only else rotation()
    if not plans and not packages_only:
        raise ValueError("Empty approved rotation")
    entries = []
    adapters = work / "adapters"
    adapters.mkdir()
    new_maps = []
    private = {}
    for name, (kind, modes) in plans.items():
        csv = name + "_wp.csv"
        if kind == "stock":
            for root in roots.values():
                if not protected(root, f"{MOD}/scriptdata/waypoints/{csv}").is_file():
                    raise ValueError(f"Missing stock navigation: {name}")
            continue
        new_maps.append(name)
        src = staging / "usermaps" / name
        hashes = verify_port(src, catalog[name])
        data = (src / (name + ".arena")).read_text(encoding="ascii")
        enabled = re.findall(r'(?im)^\s*gametype\s+"([^"]+)"', data)
        if len(enabled) != 1 or set(enabled[0].split()) != set(modes):
            raise ValueError(f"Staging and approved rotation differ: {name}")
        for role, root in roots.items():
            dest = root / "usermaps" / name
            if dest.exists() and (is_link(dest) or not dest.is_dir() or any(dest.iterdir())):
                raise ValueError(f"Port folder already in use: {dest}")
            for file, sha in hashes.items():
                if (native_hounds or compact) and file == name + ".arena":
                    continue
                entries.append((role, f"usermaps/{name}/{file}", src / file, sha))
            wp = ROOT / "scriptdata/waypoints" / csv
            entries.append((role, f"{MOD}/scriptdata/waypoints/{csv}", wp, digest(wp)))
        if name in PORTS:
            data = make_local_adapter(src / (name + ".ff"), server / "Unlinker.exe", work / "read" / name)
            if data is not None:
                key = "maps/mp/" + name + ".d3dbsp.ents"
                path = adapters / key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)
                private[key] = data
    menu = work / "packages" / build.MENU_IWD
    unlock_tables = []
    splash_tables = []
    damage_callbacks = []
    preview_tables = []
    for root in roots.values():
        local = [protected(root, p) for p in career.MOUNTS]
        unlock_tables.append(career.matching([career.read_unlocks(p) for p in local if p.is_file()]))
        splash_tables.append(build.strike_notifications.read(local))
        damage_callbacks.append(build.strike_feed.read(local))
        preview_tables.append(build.arsenal_preview.read(local))
    maps = prepare_hounds(roots, staging, work, entries, compact=compact) if native_hounds or compact else None
    damage = build.strike_feed.matching(damage_callbacks)
    if damage is not None and build.strike_feed.files(damage):
        for root in roots.values():
            for parent in (MOD, "userraw"):
                for key in build.strike_feed.FILES:
                    if protected(root, parent + "/" + key).exists():
                        raise ValueError(f"A loose file conflicts with the IW4x feed: {key}")
            with zipfile.ZipFile(protected(root, PACKAGE)) as current:
                if build.strike_feed.FILES.intersection(k.lower() for k in current.namelist()):
                    raise ValueError("A private mod already supplies an IW4x feed file")
    previews = build.arsenal_preview.matching(preview_tables)
    if previews:
        private_previews = build.arsenal_preview.FILES | {build.arsenal_preview.POPUP}
        for root in roots.values():
            for parent in (MOD, "userraw"):
                if any(protected(root, parent + "/" + key).exists() for key in private_previews):
                    raise ValueError("A loose file conflicts with the IW4x class preview")
            with zipfile.ZipFile(protected(root, PACKAGE)) as current:
                if private_previews.intersection(k.lower() for k in current.namelist()):
                    raise ValueError("A private mod already supplies class previews")
    unlocks = career.matching(unlock_tables)
    splashes = build.strike_notifications.matching(splash_tables)
    if paired:
        menu_sha = paired_release.ASSETS[menu.name]
        copy_checked(paired[menu.name], menu, menu_sha)
        entries.extend(paired_release.stage_voices(local_voices, work / "packages", roots["client"], protected))
    else:
        menu_sha = build.build_menu(menu, unlocks, base_maps=maps, damage=damage,
                                    previews=previews, compact=compact, recordings=recordings, classic=classic,
                                    handling_game=roots["client"] if handling else None,
                                    events=handling and local_digest == field_local.LOCAL_TRANSFER_SHA,
                                    sound_plan=field_local.sound_plan(local_field, local_digest) if handling else None,
                                    extended=bool(modules), splashes=splashes)
    front = protected(roots["client"], FRONTEND, writable=True)
    # IW4 loads the class menus from the mounted mod. Retire only a byte-for-
    # byte duplicate created by an earlier release. Keep a reversible copy.
    if front.exists():
        previous_menu = protected(roots["client"], MENU_PACKAGE)
        if not (front.read_bytes().startswith(build.arsenal_menu.HEADER.encode("ascii"))
                and previous_menu.is_file() and zipfile.is_zipfile(previous_menu)):
            raise ValueError("An unrelated client mod uses the class editor file name")
        with zipfile.ZipFile(previous_menu) as old:
            key = build.arsenal_menu.FRONT
            if old.namelist().count(key) != 1 or old.read(key) != front.read_bytes():
                raise ValueError("An unrelated or edited frontend menu must be retained")
        entries.append(("client", FRONTEND, None, None))
    media = ({key: paired_release.ASSETS[key] for key in strike_assets.FILES}
             if paired else strike_assets.validate())
    if compact and not paired:
        media["mod.ff"] = (local_digest if handling else
                           field_local.LOCAL_CLASSIC_SHA if classic else
                           field_local.LOCAL_AUDIO_SHA if recordings else field_local.LOCAL_SHA)
    for key, sha in media.items():
        if paired:
            src = paired[key]
        else:
            src = local_field if compact and key == "mod.ff" else strike_assets.distribution.sources(strike_assets.RUNTIME, key)
        copy_checked(src, work / "packages" / key, sha)
    for role, root in roots.items():
        dest = work / "packages" / role / "z_svr_bots.iwd"
        original = protected(root, PACKAGE, writable=True)
        original_sha = digest(original)
        previous = protected(root, MENU_PACKAGE, writable=True)
        if not paired and previous.exists() and digest(previous) not in PREVIOUS_UI:
            with zipfile.ZipFile(previous) as archive:
                profiles = build.arsenal_profiles
                extra = []
                wide = True
                if profiles.PAIR_TABLE in archive.namelist():
                    header = archive.read(profiles.PAIR_TABLE).splitlines()[:1]
                    wide = header == [b"mode,expanded"]
                    if archive.read(profiles.PAIR_TABLE) != profiles.pairing_table(extended=wide):
                        raise ValueError("Unrecognized attachment selection in the menu package")
                    extra.append(profiles.PAIR_TABLE)
                expected = sorted([build.MENU, *extra, *profiles.weapon_files(extended=wide)])
                extended = sorted([*expected, *build.arsenal_menu.files()])
                current = sorted([*extended, *career.FILES])
                portable = sorted([*current, field_maps.TABLE, *build.strike_weapons.files()])
                with_maps = sorted([*portable, field_maps.BASE])
                accepted = [[build.MENU], expected, extended, current, portable, with_maps]
                for files in (portable, with_maps):
                    awards = build.strike_notifications
                    old = awards.FILES - {awards.weapon_awards.TABLE}
                    accepted.append(sorted([*files, *old]))
                    accepted.append(sorted([*files, *old, *build.strike_feed.FILES]))
                    accepted.append(sorted([*files, *awards.FILES]))
                    accepted.append(sorted([*files, *build.strike_feed.FILES]))
                    accepted.append(sorted([*files, *build.strike_notifications.FILES, *build.strike_feed.FILES]))
                accepted += [sorted([*files, *build.arsenal_preview.FILES]) for files in accepted if field_maps.TABLE in files]
                if sorted(archive.namelist()) not in accepted:
                    raise ValueError("An unrelated client mod uses the menu file name")
        entries.append((role, MENU_PACKAGE, menu, menu_sha))
        for full in ASSET_PATHS:
            key = Path(full).name
            installed = version(protected(root, full, writable=True))
            if not paired and installed not in (None, media[key]) and installed not in PREVIOUS_ASSETS[key]:
                raise ValueError(f"An unrelated mod uses the asset file {full}")
            entries.append((role, full, work / "packages" / key, media[key]))
        checksum = build.build(dest, original, adapters)
        if digest(original) != original_sha:
            raise ValueError(f"Original package changed while building: {role}")
        with zipfile.ZipFile(dest) as z:
            if any(z.read(name) != (ROOT / name).read_bytes() for name in build.SOURCES):
                raise ValueError("Package source mismatch")
            if any(z.read(name) != body for name, body in private.items()):
                raise ValueError("Package adapter mismatch")
        entries.append((role, PACKAGE, dest, checksum))
    # A launcher upgrade needs the matching native pool. Leave server
    # settings, custom catalogs, map files and the current draw alone.
    server_files = () if packages_only else SERVER_FILES
    if update_launcher:
        server_files = ("Start-Server.ps1",)
    for rel in server_files:
        src = ROOT / "server" / Path(rel).name
        entries.append(("server", rel, src, digest(src)))
    if modules:
        # Keep a private copy of the exact approved module in this transaction.
        # Subsequent releases pin it without replacing it. The original copies
        # stay in the first transaction alongside the corresponding mod files.
        new_module = work / "packages" / inventory.MODULE
        if inventory_module is not None:
            copy_checked(inventory_module, new_module, inventory.RELEASE)
        for role, root in roots.items():
            src = new_module if inventory_module is not None else root / inventory.MODULE
            entries.append((role, inventory.MODULE, src, target_module))
    for role, rel, src, expected in local_items:
        copy = protected(work, "packages/" + rel)
        copy_checked(src, copy, expected)
        entries.append((role, rel, copy, expected))
    records = []
    needed = Counter()
    seen = set()
    for role, rel, source, sha in entries:
        check_target(role, rel, inventory_pair=bool(modules))
        if (role, rel.lower()) in seen:
            raise ValueError(f"Duplicate destination {rel}")
        seen.add((role, rel.lower()))
        target = protected(roots[role], rel, writable=True)
        old = version(target)
        if (rel in frontend_local.FILES or rel.startswith(briefings.BASE)) and old not in (None, sha):
            raise ValueError("Menu file changed during preparation")
        if rel == inventory.MODULE and modules[role] != old:
            raise ValueError("IW4x module changed during preparation")
        if baseline and initial.get((role, rel)) != old:
            raise ValueError(f"Destination changed since baseline: {role}/{rel}")
        if old == sha:
            records.append(dict(role=role, file=rel, before=old, after=sha, source=str(source)))
            continue
        if old:
            saved = protected(work, "originals/" + role + "/" + rel)
            copy_checked(target, saved, old)
        if source is not None:
            needed[target.anchor] += source.stat().st_size
        records.append(dict(role=role, file=rel, before=old, after=sha,
                            source=str(source) if source is not None else None))
    for drive, size in needed.items():
        if shutil.disk_usage(drive).free < size + 512 * 1024**2:
            raise OSError("Insufficient space for verified installation")
    paired_release.verify_plan(records, MOD, inventory.MODULE, PACKAGE)
    document = dict(roots={k: str(v) for k, v in roots.items()}, maps=new_maps, files=records)
    (work / "plan.json").write_text(json.dumps(document, indent=2), encoding="utf-8")
    changed = sum(row["before"] != row["after"] for row in records)
    print("Verified backup ready.", len(new_maps), "ports,", changed, "file changes.")


def change(work, action):
    if action not in ("apply", "check", "restore"):
        raise ValueError("Unknown transaction action")
    work = work.resolve(strict=True)
    doc = json.loads(protected(work, "plan.json").read_text(encoding="utf-8"))
    roots = {k: Path(v) for k, v in doc["roots"].items()}
    if set(roots) != {"client", "server"} or any(
        p.resolve(strict=True) != p or p.anchor != work.anchor for p in roots.values()
    ):
        raise ValueError("Unexpected installation roots")
    if action != "check":
        ensure_idle(roots)
    records = doc["files"]
    check_inventory_pair(roots, records)
    check_menu_set(records)
    paired_release.verify_plan(records, MOD, inventory.MODULE, PACKAGE)
    ready = []
    for item in records:
        role, rel, before, after = (item[k] for k in ("role", "file", "before", "after"))
        check_target(role, rel, inventory_pair=True)
        dest = protected(roots[role], rel, writable=True)
        live = version(dest)
        if action == "check" or before == after:
            if live != after:
                raise ValueError(f"Installation mismatch: {dest}")
            continue
        if before and version(protected(work, f"originals/{role}/{rel}")) != before:
            raise ValueError(f"Invalid recovery copy: {rel}")
        if action == "restore" and live == before:
            continue
        if action == "apply" and live == after:
            continue
        if live != (before if action == "apply" else after):
            raise ValueError(f"Refusing to overwrite an independent change: {dest}")
        recovered = None
        if before is None:
            saved = protected(work, f"withdrawn/{role}/{rel}", writable=True)
            if saved.exists():
                if action == "restore" or version(saved) != after:
                    raise ValueError(f"Recovery conflict: {rel}")
                recovered = saved
        if after is None:
            if role != "client" or rel != FRONTEND or before is None:
                raise ValueError("Only a previously deployed loose menu can be retired")
            saved = protected(work, "retired/" + role + "/" + rel, writable=True)
            if action == "apply" and saved.exists():
                raise ValueError(f"Retirement conflict: {rel}")
            if action == "restore":
                if version(saved) != before:
                    raise ValueError(f"Changed retired file: {rel}")
                recovered = saved
        elif action == "apply" and recovered is None and version(Path(item["source"])) != after:
            raise ValueError(f"Staging changed: {rel}")
        ready.append((item, dest, recovered))
    if action == "check":
        print("Verified", len(records), "installed files.")
        return
    if action == "restore":
        ready.reverse()
    ensure_idle(roots)
    with protected(work, "journal.jsonl", writable=True).open("a", encoding="utf-8") as journal:
        for item, dest, recovered in ready:
            role, rel, before, after = (item[k] for k in ("role", "file", "before", "after"))
            dest = protected(roots[role], rel, writable=True)
            if recovered is not None:
                if dest.exists() or version(recovered) != (after if action == "apply" else before):
                    raise ValueError(f"Recovery conflict: {rel}")
                dest.parent.mkdir(parents=True, exist_ok=True)
                recovered.rename(dest)
            elif action == "apply" and after is None:
                saved = protected(work, "retired/" + role + "/" + rel, writable=True)
                if saved.exists() or version(dest) != before:
                    raise ValueError(f"Retirement conflict: {rel}")
                saved.parent.mkdir(parents=True, exist_ok=True)
                dest.rename(saved)
            elif action == "apply":
                copy_checked(Path(item["source"]), dest, after, before)
            elif before:
                copy_checked(work / "originals" / role / rel, dest, before, after)
            else:
                # Quarantine only new files still matching this exact release.
                saved = protected(work, f"withdrawn/{role}/{rel}")
                if saved.exists() or version(dest) != after:
                    raise ValueError(f"Restore conflict: {rel}")
                saved.parent.mkdir(parents=True, exist_ok=True)
                if dest.anchor != saved.anchor:
                    raise ValueError("Use a recovery directory on the installation volume")
                dest.rename(saved)
            if version(dest) != (after if action == "apply" else before):
                raise OSError(f"Installed file verification failed: {dest}")
            journal.write(json.dumps([action, role, rel]) + "\n")
            journal.flush()
    print(action, "completed for", len(ready), "files.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "apply", "check", "restore"))
    parser.add_argument("work", type=Path)
    parser.add_argument("--packages-only", action="store_true", help="Update mod packages and migrate the old loose class menu")
    parser.add_argument("--update-launcher", action="store_true",
                        help="Also update Start-Server.ps1 with the paired release in packages-only mode")
    parser.add_argument("--inventory-module", type=Path,
                        help="Back up both supported IW4x modules and install the matching private release")
    parser.add_argument("--local-menu", type=Path, help="Client-only media prepared with frontend_local.py")
    parser.add_argument("--local-briefings", type=Path, help="Local camera set prepared with briefings.py")
    parser.add_argument("--local-field", type=Path, help="Local mod.ff built with field_local.py")
    parser.add_argument("--local-set", type=Path, nargs=3, help="Prelinked mod.ff, bw_arsenal.iwd and bw_assets.iwd")
    parser.add_argument("--local-voices", type=Path, help="Private folder with the two verified voice archives")
    parser.add_argument("--native-hounds", action="store_true",
                        help="Use the local shepherd and back up shared port arena files before adding dependencies")
    for arg in ("client", "server", "staging", "baseline"):
        parser.add_argument("--" + arg, type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        if not all((args.client, args.server)) or bool(args.staging) == args.packages_only:
            parser.error("Provide --client, --server and either --staging or --packages-only")
        prepare(args.client, args.server, args.staging, args.work, args.baseline,
                packages_only=args.packages_only, native_hounds=args.native_hounds, local_field=args.local_field,
                inventory_module=args.inventory_module, local_menu=args.local_menu, local_briefings=args.local_briefings,
                update_launcher=args.update_launcher, local_set=args.local_set, local_voices=args.local_voices)
    else:
        change(args.work, args.action)


if __name__ == "__main__":
    main()
