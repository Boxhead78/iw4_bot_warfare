"""Specialize the existing server scripts when packaging a classic release.

Only the build output is specialized. Every source anchor is checked, so a
change to a shared function cannot silently reinstate an old selection path.
"""

import re
from pathlib import Path

import arsenal_menu
import arsenal_profiles
import classic_rules as rules


def edit(data, old, new):
    if data.count(old) != 1:
        raise ValueError(f"Expected one anchor {old!r}, found {data.count(old)}")
    return data.replace(old, new)


def section(data, start, end, new):
    a = data.index(start)
    b = data.index(end, a + len(start))
    return data[:a] + new + data[b:]


def body(data, name, code):
    match = re.search(rf"(?m)^{name}\([^\n]*\n\{{\n", data)
    if not match:
        raise ValueError(name)
    return data[:match.end()] + code.strip("\n") + data[data.index("\n}", match.end()):]


def values(data, name, keys):
    return body(data, name, '\treturn strtok( "' + ",".join(map(str, keys)) + '", "," );')


def rewards(data):
    # Derive registrations from the same native definitions used in the lab.
    rows = {key: tail for key, tail in re.findall(
        r'^\tregister\( "(\w+)", "\w+", \d+, (.*? \);)$', data, re.M)}
    selected = [f'\tregister( "{k}", "assault", {n}, {rows[k]}' for k, n in rules.KILLS.items()]
    # The stock helicopter, Pave Low and gunner all need a flight path
    # before IW4 registers them. The full catalog sets this up alongside
    # its extra aircraft. Classic only needs the two missing map routes.
    data = section(data, '\tregister( "uav"', '\tforeach ( offer in level.bw_defs )',
                   "\n".join(selected) + '\n\tmaps\\mp\\bots\\_bw_air::restorePaths();'
                   '\n\tmaps\\mp\\bots\\_bw_sound::setup();\n')
    data = section(data, '\tmode = getdvar( "g_gametype" );', '\tlevel thread connections();', '')
    data = section(data, '\t\tplayer maps\\mp\\bots\\_bw_remote::joined();',
                   '\t\tplayer thread watchTeam( "joined_team" );', '\t\tplayer thread watchKits();\n')
    data = values(data, "defaultList", rules.FREE)
    data = values(data, "starterList", rules.FREE)
    data = body(data, "packageRoll", '\treturn "assault";')
    # A reachable ladder for some strong players. Use the existing kit gate
    # for rank, server restrictions and distinct costs. Keep one roll per bot.
    anchor = 'self.pers["bw_botset"] = self pickRewards( kind, mix.picks );'
    data = edit(data, anchor, anchor + r'''
		if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
		{
			band = self.pers["bots"]["skill"]["band"];
			roll = randomint( 100 );
			ladder = undefined;
			if ( ( band <= 4 && roll < 45 ) || ( band == 5 && roll < 35 ) )
				ladder = strtok( "uav,predator,harrier", "," );
			else if ( ( ( band == 5 && roll < 75 ) || ( band >= 6 && roll < 60 ) ) &&
				getdvarint( "bots_loadout_allow_op" ) )
			{
				last = "chopper";
				if ( self unlocked( "ac130" ) && randomint( 100 ) < 40 ) last = "ac130";
				ladder = strtok( "predator,harrier," + last, "," );
			}
			if ( isdefined( ladder ) && isdefined( self kit( ladder ) ) )
				self.pers["bw_botset"] = ladder;
		}''')
    data = body(data, "promotions", '\treturn;')
    data = section(data, '\tsupport = 0;', '\tstart = starterList( kind );',
                   '\tfor ( i = 0; i < 3; i++ )\n\t\tnames[i] = self getplayerdata( "killstreaks", i );\n'
                   '\tkind = "assault";\n')
    data = section(data, '\tp.heading = "STRIKE PACKAGES";', '\tp.note = "Pick three rewards.',
                   '\tif ( p.page == "packages" )\n\t\tself selectReward( "assault" );\n'
                   '\tp.heading = "KILLSTREAK REWARDS";\n')
    data = data.replace("Apply to this class", "Apply").replace("One selection per point cost",
                                                                 "One reward per kill count")
    data = section(data, '\tif ( state.bonus && self _hasperk( "specialty_rollover" ) )',
                   '\tself notify( "bw_equipped"', '')
    data = body(data, "resetLife", r'''
	if ( !isdefined( self.pers["bw_counter"] ) )
		return;
	state = self.pers["bw_counter"];
	state.direct = 0;
	state.points = 0;
	state.half = false;
	state.tried = undefined;
	state.early = undefined;
''')
    data = body(data, "score", r'''
	if ( ( reason != "direct" && reason != "streak" ) || !isdefined( self.bw_live ) ||
		!isdefined( self.pers["bw_counter"] ) || !enabled() || level.gameEnded ||
		!isReallyAlive( self ) || self.sessionstate != "playing" )
		return;
	state = self.pers["bw_counter"];
	if ( state.life != self.pers["deaths"] )
		return;
	if ( reason == "direct" )
		state.direct++;
	state.points++;
	value = state.points + state.bonus;
	self notify( "bw_point", reason, state.points, state.direct );
	foreach ( id in self.bw_live.ids )
	{
		if ( level.bw_defs[id].cost != value ) continue;
		if ( !isdefined( state.early ) || state.early != id ) self reward( id, value );
		return;
	}
	if ( reason == "direct" && self istestclient() && state.points >= 4 )
		self maps\mp\bots\_bw_bonus::attempt( state, value );
''')
    data = body(data, "reward", r'''
	if ( !available( id ) || level.gameEnded )
		return;
	def = level.bw_defs[id];
	self maps\mp\killstreaks\_killstreaks::tryGiveKillstreak( def.native, value );
	self notify( "bw_reward", id, value );
''')
    # No non-native reward queue or secondary controller is registered.
    data = data.replace('\t\t\tplayer thread watchKey();\n', '').replace('\t\t\tplayer thread display();\n', '')
    return data


