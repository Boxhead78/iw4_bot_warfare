// Use the dedicated server's complete pool or a legacy rotation.
// An individual round or a side switch never reaches spawning_intermission.
#include maps\mp\bots\_bot_utility;

init()
{
	if ( getdvar( "bots_matchmaking" ) == "" )
		setdvar( "bots_matchmaking", 1 );
	if ( getdvar( "bots_lobby_seconds" ) == "" )
		setdvar( "bots_lobby_seconds", 60 );
	if ( !getdvarint( "bots_matchmaking" ) || getdvarint( "sv_randomMapRotation" ) ||
		getdvar( "sv_mapRotationCurrent" ) != "" || getdvarint( "party_host" ) )
		return;

	if ( getdvar( "bwl_pool" ) != "" && getdvar( "sv_maprotation" ) == "" )
		room = poolSchedule( getdvar( "bwl_plan" ) );
	else
		room = schedule( getdvar( "sv_maprotation" ) );
	if ( !isdefined( room ) )
		return;
	level.bw_room = room;
	room.duration = int( max( 12, min( 180, getdvarint( "bots_lobby_seconds" ) ) ) );
	room.active = false;
	room.admitted = [];
	room.voting = false;
	setdvar( "bwl_return", 0 );
	setdvar( "bwl_seat", 0 );
	loadMembers( room );
	replacefunc( maps\mp\gametypes\_gamelogic::timeLimitClock_Intermission, ::matchClock );
	level thread afterMatch( room );
	level thread joined( room );
}

// The native pool keeps the complete catalog and its play history in
// memory. Only the current pair and this ballot are passed to GSC.
// The third possible card is a blind server-side draw.
poolSchedule( plan )
{
	words = strtok( plan, " " );
	if ( words.size < 6 || words.size % 3 || words[0] != getdvar( "mapname" ) ||
		words[1] != getdvar( "g_gametype" ) || getdvar( "sv_maprotation" ) != "" )
		return undefined;
	room = spawnstruct();
	room.source = "";
	room.plan = plan;
	room.list = [];
	for ( i = 3; i < words.size; i += 3 )
	{
		name = words[i];
		mode = words[i + 1];
		kind = words[i + 2];
		if ( !validPair( name, mode ) || ( kind != "stock" && kind != "port" ) || name == words[0] )
			return undefined;
		entry = spawnstruct();
		entry.name = name;
		entry.mode = mode;
		entry.kind = kind;
		entry.capacity = getGoodMapAmount( name, true );
		room.list[room.list.size] = entry;
	}
	return room;
}

validPair( name, mode )
{
	modes = " war dm dom koth sab sd dd arena oneflag ctf gtnw ";
	if ( !issubstr( modes, " " + mode + " " ) ||
		name.size < 4 || name.size > 40 || getsubstr( name, 0, 3 ) != "mp_" )
		return false;
	for ( c = 3; c < name.size; c++ )
		if ( !issubstr( "abcdefghijklmnopqrstuvwxyz_0123456789", getsubstr( name, c, c + 1 ) ) )
			return false;
	return true;
}

// Compatibility path for servers with a short, hand-written stock rotation.
schedule( config )
{
	if ( config == "" )
		return undefined;
	words = strtok( config, " " );
	if ( words.size < 8 || words.size % 4 )
		return undefined;
	room = spawnstruct();
	room.maps = [];
	room.current = -1;
	for ( i = 0; i < words.size; i += 4 )
	{
		name = words[i + 3];
		mode = words[i + 1];
		if ( words[i] != "gametype" || words[i + 2] != "map" || !validPair( name, mode ) )
			return undefined;

		entry = spawnstruct();
		entry.name = name;
		entry.mode = mode;
		entry.id = room.maps.size;
		entry.capacity = getGoodMapAmount( name, true );
		if ( name == getdvar( "mapname" ) && mode == getdvar( "g_gametype" ) )
			room.current = entry.id;
		room.maps[entry.id] = entry;
	}
	if ( room.current < 0 )
		return undefined;
	room.source = config;
	return room;
}

