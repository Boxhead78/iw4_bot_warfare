"""Local action-specific sound placement using the supplied uncompressed effects."""

import field_audio as stock
import field_carry as carry
import field_recordings as frs
import numpy as np
from scipy import signal

# Verified suppressed shots in the supplied T6 bank by handling family.
# Preserve a direct match. When no direct take exists, mix in the
# individual weapon's short mechanical tail rather than its full report.
SUPPRESSED = {"rifle": 1408, "mg": 1601, "smg": 1795, "pistol": 1710, "spread": 1769, "sniper": 1803}

# Different sources are noted explicitly. These are sound design layers,
# not identifications of the corresponding MW3/BO2 firing samples.
DESIGN = {
    # Principal shot, secondary impulse, secondary level, playback speed.
    "acr68": (1409, 1418, 0.26, 0.956),
    "m14ebr": (1416, 1417, 0.31, 0.895),
    "scar556": (1418, 1409, 0.22, 1.085),
    "mp932": (1794, 1778, 0.30, 1.064),
    "l118a": (1804, 1811, 0.32, 0.91),
    "pm9": (1778, 1796, 0.24, 1.105),
    "pp90m1": (1796, 1801, 0.26, 1.071),
    "p99": (1711, 1702, 0.28, 0.952),
    "mp412": (1712, 1416, 0.31, 0.814),
    "fmg9": (1780, 1702, 0.27, 1.055),
    "fad": (1421, 1419, 0.18, 1.048),
    "type95": (1422, 1423, 0.19, 0.955),
    "cm901": (1418, 1417, 0.33, 0.912),
    "svuas": (1417, 1804, 0.21, 0.94),
    "msr": (1804, 1802, 0.24, 0.966),
    "rsass": (1417, 1416, 0.28, 0.897),
    "xpr50": (1802, 1811, 0.26, 0.965),
    "mg36": (1409, 1599, 0.32, 0.938),
    "pkp": (1642, 1416, 0.24, 0.91),
    "mk46": (1642, 1602, 0.30, 1.076),
    "usas12": (1774, 1753, 0.31, 0.89),
    "s12": (1753, 1774, 0.24, 0.941),
}
# Magazine out, magazine in, action, unlock/auxiliary cover, return.
# Prefer identified samples over family mechanics where present.
FAMILIES = {
    "rifle": (1415, 1414, 1413, 1411, 1412),
    "carbine": (1407, 1406, 1404, 1403, 1412),
    "fal": (1393, 1392, 1391, 1411, 1412),
    "m14": (1401, 1400, 1397, 1397, 1398),
    "an": (1384, 1383, 1381, 1411, 1412),
    "belt": (1634, 1633, 1636, 1635, 1630),
    "mp7": (1791, 1790, 1789, 1789, 1789),
    "evo": (1798, 1782, 1781, 1788, 1785),
    "smg": (1783, 1782, 1781, 1788, 1785),
    "pistol": (1723, 1722, 1725, 1724, 1725),
    "colt": (1719, 1718, 1720, 1724, 1720),
    "cylinder": (1713, 1714, 1721, 1724, 1725),
    "r870": (1767, 1757, 1763, 1767, 1768),
    "tube": (1765, 1758, 1763, 1765, 1766),
    "spread": (1771, 1770, 1763, 1765, 1766),
    "sniper": (1838, 1837, 1833, 1833, 1835),
    "rear": (1847, 1846, 1833, 1833, 1835),
}
DRY = {
    "rifle": (1390, 1389),
    "mg": (1596, 1595),
    "pistol": (1709, 1708),
    "spread": (1756, 1755),
    "smg": (1777, 1777),
    "sniper": (1807, 1807),
}
TAGS = {
    "carbine": {"m27", "swat556", "m8a1", "mg36", "acr68", "cm901"},
    "fal": {"falauto"},
    "m14": {"m14ebr", "rsass"},
    "an": {"an94"},
    "belt": carry.BELTS,
    "mp7": {"mp7"},
    "evo": {"evo"},
    "pistol": {"p99", "b23r", "fiveseven", "kap40", "fmg9"},
    "colt": {"tac45"},
    "cylinder": carry.CYLINDERS,
    "r870": {"r870"},
    "tube": {"ksg", "ksg12"},
    "rear": {"svuas", "dsr50"},
    "rifle": {"hamr", "qbb"},
}


def family(uid, group):
    which = [k for k, members in TAGS.items() if uid in members]
    if len(which) > 1:
        raise ValueError(f"Ambiguous controls for {uid}")
    return which[0] if which else group


def voice_table(uid, group):
    family_key = family(uid, group)
    out, enter, pull, opener, close = FAMILIES[family_key]
    result = {
        "clipout": out,
        "clipin": enter,
        "chamber": pull,
        "open": opener,
        "close": close,
        "loop": enter,
        "lift": 782,
        "unlock": 1836,
        "lock": 1834,
        "hit": 1402,
    }
    if uid in carry.BELTS:
        result.update(lift=1639, feed=1632, seat=1638, release=1637, hit=1631)
    if uid == "m1216":
        result.update(index=1772)
    if uid == "mp7":
        result.update(lift=1792)
    if uid in ("r870", "ksg12", "ksg"):
        result.update(lift=785)
    return result