def points(data):
    data = values(data, "milestones", rules.TOKENS)
    data = values(data, "catalogue", rules.PAID)
    # Import the old account including old purchases, then inherit() retains
    # only active MW2 purchases. Do not spend or refund any lab-only points.
    legacy = ",".join(k for k in arsenal_menu.PAID if k not in rules.PAID)
    data = edit(data, 'if ( ( !paid( id ) && id != "vest" && id != "sam" ) ||',
                'if ( ( !paid( id ) && !issubstr( ",vest,sam,' + legacy + ',", "," + id + "," ) ) ||')
    data = edit(data, "available = earned( rank ) - book.native.size;",
                "available = max( book.order.size, earned( rank ) - book.native.size );")
    return data.replace("Assault or Support   /   Level ", "Killstreak Rewards   /   Level ")


def package(data):
    # A previous lab selection is well-formed storage, not a corrupted
    # account. Let the player replace retired picks without a file reset.
    data = edit(data, 'if ( !isdefined( level.bw_defs[id] ) )\n\t\t\treturn undefined;',
                'if ( id == "" || id.size > 24 )\n\t\t\treturn undefined;')
    return data



def prepend(data, function, code):
    start = re.search(rf"(?m)^{function}\([^\n]*\n\{{\n", data)
    if not start:
        raise ValueError(function)
    return data[:start.end()] + code.strip('\n') + '\n' + data[start.end():]


