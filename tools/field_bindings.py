"""Bind only the public identifiers from a reviewed local animation set.

There are no samples, source clips or private launch paths here. Reading the
deployment plan must work without the optional offline audio/build tools.
"""

import hashlib
import json
import re
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1] / "assets" / "weapon_motion.json"
PLAN_SHA = "b2779de78e1b572323b45c479673582683e94db1cfd4b64ddd8e77b1f7499fd3"
NOTE = re.compile(r"bw_cf_[0-9]{3,4}")
SHOT = ("fireSound", "fireSoundPlayer")


def validate(uid, entry):
    row = entry.get("main", {})
    if not re.fullmatch(r"[a-z0-9_]+", uid) or set(entry) != {"main", "silent"}:
        raise ValueError(f"Unknown motion row {uid}")
    if not all(row.get(field) for field in (*SHOT, "idleAnim", "fireAnim", "reloadAnim", "notetrackSoundMap")):
        raise ValueError(f"Missing action or firing cue for {uid}")
    if entry["silent"] and set(entry["silent"]) != set(SHOT):
        raise ValueError(f"Both sound perspectives are required for {uid}")
    for field, value in [*row.items(), *entry["silent"].items()]:
        if field == "notetrackSoundMap":
            notes = value.splitlines()
            ok = 0 < len(notes) <= 16 and len(set(notes)) == len(notes)
            for note in notes:
                alias, _, sample = note.partition(" ")
                ok = ok and sample == alias and (alias == "melee_knife_stab" or NOTE.fullmatch(alias))
        elif field.endswith("Anim"):
            ok = re.fullmatch(rf"viewmodel_bw_h_{uid}_[1-9][0-9]*", value)
        elif field.endswith(("Sound", "SoundPlayer")):
            ok = NOTE.fullmatch(value) or (
                not value and field.startswith("reload") and field.endswith("SoundPlayer")
            )
        elif field in {"reloadStartAdd", "reloadAmmoAdd", "segmentedReload"}:
            ok = type(value) is int and value == 1
        else:
            ok = (field.startswith("reload") and field.endswith("Time")
                  and type(value) in (float, int) and 0 < value <= 15)
        if not ok:
            raise ValueError(f"Invalid local field {uid}.{field}")


def load(profiles):
    data = PLAN.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(data).hexdigest() != PLAN_SHA:
        raise ValueError("The reviewed private motion binding plan is required")
    entries = json.loads(data)
    if not entries or set(entries).difference(profiles):
        raise ValueError("Motion plan does not match the available profiles")
    for uid, entry in entries.items():
        validate(uid, entry)
        if uid == "m60":
            # The BO1 belt gun reuses its regular motions for the last
            # cartridge. Otherwise the IW4 RPD clips remain on these slots.
            for pose, last in (("fireAnim", "lastShotAnim"), ("adsFireAnim", "adsLastShotAnim")):
                if pose not in entry["main"]:
                    raise ValueError(f"Missing M60 firing pose {pose}")
                entry["main"].setdefault(last, entry["main"][pose])
    return entries


def apply(fields, entry, attachments):
    # A local shot without a silenced counterpart must never displace
    # either of the correctly attenuated sounds on a suppressed profile.
    previous = {field: fields[field] for field in SHOT}
    fields.update(entry["main"])
    if "silencer" in attachments:
        fields.update(entry["silent"] or previous)
