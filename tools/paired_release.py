"""Validate a prelinked private inventory, including client-only voice files.

Only the hashes are redistributed. The two archives, the fastfile and the
module form a single release. Never regenerate just the weapon menu on top of it.
"""

from __future__ import annotations

import hashlib
import json
import zipfile

import radio_bank
from stage_ports import digest, is_link

ASSETS = {
    "bw_arsenal.iwd": "a05d006f97ddfc6b9eb0ed49705735cdff7b333883dc84b20211c3f98fadd43a",
    "bw_assets.iwd": "767994a57b17f521013f99894a1a465cdf270eff69daa45f1b7dc652b3b8556b",
    "mod.ff": "206691d7fed3fffae553098b6e4eb0bacd5d619312770381dda2a6c0f38bec47",
}
PREVIOUS = {
    "bw_arsenal.iwd": "24e07871bd0bae58b1cb24aa52fe68d4bfda4d9f1b394e8db50bd23a368ed91c",
    "bw_assets.iwd": "f1762a746c6bba323cdc64c591f12a49ea5be54389e255e79d14deeb7d60b618",
    "mod.ff": "31f67cccd909e32fefa4d4b5c0f88f61eb43d87c4f2e83c1bcc59308ab2aad06",
}
VOICE_TREE = "1068c12311ce2fc50fd0f017565d66fd5bbd5f41755f53b75364af6b56fa2add"
MODULE = "2da7bce12fd0e57f18143d78e1c45a7b44fd3bb9c7d4108711ffab951e061a33"
PREVIOUS_MODULE = "e97925d2e74b1ea9cf296b0048f019d2a6d6d0b45cd6a1558aaf9f016a20e5fd"
VOICE_PATHS = frozenset(
    f"{radio_bank.PREFIX}{lang}/{name}.wav" for lang in radio_bank.LOCALES for name in radio_bank.recordings()
)


def tree(items):
    return hashlib.sha256(
        json.dumps(items, sort_keys=True, separators=(",", ":")).encode("ascii")
    ).hexdigest()


def sources(paths, voices, module):
    """Reject mixed packages before the transaction creates any output."""
    by_name = {path.name: path for path in paths}
    if (
        len(by_name) != len(paths)
        or set(by_name) != set(ASSETS)
        or module != MODULE
        or any(
            not p.is_file() or is_link(p) or p.resolve() != p.absolute() or digest(p) != ASSETS[k]
            for k, p in by_name.items()
        )
    ):
        raise ValueError("Provide the complete reviewed module, zone and matching archives")
    if voices is None or not voices.is_dir() or voices.resolve() != voices.absolute() or is_link(voices):
        raise ValueError("Provide both private language packs")
    return by_name


def voice_files(folder):
    """Read only the exact recordings listed in the published time and CRC tables."""
    for locale in radio_bank.LOCALES:
        path = folder / f"voices-{locale}.zip"
        if path.resolve() != path.absolute() or is_link(path):
            raise ValueError("Unexpected voice archive path")
        radio_bank.verify(path, locale)
        with zipfile.ZipFile(path) as bank:
            for info in bank.infolist():
                key = info.filename
                if (
                    key not in VOICE_PATHS
                    or not key.startswith(radio_bank.PREFIX + locale + "/")
                    or info.file_size > radio_bank.MAX_BYTES
                ):
                    raise ValueError("Unrecognized client recording")
                yield key, bank.read(info)


def check_voices(items):
    if set(items) != VOICE_PATHS or tree(items) != VOICE_TREE:
        raise ValueError("Incomplete or changed client recordings")


def stage_voices(folder, output, client, protected):
    records = []
    seen = {}
    for name, data in voice_files(folder):
        if name in seen:
            raise ValueError("Duplicate client recording")
        target = protected(client, name, writable=True)
        src = protected(output, name, writable=True)
        stamp = hashlib.sha256(data).hexdigest()
        if target.exists() and digest(target) != stamp:
            raise ValueError("A local recording already occupies this path")
        src.parent.mkdir(exist_ok=True, parents=True)
        with src.open("xb") as f:
            f.write(data)
        seen[name] = digest(src)
        records.append(("client", name, src, stamp))
    check_voices(seen)
    return records


def verify_plan(records, mod, module, package):
    """A transfer must have both peers and exactly one complete client voice bank."""
    voice = [row for row in records if row["file"].startswith(radio_bank.PREFIX)]
    if not voice and not any(
        row["file"] == f"{mod}/{name}" and row["after"] == stamp
        for row in records
        for name, stamp in ASSETS.items()
    ):
        return
    files = {(row["role"], row["file"]): row for row in records}
    if len(files) != len(records) or any(
        row["role"] != "client" or row["before"] not in (None, row["after"]) for row in voice
    ):
        raise ValueError("Unrecognized private distribution")
    check_voices({r["file"]: r["after"] for r in voice})
    prior = set()
    for role in ("client", "server"):
        dll = files.get((role, module))
        scripts = files.get((role, package))
        if not dll or dll["after"] != MODULE or not scripts or not scripts["after"]:
            raise ValueError("The module and scripts must travel with the paired assets")
        prior.add(dll["before"])
        original = {PREVIOUS_MODULE: PREVIOUS, MODULE: ASSETS}.get(dll["before"])
        if not original:
            raise ValueError("Unexpected previous paired module")
        for key, stamp in ASSETS.items():
            entry = files.get((role, f"{mod}/{key}"))
            if not entry or entry["after"] != stamp or entry["before"] != original[key]:
                raise ValueError("Mixed or unmatched private assets")
    if len(prior) != 1:
        raise ValueError("The old inventory must also be a matched pair")
