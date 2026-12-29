// Pointstreak packages for the existing IW4x loadout path. Native rewards
// remain in the game's own queue. New rewards never borrow another reward's ID.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

init()
{
	if ( getdvar( "bw_pointstreaks" ) == "" )
		setdvar( "bw_pointstreaks", 1 );
	if ( getdvar( "bots_pointstreak_chance" ) == "" )
		setdvar( "bots_pointstreak_chance", 100 );
	if ( !getdvarint( "bw_pointstreaks" ) )
		return;

	level.bw_strikes = spawnstruct();
	level.bw_strikes.draw = ::draw;
	level.bw_strikes.select = ::selectReward;
	level.bw_strikes.hasRewards = ::hasRewards;
	level.bw_defs = [];
	register( "uav", "assault", 3, "UAV", "Scan for moving enemies", "uav" );
	register( "airdrop", "assault", 4, "Care Package", "Mark a drop zone", "airdrop" );
	register( "predator", "assault", 5, "Predator Missile", "Guide a single missile", "predator_missile" );
	register( "sentry", "assault", 5, "Sentry Gun", "Request a deployable turret", "airdrop_sentry_minigun" );
	register( "precision", "assault", 6, "Precision Airstrike", "Select an attack direction", "precision_airstrike" );
	register( "heli", "assault", 7, "Attack Helicopter", "Patrol the battlefield", "helicopter" );
	register( "ac130", "assault", 12, "AC-130", "Control the gunship", "ac130" );
	register( "pave", "assault", 12, "Pave Low", "Armored support helicopter", "helicopter_flares" );
	register( "harrier", "assault", 7, "Harrier Strike", "Strike a target and guard the area", "harrier_airstrike" );
	register( "chopper", "assault", 11, "Chopper Gunner", "Man the helicopter gun", "helicopter_minigun" );
	register( "nuke", "assault", 25, "Tactical Nuke", "End the match with a nuclear strike", "nuke" );
	register( "emergency", "support", 8, "Emergency Airdrop", "Drop four care packages", "airdrop_mega" );
	register( "radar", "support", 4, "UAV", "Scan for moving enemies", "uav" );
	register( "counter", "support", 5, "Counter-UAV", "Jam hostile radar", "counter_uav" );
	register( "bomber", "support", 14, "Stealth Bomber", "Strike a designated area", "stealth_airstrike" );
	register( "emp", "support", 18, "EMP", "Disable enemy electronics", "emp" );
	register( "moab", "support", 25, "M.O.A.B.", "Eliminate the opposing team", "", ::startMoab );

	perk( "fastreload", "Sleight of Hand" );
	perk( "coldblooded", "Cold-Blooded" );
	perk( "bulletaccuracy", "Steady Aim" );
	perk( "marathon", "Marathon" );
	perk( "lightweight", "Lightweight" );
	perk( "scavenger", "Scavenger" );
	perk( "detectexplosive", "SitRep" );
	perk( "heartbreaker", "Ninja" );
	perk( "bulletdamage", "Stopping Power" );
	perk( "extendedmelee", "Commando" );
	perk( "paint", "Recon" );
	perk( "marksman", "Marksman" );
	maps\mp\bots\_bw_sound::setup();
	maps\mp\bots\_bw_radio::setup();
	maps\mp\bots\_bw_field::setup();
	maps\mp\bots\_bw_intel::setup();
	maps\mp\bots\_bw_air::setup();
	maps\mp\bots\_bw_remote::setup();
	maps\mp\bots\_bw_operations::setup();
	maps\mp\bots\_bw_hounds::setup();
	maps\mp\bots\_bw_ordnance::setup();
	foreach ( offer in level.bw_defs )
	{
		badge = rewardIcon( offer );
		if ( isdefined( badge ) && badge != "" )
			precacheshader( badge );
	}
	mode = getdvar( "g_gametype" );
	if ( mode == "gtnw" || mode == "koth" )
		level thread watchCaptureAwards();
	level thread connections();
	level thread shutdown();
}

register( id, kind, cost, label, detail, native, action )
{
	d = spawnstruct();
	d.id = id;
	d.kind = kind;
	d.cost = cost;
	d.label = label;
	d.detail = detail;
	d.native = native;
	d.action = action;
	level.bw_defs[id] = d;
}

perk( id, name )
{
	register( id, "specialist", 0, name, "Bonus perk for this life", "" );
}

available( id )
{
	if ( !isdefined( id ) || !isdefined( level.bw_defs[id] ) )
		return false;
	def = level.bw_defs[id];
	if ( def.kind == "specialist" )
		return getdvarint( "scr_game_perks" ) != 0;
	// The native handler can deliver crates without a brush collision template.
	if ( ( id == "airdrop" || id == "sentry" || id == "emergency" ) &&
		 ( !isdefined( level.crateTypes ) || !isdefined( level.crateTypes[def.native] ) ) )
		return false;
	if ( id == "heli" || id == "pave" || id == "osprey" || id == "chopper" )
	{
		if ( !isdefined( level.heli_start_nodes ) || !level.heli_start_nodes.size ||
			!isdefined( level.heli_loop_nodes ) || !level.heli_loop_nodes.size )
			return false;
	}
	if ( def.native != "" )
		return isdefined( level.killstreakFuncs[def.native] );
	return isdefined( def.action );
}

enabled()
{
	return getdvarint( "bw_pointstreaks" ) && getdvarint( "scr_game_hardpoints" ) &&
		isdefined( level.killstreakRewards ) && level.killstreakRewards && !getdvarint( "scr_classic" );
}

defaultList( kind )
{
	if ( kind == "assault" )
		return strtok( "uav,predator,ac130", "," );
	if ( kind == "support" )
		return strtok( "radar,counter,emp", "," );
	return strtok( "fastreload,coldblooded,bulletaccuracy", "," );
}

