"""Read the three verified private IW3 / T5 zones used by the local build.

These are unencrypted IWffu100 inputs. Weapon definitions come from the
normal Unlinker export. Name lookup never scans directories of other games.
"""

from __future__ import annotations

import collections
import math
import re
import struct
import subprocess
import zlib

import field_local as loc
import field_recordings as frs
import numpy as np
from scipy import signal

UNLINKER = "f33f3cdd6d9151f1ecfd36a28e1aebaaa4ffd9dc1441363fcf0c6403cf85ea95"
ZONES = {
    "iw3multi": ("common_mp.ff", 5, "602c068b34f6a32147bfc7727b4f18b6a37fe47b4e99c68f5e25c6507c637320"),
    "iw3locale": (
        "localized_common_mp.ff",
        5,
        "c69a26b694f3f42a46de5195e10f329e9d7c3f57689d7c789ba2f85b5b8eaf08",
    ),
    "t5multi": ("common_mp.ff", 473, "7b2174dfc8d807420b689d24ad2bcff6f00851da70da15ce0ca2eb452307ec9e"),
}
NAMES = {
    "iw3multi": {
        "service": "colt45",
        "mp5compact": "mp5",
        "w1200": "winchester1200",
        "m249saw": "saw",
        "r700": "remington700",
        "m4classic": "m4",
        "g3": "g3",
        "m14classic": "m14",
        "m21classic": "m21",
        "g36c": "g36c",
        "mp44": "mp44",
        "skorpion": "skorpion",
        "m60e4": "m60e4",
    },
    "t5multi": {
        "famasauto": "famas",
        "augrifle": "aug",
        "m4commando": "commando",
        "stakeout": "ithaca",
        "fulluzi": "uzi",
        "olympia": "rottweil72",
        "m16classic": "m16",
        **{
            k: k
            for k in (
                "enfield",
                "galil",
                "g11",
                "mac11",
                "pm63",
                "mpl",
                "spectre",
                "kiparis",
                "hk21",
                "rpk",
                "m60",
                "stoner63",
                "hs10",
                "l96a1",
                "psg1",
                "asp",
                "makarov",
                "python",
                "cz75",
            )
        },
    },
}


def read_zone(key, folder):
    name, version, stamp = ZONES[key]
    path = loc.checked(folder.absolute() / name, stamp)
    data = path.read_bytes()
    if data[:12] != b"IWffu100" + struct.pack("<I", version):
        raise ValueError(f"Unrecognized local zone {key}")
    return zlib.decompress(data[12:])


def definitions(key, folder, program, cache):
    # A newly created temporary folder is required for each export.
    program = loc.checked(program.absolute(), UNLINKER)
    name, _, stamp = ZONES[key]
    path = loc.checked(folder.absolute() / name, stamp)
    dest = cache / key
    dest.mkdir()
    args = [program, "--no-color", "--skip-obj", "--include-assets", "weapon", "--output-folder", dest, path]
    subprocess.run(
        args,
        cwd=dest,
        check=True,
        timeout=140,
        capture_output=True,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )
    return read_definitions(key, dest / "weapons")


def read_definitions(key, folder):
    data = {}
    for uid, token in NAMES[key].items():
        for suffix in ("", "_silencer", "_speed"):
            path = folder / (token + suffix + "_mp")
            if suffix and not path.exists():
                continue
            if path.resolve() != path.absolute() or not path.is_file():
                raise ValueError(f"Missing definition {token}")
            f = path.read_text("latin1").split("\\")
            if f[0] != "WEAPONFILE" or len(f) % 2 != 1:
                raise ValueError(f"Malformed definition {token}")
            record = dict(zip(f[1::2], f[2::2], strict=True))
            if not record.get("idleAnim") or not record.get("gunModel"):
                raise ValueError(f"Incomplete definition {token}")
            data[uid, suffix] = record
    return data


