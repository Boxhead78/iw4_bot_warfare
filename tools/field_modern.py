"""Link locally tailored handling for IW5 and T6 platforms into the field package."""

import arsenal_profiles
import field_carry as carry
import field_cues as cues


def build_gun(zone, reel, track, read, uid):
    base = carry.setup(uid)
    interval, timing = carry.plan(zone, uid, base, read)
    wiring = cues.voice_table(uid, base["weaponClass"])
    options = list(arsenal_profiles.variants(arsenal_profiles.PROFILES[uid], extended=True))
    main, silent = track.shots(uid, base["weaponClass"], any("silencer" in pair for pair in options))
    clips, marks, tags = {}, {}, {}
    main["reloadAddTime"] = interval / 1000
    sidearm = cues.family(uid, base["weaponClass"]) in ("pistol", "colt", "cylinder")
    trigger, trigger_world = cues.DRY["pistol" if sidearm else base["weaponClass"]]
    main.update(meleeSwipeSoundPlayer=track.swipe(True), meleeSwipeSound=track.swipe(False))
    if "fireSoundPlayerAkimbo" in base:
        main["fireSoundPlayerAkimbo"] = main["fireSoundPlayer"]
        if silent:
            silent["fireSoundPlayerAkimbo"] = silent["fireSoundPlayer"]
    main.update(
        emptyFireSoundPlayer=track.effect(trigger, "dry"),
        emptyFireSound=track.effect(trigger_world, "dry", False),
        raiseSoundPlayer=track.effect(780 if sidearm else 781, "lift"),
        raiseSound=track.effect(780 if sidearm else 781, "lift", False),
        putawaySoundPlayer=track.effect(783 if sidearm else 784, "cloth"),
        putawaySound=track.effect(783 if sidearm else 784, "cloth", False),
    )
    for attachments in options:
        fields = carry.setup(uid, attachments)
        for field, asset in fields.items():
            if not field.endswith("Anim") or not asset or field in carry.KEEP or asset in clips:
                continue
            c = read(asset)
            change = timing.get(field)
            if change and carry.contact(zone, uid, c) != change[0]:
                raise ValueError(f"{uid} attachment changes magazine position")
            events = []
            for part, position in cues.events(zone, uid, field, c, change):
                alias = track.effect(
                    wiring[part], "cloth" if part == "lift" and uid not in carry.BELTS else "note"
                )
                events.append((alias, position))
                tags[alias] = None
            if events:
                marks[asset] = events
            clip = carry.fit(zone, reel, uid, field, c, change, events)
            name = f"viewmodel_bw_h_{uid}_{len(clips):02d}"
            clips[asset] = reel.store(name, clip)
    tape = ["melee_knife_stab melee_knife_stab", *(k + " " + k for k in tags)]
    if len(tape) > 16:
        raise ValueError(f"{uid} exceeds the IW4 mechanical cue limit")
    main["notetrackSoundMap"] = "\n".join(tape)
    for action in ("reload", "reloadEmpty", "reloadStart", "reloadEnd", "rechamber"):
        key = base.get(action + "Anim")
        if not key:
            continue
        if key not in marks:
            raise ValueError(f"Uncovered mechanism {uid}/{action}")
        stem = action + "Sound"
        # Separate nearby one-shots from motion-driven first-person notes.
        if stem + "Player" in base:
            main[stem + "Player"] = ""
        if (
            action == "reloadEmpty"
            and key == base["reloadAnim"]
            and base["reloadTime"] == base["reloadEmptyTime"]
        ):
            main[stem] = main["reloadSound"]
        else:
            main[stem] = track.mix.world(uid, action, marks[key], round(float(base[action + "Time"]) * 1000))
    return {"main": main, "silent": silent, "clips": clips, "marks": marks, "timing": timing}


def assemble(zone, reel, bank, sounds):
    read = carry.performances(zone)
    track = cues.Track(sounds, bank)
    return {uid: build_gun(zone, reel, track, read, uid) for uid in carry.FORM}