queue( room )
{
	left = [];
	seen = [];
	current = room.maps[room.current].name;
	seen[current] = true;
	if ( getdvar( "bwl_next" ) == current + "/" + room.maps[room.current].mode && getdvar( "bwl_left" ) != "" )
	{
		foreach ( number in strtok( getdvar( "bwl_left" ), " " ) )
		{
			i = int( number );
			if ( i < 0 || i >= room.maps.size || isdefined( seen[room.maps[i].name] ) )
				continue;
			seen[room.maps[i].name] = true;
			left[left.size] = room.maps[i];
		}
	}
	// Give any unplayed maps the first places when refilling the ballot.
	if ( left.size < 3 )
	{
		for ( n = 1; n < room.maps.size; n++ )
		{
			entry = room.maps[(room.current + n) % room.maps.size];
			if ( isdefined( seen[entry.name] ) )
				continue;
			seen[entry.name] = true;
			left[left.size] = entry;
		}
	}
	room.list = left;
}

afterMatch( room )
{
	level waittill( "spawning_intermission" );
	if ( !level.gameEnded || !level.intermission || !getdvarint( "bots_matchmaking" ) ||
		getdvar( "sv_maprotation" ) != room.source || getdvar( "sv_mapRotationCurrent" ) != "" ||
		getdvarint( "sv_randomMapRotation" ) || getdvarint( "party_host" ) )
		return;
	if ( !isdefined( room.plan ) )
		queue( room );
	else if ( room.plan != getdvar( "bwl_plan" ) || getdvar( "bwl_pick" ) != "" )
		return;
	if ( room.list.size < 1 )
		return;
	room.savedTimer = getdvar( "scr_intermissionTime" );
	setdvar( "scr_intermissionTime", room.duration );
	level waittill( "exitLevel_called" );
	setdvar( "scr_intermissionTime", room.savedTimer );
}

matchClock( seconds )
{
	setgameendtime( gettime() + int( seconds * 1000 ) );
	room = level.bw_room;
	if ( isdefined( room.savedTimer ) )
	{
		setdvar( "scr_intermissionTime", room.savedTimer );
		if ( seconds >= 10 )
			level thread intermission( room, int( seconds ) );
	}

	if ( seconds > 10 )
		wait ( seconds - 10 );
	sound = spawn( "script_origin", (0,0,0) );
	sound hide();
	for ( i = 0; i < 10; i++ )
	{
		sound playsound( "ui_mp_timer_countdown" );
		wait 1;
	}
}

isPort( room, next )
{
	list = getdvar( "bots_before_usermap" );
	if ( list == "" ) return false;
	previous = room.maps[(next.id + room.maps.size - 1) % room.maps.size].name;
	return issubstr( " " + list + " ", " " + previous + " " );
}

selectMap( room )
{
	room.voting = false;
	// Keep the last screen useful if an administrator takes over the
	// rotation mid-vote. Only the server may choose another destination.
	room.winner = undefined;
	winner = 0;
	votes = -1;
	tied = 0;
	for ( i = 0; i < 3; i++ )
	{
		if ( i >= room.list.size || room.votes[i] < votes )
			continue;
		if ( room.votes[i] > votes )
		{
			votes = room.votes[i];
			tied = 0;
		}
		tied++;
		if ( randomint( tied ) == 0 )
			winner = i;
	}
	if ( votes <= 0 ) winner = 0;
	if ( winner == 2 ) winner = 2 + randomint( room.list.size - 2 );
	choice = room.list[winner];
	if ( getdvar( "sv_maprotation" ) != room.source || getdvar( "sv_mapRotationCurrent" ) != "" ||
		getdvarint( "sv_randomMapRotation" ) || getdvar( "sv_nextMap" ) == "map_restart" )
		return;
	if ( isdefined( room.plan ) )
	{
		if ( room.plan != getdvar( "bwl_plan" ) || getdvar( "bwl_pick" ) != "" ) return;
		room.winner = choice;
		room.port = choice.kind == "port";
		setdvar( "bwl_pick", choice.name + " " + choice.mode + " " + choice.kind );
		return;
	}
	// Never interpolate client messages into a command or a rotation.
	// Use a single pair validated from this server's startup rotation.
	room.winner = choice;
	room.port = isPort( room, choice );
	order = "";
	for ( j = 0; j < room.list.size; j++ )
	{
		k = ( j + 2 ) % room.list.size;
		if ( k != winner )
			order += room.list[k].id + " ";
	}
	setdvar( "bwl_left", order );
	setdvar( "bwl_next", choice.name + "/" + choice.mode );
	setdvar( "sv_mapRotationCurrent", "gametype " + choice.mode + " map " + choice.name );
}