class ForeignZone:
    def __init__(self, k, zone, entries):
        self.key = k
        self.b = zone
        self.entries = entries
        version = ZONES[k][1]
        if not (version in (5, 473)):
            raise ValueError("Invalid data for version in(5,473)")
        self.black = version == 473
        head = 36 if self.black else 44
        count, ref, ac, arp = struct.unpack_from("<4I", self.b, head)
        if not (ref == arp == 4294967295 and count < 10000):
            raise ValueError("Invalid data for ref==arp==4294967295 and count<10000")
        cur = loc.Block(self.b, head + 16)
        self.slots = []
        for (ref,) in struct.iter_unpack("<I", cur.take(4 * count)):
            if not (ref in (0, 4294967295)):
                raise ValueError("Invalid data for ref in (0,4294967295)")
            self.slots.append(cur.string()[:-1].decode("ascii") if ref else "")
        self.begin = cur.pos + 8 * ac
        self.animations = {}
        size = 104 if self.black else 88
        for m in re.finditer(rb"viewmodel_[a-zA-Z0-9_]{2,130}\x00", self.b):
            pos = m.start()
            if self.b[pos - size : pos - size + 4] == b"\xff" * 4:
                name = m.group()[:-1].decode("ascii").lower()
                self.animations.setdefault(name, []).append(pos)

    def anim(self, name):
        raw = name.encode("ascii") + b"\0"
        size = 104 if self.black else 88
        many = self.animations.get(name.lower(), [])
        if len(many) != 1:
            raise ValueError([name, len(many)])
        k = many[0]
        q = self.b[k - size : k]
        if self.black:
            q = q[:18] + q[24:38] + q[40:56] + q[64:]
        h = q[:16] + bytes([q[16] + 2 * q[17]]) + q[18:31] + b"\0\0" + q[32:]
        if not (len(h) == 88):
            raise ValueError("Invalid data for len(h)==88")
        tape = k + len(raw)
        n = h[26]
        r = h[27]
        pos = tape + 2 * n
        ids = struct.unpack_from(f"<{n}H", self.b, tape)
        events = [
            (self.slots[x], round(t, 3)) for x, t in struct.iter_unpack("<Hxxf", self.b[pos : pos + 8 * r])
        ]
        return h, [self.slots[x] for x in ids], events, tape

    def definition(self, uid, suffix=""):
        return self.entries[uid, suffix]


def load_iw3(b):
    # Sound name, speaker and file positions use XFile virtual offsets.
    # Data lengths are exact. No search based on closest filename.
    off = virt = 0
    F = 0xFFFFFFFF
    names = {}
    loaded = {}
    sounds = {}
    streams = {}
    rows = {}
    errors = collections.Counter()
    # Identify root aliases by their full wire header, then resolve inline
    # aliases carrying a backward string reference in a second pass.

    def label_at(o):
        return b[o : b.index(b"\0", o)].decode("ascii")

    def label(key):
        nonlocal off, virt
        if key != F:
            return names.get(key)
        text = label_at(off)
        names[virt + 1] = text
        off += len(text) + 1
        virt += len(text) + 1
        return text

    def pad():
        return (virt + 3) & ~3

    def soundfile(ref):
        nonlocal off, virt
        if ref != F:
            return ref
        base = pad() + 1
        kind, exists, raw = struct.unpack_from("<BBxxI", b, off)
        if not (kind in (1, 2) and exists in (0, 1)):
            raise ValueError((kind, exists))
        off += 8
        virt = base + 7
        if kind == 1:
            if raw == F:
                sub = struct.unpack_from("<11I", b, off + 4)
                if sub[1] == 0 and sub[3] == 0 and b[off + 48 : off + 58] == b",null.wav\0":
                    off += 58
                    virt += 14
                    sounds[base] = None
                    return base
                if not (sub[0] == F and sub[1] in (1, 17, 0x10001) and sub[5] in (8, 16) and sub[6] in (1, 2)):
                    raise ValueError(sub[:7])
                off += 48
                virt += 4
                title = label(sub[0])
                virt = pad() + 4
                if not (title is not None):
                    raise ValueError("Invalid data for title is not None")
                samples = b[off : off + sub[3]]
                off += len(samples)
                loaded[title] = (sub, samples)
                sounds[base] = title
            else:
                errors["audio link"] += 1
        else:
            x, y = struct.unpack_from("<II", b, off)
            off += 8
            virt += 8
            streams[base] = (label(x), label(y))
        return base

    def parse(head):
        nonlocal off, virt
        tag, ptr, n = struct.unpack_from("<3I", b, head)
        if not (ptr == F and 1 <= n <= 40):
            raise ValueError("Invalid data for ptr==F and 1<=n<=40")
        off = head + 12
        if tag == F:
            text = label_at(off)
            off += len(text) + 1
            tag = struct.unpack_from("<I", b, off)[0]
            if not (0x40000000 < tag < 0x41000000):
                raise ValueError("Invalid data for 0x40000000<tag<0x41000000")
            names[tag] = text
            virt = (tag + len(text) + 3) & ~3
        else:
            text = names[tag]
            virt = (tag + len(text) + 3) & ~3
            if not (tag == struct.unpack_from("<I", b, off)[0]):
                raise ValueError("Invalid data for tag==struct.unpack_from('<I',b,off)[0]")
        start = off
        off += n * 92
        virt += n * 92
        current = []
        for j in range(n):
            record = b[start + j * 92 : start + (j + 1) * 92]
            alias, subtitle, secondary, chain, audio = struct.unpack_from("<5I", record)
            if not (alias == tag):
                raise ValueError("Invalid data for alias==tag")
            label(subtitle)
            next_string = virt + 1
            label(secondary)
            if secondary == F:
                secondary = next_string
            next_string = virt + 1
            label(chain)
            if chain == F:
                chain = next_string
            s = soundfile(audio)
            current.append((s, secondary, chain, record))
            curve, speaker = struct.unpack_from("<I12xI", record, 72)
            if (curve == F or speaker == F) and j < n - 1:
                raise ValueError(("curve", text, j))
        rows[text] = current
        return off

    for m in re.finditer(rb"\xff{8}[\x01-\x24]\x00{3}([A-Za-z0-9_ :.\\/-]{2,130})\x00", b):
        head = m.start()
        if not 0x40000000 < struct.unpack_from("<I", b, m.end())[0] < 0x41000000:
            continue
        try:
            off = parse(head)
            while off + 12 <= len(b):
                ref, ptr, n = struct.unpack_from("<3I", b, off)
                if ref not in names or ptr != F or n not in range(1, 41):
                    break
                off = parse(off)
        except (ValueError, KeyError, IndexError, struct.error, AssertionError) as x:
            errors[str(x)[:60]] += 1
    # Scanning also encounters embedded strings without a sound list. Require
    # the reviewed roster and resolve each actual cue against loaded data.
    if (len(rows), len(sounds), len(loaded)) != (2737, 703, 702):
        raise ValueError("Incomplete IW3 alias table")
    return rows, sounds, loaded, names, streams


