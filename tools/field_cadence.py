"""Synchronise mechanical notes with prepared private action tracks."""

from __future__ import annotations

import re
import struct
from types import SimpleNamespace

import field_bolt
import field_carry as carry
import field_cues
import field_local

COMPILED = "compiled/zone_out/mod/mod.ff"
COMPILED_SHA = "3d3ae829add5e520c5f3e6a62fce650ca97f7226e5521a540bd3768ecc25eb6b"


def sources(archive):
    body = field_local.payload(archive)
    num, table, count, entries = struct.unpack_from("<4I", body, 40)
    if (num, table, count, entries) != (359, 0xFFFFFFFF, 472, 0xFFFFFFFF):
        raise ValueError("Unexpected action source table")
    slots = []
    pos = 56 + 4 * num
    for (offset,) in struct.iter_unpack("<I", body[56:pos]):
        if not offset:
            slots.append("")
        else:
            end = body.index(0, pos)
            slots.append(body[pos:end].decode("ascii"))
            pos = end + 1
    zone = SimpleNamespace(b=body, slots=slots)
    offsets = {
        m[0][:-1].decode("ascii"): (body[m.start() - 88 : m.start()], m.end())
        for m in re.finditer(rb"viewmodel_[a-z0-9_]{2,90}\x00", body)
        if m.start() >= 88 and body[m.start() - 88 : m.start() - 84] == b"\xff" * 4
    }
    if len(offsets) != count:
        raise ValueError("Incomplete source notetracks")
    return zone, offsets


def markers(zone, offsets, row):
    offset = 0
    notes = []
    for name in row["source"].split("+"):
        clip = field_bolt.decode(zone, *offsets[name])
        for i, t in clip.notes:
            label = zone.slots[i]
            if label.startswith("sndnt#"):
                f = round(t * clip.frames)
                if not 0 <= f <= clip.frames or abs(f - t * clip.frames) > 0.005:
                    raise ValueError("Unrecognised source event timing")
                notes.append((label[6:], offset + f))
        offset += clip.frames
    if offset != int(row["source_frames"]):
        raise ValueError("Action duration changed")
    return notes


def relative(row, f):
    """Invert the transfer's piecewise mapping around the receiver latch."""
    src = float(row["source_frames"])
    dst = float(row["iw4_frames"])
    if not 0 <= f <= src:
        raise ValueError("Mechanical event outside the source action")
    if not row["magazine"]:
        return f / src
    marker = float(row["source_event"])
    latch = float(row["iw4_event"])
    if not 0 < marker < src or not 0 < latch < dst:
        raise ValueError("Missing magazine timing")
    if f < marker:
        lead = 1 if row["magazine"] == "source-magazine" else 0
        target = f * (latch - lead) / (marker - lead)
    else:
        target = latch + (f - marker) * (dst - latch) / (src - marker)
    return target / dst


def sound_index(label, uid, table):
    """Use reviewed bank entries. Prefer the actual mechanism where it exists."""
    if label in ("fly_gear_reload_plr", "wpn_melee_regrip_plr"):
        return 782
    if label.startswith(("fly_reload_cloth_", "prj_brass_")):
        # Stock equipment movement and shell impacts remain separate.
        return None
    if not label.startswith("fly_"):
        raise ValueError(f"{uid}: unsupported event {label}")
    # The HAMR includes a distinct early MP7 release click before its own
    # drum comes free. It must not be collapsed onto the second marker.
    if label == "fly_mp7_mag_out":
        return 1791
    key = label.split("_", 2)[2]
    special = {
        "start": table["lift"],
        "mag_in": table["clipin"],
        "mag_out": table["clipout"],
        "tap": table["hit"],
        "button": 1403,
        "dial_sight": 1845,
        "empty": 1713,
        "load": 1714,
        "shell_in": table["loop"],
        "slide_forward": table["close"],
        "slide_back": 1724,
        "stock": 1784,
        "pull_charge": 1788,
        "charge": table["chamber"],
        "pull": 1411,
        "release": 1412,
        "bolt_back": 1411,
        "bolt_release": 1412,
        "bolt_forward": 1412,
        "bolt_up": 1836,
        "bolt_down": 1834,
        "open": table["open"],
        "close": table["close"],
    }
    if uid in carry.BELTS:
        special.update(lift_belt=1632, seat_belt=1638, open=1635, close=1630, pull=1636, release=1637)
    if uid in ("r870", "ksg", "ksg12"):
        special.update(pull=table["open"], release=table["close"])
    if uid in ("m1216", "s12"):
        special.update(pull=1765, release=1766)
    if uid in ("svuas", "dsr50", "xpr50", "ballista"):
        special.update(bolt_back=1833, bolt_forward=1835)
    if uid == "falauto":
        special.update(bolt_back=1397, bolt_release=1391)
    if uid == "evo":
        special.update(bolt_back=1788, bolt_release=1781)
    if uid == "executioner":
        special.update(open=1724, close=1721)
    if key == "futz":
        if uid in carry.BELTS:
            return 1631
        if uid in ("svuas", "dsr50", "ballista", "xpr50"):
            return 1812
        if uid in ("b23r", "tac45", "fiveseven", "kap40"):
            return 1717
        if uid in ("chicom", "msmc", "pdw57", "evo", "vectorfast"):
            return 1786
        return {"an94": 1382, "falauto": 1399, "smr": 1399, "s12": 1394}.get(uid, 1405)
    return special[key]


