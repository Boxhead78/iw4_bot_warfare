// Optional IW4x configurations. The vanilla class validates and issues the
// underlying platform first. Keep its playerdata and native unlock checks.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	if ( getdvar( "bw_weapon_profiles" ) == "" )
		setdvar( "bw_weapon_profiles", 1 );
	if ( getdvar( "bots_weapon_profile_chance" ) == "" )
		setdvar( "bots_weapon_profile_chance", 32 );
	if ( getdvarint( "bw_weapon_profiles" ) )
		replacefunc( maps\mp\gametypes\_teams::setPlayerModels, ::rosterAndWeapons );
}

// Keep the stock team and environment calls together in the loading frame.
// The hands must resolve before weapon and finish models fill the cache.
// Waiting until the next frame loses the engine's precache window.
rosterAndWeapons()
{
	foreach ( side in strtok( "allies,axis", "," ) )
		maps\mp\gametypes\_teams::setTeamModels( side, game[side] );
	maps\mp\gametypes\_teams::setGhillieModels( getmapcustom( "environment" ) );
	if ( !isdefined( level.bw_weaponCacheReady ) )
	{
		reserveControllers();
		preload();
		maps\mp\bots\_bw_airburst::setup();
		maps\mp\bots\_bw_hand::setup();
		level.bw_weaponCacheReady = true;
	}
}

// Reserve the native action-slot items before the large attachment list.
// A late controller can appear in inventory while switching to it fails
// on a connected client. Keep the table as the authority for stock rewards.
reserveControllers()
{
	for ( row = 1; row < 128; row++ )
	{
		name = tablelookup( "mp/killstreakTable.csv", 0, row, 12 );
		if ( !isdefined( name ) || name == "" )
			break;
		precacheitem( name );
	}
	precacheitem( "heli_remote_mp" );
	precacheitem( "cobra_player_minigun_mp" );
	precacheitem( "ac130_105mm_mp" );
	precacheitem( "ac130_40mm_mp" );
	precacheitem( "ac130_25mm_mp" );
}

// Remote IW4x clients need the weapon registered in the initial game state.
// Late first use can stall a client even though the server issues the kit.
// Use the same lexical order and optic exclusions as the shared IWD.
preload()
{
	for ( i = 1; i <= 8; i++ )
	{
		if ( maps\mp\bots\_bw_paint::target( i ) > 0 )
			precachestring( tablelookupistring( "mp/camoTable.csv", 0, "" + i, 2 ) );
	}
	foreach ( id in ids() )
	{
		parent = base( id );
		// The expanded package draws these in the existing UI splash slot.
		// Leave room for objectives and optics in the server shader table.
		if ( !isdefined( promotionRow( id ) ) )
			precacheshader( promotionBadge( id ) );
		precacheitem( weapon( id, parent + "_mp" ) );
		if ( id == "ashield" )
			precachemodel( "weapon_bw_ashield" );
		parts = strtok( "acog,eotech,fmj,grip,heartbeat,reflex,rof,silencer,thermal,xmags", "," );
		for ( i = 0; i < parts.size; i++ )
		{
			if ( !supports( id, parts[i] ) )
				continue;
			precacheitem( weapon( id, parent + "_" + parts[i] + "_mp" ) );
			for ( j = i + 1; j < parts.size; j++ )
			{
				if ( !supports( id, parts[j] ) || ( optic( parts[i] ) && optic( parts[j] ) ) ||
					!registered( id, parts[i], parts[j] ) )
					continue;
				precacheitem( weapon( id, parent + "_" + parts[i] + "_" + parts[j] + "_mp" ) );
			}
		}
	}
}

promotionRow( id )
{
	// A second design shares its base unlock. Use the same row for the
	// fallback path even when a challenge displays an alternate design.
	row = "bw_view_" + maps\mp\bots\_bw_secondary::record( id );
	if ( tablelookup( "mp/splashtable.csv", 0, row, 11 ) == "bw_weaponlevel" )
		return row;
	return undefined;
}

weaponPromotion( id, required )
{
	row = promotionRow( id );
	if ( !isdefined( row ) )
	{
		self thread scripts\mp\bw_arsenal::notice( "Weapon unlocked", scripts\mp\bw_arsenal::gunName( id ) + "   /   Level " + required, promotionBadge( id ), true );
		return;
	}
	self presentCard( row, required );
}