// Bot equipment bands and level gates for free rewards and Specialist.
// A player can buy any other series from one shared unlock balance.
packageLevel( id )
{
	switch ( id )
	{
		case "uav": return 4;
		case "predator": return 4;
		case "heli": return 4;
		case "radar": return 4;
		case "counter": return 4;
		case "sam": return 4;
		case "fastreload": return 4;
		case "marathon": return 4;
		case "bulletaccuracy": return 4;
		case "lightweight": return 4;
		case "bulletdamage": return 4;
		case "extendedmelee": return 4;
		case "airdrop": return 4;
		case "vest": return 4;
		case "precision": return 9;
		case "ims": return 11;
		case "scavenger": return 13;
		case "sentry": return 14;
		case "trap": return 17;
		case "harrier": return 15;
		case "chopper": return 22;
		case "emergency": return 25;
		case "nuke": return 22;
		case "recon": return 19;
		case "overwatch": return 21;
		case "coldblooded": return 25;
		case "strafe": return 27;
		case "heartbreaker": return 29;
		case "advanced": return 30;
		case "assaultdrone": return 33;
		case "remote": return 35;
		case "detectexplosive": return 37;
		case "paint": return 39;
		case "marksman": return 73;
		case "ac130": return 38;
		case "bomber": return 4;
		case "reaper": return 43;
		case "pave": return 46;
		case "jugger": return 53;
		case "emp": return 57;
		case "reconarmor": return 62;
		case "osprey": return 66;
		case "escort": return 68;
		case "rcxd": return 6;
		case "hunter": return 12;
		case "napalm": return 18;
		case "hellstorm": return 24;
		case "valkyrie": return 31;
		case "guardian": return 36;
		case "mortar": return 41;
		case "deathmachine": return 48;
		case "dragonfire": return 52;
		case "warmachine": return 58;
		case "stealthhelo": return 67;
		case "dogs": return 72;
		case "gunship": return 78;
		case "swarm": return 89;
		case "moab": return 95;
	}
	return -1;
}

unlocked( id )
{
	if ( !self istestclient() && maps\mp\bots\_bw_unlocks::paid( id ) )
		return self maps\mp\bots\_bw_unlocks::has( id );
	needed = packageLevel( id );
	if ( needed < 1 || needed > level.maxRank + 1 )
		return false;
	return self getplayerdata( "experience" ) >= maps\mp\gametypes\_rank::getrankinfominxp( needed - 1 );
}

starterList( kind )
{
	if ( kind == "assault" )
		return strtok( "uav,airdrop,predator", "," );
	if ( kind == "support" )
		return strtok( "radar,vest,sam", "," );
	return strtok( "fastreload,marathon,bulletaccuracy", "," );
}

suggested( kind )
{
	ids = defaultList( kind );
	if ( isdefined( self kit( ids ) ) )
		return ids;
	return starterList( kind );
}

promotions( last, now )
{
	if ( !isdefined( level.bw_strikes ) || !enabled() || !getdvarint( "bw_arsenal" ) )
		return;
	if ( last < 4 && now >= 4 )
		self thread scripts\mp\bw_arsenal::notice( "Strike packages unlocked", "Create a Class   /   Level 4", rewardIcon( level.bw_defs["uav"] ), true );
	foreach ( d in level.bw_defs )
	{
		needed = packageLevel( d.id );
		if ( needed <= 4 || last >= needed || needed > now || maps\mp\bots\_bw_unlocks::paid( d.id ) )
			continue;
		title = "Assault reward unlocked";
		if ( d.kind == "support" )
			title = "Support reward unlocked";
		if ( d.kind == "specialist" )
		{
			if ( !getdvarint( "scr_game_perks" ) )
				continue;
			title = "Specialist perk unlocked";
		}
		self thread scripts\mp\bw_arsenal::notice( title, d.label + "   /   Level " + needed, rewardIcon( d ), true );
	}
}

kit( ids )
{
	return self checkedKit( ids, false );
}

// Preserve the first eligible saved preference on a map without that
// vehicle or equipment. Only a playable kit may grant in-match rewards.
checkedKit( ids, preference )
{
	if ( !isdefined( ids ) || ids.size != 3 )
		return undefined;
	result = spawnstruct();
	result.ids = ids;
	result.limit = 0;
	for ( i = 0; i < 3; i++ )
	{
		id = ids[i];
		if ( !isdefined( id ) || !isdefined( level.bw_defs[id] ) || !self unlocked( id ) ||
			( !preference && !available( id ) ) )
			return undefined;
		d = level.bw_defs[id];
		if ( !i )
			result.kind = d.kind;
		if ( result.kind != d.kind )
			return undefined;
		for ( j = 0; j < i; j++ )
		{
			if ( id == ids[j] || ( d.cost && d.cost == level.bw_defs[ids[j]].cost ) )
				return undefined;
		}
		if ( d.cost > result.limit )
			result.limit = d.cost;
	}
	result.key = ids[0] + "/" + ids[1] + "/" + ids[2];
	return result;
}

