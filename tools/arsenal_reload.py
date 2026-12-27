"""First-person reload sound events, ammunition and magazine seating in IW4.

An animation note names an event. Raw weapons also need a note-to-sound map,
including when both names are identical. These are references to mounted MW2
and IW4x aliases. No samples, weapon files or animation streams are embedded.
"""

# Event frame / duration in frames, first tactical then empty. Treat belt
# insertion as complete at cover closure. The initial box latch leaves the
# belt outside the feed tray. Full reload and rechamber times stay separate.
SEAT = {
    # AA-12 hands start the insertion sound several frames before seating.
    # Both clips first return tag_clip to the latch at frame 50.
    "aa12": (50, 66, 50, 86),
    "ranger": (47, 76, 47, 76),
    "ak47_tac": (57, 83, 57, 106),
    "aug": (71, 101, 71, 120),
    "barrett": (67, 94, 64, 102),
    "beretta": (32, 49, 32, 58),
    "beretta393": (27, 53, 30, 58),
    "cheytac": (47, 68, 81, 116),
    "coltanaconda": (50, 92, 50, 92),
    "fal": (47, 81, 50, 98),
    "famas": (64, 83, 62, 99),
    "glock": (51, 69, 51, 88),
    "kriss": (40, 66, 40, 83),
    "m14ebr": (56, 80, 55, 105),
    "m240_hb": (209, 291, 209, 291),
    "m4": (37, 61, 37, 70),
    "m79": (58, 93, 58, 93),
    "masadahb_open": (32, 56, 32, 74),
    "miniuzi": (56, 75, 56, 101),
    "mp5_grip": (52, 75, 52, 90),
    "p90": (52, 93, 51, 109),
    "rpd": (209, 291, 209, 291),
    "sa80lmg": (66, 113, 66, 113),
    "scar_h": (48, 84, 48, 101),
    "tavor_hb_open": (47, 71, 46, 87),
    "tmp": (32, 63, 32, 88),
    "usp": (27, 39, 27, 46),
    "wa2000_hb_open": (63, 98, 63, 116),
}
INSERT = {"m40a3": 271, "spas12_hb": 338, "benellim4": 174}


def seating_ms(info, empty_clip=""):
    """Match the point at which the magazine seats. IW4 uses one add time."""
    if info.animation in INSERT:
        return INSERT[info.animation]
    frame, count, last, total = SEAT[info.animation]
    last, total = {
        "viewmodel_fal_hb_reload_empty": (49, 93),
        "viewmodel_famas_hb_reload_empty": (62, 101),
        "viewmodel_scar_h_reload_empty_heartbeat": (48, 100),
    }.get(empty_clip, (last, total))
    tactical = frame * info.reload / count
    empty = last * info.empty / total
    # Limit the error on a quick change. The empty bolt-action animation
    # opens the bolt before dropping the old magazine, unlike a top-up.
    if info.animation == "cheytac":
        return round(tactical)
    return round((tactical + empty) / 2)


def ammunition(info):
    """Return initial total (loaded rounds included) and maximum loose reserve."""
    base = info.magazine
    if info.platform in {"rpd", "m240"} or (info.platform == "sa80" and base >= 100):
        return 2 * base, 3 * base
    if info.platform == "ranger":
        return 10 * base, 20 * base
    if info.platform == "m1014":
        return 5 * base, 10 * base
    if info.platform == "aa12":
        return 2 * base, 4 * base
    if info.animation == "m40a3":
        return 4 * base, 9 * base
    if info.platform == "spas12" or (info.platform in {"cheytac", "barrett", "wa2000"} and base < 10):
        return 4 * base, 8 * base
    return 3 * base, 6 * base


STANDARD = "lift clipout clipin chamber"
BELT = "lift chamber open clipout clipin close hit raise drop"
# Animation family -> sound prefix and event suffixes. A slash names a
# different prefix on that particular note (e.g. the shared charging handle).
NOTES = {
    "aa12": ("aa12", STANDARD),
    "ranger": ("ranger", "lift open clipout clipin chamber"),
    "benellim4": ("m4benelli", "start loop end"),
    "ak47_tac": ("ak47", STANDARD),
    "aug": ("styaug", STANDARD),
    "barrett": ("m82", "lift clipout clipin chamber_close"),
    "beretta": ("m9", "clipout clipin chamber"),
    "beretta393": ("m9", "clipout clipin chamber"),
    "cheytac": ("cheytac", "lift bolt_unlock bolt_open clipout clipin bolt_close bolt_lock"),
    "coltanaconda": ("coltanaconda", STANDARD),
    "fal": ("fnfal", STANDARD),
    "famas": ("famas", STANDARD),
    "glock": ("glock", STANDARD),
    "kriss": ("kriss", STANDARD + " first_lift"),
    "m14ebr": ("m14sniper", "clipout m82/clipin ak47/chamber"),
    "m240_hb": ("rpd", BELT),
    "m4": ("m4carbine", "clipout clipin chamber_close first_chamber lift"),
    "m79": ("m79", "lift open clipout clipin chamber first_lift"),
    "masadahb_open": ("masada", STANDARD),
    "miniuzi": ("miniuzi", STANDARD),
    "mp5_grip": ("mp5k", STANDARD + " hit"),
    "p90": ("p90", STANDARD + " hit first_lift first_chamber"),
    "rpd": ("rpd", BELT),
    "sa80lmg": ("sa80", STANDARD + " hit"),
    "scar_h": ("scar", "lift clipout clipin hit chamber m4carbine/chamber_close"),
    "tavor_hb_open": ("tavor", STANDARD),
    "tmp": ("mp9", STANDARD + " miniuzi/lift"),
    "usp": ("usp45", "lift clipout clipin m9/chamber"),
    "wa2000_hb_open": ("m4carbine", "clipout clipin ak47/chamber"),
}

# The mounted reload remaps for unused SP weapons can resolve to an
# alias name but produce no report in MP. Use the actual note from the
# MP hand action on both sides. Firing sounds remain weapon-specific.
def player_notes(info):
    if info.animation in INSERT and info.animation != "benellim4":
        # Separate start, per-round, close and cycling sounds for tube feeds.
        return ""
    family, labels = NOTES[info.animation]
    # The DSR loads at the rear but drives its bolt with a separate action.
    if info.view == "bw_dsr50":
        labels += " cheytac/bolt_unlock cheytac/bolt_open cheytac/bolt_close cheytac/bolt_lock"
    output = []
    for label in labels.split():
        stem, sep, event = label.partition("/")
        if not sep:
            stem, event = family, stem
        name = f"weap_{stem}_{event}_plr"
        output.append(f"{name} {name}")
    return "\n".join(output)
