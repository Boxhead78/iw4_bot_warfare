"""Reviewed links for locally built handling and the existing IW4x weapons.

Only field identifiers, local event names and timings belong in the plan.
Actual weapon files, audio streams, joints and animation frames stay local.
"""

import hashlib
import json
import re
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1] / "assets" / "weapon_handling.json"
PLAN_SHA = "7d2f9abecce8434678fb061fb2a594144eb9b86fc87a9643b4c7e30374189316"
KEEP = frozenset(("adsUpAnim", "adsDownAnim", "meleeAnim", "meleeChargeAnim", "idleAnim"))
FIRE = frozenset(("fireSound", "fireSoundPlayer", "lastShotSound", "lastShotSoundPlayer"))
MOTION = frozenset(("reload", "reloadEmpty", "reloadStart", "reloadEnd", "rechamber"))
ALIAS = re.compile(r"bw_cf_[0-9]{3,4}")
SOUND = re.compile(
    r"(?:fire|lastShot|emptyFire|putaway|firstRaise|raise|meleeSwipe|reload(?:Empty|Start|End)?|rechamber)"
    r"Sound(?:Player)?|fireSoundPlayerAkimbo"
)


def plan(cards, installed):
    # Keep field order stable when emitting an additional raw weapon key.
    rows = {uid: {k: entry[k] for k in ("main", "silent", "clips")} for uid, entry in cards.items()}
    content = {"profiles": rows, "installed": installed}
    return (json.dumps(content, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def validate_fields(key, pairs, native):
    if not isinstance(pairs, dict):
        raise TypeError(f"Invalid event list for {key}")
    for field, value in pairs.items():
        if field == "reloadAddTime":
            ok = (
                (native and isinstance(value, str) and re.fullmatch(r"[0-9]\.[0-9]{1,4}", value))
                or (not native and type(value) in (float, int))
            ) and 0 < float(value) <= 15
        elif field == "notetrackSoundMap" and isinstance(value, str):
            notes = value.splitlines()
            ok = 0 < len(notes) <= 16 and len({s.partition(" ")[0] for s in notes}) == len(notes)
            for note in notes:
                event, _, alias = note.partition(" ")
                if event == "melee_knife_stab":
                    ok = ok and event == alias
                else:
                    ok = (
                        ok
                        and ALIAS.fullmatch(alias)
                        and (re.fullmatch(r"weap_[a-z0-9_]+", event) if native else event == alias)
                    )
        elif SOUND.fullmatch(field) and isinstance(value, str):
            ok = ALIAS.fullmatch(value) or (
                not native and not value and field.endswith("SoundPlayer") and field[:-11] in MOTION
            )
        else:
            ok = False
        if not ok:
            raise ValueError(f"Unexpected local binding {key}.{field}")


def validate(data, expected):
    if set(data) != {"profiles", "installed"} or set(data["profiles"]) != set(expected):
        raise ValueError("Missing or unreviewed handling profile")
    for uid, row in data["profiles"].items():
        if not re.fullmatch(r"[a-z0-9_]+", uid) or set(row) != {"main", "silent", "clips"}:
            raise ValueError(f"Unknown profile structure {uid}")
        main, silent, clips = row["main"], row["silent"], row["clips"]
        if not (FIRE | {"reloadAddTime", "notetrackSoundMap"}) <= main.keys():
            raise ValueError(f"Missing firing or reload event for {uid}")
        validate_fields(uid, main, False)
        validate_fields(uid, silent, False)
        if silent and set(silent) not in (FIRE, FIRE | {"fireSoundPlayerAkimbo"}):
            raise ValueError(f"Missing suppressed firing perspective for {uid}")
        if not clips or not all(re.fullmatch(r"viewmodel_[a-z0-9_]+", clip) for clip in clips):
            raise ValueError(f"Unrecognized action name for {uid}")
        if set(clips.values()) != {f"viewmodel_bw_h_{uid}_{n:02d}" for n in range(len(clips))}:
            raise ValueError(f"Missing or shared motion slot for {uid}")
    for key, fields in data["installed"].items():
        if not re.fullmatch(r"weapons/mp/[a-z0-9_]+_mp", key) or not FIRE <= fields.keys():
            raise ValueError("Unexpected local weapon or missing sound")
        validate_fields(key, fields, True)


def load(expected):
    raw = PLAN.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != PLAN_SHA:
        raise ValueError("The reviewed handling plan is required")
    data = json.loads(raw)
    validate(data, expected)
    return data


def align_insert(fields, entry):
    # A segmented start already loads one round. The repeat action therefore
    # normally runs with a nonempty tube even after the last shot. Keep the
    # empty slot correct if a reload is resumed before that transfer.
    main = entry["main"]
    if not main.get("segmentedReload") or "reloadEmptyAnim" in main:
        return
    if main.get("reloadStartAdd") != 1 or main["reloadEmptyTime"] != main["reloadTime"]:
        raise ValueError("An independent empty reload needs a reviewed motion")
    fields["reloadEmptyAnim"] = main["reloadAnim"]
    fields["reloadEmptySound"] = main["reloadSound"]
    fields["reloadEmptySoundPlayer"] = fields.get("reloadSoundPlayer", "")


def apply(fields, row, attachments):
    # Stock locomotion and the separate knife are shared. Handle every
    # actual weapon clip, including attachment-only actions.
    for field, source in tuple(fields.items()):
        if field.endswith("Anim") and source and field not in KEEP:
            if source not in row["clips"]:
                raise ValueError(f"Missing reviewed motion for {source}")
            fields[field] = row["clips"][source]
    fields.update(row["main"])
    if "silencer" in attachments:
        if not row["silent"]:
            raise ValueError("Missing suppressed shot")
        fields.update(row["silent"])