draw()
{
	p = self.bw_panel;
	if ( p.page == "rewards" )
	{
		self drawRewards();
		return;
	}
	current = self.pers["bw_set"];
	p.heading = "STRIKE PACKAGES";
	if ( p.page == "packages" )
	{
		p.current = "Assault";
		p.next = "Select three rewards";
		if ( isdefined( current ) )
		{
			p.current = level.bw_defs[current[0]].label + " / " + level.bw_defs[current[1]].label;
			p.next = level.bw_defs[current[2]].label;
		}
		if ( enabled() )
		{
			self scripts\mp\bw_arsenal::option( "assault", "Assault", "Assault", "Restart on death" );
			self scripts\mp\bw_arsenal::option( "support", "Support", "Support", "Keep points through death" );
			if ( getdvarint( "scr_game_perks" ) )
				self scripts\mp\bw_arsenal::option( "specialist", "Specialist", "Specialist", "Perks at 2, 4, 6 and 8 points" );
		}
		self scripts\mp\bw_arsenal::option( "back", "Back", "Arsenal", "Return to class setup" );
		return;
	}

	p.heading = "ASSAULT";
	if ( p.kind == "support" )
		p.heading = "SUPPORT";
	if ( p.kind == "specialist" )
		p.heading = "SPECIALIST";
	p.note = "Pick three rewards. Select again to remove. Apply to save.";
	if ( p.kind == "specialist" )
		p.note = "Pick perks in order. At 8 points you gain all Specialist perks.";
	p.context = "SELECTED    " + p.picks.size + " / 3";
	p.current = "";
	p.next = "";
	for ( i = 0; i < p.picks.size; i++ )
	{
		choice = level.bw_defs[p.picks[i]].label;
		if ( p.kind == "specialist" )
			choice = ( ( i + 1 ) * 2 ) + "  " + choice;
		if ( i == 0 )
			p.current = choice;
		if ( i == 1 )
			p.current += " / " + choice;
		if ( i == 2 )
			p.next = choice;
	}
	label = "Apply to this class";
	if ( p.picks.size != 3 )
		label = "Choose " + ( 3 - p.picks.size ) + " more";
	detail = "One selection per point cost";
	if ( p.kind == "specialist" )
		detail = "Use perks in this order";
	self scripts\mp\bw_arsenal::option( "apply", label, "Next loadout", detail );
	options = [];
	foreach ( def in level.bw_defs )
	{
		if ( def.kind != p.kind || !available( def.id ) )
			continue;
		at = options.size;
		while ( at > 0 && options[at - 1].cost > def.cost )
		{
			options[at] = options[at - 1];
			at--;
		}
		options[at] = def;
	}
	for ( i = p.offset; i < p.offset + 7 && i < options.size; i++ )
	{
		d = options[i];
		name = d.label;
		if ( d.cost )
			name = d.cost + "  " + name;
		foreach ( pick in p.picks )
		{
			if ( pick == d.id )
				name = "[+] " + name;
		}
		detail = d.detail;
		if ( !self unlocked( d.id ) )
		{
			if ( maps\mp\bots\_bw_unlocks::paid( d.id ) && !self istestclient() )
			{
				name = d.label;
				detail = "Use 1 killstreak unlock point";
			}
			else
			{
				name = "LV " + packageLevel( d.id ) + "   " + d.label;
				detail = "Unlock at level " + packageLevel( d.id );
			}
		}
		self scripts\mp\bw_arsenal::option( d.id, name, d.label, detail, rewardIcon( d ) );
	}
	if ( p.offset > 0 )
		self scripts\mp\bw_arsenal::option( "earlier", "< Previous", "Previous page", "Show earlier rewards" );
	if ( p.offset + 7 < options.size )
		self scripts\mp\bw_arsenal::option( "later", "More >", "Next page", "Show more rewards" );
}

selectReward( cmd )
{
	p = self.bw_panel;
	if ( p.page == "rewards" )
	{
		if ( cmd == "earlier" )
			p.offset -= 8;
		else if ( cmd == "later" )
			p.offset += 8;
		else
		{
			for ( i = 0; i < p.items.size; i++ )
			{
				if ( cmd != "use_" + i )
					continue;
				self scripts\mp\bw_arsenal::closeArsenal();
				self thread chooseReady( p.items[i] );
				break;
			}
		}
		return;
	}
	if ( p.page == "packages" )
	{
		p.kind = cmd;
		p.page = "strike_options";
		p.picks = self suggested( cmd );
		current = self.pers["bw_set"];
		if ( isdefined( self kit( current ) ) && level.bw_defs[current[0]].kind == cmd )
			p.picks = current;
		p.offset = 0;
		return;
	}
	if ( cmd == "earlier" )
		p.offset -= 7;
	else if ( cmd == "later" )
		p.offset += 7;
	else if ( cmd == "apply" )
	{
		if ( self maps\mp\bots\_bw_package::select( p.picks ) )
		{
			p.page = "packages";
			p.offset = 0;
		}
	}
	else if ( available( cmd ) && self unlocked( cmd ) && level.bw_defs[cmd].kind == p.kind )
	{
		updated = [];
		found = false;
		foreach ( id in p.picks )
		{
			if ( id == cmd )
				found = true;
			else if ( !level.bw_defs[cmd].cost || level.bw_defs[cmd].cost != level.bw_defs[id].cost )
				updated[updated.size] = id;
		}
		if ( !found )
		{
			if ( updated.size >= 3 )
			{
				self iprintln( "Deselect a reward first." );
				return;
			}
			updated[updated.size] = cmd;
		}
		p.picks = updated;
	}
}

connections()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player maps\mp\bots\_bw_remote::joined();
		player thread watchKits();
		player thread watchObjectives();
		player thread watchPoint( "bomb_planted" );
		player thread watchPoint( "bomb_defused" );
		player thread watchPoint( "destroyed_killstreak" );
		player thread watchTeam( "joined_team" );
		player thread watchTeam( "joined_spectators" );
		if ( !player istestclient() )
		{
			player setclientdvar( "bw_radar_contacts", "0" );
			player thread watchKey();
			player thread maps\mp\bots\_bw_sound::watchReplay();
			player thread display();
		}
	}
}

watchTeam( event )
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( event );
		if ( event == "joined_spectators" || ( isdefined( self.pers["bw_team"] ) && self.pers["bw_team"] != self.pers["team"] ) )
		{
			self.pers["bw_ready"] = [];
			self.pers["bw_counter"] = undefined;
			self maps\mp\bots\_bw_specialist::clear();
			self.bw_live = undefined;
			self hidePrompt();
			self hideProgress();
			self maps\mp\bots\_bw_intel::clear();
		}
	}
}

watchKits()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "changed_kit" );
		self beginKit();
	}
}

// Make each choice once. Count other bots on this side so a run of
// similar rolls does not leave a team without offensive rewards.
packageMix()
{
	mix = spawnstruct();
	mix.assault = 100;
	mix.support = 64;
	mix.specialist = 36;
	mix.picks = [];
	foreach ( other in level.players )
	{
		if ( other == self || !other istestclient() || !isdefined( other.bw_live ) ||
			!isdefined( other.team ) || other.team == "spectator" || ( level.teambased && other.team != self.team ) )
			continue;
		mix.assault += 50;
		mix.support += 32;
		mix.specialist += 18;
		switch ( other.bw_live.kind )
		{
			case "support":
				mix.support -= 100;
				break;
			case "specialist":
				mix.specialist -= 100;
				break;
			default:
				mix.assault -= 100;
				break;
		}
		foreach ( id in other.bw_live.ids )
		{
			if ( !isdefined( mix.picks[id] ) )
				mix.picks[id] = 0;
			mix.picks[id]++;
		}
	}
	return mix;
}