// The first two test clients already satisfy the PC team check. Carry a
// count, never identities, across this transition only. A map restart,
// halftime or S&D side switch cannot consume it twice.
rememberTravelers()
{
	count = 0;
	foreach ( player in level.players )
	{
		if ( isdefined( player ) && !player istestclient() && isdefined( player.team ) &&
			( player.team == "allies" || player.team == "axis" ) )
			count++;
	}
	setdvar( "bwl_travelers", count );
}

// The PC team check can be waiting already when the bots finish their
// first-frame initialization. Install the one-map wait before that check.
prepareTravelers()
{
	maps\mp\bots\_bw_turnover::prepareRound();
	count = getdvarint( "bwl_travelers" );
	if ( count <= 0 )
		return;
	setdvar( "bwl_travelers", 0 );
	destination = getdvar( "bwl_members_for" );
	if ( destination != getdvar( "mapname" ) + "/" + getdvar( "g_gametype" ) ||
		!getdvarint( "bots_matchmaking" ) || getdvarint( "sv_randomMapRotation" ) ||
		getdvarint( "party_host" ) || getdvar( "bots_main" ) == "0" )
		return;
	level.bw_travelers = min( 18, count );
	level.bw_holdUntil = gettime() + 90000;
	replacefunc( maps\mp\gametypes\_gamelogic::matchStartTimerPC, ::waitForTravelers );
}

waitForTravelers()
{
	// Cold starts on large ports can take over a minute. End the wait
	// immediately once the returning players have spawned.
	seconds = max( level.prematchPeriod, 90 );
	countdown = max( level.prematchPeriodEnd, 3 );
	thread maps\mp\gametypes\_gamelogic::matchStartTimer( "waiting_for_teams", seconds + countdown );
	deadline = gettime() + seconds * 1000;
	if ( isdefined( level.bw_holdUntil ) ) level.bw_holdUntil = deadline;
	while ( !level.gameEnded && gettime() < deadline )
	{
		ready = 0;
		foreach ( player in level.players )
		{
			if ( isdefined( player ) && !player istestclient() && isdefined( player.sessionstate ) &&
				player.sessionstate == "playing" && isalive( player ) )
				ready++;
		}
		if ( ready >= level.bw_travelers )
			break;
		wait 0.1;
	}
	if ( level.gameEnded )
		return;
	level.bw_holdUntil = undefined;
	left = ( deadline - gettime() ) / 1000.0;
	if ( left > 0.2 )
		maps\mp\gametypes\_gamelogic::waitForPlayers( left );
	maps\mp\gametypes\_gamelogic::matchStartTimer( "match_starting_in", countdown );
}