paintPromotion( id, slot )
{
	row = "bw_skin_" + id + "_" + slot;
	if ( tablelookup( "mp/splashtable.csv", 0, row, 11 ) == "bw_weaponlevel" )
	{
		self presentCard( row, slot );
		return;
	}
	title = tablelookupistring( "mp/camoTable.csv", 0, "" + slot, 2 );
	self thread scripts\mp\bw_arsenal::notice( scripts\mp\bw_arsenal::gunName( id ), title, promotionBadge( id ), true );
}

presentCard( row, required )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	// IW4 prepends every new challenge when another challenge is showing,
	// and counts queued challenges as post-match awards. Deliver these in
	// rank order, only into a free native slot. The rank-up retains priority.
	if ( level.gameEnded || self istestclient() )
		return;
	card = spawnstruct();
	card.type = "challenge";
	card.name = row;
	card.optionalNumber = required;
	card.slot = 0;
	if ( isdefined( self.bw_weaponMail ) )
	{
		self.bw_weaponMail[self.bw_weaponMail.size] = card;
		return;
	}
	self.bw_weaponMail = [];
	self.bw_weaponMail[0] = card;
	wait .4;
	for ( i = 0; i < self.bw_weaponMail.size && !level.gameEnded; i++ )
	{
		card = self.bw_weaponMail[i];
		while ( !level.gameEnded )
		{
			if ( !self canReadPromotion() || isdefined( self.doingSplash[0] ) )
			{
				wait .1;
				continue;
			}
			self thread maps\mp\gametypes\_hud_message::actionNotify( card );
			start = gettime();
			// A death can hide an entire card. Retry only when the text
			// was interrupted before the native decode had time to finish.
			wait .05;
			while ( self canReadPromotion() && isdefined( self.doingSplash[0] ) &&
				self.doingSplash[0] == card && gettime() - start < 2000 )
				wait .05;
			if ( gettime() - start >= 2000 )
				break;
		}
	}
	self.bw_weaponMail = undefined;
}

canReadPromotion()
{
	return self.sessionstate == "playing" && isalive( self ) &&
		!isdefined( self.bw_replay ) && !self maps\mp\_utility::isInKillcam() &&
		isdefined( self.splashQueue[0] );
}

promotionBadge( id )
{
	if ( isdefined( promotionRow( id ) ) )
		return undefined;
	if ( authored( id ) )
		return "card_bw_" + id;
	return "cardicon_gun_" + base( id );
}

optic( item )
{
	return item == "acog" || item == "reflex" || item == "eotech" || item == "thermal";
}

base( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return level.bw_side[id].platform;
	switch ( id )
	{
		case "famasauto": return "famas";
		case "augrifle": return "aug";
		case "falauto": return "fal";
		case "scar30": return "scar";
		case "vectorfast": return "kriss";
		case "acr68": return "masada";
		case "m14ebr": return "m21";
		case "mp5compact": return "mp5k";
		case "m4commando": return "m4";
		case "scar556": return "scar";
		case "tavorcqb": return "tavor";
		case "mp932": return "tmp";
		case "service": return "usp";
		case "m1216": return "aa12";
		case "ksg": return "spas12";
		case "hs10": return "m1014";
		case "olympia": return "ranger";
		case "s12": return "aa12";
		case "ksg12": return "spas12";
		case "usas12": return "aa12";
		case "hamr": return "sa80";
		case "stoner63": return "sa80";
		case "lsat": return "m240";
		case "mk46": return "m240";
		case "pkp": return "rpd";
		case "m60": return "rpd";
		case "mg36": return "sa80";
		case "qbb": return "sa80";
		case "mk48": return "rpd";
		case "rpk": return "sa80";
		case "hk21": return "sa80";
		case "xpr50": return "barrett";
		case "dsr50": return "cheytac";
		case "rsass": return "barrett";
		case "msr": return "cheytac";
		case "svuas": return "wa2000";
		case "as50": return "barrett";
		case "ballista": return "cheytac";
		case "psg1": return "barrett";
		case "g11": return "tavor";
		case "an94": return "scar";
		case "m8a1": return "m4";
		case "smr": return "tavor";
		case "cm901": return "scar";
		case "galil": return "scar";
		case "type95": return "famas";
		case "fad": return "tavor";
		case "swat556": return "m4";
		case "type25": return "tavor";
		case "enfield": return "tavor";
		case "m27": return "m4";
		case "fmg9": return "glock";
		case "kap40": return "glock";
		case "b23r": return "beretta393";
		case "executioner": return "coltanaconda";
		case "mp412": return "coltanaconda";
		case "python": return "coltanaconda";
		case "tac45": return "usp";
		case "fiveseven": return "usp";
		case "p99": return "usp";
		case "cz75": return "beretta";
		case "makarov": return "usp";
		case "asp": return "usp";
		case "chicom": return "mp5k";
		case "pdw57": return "p90";
		case "evo": return "mp5k";
		case "pp90m1": return "mp5k";
		case "spectre": return "mp5k";
		case "kiparis": return "mp5k";
		case "mpl": return "mp5k";
		case "msmc": return "uzi";
		case "pm63": return "uzi";
		case "fulluzi": return "uzi";
		case "mac11": return "uzi";
		case "pm9": return "uzi";
		case "mp7": return "uzi";
		case "l96a1": return "cheytac";
		case "r870": return "spas12";
		case "stakeout": return "spas12";
		case "l118a": return "cheytac";
		case "r700": return "cheytac";
		case "w1200": return "spas12";
		case "m249saw": return "m240";
		case "m60e4": return "rpd";
		case "skorpion": return "mp5k";
		case "mp44": return "fal";
		case "m4classic": return "m4";
		case "m16classic": return "m16";
		case "g36c": return "m4";
		case "g3": return "fal";
		case "m14classic": return "fal";
		case "m21classic": return "barrett";
	}
	return id;
}

// Public, one-based levels. Alternate base weapons and variants across the career.
// A profile can never unlock before the platform if a mod changes its table.
profileLevel( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return level.bw_side[id].rank;
	switch ( id )
	{
		case "famasauto": return 6;
		case "vectorfast": return 28;
		case "scar30": return 40;
		case "falauto": return 52;
		case "augrifle": return 62;
		case "acr68": return 82;
		case "m14ebr": return 92;
		case "mp5compact": return 10;
		case "m4commando": return 18;
		case "scar556": return 68;
		case "tavorcqb": return 76;
		case "mp932": return 88;
		case "service": return 9;
		case "m1216": return 98;
		case "ksg": return 82;
		case "hs10": return 72;
		case "olympia": return 56;
		case "s12": return 40;
		case "ksg12": return 32;
		case "usas12": return 26;
		case "hamr": return 94;
		case "stoner63": return 86;
		case "lsat": return 76;
		case "mk46": return 70;
		case "pkp": return 58;
		case "m60": return 52;
		case "mg36": return 44;
		case "qbb": return 38;
		case "mk48": return 28;
		case "rpk": return 20;
		case "hk21": return 8;
		case "xpr50": return 96;
		case "dsr50": return 84;
		case "rsass": return 74;
		case "msr": return 60;
		case "svuas": return 48;
		case "as50": return 34;
		case "ballista": return 24;
		case "psg1": return 12;
		case "g11": return 99;
		case "an94": return 95;
		case "m8a1": return 91;
		case "smr": return 89;
		case "cm901": return 83;
		case "galil": return 77;
		case "type95": return 75;
		case "fad": return 71;
		case "swat556": return 53;
		case "type25": return 33;
		case "enfield": return 29;
		case "m27": return 7;
		case "fmg9": return 81;
		case "kap40": return 65;
		case "b23r": return 53;
		case "executioner": return 85;
		case "mp412": return 57;
		case "python": return 37;
		case "tac45": return 25;
		case "fiveseven": return 49;
		case "p99": return 17;
		case "cz75": return 63;
		case "makarov": return 13;
		case "asp": return 5;
		case "chicom": return 43;
		case "pdw57": return 31;
		case "evo": return 41;
		case "pp90m1": return 35;
		case "spectre": return 27;
		case "kiparis": return 19;
		case "mpl": return 11;
		case "msmc": return 69;
		case "pm63": return 59;
		case "fulluzi": return 54;
		case "mac11": return 51;
		case "pm9": return 73;
		case "mp7": return 93;
		case "l96a1": return 55;
		case "r870": return 47;
		case "stakeout": return 23;
		case "l118a": return 15;
		case "r700": return 87;
		case "w1200": return 67;
		case "m249saw": return 79;
		case "m60e4": return 61;
		case "skorpion": return 39;
		case "mp44": return 97;
		case "m4classic": return 14;
		case "m16classic": return 48;
		case "g36c": return 21;
		case "g3": return 45;
		case "m14classic": return 39;
		case "m21classic": return 61;
	}
	return 1;
}