packageRoll( mix )
{
	if ( randomint( 100 ) >= getdvarint( "bots_pointstreak_chance" ) )
		return "assault";

	// Preserve some chance of duplication, even on an already crowded role.
	if ( mix.assault < 8 )
		mix.assault = 8;
	if ( mix.support < 8 )
		mix.support = 8;
	if ( mix.specialist < 8 )
		mix.specialist = 8;
	if ( !getdvarint( "scr_game_perks" ) )
		mix.specialist = 0;

	r = randomint( mix.assault + mix.support + mix.specialist );
	if ( r < mix.assault )
		return "assault";
	if ( r < mix.assault + mix.support )
		return "support";
	return "specialist";
}

botKit()
{
	if ( !getdvarint( "bots_play_killstreak" ) )
		return undefined;
	if ( self BotStreakSpecialist() && getdvarint( "bots_loadout_allow_op" ) )
	{
		gunner = "chopper";
		if ( self getplayerdata( "killstreaks", 1 ) == "ac130" && self unlocked( "ac130" ) )
			gunner = "ac130";
		elite = self kit( strtok( "harrier," + gunner + ",nuke", "," ) );
		if ( isdefined( elite ) )
			return elite;
	}
	if ( !isdefined( self.pers["bw_botset"] ) )
	{
		mix = self packageMix();
		kind = packageRoll( mix );
		self.pers["bw_botset"] = self pickRewards( kind, mix.picks );
	}
	return self kit( self.pers["bw_botset"] );
}

botOffer( def, reasonable, allowOp )
{
	if ( def.id == "nuke" || ( !allowOp && def.cost >= 15 ) )
		return false;
	return def.native == "" || maps\mp\bots\_bot_script::bot_loadout_allows_killstreak( def.native, reasonable, allowOp );
}

// Choose from bounded cost bands. A support bot can earn the last tier
// over several lives. Lower-skill assault bots favor attainable rewards.
pickRewards( kind, used )
{
	reasonable = getdvarint( "bots_loadout_reasonable" );
	allowOp = getdvarint( "bots_loadout_allow_op" );
	rank = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	low = rank < 15 || ( isdefined( self.pers["bots"]["skill"]["base"] ) && self.pers["bots"]["skill"]["base"] < 4 );
	ids = [];
	for ( slot = 0; slot < 3; slot++ )
	{
		choices = [];
		foreach ( d in level.bw_defs )
		{
			if ( d.kind != kind || !available( d.id ) || rank < packageLevel( d.id ) )
				continue;
			if ( d.id == "bomber" && rank < 41 )
				continue;
			if ( !botOffer( d, reasonable, allowOp ) )
				continue;
			if ( kind == "assault" )
			{
				if ( ( slot == 0 && d.cost > 4 ) || ( slot == 1 && ( d.cost < 5 || d.cost > 7 ) ) ||
					( slot == 2 && ( d.cost < 6 || ( low && d.cost > 9 ) ) ) )
					continue;
			}
			if ( kind == "support" && ( ( slot == 0 && d.cost > 5 ) ||
				( slot == 1 && ( d.cost < 5 || d.cost > 10 ) ) || ( slot == 2 && d.cost < 8 ) ) )
				continue;
			taken = false;
			foreach ( pick in ids )
			{
				if ( pick == d.id || ( d.cost && level.bw_defs[pick].cost == d.cost ) )
					taken = true;
			}
			if ( !taken )
				choices[choices.size] = d.id;
		}
		if ( !choices.size )
		{
			// Early choices can exhaust a later cost band, for example
			// taking SAM second at level four. Retain the rolled package
			// only if its starter trio passes the same restrictions.
			ids = starterList( kind );
			if ( kind == "assault" )
				ids = strtok( "uav,predator,heli", "," );
			if ( kind == "support" )
				ids = strtok( "radar,counter,sam", "," );
			if ( !isdefined( self kit( ids ) ) )
				return undefined;
			foreach ( pick in ids )
			{
				if ( !botOffer( level.bw_defs[pick], reasonable, allowOp ) )
					return undefined;
			}
			return ids;
		}
		// If another bot already took this reward, give a second eligible
		// roll a chance. Never extend the cost band or replace a stored kit.
		pick = choices[randomint( choices.size )];
		if ( isdefined( used[pick] ) && choices.size > 1 )
		{
			alt = choices[randomint( choices.size )];
			if ( !isdefined( used[alt] ) || used[alt] < used[pick] )
				pick = alt;
		}
		ids[slot] = pick;
	}
	return ids;
}

// Fit a previously equipped MW2 trio to a single strike package. Give
// precedence to a selected tactical nuke. Otherwise keep the majority
// package and fill only incompatible or duplicate costs with free rewards.
classicKit()
{
	if ( isdefined( self.bw_inherited ) && self.bw_inherited.tier == self getplayerdata( "prestige" ) )
		return self.bw_inherited.set;
	names = [];
	support = 0;
	nuke = false;
	for ( i = 0; i < 3; i++ )
	{
		name = self getplayerdata( "killstreaks", i );
		names[i] = name;
		if ( name == "nuke" )
			nuke = true;
		if ( name == "counter_uav" || name == "stealth_airstrike" || name == "emp" || name == "airdrop_mega" )
			support++;
	}
	kind = "assault";
	if ( support >= 2 && !nuke )
		kind = "support";
	start = starterList( kind );
	out = [];
	used = [];
	foreach ( name in names )
	{
		foreach ( d in level.bw_defs )
		{
			if ( d.kind != kind || d.native == "" || d.native != name || d.id == "osprey" ||
				isdefined( used[d.cost] ) || !self getplayerdata( "killstreakUnlocked", name ) )
				continue;
			out[out.size] = d.id;
			used[d.cost] = true;
			break;
		}
	}
	foreach ( id in start )
	{
		d = level.bw_defs[id];
		if ( out.size < 3 && !isdefined( used[d.cost] ) )
		{
			out[out.size] = id;
			used[d.cost] = true;
		}
	}
	value = self kit( out );
	if ( !isdefined( value ) )
		return self kit( start );
	self.bw_inherited = spawnstruct();
	self.bw_inherited.set = value;
	self.bw_inherited.tier = self getplayerdata( "prestige" );
	return value;
}

