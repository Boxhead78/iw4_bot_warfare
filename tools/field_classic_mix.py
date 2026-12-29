"""Build the cue sheets and reproducible local IW4 overlays for the matching hand tracks."""

from __future__ import annotations

import arsenal_profiles as ap
import field_recordings as frs
import numpy as np
from scipy import signal

from field_classic_pose import new_set


class Bank:
    def __init__(self, v):
        self.v = v
        self.mapping = {}
        self.streams = {}
        self.meta = {}
        self.rendered = {}

    def render(self, src, k):
        kw = {
            "weap_winchest1200_start_plr": "weap_winch1200_start_plr",
            "fly_gear_reload_pl": "fly_gear_reload_plr",
        }.get(k, k)
        if (src, kw) not in self.rendered:
            if src == "bo" and kw == "fly_gear_reload_plr":
                path = "sound\\fly\\gear\\rattle\\rattle_02.wav"
                arr, speed, layers = self.v.wave(src, path), (0.96, 1.04), [path]
            else:
                arr, speed, layers = self.v.assemble(src, kw)
            self.rendered[src, kw] = arr, speed, layers
        return self.rendered[src, kw]

    def add(self, key, arr, speed, layers, typ, vol=1, plr=True, *, replace=False):
        if replace:
            if key not in self.mapping or key[-1] != "world" or typ != "note" or plr:
                raise ValueError("Only a registered third-person action cue may be updated")
            name = self.mapping[key]
        elif key in self.mapping:
            return self.mapping[key]
        else:
            name = "bw_cf_%03d" % len(self.mapping)
        if typ == "shot":
            if plr:
                channel, near, reach, gain = 25, 500000, 2500000, 0.5
            else:
                channel, near, reach, gain = 21, 35, 4300, 0.53
        else:
            if plr:
                channel, near, reach, gain = (
                    17,
                    7,
                    500,
                    {"note": 0.425, "dry": 0.32, "lift": 0.315, "misc": 0.29, "cloth": 0.116}.get(typ, 0.36),
                )
            else:
                # IW4 channel 16 is positional reload. Channel 17 is reload2d
                # and would put a distant player's movements in the local mix.
                channel, near, reach, gain = 16, 12, 570, 0.351
        variations = [arr]
        takes = [layers]
        if typ == "shot" and key[0] == "bo":
            chain = key[1]
            names = set()
            n = 1
            while chain and chain not in names and len(names) < 6:
                names.add(chain)
                group = self.v.samples(key[0], chain)
                if not group:
                    break
                n = max(n, len(group))
                chain = group[0][1]
            for choice in range(1, n):
                alt, rate, files = self.v.assemble(key[0], key[1], choice)
                if files in takes:
                    continue
                if rate != speed:
                    raise ValueError(("take mix", key, rate, speed))
                variations.append(alt)
                takes.append(files)
        hz = 44100 if plr and typ == "shot" else 22050
        variants = []
        for x in variations:
            if not plr or channel != 25:
                x = frs.mono(x)
            if hz != 44100:
                x = signal.resample_poly(x, 1, 2, axis=0, window=("kaiser", 9.5))
            if hz == 22050:
                pcm = frs.pack(x, False, 0.86)
            else:
                y = (
                    frs.normalize(
                        signal.sosfilt(signal.butter(2, 18, btype="high", fs=hz, output="sos"), x, axis=0)
                    )
                    * 0.86
                )
                if np.max(abs(y.mean(0))) > 0.02 or not np.isfinite(y).all():
                    raise ValueError(key)
                pcm = np.rint(y * 32767).astype("<i2").tobytes()
            variants.append(pcm)
        if not 0.5 <= speed[0] <= speed[1] <= 2:
            raise ValueError((key, speed))
        mix = dict(
            near=near,
            reach=reach,
            gain=gain * vol,
            flags=4,
            channel=channel,
            channels=x.shape[1],
            pitch=speed,
            duck=0.9 if plr else 0.7,
            rate=hz,
        )
        data = variants[0] if len(variants) == 1 else tuple(variants)
        self.streams[name] = (data, mix)
        self.meta[name] = dict(
            src=list(key),
            paths=layers,
            takes=takes,
            rate=hz,
            n=[len(t) // (2 * x.shape[1]) for t in variants],
            mix=mix,
        )
        self.mapping[key] = name
        return name

    def voice(self, src, k, typ, plr=True):
        key = (src, k, typ, plr)
        if key in self.mapping:
            return self.mapping[key]
        arr, speed, layers = self.render(src, k)
        return self.add(key, arr, speed, layers, typ, plr=plr)

    def world(self, uid, field, notes, ms, *, replace=False):
        parts = []
        labels = []
        for alias, s in notes:
            m = self.meta[alias]
            mix = m["mix"]
            pcm = (
                np.frombuffer(self.streams[alias][0], dtype="<i2").astype(float).reshape(-1, mix["channels"])
                / 32768
            )
            speed = sum(mix["pitch"]) / 2
            data = signal.resample(pcm, round(len(pcm) * 2 / speed)) * mix["gain"]
            parts.append((round(s * ms * 44.1), data))
            labels += m["paths"]
        if not parts:
            return None
        length = max(i + len(s) for i, s in parts)
        out = np.zeros((length, 1))
        for i, s in parts:
            out[i : i + len(s)] += s
        return self.add((uid, field, "world"), out, (1.0, 1.0), labels, "note", plr=False, replace=replace)


def build_gun(v, local, r, lib, uid, src, meshes):
    z = getattr(v, src)
    data = z.definition(uid)

    def cue(n):
        return lib.voice(src, n, "cloth" if "fly_gear" in n else "note")

    fs, marks, names = new_set(z, local, r, uid, meshes, cue)
    card = {"main": fs, "silent": {}, "marks": marks}
    mw = ap.definition(ap.PROFILES[uid], ())
    # Melee in IW4 explicitly uses an independently animated knife.
    tape = ["melee_knife_stab melee_knife_stab"]
    tape += list(dict.fromkeys(name + " " + name for name in names.values()))
    if len(tape) > 16:
        raise ValueError((uid, tape))
    fs["notetrackSoundMap"] = "\n".join(tape)
    for field, key in data.items():
        if not key or not (field.endswith("SoundPlayer") or field.endswith("Sound")):
            continue
        if field.startswith("reload") or "altSwitch" in field:
            continue
        if not v.samples(src, key):
            continue
        p = field.endswith("Player")
        typ = (
            "dry"
            if field.startswith("emptyFire")
            else "shot"
            if field.startswith(("fire", "lastShot"))
            else "lift"
            if "raise" in field.lower() or "putaway" in field.lower()
            else "misc"
        )
        fs[field] = lib.voice(src, key, typ, p)
    for field, amount, key in [
        ("reloadAnim", "reloadTime", "reloadSound"),
        ("reloadEmptyAnim", "reloadEmptyTime", "reloadEmptySound"),
        ("reloadStartAnim", "reloadStartTime", "reloadStartSound"),
        ("reloadEndAnim", "reloadEndTime", "reloadEndSound"),
    ]:
        if field in marks:
            fs[key] = lib.world(
                uid, field, marks[field], round((fs[amount] if amount in fs else mw[amount]) * 1000)
            )
        elif (
            field == "reloadEmptyAnim"
            and "reloadSound" in fs
            and fs.get("reloadEmptyAnim") == fs.get("reloadAnim")
        ):
            fs[key] = fs["reloadSound"]
        elif key in data and v.samples(src, data[key]):
            fs[key] = lib.voice(src, data[key], "note", False)
    if "silencer" in ap.profile_options(ap.PROFILES[uid]):
        sil = z.entries.get((uid, "_silencer"), {})
        for k in ("fireSoundPlayer", "fireSound"):
            if sil.get(k) and v.samples(src, sil[k]):
                card["silent"][k] = lib.voice(src, sil[k], "shot", k.endswith("Player"))
    return card