// Private, one-transition tickets carry only test client settings. The
// native name list remains the sole authority for the displayed identity.
loadMembers( room )
{
	room.members = [];
	room.head = 0;
	destination = getdvar( "bwl_members_for" );
	setdvar( "bwl_members_for", "" );
	stored = getdvar( "bwl_strength" );
	setdvar( "bwl_strength", "" );
	maps\mp\bots\_bw_roster::load( room, destination == getdvar( "mapname" ) + "/" + getdvar( "g_gametype" ) );
	if ( destination != getdvar( "mapname" ) + "/" + getdvar( "g_gametype" ) ) return;
	if ( stored != "" && maps\mp\bots\_bw_balance::enabled() )
	{
		rolls = strtok( stored, "," );
		if ( rolls.size == 2 && int( rolls[0] ) >= 0 && int( rolls[0] ) < 100 &&
			( rolls[1] == "0" || rolls[1] == "1" ) )
		{
			room.balancePlan = spawnstruct();
			room.balancePlan.roll = int( rolls[0] );
			room.balancePlan.issued = int( rolls[1] );
		}
	}
	used = [];
	for ( i = 0; i < 18; i++ )
	{
		row = getdvar( "bwl_member" + i );
		setdvar( "bwl_member" + i, "" );
		if ( row == "" || row.size > 144 ) continue;
		fields = strtok( row, "," );
		if ( fields.size != 12 && fields.size != 14 ) continue;
		if ( fields.size == 14 && ( !maps\mp\bots\_bw_balance::validSkill( int( fields[12] ) ) ||
			int( fields[13] ) < 0 || int( fields[13] ) > 99 ) ) continue;
		id = int( fields[0] );
		if ( id < 1 || id > 100000 || isdefined( used[id] ) ) continue;
		ok = true;
		for ( f = 1; f < 10; f++ )
		{
			limit = 99;
			if ( f == 1 ) limit = 5652500;
			if ( f == 2 ) limit = 11;
			if ( int( fields[f] ) < 0 || int( fields[f] ) > limit )
				ok = false;
		}
		if ( !ok ) continue;
		used[id] = true;
		room.members[room.members.size] = fields;
	}
}

isMember()
{
	return self istestclient() && isdefined( self.bwl_id ) &&
		isdefined( self.pers[ "isBotWarfare" ] ) && self.pers[ "isBotWarfare" ];
}

remember()
{
	if ( !self isMember() ) return;
	self.bwl_style = self.pers["bots"]["personality"];
	// Entity fields disappear on a round restart. Save only the seat and
	// length of stay beside the personality retained by the existing bot.
	self.pers["bots"]["matchSeat"] = self.bwl_id;
	self.pers["bots"]["matchStay"] = self.bwl_age;
}

resumeRound()
{
	// A side switch is still the same match. Never consume a ticket or
	// reapply a starting rank to a player who has already earned XP.
	if ( isdefined( self.bwl_id ) || !isdefined( self.pers["bots"] ) ||
		!isdefined( self.pers["bots"]["matchSeat"] ) || !isdefined( self.pers["bots"]["matchStay"] ) ||
		!isdefined( self.pers["bots"]["personality"] ) )
		return;
	self.bwl_id = self.pers["bots"]["matchSeat"];
	self.bwl_age = self.pers["bots"]["matchStay"];
	self.bwl_style = self.pers["bots"]["personality"];
}

storeMembers( room )
{
	n = 0;
	maps\mp\bots\_bw_roster::save( room );
	foreach ( player in room.travelling )
	{
		if ( !isdefined( player ) || !player isMember() || !isdefined( player.bwl_id ) || player.bwl_id < 1 ||
			!isdefined( player.bwl_style ) || n >= 18 )
			continue;
		p = player.bwl_style;
		serial = player.bwl_id + "," + player getplayerdata( "experience" ) + "," + player getplayerdata( "prestige" ) +
			"," + int( min( 99, player.bwl_age + 1 ) ) + "," + p.roll + "," + p.weapon_roll + "," + p.trait_roll +
			"," + p.class_roll + "," + p.class_fallback_roll + "," + p.class_loadout_roll;
		serial += "," + player getplayerdata( "cardTitle" ) + "," + player getplayerdata( "cardIcon" );
		slot = player maps\mp\bots\_bw_balance::band();
		if ( slot && isdefined( room.nextPlan ) && isdefined( player.pers["bots"]["human_aim"].roll ) )
		{
			packet = maps\mp\bots\_bw_balance::packSkill( slot, player.pers["bots"]["skill"]["init_react_time"] );
			serial += "," + packet + "," + player.pers["bots"]["human_aim"].roll;
		}
		setdvar( "bwl_member" + n, serial );
		n++;
	}
	for ( i = n; i < 18; i++ )
		setdvar( "bwl_member" + i, "" );
	rememberTravelers();
	if ( isdefined( room.nextPlan ) )
		setdvar( "bwl_strength", room.nextPlan.roll + "," + int( room.nextPlan.issued ) );
	setdvar( "bwl_members_for", room.winner.name + "/" + room.winner.mode );
}