def index_notes(row, notes):
    uid, action = row["profile"], row["action"]
    wiring = field_cues.voice_table(uid, carry.setup(uid)["weaponClass"])
    if action == "reloadStartAnim" and uid in carry.TUBES:
        # The receiver doesn't count a round in this transition. The first
        # physical insertion plays on the empty repeat; avoid a phantom shell.
        return []
    if row["magazine"] == "belt":
        # The lid, box, feed and latch remain on the receiving rig.
        return []
    result = []
    for label, frame in notes:
        i = sound_index(label, uid, wiring)
        if i is None:
            continue
        time = relative(row, frame)
        if row["magazine"] and label.endswith(("_mag_in", "_shell_in", "judge_load")):
            # Keep the transient just before seating. The first part of the
            # sample is the metal sliding past the springs of the catch.
            lead = 4 if uid in carry.TUBES else 2
            time = (int(row["iw4_event"]) - lead) / float(row["iw4_frames"])
        if not 0 <= time < 1:
            raise ValueError(f"{uid}: transfer outside action")
        result.append((i, time, label))
    return result


def perform(folder, rows, profiles, track, reader):
    """Plan new sound maps before mutating the receiving reel."""
    zone, offsets = sources(reader(folder, COMPILED, COMPILED_SHA))
    staged = {}
    alias_by_index = {}
    for row in rows:
        if row["game"] != "BO2":
            continue
        events = index_notes(row, markers(zone, offsets, row))
        if events:
            staged[row["target"]] = events
            alias_by_index.update(dict.fromkeys(i for i, _, _ in events))
    for sample in sorted(alias_by_index):
        alias_by_index[sample] = track.effect(sample, "cloth" if sample == 782 else "note")
    changes = {}
    reload_acts = {}
    additions = {}
    for row in rows:
        key = row["target"]
        if key not in staged:
            continue
        uid, action = row["profile"], row["action"]
        card = profiles[uid]
        asset = next(k for k, v in card["clips"].items() if v == key)
        current = card["marks"].get(asset, ())
        original = {track.mix.meta[k]["src"][1]: (k, t) for k, t in current}
        dst = []
        for i, t, label in staged[key]:
            if row["magazine"] == "target-magazine" and label.endswith("_mag_out") and i in original:
                # The present magazine is animated by the destination.
                t = original[i][1]
            dst.append((alias_by_index[i], t))
        if 782 in original and not any(k == original[782][0] for k, _ in dst):
            dst.append(original[782])
        dst.sort(key=lambda pair: pair[1])
        if len(set(dst)) != len(dst) or not dst:
            raise ValueError(f"{key}: duplicated or missing action sound")
        names = card["main"]["notetrackSoundMap"].splitlines()
        for code, _ in dst:
            pair = f"{code} {code}"
            if pair not in names:
                additions.setdefault(uid, set()).add(code)
        changes[key] = dst
        if asset in card["marks"] and not any(k.startswith("bw_cf_") for k, _ in current):
            raise ValueError("Unexpected local action keys")
        card["marks"][asset] = dst
        if "reload" in action.lower() or "rechamber" in action.lower():
            reload_acts.setdefault(uid, set()).add(asset)
    supplements = {}
    for uid in sorted(additions):
        values = profiles[uid]["main"]
        new = sorted(additions[uid])
        values["notetrackSoundMap"] += "".join(f"\n{k} {k}" for k in new)
        if len(values["notetrackSoundMap"].splitlines()) > 16:
            raise ValueError(f"{uid}: too many IW4 notetrack slots")
        supplements[uid] = new
    for uid, assets in reload_acts.items():
        card = profiles[uid]
        gun = carry.setup(uid)
        for action in ("reload", "reloadEmpty", "reloadStart", "reloadEnd", "rechamber"):
            asset = gun.get(action + "Anim")
            if asset not in assets:
                continue
            if (
                action == "reloadEmpty"
                and asset == gun["reloadAnim"]
                and gun["reloadTime"] == gun["reloadEmptyTime"]
            ):
                continue
            alias = card["main"][action + "Sound"]
            ms = round(float(gun[action + "Time"]) * 1000)
            if alias != track.mix.mapping.get((uid, action, "world")):
                raise ValueError("Orphaned third-person action cue")
            track.mix.world(uid, action, card["marks"][asset], ms, replace=True)
    return changes, supplements