unlockLevel( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) && !level.bw_side[id].active )
		return -1;
	gun = base( id );
	// The native shield has no unlock table row. Its optional counterpart
	// still has its own rank requirement.
	if ( gun == "riotshield" )
		return profileLevel( id );
	if ( tablelookup( "mp/unlocktable.csv", 0, gun, 1 ) != "weapon" )
		return -1;
	required = int( tablelookup( "mp/unlocktable.csv", 0, gun, 2 ) ) + 1;
	extra = profileLevel( id );
	if ( extra > required )
		return extra;
	return required;
}

reached( id )
{
	required = unlockLevel( id );
	if ( required < 1 || required > level.maxRank + 1 )
		return false;
	return self getplayerdata( "experience" ) >= maps\mp\gametypes\_rank::getrankinfominxp( required - 1 );
}

promotions()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self waittill( "spawned_player" );
	last = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	for ( ;; )
	{
		self waittill( "update_rank" );
		waittillframeend;
		now = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
		if ( now != last && !level.gameEnded )
			self maps\mp\bots\_bw_unlocks::promoted( last, now );
		// A restored profile can cross many levels in one update. Avoid
		// queuing a whole prestige of announcements during live play.
		if ( now > last + 2 && !level.gameEnded )
		{
			self thread scripts\mp\bw_arsenal::notice( "Arsenal updated", "Level " + now + "   /   Create a Class", undefined, true );
			last = now;
			continue;
		}
		if ( now > last && getdvarint( "bw_weapon_profiles" ) && getdvarint( "bw_arsenal" ) && !level.gameEnded )
		{
			foreach ( id in ids() )
			{
				if ( maps\mp\bots\_bw_secondary::record( id ) != id )
					continue;
				parent = base( id );
				required = unlockLevel( id );
				if ( last < required && required <= now && self isitemunlocked( parent ) )
				{
					self setclientdvar( "bwn_" + id, self getplayerdata( "prestige" ) + 1 );
					self thread weaponPromotion( id, required );
				}
			}
		}
		if ( now > last && !level.gameEnded )
			self scripts\mp\bw_strikes::promotions( last, now );
		last = now;
	}
}

ids()
{
	return maps\mp\bots\_bw_secondary::append( standardIDs() );
}

standardIDs()
{
	return strtok( "famasauto,mp5compact,vectorfast,m4commando,scar30,scar556,falauto,tavorcqb,augrifle,acr68,m14ebr,mp932,service,m1216,ksg,hs10,olympia,s12,ksg12,usas12,hamr,stoner63,lsat,mk46,pkp,m60,mg36,qbb,mk48,rpk,hk21,xpr50,dsr50,rsass,msr,svuas,as50,ballista,psg1,g11,an94,m8a1,smr,cm901,galil,type95,fad,swat556,type25,enfield,m27,fmg9,kap40,b23r,executioner,mp412,python,tac45,fiveseven,p99,cz75,makarov,asp,chicom,pdw57,evo,pp90m1,spectre,kiparis,mpl,msmc,pm63,fulluzi,mac11,pm9,mp7,l96a1,r870,stakeout,l118a,r700,w1200,m249saw,m60e4,skorpion,mp44,m4classic,m16classic,g36c,g3,m14classic,m21classic", "," );
}