// No wait between requesting a particular name and addtestclient().
reserve()
{
	if ( !isdefined( level.bw_room ) ) return undefined;
	setdvar( "bwl_return", 0 );
	setdvar( "bwl_seat", 0 );
	room = level.bw_room;
	if ( room.active || room.head >= room.members.size ) return undefined;
	claim = room.members[room.head];
	setdvar( "bwl_return", int( claim[0] ) );
	return claim;
}

assigned( claim )
{
	if ( !isdefined( level.bw_room ) || !self istestclient() ) return;
	self.bwl_id = getdvarint( "bwl_seat" );
	self.bwl_age = 0;
	if ( level.bw_room.active )
	{
		if ( isdefined( level.bw_room.offer ) ) self.bwl_offer = level.bw_room.offer;
		return;
	}
	if ( !isdefined( claim ) )
	{
		self maps\mp\bots\_bw_roster::extraSeat( level.bw_room );
		return;
	}
	level.bw_room.head++;
	if ( int( claim[0] ) != self.bwl_id ) return;
	self.bwl_age = int( claim[3] );
	self.bwl_identity = claim;
	self maps\mp\bots\_bw_roster::claim( level.bw_room );
}

restoreStyle( p )
{
	if ( !isdefined( self.bwl_identity ) || !self isMember() ) return;
	data = self.bwl_identity;
	p.roll = int( data[4] );
	p.weapon_roll = int( data[5] );
	p.trait_roll = int( data[6] );
	p.class_roll = int( data[7] );
	p.class_fallback_roll = int( data[8] );
	p.class_loadout_roll = int( data[9] );
}


// The ballots belong to the connected entities. Leaving removes a vote
// immediately. A replacement has its own reaction time and preferences.
preference( entry, p )
{
	weight = 9 + randomint( 12 );
	push = p.combat_class == "knife_runner" || p.archetype == "entry_frg" || p.class_roll < 22;
	ranged = p.weapon_roll >= 76 || p.combat_class == "sniper";
	objective = p.trait_roll < 60;
	if ( entry.capacity <= 8 && push ) weight += 17;
	if ( entry.capacity >= 14 && ranged ) weight += 15;
	if ( entry.capacity <= 8 && ranged ) weight -= 5;
	if ( entry.mode == "war" || entry.mode == "dm" )
	{
		if ( !objective ) weight += 10;
	}
	else if ( objective )
		weight += 8;
	if ( ( entry.mode == "sd" || entry.mode == "arena" ) && push ) weight -= 6;
	if ( entry.mode == getdvar( "g_gametype" ) && p.roll >= 20 ) weight -= 4;
	if ( ( entry.name.size * 31 + p.weapon_roll + p.trait_roll ) % 11 < 2 ) weight += 6;
	return int( max( 2, weight ) );
}

think( room, elapsed )
{
	if ( !isdefined( self.bwl_time ) )
	{
		if ( !isdefined( self.bwl_style ) || elapsed >= room.ballotEnd - 1 ) return;
		delay = int( max( 1, ( room.ballotEnd - elapsed ) * 0.75 ) );
		self.bwl_time = elapsed + 1 + randomint( delay );
		if ( randomint( 100 ) < 24 ) self.bwl_time = room.duration;
		if ( elapsed == 0 && room.present > 3 && room.lastFill >= 4 )
			self maps\mp\bots\_bw_roster::scheduleExit( room );
	}
	if ( isdefined( self.bwl_exit ) && self.bwl_exit <= elapsed && room.departed < room.budget &&
		elapsed >= room.canLeave && elapsed + 2 <= room.lastFill && room.nextFill <= room.lastFill &&
		gettime() <= room.cutoff - 5000 )
	{
		if ( self maps\mp\bots\_bw_roster::leave( room, elapsed ) ) return;
	}
	if ( elapsed < self.bwl_time ) return;
	self.bwl_time = room.duration;
	p = self.bwl_style;
	one = preference( room.list[0], p );
	two = 0;
	if ( room.list.size >= 2 ) two = preference( room.list[1], p );
	other = 0;
	if ( room.list.size >= 3 ) other = 4 + randomint( 8 );
	r = randomint( one + two + other );
	self.bwl_vote = 0;
	if ( r >= one ) self.bwl_vote = 1;
	if ( r >= one + two ) self.bwl_vote = 2;
}