def profile_scripts(data):
    # The full set of keys remains decodable in old paint and mastery files.
    # Only the active list may be precached, awarded, offered or rolled.
    roster = [k for k in arsenal_profiles.PROFILES if k in rules.RANKS]
    # Retain the mounted records on a new page without changing existing pages.
    data = edit(data, 'return strtok( "famasauto,mp5compact,vectorfast,',
                'return strtok( "' + ','.join(rules.TIERS) + ',famasauto,mp5compact,vectorfast,')
    data = edit(data, 'return maps\\mp\\bots\\_bw_secondary::append( standardIDs() );',
                'return maps\\mp\\bots\\_bw_secondary::append( activeIDs() );')
    data += '\nactiveIDs()\n{\n\treturn strtok( "' + ','.join(roster + list(rules.TIERS)) + '", "," );\n}\n'
    first, after = data.split('\nprofileLevel( id )')
    ranks, last = after.split('\nunlockLevel( id )')
    data = re.sub(r'(case "(\w+)": return )(\d+);',
                  lambda m: m[1] + str(rules.RANKS[m[2]]) + ';'
                  if m[2] in roster else m[0], ranks)
    data = first + "\nprofileLevel( id )" + data + "\nunlockLevel( id )" + last
    data = prepend(data, 'profileLevel', '\n'.join(
        f'\tif ( id == "{gun}" )\n\t\treturn {rules.RANKS[gun]};' for gun in rules.TIERS))
    data = prepend(data, 'unlockLevel',
                   '\tif ( !allowed( id ) )\n\t\treturn -1;')
    data += r'''
allowed( id )
{
	return isdefined( id ) && tablelookup( "mp/bw_bling.csv", 0, "play_" + id, 1 ) == "1";
}

mounted( id )
{
	return ''' + " || ".join(f'id == "{key}"' for key in rules.TIERS) + r''';
}

milestoneBase( id )
{
''' + "\n".join(f'\tif ( id == "{k}" )\n\t\treturn "{v}";' for k, v in rules.TIERS.items()) + r'''
	return base( id );
}
'''
    data = prepend(data, 'supports', '\n'.join(
        f'\tif ( id == "{gun}" )\n\t\treturn item == "none" || ' +
        ' || '.join(f'item == "{x}"' for x in options.split()) + ';'
        for gun, options in rules.MOUNTS.items()))
    data = edit(data, '|| base( id ) == id )\n\t\treturn true;',
                '|| ( base( id ) == id && !mounted( id ) ) )\n\t\treturn true;')
    data = prepend(data, "weapon", '\tif ( mounted( id ) )\n\t\treturn normal;')
    data = edit(data, '\t\tparent = base( id );\n\t\t// The expanded package',
                '\t\tparent = base( id );\n\t\tif ( mounted( id ) )\n\t\t\tcontinue;\n'
                '\t\t// The expanded package')
    data = edit(data, '\t\t\t\tparent = base( id );\n\t\t\t\trequired = unlockLevel( id );',
                '\t\t\t\tif ( mounted( id ) )\n\t\t\t\t\tcontinue;\n'
                '\t\t\t\tparent = base( id );\n\t\t\t\trequired = unlockLevel( id );')
    data = edit(data, 'if ( maps\\mp\\bots\\_bw_secondary::record( id ) == id &&',
                'if ( !mounted( id ) && maps\\mp\\bots\\_bw_secondary::record( id ) == id &&')
    data = edit(data, '\tspecial = undefined;\n\tif ( isdefined( raw )', r'''
	special = undefined;
	if ( isdefined( raw ) && isstring( raw ) && raw != "" )
	{
		pieces = strtok( raw, "_" );
		if ( pieces.size >= 2 && mounted( pieces[0] ) )
			special = pieces[0];
	}
	if ( isdefined( raw )'''.lstrip('\n'))
    return data


def challenge_preview(data):
    # The class editor already receives kills, parts and four attachment
    # counts. The Barracks also needs headshots beyond the last camo,
    # Rapid Fire, Veteran and Master. The largest value remains below
    # 2**24 so IW4 UI expressions can safely work with these integers.
    # Send at most eight dvars per command as in the original snapshot.
    def fields(key, row):
        return (f'"bwj_" + {key}, {row}.heads * 32 + {row}.rapid, '
                f'"bwz_" + {key}, {row}.veteran * 1024 + {row}.master')

    def publish(keys):
        pairs = ',\n\t\t\t'.join(fields(k, f'book.rows[{k}]') for k in keys)
        return '\n\t\tself setclientdvars( ' + pairs + ' );'

    for keys, last in ((('a', 'b', 'c', 'd'), 'd'), (('id',), 'id')):
        anchor = f'"bwq_" + {last}, book.rows[{last}].tasks );'
        data = edit(data, anchor, anchor + publish(keys))
    data = edit(data, 'self setclientdvar( "bwd_prestige", book.prestige );',
                'self setclientdvars( "bwd_prestige", book.prestige, "bwj_prestige", book.prestige );')
    return edit(data, '"bwq_" + id, row.tasks, "bwd_prestige", book.prestige );',
                '"bwq_" + id, row.tasks,\n\t\t' + fields('id', 'row') +
                ', "bwd_prestige", book.prestige );')


