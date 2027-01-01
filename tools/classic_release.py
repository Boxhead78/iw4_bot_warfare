"""Produce a private classic pair from the installed full laboratory build.

The input includes local game files. Neither the input nor the output belongs
in source control. This command never modifies an installation or a profile.
"""

import argparse
import hashlib
from pathlib import Path
import re
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import arsenal_menu as menu
import arsenal_profiles
import classic_barracks
import classic_menu
import classic_rules as rules
import classic_scripts
import classic_weapons
import iw4x_inventory
import match_menu
import weapon_awards

MOD = Path("mods/mp_bots")
ARMORY = MOD / "bw_arsenal.iwd"
SCRIPTS = MOD / "z_svr_bots.iwd"
MODULE = Path(iw4x_inventory.MODULE)
BASE = "a05d006f97ddfc6b9eb0ed49705735cdff7b333883dc84b20211c3f98fadd43a"
SCRIPT_HASH = {
    "client": "aff82bc8ec854489bef0113ad7601d6a05063694cbec1b6e3203e5b4b584d9f4",
    "server": "621325e0380b3f69ce8260b0bbe427b61a380625ad4672fa28598c1314ad1353",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    with ZipFile(path) as source:
        entries = {item: source.read(item) for item in source.namelist()}
        if len(entries) != len(source.infolist()):
            raise ValueError(f"Duplicate entries in {path}")
        return entries


def write(path, files):
    path.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(path, "x") as archive:
        for name, blob in files.items():
            entry = ZipInfo(name, (2026, 12, 30, 0, 0, 0))
            archive.writestr(entry, blob, compress_type=ZIP_DEFLATED, compresslevel=6)


def ensure(condition, reason):
    if not condition:
        raise ValueError(reason)


def check_class_picker(front):
    """Audit the shared entry points and actual selectable rows, including stock guns."""
    for entry in ("bw_class_editor", "bw_editor"):
        page = front.split(f'name "{entry}"', 1)[-1].split("menuDef", 1)[0]
        ensure(front.count(f'name "{entry}"') == 1 and 'isitemunlocked("cac")' in page
               and 'open "cac_popup";' in page, "Missing class picker for " + entry)
    guns = ["riotshield"]  # direct action on the primary category page
    for family in (*menu.CATEGORIES, "rocket_secondary"):
        key = f'name "popup_cac_{family}"'
        ensure(front.count(key) == 1, "Missing or duplicate weapon category " + family)
        page = front.split(key, 1)[1].split("menuDef", 1)[0]
        kind = family.rsplit("_", 1)[1].upper()
        rows = re.findall(rf'(?m)^(?:BW_HIT_)?CAC_{kind}_WEAPON(?:_W_GOLD)?\((\d+),"(\w+)"\)'
                          r'|name "bw_pick_(\w+)"', page)
        ensure(rows, "Empty weapon category " + family)
        for i, (index, regular, added) in enumerate(rows):
            ensure(not regular or i == int(index), "Out of order weapon " + regular)
            guns.append(regular or added)
    ensure(sorted(guns) == sorted(rules.RANKS), "Missing, duplicate or unlisted weapon in class picker")


def check_room(arms, scripts):
    """Keep the live ballot, party list and Barracks overrides in the same version."""
    room = arms[match_menu.PATH].decode("latin1")
    barracks = arms[classic_menu.ROOM_BARRACKS].decode("latin1")
    card = arms[classic_menu.ROOM_PLAYER].decode("ascii")
    ensure(re.findall(r'name "bwl_person_(\d+)"', room) == list(map(str, range(18))) and
           room.count('open "bw_player";') == 18, "Incomplete lobby roster")
    for action in ("bw_class_editor", "popup_callsign", "bw_barracks", "popup_summary", "popup_leavegame"):
        ensure(f'open "{action}";' in room, f"Missing lobby action {action}")
    ensure("execKeyInt 167" in room and
           re.findall(r'cmd bwballot (\d+)', room) == ["0", "1", "2"], "Lobby voting and summary")
    for action in ("menu_challenges", "menu_records", "popup_customtitle", "popup_customclan"):
        ensure(f'open "{action}";' in barracks, f"Missing Barracks action {action}")
    for action in ("stats_reset", "stats_unlock", "prestige_reset1"):
        ensure(action not in barracks and action.encode() in arms[classic_menu.BARRACKS],
               f"Lobby-only restriction for {action}")
    ensure(all(item in barracks for item in ('bwl_prestige_hint', 'xpbar_xpfill', '"maxrank"', '"maxprestige"'))
           and not re.search(r'prestige_reset|setplayerdata\s*\(?\s*"?prestige', barracks, re.I),
           "Match Prestige must be read only")
    for page in (room, card):
        ensure(all(item in page for item in ('bwl_cself', 'getplayercardinfo(1,1,0)', 'getplayercardinfo(2,1,0)')),
               "Local player card is stale")
    ensure(all("bwl_c" + token in card for token in ("name", "score", "kills", "deaths", "assists", "progress"))
           and "setplayerdata" not in card.lower(), "Player card")
    game = scripts["maps/mp/bots/_bw_match.gsc"]
    roster = scripts["maps/mp/bots/_bw_roster.gsc"]
    ensure(b"_bw_roster::plan( room )" in game and b"bwl_people" in game and
           b"bwl_lineup" in roster and b"_bw_roster::pendingSeats()" in scripts["maps/mp/bots/_bot.gsc"],
           "Match roster scripts missing")


def check(arms, scripts):
    # This is a package consistency check, not an in-game or visual test.
    # IW4 compiles the entire loadout on map start, including paths that
    # bypass class validation. A menu-only run never exercises this script.
    loadout = arms["maps/mp/gametypes/_class.gsc"].decode("latin1")
    ensure(re.search(r"(?m)^giveLoadout\([^\n]*\n\{\s*isCustomClass = false;", loadout)
           and "isCustomClass && isdefined( self.class_num )" in loadout
           and "bw_arsenal::selection( self.class_num, 0 )" in loadout
           and "_bw_paint::equipped( self.class_num, loadoutPrimary, pick )" in loadout,
           "Unsafe custom camo lookup on map start")
    ensure(len(rules.RANKS) == 84 and len(set(rules.RANKS.values())) == 72, "Weapon schedule")
    ensure(len(rules.KILLS) == 15 and len(rules.PAID) == len(rules.TOKENS) == 12, "Reward schedule")
    for gun, rank in rules.RANKS.items():
        ensure(rules.RANKS[menu.parent(gun)] <= rank <= 100, f"Locked platform for {gun}")
    front = arms[menu.FRONT].decode("ascii")
    check_class_picker(front)
    check_room(arms, scripts)
    offers = set(re.findall(r'name "bw_offer_([a-z0-9]+)"', front))
    ensure(offers == rules.KILLS.keys(), f"Menu rewards {offers ^ rules.KILLS.keys()}")
    ensure(front.count('name "bw_loadouts"') == 1, "Missing global selection")
    ensure('name "bw_support"' not in front and 'name "bw_specialist"' not in front, "Extra package")
    expected = (set(arsenal_profiles.PROFILES) & rules.RANKS.keys()) | rules.TIERS.keys() | set(rules.SIDES)
    picks = set(re.findall(r'name "bw_pick_([a-z0-9]+)"', front))
    ensure(picks == expected, f"Incorrect menu options {picks ^ expected}")
    pages = arms[classic_barracks.PAGE].decode("ascii")
    ledger = classic_weapons.rows(arms, classic_barracks.TABLE)
    ensure(sorted(row[0] for row in ledger) == sorted(expected), "Challenge coverage")
    ensure(all(len(row) == 22 and row[1] == rules.TIERS.get(row[0], menu.parent(row[0]))
               for row in ledger), "Challenge tier sources")
    ensure(pages.count(f'#define MENU_NAME "{classic_barracks.DETAIL}"') == 1 and
           pages.count('menuDef { name MENU_NAME') == 1, "Missing challenge details")
    for gun in expected:
        ensure(pages.count(f'name "weaponChallenge_{gun}"') == 1, "Challenge selector for " + gun)
    ensure(b'popup_cac_shield_primary' not in arms[classic_menu.PRIMARY] and
           b'open "bw_reset_p";' in arms[classic_menu.PRIMARY], "Missing direct Riot Shield action")
    ensure(b'visitWebsite' not in arms[classic_menu.HOME] and
           all(b'ITEM_NEWSTICKER_VIS(' not in arms[name] for name in classic_menu.SOURCES), "Main menu")
    ensure('bwShortSoundAt' in front and 'localvarint("bwShortRow")' in front, "Unguarded focus cue")
    strikes = scripts["scripts/mp/bw_strikes.gsc"]
    routes = b"maps\\mp\\bots\\_bw_air::restorePaths();"
    ensure(strikes.count(routes) == 1 and strikes.index(routes) < strikes.index(b"foreach ( offer in level.bw_defs )")
           and b"_bw_air::setup(" not in strikes, "Missing Classic helicopter flight paths")
    progress = scripts["maps/mp/bots/_bw_challenges.gsc"]
    ensure(all(key in progress for key in (b'"bwj_prestige"', b'"bwj_" + id', b'"bwz_" + id')),
           "Challenge counters")
    ranks = classic_weapons.rows(arms, "mp/unlocktable.csv")
    tokens = {r[0]: int(r[2]) + 1 for r in ranks if re.fullmatch("token_[0-9]+", r[0])}
    ensure(all(tokens[f"token_{i}"] == level for i, level in enumerate(rules.TOKENS, 1)), "Point ranks")
    for row in ranks:
        if row[1] == "weapon":
            ensure(int(row[2]) + 1 == rules.RANKS.get(row[0], 101), "Native rank " + row[0])
    names = {path.rsplit("/", 1)[-1] for path in arms if path.startswith("weapons/mp/")}
    profiles = {name.split("_bw")[1].split("_")[0] for name in names if "_bw" in name}
    ensure(profiles == (expected - rules.TIERS.keys()) | {"knife2"}, "Wrong weapon variants")
    ensure("m40a3_mp" not in names and not any(k.startswith("bwfeed_") for k in names), "Retired definitions")
    cards = {r[0] for r in classic_weapons.rows(arms, "mp/bw_awards.csv")}
    for gun in rules.TIERS:
        for suffix in ("m1", "m8", "e1", "e8", "mastery"):
            ensure("bwgun_" + gun + "_" + suffix in cards, gun + " " + suffix)
        for part in rules.MOUNTS[gun].split():
            ensure(f"{gun}_{part}_mp" in names, gun + " " + part)
    for entry in classic_weapons.rows(arms, "mp/bw_bling.csv"):
        key = entry[0].split("_")
        if len(key) == 3 and key[0] in rules.TIERS:
            ensure("_".join([key[0], *sorted(key[1:]), "mp"]) in names, entry[0])
    strikes = scripts["scripts/mp/bw_strikes.gsc"].decode()
    prices = {k: int(v) for k, v in re.findall(r'register\( "(\w+)", "assault", (\d+)', strikes)}
    ensure(prices == rules.KILLS, "Server rewards")
    ensure("m40a3" not in scripts["maps/mp/bots/_bot_script.gsc"].decode(), "Bot roster")
    stock = scripts["maps/mp/bots/_bw_profiles.gsc"].decode().split("\nactiveIDs()\n")[1]
    pool = set(re.search(r'strtok\( "(.*?)",', stock)[1].split(","))
    ensure(pool == expected - set(rules.SIDES), "Bot profile pool")
    side = {r[0][5:] for r in classic_weapons.rows(arms, "mp/bw_bling.csv")
            if r[0].startswith("side_") and r[5] == "1"}
    ensure(side == set(rules.SIDES) | {"knife2"}, "Secondary selection")
    return len(names)


def build_sprints(roots, destination, arms, oat):
    """Rebuild the paired private fastfile without adding source assets to either IWD."""
    import classic_sprint
    import field_local
    import paired_release

    relative = MOD / "mod.ff"
    output = destination / relative
    field_local.checked(roots["server"] / relative, paired_release.ASSETS["mod.ff"])
    game = roots["client"]
    with tempfile.TemporaryDirectory(dir=destination, prefix="sprint-") as scratch:
        path, changed = classic_sprint.build(game / relative, arms, game / field_local.SOURCES[2][0],
                                             oat.resolve(strict=True), Path(scratch) / "link")
        with output.open("xb") as target:
            target.write(path.read_bytes())
        ensure(digest(path) == digest(output), "Sprint output mismatch")
        print(f"Joined sprint tracks for {len(changed)} profiles, {sum(changed.values())} variants")


def build(roots, destination, oat=None, black_ops=None):
    if black_ops is not None and oat is None:
        raise ValueError("The local map effects require --oat")
    for role, root in roots.items():
        ensure(digest(root / ARMORY) == BASE and digest(root / SCRIPTS) == SCRIPT_HASH[role] and
               digest(root / MODULE) == iw4x_inventory.RELEASE, "Unexpected input for " + role)
    arms = read(roots["client"] / ARMORY)
    classic_weapons.assemble(arms)
    classic_scripts.core(arms)
    arms.update(classic_menu.files(roots["client"], arms[weapon_awards.TABLE]))
    if black_ops is not None:
        import classic_map_effects
        classic_map_effects.build(roots["client"], black_ops, oat, destination / MOD, arms)
    for role, root in roots.items():
        scripts = read(root / SCRIPTS)
        classic_scripts.scripts(scripts)
        definitions = check(arms, scripts)
        write(destination / role / SCRIPTS, scripts)
        print(f"{role}: {len(rules.RANKS)} weapons, {definitions} definitions, {len(rules.KILLS)} rewards")
    write(destination / ARMORY, arms)
    if oat is not None:
        build_sprints(roots, destination, arms, oat)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("client", "server", "destination"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--oat", type=Path, help="Local OAT folder for private Classic fastfiles")
    parser.add_argument("--black-ops", type=Path, help="Local BO1 folder for the paired map effects")
    args = parser.parse_args()
    build({"client": args.client, "server": args.server}, args.destination, args.oat, args.black_ops)
