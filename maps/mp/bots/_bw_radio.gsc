// Route the tagged Osprey separately from the native Chopper Gunner.
// An accepted use still updates MW2's XP, challenges and statistics.
setup()
{
	replacefunc( maps\mp\killstreaks\_killstreaks::usedKillstreak, ::activated );
	replacefunc( maps\mp\killstreaks\_killstreaks::giveOwnedKillstreakItem, ::restoreSlot );
	level thread listeners();
}

listeners()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		if ( !player istestclient() )
			player thread nativeClock();
	}
}

// Stock clears its active slot after three seconds, including on longer
// variants. Observe starts without changing native dialogue or its priority.
nativeClock()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "playLeaderDialogOnPlayer" );
		begin = gettime();
		wait .05;
		if ( !isdefined( self.leaderDialogActive ) || self.leaderDialogActive == "" )
			continue;
		line = tolower( self.leaderDialogActive );
		duration = int( tablelookup( "mp/bw_radio_native.csv", 0, line, 1 ) );
		if ( duration > 2950 && duration <= 32000 )
			self.bw_nativeUntil = begin + duration + 100;
	}
}

// A queue shuffle or class change can expose the tagged seat again.
// Preserve the native weapon refresh. Only the original award announces
// the Osprey, never the temporary gunner identity or a repeated grant.
restoreSlot( skipDialog )
{
	previous = self.bw_resumeGunner;
	self.bw_resumeGunner = undefined;
	item = self.pers["killstreaks"][0];
	if ( !isdefined( item ) )
		return;
	weapon = maps\mp\killstreaks\_killstreaks::getKillstreakWeapon( item.streakName );
	self maps\mp\killstreaks\_killstreaks::giveKillstreakWeapon( weapon );
	if ( isdefined( previous ) && previous == item )
		return;
	if ( isdefined( item.bw_osprey ) || isdefined( skipDialog ) || level.inGracePeriod )
		return;
	self maps\mp\_utility::leaderDialogOnPlayer( item.streakName, "killstreak_earned" );
}

activated( name, grant )
{
	self playlocalsound( "weap_c4detpack_trigger_plr" );
	if ( grant )
		self thread [[ level.onXPEvent ]]( "killstreak_" + name );
	self thread maps\mp\gametypes\_missions::useHardpoint( name );
	stat = maps\mp\_awards::getKillstreakAwardRef( name );
	if ( isdefined( stat ) )
		self maps\mp\_utility::incPlayerStat( stat, 1 );

	// This callback precedes removal from the native queue. After the
	// shuffle, the next item may be an unmarked gunner on the same seat.
	if ( name == "helicopter_minigun" )
	{
		item = self.pers["killstreaks"][0];
		if ( isdefined( item ) && isdefined( item.bw_osprey ) )
		{
			// The same native slot can hold two different, already announced rewards.
			under = self.pers["killstreaks"][1];
			if ( isdefined( under ) && under.streakName == name && isdefined( under.earned ) && under.earned )
				self.bw_resumeGunner = under;
			self deployed( "osprey" );
			return;
		}
	}

	friend = self.team + "_friendly_" + name + "_inbound";
	hostile = self.team + "_enemy_" + name + "_inbound";
	callEnemy = maps\mp\killstreaks\_killstreaks::getKillstreakInformEnemy( name );
	if ( level.teamBased )
	{
		thread maps\mp\_utility::leaderDialog( friend, self.team );
		if ( callEnemy )
			thread maps\mp\_utility::leaderDialog( hostile, level.otherTeam[self.team] );
		return;
	}
	self thread maps\mp\_utility::leaderDialogOnPlayer( friend );
	if ( callEnemy )
	{
		excluded[0] = self;
		thread maps\mp\_utility::leaderDialog( hostile, undefined, undefined, excluded );
	}
}

earned( id )
{
	if ( !self istestclient() && ( id == "osprey" || level.bw_defs[id].native == "" ) )
		self schedule( "ready_" + id, 3, 330, 3450 );
}

deployed( id )
{
	if ( isdefined( self.bw_call ) && self.bw_call.event == "ready_" + id )
		self.bw_call = undefined;
	// A trap or a hidden support asset must not warn its intended target.
	warn = id != "trap" && id != "stealthhelo" && id != "ims" && id != "vest";
	force = id == "moab" || id == "hellstorm" || id == "mortar" || id == "napalm" || id == "strafe";
	foreach ( viewer in level.players )
	{
		if ( viewer istestclient() || ( viewer.team != "allies" && viewer.team != "axis" ) )
			continue;
		if ( viewer == self || ( level.teamBased && viewer.team == self.team ) )
			viewer schedule( "friendly_" + id, 1, 0, 1300 );
		else if ( warn )
			viewer schedule( "enemy_" + id, 2 + 2 * force, 0, 1450 );
	}
}