// Only shorten voting if a possible winner needs more players. Allow one
// admission per second, plus two retry ticks, before the usual 00:08 limit.
// The ballot includes the hidden random pick, even on a native pool.
ballotEnd( room )
{
	largest = room.present;
	foreach ( entry in room.list )
		largest = max( largest, maps\mp\bots\_bw_roster::target( entry, room.humans ) );
	if ( largest <= room.present ) return room.lock;
	return int( max( int( room.duration / 2 ), room.lastFill - ( largest - room.present ) - 1 ) );
}

fill( room, elapsed )
{
	// The last request is allowed at 00:08. A delayed or blocked opening
	// never carries into the final five seconds. Real connections still win.
	if ( elapsed > room.lastFill || gettime() > room.cutoff - 3000 ||
		!isdefined( level.players ) || ( !isdefined( room.winner ) && !room.openings.size ) ) return;
	present = 0;
	humans = 0;
	active = 0;
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) ) continue;
		if ( player isMember() ) present++;
		else if ( !player istestclient() )
		{
			humans++;
			if ( isdefined( player.team ) && ( player.team == "axis" || player.team == "allies" ) ) active++;
		}
	}
	if ( getdvarint( "bots_manage_fill_spec" ) ) active = humans;
	if ( !active && getdvarint( "bots_manage_fill_watchplayers" ) ) return;
	if ( level.players.size >= getdvarint( "sv_maxclients" ) ) return;
	if ( isdefined( room.winner ) )
	{
		// Include real late joins, not the player count from the previous
		// match. Admit only actual test clients, never placeholder rows.
		goal = maps\mp\bots\_bw_roster::target( room.winner, active );
		room.vacancies = int( max( 0, goal - present ) );
		if ( !room.vacancies ) return;
	}
	else if ( present >= room.present || ( room.humans < humans && present + humans >= room.present + room.humans ) ) return;
	for ( i = 0; i < room.openings.size; i++ )
	{
		if ( room.openings[i] > elapsed ) continue;
		if ( isdefined( room.pairOffers[i] ) ) room.offer = room.pairOffers[i];
		// At capacity a disconnected seat can still belong to IW4 for a
		// few seconds. Consume a reservation only after an accepted join.
		if ( level maps\mp\bots\_bot::add_bot() )
			room.openings[i] = room.duration;
		room.offer = undefined;
		return;
	}
	if ( isdefined( room.winner ) ) level maps\mp\bots\_bot::add_bot();
}

count( room )
{
	room.votes = [];
	for ( n = 0; n < 3; n++ )
		room.votes[n] = 0;
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || !isdefined( player.bwl_vote ) ) continue;
		room.votes[player.bwl_vote]++;
	}
}

ballot( room )
{
	self endon( "disconnect" );
	level endon( "exitLevel_called" );
	for ( ;; )
	{
		self waittill( "bwl_ballot", n );
		if ( self istestclient() || !room.active || !room.voting || gettime() >= room.cutoff ||
			self.sessionstate != "intermission" || !isdefined( n ) || n < 0 || n >= 3 )
			continue;
		if ( n >= room.list.size || ( isdefined( self.bwl_vote ) && self.bwl_vote == n ) ) continue;
		self.bwl_vote = n;
		count( room );
		refresh( room );
	}
}


// Track connections, never changes to a row, name, rank, team or seat.
// Round restarts and the next level populate their own silent baseline.
presence( room, arriving )
{
	level endon( "exitLevel_called" );
	if ( isdefined( self.bwl_seen ) ) return;
	self.bwl_seen = true;
	slot = self getentitynumber();
	room.admitted[slot] = true;
	if ( arriving && room.active )
		announceChange( room, "mp_player_join", self getentitynumber() );
	self waittill( "disconnect" );
	room.admitted[slot] = undefined;
	if ( room.active )
		announceChange( room, "mp_player_leave", slot );
}