// Class weapons built with dedicated view and world art share their
// parent's mastery record, but never silently display its model.
// These independent models still accept the entire previous attachment
// catalogue. Preserve the existing profile keys for classes and challenges.
retainsMounts( id )
{
	return id == "scar556" || id == "scar30" || id == "mp5compact" || id == "mp932" || id == "vectorfast" ||
		id == "famasauto" || id == "augrifle" || id == "tavorcqb" ||
		id == "acr68" || id == "m4commando" || id == "falauto" || id == "m14ebr";
}

authored( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return level.bw_side[id].active;
	switch ( id )
	{
		case "scar556":
		case "scar30":
		case "mp5compact":
		case "mp932":
		case "vectorfast":
		case "fulluzi":
		case "famasauto":
		case "augrifle":
		case "tavorcqb":
		case "m4classic":
		case "m16classic":
		case "acr68":
		case "falauto":
		case "m4commando":
		case "service":
		case "m1216":
		case "ksg":
		case "hs10":
		case "olympia":
		case "s12":
		case "ksg12":
		case "usas12":
		case "hamr":
		case "stoner63":
		case "lsat":
		case "mk46":
		case "pkp":
		case "m60":
		case "mg36":
		case "qbb":
		case "mk48":
		case "rpk":
		case "hk21":
		case "xpr50":
		case "dsr50":
		case "rsass":
		case "msr":
		case "svuas":
		case "as50":
		case "ballista":
		case "psg1":
		case "g11":
		case "an94":
		case "m8a1":
		case "smr":
		case "cm901":
		case "galil":
		case "type95":
		case "fad":
		case "swat556":
		case "type25":
		case "enfield":
		case "m27":
		case "fmg9":
		case "kap40":
		case "b23r":
		case "executioner":
		case "mp412":
		case "python":
		case "tac45":
		case "fiveseven":
		case "p99":
		case "cz75":
		case "makarov":
		case "asp":
		case "chicom":
		case "pdw57":
		case "evo":
		case "pp90m1":
		case "spectre":
		case "kiparis":
		case "mpl":
		case "msmc":
		case "pm63":
		case "mac11":
		case "pm9":
		case "mp7":
		case "l96a1":
		case "r870":
		case "stakeout":
		case "l118a":
		case "r700":
		case "w1200":
		case "m249saw":
		case "m60e4":
		case "skorpion":
		case "mp44":
		case "g36c":
		case "g3":
		case "m14classic":
		case "m21classic":
		case "m14ebr":
			return true;
		default:
			return false;
	}
}

// The first token identifies a mastery record, not the physical trigger.
// IW4 weaponBurstCount is zero for both single-shot and automatic weapons.
automatic( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return false;
	gun = base( id );
	return gun != "usp" && gun != "beretta" && gun != "beretta393" && gun != "coltanaconda" &&
		gun != "spas12" && gun != "cheytac" && gun != "barrett" && gun != "wa2000" &&
		id != "hs10" && id != "olympia" && id != "s12" && id != "m1216" &&
		id != "g3" && id != "m14classic" && id != "m14ebr" && id != "chicom" &&
		id != "m16classic" && id != "smr" && id != "type95" && id != "m8a1" && id != "swat556" && id != "g11";
}

supports( id, item )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return level.bw_side[id].active && item == "none";
	if ( id == "g11" )
		return item == "fmj" || item == "none" || item == "reflex";
	if ( id == "olympia" || ( base( id ) == "coltanaconda" && id != "coltanaconda" ) )
		return item == "fmj" || item == "none";
	if ( base( id ) == id || item == "none" || item == "fmj" || item == "xmags" || item == "silencer" )
		return true;
	if ( authored( id ) && !retainsMounts( id ) )
		return base( id ) != "usp" && base( id ) != "beretta" && base( id ) != "cheytac" &&
			base( id ) != "barrett" && base( id ) != "wa2000" && item == "reflex";
	if ( item == "thermal" )
		return id != "mp932";
	smg = id == "mp5compact" || id == "vectorfast";
	if ( item == "rof" )
		return smg;
	if ( item == "grip" )
		return id == "augrifle";
	if ( item == "heartbeat" )
		return !smg && id != "mp932";
	return id != "m14ebr" && ( id != "mp932" || item != "acog" ) && optic( item );
}

