// Pointstreak packages for the existing IW4x loadout path. Native rewards
// remain in the game's own queue. New rewards never borrow another reward's ID.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

init()
{
	if ( getdvar( "bw_pointstreaks" ) == "" )
		setdvar( "bw_pointstreaks", 1 );
	if ( getdvar( "bots_pointstreak_chance" ) == "" )
		setdvar( "bots_pointstreak_chance", 24 );
	if ( !getdvarint( "bw_pointstreaks" ) )
		return;

	level.bw_strikes = spawnstruct();
	level.bw_strikes.draw = ::draw;
	level.bw_strikes.select = ::selectReward;
	level.bw_defs = [];
	register( "uav", "assault", 3, "UAV", "Scan for moving enemies", "uav" );
	register( "airdrop", "assault", 4, "Care Package", "Mark a drop zone", "airdrop" );
	register( "predator", "assault", 5, "Predator Missile", "Guide a single missile", "predator_missile" );
	register( "sentry", "assault", 5, "Sentry Gun", "Request a deployable turret", "airdrop_sentry_minigun" );
	register( "precision", "assault", 6, "Precision Airstrike", "Select an attack direction", "precision_airstrike" );
	register( "heli", "assault", 7, "Attack Helicopter", "Patrol the battlefield", "helicopter" );
	register( "ac130", "assault", 12, "AC-130", "Control the gunship", "ac130" );
	register( "pave", "assault", 12, "Pave Low", "Armored support helicopter", "helicopter_flares" );
	register( "radar", "support", 4, "UAV", "Scan for moving enemies", "uav" );
	register( "counter", "support", 5, "Counter-UAV", "Jam hostile radar", "counter_uav" );
	register( "bomber", "support", 14, "Stealth Bomber", "Strike a designated area", "stealth_airstrike" );
	register( "emp", "support", 18, "EMP", "Disable enemy electronics", "emp" );
	register( "moab", "bonus", 25, "M.O.A.B.", "Eliminate the opposing team", "", ::startMoab );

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
	maps\mp\bots\_bw_field::setup();
	maps\mp\bots\_bw_intel::setup();
	maps\mp\bots\_bw_air::setup();
	maps\mp\bots\_bw_remote::setup();
	level thread connections();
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
	if ( ( id == "airdrop" || id == "sentry" ) && !isdefined( level.airDropCrateCollision ) )
		return false;
	if ( id == "heli" || id == "pave" || id == "osprey" )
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

kit( ids )
{
	if ( !isdefined( ids ) || ids.size != 3 )
		return undefined;
	result = spawnstruct();
	result.ids = ids;
	result.limit = 0;
	for ( i = 0; i < 3; i++ )
	{
		id = ids[i];
		if ( !available( id ) )
			return undefined;
		d = level.bw_defs[id];
		if ( !i )
			result.kind = d.kind;
		if ( result.kind != d.kind || d.kind == "bonus" )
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
	current = self.pers["bw_set_" + p.index];
	p.heading = "STRIKE PACKAGES";
	if ( p.page == "packages" )
	{
		p.current = "Classic MW2";
		p.next = "Use your original rewards";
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
		self scripts\mp\bw_arsenal::option( "classic", "Classic MW2", "Restore killstreaks", "Keep your original selection" );
		self scripts\mp\bw_arsenal::option( "back", "Back", "Arsenal", "Return to class setup" );
		return;
	}

	p.heading = "ASSAULT";
	if ( p.kind == "support" )
		p.heading = "SUPPORT";
	if ( p.kind == "specialist" )
		p.heading = "SPECIALIST";
	p.note = "Select three rewards. Click a selected reward to remove it. Choose Apply to save.";
	if ( p.kind == "specialist" )
		p.note = "Pick perks in unlock order. At 8 points you gain all available Specialist perks.";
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
			name = d.cost + "    " + name;
		foreach ( pick in p.picks )
		{
			if ( pick == d.id )
				name = "[+]  " + name;
		}
		self scripts\mp\bw_arsenal::option( d.id, name, d.label, d.detail );
	}
	if ( p.offset > 0 )
		self scripts\mp\bw_arsenal::option( "earlier", "< Previous", "Previous page", "Show earlier rewards" );
	if ( p.offset + 7 < options.size )
		self scripts\mp\bw_arsenal::option( "later", "More >", "Next page", "Show more rewards" );
}

selectReward( cmd )
{
	p = self.bw_panel;
	if ( p.page == "packages" )
	{
		if ( cmd == "classic" )
		{
			self.pers["bw_set_" + p.index] = undefined;
			p.page = "home";
			return;
		}
		p.kind = cmd;
		p.page = "strike_options";
		p.picks = defaultList( cmd );
		current = self.pers["bw_set_" + p.index];
		if ( isdefined( kit( current ) ) && level.bw_defs[current[0]].kind == cmd )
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
		if ( isdefined( kit( p.picks ) ) )
		{
			self.pers["bw_set_" + p.index] = p.picks;
			p.page = "packages";
			p.offset = 0;
		}
	}
	else if ( available( cmd ) && level.bw_defs[cmd].kind == p.kind )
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
		player thread watchKits();
		player thread watchObjectives();
		player thread watchPoint( "bomb_planted" );
		player thread watchPoint( "bomb_defused" );
		player thread watchPoint( "destroyed_killstreak" );
		player thread watchTeam( "joined_team" );
		player thread watchTeam( "joined_spectators" );
		if ( !player istestclient() )
		{
			player thread watchKey();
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
			self.bw_live = undefined;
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

botKit()
{
	if ( !getdvarint( "bots_play_killstreak" ) || isdefined( self.pers["bots"]["streak_specialist"] ) )
		return undefined;
	if ( !isdefined( self.pers["bw_roll"] ) )
		self.pers["bw_roll"] = randomint( 100 );
	if ( self.pers["bw_roll"] >= getdvarint( "bots_pointstreak_chance" ) )
		return undefined;
	if ( !isdefined( self.pers["bw_botset"] ) )
	{
		kind = "assault";
		r = randomint( 100 );
		if ( r < 40 )
			kind = "support";
		else if ( r < 62 && getdvarint( "scr_game_perks" ) )
			kind = "specialist";
		self.pers["bw_botset"] = self pickRewards( kind );
	}
	return kit( self.pers["bw_botset"] );
}

// Choose from bounded cost bands. A support bot can earn the last tier
// over several lives. Lower-skill assault bots favor attainable rewards.
pickRewards( kind )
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
			if ( d.kind != kind || !available( d.id ) )
				continue;
			if ( d.native != "" && !maps\mp\bots\_bot_script::bot_loadout_allows_killstreak( d.native, reasonable, allowOp ) )
				continue;
			if ( !allowOp && d.cost >= 15 )
				continue;
			if ( kind == "assault" )
			{
				if ( ( slot == 0 && d.cost > 4 ) || ( slot == 1 && ( d.cost < 5 || d.cost > 7 ) ) ||
					( slot == 2 && ( d.cost < 6 || ( low && d.cost > 9 ) ) ) )
					continue;
			}
			if ( kind == "support" && ( ( slot == 0 && d.cost > 5 ) ||
				( slot == 1 && ( d.cost < 5 || d.cost > 10 ) ) || ( slot == 2 && d.cost < 10 ) ) )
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
			return undefined;
		ids[slot] = choices[randomint( choices.size )];
	}
	return ids;
}

beginKit()
{
	self.bw_armor = undefined;
	self.bw_live = undefined;
	if ( !enabled() || !isdefined( self.team ) || self.team == "spectator" )
		return;
	self.pers["bw_team"] = self.team;
	if ( !isdefined( self.pers["bw_ready"] ) )
		self.pers["bw_ready"] = [];
	index = self scripts\mp\bw_arsenal::activeClass();
	set = undefined;
	if ( index >= 0 && isdefined( self.pers["bw_set_" + index] ) )
		set = kit( self.pers["bw_set_" + index] );
	else if ( self istestclient() && self is_bot() )
		set = self botKit();

	if ( !isdefined( set ) )
	{
		self.pers["bw_counter"] = undefined;
		return;
	}
	self.bw_live = set;
	// Never change the native playerdata unlocks, streak count, or earned items.
	self.killstreaks = [];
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
		foreach ( name in state.perks )
		{
			if ( !self _hasperk( name ) )
				self maps\mp\perks\_perks::givePerk( name );
		}
	}
	self notify( "bw_kit_monitor" );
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

watchObjectives()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "objective", kind );
		if ( kind == "captured" )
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
	victim.bw_armor = undefined;
	victim maps\mp\bots\_bw_intel::clear();
	victim resetLife();
	if ( isdefined( victim.useLastStandParams ) && isdefined( victim.lastStandParams ) )
	{
		attacker = victim.lastStandParams.attacker;
		cause = victim.lastStandParams.sMeansOfDeath;
		weapon = victim.lastStandParams.sWeapon;
	}
	if ( !isdefined( attacker ) || !isplayer( attacker ) || !isdefined( attacker.bw_live ) || attacker == victim ||
		isdefined( victim.switching_teams ) || ( level.teambased && victim.team == attacker.team ) ||
		!isdefined( weapon ) || weapon == "" || weapon == "none" || weapon == "nuke_mp" ||
		cause == "MOD_SUICIDE" || cause == "MOD_FALLING" || cause == "MOD_CRUSH" )
		return;

	if ( isKillstreakWeapon( weapon ) )
	{
		life = attacker.lifeId;
		if ( issubstr( weapon, "ac130_" ) )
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
	{
		state.direct++;
		if ( state.direct == 25 - state.bonus && ( !self istestclient() || getdvarint( "bots_loadout_allow_op" ) ) )
			self reward( "moab", state.direct );
	}

	if ( set.kind == "specialist" && state.points + state.bonus >= 8 )
		return;
	state.points++;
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

specialist( count )
{
	if ( !getdvarint( "scr_game_perks" ) )
		return;
	priority = [];
	foreach ( id in self.bw_live.ids )
		priority[priority.size] = id;
	foreach ( d in level.bw_defs )
	{
		if ( d.kind == "specialist" )
			priority[priority.size] = d.id;
	}
	state = self.pers["bw_counter"];
	foreach ( id in priority )
	{
		name = "specialty_" + id;
		if ( self _hasperk( name ) )
			continue;
		self maps\mp\perks\_perks::givePerk( name );
		state.perks[state.perks.size] = name;
		self notify( "bw_perk", id, count );
		if ( count < 8 )
		{
			if ( !self istestclient() )
				self iprintlnbold( "Specialist  +  " + level.bw_defs[id].label );
			break;
		}
	}
	if ( count == 8 && !self istestclient() )
		self iprintlnbold( "Specialist Bonus" );
}

reward( id, value )
{
	if ( !available( id ) || level.gameEnded )
		return;
	def = level.bw_defs[id];
	if ( def.native != "" )
	{
		self maps\mp\killstreaks\_killstreaks::tryGiveKillstreak( def.native, value );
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
			self iprintlnbold( def.label + " ready" );
	}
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

deploy()
{
	if ( !self ready() || !enabled() || !isReallyAlive( self ) || level.gameEnded ||
		self isUsingRemote() || self isEMPed() || self isUsingTurret() || !self isOnGround() ||
		isdefined( self.selectingLocation ) || ( level.inGracePeriod && getGametypeNumLives() ) || isdefined( self.bw_using ) ||
		isdefined( self.bw_panel ) || ( isdefined( self.menuopen ) && self.menuopen ) ||
		self isDefusing() || self isPlanting() || self isFlagCarrier() || self isBombCarrier() )
		return false;
	queue = self.pers["bw_ready"];
	entry = queue[queue.size - 1];
	id = entry.id;
	if ( !available( id ) || !isdefined( level.bw_defs[id].action ) )
		return false;
	self.bw_using = entry;
	ok = self [[ level.bw_defs[id].action ]]( id );
	self.bw_using = undefined;
	if ( !ok )
		return false;
	queue[queue.size - 1] = undefined;
	self.pers["bw_ready"] = queue;
	self notify( "bw_deployed", id );
	return true;
}

display()
{
	self endon( "disconnect" );
	while ( !level.gameEnded )
	{
		self updatePrompt();
		wait 0.25;
	}
	self hidePrompt();
}

hidePrompt()
{
	if ( isdefined( self.bw_prompt ) )
		self.bw_prompt destroy();
	self.bw_prompt = undefined;
	self.bw_lastPrompt = undefined;
}

updatePrompt()
{
	if ( !self ready() || !isReallyAlive( self ) || self.sessionstate != "playing" ||
		self isUsingRemote() || isdefined( self.bw_panel ) || isdefined( self.killcam ) && self.killcam ||
		( isdefined( self.menuopen ) && self.menuopen ) || level.gameEnded )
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
	hud.x = -20;
	hud.y = -114;
	hud.font = "objective";
	hud.fontscale = 1.35;
	hud.color = ( 0.85, 0.97, 0.55 );
	hud.hidewheninmenu = true;
	hud.archived = false;
	hud settext( "[{+actionslot 4}]   " + level.bw_defs[id].label );
	self.bw_prompt = hud;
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
		enemy thread maps\mp\gametypes\_damage::finishPlayerDamageWrapper( owner, owner, 100000, 0, "MOD_EXPLOSIVE", "nuke_mp", enemy.origin, (0,0,1), "none", 0, 0 );
	}
	level notify( "bw_moab_ended" );
}