beginKit()
{
	self notify( "bw_kit_monitor" );
	self maps\mp\bots\_bw_specialist::clear();
	self hideProgress();
	self maps\mp\bots\_bw_armor::removeSuit();
	self.bw_armor = undefined;
	self.bw_absorb = undefined;
	self.bw_live = undefined;
	if ( !enabled() || !isdefined( self.team ) || self.team == "spectator" )
		return;
	self.pers["bw_team"] = self.team;
	if ( !isdefined( self.pers["bw_ready"] ) )
		self.pers["bw_ready"] = [];
	self maps\mp\bots\_bw_package::load();
	set = self kit( self.pers["bw_set"] );
	if ( !isdefined( set ) )
	{
		if ( self istestclient() && self is_bot() )
			set = self botKit();
		else if ( !self istestclient() )
			set = self classicKit();
	}

	// Suppress the stock counter even when the class is too low to
	// own a package. Already earned native items stay in their queue.
	self.killstreaks = [];
	if ( !isdefined( set ) )
	{
		self.pers["bw_counter"] = undefined;
		return;
	}
	self.bw_live = set;
	state = self.pers["bw_counter"];
	if ( !isdefined( state ) || state.key != set.key || state.team != self.team )
	{
		state = spawnstruct();
		state.key = set.key;
		state.team = self.team;
		state.points = 0;
		state.direct = 0;
		state.perks = [];
		state.half = false;
		state.life = self.pers["deaths"];
		self.pers["bw_counter"] = state;
	}
	if ( state.life != self.pers["deaths"] )
		self resetLife();
	state.life = self.pers["deaths"];
	state.bonus = 0;
	if ( self _hasperk( "specialty_hardline" ) )
		state.bonus = 1;
	if ( set.kind == "specialist" )
	{
		foreach ( id in state.perks )
			self maps\mp\bots\_bw_specialist::apply( id );
	}
	if ( state.bonus && self _hasperk( "specialty_rollover" ) )
		self thread trackAssists( state );
	self notify( "bw_equipped", set.kind, state.points );
}

resetLife()
{
	state = self.pers["bw_counter"];
	if ( !isdefined( self.bw_live ) || !isdefined( state ) )
		return;
	state.direct = 0;
	state.perks = [];
	if ( self.bw_live.kind != "support" )
	{
		state.points = 0;
		state.half = false;
	}
}

trackAssists( state )
{
	self endon( "disconnect" );
	self endon( "bw_kit_monitor" );
	self endon( "death" );
	level endon( "game_ended" );
	last = self.assists;
	while ( isdefined( last ) && isdefined( self.bw_live ) )
	{
		wait 0.25;
		if ( !isdefined( self.assists ) || !isReallyAlive( self ) )
			return;
		for ( i = last; i < self.assists; i++ )
		{
			state.half = !state.half;
			if ( !state.half )
				self score( "assists" );
		}
		last = self.assists;
	}
}

// GTNW credits the players on the site when the nuke is secured. HQ
// credits the player who disables the radio as well as the initial capture.
// Only the latter sends the usual objective notification. Follow the stock
// capture award on these two modes, leaving custom XP handlers alone.
watchCaptureAwards()
{
	level endon( "game_ended" );
	wait 0.1;
	if ( !isdefined( level.onXPEvent ) || level.onXPEvent != maps\mp\gametypes\_globallogic::onXPEvent )
		return;
	level.onXPEvent = ::captureAward;
}

captureAward( event )
{
	self maps\mp\gametypes\_globallogic::onXPEvent( event );
	if ( event == "capture" && isplayer( self ) )
		self score( "capture" );
}

watchObjectives()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "objective", kind );
		if ( kind == "captured" && ( !isdefined( level.onXPEvent ) || level.onXPEvent != ::captureAward ) )
			self score( "capture" );
	}
}

watchPoint( event )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( event );
		self score( event );
	}
}

record( victim, source, attacker, cause, weapon )
{
	if ( !isdefined( level.bw_strikes ) )
		return;
	victim maps\mp\bots\_bw_ordnance::revoke( false );
	victim.bw_armor = undefined;
	victim.bw_absorb = undefined;
	victim hidePrompt();
	victim hideProgress();
	victim maps\mp\bots\_bw_intel::clear();
	victim maps\mp\bots\_bw_specialist::clear();
	victim resetLife();
	if ( isdefined( victim.useLastStandParams ) && isdefined( victim.lastStandParams ) )
	{
		attacker = victim.lastStandParams.attacker;
		source = victim.lastStandParams.eInflictor;
		cause = victim.lastStandParams.sMeansOfDeath;
		weapon = victim.lastStandParams.sWeapon;
	}
	actor = attacker;
	attacker = BotKillOwner( actor );
	if ( !isdefined( attacker ) || !isplayer( attacker ) || !isdefined( attacker.bw_live ) || attacker == victim ||
		isdefined( victim.switching_teams ) || ( level.teambased && victim.team == attacker.team ) ||
		!isdefined( weapon ) || weapon == "" || weapon == "none" || weapon == "nuke_mp" ||
		cause == "MOD_SUICIDE" || cause == "MOD_FALLING" || cause == "MOD_CRUSH" )
		return;

	// Only Assault can chain rewards, and only during the earning life.
	// Support objectives carry over independently of the direct-kill count.
	if ( actor != attacker || isKillstreakWeapon( weapon ) ||
		( isdefined( source ) && isdefined( source.bw_type ) ) ||
		maps\mp\bots\_bw_ordnance::isReward( weapon ) )
	{
		life = actor.lifeId;
		if ( isdefined( source ) && isdefined( source.bw_type ) && isdefined( source.lifeId ) )
			life = source.lifeId;
		else if ( maps\mp\bots\_bw_ordnance::isReward( weapon ) )
		{
			life = undefined;
			if ( isdefined( attacker.bw_ordnance ) && attacker.bw_ordnance.weapon == weapon )
				life = attacker.bw_ordnance.earned;
		}
		else if ( issubstr( weapon, "ac130_" ) )
			life = attacker.ac130LifeId;
		else if ( weapon == "cobra_player_minigun_mp" || weapon == "weapon_cobra_mk19_mp" )
			life = attacker.heliRideLifeId;
		else if ( isdefined( source ) && isdefined( source.lifeId ) )
			life = source.lifeId;
		if ( attacker.bw_live.kind == "assault" && isdefined( life ) && life == attacker.pers["deaths"] )
			attacker score( "streak" );
		return;
	}