// A regular IW4x client transmits an 11-bit weapon number. Only the
// installed pairs are cached. Native attachments always use MW2's rules.
registered( id, a, b )
{
	if ( !isdefined( a ) || !isdefined( b ) || a == "none" || b == "none" || base( id ) == id )
		return true;
	return tablelookup( "mp/bw_bling.csv", 0, id + "_" + a + "_" + b, 1 ) == "1";
}

// A manual action needs both the firing animation and the mechanical
// cycle. Only time shots the game accepted, including silenced shots.
manualCycle( name )
{
	if ( !isdefined( name ) || name == "" )
		return 0;
	parts = strtok( name, "_" );
	// The paired 1887s fire on the same tick, and cycle together.
	if ( issubstr( name, "_akimbo_" ) && parts[0] != "model1887" )
		return 0;
	if ( !issubstr( name, "_bw" ) )
	{
		// Use the measured interval for the stock actions. A custom build
		// sharing their first token may have an entirely different trigger.
		switch ( parts[0] )
		{
			case "spas12": return 1100;
			case "cheytac": return 1000;
			case "m40a3": return 1000;
			case "model1887": return 1500;
		}
		return 0;
	}
	if ( parts.size != 5 )
		return 0;
	if ( name == "m79_none_none_bwchinalake_mp" )
		return 3050;
	switch ( parts[3] )
	{
		case "bww1200": return 922;
		case "bwr700": return 1063;
		case "bwl118a": return 1166;
		case "bwstakeout": return 748;
		case "bwr870": return 941;
		case "bwl96a1": return 1166;
		case "bwballista": return 1139;
		case "bwmsr": return 1145;
		case "bwdsr50": return 1190;
		case "bwksg12": return 805;
		case "bwksg": return 829;
	}
	return 0;
}

// Token zero identifies the parent for stats and pickups. Reserve the next
// two tokens for the native attachment query before adding the profile ID.
weapon( id, normal )
{
	parts = strtok( normal, "_" );
	if ( parts.size < 2 || parts.size > 4 || parts[0] != base( id ) || parts[parts.size - 1] != "mp" )
		return undefined;
	first = "none";
	second = "none";
	if ( parts.size >= 3 )
		first = parts[1];
	if ( parts.size == 4 )
		second = parts[2];
	if ( !supports( id, first ) || !supports( id, second ) || ( optic( first ) && optic( second ) ) ||
		( first == second && first != "none" ) || !registered( id, first, second ) )
		return undefined;
	return parts[0] + "_" + first + "_" + second + "_bw" + id + "_mp";
}

// IW4 match data expects two to four tokens ending in "mp". Its Bling
// challenge counts attachment tokens, including literal "none" entries.
// Use the actual mounted variant for stats only. Damage, the replay and
// the weapon in hand keep the independent handling definition.
statWeapon( name )
{
	if ( isdefined( name ) && name == "m240_none_none_bwdeathmachine_mp" )
		return "m240_mp";
	if ( isdefined( name ) && name == "m79_none_none_bwwarmachine_mp" )
		return "m79_mp";
	if ( !isdefined( name ) || !isstring( name ) || !issubstr( name, "_bw" ) )
		return name;
	parts = strtok( name, "_" );
	if ( parts.size != 5 || parts[4] != "mp" || parts[3].size <= 2 || getsubstr( parts[3], 0, 2 ) != "bw" )
		return name;
	id = getsubstr( parts[3], 2 );
	if ( profileLevel( id ) <= 1 || parts[0] != base( id ) ||
		!supports( id, parts[1] ) || !supports( id, parts[2] ) )
		return name;
	normal = maps\mp\gametypes\_class::buildWeaponName( parts[0], parts[1], parts[2] );
	if ( weapon( id, normal ) != name )
		return name;
	return normal;
}

// The engine creates this record only after accepting the hit that put
// the victim down. Bind the sight and penetration state to that same
// record. A later impact or weapon switch must not rewrite them.
recordStandHit( actor, weapon, flags )
{
	params = self.lastStandParams;
	if ( isdefined( params.bw_aimed ) || !isdefined( actor ) || !isplayer( actor ) || actor == self ||
		!isdefined( params.attacker ) || actor != params.attacker || !isdefined( weapon ) ||
		!isstring( weapon ) || !issubstr( weapon, "_bw" ) || !isdefined( params.sWeapon ) || params.sWeapon != weapon )
		return;
	params.bw_aimed = actor playerads() > 0;
	params.bw_penetrated = ( flags & level.iDFLAGS_PENETRATION ) != 0;
}

