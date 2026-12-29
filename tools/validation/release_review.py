"""Audit private in-game reviews, keeping measurements, images and sound separate.

A passing file check establishes that a review refers to evidence from a
specified build. Only an explicit review of that evidence can pass a case.
Use --plan to enumerate the requirements without signing off on any of them.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import wave
from collections import Counter
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import arsenal_menu
import arsenal_profiles
import arsenal_secondaries
import strike_feed
from validation import reload_series

# A case with several requirements needs a separate observation of each.
# The same clip may support several rows if it shows the relevant events.
WEAPON = {
    "play": "selection rejoin bot awards",
    "view": "card hands movement aim action world killcam",
    "sound": "owner nearby",
}
RELOAD = {
    "play": "ammunition interrupt",
    "view": "partial empty interrupt jump hud",
    "sound": "reload interrupt",
}
STREAK = {
    "play": "selection rejoin earn deploy effect counter cleanup bot",
    "view": "menu ready hud effect compass end",
    "sound": "ready use release",
}
SPECIALIST = {
    "play": "selection rejoin earn effect reset bot",
    "view": "menu earned hud end",
    "sound": "earned",
}
REMOTE = {
    "reaper",
    "assaultdrone",
    "recon",
    "remote",
    "rcxd",
    "hellstorm",
    "valkyrie",
    "dragonfire",
    "gunship",
    "chopper",
    "ac130",
    "osprey",
    "predator",
}
EQUIPMENT = {"deathmachine", "warmachine", "jugger", "reconarmor"}
# The shield has no box, ammo counter or reload. Its shield angles, use
# and stowage still require a first-person and outside view.
SHIELDS = {"riotshield", "ashield"}
SINGLE = {
    "at4",
    "m79",
    "stinger",
    "javelin",
    "rpg",
    "strela",
    "law72",
    "fhj18",
    "smaw",
    "crossbow",
    "m320",
    "ballistic",
    "smaw2",
    "knife2",
}
# Keep direct credit and the visible silhouette independent. Stock effects
# also serve as controls for the same obituary renderer. A scripted preview
# of an icon alone cannot certify who received the actual kill.
KILL_FEED = (
    set(strike_feed.DEVICES)
    | set(strike_feed.HELD)
    | {
        "predator",
        "sentry",
        "precision",
        "heli",
        "ac130",
        "pave",
        "harrier",
        "chopper",
        "nuke",
        "bomber",
    }
)


def cases(*groups):
    return sorted(
        {f"{kind}.{name}" for group in groups for kind, words in group.items() for name in words.split()}
    )


def plan():
    _, labels, _, _, rewards, _ = arsenal_menu.catalog(secondaries=arsenal_secondaries.ITEMS)
    result = {}
    for key, label in sorted(labels.items()):
        required = [WEAPON]
        if key in SHIELDS:
            required.append({"play": "block", "view": "block stowed"})
        else:
            required.append(RELOAD if key not in SINGLE else {**RELOAD, "view": "empty interrupt jump hud"})
        if key in arsenal_profiles.PROFILES and arsenal_profiles.profile_options(
            arsenal_profiles.PROFILES[key]
        ):
            required.append({"play": "attachments", "view": "attachments"})
        if key in reload_series.FITS:
            required.append({"play": "contact"})
        item = {"name": label, "checks": cases(*required)}
        if key in arsenal_profiles.PROFILES:
            item["variants"] = sorted(reload_series.combinations(key))
        result["weapon/" + key] = item
    for key, reward in sorted(rewards.items()):
        checks = [SPECIALIST if reward.kind == "specialist" else STREAK]
        if key in REMOTE:
            checks.append({"play": "exit", "view": "controls pilot replay", "sound": "pilot"})
        if key in EQUIPMENT:
            checks.append({"view": "world hands killcam", "sound": "nearby"})
        if key in KILL_FEED:
            checks.append({"view": "feed", "play": "credit"})
        if key == "hellstorm":
            checks.append({"view": "clusterfeed", "play": "clustercredit"})
        if key == "gunship":
            checks.append(
                {
                    "play": "cannon rocket offaxis cover ammunition",
                    "view": "cannon rocket impact",
                    "sound": "cannon rocket impact nearby",
                }
            )
        if key in strike_feed.HELD:
            checks.append({"play": "ammunition"})
        if key == "warmachine":
            checks.append({"play": "interrupt", "view": "interrupt", "sound": "reload interrupt"})
        result[reward.kind + "/" + key] = {"name": reward.name, "checks": cases(*checks)}
    result["specialist/bonus"] = {
        "name": "Specialist Bonus",
        "checks": cases({"play": "earn effect reset bot", "view": "earned hud end", "sound": "earned"}),
    }
    return result


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"Duplicate key {key}")
        out[key] = value
    return out


def read(path):
    with path.open(encoding="utf-8-sig") as file:
        return json.load(file, object_pairs_hook=unique)


def local(root, key):
    # A manifest can describe files only within its private evidence root.
    if not isinstance(key, str) or not key or ":" in key or "\\" in key:
        raise ValueError("Invalid evidence path")
    name = PurePosixPath(key)
    if name.is_absolute() or not name.parts or ".." in name.parts or str(name) != key:
        raise ValueError("Use a relative path under the private evidence root")
    path = root.joinpath(*name.parts)
    if path.resolve() != path or not path.is_relative_to(root):
        raise ValueError("Invalid evidence link")
    return path


def file_hash(path):
    if not path.is_file() or path.stat().st_size == 0:
        return None
    return reload_series.digest(path)


def input_hashes(root, components, subjects):
    """Fingerprint shared build inputs once, plus any subject-specific ones."""
    if (
        not isinstance(components, dict)
        or not components.get("common")
        or components.keys() - {"common", *subjects}
    ):
        raise ValueError("Specify the shared build files and only known overrides")
    hashed = {}
    for group, names in components.items():
        if not isinstance(names, list) or not names or len(set(names)) != len(names):
            raise ValueError("Expected distinct build file names")
        hashes = {name: file_hash(local(root, name)) for name in sorted(names)}
        if not all(hashes.values()):
            raise ValueError(f"Missing build inputs for {group}")
        hashed[group] = hashes
    result = {}
    for subject, info in subjects.items():
        inputs = {**hashed["common"], **hashed.get(subject, {})}
        data = [subject, info, inputs]
        result[subject] = hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()
    return result


def evidence_kind(path):
    with path.open("rb") as f:
        head = f.read(40)
    if path.suffix.lower() == ".png" and head.startswith(b"\x89PNG\r\n\x1a\n") and head[12:16] == b"IHDR":
        from PIL import Image

        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            im.load()
            if all(low == high for low, high in im.convert("RGB").getextrema()):
                raise ValueError("Blank review image")
        return "view"
    if path.suffix.lower() == ".mp4" and head[4:8] == b"ftyp":
        # A video is not a hearing check. Keep the corresponding game
        # recording as a WAV for independent inspection.
        probe = subprocess.run(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_type,duration",
                "-of",
                "json",
                str(path),
            ],
            capture_output=True,
            check=False,
            timeout=30,
        )
        if probe.returncode == 0 and any(
            v.get("codec_type") == "video" and float(v.get("duration", 0)) > 0
            for v in json.loads(probe.stdout).get("streams", [])
        ):
            return "view"
    if path.suffix.lower() == ".wav" and head[:4] == b"RIFF" and head[8:12] == b"WAVE":
        with wave.open(str(path), "rb") as audio:
            frames = audio.getnframes()
            width = audio.getsampwidth()
            size = audio.getnchannels() * width
            quiet = b"\x80" if width == 1 else b"\0"
            signal = False
            while frames > 0:
                block = min(frames, 16384)
                data = audio.readframes(block)
                if len(data) != block * size:
                    raise ValueError("Truncated recording")
                signal |= bool(data.strip(quiet))
                frames -= block
            if signal:
                return "sound"
    if path.suffix.lower() == ".json" and read(path):
        return "play"
    if path.suffix.lower() in {".log", ".txt"} and head.strip():
        return "play"
    raise ValueError("Unsupported or damaged evidence")


def verify_contact(key, content, root, row):
    # Recompute the variant count and coverage instead of accepting an
    # aggregate label written by a different test or an older catalogue.
    if not isinstance(content, dict) or content.get("profile") != key or not content.get("details"):
        return "missing"
    counted = reload_series.summarize(reload_series.combinations(key), content["details"])
    if counted["status"] == "failed":
        return "failed"
    if counted["status"] != "passed" or any(content.get(k) != v for k, v in counted.items()):
        return "incomplete"
    if not row.get("model") or not isinstance(row.get("runs"), list) or not row["runs"]:
        return "missing"
    model = local(root, row["model"])
    runs = [local(root, name) for name in row["runs"]]
    for run in runs:
        for path in (run / "stdout.txt", run.with_name(run.name + "_server") / "bw_uiqa.log"):
            if not local(root, path.relative_to(root).as_posix()).is_file():
                return "missing"
    if file_hash(model) != content.get("source"):
        return "changed"
    # Re-run the measurement on the declared private inputs. The pinned
    # JSON alone does not establish that the scene logs still match it.
    measured = reload_series.audit(key, model, runs)
    if measured["status"] != "passed":
        return measured["status"]
    return "passed" if measured == content else "changed"


def observation(root, case, row, current, cache):
    subject, check = case.rsplit("/", 1)
    if not isinstance(row, dict) or not row.get("build"):
        return "incomplete"
    if row["build"] != current:
        return "stale"
    if row.get("result") in ("failed", "incomplete"):
        return row["result"]
    mode = check.partition(".")[0]
    if (
        row.get("result") != "passed"
        or not isinstance(row.get("note"), str)
        or not row["note"].strip()
        or not row.get("files")
    ):
        return "incomplete"
    if not isinstance(row["files"], dict):
        raise TypeError("Evidence needs paths with their digests")
    kinds = set()
    contact_result = "missing"
    for name, pin in row["files"].items():
        path = local(root, name)
        if path not in cache:
            actual = file_hash(path)
            if actual is None:
                return "missing"
            try:
                kind = evidence_kind(path)
            except (OSError, ValueError, EOFError, SyntaxError, wave.Error, subprocess.TimeoutExpired):
                return "damaged"
            cache[path] = actual, kind
        actual, kind = cache[path]
        if pin != actual:
            return "changed"
        kinds.add(kind)
        if check == "play.contact" and path.suffix == ".json":
            if contact_result != "missing":
                raise ValueError("Use one combined contact report")
            contact_result = verify_contact(subject.split("/")[1], read(path), root, row)
    if mode not in kinds:
        return "missing"
    return contact_result if check == "play.contact" else "passed"


def audit(root, manifest, subjects):
    root = root.resolve(strict=True)
    records = manifest.get("reviews", {})
    cases_by_subject = {
        subject: [f"{subject}/{k}" for k in info["checks"]] for subject, info in subjects.items()
    }
    keys = {k for group in cases_by_subject.values() for k in group}
    if not isinstance(records, dict) or records.keys() - keys:
        raise ValueError("Unknown review cases")
    versions = input_hashes(root, manifest["components"], subjects)
    cache = {}
    results = {}
    for subject, names in cases_by_subject.items():
        states = {}
        for case in names:
            status = "unreviewed"
            if case in records:
                status = observation(root, case, records[case], versions[subject], cache)
            states[case.rsplit("/", 1)[1]] = status
        results[subject] = {"build": versions[subject], "checks": states}
    return results


def overview(results):
    totals = {kind: Counter() for kind in ("play", "view", "sound")}
    completed = 0
    for target in results.values():
        for check, state in target["checks"].items():
            totals[check.partition(".")[0]][state] += 1
        completed += all(state == "passed" for state in target["checks"].values())
    return {"targets": len(results), "complete": completed, "checks": totals}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true")
    mode.add_argument("--review", type=Path, help="Local JSON file with components and reviews")
    parser.add_argument("--root", type=Path, help="Private directory containing the inputs and evidence")
    parser.add_argument("--details", action="store_true", help="Include per-case results and fingerprints")
    args = parser.parse_args()
    subjects = plan()
    if args.plan:
        print(json.dumps(subjects, sort_keys=True, indent=2))
        return 0
    if not args.root:
        parser.error("--review requires --root")
    try:
        table = audit(args.root, read(args.review), subjects)
    except (ValueError, KeyError, AttributeError, TypeError, OSError) as error:
        parser.error(str(error))
    status = overview(table)
    print(json.dumps({"summary": status, **({"results": table} if args.details else {})}, sort_keys=True))
    return 0 if status["targets"] and status["complete"] == status["targets"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