def alias_key(text):
    result = 0x1505
    for x in text.lower().encode("ascii"):
        result = (x + 65599 * result) & 4294967295
    return result or 1


def visit_t5(data):
    point = data.index(b"mpl_common.all\0")
    head = struct.unpack_from("<10I", data, point - 40)
    a = point + 15
    items = list(struct.iter_unpack("<5I", data[a : a + 20 * head[1]]))
    F = 0xFFFFFFFF
    cur = a + 20 * len(items)
    voff = struct.unpack_from("<I", data, data.index(b"\0", cur) + 1)[0] - 1
    names = {}
    waves = {}
    sfiles = {}
    loaded = {}
    full = []
    stats = collections.Counter()

    def align(n):
        nonlocal voff
        voff = (voff + n - 1) & -n

    def take(n, physical=False):
        nonlocal cur, voff
        start = cur
        cur += n
        if not physical:
            voff += n
        if cur > len(data):
            raise ValueError(("too far", start, n))
        return data[start:cur]

    def string(ref):
        if not ref:
            return None
        if ref != F:
            return names.get(ref)
        key = voff + 1
        val = take(1 + data.index(b"\0", cur) - cur)[:-1].decode("cp1252", errors="replace")
        names[key] = val
        return val

    def audio(lref):
        if lref != F:
            return loaded.get(lref)
        align(4)
        k = voff + 1
        s = struct.unpack("<15I", take(60))
        fname = string(s[0])
        if s[12]:
            if not (s[12] == F):
                raise ValueError("Invalid data for s[12]==F")
            align(4)
            seek = take(4 * s[11])
        else:
            seek = b""
        if s[14]:
            if not (s[14] == F):
                raise ValueError("Invalid data for s[14]==F")
            blob = take(s[13], True)
        else:
            blob = b""
        if fname:
            waves[fname] = (s, seek, blob)
        loaded[k] = fname
        if not fname:
            stats["no_loaded_name"] += 1
        return fname

    def streamed(ref):
        if ref != F:
            return None
        align(4)
        name, prime = struct.unpack("<2I", take(8))
        fname = string(name)
        if prime == F:
            align(4)
            n, p, ln = struct.unpack("<3I", take(12))
            string(n)
            if p:
                take(ln, True)
        return fname

    def file(ref):
        if not ref:
            return None
        if ref != F:
            stats["refs"] += 1
            if ref not in sfiles:
                stats["missingref"] += 1
            return sfiles.get(ref)
        align(4)
        k = voff + 1
        lref, kind, exists = struct.unpack("<IBBxx", take(8))
        if not (kind in (0, 1, 2, 3) and exists in (0, 1)):
            raise ValueError((kind, exists))
        fname = audio(lref) if kind == 1 else streamed(lref)
        stats[kind] += 1
        sfiles[k] = fname
        return fname

    for i, (tag, h, ptr, n, seq) in enumerate(items):
        try:
            if ptr != F:
                raise ValueError("bad table")
            key = string(tag)
            align(4)
            rows = [take(84) for _ in range(n)]
            vals = []
            for row in rows:
                idref, ch, sub, extra, snd = struct.unpack_from("<5I", row, 0)
                if not (h == ch):
                    raise ValueError((hex(ch), hex(h), row[:20]))
                first = string(idref)
                sub = string(sub)
                nextname = string(extra)
                name = file(snd)
                vals.append((name, extra, nextname, row))
                if first and first != key:
                    stats["key-miss"] += 1
            if key:
                if h == alias_key(key):
                    stats["matches"] += 1
                else:
                    stats["no-key-hit"] += 1
            full.append((key, h, vals))
        except Exception as exc:
            raise ValueError(f"Invalid T5 alias record {i}") from exc
    if len(waves) != 918 or len(full) != 1862:
        raise ValueError("Incomplete T5 sound bank")
    return full, waves, names


