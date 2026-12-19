// Empty LAN test server only. Exercises real Bot Warfare movement from the
// game's spawn points without teleportation, damage or competing objectives.
#include maps\mp\bots\_bot_utility;

beginStep()
{
	if ( !isdefined( self.bw_walking ) || !self.bw_walking )
		return;
	self.bw_link_from = self.bot.last_next_wp;
	self.bw_link_to = self.bot.next_wp;
	self.bw_link_origin = self.origin;
	self.bw_link_time = gettime();
	if ( !isdefined( self.bw_first_route ) && isdefined( self.bot.astar ) && self.bot.astar.size > 1 )
	{
		// Record only the initial route. Replanning a failed segment cannot
		// buy another time extension by walking around in circles.
		route = 0;
		prev = self.origin;
		for ( i = self.bot.astar.size - 1; i >= 0; i-- )
		{
			point = level.waypoints[ self.bot.astar[ i ] ].origin;
			route += distance( prev, point );
			prev = point;
		}
		self.bw_first_route = route;
	}
}

endStep( result )
{
	if ( !isdefined( self.bw_link_time ) || !self.bw_walking )
		return;

	if ( isdefined( self.bw_pair ) && isdefined( self.bw_pair.start ) && result != "ok" )
		self.bw_pair.failed = result;
	row = self getentitynumber() + "|" + self.bw_link_from + "|" + self.bw_link_to + "|" + result;
	row += "|" + ( gettime() - self.bw_link_time ) + "|" + self.bw_link_origin + "|" + self.origin;
	scripts\mp\bw_observer::emit( "link", row );
	self.bw_link_time = undefined;
}

init()
{
	if ( !getdvarint( "bw_walk_test" ) || !getdvarint( "sv_lanonly" ) || getdvar( "sv_hostname" ) != "Private test" )
		return;

	level thread routeQueue();
}

routeQueue()
{
	level endon( "game_ended" );
	wait 11;
	foreach ( player in level.players )
	{
		if ( !player is_bot() )
			return;
	}
	path = "scriptdata/walk.txt";
	if ( getdvarint( "bw_walk_queue" ) )
		path = "scriptdata/bw_walk_queue.txt";
	input = fileread( path );
	level.bw_routes = strtok( input, ";" );
	level.bw_next = 0;
	level.bw_finished = 0;
	if ( getdvarint( "bw_exit_test" ) )
	{
		level.bw_original_spawn = level.getSpawnPoint;
		level.getSpawnPoint = ::spawnOrder;
	}
	scripts\mp\bw_observer::emit( "walk_count", level.bw_routes.size );
	foreach ( player in level.players )
	{
		if ( player is_bot() )
			player thread visit();
		wait 0.05;
	}

	while ( level.bw_finished < level.bw_routes.size )
		wait 0.5;
	scripts\mp\bw_observer::emit( "walk_done", level.bw_finished );
}

// Dedicated spawn fixture. Supply a start *before* an ordinary respawn.
// The engine spawns the player, applies collision and drops them to the
// floor. No position change is available to the walker after that.
spawnOrder()
{
	if ( isdefined( self.bw_pad ) )
		return self.bw_pad;
	return self [[ level.bw_original_spawn ]]();
}

exitTest( label, pad, radius )
{
	fields = strtok( label, "_" );
	goal = level.waypoints[ int( fields[ 1 ] ) ].origin;
	self.bw_pad = spawn( "script_origin", pad );
	self.bw_pad.angles = vectortoangles( goal - pad );
	self.bw_pad placeSpawnpoint();
	drop = self.bw_pad.origin;
	self suicide();
	self waittill( "spawned_player" );
	at = self.origin;
	self.bw_pad delete();
	self.bw_pad = undefined;
	wait 0.3;
	start = gettime();
	result = "wrong_start";
	// Authored positions on raised ground can drop more than 128 units.
	// Compare with the actual engine placement and record both positions.
	if ( isalive( self ) && distancesquared( at, drop ) < 8 * 8 && distancesquared2D( at, pad ) < 16 * 16 )
	{
		result = "blocked";
		self.bot_lock_goal = true;
		self SetPriorityObjective();
		self SetScriptGoal( goal, 28 );
		while ( gettime() < start + 8500 && isalive( self ) )
		{
			if ( distancesquared2D( self.origin, at ) >= radius * radius && self isonground() )
			{
				result = "exited";
				break;
			}
			wait 0.1;
		}
		if ( !isalive( self ) )
			result = "death";
		else
		{
			self ClearScriptGoal();
			self ClearPriorityObjective();
			self.bot_lock_goal = false;
		}
	}
	scripts\mp\bw_observer::emit( "walk", label + "|" + result + "|" + self getentitynumber() + "|" +
		( gettime() - start ) + "|" + pad + "|" + at + "|" + self.origin + "|" + goal + "|" + drop );
	level.bw_finished++;
}

// Measure a single existing connection independently of alternative paths.
// Only the test archive calls pin(). Walking, turning, climbing, collision
// avoidance, jump metadata and failure detection all use the real bot code.
pin( goal, team )
{
	pair = self.bw_pair;
	if ( isdefined( pair.start ) || goal != level.waypoints[ pair.b ].origin ||
		distancesquared( self.origin, level.waypoints[ pair.a ].origin ) > 44 * 44 )
		return false;

	linked = false;
	foreach ( other in level.waypoints[ pair.a ].children )
	{
		if ( other == pair.b )
			linked = true;
	}
	if ( !linked )
		return false;
	pair.start = self.origin;
	pair.at = gettime();
	self.bot.last_next_wp = pair.a;
	self.bot.last_second_next_wp = pair.b;
	self.bot.astar = [];
	self.bot.astar[ 0 ] = pair.b;
	if ( level.teambased && isdefined( team ) && isdefined( level.waypointusage ) )
	{
		key = pair.b + "";
		if ( !isdefined( level.waypointusage[ team ][ key ] ) )
			level.waypointusage[ team ][ key ] = 0;
		level.waypointusage[ team ][ key ]++;
	}
	return true;
}