	if ( cause == "MOD_MELEE" || cause == "MOD_HEAD_SHOT" || cause == "MOD_RIFLE_BULLET" ||
		cause == "MOD_PISTOL_BULLET" || cause == "MOD_GRENADE" || cause == "MOD_GRENADE_SPLASH" ||
		cause == "MOD_PROJECTILE" || cause == "MOD_PROJECTILE_SPLASH" || cause == "MOD_EXPLOSIVE" )
		attacker score( "direct" );
}

score( reason )
{
	if ( !isdefined( self.bw_live ) || !isdefined( self.pers["bw_counter"] ) || !enabled() ||
		level.gameEnded || !isReallyAlive( self ) || self.sessionstate != "playing" )
		return;
	set = self.bw_live;
	state = self.pers["bw_counter"];
	if ( reason == "direct" )
		state.direct++;

	if ( set.kind == "specialist" && state.points + state.bonus >= 8 )
		return;
	state.points++;
	state.updated = gettime();
	value = state.points + state.bonus;
	self notify( "bw_point", reason, state.points, state.direct );
	if ( set.kind == "specialist" )
	{
		if ( !( value % 2 ) )
			self specialist( value );
		return;
	}

	foreach ( id in set.ids )
	{
		if ( level.bw_defs[id].cost == value )
			self reward( id, value );
	}
	if ( value >= set.limit )
		state.points = 0;
}

// Both the preview and the grant skip perks already on the equipped class.
remainingPerks()
{
	priority = [];
	foreach ( id in self.bw_live.ids )
	{
		if ( !self maps\mp\bots\_bw_specialist::has( id ) )
			priority[priority.size] = id;
	}
	foreach ( d in level.bw_defs )
	{
		if ( d.kind != "specialist" || self maps\mp\bots\_bw_specialist::has( d.id ) )
			continue;
		if ( d.id != self.bw_live.ids[0] && d.id != self.bw_live.ids[1] && d.id != self.bw_live.ids[2] )
			priority[priority.size] = d.id;
	}
	return priority;
}

specialist( count )
{
	if ( !getdvarint( "scr_game_perks" ) )
		return;
	state = self.pers["bw_counter"];
	foreach ( id in self remainingPerks() )
	{
		state.perks[state.perks.size] = id;
		self maps\mp\bots\_bw_specialist::apply( id );
		self notify( "bw_perk", id, count );
		if ( count < 8 )
		{
			if ( !self istestclient() )
				self thread scripts\mp\bw_arsenal::notice( "Specialist", level.bw_defs[id].label, rewardIcon( level.bw_defs[id] ) );
			break;
		}
	}
	if ( count == 8 && !self istestclient() )
		self thread scripts\mp\bw_arsenal::notice( "Specialist Bonus", "All bonus perks active" );
}

// Join the same award slot as the native streaks. Let the engine
// arbitrate rank and challenge messages instead of drawing over them.
earnedNotice( def, value )
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	waittillframeend;
	if ( level.gameEnded || isdefined( self.bw_replay ) || self.sessionstate != "playing" )
		return;
	key = "bw_earned_" + def.id;
	if ( tablelookup( "mp/splashtable.csv", 0, key, 0 ) != key )
	{
		self thread scripts\mp\bw_arsenal::notice( def.label + " ready", "[{+actionslot 4}]", rewardIcon( def ) );
		return;
	}
	card = spawnstruct();
	card.name = key;
	card.slot = 0;
	card.type = "killstreak";
	card.optionalNumber = value;
	if ( isdefined( self.pers["bw_counter"] ) && self.pers["bw_counter"].bonus )
		card.optionalNumber = max( 1, value - 1 );
	card.sound = tablelookup( "mp/splashtable.csv", 0, key, 9 );
	self thread maps\mp\gametypes\_hud_message::actionNotify( card );
}

reward( id, value )
{
	if ( !available( id ) || level.gameEnded )
		return;
	def = level.bw_defs[id];
	if ( def.native != "" )
	{
		// Osprey uses the existing gun seat. Its display and callout
		// must not identify the earned package as a Chopper Gunner.
		if ( id == "osprey" && !self istestclient() )
		{
			level notify( "gave_killstreak", def.native );
			self maps\mp\killstreaks\_killstreaks::giveKillstreak( def.native, value, true );
			self thread earnedNotice( def, value );
		}
		else
			self maps\mp\killstreaks\_killstreaks::tryGiveKillstreak( def.native, value );
		self.pers["killstreaks"][0].bw_rewardId = id;
		if ( id == "osprey" )
			self.pers["killstreaks"][0].bw_osprey = true;
	}
	else
	{
		pending = self.pers["bw_ready"];
		entry = spawnstruct();
		entry.id = id;
		entry.life = self.pers["deaths"];
		pending[pending.size] = entry;
		self.pers["bw_ready"] = pending;
		if ( !self istestclient() )
			self thread earnedNotice( def, value );
	}
	self maps\mp\bots\_bw_radio::earned( id );
	self notify( "bw_reward", id, value );
}

watchKey()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self notifyonplayercommand( "bw_call", "+actionslot 4" );
	for ( ;; )
	{
		self waittill( "bw_call" );
		self deploy();
	}
}

ready()
{
	return isdefined( self.pers["bw_ready"] ) && self.pers["bw_ready"].size &&
		!isdefined( self.pers["killstreaks"][0] );
}

deploy( chosen )
{
	self endon( "disconnect" );
	if ( ( !isdefined( chosen ) && !self ready() ) || !enabled() || !isReallyAlive( self ) || level.gameEnded ||
		self.sessionstate != "playing" || self inLastStand() || self isonladder() || self ismantling() ||
		self isUsingRemote() || self isEMPed() || self isUsingTurret() || !self isOnGround() ||
		isdefined( self.selectingLocation ) || ( level.killstreakRoundDelay && getGametypeNumLives() ) || isdefined( self.bw_using ) ||
		isdefined( self.bw_panel ) || ( isdefined( self.menuopen ) && self.menuopen ) ||
		self isDefusing() || self isPlanting() || self isFlagCarrier() || self isBombCarrier() )
		return false;
	queue = self.pers["bw_ready"];
	if ( !isdefined( queue ) || !queue.size )
		return false;
	slot = queue.size - 1;
	if ( isdefined( chosen ) )
	{
		while ( slot >= 0 && queue[slot] != chosen )
			slot--;
		if ( slot < 0 )
			return false;
	}
	entry = queue[slot];
	id = entry.id;
	if ( !available( id ) || !isdefined( level.bw_defs[id].action ) )
		return false;
	self.bw_using = entry;
	ok = self [[ level.bw_defs[id].action ]]( id );
	self.bw_using = undefined;
	if ( !ok )
		return false;
	// Map marking can take several seconds. Consume only the accepted
	// receipt, preserving rewards earned during selection and team resets.
	queue = self.pers["bw_ready"];
	if ( !isdefined( queue ) )
		return true;
	slot = queue.size - 1;
	while ( slot >= 0 && queue[slot] != entry )
		slot--;
	if ( slot < 0 )
		return true;
	for ( i = slot; i < queue.size - 1; i++ )
		queue[i] = queue[i + 1];
	queue[queue.size - 1] = undefined;
	self.pers["bw_ready"] = queue;
	self maps\mp\bots\_bw_radio::deployed( id );
	self notify( "bw_deployed", id );
	return true;
}