def xwma(h, dpds, data, codec, bitrate):
    if not (h[8] == 7 and h[11] and len(data) == h[13] and len(data) % h[11] == 0 and len(dpds) == 4 * h[11]):
        raise ValueError(
            "Invalid data for h[8]==7 and h[11] and len(data)==h[13]and len(data)%h[11]==0 and len(d"
        )
    frames, rate, chan = h[2:5]
    block = len(data) // h[11]
    if not (int.from_bytes(dpds[-4:], "little") == frames * chan * 2):
        raise ValueError("Invalid data for int.from_bytes(dpds[-4:],'little')==frames*chan*2")
    bps = bitrate or (16000 if chan == 2 else 8000)
    fmt = struct.pack("<HHIIHHH", codec, chan, rate, bps, block, 16, 0)

    def chunk(tag, body):
        return tag + struct.pack("<I", len(body)) + body

    return chunk(b"RIFF", b"XWMA" + chunk(b"fmt ", fmt) + chunk(b"dpds", dpds) + chunk(b"data", data))


def msadpcm(header, raw):
    """Wrap T5 weapon, projectile and vehicle loops in a Microsoft ADPCM WAVE stream."""
    if len(header) != 15 or header[11] or header[12]:
        raise ValueError("Invalid local ADPCM header or unexpected seek table")
    frames, rate, channels = header[2:5]
    if (
        header[8] != 6
        or channels not in (1, 2)
        or not 32000 <= rate <= 50000
        or not raw
        or len(raw) != header[13]
        or frames <= 0
        or len(raw) * 512 != 262 * channels * frames
    ):
        raise ValueError("Invalid local ADPCM size or channel count")
    width = 262 * channels
    if len(raw) % width or any(c > 6 for i in range(0, len(raw), width) for c in raw[i : i + channels]):
        raise ValueError("Invalid Microsoft ADPCM predictor block")
    # Seven predictor pairs defined by Microsoft ADPCM. Each 262-byte
    # channel contains two seed samples and 510 four-bit differences.
    coefficients = (256, 0, 512, -256, 0, 0, 192, 64, 240, 0, 460, -208, 392, -232)
    fmt = struct.pack(
        "<HHIIHHHHH14h", 2, channels, rate, rate * width // 512, width, 4, 32, 512, 7, *coefficients
    )

    def chunk(tag, b):
        return tag + struct.pack("<I", len(b)) + b

    return chunk(
        b"RIFF",
        b"WAVE" + chunk(b"fmt ", fmt) + chunk(b"fact", struct.pack("<I", frames)) + chunk(b"data", raw),
    )


def streamed_adpcm(recording):
    """Read a T5 streamed effect with a padded, fixed-size ADPCM header."""
    if len(recording) < 56:
        raise ValueError("Truncated T5 stream")
    header = (0, *struct.unpack_from("<14I", recording))
    start = header[5]
    if (
        header[1] != 1
        or (start, header[6], header[7]) != (2096, 67072, 536576)
        or header[14]
        or len(recording) != start + header[13]
        or any(recording[56:start])
    ):
        raise ValueError("Unexpected T5 stream layout")
    payload = recording[start:]
    msadpcm(header, payload)
    return header, b"", payload