def challenges(data):
    # No weapon uses both the GP-25 and a foregrip. Use the same *local*
    # bit, never change the width of existing packed player records.
    data = edit(data, '\nparts()\n{', '\nparts( id )\n{')
    data = prepend(data, "parts", '\tif ( id == "ak47classic" )\n'
                   '\t\treturn strtok( "gl,reflex,silencer,acog,fmj,xmags", "," );')
    data = data.replace("option in parts()", "option in parts( id )")
    data = prepend(data, "mastery", '\tid = award.id;')
    data = edit(data, 'case "grip": return 256;', 'case "gl":\n\t\tcase "grip": return 256;')
    data = prepend(data, "page", r'''	if ( maps\mp\bots\_bw_profiles::mounted( id ) )
		return 8;''')
    data = section(data, '\tpages = 7;', '\tfor ( i = 0; i < pages;', '\tpages = 9;\n')
    active = [k for k in arsenal_profiles.PROFILES if k in rules.RANKS]
    data = edit(data, 'keys = ledgerIDs();',
                'keys = strtok( "' + ','.join(active + list(rules.TIERS) + list(rules.SIDES)) + '", "," );')
    data = edit(data, 'foreach ( id in ledgerIDs() )', 'hadProgress = book.pages[0].rows.size > 0;\n\tforeach ( id in ledgerIDs() )')
    data = edit(data, 'row = self seed( id, legacy, paint );',
                'row = self seed( id, legacy && ( sheet.index != 8 || hadProgress ), paint );')
    data = edit(data, 'award.base = maps\\mp\\bots\\_bw_profiles::base( id );',
                'award.base = maps\\mp\\bots\\_bw_profiles::milestoneBase( id );')
    data = edit(data, 'if ( id == parent || self istestclient() )', r'''if ( self istestclient() && maps\mp\bots\_bw_profiles::mounted( id ) )
		return maps\mp\bots\_bw_profiles::supports( id, part );
	if ( ( id == parent && !maps\mp\bots\_bw_profiles::mounted( id ) ) || self istestclient() )''')
    data = edit(data, 'if ( legacy )', r'''if ( legacy && maps\mp\bots\_bw_profiles::mounted( id ) )
	{
		if ( id == "ak47classic" || id == "ak74u" )
		{
			foreach ( option in parts( id ) )
			{
				if ( id == "ak74u" && option != "acog" && option != "xmags" )
					continue;
				if ( self isitemunlocked( parent + " " + option ) )
					grant( row, id, option );
			}
		}
	}
	else if ( legacy )''')
    return challenge_preview(data)


def arsenal(data):
    def group(match):
        kept = [k for k in match[2].split(',') if k in rules.RANKS]
        return match[1] + ','.join(kept) + match[3]

    data = re.sub(r'(case "(?:mw1|bo1|bo2|mw3)": return strtok\( ")([\w,]+)(", "," \);)', group, data)
    data = data.replace('Strike Packages', 'Killstreak Rewards').replace('Strike packages', 'Killstreak Rewards')
    data = data.replace('Pointstreaks', 'Killstreaks').replace('Select rewards for this class', 'Select three rewards')
    data = prepend(data, 'canEquip', r'''	if ( !maps\mp\bots\_bw_profiles::allowed( gun ) )
		return false;''')
    # Native classes (as opposed to the overlay) can still contain the
    # installed M40A3. Select an unlocked sniper without touching the save.
    data = edit(data, 'return self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" );',
                '''gun = self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" );
	if ( gun == "m40a3" )
		return "cheytac";
	return gun;''')
    return data



def paint(data):
    data = edit(data, 'keys = maps\\mp\\bots\\_bw_profiles::standardIDs();',
                'keys = maps\\mp\\bots\\_bw_profiles::activeIDs();')
    return edit(data, 'foreach ( id in maps\\mp\\bots\\_bw_profiles::ids() )',
                'foreach ( id in maps\\mp\\bots\\_bw_profiles::standardIDs() )')