display()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( !level.gameEnded )
	{
		self updatePrompt();
		wait 0.25;
	}
	self hidePrompt();
	self hideProgress();
}

shutdown()
{
	level waittill( "game_ended" );
	foreach ( player in level.players )
	{
		player hidePrompt();
		player hideProgress();
	}
}

hideProgress()
{
	if ( !isdefined( self.bw_meter ) )
		return;
	foreach ( piece in self.bw_meter )
		piece destroy();
	self.bw_meter = undefined;
	self.bw_lastMeter = undefined;
}

meterPart( x, y, color )
{
	hud = newclienthudelem( self );
	hud.horzalign = "right";
	hud.vertalign = "bottom";
	hud.alignx = "right";
	hud.aligny = "bottom";
	hud.x = x;
	hud.y = y;
	hud.font = "objective";
	hud.fontscale = 1.22;
	hud.color = color;
	hud.hidewheninmenu = true;
	hud.archived = false;
	self.bw_meter[self.bw_meter.size] = hud;
	return hud;
}

progress()
{
	state = self.pers["bw_counter"];
	set = self.bw_live;
	// Keep the right side free for the native spawn perk cards, and
	// only show progress briefly when the score actually changes.
	if ( !isdefined( state ) || !isdefined( set ) || level.hardcoreMode || !enabled() ||
		!state.points || !isdefined( state.updated ) || gettime() - state.updated > 5150 ||
		( isdefined( self.spawntime ) && gettime() - self.spawntime < 6250 ) )
	{
		self hideProgress();
		return;
	}
	key = state.key + "/" + state.points + "/" + state.bonus;
	if ( isdefined( self.bw_lastMeter ) && self.bw_lastMeter == key )
		return;
	self hideProgress();
	target = 100;
	color = (0.95,0.77,0.41);
	title = "ASSAULT";
	if ( set.kind == "support" )
	{
		color = (0.53,0.85,1);
		title = "SUPPORT";
	}
	label = "";
	if ( set.kind == "specialist" )
	{
		title = "SPECIALIST";
		color = (0.78,0.95,0.48);
		target = 8 - state.bonus;
		label = "Specialist Bonus";
		remaining = self remainingPerks();
		for ( i = 0; i < set.ids.size && remaining.size; i++ )
		{
			threshold = ( i + 1 ) * 2 - state.bonus;
			if ( threshold > state.points )
			{
				target = threshold;
				label = level.bw_defs[remaining[0]].label;
				break;
			}
		}
	}
	else
	{
		foreach ( id in set.ids )
		{
			threshold = level.bw_defs[id].cost - state.bonus;
			if ( threshold > state.points && threshold < target )
			{
				target = threshold;
				label = level.bw_defs[id].label;
			}
		}
	}
	if ( label == "" )
		return;
	self.bw_meter = [];
	self.bw_lastMeter = key;
	name = self meterPart( -20, -150, color );
	name settext( title );
	goal = self meterPart( -20, -134, (0.89,0.92,0.91) );
	goal settext( label );
	count = self meterPart( -132, -150, color );
	count setvalue( state.points );
	cost = self meterPart( -105, -150, (0.85,0.87,0.9) );
	cost setvalue( target );
	divider = self meterPart( -121, -150, (0.65,0.68,0.71) );
	divider settext( "/" );
	bar = self meterPart( -20, -131, (0.23,0.27,0.29) );
	bar.sort = 1;
	bar setshader( "white", 132, 2 );
	if ( state.points )
	{
		width = int( 132 * state.points / target );
		fill = self meterPart( -152 + width, -131, color );
		fill.sort = 2;
		fill setshader( "white", width, 2 );
	}
}

hidePrompt()
{
	if ( isdefined( self.bw_prompt ) )
		self.bw_prompt destroy();
	if ( isdefined( self.bw_readyIcon ) )
		self.bw_readyIcon destroy();
	self.bw_readyIcon = undefined;
	self.bw_prompt = undefined;
	self.bw_lastPrompt = undefined;
}

updatePrompt()
{
	if ( !isReallyAlive( self ) || self.sessionstate != "playing" ||
		self isUsingRemote() || isdefined( self.bw_panel ) || isdefined( self.killcam ) && self.killcam ||
		( isdefined( self.menuopen ) && self.menuopen ) || level.gameEnded ||
		( isdefined( level.showingFinalKillcam ) && level.showingFinalKillcam ) )
	{
		self hidePrompt();
		self hideProgress();
		return;
	}
	self progress();
	if ( !self ready() || level.hardcoreMode || isdefined( self.selectingLocation ) ||
		( isdefined( self.spawntime ) && gettime() - self.spawntime < 6250 ) )
	{
		self hidePrompt();
		return;
	}
	queue = self.pers["bw_ready"];
	id = queue[queue.size - 1].id;
	if ( isdefined( self.bw_lastPrompt ) && self.bw_lastPrompt == id )
		return;
	self hidePrompt();
	hud = newclienthudelem( self );
	hud.horzalign = "right";
	hud.vertalign = "bottom";
	hud.alignx = "right";
	hud.aligny = "bottom";
	hud.x = -56;
	hud.y = -96;
	hud.font = "objective";
	hud.fontscale = 1.27;
	hud.color = ( 0.96, 0.96, 0.9 );
	hud.hidewheninmenu = true;
	hud.archived = false;
	hud settext( "[{+actionslot 4}]   " + level.bw_defs[id].label );
	self.bw_prompt = hud;
	icon = newclienthudelem( self );
	icon.horzalign = "right";
	icon.vertalign = "bottom";
	icon.alignx = "right";
	icon.aligny = "bottom";
	icon.x = -20;
	icon.y = -88;
	icon.hidewheninmenu = true;
	icon.archived = false;
	icon setshader( rewardIcon( level.bw_defs[id] ), 30, 30 );
	self.bw_readyIcon = icon;
	self.bw_lastPrompt = id;
}