// A single pending line per listener bounds both the memory cost and
// the age of warnings. Queued stock calls take precedence over new starts.
occupied()
{
	return ( isdefined( self.bw_nativeUntil ) && gettime() < self.bw_nativeUntil ) ||
		( isdefined( self.leaderDialogActive ) && self.leaderDialogActive != "" ) ||
		( isdefined( self.leaderDialogQueue ) && self.leaderDialogQueue.size );
}

// Use MW2's receiving team, even when both players in FFA share a team.
// The installed IW3 zones bind their streak dialogue to the MW2 folders.
voicePrefix()
{
	team = self.pers["team"];
	if ( !isdefined( team ) || ( team != "allies" && team != "axis" ) || team != self.team ||
		self.sessionstate != "playing" || !isdefined( game["voice"][team] ) )
		return "";
	return tolower( game["voice"][team] );
}

validCall( packet )
{
	return !level.gameEnded && self.team == packet.team && self.pers["deaths"] == packet.life &&
		self voicePrefix() == packet.voice;
}

schedule( event, priority, delay, life )
{
	if ( level.gameEnded || level.splitscreen )
		return;
	voice = self voicePrefix();
	if ( voice == "" )
		return;
	alias = "bw_call_" + voice + event;
	now = gettime();
	if ( isdefined( self.bw_call ) && self validCall( self.bw_call ) && now < self.bw_call.limit && self.bw_call.priority > priority )
		return;
	if ( isdefined( self.bw_lastRadio ) && self.bw_lastRadio == alias && now < self.bw_lastTime + 4500 )
		return;

	// A deadline is only a latest start. Never cut playback at that deadline.
	clockKey = alias;
	if ( getsubstr( voice, 0, 4 ) == "iw3_" )
		clockKey = "bw_call_" + getsubstr( voice, 4 ) + event;
	duration = int( tablelookup( "mp/bw_radio.csv", 0, clockKey, 1 ) );
	if ( duration <= 0 || duration > 32000 )
		return;
	msg = spawnstruct();
	msg.duration = duration;
	msg.event = event;
	msg.voice = voice;
	msg.life = self.pers["deaths"];
	msg.line = alias;
	msg.priority = priority;
	msg.team = self.team;
	msg.begin = now + delay;
	msg.limit = now + life;
	// Let the owner hear the accepted use after an immediately spent reward.
	// Never extend the deadline for an enemy warning.
	if ( isdefined( self.bw_airing ) && getsubstr( event, 0, 9 ) == "friendly_" &&
		self.bw_airing.event == "ready_" + getsubstr( event, 9 ) )
		msg.limit = max( msg.limit, self.bw_lastTime + self.bw_airing.duration + 200 );
	self.bw_call = msg;
	if ( !isdefined( self.bw_radioBusy ) )
		self thread transmit();
}

transmit()
{
	self endon( "disconnect" );
	self.bw_radioBusy = true;
	while ( isdefined( self.bw_call ) && !level.gameEnded )
	{
		packet = self.bw_call;
		now = gettime();
		if ( now > packet.limit || !self validCall( packet ) )
		{
			self.bw_call = undefined;
			break;
		}
		if ( now < packet.begin || self occupied() )
		{
			wait .1;
			continue;
		}
		self.bw_call = undefined;
		self.bw_airing = packet;
		self.bw_lastRadio = packet.line;
		self.bw_lastTime = now;
		self.leaderDialogActive = packet.line;
		self playlocalsound( packet.line );
		self notify( "bw_radio", "bw_radio_" + packet.event );
		while ( gettime() < now + packet.duration + 50 )
		{
			wait .05;
			if ( self.team != packet.team || !self validCall( packet ) || self.leaderDialogActive != packet.line )
			{
				self stoplocalsound( packet.line );
				break;
			}
		}
		self.bw_airing = undefined;
		self releaseDialog( packet );
	}
	self.bw_call = undefined;
	self.bw_radioBusy = undefined;
}

// A native objective arriving during a line uses its normal queue. Hand
// control straight back at EOF without cutting either sentence in half.
releaseDialog( packet )
{
	if ( !isdefined( self.leaderDialogActive ) || self.leaderDialogActive != packet.line )
		return;
	self.leaderDialogActive = "";
	if ( !isdefined( self.leaderDialogQueue ) || !self.leaderDialogQueue.size )
		return;
	if ( self.team != packet.team || self.pers["team"] != packet.team )
	{
		self.leaderDialogQueue = [];
		self.leaderDialogGroups = [];
		return;
	}
	next = self.leaderDialogQueue[0];
	for ( i = 1; i < self.leaderDialogQueue.size; i++ )
		self.leaderDialogQueue[i - 1] = self.leaderDialogQueue[i];
	self.leaderDialogQueue[i - 1] = undefined;
	self thread maps\mp\_utility::playLeaderDialogOnPlayer( next, packet.team );
}
