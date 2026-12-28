"""Reviewed links for locally built handling and the existing IW4x weapons.

Only field identifiers, local event names and timings belong in the plan.
Actual weapon files, audio streams, joints and animation frames stay local.
"""

import hashlib
import json
import re
from pathlib import Path

PLAN = Path(__file__).resolve().parents[1] / "assets" / "weapon_handling.json"
PLAN_SHA = "b41e69470889a8239f6c94f2923b9634ec669a7e153f323d2ae4fab5880426ad"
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
                # The PP90M1's first draw explicitly calls the stock PP2000 lift.
                # Its own empty reload has a different lift. Keep both names scoped.
                if event == "melee_knife_stab" or (key == "pp90m1" and event == "weap_pp2000_lift_plr"):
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


# Additional mechanical aliases in the optional retimed build. Keep the
# existing slots in place for saved classes and the earlier local release.
ACTION_CUES = {
    "an94": (1001, 1006, 586),
    "b23r": (1007, 572),
    "ballista": (1013,),
    "chicom": (1010, 1011),
    "dsr50": (1013, 1014, 572),
    "evo": (1010, 1011),
    "executioner": (1008,),
    "falauto": (1003, 615),
    "fiveseven": (1007,),
    "hamr": (1005, 1006, 670),
    "kap40": (1007, 1008),
    "ksg": (572,),
    "m1216": (936, 937),
    "m27": (1005, 1006),
    "m8a1": (1005, 1006),
    "mp7": (1012,),
    "msmc": (1010, 1011),
    "pdw57": (1010, 1011),
    "qbb": (1005, 1006, 586),
    "r870": (572,),
    "s12": (1002, 936, 937),
    "scar30": (1004, 1005, 1006),
    "smr": (1003, 1006, 586),
    "svuas": (1013, 572, 646),
    "swat556": (1005, 1006),
    "tac45": (1007,),
    "tavorcqb": (1005, 1006, 584, 586),
    "type25": (1005, 1006, 586),
    "vectorfast": (1009, 1010, 1011),
    "xpr50": (1013, 645),
}


def with_events(profiles):
    """The public plan contains identifiers only, no action keys or waveforms."""
    for uid, indices in ACTION_CUES.items():
        fields = profiles[uid]["main"]
        names = [f"bw_cf_{i:03d}" for i in indices]
        fields["notetrackSoundMap"] += "".join(f"\n{k} {k}" for k in names)
        validate_fields(uid, fields, False)


SOUND_PLAN_SHA = "07ca5336c4146b1827bea241abf4c83c7e5feddb10b5c2d531cd8a30f34dc251"


def load(expected, sound_plan: Path | None = None):
    if sound_plan is None:
        raw = PLAN.read_bytes().replace(b"\r\n", b"\n")
        stamp = PLAN_SHA
    else:
        if sound_plan.resolve() != sound_plan.absolute() or not sound_plan.is_file():
            raise ValueError("The complete local sound plan is required alongside mod.ff")
        raw = sound_plan.read_bytes()
        stamp = SOUND_PLAN_SHA
    if hashlib.sha256(raw).hexdigest() != stamp:
        raise ValueError("The reviewed handling plan is required")
    data = json.loads(raw)
    validate(data, expected)
    if sound_plan is not None:
        # A sound-only update must still fit the reviewed base animations,
        # insertion timings, attachment paths and mounted weapon overrides.
        baseline = load(expected)
        if data["installed"] != baseline["installed"]:
            raise ValueError("The sound update changes mounted weapon overrides")
        for key, row in data["profiles"].items():
            old = baseline["profiles"][key]
            if (
                old["clips"] != row["clips"]
                or old["main"]["reloadAddTime"] != row["main"]["reloadAddTime"]
                or any(old[k].keys() != row[k].keys() for k in ("main", "silent"))
            ):
                raise ValueError(f"The sound update changes weapon handling for {key}")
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


# Profiles whose first raise contains no weapon-specific sound event.
# IW4 has independent fields for the first draw and later switches.
# Keep the ordinary switch sound separate from a timed bolt or latch.
PLAIN_FIRST_DRAW = {
    "as50", "b23r", "ballista", "executioner", "falauto", "fiveseven", "kap40",
    "ksg", "ksg12", "l118a", "lsat", "m1216", "m14classic", "m21classic",
    "m249saw", "mg36", "mk46", "mk48", "mp5compact", "mp7", "mp932",
    "msmc", "msr", "p99", "pkp", "pm9", "r700", "r870",
    "rsass", "s12", "service", "skorpion", "tac45", "type95", "usas12",
    "w1200", "xpr50",
}


def cycle_rate(frames: int, fps: float, seconds: float) -> float:
    """Finish a bolt or pump before the next shot without changing the firing interval.

    Rechamber tracks can play at the asset's own rate in IW4. Keep shorter
    cycles and movements already within one millisecond of the game clock.
    """
    if not 0 < frames <= 65535 or not 1 <= fps <= 120 or not 0 < seconds <= 10:
        raise ValueError("Invalid rechamber duration")
    if frames / fps <= seconds + 0.001:
        return fps
    corrected = frames / seconds
    if corrected > 120:
        raise ValueError("Rechamber rate exceeds the supported range")
    return corrected


def first_draw(fields, uid):
    """Reuse the existing lift only where the corresponding track is silent."""
    if not fields.get("firstRaiseAnim"):
        return
    # The world model uses character movement, not the viewmodel events.
    for suffix in ("", "Player"):
        if suffix and uid not in PLAIN_FIRST_DRAW:
            continue
        target = "firstRaiseSound" + suffix
        sound = fields.get("raiseSound" + suffix)
        if sound and not fields.get(target):
            fields[target] = sound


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
