"""Verify locally supplied IW4x community ports and prepare a private installation tree."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = (".ff", "_load.ff", ".arena", ".iwd")
MODES = ("war", "dm", "dom", "koth", "sab", "sd", "dd", "arena", "oneflag", "ctf", "gtnw")


def digest(path: Path):
    checksum = sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1048576), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def is_link(path):
    item = path.lstat()
    return path.is_symlink() or bool(getattr(item, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def read_catalog(path=None):
    if path is None:
        path = ROOT / "tools/ports.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for name, row in data.items():
        if not re.fullmatch(r"mp_[a-z0-9_]+", name):
            raise ValueError(f"Invalid folder name {name}")
        if set(row["sha256"]) != {name + s for s in SUFFIXES}:
            raise ValueError(f"Missing files for {name}")
        if not re.fullmatch(r"[a-zA-Z0-9 -]+", row["name"]):
            raise ValueError(f"Invalid title for {name}")
    return data


def rotation(path=None):
    path = path or ROOT / "server/bw_maps.csv"
    selected = {}
    with path.open(encoding="utf-8-sig", newline="") as src:
        for row in csv.DictReader(src):
            name = row["Map"]
            if row["Kind"] not in ("port", "stock") or not re.fullmatch(r"mp_[a-z0-9_]+", name):
                raise ValueError(f"Invalid map {name}")
            modes = row["Modes"].split()
            if name in selected or not modes or not set(modes) <= set(MODES):
                raise ValueError(f"Invalid or duplicate entry {name}")
            selected[name] = (row["Kind"], modes)
    return selected


def arena(text: str, name: str, title: str, modes):
    """Keep local faction data and art references. Correct wrong or unresolved titles."""
    if text.count("{") != 1 or text.count("}") != 1 or not modes or not set(modes) <= set(MODES):
        raise ValueError(f"Invalid metadata for {name}")
    if not re.search(r'(?im)^\s*map\s+"' + re.escape(name) + r'"\s*$', text):
        raise ValueError(f"Wrong map identifier for {name}")
    for key, value in (("longname", title), ("gametype", " ".join(modes)), ("useteamzones", "true")):
        pattern = r'(?im)^([ \t]*)' + key + r'[ \t]+"[^"\n]*"[ \t]*$'
        field = f'{key:<13} "{value}"'
        text, changes = re.subn(pattern, lambda match: match[1] + field, text)
        if not changes and key == "useteamzones":
            text = text.replace("}", "  " + field + "\n}")
        elif changes != 1:
            raise ValueError(f"Missing or duplicate {key} for {name}")
    return text


def check_archive(archive):
    seen = set()
    for entry in archive.infolist():
        name = entry.filename.lower()
        path = PurePosixPath(name)
        if (name in seen or ".." in path.parts or path.is_absolute() or ":" in name or "\\" in name
                or stat.S_ISLNK(entry.external_attr >> 16)):
            raise ValueError("Invalid archive entry")
        seen.add(name)
        if entry.is_dir():
            continue
        if not ((name.startswith("images/") and path.suffix == ".iwi") or
                (name.startswith("sound/") and path.suffix in (".wav", ".mp3"))):
            raise ValueError(f"Unexpected map file {name}")
    if archive.testzip() is not None:
        raise ValueError("Map archive CRC failure")


def prepare(src: Path, dest: Path, name, entry, modes, reuse=False):
    """Only reuse immutable private test data. Never link to or from a live installation."""
    if is_link(src) or src.name != name or dest.name != name or dest.exists():
        raise ValueError(f"Expected a fresh map directory for {name}")
    for suffix in SUFFIXES:
        f = src / (name + suffix)
        if is_link(f) or not f.is_file() or digest(f) != entry["sha256"][f.name]:
            raise ValueError(f"Unknown, damaged or incomplete port: {f.name}")
    dest.mkdir(parents=True)
    for suffix in SUFFIXES:
        f = src / (name + suffix)
        out = dest / f.name
        if suffix == ".arena":
            text = arena(f.read_text(encoding="ascii"), name, entry["name"], modes)
            out.write_text(text, encoding="ascii", newline="\n")
            continue
        if suffix == ".iwd":
            with zipfile.ZipFile(f) as archive:
                check_archive(archive)
                if name == "mp_winter_bakaara":
                    # The old package contains an unrelated audio track.
                    with zipfile.ZipFile(out, "x", zipfile.ZIP_DEFLATED) as result:
                        for info in archive.infolist():
                            if info.filename.lower() != "sound/sound/trip.mp3":
                                result.writestr(info, archive.read(info))
                    with zipfile.ZipFile(out) as clean:
                        check_archive(clean)
                    continue
        if reuse:
            out.hardlink_to(f)
        else:
            shutil.copyfile(f, out)
            if digest(out) != entry["sha256"][f.name]:
                raise OSError(f"Map copy verification failed: {f.name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Local port folders indexed by map ID")
    parser.add_argument("staging", type=Path, help="New directory outside the project")
    args = parser.parse_args()
    work = args.staging.resolve()
    if work.is_relative_to(ROOT) or work.is_relative_to(args.input.resolve()):
        parser.error("Staging must be separate from input and project")
    work.mkdir(parents=True, exist_ok=False)
    catalog = read_catalog()
    for name, (kind, modes) in rotation().items():
        if kind == "port":
            prepare(args.input / name, work / "usermaps" / name, name, catalog[name], modes)
            print(name, "verified")


if __name__ == "__main__":
    main()