// Stock deaths can use a previous hit instead of the fatal shot. Keep
// its damage and attribution intact when normalizing these weapon names.
statDeath( attacker, name )
{
	self.bw_fatal = undefined;
	self.bw_mastery = undefined;
	raw = name;
	actor = attacker;
	if ( isdefined( self.useLastStandParams ) && isdefined( self.lastStandParams ) )
	{
		raw = self.lastStandParams.sWeapon;
		actor = self.lastStandParams.attacker;
	}
	special = undefined;
	if ( isdefined( raw ) && isstring( raw ) && issubstr( raw, "_bw" ) )
	{
		if ( raw == "m240_none_none_bwdeathmachine_mp" )
			special = "deathmachine";
		else if ( raw == "m79_none_none_bwwarmachine_mp" )
			special = "warmachine";
		else if ( statWeapon( raw ) != raw )
		{
			parts = strtok( raw, "_" );
			key = getsubstr( parts[3], 2 );
			special = key;
		}
	}
	if ( isdefined( actor ) && isdefined( special ) )
	{
		self.bw_fatal = spawnstruct();
		self.bw_fatal.at = gettime();
		self.bw_fatal.actor = actor;
		self.bw_fatal.stat = statWeapon( raw );
		self.bw_fatal.id = special;
		// The stock callback may end the round before its kill challenge runs.
		self.bw_fatal.inRound = isdefined( level.gameEnded ) && !level.gameEnded;
		if ( isdefined( self.useLastStandParams ) && isdefined( self.lastStandParams ) &&
			self.lastStandParams.lastStandStartTime != gettime() )
		{
			// A missing snapshot must not credit the gun held at bleed-out.
			params = self.lastStandParams;
			self.bw_fatal.aimed = isdefined( params.bw_aimed ) && params.bw_aimed;
			self.bw_fatal.penetrated = isdefined( params.bw_penetrated ) && params.bw_penetrated;
		}
		else
		{
			self.bw_fatal.aimed = isplayer( actor ) && actor playerads() > 0;
			self.bw_fatal.penetrated = isdefined( self.iDFlags ) && ( self.iDFlags & level.iDFLAGS_PENETRATION ) != 0;
		}
	}
	if ( isdefined( self.useLastStandParams ) && isdefined( self.lastStandParams ) &&
		isdefined( self.lastStandParams.sWeapon ) )
		self.lastStandParams.sWeapon = statWeapon( self.lastStandParams.sWeapon );
	if ( ( !isdefined( attacker ) || !isplayer( attacker ) || attacker == self ) &&
		isdefined( self.attackers ) && isdefined( self.attackerData ) )
	{
		foreach ( other in self.attackers )
		{
			if ( isdefined( other ) && isdefined( other.guid ) && isdefined( self.attackerData[other.guid] ) &&
				isdefined( self.attackerData[other.guid].weapon ) )
				self.attackerData[other.guid].weapon = statWeapon( self.attackerData[other.guid].weapon );
		}
	}
	normal = statWeapon( name );
	if ( isdefined( normal ) && normal != name )
		self notify( "bw_stat_weapon", name, normal );
	return normal;
}

watch()
{
	self endon( "disconnect" );
	maps\mp\bots\_bw_secondary::load();
	if ( isdefined( level.bw_airburstGun ) )
		self thread maps\mp\bots\_bw_airburst::watch();
	if ( isdefined( level.bw_blades ) )
		self thread maps\mp\bots\_bw_hand::watch();
	if ( level.bw_sideKeys.size && !self istestclient() )
		self thread maps\mp\bots\_bw_secondary::shootdowns();
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "changed_kit" );
		self issue();
	}
}

botOptions( index, gun, normal )
{
	choices = [];
	foreach ( id in ids() )
	{
		if ( maps\mp\bots\_bw_secondary::record( id ) == id &&
			base( id ) == gun && isdefined( weapon( id, normal ) ) &&
			self scripts\mp\bw_arsenal::canEquip( id, index ) )
			choices[choices.size] = id;
	}
	return choices;
}