def bot(data):
    data = data.replace(',m40a3', '')
    data = edit(data, '\t\tcase "m40a3":\n', '')
    permitted = ["uav", "airdrop", "predator_missile", *arsenal_menu.STOCK.values()]
    return prepend(data, 'bot_loadout_allows_killstreak',
                   '\tif ( !issubstr( ",' + ",".join(permitted) + ',", "," + streak + "," ) )\n'
                   '\t\treturn false;')


def loadout(data):
    # Copycat and mode-provided loadouts skip native class validation.
    # Only validation can opt a spawn into the player's custom camo.
    data = prepend(data, "giveLoadout", "\tisCustomClass = false;")
    # A mounted gun keeps its real native name, so verify the overlay at
    # the original attachment guard instead of checking another gun's stat.
    for suffix in ("", "2"):
        part = "loadoutPrimaryAttachment" + suffix
        old = 'self isItemUnlocked( loadoutPrimary + " " + ' + part + ' )'
        data = edit(data, old, 'self classicAttachment( loadoutPrimary, ' + part + ' )')
    marker = 'self.loadoutPrimaryCamo = int(tableLookup( "mp/camoTable.csv", 1, loadoutPrimaryCamo, 0 ));'
    data = edit(data, marker, marker + r'''
	if ( isCustomClass && isdefined( self.class_num ) && maps\mp\bots\_bw_profiles::mounted( loadoutPrimary ) )
	{
		pick = self scripts\mp\bw_arsenal::selection( self.class_num, 0 );
		self.loadoutPrimaryCamo = self maps\mp\bots\_bw_paint::equipped( self.class_num, loadoutPrimary, pick );
	}''')
    return data + r'''
classicAttachment( gun, part )
{
	if ( !maps\mp\bots\_bw_profiles::mounted( gun ) )
		return self isItemUnlocked( gun + " " + part );
	return part == "none" || self maps\mp\bots\_bw_challenges::eligible( gun, part );
}
'''


def feed(data):
    # Keep the native obituary for mounted guns. The ledger hooks into the
    # hit before any substitution. Remove every inactive precache as well.
    from classic_weapons import LIVE
    return '\n'.join(line for line in data.splitlines() if
                     not re.search(r'bwfeed_|bw_actionIcons\[', line) and
                     (not (m := re.search(r'level\.bw_feed\["(\w+)"\]', line)) or m[1] in LIVE)) + '\n'


def apply(data, paths):
    for name, fn in paths.items():
        text = data[name].decode("latin1").replace("\r\n", "\n")
        data[name] = fn(text).encode("latin1")


def core(data):
    apply(data, {"maps/mp/gametypes/_class.gsc": loadout, "scripts/mp/bw_feed.gsc": feed})
    path = "maps/mp/gametypes/_weapons.gsc"
    condition = b'if( weapon_name == "" )'
    if data[path].count(condition) != 2:
        raise ValueError("Unexpected weapon enumerator")
    data[path] = data[path].replace(condition, b'if( weapon_name == "" || weapon_name == "m40a3" )')


def scripts(data):
    # The pinned full release predates the roster logic. Install these
    # sources before filtering the bot's weapons for the Classic catalog.
    root = Path(__file__).resolve().parents[1]
    for name in ("_bot", "_bot_internal", "_bot_script", "_bot_utility", "_bw_match",
                 "_bw_balance", "_bw_form", "_bw_turnover", "_bw_bonus", "_bw_roster", "_bw_air"):
        key = f"maps/mp/bots/{name}.gsc"
        data[key] = (root / key).read_bytes()
    music = "scripts/mp/bw_spawn_music.gsc"
    data[music] = (root / music).read_bytes()
    apply(data, {
        "scripts/mp/bw_arsenal.gsc": arsenal,
        "scripts/mp/bw_strikes.gsc": rewards,
        "maps/mp/bots/_bw_package.gsc": package,
        "maps/mp/bots/_bw_unlocks.gsc": points,
        "maps/mp/bots/_bw_profiles.gsc": profile_scripts,
        "maps/mp/bots/_bw_paint.gsc": paint,
        "maps/mp/bots/_bw_challenges.gsc": challenges,
        "maps/mp/bots/_bot_script.gsc": bot,
    })