def events(zone, uid, action, clip, change):
    """Align the acoustic impact to the part motion, retaining earlier handling noise."""
    warp = carry.hand.rephase(change[0], clip.frames, change[1])[0] if change else (lambda t: t)
    result = []
    for sid, t in clip.notes:
        key = zone.slots[sid]
        if not key.startswith("weap_"):
            continue
        label = key.removesuffix("_plr").rsplit("_", 1)[-1]
        if label in ("fire", "drop", "raise"):
            # Dedicated first/third-person shot and equipment channels.
            continue
        if uid == "m1216" and "fire" in action.lower() and label == "open":
            label = "index"
        if label == "lift" and ("raise" in action.lower() or "drop" in action.lower()):
            continue
        if uid in carry.BELTS and action in carry.LOAD:
            if label == "chamber":
                result.append(("release", 31 / clip.frames))
            if label == "open":
                result.extend([("feed", 93 / clip.frames), ("seat", 172 / clip.frames)])
        if action == "firstRaiseAnim" and label == "close" and t == 1:
            # SCAR's handle actually returns to battery at frame 21 of 37.
            m = carry.fd.Motion(zone, clip)
            if (
                clip.frames != 37
                or np.linalg.norm(np.subtract(m.p("j_reload", 21), m.p("j_reload", 37))) > 0.01
            ):
                raise ValueError(f"Unrecognized cocking action on {uid}")
            t = 21 / 37
        if change and label in ("clipin", "loop") and uid not in carry.BELTS:
            # The initial metal contact precedes the final click.
            mark = change[1]
            lead = 2 if uid not in carry.TUBES else 4
            t = (mark - lead) / clip.frames
        elif change and label == "close" and uid in carry.BELTS:
            t = (change[1] - 3) / clip.frames
        else:
            t = warp(t)
        result.append((label, t))
    if action in carry.LOAD and not result:
        raise ValueError((uid, action, "no reload sound"))
    return sorted(result, key=lambda x: x[1])


class Track:
    def __init__(self, source, mixer):
        self.source = source
        self.mix = mixer
        self._takes = {}

    def take(self, i):
        if i not in self._takes:
            self._takes[i] = self._decode(i)
        return self._takes[i]

    def _decode(self, i):
        if not (780 <= i <= 788 or 1381 <= i <= 1847):
            raise ValueError("Outside reviewed handling and firing effects")
        data, rows = self.source.banks[5]
        row = rows[i]
        if row.rate != 6 or row.codec != 0 or row.loop or not 1 <= row.channels <= 2:
            raise ValueError(f"Unexpected recording format at {i}")
        v = frs.pcm(data[row.offset : row.offset + row.length], row.channels)
        if len(v) != row.frames:
            raise ValueError("Incomplete recording")
        return signal.resample_poly(v, 147, 160, axis=0, window=("kaiser", 10))

    def effect(self, i, kind="note", player=True):
        x = self.take(i)
        speed = (0.975, 1.025) if kind != "shot" else (0.993, 1.007)
        return self.mix.add(("t6", i, kind, player), x, speed, [f"cmn_root:{i}"], kind, plr=player)

    def swipe(self, player):
        # The IW4 knife has its own animations. Preserve the cut and impact
        # while using a recorded T6 knife movement for the swing.
        return self.effect(1674, "misc", player)

    def designed(self, uid, player):
        a, b, amount, speed = DESIGN[uid]
        front = signal.resample(self.take(a), round(len(self.take(a)) / speed))
        body = self.take(b)
        start = 132
        end = min(len(body), round(0.18 * 44100))
        channels = max(front.shape[1], body.shape[1])
        mix = np.zeros((max(len(front), start + end), channels))
        mix[: len(front)] += frs.normalize(front)
        wave = frs.normalize(body)[:end] * np.hanning(2 * end)[end:, None]
        mix[start : start + end] += wave * amount
        return self.mix.add(
            ("layered", uid, player),
            mix,
            (0.993, 1.007),
            [f"cmn_root:{a}", f"cmn_root:{b}"],
            "shot",
            plr=player,
        )

    def suppressed(self, uid, source, direct, group, owner):
        donor = direct or SUPPRESSED[group]
        stem = self.take(donor)
        level = 0.79 if owner else 0.66
        if direct:
            key = ("damped", donor, owner)
            sound = stem
            layers = [f"cmn_root:{donor}"]
        else:
            key = ("quiet", uid, owner)
            report = source or DESIGN[uid][0]
            layers = [f"cmn_root:{donor}", f"cmn_root:{report}"]
            width = max(0.5, min(1.6, carry.FORM[uid][3]))
            speed = 1.028 - 0.052 * width
            stem = signal.resample(stem, round(len(stem) / speed))
            sample = self.take(report)
            cutoff = signal.butter(2, (710, 7500), fs=44100, btype="bandpass", output="sos")
            click = signal.sosfilt(cutoff, sample[970:8160], axis=0)
            envelope = signal.windows.tukey(len(click), alpha=0.42)[:, None]
            sound = np.zeros((max(len(stem), 970 + len(click)), max(stem.shape[1], sample.shape[1])))
            sound[: len(stem)] += frs.normalize(stem)
            sound[970 : 970 + len(click)] += 0.14 * frs.normalize(click) * envelope
        alias = self.mix.add(key, sound, (0.993, 1.007), layers, "shot", vol=level, plr=owner)
        if not owner:
            self.mix.meta[alias]["mix"]["reach"] = 1650
        return alias

    def shots(self, uid, group, supports_quiet):
        p, quiet, distant = stock.FIRE.get("ksg" if uid == "ksg12" else uid, (None, None, None))
        fields = {}
        for own, take in ((True, p), (False, distant or p)):
            alias = self.effect(take, "shot", own) if take else self.designed(uid, own)
            for tag in ("fireSound", "lastShotSound"):
                fields[tag + ("Player" if own else "")] = alias
        silent = {}
        if supports_quiet:
            for owner in (True, False):
                alias = self.suppressed(uid, p, quiet, group, owner)
                for tag in ("fireSound", "lastShotSound"):
                    silent[tag + ("Player" if owner else "")] = alias
        return fields, silent