edgeTest( label, reached )
{
	tokens = strtok( label, "_" );
	pair = spawnstruct();
	pair.a = int( tokens[ 1 ] );
	pair.b = int( tokens[ 2 ] );
	reason = "entry";
	start = self.origin;
	duration = 0;
	goal = level.waypoints[ pair.b ].origin;
	gap = distance( level.waypoints[ pair.a ].origin, goal );
	radius = int( gap * 0.41 );
	if ( radius > 37 )
		radius = 37;
	if ( radius < 10 )
		radius = 10;
	if ( reached && isalive( self ) )
	{
		self.bw_pair = pair;
		self.bw_walking = true;
		self.bot_lock_goal = true;
		self SetPriorityObjective();
		self SetScriptGoal( goal, 8 );
		deadline = gettime() + 4300 + int( gap * 15 );
		reason = "entry_drift";
		while ( gettime() < deadline && isalive( self ) )
		{
			if ( isdefined( pair.start ) )
			{
				start = pair.start;
				duration = gettime() - pair.at;
				reason = "timeout";
				if ( isdefined( pair.failed ) )
				{
					reason = pair.failed;
					break;
				}
				if ( distancesquared( self.origin, goal ) <= radius * radius )
				{
					if ( distance( start, goal ) > radius )
						reason = "crossed";
					else
						reason = "overlap";
					break;
				}
			}
			if ( !self HasScriptGoal() )
				break;
			wait 0.05;
		}
		if ( !isalive( self ) )
			reason = "died";
		self.bw_pair = undefined;
		self.bw_walking = false;
		self.bw_link_time = undefined;
		if ( isalive( self ) )
		{
			self ClearScriptGoal();
			self ClearPriorityObjective();
		}
		self.bot_lock_goal = false;
	}
	row = label + "|" + reason + "|" + self getentitynumber() + "|" + duration;
	scripts\mp\bw_observer::emit( "segment", row + "|" + start + "|" + self.origin + "|" + radius );
}

visit()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( level.bw_next < level.bw_routes.size )
	{
		if ( !isalive( self ) || !isdefined( self.bot ) || self BotIsFrozen() )
		{
			wait 0.5;
			continue;
		}

		i = level.bw_next;
		level.bw_next++;
		fields = strtok( level.bw_routes[ i ], " " );
		dest = ( int( fields[ 1 ] ), int( fields[ 2 ] ), int( fields[ 3 ] ) );
		radius = int( fields[ 4 ] );
		if ( getdvarint( "bw_exit_test" ) )
		{
			self exitTest( fields[ 0 ], dest, radius );
			continue;
		}
		self.bw_first_route = undefined;
		self.bw_walking = true;
		self.bot_lock_goal = true;
		self SetPriorityObjective();
		self SetScriptGoal( dest, 24 );
		start = gettime();
		from = self.origin;
		best = distance( from, dest );
		// Allow an actual detour around multistorey corridors and long outdoor flanks.
		// A missing map boundary can produce unbounded distances. Stop the
		// trial instead of waiting for a lost actor to return from the void.
		if ( best > 50000 )
		{
			scripts\mp\bw_observer::emit( "walk_outside", self getentitynumber() + "|" + from );
			return;
		}
		deadline = start + 22000 + int( best * 13 );
		extra = 0;
		straight = best;
		previous = from;
		travel = 0;
		lastMove = start;
		reached = false;
		while ( gettime() < deadline && isalive( self ) )
		{
			if ( !extra && isdefined( self.bw_first_route ) && self.bw_first_route > straight + 1500 )
			{
				extra = int( ( self.bw_first_route - straight ) * 8 );
				if ( extra > 75000 )
					extra = 75000;
				deadline += extra;
			}
			gap = distance( self.origin, dest );
			if ( gap < best )
				best = gap;
			if ( gap <= radius && abs( dest[ 2 ] - self.origin[ 2 ] ) < 62 )
			{
				reached = true;
				break;
			}

			if ( distance( previous, self.origin ) > 24 )
			{
				travel += int( distance( previous, self.origin ) );
				previous = self.origin;
				lastMove = gettime();
			}
			else if ( gettime() > lastMove + 8500 )
				break;

			if ( !self HasScriptGoal() )
				self SetScriptGoal( dest, 24 );
			wait 0.15;
		}

		status = "miss";
		if ( reached )
			status = "reached";
		row = fields[ 0 ] + "|" + status + "|" + self getentitynumber() + "|" + int( best ) + "|" + int( distance( from, dest ) );
		row += "|" + travel + "|" + ( gettime() - start ) + "|" + from + "|" + self.origin + "|" + dest + "|" + extra;
		scripts\mp\bw_observer::emit( "walk", row );
		self.bw_walking = false;
		self.bw_link_time = undefined;
		self ClearScriptGoal();
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		if ( getdvarint( "bw_edge_test" ) )
		{
			wait 0.05;
			self edgeTest( fields[ 0 ], reached );
		}
		level.bw_finished++;
		wait 0.2;
	}
}
