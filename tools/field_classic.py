"""Local-only reconstruction of mounted IW3 / T5 weapon timelines.

Called by field_local after the standard game and audio inputs have been
validated. The intermediate definitions, sound waves and hand tracks never
go in the checkout. The renderer uses the same authored mesh sockets as
the public asset build.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import field_audio
import field_local as loc

import field_classic_io as archive
from field_classic_mix import Bank, build_gun
from field_classic_pose import Reel


@dataclass(frozen=True)
class Inputs:
    iw3: Path
    t5: Path
    unlinker: Path
    models: Path

    def check(self, output):
        root = Path(__file__).resolve().parents[1]
        loc.checked(self.unlinker.absolute(), archive.UNLINKER)
        for path in (self.iw3, self.t5, self.models):
            if (
                not path.is_dir()
                or path.resolve() != path.absolute()
                or path.resolve().is_relative_to(root)
                or output.absolute().is_relative_to(path.resolve())
            ):
                raise ValueError("Supply the local source and GLB directories separately from the build output")
        for key, (name, _, stamp) in archive.ZONES.items():
            loc.checked((self.t5 if key == "t5multi" else self.iw3).absolute() / name, stamp)


def plan(cards):
    return (
        json.dumps(
            {uid: {k: entry[k] for k in ("main", "silent")} for uid, entry in cards.items()},
            indent=2,
            ensure_ascii=True,
        )
        + "\n"
    ).encode("ascii")


def compile_set(inputs, weapon, cache):
    pairs = []
    for key, source in (("iw3multi", inputs.iw3), ("t5multi", inputs.t5)):
        definitions = archive.definitions(key, source, inputs.unlinker, cache)
        pairs.append(archive.ForeignZone(key, archive.read_zone(key, source), definitions))
    voices = archive.Voices(*pairs, archive.read_zone("iw3locale", inputs.iw3))
    local = loc.Zone(weapon)
    reel = Reel()
    sounds = Bank(voices)
    profiles = {}
    for token, src in (("mw", "iw3multi"), ("bo", "t5multi")):
        for uid in archive.NAMES[src]:
            if uid in profiles:
                raise ValueError(f"Duplicate hand rig {uid}")
            profiles[uid] = build_gun(voices, local, reel, sounds, uid, token, inputs.models)
    for uid, row in profiles.items():
        values = row["main"]
        if not values.get("fireSoundPlayer") or not values.get("reloadAnim"):
            raise ValueError(f"Incomplete local animation or sound list for {uid}")
        for event, notes in row["marks"].items():
            if event not in values:
                raise ValueError(f"Unmapped action {uid}/{event}")
            if any(alias not in sounds.streams or not 0 <= t <= 1 for alias, t in notes):
                raise ValueError(f"Unresolved sound or invalid time for {uid}/{event}")
    return profiles, sounds, reel


def extend(inputs, program, weapon, cache, order, base, *, handling=None, motions=None, fit_hands=False):
    root = cache / "timelines"
    root.mkdir()
    profiles, sounds, reel = compile_set(inputs, weapon, root)
    if fit_hands:
        import field_sleeves

        field_sleeves.classic(reel, profiles, loc.Zone(weapon))
    extras = {}
    if handling is not None:
        import field_cues
        import field_handling
        import field_modern
        import field_native

        game, bank, bo2 = handling
        revised = field_modern.assemble(loc.Zone(weapon), reel, sounds, bank)
        native = field_native.issued(field_cues.Track(bank, sounds), game, bo2)
        if set(revised).intersection(profiles):
            raise ValueError("A local handling profile cannot replace an imported motion")
        expected = field_handling.load(revised)
        if field_handling.plan(revised, native) != field_handling.plan(expected["profiles"], expected["installed"]):
            raise ValueError("Private handling differs from the reviewed local plan")
        extras = {"adjusted.json": revised, "personal.json": native}
        if motions is not None:
            import field_transfer

            extras["transfer.json"] = field_transfer.apply(reel, revised, motions, track=field_cues.Track(bank, sounds))
            if fit_hands:
                import field_shells

                field_shells.update(reel, revised, loc.Zone(weapon))
            field_handling.with_events(expected["profiles"])
            if field_handling.plan(revised, native) != field_handling.plan(expected["profiles"], expected["installed"]):
                raise ValueError("The transferred notetracks do not match the reviewed local weapon set")
    elif motions is not None:
        raise ValueError("An animation transfer requires the receiving weapon set")
    local = root / "validated.ff"
    local.write_bytes(base)
    snd = root / "effects.ff"
    snd.write_bytes(field_audio.fixture(sounds.streams))
    motion = root / "arms.ff"
    motion.write_bytes(reel.fixture())
    sequence = order + ["sound," + k for k in sounds.streams] + ["xanim," + k for k in reel.actions]
    if len(set(sequence)) != len(sequence):
        raise ValueError("Local resources must have unique identifiers")
    data = loc.link(program, root / "combined", sequence, [motion, snd, local])
    names = set(sounds.streams) | set(reel.actions)
    present = {
        k.decode()
        for k in re.findall(rb"(?:bw_cf_[0-9]+|viewmodel_bw_h_[a-z0-9_]+)(?=\x00)", loc.payload(data))
    }
    if not names <= present:
        raise ValueError("Local linker omitted a requested sound or motion")
    return data, profiles, sounds.meta, extras