// Transport slots also include clients still loading a level. Match
// the scoreboard slots to the actual connection callbacks instead.
admittedSlots( room )
{
	seats = "";
	for ( slot = 0; slot < 18; slot++ )
	{
		if ( isdefined( room.admitted[slot] ) ) seats += "1";
		else seats += "0";
	}
	return seats;
}

announceChange( room, cue, slot )
{
	if ( !room.active || gettime() >= room.endTime ) return;
	seats = admittedSlots( room );
	foreach ( listener in level.players )
	{
		if ( !isdefined( listener ) || listener getentitynumber() == slot || listener istestclient() ||
			!isdefined( listener.bwl_hearing ) )
			continue;
		listener setclientdvar( "bwl_slots", seats );
		listener thread playChange( room, cue );
	}
}

playChange( room, cue )
{
	self endon( "disconnect" );
	level endon( "exitLevel_called" );
	// Keep simultaneous changes distinct on MW2's shared UI channel.
	now = gettime();
	due = now;
	if ( isdefined( self.bwl_nextSound ) )
		due = max( now, self.bwl_nextSound );
	self.bwl_nextSound = due + 300;
	if ( due > now ) wait ( ( due - now ) / 1000.0 );
	if ( room.active && gettime() < room.endTime )
		self playlocalsound( cue );
}

// The normal round result and final replay have already finished. Leave
// connection and profile transfer to the normal next-map join sequence.
joined( room )
{
	level endon( "exitLevel_called" );
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread presence( room, true );
		if ( player istestclient() )
		{
			player resumeRound();
			if ( room.active ) player maps\mp\bots\_bw_roster::arrival( room );
			continue;
		}
		player maps\mp\bots\_bw_roster::begin();
		player thread maps\mp\bots\_bw_roster::selectSide( room );
		player setclientdvars( "bwl_active", 0, "bwl_open", 0, "bwl_mapnext", "", "bwl_modenext", "" );
		if ( room.active )
		{
			player.bwl_arrived = true;
			player thread openRoom( room );
		}
	}
}

openRoom( room )
{
	self endon( "disconnect" );
	level endon( "exitLevel_called" );
	if ( self istestclient() || isdefined( self.bwl_shown ) ) return;
	self.bwl_shown = true;
	while ( self.sessionstate != "intermission" )
		wait 0.1;
	second = room.list[0];
	if ( room.list.size > 1 ) second = room.list[1];
	// Never carry localized captions across successive lobbies, including a
	// direct join after voting has already closed. The native menu publishes
	// the new mode caption after resolving the map name on its frame loop.
	self setclientdvars( "bwl_mapnext", "", "bwl_modenext", "", "bwl_locationnext", "", "bwl_gamenext", "" );
	self setclientdvars( "bwl_locked", int( !room.voting ), "bwl_report", int( !isdefined( self.bwl_arrived ) ),
		"bwl_people", "", "bwl_teams", 0, "bwl_phase", "vote" );
	self setclientdvars( "bwl_mapa", room.list[0].name, "bwl_modea", room.list[0].mode,
		"bwl_mapb", second.name, "bwl_modeb", second.mode, "bwl_cap", getdvarint( "sv_maxclients" ),
		"bwl_options", int( min( 3, room.list.size ) ), "bwl_slots", admittedSlots( room ), "bwl_active", 1, "bwa_connected", 0 );
	self thread quietView( room );
	self.bwl_hearing = true;
	self thread ballot( room );
	self publish( room );
}

// Static CreateFX loops keep playing even after ambientStop. Once the
// full-screen menu has opened, move only the inactive intermission
// listener out of their range. The next spawn supplies a new view.
quietView( room )
{
	self endon( "disconnect" );
	level endon( "exitLevel_called" );
	wait 0.4;
	if ( !level.gameEnded || !level.intermission || !room.active || !isdefined( self.bwl_shown ) ||
		self istestclient() || self.sessionstate != "intermission" ) return;
	origin = self.origin;
	height = 24000;
	if ( origin[2] > 12000 ) height = -24000;
	self setorigin( ( origin[0], origin[1], height ) );
}