class Voices:
    def __init__(self, iw3, bo, locale):
        self.mw = iw3
        self.bo = bo
        self.rr, self.ss, self.ww, self.nn, self.st = load_iw3(locale)
        array, self.waves, self.nametab = visit_t5(self.bo.b)
        self.ids = {h: v for key, h, v in array}
        self.data = {}

    def pcm(self, src, path):
        if src == "mw":
            h, b = self.ww[path]
            if h[5] != 16 or not b or len(b) != h[3]:
                raise ValueError((path, h))
            return frs.pcm(b, h[6]), h[4]
        h, s, w = self.waves[path]
        frames, rate, chan = h[2:5]
        if h[8] == 6 and not s:
            d = msadpcm(h, w)
            container, tolerance = "wav", 0
        elif h[8] == 7 and h[11]:
            block = len(w) // h[11]
            if (chan, rate, block) not in [(1, 44100, 2230), (2, 48000, 4096)]:
                raise ValueError((chan, rate, block))
            d = xwma(h, s, w, 0x161, 6000 if chan == 1 else 16000)
            container, tolerance = "xwma", 2048
        else:
            raise ValueError((path, h[8], h[2:5]))
        r = subprocess.run(
            [
                "ffmpeg.exe",
                "-nostdin",
                "-loglevel",
                "error",
                "-f",
                container,
                "-threads",
                "1",
                "-i",
                "pipe:0",
                "-c:a",
                "pcm_f32le",
                "-f",
                "f32le",
                "pipe:1",
            ],
            input=d,
            capture_output=True,
            check=False,
            timeout=24,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        if r.returncode or r.stderr:
            raise ValueError((path, r.returncode, r.stderr[:126]))
        arr = np.frombuffer(r.stdout, dtype="<f4").reshape(-1, chan).astype(float)
        if not arr.size or abs(len(arr) - frames) > tolerance or not np.isfinite(arr).all() or abs(arr).max() > 2.5:
            raise ValueError((path, len(arr), frames))
        return arr, rate

    def wave(self, src, path, rate=44100):
        key = src, path, rate
        if key not in self.data:
            x, hz = self.pcm(src, path)
            if hz != rate:
                gcd = math.gcd(rate, hz)
                x = signal.resample_poly(x, rate // gcd, hz // gcd, axis=0, window=("kaiser", 9.0))
            self.data[key] = x
        return self.data[key]

    def samples(self, src, name):
        if not name:
            return []
        values = []
        if src == "mw":
            for k, nxt, chain, row in self.rr.get(name, []):
                p = self.ss.get(k)
                if not p:
                    continue
                vol = struct.unpack_from("<ff", row, 24)
                pitch = struct.unpack_from("<ff", row, 32)
                ms = struct.unpack_from("<i", row, 68)[0]
                values.append((p, self.nn.get(nxt), sum(vol) / 2, pitch, ms))
        elif src == "bo":
            for p, z, nxt, row in self.ids.get(alias_key(name), []):
                if p not in self.waves:
                    continue
                if not nxt:
                    nxt = self.nametab.get(z)
                vol = struct.unpack_from("<HH", row, 44)
                pitch = struct.unpack_from("<HH", row, 50)
                ms = struct.unpack_from("<H", row, 38)[0]
                values.append((p, nxt, sum(vol) / 131070, tuple(q / 32767 for q in pitch), ms))
        return values

    def assemble(self, src, name, choice=0, extra=True, rate=44100):
        rows = []
        seen = set()
        pitch = None
        middle = 1.0
        while name and name not in seen and len(seen) < 6:
            seen.add(name)
            subset = self.samples(src, name)
            if not subset:
                break
            p, nxt, gain, speed, ms = subset[choice % len(subset)]
            if p not in [r[0] for r in rows] and gain:
                sample = self.wave(src, p, rate)
                if not pitch:
                    pitch = speed
                    middle = sum(speed) / 2
                tail = sum(speed) / 2
                if abs(tail - middle) > 0.003:
                    sample = signal.resample(sample, round(len(sample) * middle / tail))
                # Channel-dependent tails are separate passes, not multiple shots.
                rows.append((p, max(0, ms), gain, sample))
            if not extra:
                break
            name = nxt
        if not rows:
            raise KeyError((src, name))
        n = max(round(ms * rate / 1000) + len(x) for p, ms, gain, x in rows)
        c = max(x.shape[1] for p, ms, gain, x in rows)
        mix = np.zeros((n, c))
        for p, ms, gain, x in rows:
            at = round(ms * rate / 1000)
            mix[at : at + len(x)] += x * gain
        return mix, pitch, [p for p, ms, gain, x in rows]