startMoab( id )
{
	if ( isdefined( level.nukeIncoming ) || isdefined( level.bw_moab ) )
		return false;
	level.bw_moab = true;
	level thread detonate( self, self.team );
	return true;
}

// The classic nuke owns its own countdown, match end, replay and GTNW logic.
detonate( owner, team )
{
	level endon( "game_ended" );
	level maps\mp\killstreaks\_nuke::nukeSoundIncoming();
	for ( i = 10; i > 0; i-- )
	{
		if ( !isdefined( owner ) || owner.team != team || isdefined( level.nukeIncoming ) )
		{
			level.bw_moab = undefined;
			return;
		}
		if ( i == 10 || i <= 3 )
			iprintlnbold( "M.O.A.B.    " + i );
		wait 1;
	}
	level.bw_moab = undefined;
	if ( !isdefined( owner ) || owner.team != team || isdefined( level.nukeIncoming ) )
		return;
	level maps\mp\killstreaks\_nuke::nukeSoundExplosion();
	owner maps\mp\killstreaks\_emp::EMP_Use( owner.lifeId, 0 );
	foreach ( enemy in level.players )
	{
		if ( enemy == owner || !isReallyAlive( enemy ) || enemy.sessionstate != "playing" || ( level.teambased && enemy.team == team ) )
			continue;
		enemy.bw_blastAt = gettime();
		enemy thread maps\mp\gametypes\_damage::finishPlayerDamageWrapper( owner, owner, 100000, 0, "MOD_EXPLOSIVE", "nuke_mp", enemy.origin, (0,0,1), "none", 0, 0 );
	}
	level notify( "bw_moab_ended" );
}

rewardIcon( def )
{
	// Osprey shares the mounted gun seat, never the ordinary gunner badge.
	if ( def.native != "" && def.id != "osprey" )
		return maps\mp\killstreaks\_killstreaks::getKillstreakIcon( def.native );
	if ( def.kind == "specialist" && def.id != "paint" && def.id != "marksman" )
		return tablelookup( "mp/perkTable.csv", 1, "specialty_" + def.id, 3 );
	return "bw_badge_" + def.id;
}

hasRewards()
{
	if ( isdefined( self.pers["bw_ready"] ) && self.pers["bw_ready"].size )
		return true;
	if ( isdefined( self.pers["killstreaks"] ) )
	{
		foreach ( item in self.pers["killstreaks"] )
		{
			if ( isdefined( item.bw_rewardId ) )
				return true;
		}
	}
	return false;
}

// Only package rewards belong in this list. Ordinary MW2 items, care
// package prizes and their ownership remain in the native queue.
drawRewards()
{
	p = self.bw_panel;
	p.heading = "READY REWARDS";
	p.current = "Choose an earned reward";
	p.next = "ESC to go back";
	p.note = "Select for the reward key or deploy immediately.";
	p.items = [];
	if ( isdefined( self.pers["bw_ready"] ) )
	{
		for ( i = self.pers["bw_ready"].size - 1; i >= 0; i-- )
			p.items[p.items.size] = self.pers["bw_ready"][i];
	}
	if ( isdefined( self.pers["killstreaks"] ) )
	{
		foreach ( item in self.pers["killstreaks"] )
		{
			if ( isdefined( item.bw_rewardId ) )
				p.items[p.items.size] = item;
		}
	}
	if ( !p.items.size )
	{
		p.note = "Earn a killstreak to use it here.";
		self scripts\mp\bw_arsenal::option( "back", "No rewards ready", "Killstreaks", "No available rewards" );
		return;
	}
	if ( p.offset >= p.items.size )
		p.offset = 0;
	for ( i = p.offset; i < p.offset + 8 && i < p.items.size; i++ )
	{
		item = p.items[i];
		if ( isdefined( item.bw_rewardId ) )
		{
			d = level.bw_defs[item.bw_rewardId];
			label = "Select  " + d.label;
		}
		else
		{
			d = level.bw_defs[item.id];
			label = "Deploy  " + d.label;
		}
		self scripts\mp\bw_arsenal::option( "use_" + i, label, d.label, d.detail, rewardIcon( d ) );
	}
	if ( p.offset > 0 )
		self scripts\mp\bw_arsenal::option( "earlier", "< Previous", "Previous page", "Show earlier rewards" );
	if ( p.offset + 8 < p.items.size )
		self scripts\mp\bw_arsenal::option( "later", "More >", "Next page", "Show more rewards" );
}

chooseReady( item )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "joined_team" );
	level endon( "game_ended" );
	wait 0.15;
	if ( !enabled() || !isReallyAlive( self ) || self.sessionstate != "playing" ||
		self isUsingRemote() || self isUsingTurret() || isdefined( self.selectingLocation ) ||
		isdefined( self.bw_panel ) || isdefined( self.bw_using ) || isKillstreakWeapon( self getcurrentweapon() ) )
		return;
	if ( !isdefined( item.bw_rewardId ) )
	{
		if ( !self deploy( item ) && !self istestclient() )
			self iprintln( "Reward retained. Try again when clear." );
		return;
	}
	list = self.pers["killstreaks"];
	if ( !isdefined( list ) )
		return;
	for ( i = 0; i < list.size; i++ )
	{
		// The contents may have changed between opening the menu and
		// selecting an item. Never activate whatever now occupies that slot.
		if ( list[i] != item || list[i].kID != item.kID )
			continue;
		while ( i > 0 )
		{
			list[i] = list[i - 1];
			i--;
		}
		list[0] = item;
		self.pers["killstreaks"] = list;
		self maps\mp\killstreaks\_killstreaks::giveOwnedKillstreakItem( true );
		if ( !self istestclient() )
			self iprintln( level.bw_defs[item.bw_rewardId].label + "    [{+actionslot 4}]" );
		return;
	}
}
