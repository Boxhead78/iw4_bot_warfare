// Route the tagged Osprey separately from the native Chopper Gunner.
// An accepted use still updates MW2's XP, challenges and statistics.
setup()
{
	replacefunc( maps\mp\killstreaks\_killstreaks::usedKillstreak, ::activated );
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
		self schedule( "bw_radio_ready_" + id, 3, 330, 3450 );
}

deployed( id )
{
	// A trap or a hidden support asset must not warn its intended target.
	warn = id != "trap" && id != "stealthhelo" && id != "ims" && id != "vest";
	force = id == "moab" || id == "hellstorm" || id == "mortar" || id == "napalm" || id == "strafe";
	foreach ( viewer in level.players )
	{
		if ( viewer istestclient() || ( viewer.team != "allies" && viewer.team != "axis" ) )
			continue;
		if ( viewer == self || ( level.teamBased && viewer.team == self.team ) )
			viewer schedule( "bw_radio_friendly_" + id, 1, 0, 1300 );
		else if ( warn )
			viewer schedule( "bw_radio_enemy_" + id, 2 + 2 * force, 0, 1450 );
	}
}

// A single pending line per listener bounds both the memory cost and
// the age of warnings. An objective call always has the floor.
occupied()
{
	return ( isdefined( self.leaderDialogActive ) && self.leaderDialogActive != "" ) ||
		( isdefined( self.leaderDialogQueue ) && self.leaderDialogQueue.size );
}

schedule( alias, priority, delay, life )
{
	if ( level.gameEnded || level.splitscreen )
		return;
	now = gettime();
	if ( isdefined( self.bw_call ) && now < self.bw_call.limit && self.bw_call.priority > priority )
		return;
	if ( isdefined( self.bw_lastRadio ) && self.bw_lastRadio == alias && now < self.bw_lastTime + 4500 )
		return;

	msg = spawnstruct();
	msg.line = alias;
	msg.priority = priority;
	msg.team = self.team;
	msg.begin = now + delay;
	msg.limit = now + life;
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
		if ( now > packet.limit || self.team != packet.team )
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
		self.bw_lastRadio = packet.line;
		self.bw_lastTime = now;
		self playlocalsound( packet.line );
		self notify( "bw_radio", packet.line );
		while ( gettime() < now + 2030 )
		{
			wait .05;
			if ( level.gameEnded || self.team != packet.team || self occupied() )
			{
				self stoplocalsound( packet.line );
				break;
			}
		}
	}
	self.bw_call = undefined;
	self.bw_radioBusy = undefined;
}