matchTime( remaining )
{
	minutes = int( remaining / 60 );
	seconds = remaining - minutes * 60;
	if ( seconds < 10 ) return "0" + minutes + ":0" + seconds;
	return "0" + minutes + ":" + seconds;
}

publish( room )
{
	vote = -1;
	if ( isdefined( self.bwl_vote ) ) vote = self.bwl_vote;
	if ( isdefined( room.people ) && ( !isdefined( self.bwl_people ) || self.bwl_people != room.people ) )
	{
		self.bwl_people = room.people;
		self setclientdvar( "bwl_people", room.people );
	}
	self setclientdvars( "bwl_teams", int( room.teamBased ), "bwl_phase", maps\mp\bots\_bw_roster::phase( room ) );
	self setclientdvars( "bwl_seconds", room.remaining, "bwl_timer", matchTime( room.remaining ), "bwl_mine", vote,
		"bwl_a", room.votes[0], "bwl_b", room.votes[1], "bwl_c", room.votes[2],
		"bwl_locked", int( !room.voting ) );
	if ( !room.voting )
	{
		if ( isdefined( room.winner ) )
			self setclientdvars( "bwl_mapnext", room.winner.name, "bwl_modenext", room.winner.mode );
		else
			self setclientdvars( "bwl_mapnext", "", "bwl_modenext", "" );
	}
}

refresh( room )
{
	room.people = maps\mp\bots\_bw_roster::packet( room );
	foreach ( player in level.players )
		if ( isdefined( player ) && !player istestclient() && isdefined( player.bwl_shown ) )
			player publish( room );
}

intermission( room, duration )
{
	level endon( "exitLevel_called" );
	ambientstop( 0.4 );
	room.active = true;
	room.duration = duration;
	room.lock = duration - 5;
	start = gettime();
	room.cutoff = start + room.lock * 1000;
	room.endTime = start + duration * 1000;
	room.lastFill = room.lock - 3;
	room.nextFill = 0;
	room.remaining = duration;
	room.voting = true;
	room.openings = [];
	room.present = 0;
	room.humans = 0;
	room.departed = 0;
	room.canLeave = 2;
	count( room );
	foreach ( player in level.players )
	{
		player thread presence( room, false );
		if ( player isMember() ) room.present++;
		else if ( !player istestclient() ) room.humans++;
	}
	room.budget = int( room.present * 0.34 );
	room.ballotEnd = ballotEnd( room );
	maps\mp\bots\_bw_roster::prepare( room );
	room.people = maps\mp\bots\_bw_roster::packet( room );
	foreach ( player in level.players )
		if ( isdefined( player ) && !player istestclient() ) player thread openRoom( room );
	maps\mp\bots\_bw_balance::prepare( room );
	for ( tick = 0; tick < duration; tick++ )
	{
		room.remaining = duration - tick;
		if ( tick == room.ballotEnd )
		{
			count( room );
			selectMap( room );
		}
		if ( tick == room.lock )
		{
			room.openings = [];
			if ( isdefined( room.winner ) )
			{
				maps\mp\bots\_bw_roster::plan( room );
				storeMembers( room );
			}
			// Adaptive fills belong to the destination map. Keep an explicit
			// count only for a server using a manual roster.
			mode = getdvarint( "bots_manage_fill_mode" );
			if ( mode == 2 || mode == 3 || mode == 5 )
				setdvar( "bots_manage_add", 0 );
			else if ( isdefined( room.travelling ) )
				setdvar( "bots_manage_add", room.travelling.size );
			else
				setdvar( "bots_manage_add", getBotArray().size );
		}
		if ( room.voting )
		{
			clients = level.players;
			foreach ( player in clients )
				if ( isdefined( player ) && player isMember() )
					player think( room, tick );
			count( room );
		}
		if ( room.voting || isdefined( room.winner ) ) fill( room, tick );
		refresh( room );
		wait 1;
	}
	if ( isdefined( room.winner ) )
		rememberTravelers();
	room.active = false;
}