// Preserve the attachments that define the bot's role. In particular,
// a thermal, silenced or launcher class must keep the requested equipment.
botChoice( index, normal )
{
	if ( !getdvarint( "bots_loadout_iw4x" ) || !self is_bot() )
		return undefined;
	gun = getBaseWeaponName( normal );
	roll = "bw_profile_" + index + "_" + gun;
	if ( !isdefined( self.pers[roll] ) )
		self.pers[roll] = randomint( 100 );
	if ( self.pers[roll] >= getdvarint( "bots_weapon_profile_chance" ) )
		return undefined;
	choices = self botOptions( index, gun, normal );
	if ( !choices.size )
		return undefined;
	pick = roll + "_pick";
	if ( !isdefined( self.pers[pick] ) || self.pers[pick] >= choices.size )
		self.pers[pick] = randomint( choices.size );
	// Keep the same odds per weapon when a second body is available.
	id = choices[self.pers[pick]];
	form = maps\mp\bots\_bw_secondary::alternative( id );
	if ( isdefined( form ) && maps\mp\bots\_bw_secondary::known( form ) &&
		level.bw_side[form].active && isdefined( weapon( form, normal ) ) &&
		self scripts\mp\bw_arsenal::canEquip( form, index ) )
	{
		key = roll + "_design";
		if ( !isdefined( self.pers[key] ) )
			self.pers[key] = randomint( 2 );
		if ( self.pers[key] )
			return form;
	}
	return id;
}

issue()
{
	if ( !getdvarint( "bw_arsenal" ) || !getdvarint( "bw_weapon_profiles" ) ||
		!isdefined( self.primaryweapon ) || !isdefined( self.loadoutPrimaryCamo ) ||
		!isdefined( self.team ) || self.team == "spectator" )
		return;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	self issueSlot( index, 0, self.primaryweapon, self.loadoutPrimaryCamo );
	if ( isdefined( self.secondaryweapon ) && !self _hasperk( "specialty_onemanarmy" ) )
		self issueSlot( index, 1, self.secondaryweapon, 0 );
}

issueSlot( index, slot, old, camo )
{
	if ( old == "none" || old == "" || !self hasweapon( old ) )
		return;
	choice = self scripts\mp\bw_arsenal::selection( index, slot );
	if ( isdefined( choice ) )
	{
		id = choice.gun;
		// Respect class fallback, restricted equipment and non-CAC kits.
		if ( base( id ) == id || !self scripts\mp\bw_arsenal::canEquip( id, index ) )
			return;
		issued = maps\mp\gametypes\_class::buildWeaponName( base( id ), choice.attachment,
			self scripts\mp\bw_arsenal::readSecond( index, slot ) );
		if ( old != issued )
			return;
	}
	else if ( self istestclient() )
		id = self botChoice( index, old );
	else
		return;
	if ( !isdefined( id ) || scripts\mp\bw_arsenal::weaponSlot( id ) != slot )
		return;
	replacement = weapon( id, old );
	expected = getweaponmodel( old );
	if ( authored( id ) )
	{
		expected = "weapon_bw_" + id;
	}
	if ( !isdefined( replacement ) || weaponclipsize( replacement ) < 1 ||
		getweaponmodel( replacement ) != expected )
		return;

	// Give and verify before removing the stock weapon. Never replace a
	// class with an empty slot if a server is missing the shared IWD.
	// Never inherit a platform's Expert unlock on an independent weapon.
	camo = self maps\mp\bots\_bw_paint::equipped( index, id, choice );
	self giveweapon( replacement, camo );
	if ( !self hasweapon( replacement ) )
		return;
	self takeweapon( old );
	if ( self _hasperk( "specialty_extraammo" ) )
		self givemaxammo( replacement );
	if ( slot )
		self.secondaryweapon = replacement;
	else
	{
		self.primaryweapon = replacement;
		// Native spawn weighting caches this flag on primary weapon issue.
		self.isSniper = ( weaponclass( replacement ) == "sniper" );
		self setspawnweapon( replacement );
		self maps\mp\gametypes\_weapons::updateMoveSpeedScale( "primary" );
	}
	self notify( "bw_profile", id, replacement );
}
