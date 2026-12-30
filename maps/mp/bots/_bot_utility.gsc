/*
	_bot_utility
	Author: INeedGames
	Date: 09/26/2020
	The shared functions for bots

	Notes for engine
		obv the old bot behavior should be changed to use gsc built-ins to control bots
		bots using objects needs to be fixed
		setSpawnWeapon and switchtoweapon should be modified to work for testclients
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;

// The early kill callback can receive a vehicle, turret or crate. IW4
// attributes these to their owner later. Resolve just the player here
// without changing the engine callback or the original camera entity.
BotKillOwner( actor )
{
	if ( !isdefined( actor ) || isplayer( actor ) || !isdefined( actor.code_classname ) )
		return actor;
	kind = actor.code_classname;
	if ( ( kind == "script_vehicle" || kind == "misc_turret" || kind == "script_model" ) &&
		isdefined( actor.owner ) && isplayer( actor.owner ) )
		return actor.owner;
	return actor;
}

/*
	Waits for the built-ins to be defined
*/
wait_for_builtins()
{
	for ( i = 0; i < 20; i++ )
	{
		if ( isdefined( level.bot_builtins ) )
		{
			return true;
		}
		
		if ( i < 18 )
		{
			waittillframeend;
		}
		else
		{
			wait 0.05;
		}
	}
	
	return false;
}

/*
	Prints to console without dev script on
*/
BotBuiltinPrintConsole( s )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "printconsole" ] ) )
	{
		[[ level.bot_builtins[ "printconsole" ] ]]( s );
	}
}

/*
	Writes to the file, mode can be "append" or "write"
*/
BotBuiltinFileWrite( file, contents, mode )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "filewrite" ] ) )
	{
		[[ level.bot_builtins[ "filewrite" ] ]]( file, contents, mode );
	}
}

/*
	Returns the whole file as a string
*/
BotBuiltinFileRead( file )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "fileread" ] ) )
	{
		return [[ level.bot_builtins[ "fileread" ] ]]( file );
	}
	
	return undefined;
}

/*
	Test if a file exists
*/
BotBuiltinFileExists( file )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "fileexists" ] ) )
	{
		return [[ level.bot_builtins[ "fileexists" ] ]]( file );
	}
	
	return false;
}

/*
	Structured AI telemetry for repeatable gameplay tests. IW4x prefixes all
	file operations with scriptdata/, keeping the log inside the active mod.
*/
BotAiLogFile()
{
	return "bot_ai_test.log";
}

BotAiPrepareLogFile()
{
	file = BotAiLogFile();

	if ( isdefined( level.bot_ai_log_prepared ) && level.bot_ai_log_prepared )
	{
		return file;
	}

	reset = getdvarint( "bots_test_log_reset" );

	if ( reset || !BotBuiltinFileExists( file ) )
	{
		header = "# BOT_AI_TEST_LOG v1\n";
		header += "# BOTAI|v|t|map|mode|id|name|team|kind|action|state|detail|pos\n";
		BotBuiltinFileWrite( file, header, "write" );
		setdvar( "bots_test_log_reset", false );
	}

	level.bot_ai_log_prepared = true;

	return file;
}

BotAiSafeString( value )
{
	if ( !isdefined( value ) || !isstring( value ) )
	{
		return "-";
	}

	return value;
}

BotAiAppendDetail( detail, value )
{
	if ( !isdefined( value ) || !isstring( value ) )
	{
		return detail;
	}

	if ( detail == "-" )
	{
		return value;
	}

	return detail + "," + value;
}

BotAiWrite( kind, action, state, detail, continuations )
{
	if ( !getdvarint( "bots_test_mode" ) )
	{
		return;
	}

	kind = BotAiSafeString( kind );
	action = BotAiSafeString( action );
	state = BotAiSafeString( state );
	detail = BotAiSafeString( detail );
	team = "-";
	name = "-";
	botId = -1;
	position = "-";

	if ( isdefined( self ) && isplayer( self ) )
	{
		botId = self getentitynumber();
		position = self.origin[ 0 ] + "," + self.origin[ 1 ] + "," + self.origin[ 2 ];

		if ( isdefined( self.name ) )
		{
			name = self.name;
		}

		if ( isdefined( self.team ) )
		{
			team = self.team;
		}
	}

	line = "BOTAI|v=1|t=" + gettime() + "|map=" + getdvar( "mapname" ) + "|mode=" + getdvar( "g_gametype" ) +
		"|id=" + botId + "|name=" + name + "|team=" + team + "|kind=" + kind + "|action=" + action +
		"|state=" + state + "|detail=";
	file = BotAiPrepareLogFile();

	// IW4 allocates script strings in power-of-two blocks of 12-byte
	// slots. A single snapshot can exceed the 64-slot boundary, even
	// when thousands of smaller slots are free. Keep each fragment small.
	// These synchronous appends must never yield in the middle of a row.
	if ( !isdefined( continuations ) && line.size + detail.size + position.size < 360 )
	{
		BotBuiltinFileWrite( file, line + detail + "|pos=" + position + "\n", "append" );
		return;
	}

	BotBuiltinFileWrite( file, line, "append" );
	BotBuiltinFileWrite( file, detail, "append" );
	if ( isdefined( continuations ) )
	{
		for ( i = 0; i < continuations.size; i++ )
			BotBuiltinFileWrite( file, continuations[i], "append" );
	}
	BotBuiltinFileWrite( file, "|pos=" + position + "\n", "append" );
}

/*
	Writes a level-owned state transition without pretending that it belongs to a
	particular bot. This is used for round tactics and callback re-hook telemetry.
*/
BotAiWriteLevel( kind, action, state, detail )
{
	if ( !getdvarint( "bots_test_mode" ) )
	{
		return;
	}

	kind = BotAiSafeString( kind );
	action = BotAiSafeString( action );
	state = BotAiSafeString( state );
	detail = BotAiSafeString( detail );
	line = "BOTAI|v=1|t=" + gettime() + "|map=" + getdvar( "mapname" ) + "|mode=" + getdvar( "g_gametype" ) +
		"|id=-1|name=level|team=-|kind=" + kind + "|action=" + action + "|state=" + state + "|detail=" + detail + "|pos=-\n";
	BotBuiltinFileWrite( BotAiPrepareLogFile(), line, "append" );
}

BotAiStartMapLog()
{
	if ( !getdvarint( "bots_test_mode" ) )
	{
		return;
	}

	file = BotAiPrepareLogFile();

	detail = "tryhard_allies=" + level.bots_team_tryhard[ "allies" ] + ",tryhard_axis=" + level.bots_team_tryhard[ "axis" ] +
		",tactic_allies=" + level.bots_team_tactic[ "allies" ] + ",tactic_axis=" + level.bots_team_tactic[ "axis" ] +
		",tactic_epoch=" + level.bots_team_tactic_epoch;
	line = "BOTAI|v=1|t=" + gettime() + "|map=" + getdvar( "mapname" ) + "|mode=" + getdvar( "g_gametype" ) +
		"|id=-1|name=level|team=-|kind=map|action=start|state=active|detail=" + detail + "|pos=-\n";
	BotBuiltinFileWrite( file, line, "append" );
}

BotAiLogEvent( msg, a, b, c, d, e, f, g )
{
	if ( !getdvarint( "bots_test_mode" ) )
	{
		return;
	}

	// This notification is broadcast to every existing bot. lifecycle/connect
	// already records each bot once, so logging it here creates an N-squared block.
	if ( msg == "connection" )
	{
		return;
	}

	// UAV tracking is a state, not a polling sample. Suppress duplicate starts and
	// orphan stops while keeping the actual bot_event notification untouched.
	if ( msg == "uav_target" )
	{
		if ( a == "start" )
		{
			if ( isdefined( self.bot.ai_uav_log_target ) && self.bot.ai_uav_log_target == b )
			{
				return;
			}

			self.bot.ai_uav_log_target = b;
		}
		else if ( a == "stop" )
		{
			if ( !isdefined( self.bot.ai_uav_log_target ) )
			{
				return;
			}

			self.bot.ai_uav_log_target = undefined;
		}
	}

	state = BotAiSafeString( a );
	detail = BotAiSafeString( b );
	detail = BotAiAppendDetail( detail, c );
	detail = BotAiAppendDetail( detail, d );
	detail = BotAiAppendDetail( detail, e );
	detail = BotAiAppendDetail( detail, f );
	detail = BotAiAppendDetail( detail, g );

	self BotAiWrite( "event", BotAiSafeString( msg ), state, detail );
}

BotAiRateAllowed( key, interval )
{
	if ( !getdvarint( "bots_test_mode" ) )
	{
		return false;
	}

	if ( !isdefined( self.bot.ai_log_times ) )
	{
		self.bot.ai_log_times = [];
	}

	now = gettime();

	if ( isdefined( self.bot.ai_log_times[ key ] ) && self.bot.ai_log_times[ key ] > now )
	{
		return false;
	}

	self.bot.ai_log_times[ key ] = now + interval;
	return true;
}

BotGetTeamTactic()
{
	if ( !level.teambased || !isdefined( self.team ) || !isdefined( level.bots_team_tactic ) || !isdefined( level.bots_team_tactic[ self.team ] ) )
	{
		return "solo";
	}

	return level.bots_team_tactic[ self.team ];
}

BotGetTeamTacticSeed()
{
	if ( !level.teambased || !isdefined( self.team ) || !isdefined( level.bots_team_tactic_seed ) || !isdefined( level.bots_team_tactic_seed[ self.team ] ) )
	{
		return self getentitynumber() * 97;
	}

	return level.bots_team_tactic_seed[ self.team ];
}

BotGetTeamTacticPhase()
{
	tactic = self BotGetTeamTactic();

	if ( tactic != "slow_execute" )
	{
		return "active";
	}

	started = gettime();

	if ( isdefined( self.team ) && isdefined( level.bots_team_tactic_started ) && isdefined( level.bots_team_tactic_started[ self.team ] ) )
	{
		started = level.bots_team_tactic_started[ self.team ];
	}

	if ( gettime() - started < 12000 )
	{
		return "setup";
	}

	return "execute";
}

/*
	Converts a shared tactic into bounded personality pressure. Individual classes,
	archetypes and skill remain intact, but the whole team now recognizes the same
	round as a rush, split, flank, execute or trap.
*/
BotGetTeamTacticModifier( key )
{
	tactic = self BotGetTeamTactic();
	phase = self BotGetTeamTacticPhase();
	modifier = 0;

	if ( tactic == "coordinated_rush" )
	{
		if ( key == "aggression" )
		{
			modifier = 28;
		}
		else if ( key == "risk" )
		{
			modifier = 22;
		}
		else if ( key == "mobility" )
		{
			modifier = 18;
		}
		else if ( key == "teamwork" )
		{
			modifier = 12;
		}
		else if ( key == "objective" )
		{
			modifier = 10;
		}
		else if ( key == "patience" )
		{
			modifier = -18;
		}
		else if ( key == "camp" )
		{
			modifier = -35;
		}
		else if ( key == "survival" )
		{
			modifier = -8;
		}
	}
	else if ( tactic == "split_push" )
	{
		if ( key == "flank" )
		{
			modifier = 25;
		}
		else if ( key == "teamwork" )
		{
			modifier = 18;
		}
		else if ( key == "mobility" )
		{
			modifier = 12;
		}
		else if ( key == "aggression" )
		{
			modifier = 10;
		}
		else if ( key == "risk" )
		{
			modifier = 8;
		}
		else if ( key == "camp" )
		{
			modifier = -10;
		}
	}
	else if ( tactic == "deep_flank" )
	{
		if ( key == "flank" )
		{
			modifier = 32;
		}
		else if ( key == "mobility" )
		{
			modifier = 18;
		}
		else if ( key == "risk" )
		{
			modifier = 12;
		}
		else if ( key == "aggression" || key == "teamwork" )
		{
			modifier = 10;
		}
		else if ( key == "patience" )
		{
			modifier = 6;
		}
		else if ( key == "camp" )
		{
			modifier = -10;
		}
	}
	else if ( tactic == "slow_execute" )
	{
		if ( phase == "setup" )
		{
			if ( key == "patience" )
			{
				modifier = 28;
			}
			else if ( key == "teamwork" )
			{
				modifier = 22;
			}
			else if ( key == "utility" )
			{
				modifier = 15;
			}
			else if ( key == "information" )
			{
				modifier = 20;
			}
			else if ( key == "aggression" || key == "risk" )
			{
				modifier = -12;
			}
			else if ( key == "mobility" )
			{
				modifier = -5;
			}
		}
		else
		{
			if ( key == "aggression" )
			{
				modifier = 20;
			}
			else if ( key == "teamwork" )
			{
				modifier = 18;
			}
			else if ( key == "risk" )
			{
				modifier = 15;
			}
			else if ( key == "objective" || key == "mobility" )
			{
				modifier = 12;
			}
			else if ( key == "camp" )
			{
				modifier = -25;
			}
		}
	}
	else if ( tactic == "defensive_trap" )
	{
		if ( key == "patience" || key == "camp" )
		{
			modifier = 25;
		}
		else if ( key == "survival" || key == "information" )
		{
			modifier = 20;
		}
		else if ( key == "teamwork" )
		{
			modifier = 12;
		}
		else if ( key == "aggression" )
		{
			modifier = -15;
		}
		else if ( key == "risk" )
		{
			modifier = -18;
		}
		else if ( key == "mobility" )
		{
			modifier = -12;
		}
	}

	return modifier;
}

/*
	Returns a stable per-life route job. Split teams share one of two corridor
	seeds, while deep-flank rounds deliberately send most (not all) bots long.
*/
BotGetRouteStyle()
{
	tactic = self BotGetTeamTactic();
	seed = self BotGetTeamTacticSeed();
	routeSeed = self getentitynumber() * 31;

	if ( isdefined( self.bot ) && isdefined( self.bot.route_seed ) )
	{
		routeSeed = self.bot.route_seed;
	}

	roll = int( abs( routeSeed * 19 + self getentitynumber() * 31 + seed ) ) % 100;

	// An individual change of plan only affects free movement. A defuser
	// or a flag carrier must still be able to take the shortest safe path.
	if ( isdefined( self.bot ) && isdefined( self.bot.personality_state ) && isdefined( self.bot.prio_objective ) && !self.bot.prio_objective )
	{
		if ( self.bot.personality_state == "regroup" && roll < 75 )
			return "deep";
		if ( self.bot.personality_state == "impatient" && roll < 62 )
			return "direct";
	}

	if ( tactic == "coordinated_rush" )
	{
		if ( roll < 72 )
		{
			return "direct";
		}

		return "lane_left";
	}

	if ( tactic == "split_push" )
	{
		if ( ( self getentitynumber() + seed ) % 2 )
		{
			return "lane_left";
		}

		return "lane_right";
	}

	if ( tactic == "deep_flank" )
	{
		if ( roll < 72 )
		{
			return "deep";
		}

		return "direct";
	}

	if ( tactic == "slow_execute" )
	{
		if ( self BotGetTeamTacticPhase() == "setup" )
		{
			return "hold";
		}

		if ( roll < 50 )
		{
			return "lane_left";
		}

		return "lane_right";
	}

	if ( tactic == "defensive_trap" )
	{
		return "hold";
	}

	// Even balanced rounds occasionally contain a genuine long-route player.
	if ( roll < 18 )
	{
		return "deep";
	}

	if ( roll < 32 )
	{
		return "lane_left";
	}

	if ( roll < 46 )
	{
		return "lane_right";
	}

	return "varied";
}

/*
	Chooses a shared roaming destination only while normal navigation has no combat
	or objective goal. Rush teams cross the map together, split teams use two target
	groups, and trap/setup teams occupy a medium ring instead of idling in spawn.
*/
BotGetTacticalRoamGoal()
{
	if ( !isdefined( level.waypoints ) || !level.waypoints.size )
	{
		return undefined;
	}

	tactic = self BotGetTeamTactic();
	phase = self BotGetTeamTacticPhase();

	if ( tactic == "solo" || tactic == "balanced" )
	{
		return undefined;
	}

	seed = self BotGetTeamTacticSeed();
	group = 0;

	if ( tactic == "split_push" )
	{
		group = ( self getentitynumber() + seed ) % 2;
	}
	else if ( tactic == "defensive_trap" )
	{
		group = ( self getentitynumber() + seed ) % 3;
	}

	seed += group * 809;
	samples = 18;

	if ( level.waypoints.size < samples )
	{
		samples = level.waypoints.size;
	}

	bestGoal = undefined;
	bestScore = 2147483647;

	for ( i = 0; i < samples; i++ )
	{
		index = int( abs( seed + i * 73 ) ) % level.waypoints.size;
		wp = level.waypoints[ index ];

		if ( !isdefined( wp.children ) || !wp.children.size || wp.type == "climb" || wp.type == "prone" )
		{
			continue;
		}

		dist = distance( self.origin, wp.origin );

		if ( tactic == "coordinated_rush" || tactic == "deep_flank" || ( tactic == "slow_execute" && phase == "execute" ) )
		{
			score = 0 - dist;
		}
		else if ( tactic == "split_push" )
		{
			score = 0 - dist * 0.85;
		}
		else if ( tactic == "slow_execute" )
		{
			score = abs( dist - 640 );
		}
		else
		{
			score = abs( dist - 768 );
		}

		cellX = int( wp.origin[ 0 ] / 256 );
		cellY = int( wp.origin[ 1 ] / 256 );
		cellZ = int( wp.origin[ 2 ] / 192 );
		score += int( abs( cellX * 17 + cellY * 31 + cellZ * 43 + seed ) ) % 37;

		if ( score < bestScore )
		{
			bestScore = score;
			bestGoal = wp.origin;
		}
	}

	return bestGoal;
}

BotAiSnapshotLoop()
{
	self endon( "disconnect" );

	for ( ;; )
	{
		interval = getdvarfloat( "bots_test_log_interval" );

		if ( interval < 0.5 )
		{
			interval = 0.5;
		}
		else if ( interval > 10 )
		{
			interval = 10;
		}

		wait interval;

		if ( !getdvarint( "bots_test_mode" ) || !isdefined( self.bot ) )
		{
			continue;
		}

		alive = isalive( self );

		// Death has a dedicated lifecycle entry. Repeating frozen target, goal and
		// fire state for dead round-based players bloats and misleads log analysis.
		if ( !alive )
		{
			continue;
		}

		self BotAiSnapshot();
	}
}

// Release all temporary fields before the next interval. In particular,
// no per-bot detail string should survive a wait in the long-lived loop.
BotAiSnapshot()
{
	clip = -1;
	stock = -1;
	weapon = self getcurrentweapon();
	stance = self getstance();
	ads = self playerads();

	if ( weapon != "" && weapon != "none" )
	{
		clip = self getweaponammoclip( weapon );
		stock = self getweaponammostock( weapon );
	}

	intent = "none";
	role = "none";
	targetId = -1;
	traceTime = 0;
	noTraceTime = 0;
	visibleBone = "-";
	targetBone = "-";
	actualAimBone = "-";
	acquisitionLeft = 0;
	goal = "-";

	if ( isdefined( self.bot.intent_name ) )
	{
		intent = self.bot.intent_name;
	}

	if ( isdefined( self.bot.mode_role_name ) )
	{
		role = self.bot.mode_role_name;
	}

	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) )
	{
		targetId = self.bot.target.entity getentitynumber();
		traceTime = self.bot.target.trace_time;
		noTraceTime = self.bot.target.no_trace_time;

		if ( isdefined( self.bot.target.visible_bone ) )
		{
			visibleBone = self.bot.target.visible_bone;
		}

		if ( isdefined( self.bot.target.bone ) )
		{
			targetBone = self.bot.target.bone;
		}

		if ( isdefined( self.bot.target.actual_aim_bone ) )
		{
			actualAimBone = self.bot.target.actual_aim_bone;
		}

		if ( isdefined( self.bot.target.acquisition_error_until ) && self.bot.target.acquisition_error_until > traceTime )
		{
			acquisitionLeft = self.bot.target.acquisition_error_until - traceTime;
		}
	}

	if ( isdefined( self.bot.script_goal ) )
	{
		goal = self.bot.script_goal[ 0 ] + "," + self.bot.script_goal[ 1 ] + "," + self.bot.script_goal[ 2 ];
	}

	tactic = self BotGetTeamTactic();
	tacticPhase = self BotGetTeamTacticPhase();
	lifeActiveAge = -1;

	if ( self.bot.life_active_time )
	{
		lifeActiveAge = gettime() - self.bot.life_active_time;
	}

	mountedTurret = isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret;
	tail = [];
	detail = "alive=1,weapon=" + weapon + ",clip=" + clip + ",stock=" + stock + ",stance=" + stance +
		",ads=" + ads + ",target=" + targetId + ",trace=" + traceTime + ",lost=" + noTraceTime + ",goal=" + goal;
	tail[0] = ",next_wp=" + self.bot.next_wp + ",second_wp=" + self.bot.second_next_wp + ",route_seed=" + self.bot.route_seed +
		",route_style=" + self.bot.route_style + ",team_tactic=" + tactic + ",tactic_phase=" + tacticPhase +
		",reload=" + self.bot.isreloading + ",sprint=" + self.bot.issprinting + ",priority_obj=" + self.bot.prio_objective;
	tail[1] = ",fire_profile=" + self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] + ",fire_mode=" + self.bot.fire_mode_active +
		",fire_down=" + self.bot.fire_input_down + ",weapon_personality=" + self.bot.weapon_personality +
		",archetype=" + self BotGetArchetype() + ",combat_class=" + self BotGetCombatClass() + ",situation=" + self.bot.personality_state;
	tail[2] = ",skill=" + self.pers[ "bots" ][ "skill" ][ "base" ] +
		",skill9_roll=" + self BotGetSkill9Roll() + ",skill9_profile=" + self BotGetSkill9Profile() +
		",aim_time=" + self.pers[ "bots" ][ "skill" ][ "aim_time" ] +
		",reaction_time=" + self.pers[ "bots" ][ "skill" ][ "reaction_time" ] + ",aim_profile=" + self.pers[ "bots" ][ "human_aim" ].name +
		",visible_bone=" + visibleBone + ",target_bone=" + targetBone + ",actual_aim_bone=" + actualAimBone + ",acquisition_left=" + acquisitionLeft;
	tail[3] = ",mantle_active=" + ( self.bot.mantle_active_until > gettime() ) + ",mantle_move=" + self.bot.mantle_move_scale +
		",life_active_ms=" + lifeActiveAge + ",fast_travel=" + ( self.bot.fast_travel_until > gettime() ) +
		",turret=" + mountedTurret + ",turret_fire=" + self.bot.turret_fire_down +
		",nav_failed=" + ( self.bot.nav_failed_until > gettime() );
	self BotAiWrite( "snapshot", intent, role, detail, tail );
}

/*
	Bot action, does a bot action
	<client> botaction(<action string (+ or - then action like frag or smoke)>)
*/
BotBuiltinBotAction( action )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botaction" ] ) )
	{
		self [[ level.bot_builtins[ "botaction" ] ]]( action );
	}
}

/*
	Clears the bot from movement and actions
	<client> botstop()
*/
BotBuiltinBotStop()
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botstop" ] ) )
	{
		self [[ level.bot_builtins[ "botstop" ] ]]();
	}
}

/*
	Sets the bot's movement
	<client> botmovement(<int forward>, <int right>)
*/
BotBuiltinBotMovement( forward, right )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botmovement" ] ) )
	{
		self [[ level.bot_builtins[ "botmovement" ] ]]( forward, right );
	}
}

/*
	Sets melee params
*/
BotBuiltinBotMeleeParams( yaw, dist )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botmeleeparams" ] ) )
	{
		self [[ level.bot_builtins[ "botmeleeparams" ] ]]( yaw, dist );
	}
}

/*
	Sets remote angles
*/
BotBuiltinBotRemoteAngles( pitch, yaw )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botremoteangles" ] ) )
	{
		self [[ level.bot_builtins[ "botremoteangles" ] ]]( pitch, yaw );
	}
}

/*
	Sets angles
*/
BotBuiltinBotAngles( angles )
{
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "botangles" ] ) )
	{
		self [[ level.bot_builtins[ "botangles" ] ]]( angles );
	}
}

/*
	Returns if player is the host
*/
is_host()
{
	return ( isdefined( self.pers[ "bot_host" ] ) && self.pers[ "bot_host" ] );
}

/*
	Setups the host variable on the player
*/
doHostCheck()
{
	self.pers[ "bot_host" ] = false;
	
	if ( self is_bot() )
	{
		return;
	}
	
	result = false;
	
	if ( getdvar( "bots_main_firstIsHost" ) != "0" )
	{
		BotBuiltinPrintConsole( "WARNING: bots_main_firstIsHost is enabled" );
		
		if ( getdvar( "bots_main_firstIsHost" ) == "1" )
		{
			setdvar( "bots_main_firstIsHost", self getguid() );
		}
		
		if ( getdvar( "bots_main_firstIsHost" ) == self getguid() + "" )
		{
			result = true;
		}
	}
	
	DvarGUID = getdvar( "bots_main_GUIDs" );
	
	if ( DvarGUID != "" )
	{
		guids = strtok( DvarGUID, "," );
		
		for ( i = 0; i < guids.size; i++ )
		{
			if ( self getguid() + "" == guids[ i ] )
			{
				result = true;
			}
		}
	}
	
	if ( !self ishost() && !result )
	{
		return;
	}
	
	self.pers[ "bot_host" ] = true;
}

/*
	Returns if the player is a bot.
*/
is_bot()
{
	assert( isdefined( self ) );
	assert( isplayer( self ) );
	
	return ( ( isdefined( self.pers[ "isBot" ] ) && self.pers[ "isBot" ] ) || ( isdefined( self.pers[ "isBotWarfare" ] ) && self.pers[ "isBotWarfare" ] ) || issubstr( self getguid() + "", "bot" ) );
}

/*
	Set the bot's stance
*/
BotSetStance( stance )
{
	switch ( stance )
	{
		case "stand":
			self maps\mp\bots\_bot_internal::stand();
			break;
			
		case "crouch":
			self maps\mp\bots\_bot_internal::crouch();
			break;
			
		case "prone":
			self maps\mp\bots\_bot_internal::prone();
			break;
	}
}

/*
	Bot presses the frag button for time.
*/
BotPressFrag( time )
{
	self maps\mp\bots\_bot_internal::frag( time );
}

/*
	Bot presses the smoke button for time.
*/
BotPressSmoke( time )
{
	self maps\mp\bots\_bot_internal::smoke( time );
}

/*
	Bot will press the ads button for the time
*/
BotpressADS( time )
{
	self maps\mp\bots\_bot_internal::pressADS( time );
}

/*
	Bot presses the use button for time.
*/
BotPressUse( time, hold )
{
	self maps\mp\bots\_bot_internal::use( time, hold );
}

/*
	Bots will press the attack button for a time
*/
BotPressAttack( time )
{
	self maps\mp\bots\_bot_internal::pressFire( time );
}

/*
	Returns a random number thats different everytime it changes target
*/
BotGetTargetRandom()
{
	if ( !isdefined( self.bot.target ) )
	{
		return undefined;
	}
	
	return self.bot.target.rand;
}

/*
	Returns the bot's random assigned number.
*/
BotGetRandom()
{
	return self.bot.rand;
}

/*
	Returns if the bot is pressing frag button.
*/
IsBotFragging()
{
	return self.bot.isfraggingafter;
}

/*
	Returns if the bot is pressing smoke button.
*/
IsBotSmoking()
{
	return self.bot.issmokingafter;
}

/*
	Returns if the bot is sprinting.
*/
IsBotSprinting()
{
	return self.bot.issprinting;
}

/*
	Returns if the bot is reloading.
*/
IsBotReloading()
{
	return self.bot.isreloading;
}

/*
	Is bot knifing
*/
IsBotKnifing()
{
	return self.bot.isknifingafter;
}

/*
	Freezes the bot's controls.
*/
BotFreezeControls( what )
{
	self.bot.isfrozen = what;
	
	if ( what )
	{
		self notify( "kill_goal" );
	}
}

/*
	Returns if the bot is script frozen.
*/
BotIsFrozen()
{
	return self.bot.isfrozen;
}

/*
	Bot will stop moving
*/
BotStopMoving( what )
{
	self.bot.stop_move = what;
	
	if ( what )
	{
		self notify( "kill_goal" );
	}
}

/*
	Waits till frame end so that if two notifies happen in the same frame, the other will not be missed.
*/
BotNotifyBotEvent_( msg, a, b, c, d, e, f, g )
{
	self endon( "disconnect" );
	waittillframeend; // wait for the waittills to setup again
	self notify( "bot_event", msg, a, b, c, d, e, f, g );
}

/*
	Notify the bot chat message
*/
BotNotifyBotEvent( msg, a, b, c, d, e, f, g )
{
	self BotAiLogEvent( msg, a, b, c, d, e, f, g );
	self thread BotNotifyBotEvent_( msg, a, b, c, d, e, f, g );
}

/*
	Returns if the bot has a script goal.
	(like t5 gsc bot)
*/
HasScriptGoal()
{
	return ( isdefined( self GetScriptGoal() ) );
}

/*
	Sets the bot's goal, will acheive it when dist away from it.
*/
SetScriptGoal( goal, dist, assignment )
{
	if ( !isdefined( dist ) )
	{
		dist = 16;
	}
	
	oldGoal = self.bot.script_goal;
	oldDist = self.bot.script_goal_dist;
	goalChanged = isdefined( goal ) != isdefined( oldGoal );

	if ( isdefined( goal ) && isdefined( oldGoal ) && ( distancesquared( goal, oldGoal ) > 16 * 16 || abs( dist - oldDist ) > 1 ) )
	{
		goalChanged = true;
	}

	self.bot.objective_run = assignment;
	self.bot.script_goal = goal;
	self.bot.script_goal_dist = dist;

	if ( goalChanged && isdefined( goal ) )
	{
		detail = "goal=" + goal[ 0 ] + "," + goal[ 1 ] + "," + goal[ 2 ] + ",radius=" + dist;
		self BotAiWrite( "goal", "set", "active", detail );
	}
	else if ( goalChanged )
	{
		self BotAiWrite( "goal", "clear", "inactive", "-" );
	}

	if ( isdefined( goal ) && isdefined( self.bot_lock_goal ) && self.bot_lock_goal )
	{
		self BotTryClaimAction( "objective", 12000, 1250, "script_goal" );
	}
	else if ( !isdefined( goal ) && isdefined( self.bot.intent_reason ) && self.bot.intent_reason == "script_goal" )
	{
		// A finished route must not reserve the objective action while a
		// teammate is waiting for support. Leave higher priority actions intact.
		self BotReleaseAction( "objective", "route_ended" );
	}

	waittillframeend;
	self notify( "new_goal_internal" );
	self notify( "new_goal" );
}

/*
	Returns the pos of the bot's goal
*/
GetScriptGoal()
{
	return self.bot.script_goal;
}

/*
	Clears the bot's goal.
*/
ClearScriptGoal()
{
	self SetScriptGoal( undefined, 0 );
}

/*
	Returns the location of the bot's javelin target
*/
HasBotJavelinLocation()
{
	return isdefined( self.bot.jav_loc );
}

/*
	Returns whether the bot has a priority objective
*/
HasPriorityObjective()
{
	return self.bot.prio_objective;
}

/*
	Returns a continuous decision-strength value without changing the meaning of
	bots_skill 9. That dvar still selects a mixture of base profiles; this value
	only lets logic scale smoothly between those profiles.
*/
BotGetDecisionFactor()
{
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	if ( skill < 0 )
	{
		skill = 0;
	}
	else if ( skill > 7 )
	{
		skill = 7;
	}

	return skill / 7.0;
}

BotGetSkill9Roll()
{
	if ( isdefined( self.pers[ "bots" ][ "skill" ][ "skill9_roll" ] ) )
	{
		return self.pers[ "bots" ][ "skill" ][ "skill9_roll" ];
	}

	return -1;
}

BotGetSkill9Profile()
{
	if ( isdefined( self.pers[ "bots" ][ "skill" ][ "skill9_profile" ] ) )
	{
		return self.pers[ "bots" ][ "skill" ][ "skill9_profile" ];
	}

	return -1;
}

/*
	Persistent match personality. The archetype never changes during a match; a
	small secondary trait adds variation without turning decisions into noise.
*/
BotSetPersonalityAxes( aggression, patience, objective, teamwork, flank, utility, survival, mobility )
{
	p = self.pers[ "bots" ][ "personality" ];
	p.aggression = aggression;
	p.patience = patience;
	p.objective = objective;
	p.teamwork = teamwork;
	p.flank = flank;
	p.utility = utility;
	p.survival = survival;
	p.mobility = mobility;
}

BotGetLoadoutLevel()
{
	return self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
}

BotGetLoadoutDifficulty()
{
	difficulty = self.pers[ "bots" ][ "skill" ][ "base" ];
	skill9Profile = self BotGetSkill9Profile();

	// Skill 9 contains two different level-seven legacy profiles. Preserve that
	// distinction for loadouts without changing their public base difficulty.
	if ( skill9Profile > difficulty )
	{
		difficulty = skill9Profile;
	}

	if ( difficulty < 1 )
	{
		return 1;
	}

	if ( difficulty > 8 )
	{
		return 8;
	}

	return difficulty;
}

/*
	Combat classes are a stable layer between strategic archetypes and weapon
	personalities. The ranges below are the documented 100 percent distribution.
*/
BotSelectCombatClass( roll )
{
	if ( roll < 8 )
	{
		return "flex_player";
	}
	else if ( roll < 13 )
	{
		return "shotgun_breacher";
	}
	else if ( roll < 17 )
	{
		return "quickscoper";
	}
	else if ( roll < 22 )
	{
		return "overwatch_sniper";
	}
	else if ( roll < 25 )
	{
		return "counter_sniper";
	}
	else if ( roll < 29 )
	{
		return "akimbo_rusher";
	}
	else if ( roll < 34 )
	{
		return "lmg_suppressor";
	}
	else if ( roll < 39 )
	{
		return "combat_engineer";
	}
	else if ( roll < 44 )
	{
		return "tactical_grenadier";
	}
	else if ( roll < 49 )
	{
		return "bomb_technician";
	}
	else if ( roll < 54 )
	{
		return "objective_bodyguard";
	}
	else if ( roll < 59 )
	{
		return "retake_specialist";
	}
	else if ( roll < 64 )
	{
		return "spawn_controller";
	}
	else if ( roll < 69 )
	{
		return "anti_camper_breacher";
	}
	else if ( roll < 74 )
	{
		return "stealth_infiltrator";
	}
	else if ( roll < 79 )
	{
		return "scavenger_gunner";
	}
	else if ( roll < 83 )
	{
		return "launcher_engineer";
	}
	else if ( roll < 87 )
	{
		return "bait_and_trade";
	}
	else if ( roll < 91 )
	{
		return "shield_breacher";
	}
	else if ( roll < 94 )
	{
		return "knife_runner";
	}
	else if ( roll < 97 )
	{
		return "noobtuber";
	}

	return "one_man_army_explosives";
}

BotCombatClassAllowedForMode( combatClass )
{
	if ( ( combatClass == "objective_bodyguard" || combatClass == "bait_and_trade" ) && !level.teambased )
	{
		return false;
	}

	if ( combatClass == "bomb_technician" )
	{
		// IW4 names Demolition "dd". Keep "dem" as a compatibility alias for
		// adapters that expose the older/internal name.
		return level.gametype == "sd" || level.gametype == "sab" || level.gametype == "dd" || level.gametype == "dem";
	}

	if ( combatClass == "retake_specialist" )
	{
		return level.gametype == "dom" || level.gametype == "koth" || level.gametype == "hq" || level.gametype == "gtnw" ||
			level.gametype == "sab" || level.gametype == "dd" || level.gametype == "dem" || level.gametype == "ctf" || level.gametype == "oneflag";
	}

	return true;
}

BotCombatClassModeFallback( combatClass )
{
	if ( combatClass == "bomb_technician" )
	{
		return "tactical_grenadier";
	}

	if ( combatClass == "objective_bodyguard" )
	{
		return "flex_player";
	}

	if ( combatClass == "bait_and_trade" )
	{
		return "anti_camper_breacher";
	}

	return "flex_player";
}

BotCombatClassFallback()
{
	p = self.pers[ "bots" ][ "personality" ];
	roll = p.class_fallback_roll % 5;

	if ( roll == 0 )
	{
		return "flex_player";
	}
	else if ( roll == 1 )
	{
		return "tactical_grenadier";
	}
	else if ( roll == 2 )
	{
		return "anti_camper_breacher";
	}
	else if ( roll == 3 )
	{
		return "scavenger_gunner";
	}

	if ( self BotCombatClassAllowedForMode( "retake_specialist" ) )
	{
		return "retake_specialist";
	}

	return "flex_player";
}

BotCombatClassInGroup( combatClass, group )
{
	if ( group == "sniper" )
	{
		return combatClass == "quickscoper" || combatClass == "overwatch_sniper" || combatClass == "counter_sniper";
	}

	if ( group == "defensive" )
	{
		return combatClass == "overwatch_sniper" || combatClass == "lmg_suppressor" || combatClass == "spawn_controller";
	}

	return false;
}

BotCombatClassCount( combatClass, group, globalCount )
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !player is_bot() || !isdefined( player.pers[ "bots" ] ) ||
			!isdefined( player.pers[ "bots" ][ "personality" ] ) || !player.pers[ "bots" ][ "personality" ].class_finalized )
		{
			continue;
		}

		if ( !globalCount && level.teambased && ( !isdefined( player.team ) || player.team != self.team ) )
		{
			continue;
		}

		otherClass = player.pers[ "bots" ][ "personality" ].combat_class;

		if ( group != "" )
		{
			if ( BotCombatClassInGroup( otherClass, group ) )
			{
				count++;
			}
		}
		else if ( otherClass == combatClass )
		{
			count++;
		}
	}

	return count;
}

BotCombatClassLimitExceeded( combatClass )
{
	teamLimit = 1;

	if ( !level.teambased )
	{
		teamLimit = 2;
	}

	if ( combatClass == "one_man_army_explosives" )
	{
		return self BotCombatClassCount( combatClass, "", true ) >= 1;
	}

	if ( combatClass == "knife_runner" || combatClass == "shield_breacher" || combatClass == "noobtuber" || combatClass == "launcher_engineer" )
	{
		return self BotCombatClassCount( combatClass, "", false ) >= teamLimit;
	}

	if ( BotCombatClassInGroup( combatClass, "sniper" ) && self BotCombatClassCount( "", "sniper", false ) >= teamLimit + 1 )
	{
		return true;
	}

	if ( BotCombatClassInGroup( combatClass, "defensive" ) && self BotCombatClassCount( "", "defensive", false ) >= teamLimit + 1 )
	{
		return true;
	}

	return false;
}

BotFinalizeCombatClass()
{
	p = self.pers[ "bots" ][ "personality" ];

	// Round-based modes can swap the bot to the opposite team without creating a
	// new personality. Revalidate only the team-dependent class restrictions;
	// an unchanged class therefore keeps exactly the same generated loadouts.
	if ( p.class_finalized && isdefined( self.team ) && ( !isdefined( p.class_team ) || p.class_team != self.team ) )
	{
		p.class_finalized = false;
	}

	if ( p.class_finalized || !isdefined( self.team ) )
	{
		return false;
	}

	original = p.combat_class;
	tryhard = false;
	loadoutLevel = self BotGetLoadoutLevel();

	if ( level.teambased && isdefined( level.bots_team_tryhard ) && isdefined( level.bots_team_tryhard[ self.team ] ) )
	{
		tryhard = level.bots_team_tryhard[ self.team ];
	}

	if ( p.combat_class == "one_man_army_explosives" && loadoutLevel < 45 )
	{
		p.combat_class = self BotCombatClassFallback();
	}
	else if ( p.combat_class == "knife_runner" && loadoutLevel < 7 )
	{
		// The class identity depends on the throwing knife. Do not keep a nominal
		// knife runner whose level-one fallback equipment would be Semtex.
		p.combat_class = self BotCombatClassFallback();
	}
	else if ( tryhard && p.combat_class == "one_man_army_explosives" )
	{
		p.combat_class = self BotCombatClassFallback();
	}
	else if ( tryhard && ( p.combat_class == "knife_runner" || p.combat_class == "noobtuber" ) && ( p.class_roll + p.class_fallback_roll ) % 3 == 0 )
	{
		p.combat_class = self BotCombatClassFallback();
	}

	if ( self BotCombatClassLimitExceeded( p.combat_class ) )
	{
		p.combat_class = self BotCombatClassFallback();
	}

	p.class_finalized = true;
	p.class_team = self.team;
	self BotAiWrite( "personality", "combat_class", "finalized", "type=" + p.combat_class + ",original=" + original + ",roll=" + p.class_roll + ",tryhard=" + tryhard );
	return original != p.combat_class;
}

BotGetCombatClass()
{
	self BotInitPersonality();
	return self.pers[ "bots" ][ "personality" ].combat_class;
}

BotCombatClassIs( combatClass )
{
	return self BotGetCombatClass() == combatClass;
}

/*
	Returns whether a player is looking sufficiently close to the bot. Shield
	logic uses the opponent's view rather than granting knowledge about reload
	state or animation internals that a human player could not reliably read.
*/
BotShieldTargetFacesBot( target, minDot )
{
	if ( !isdefined( target ) || !isplayer( target ) )
	{
		return false;
	}

	if ( !isdefined( minDot ) )
	{
		minDot = 0.45;
	}

	return getConeDot( self.origin, target.origin, target getplayerangles() ) > minDot;
}

BotShieldTargetFiresAtBot( target )
{
	return isdefined( target ) && isplayer( target ) && isdefined( target.bots_firing ) && target.bots_firing &&
		self BotShieldTargetFacesBot( target, 0.35 );
}

BotCombatClassModifier( key )
{
	combatClass = self.pers[ "bots" ][ "personality" ].combat_class;
	value = 0;

	switch ( combatClass )
	{
		case "knife_runner":
			if ( key == "aggression" || key == "mobility" )
			{
				value += 22;
			}

			if ( key == "flank" )
			{
				value += 15;
			}

			if ( key == "camp" )
			{
				value -= 40;
			}

			break;

		case "noobtuber":
		case "one_man_army_explosives":
			if ( key == "utility" )
			{
				value += 28;
			}

			if ( key == "camp" )
			{
				value += 8;
			}

			break;

		case "shield_breacher":
			if ( key == "objective" || key == "teamwork" || key == "survival" )
			{
				value += 18;
			}

			if ( key == "mobility" )
			{
				value -= 8;
			}

			break;

		case "shotgun_breacher":
		case "akimbo_rusher":
			if ( key == "aggression" || key == "mobility" )
			{
				value += 14;
			}

			if ( key == "camp" )
			{
				value -= 18;
			}

			break;

		case "quickscoper":
			if ( key == "aggression" || key == "mobility" )
			{
				value += 12;
			}

			if ( key == "camp" )
			{
				value -= 15;
			}

			break;

		case "overwatch_sniper":
		case "spawn_controller":
			if ( key == "patience" || key == "camp" )
			{
				value += 20;
			}

			if ( key == "mobility" )
			{
				value -= 12;
			}

			break;

		case "counter_sniper":
			if ( key == "information" || key == "patience" )
			{
				value += 18;
			}

			break;

		case "lmg_suppressor":
			if ( key == "teamwork" || key == "camp" )
			{
				value += 15;
			}

			if ( key == "mobility" )
			{
				value -= 10;
			}

			break;

		case "combat_engineer":
			if ( key == "utility" || key == "information" )
			{
				value += 22;
			}

			break;

		case "tactical_grenadier":
			if ( key == "utility" )
			{
				value += 25;
			}

			break;

		case "bomb_technician":
			if ( key == "objective" )
			{
				value += 25;
			}

			if ( key == "utility" || key == "patience" )
			{
				value += 12;
			}

			break;

		case "objective_bodyguard":
		case "bait_and_trade":
			if ( key == "teamwork" )
			{
				value += 28;
			}

			if ( key == "objective" )
			{
				value += 10;
			}

			break;

		case "retake_specialist":
			if ( key == "objective" )
			{
				value += 23;
			}

			if ( key == "mobility" )
			{
				value += 12;
			}

			break;

		case "anti_camper_breacher":
			if ( key == "utility" || key == "information" )
			{
				value += 20;
			}

			if ( key == "aggression" )
			{
				value += 10;
			}

			break;

		case "stealth_infiltrator":
			if ( key == "flank" || key == "patience" )
			{
				value += 20;
			}

			if ( key == "survival" )
			{
				value += 10;
			}

			break;

		case "scavenger_gunner":
			if ( key == "aggression" || key == "survival" )
			{
				value += 10;
			}

			break;

		case "launcher_engineer":
			if ( key == "anti_air" || key == "utility" || key == "teamwork" )
			{
				value += 28;
			}

			break;

		case "flex_player":
			if ( key == "objective" || key == "teamwork" || key == "utility" )
			{
				value += 5;
			}

			break;
	}

	return value;
}

BotInitPersonality()
{
	if ( isdefined( self.pers[ "bots" ][ "personality" ] ) )
	{
		return;
	}

	p = spawnstruct();
	self.pers[ "bots" ][ "personality" ] = p;
	p.roll = randomint( 100 );
	p.weapon_roll = randomint( 100 );
	p.trait_roll = randomint( 100 );
	p.class_roll = randomint( 100 );
	p.class_fallback_roll = randomint( 100 );
	p.class_loadout_roll = randomint( 100 );
	self maps\mp\bots\_bw_match::restoreStyle( p );
	p.archetype = "balanced";
	p.trait = "none";
	p.combat_class = "flex_player";
	p.class_finalized = false;
	p.class_team = "none";
	self BotSetPersonalityAxes( 50, 50, 50, 50, 50, 50, 50, 50 );

	if ( getdvarint( "bots_play_combat_classes" ) )
	{
		p.combat_class = self BotSelectCombatClass( p.class_roll );

		if ( !self BotCombatClassAllowedForMode( p.combat_class ) )
		{
			p.combat_class = self BotCombatClassModeFallback( p.combat_class );
		}
	}

	if ( getdvarint( "bots_play_personalities" ) )
	{
		roll = p.roll;

		if ( roll < 8 )
		{
			p.archetype = "entry_frg";
			self BotSetPersonalityAxes( 90, 20, 55, 55, 35, 35, 25, 90 );
		}
		else if ( roll < 14 )
		{
			p.archetype = "trader";
			self BotSetPersonalityAxes( 75, 45, 55, 95, 30, 45, 50, 75 );
		}
		else if ( roll < 22 )
		{
			p.archetype = "objective_rusher";
			self BotSetPersonalityAxes( 80, 30, 100, 65, 35, 60, 30, 85 );
		}
		else if ( roll < 29 )
		{
			p.archetype = "objective_anchor";
			self BotSetPersonalityAxes( 50, 90, 100, 75, 20, 70, 85, 30 );
		}
		else if ( roll < 36 )
		{
			p.archetype = "flanker";
			self BotSetPersonalityAxes( 75, 55, 50, 35, 100, 50, 50, 85 );
		}
		else if ( roll < 41 )
		{
			p.archetype = "lurker";
			self BotSetPersonalityAxes( 55, 95, 45, 20, 95, 45, 80, 40 );
		}
		else if ( roll < 47 )
		{
			p.archetype = "rotator";
			self BotSetPersonalityAxes( 60, 65, 95, 80, 65, 55, 65, 85 );
		}
		else if ( roll < 53 )
		{
			p.archetype = "hunter";
			self BotSetPersonalityAxes( 90, 35, 35, 35, 65, 35, 30, 90 );
		}
		else if ( roll < 58 )
		{
			p.archetype = "anti_camper";
			self BotSetPersonalityAxes( 85, 45, 50, 55, 75, 95, 45, 80 );
		}
		else if ( roll < 63 )
		{
			p.archetype = "camper";
			self BotSetPersonalityAxes( 40, 100, 35, 30, 10, 60, 95, 15 );
		}
		else if ( roll < 69 )
		{
			p.archetype = "mobile_defender";
			self BotSetPersonalityAxes( 60, 80, 95, 75, 45, 65, 75, 70 );
		}
		else if ( roll < 75 )
		{
			p.archetype = "supporter";
			self BotSetPersonalityAxes( 45, 75, 70, 100, 30, 100, 70, 50 );
		}
		else if ( roll < 80 )
		{
			p.archetype = "grenadier";
			self BotSetPersonalityAxes( 65, 55, 60, 60, 45, 100, 45, 60 );
		}
		else if ( roll < 85 )
		{
			p.archetype = "stealth";
			self BotSetPersonalityAxes( 60, 85, 55, 40, 95, 60, 80, 65 );
		}
		else if ( roll < 89 )
		{
			p.archetype = "anti_air";
			self BotSetPersonalityAxes( 45, 70, 65, 90, 25, 70, 75, 50 );
		}
		else if ( roll < 93 )
		{
			p.archetype = "opportunist";
			self BotSetPersonalityAxes( 60, 60, 75, 45, 60, 60, 65, 70 );
		}
		else if ( roll < 96 )
		{
			p.archetype = "survivor";
			self BotSetPersonalityAxes( 45, 85, 50, 55, 45, 50, 100, 50 );
		}
		else if ( roll < 97 )
		{
			p.archetype = "avenger";
			self BotSetPersonalityAxes( 90, 35, 35, 35, 65, 45, 30, 85 );
		}
		else if ( roll < 99 )
		{
			p.archetype = "clutch_player";
			self BotSetPersonalityAxes( 65, 95, 90, 65, 55, 70, 100, 55 );
		}
		else
		{
			p.archetype = "chaos";
			self BotSetPersonalityAxes( 90, 20, 50, 25, 70, 85, 20, 100 );
		}

		traitRoll = p.trait_roll;

		if ( traitRoll < 14 )
		{
			p.trait = "aggressive";
		}
		else if ( traitRoll < 28 )
		{
			p.trait = "patient";
		}
		else if ( traitRoll < 42 )
		{
			p.trait = "team_player";
		}
		else if ( traitRoll < 56 )
		{
			p.trait = "risk_taker";
		}
		else if ( traitRoll < 70 )
		{
			p.trait = "utility_user";
		}
		else if ( traitRoll < 84 )
		{
			p.trait = "mobile";
		}
		else if ( traitRoll < 94 )
		{
			p.trait = "objective_minded";
		}
		else
		{
			p.trait = "survivalist";
		}
	}

	p.panic_secondary = p.weapon_roll < 24 || p.archetype == "entry_frg" || p.archetype == "survivor" || p.archetype == "chaos";
	self BotAiWrite( "personality", "archetype", "selected", "type=" + p.archetype + ",trait=" + p.trait + ",roll=" + p.roll +
		",combat_class=" + p.combat_class + ",class_roll=" + p.class_roll );
}

BotGetArchetype()
{
	self BotInitPersonality();
	return self.pers[ "bots" ][ "personality" ].archetype;
}

BotGetPersonalityValue( key )
{
	self BotInitPersonality();
	p = self.pers[ "bots" ][ "personality" ];

	switch ( key )
	{
		case "aggression":
			value = p.aggression;
			break;

		case "patience":
			value = p.patience;
			break;

		case "objective":
			value = p.objective;
			break;

		case "teamwork":
			value = p.teamwork;
			break;

		case "flank":
			value = p.flank;
			break;

		case "utility":
			value = p.utility;
			break;

		case "survival":
			value = p.survival;
			break;

		case "mobility":
			value = p.mobility;
			break;

		case "risk":
			value = ( p.aggression + p.mobility + ( 100 - p.survival ) ) / 3;
			break;

		case "information":
			value = ( p.patience + p.teamwork + p.utility ) / 3;

			if ( p.archetype == "hunter" || p.archetype == "anti_camper" || p.archetype == "rotator" || p.archetype == "clutch_player" )
			{
				value += 20;
			}
			break;

		case "camp":
			value = ( p.patience + p.survival + ( 100 - p.mobility ) ) / 3;
			break;

		case "anti_air":
			value = ( p.utility + p.teamwork ) / 2;

			if ( p.archetype == "anti_air" )
			{
				value = 100;
			}
			break;

		case "opportunism":
			value = ( p.mobility + p.objective ) / 2;

			if ( p.archetype == "opportunist" )
			{
				value = 100;
			}
			break;

		default:
			value = 50;
			break;
	}

	if ( ( key == "aggression" || key == "risk" ) && p.trait == "aggressive" )
	{
		value += 12;
	}
	else if ( key == "patience" && p.trait == "patient" )
	{
		value += 12;
	}
	else if ( key == "teamwork" && p.trait == "team_player" )
	{
		value += 12;
	}
	else if ( key == "risk" && p.trait == "risk_taker" )
	{
		value += 15;
	}
	else if ( key == "utility" && p.trait == "utility_user" )
	{
		value += 15;
	}
	else if ( key == "mobility" && p.trait == "mobile" )
	{
		value += 15;
	}
	else if ( key == "objective" && p.trait == "objective_minded" )
	{
		value += 15;
	}
	else if ( key == "survival" && p.trait == "survivalist" )
	{
		value += 15;
	}

	value += self BotCombatClassModifier( key );
	value += self BotGetTeamTacticModifier( key );

	state = "calm";

	if ( isdefined( self.bot ) && isdefined( self.bot.personality_state ) )
	{
		state = self.bot.personality_state;
	}

	if ( state == "objective_push" && key == "objective" )
	{
		value += 20;
	}
	else if ( state == "clutch" )
	{
		if ( key == "patience" || key == "survival" || key == "information" )
		{
			value += 15;
		}
		else if ( key == "risk" )
		{
			value -= 15;
		}
	}
	else if ( state == "survival" )
	{
		if ( key == "survival" || key == "patience" )
		{
			value += 18;
		}
		else if ( key == "aggression" || key == "risk" )
		{
			value -= 15;
		}
	}
	else if ( state == "regroup" )
	{
		if ( key == "survival" || key == "teamwork" || key == "flank" )
			value += 17;
		else if ( key == "risk" || key == "aggression" )
			value -= 12;
	}
	else if ( state == "impatient" )
	{
		if ( key == "aggression" || key == "risk" || key == "mobility" )
			value += 13;
		else if ( key == "patience" || key == "camp" )
			value -= 16;
	}
	else if ( state == "confident" && ( key == "aggression" || key == "risk" ) )
	{
		value += 10;
	}
	else if ( state == "revenge" && ( key == "aggression" || key == "information" ) )
	{
		value += 12;
	}

	if ( isdefined( self.bot ) && isdefined( self.bot.bw_run_stage ) && self.bot.bw_run_stage > 0 &&
		state != "objective_push" && state != "clutch" )
	{
		stage = self.bot.bw_run_stage;
		if ( key == "risk" || key == "aggression" )
			value -= stage * 6;
		else if ( key == "patience" || key == "survival" || key == "information" )
			value += stage * 6;
		else if ( stage >= 3 && ( key == "flank" || key == "mobility" ) )
			value += 12;
		else if ( stage >= 3 && key == "camp" )
			value -= 12;
	}
	return int( clamp( value, 0, 100 ) );
}

BotPersonalityCriticalObjective()
{
	if ( self HasPriorityObjective() || self isPlanting() || self isDefusing() || self isBombCarrier() || self isFlagCarrier() || self BotActionIs( "critical_objective" ) )
	{
		return true;
	}

	if ( ( level.gametype == "sd" || level.gametype == "sab" ) && isdefined( level.bombplanted ) && level.bombplanted )
	{
		return true;
	}

	if ( level.gametype == "dd" &&
		( ( isdefined( level.bombaplanted ) && level.bombaplanted ) ||
		( isdefined( level.bombbplanted ) && level.bombbplanted ) ||
		( isdefined( level.bombcplanted ) && level.bombcplanted ) ) )
	{
		return true;
	}

	return level.gametype == "arena" && isdefined( level.arenaflag ) && level.arenaflag.ownerteam != self.team;
}

BotPersonalityAliveTeamCount()
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( isdefined( player ) && isalive( player ) && isdefined( player.team ) && player.team == self.team )
		{
			count++;
		}
	}

	return count;
}

BotSetPersonalityState( state, duration, reason, force )
{
	now = gettime();

	if ( !force && self.bot.personality_state_until > now )
	{
		return false;
	}

	if ( self.bot.personality_state == state )
	{
		self.bot.personality_state_until = now + duration;
		return true;
	}

	old = self.bot.personality_state;
	self.bot.personality_state = state;
	self.bot.personality_state_until = now + duration;
	self BotAiWrite( "personality", "state", state, "old=" + old + ",reason=" + reason + ",duration=" + duration );
	return true;
}

BotStreakSpecialist()
{
	return isdefined( self.pers[ "bots" ][ "streak_specialist" ] ) && self.pers[ "bots" ][ "streak_specialist" ];
}

// Remember only the bot's own results. The next life can be a reset, a
// more cautious flank or, occasionally, a frustrated repeat challenge.
BotRememberLifeResult()
{
	if ( !isdefined( self.bot ) || !getdvarint( "bots_play_personalities" ) || !isdefined( self.bot.personality_life_kills ) )
		return;

	self.pers[ "bots" ][ "next_mood" ] = undefined;
	if ( self.bot.personality_life_kills )
	{
		self.pers[ "bots" ][ "dry_lives" ] = 0;
		return;
	}

	if ( !isdefined( self.pers[ "bots" ][ "dry_lives" ] ) )
		self.pers[ "bots" ][ "dry_lives" ] = 0;

	self.pers[ "bots" ][ "dry_lives" ]++;
	losses = self.pers[ "bots" ][ "dry_lives" ];
	if ( losses < 2 || randomint( 100 ) >= clamp( 42 + losses * 8, 0, 87 ) )
		return;

	impatience = 20 + ( self BotGetPersonalityValue( "risk" ) - self BotGetPersonalityValue( "patience" ) ) * 0.45;
	mood = "regroup";
	if ( !self BotStreakSpecialist() && randomint( 100 ) < clamp( impatience, 6, 55 ) )
		mood = "impatient";
	self.pers[ "bots" ][ "next_mood" ] = mood;
	self BotAiWrite( "personality", "after_loss", mood, "dry_lives=" + losses );
}

// Read the current earning life, including legitimately chained MW2 rewards.
BotRunStage()
{
	if ( !isdefined( self.pers["bots"]["skill"]["band"] ) || !getdvarint( "bots_play_killstreak" ) ||
		!getdvarint( "scr_game_hardpoints" ) ) return 0;
	run = 0;
	if ( isdefined( self.pers["bw_counter"] ) && self.pers["bw_counter"].life == self.pers["deaths"] )
		run = self.pers["bw_counter"].points;
	else if ( isdefined( self.pers["cur_kill_streak"] ) )
		run = self.pers["cur_kill_streak"];
	return BotStageFor( run );
}

BotStageFor( run )
{
	if ( run >= 18 && run < 25 ) return 4;
	if ( run >= 11 ) return 3;
	if ( run >= 7 ) return 2;
	if ( run >= 4 ) return 1;
	return 0;
}

BotPersonalityStateLoop()
{
	self endon( "disconnect" );
	self endon( "death" );

	for ( ;; )
	{
		wait 1;

		if ( !getdvarint( "bots_play_personalities" ) || !isalive( self ) )
		{
			continue;
		}

		now = gettime();

		self.bot.bw_run_stage = 0;
		if ( self BotPersonalityCriticalObjective() )
		{
			self BotSetPersonalityState( "objective_push", 6000, "critical_objective", true );
			continue;
		}

		if ( level.teambased && ( level.gametype == "sd" || level.gametype == "arena" ) && self BotPersonalityAliveTeamCount() <= 1 )
		{
			self BotSetPersonalityState( "clutch", 7000, "last_alive", true );
			continue;
		}

		stage = self BotRunStage();
		self.bot.bw_run_stage = stage;
		if ( stage && ( !isdefined( self.bot.bw_logged_stage ) || self.bot.bw_logged_stage != stage ) )
		{
			self.bot.bw_logged_stage = stage;
			self BotAiWrite( "balance", "streak", "protect", "stage=" + stage );
		}
		if ( self.health <= 25 )
		{
			self BotSetPersonalityState( "survival", 6000, "critical_health", true );
			continue;
		}

		if ( stage )
		{
			// A confident or revenge mood must not undo the decision to play safer.
			self BotSetPersonalityState( "guarded", 1400, "protect_streak", true );
			continue;
		}

		if ( self BotStreakSpecialist() && isdefined( self.pers[ "cur_kill_streak" ] ) && self.pers[ "cur_kill_streak" ] >= 5 )
		{
			self BotSetPersonalityState( "clutch", 3500, "protect_streak", false );
			continue;
		}

		if ( isdefined( self.pers[ "bots" ][ "next_mood" ] ) )
		{
			if ( !self.bot.personality_life_kills )
				self BotSetPersonalityState( self.pers[ "bots" ][ "next_mood" ], randomintrange( 8000, 16000 ), "recent_losses", true );
			self.pers[ "bots" ][ "next_mood" ] = undefined;
			continue;
		}

		if ( self.bot.personality_state_until > now )
		{
			continue;
		}

		if ( self.health <= 35 )
		{
			self BotSetPersonalityState( "survival", 6000, "low_health", false );
		}
		else if ( ( self BotGetArchetype() == "avenger" || self BotGetArchetype() == "hunter" ) && isdefined( self.killerlocation ) )
		{
			self BotSetPersonalityState( "revenge", 6000, "last_killer_alive", false );
		}
		else if ( self.bot.personality_life_kills >= 3 )
		{
			self BotSetPersonalityState( "confident", 8000, "kill_streak", false );
		}
		else
		{
			self BotSetPersonalityState( "calm", 6000, "stable", false );
		}
	}
}

BotPersonalityRecordKill()
{
	if ( isdefined( self.bot ) )
	{
		self.bot.personality_life_kills++;
	}
}

/*
	Maps high-level actions to a common priority. Existing behavior threads keep
	their implementation, while this lease prevents lower-value threads from
	stealing the bot during a short committed action.
*/
BotGetActionPriority( action )
{
	switch ( action )
	{
		case "critical_objective":
			return 100;

		case "survive":
			return 90;

		case "air_attack":
			return 80;

		case "combat":
			return 70;

		case "reload":
			return 65;

		case "objective":
			return 60;

		case "search":
			return 50;

		case "support":
			return 55;

		case "utility":
			return 30;

		case "roam":
			return 10;
	}

	return 0;
}

/*
	Optional concise decision telemetry. It is deliberately event based instead of
	printing every think tick.
*/
BotDecisionLog( action, state, reason )
{
	if ( !isdefined( reason ) )
	{
		reason = "";
	}

	self BotAiWrite( "intent", action, state, reason );

	if ( !getdvarint( "bots_debug_decisions" ) )
	{
		return;
	}

	BotBuiltinPrintConsole( "[BOT AI] " + self.name + " " + action + " " + state + " " + reason );
}

/*
	Claims a time-limited high-level action. hardDuration is the minimum commitment;
	a strictly more important action may still preempt it.
*/
BotTryClaimAction( action, duration, hardDuration, reason )
{
	now = gettime();
	priority = BotGetActionPriority( action );

	if ( !isdefined( duration ) )
	{
		duration = 1000;
	}

	if ( !isdefined( hardDuration ) )
	{
		hardDuration = 0;
	}

	if ( isdefined( self.bot.intent_name ) && self.bot.intent_name != "none" && self.bot.intent_until > now )
	{
		if ( self.bot.intent_name == action )
		{
			if ( self.bot.intent_until < now + duration )
			{
				self.bot.intent_until = now + duration;
			}

			if ( self.bot.intent_hard_until < now + hardDuration )
			{
				self.bot.intent_hard_until = now + hardDuration;
			}

			return true;
		}

		if ( priority < self.bot.intent_priority || ( now < self.bot.intent_hard_until && priority <= self.bot.intent_priority ) )
		{
			return false;
		}

		self BotDecisionLog( self.bot.intent_name, "preempted", action );
	}

	self.bot.intent_name = action;
	self.bot.intent_priority = priority;
	self.bot.intent_until = now + duration;
	self.bot.intent_hard_until = now + hardDuration;
	self.bot.intent_reason = reason;
	self BotDecisionLog( action, "start", reason );
	return true;
}

/*
	Releases only the lease owned by the caller, avoiding stale cleanup from an old
	thread erasing a newer action.
*/
BotReleaseAction( action, reason )
{
	if ( !isdefined( self.bot.intent_name ) || self.bot.intent_name != action )
	{
		return;
	}

	self BotDecisionLog( action, "stop", reason );
	self.bot.intent_name = "none";
	self.bot.intent_priority = 0;
	self.bot.intent_until = 0;
	self.bot.intent_hard_until = 0;
	self.bot.intent_reason = "";
}

BotActionIs( action )
{
	return isdefined( self.bot.intent_name ) && self.bot.intent_name == action && self.bot.intent_until > gettime();
}

BotActionBlocksPriority( priority )
{
	return isdefined( self.bot.intent_name ) && self.bot.intent_name != "none" && self.bot.intent_until > gettime() && self.bot.intent_priority >= priority;
}

/*
	Sets the bot to prioritize the objective over targeting enemies
*/
SetPriorityObjective()
{
	self.bot.prio_objective = true;
	self BotTryClaimAction( "critical_objective", 12000, 2500, "objective_use" );
	self notify( "kill_goal" );
}

/*
	Clears the bot's priority objective to allow the bot to target enemies automatically again
*/
ClearPriorityObjective()
{
	self.bot.prio_objective = false;
	self BotReleaseAction( "critical_objective", "objective_complete" );
	self notify( "kill_goal" );
}

/*
	Sets the aim position of the bot
*/
SetScriptAimPos( pos )
{
	self.bot.script_aimpos = pos;
}

/*
	Clears the aim position of the bot
*/
ClearScriptAimPos()
{
	self SetScriptAimPos( undefined );
}

/*
	Returns the aim position of the bot
*/
GetScriptAimPos()
{
	return self.bot.script_aimpos;
}

/*
	Returns if the bot has a aim pos
*/
HasScriptAimPos()
{
	return isdefined( self GetScriptAimPos() );
}

/*
	Sets the bot's javelin target location
*/
SetBotJavelinLocation( loc )
{
	self.bot.jav_loc = loc;
	self notify( "new_enemy" );
}

/*
	Clears the bot's javelin location
*/
ClearBotJavelinLocation()
{
	self SetBotJavelinLocation( undefined );
}

// A sound, a minimap pulse and a callout give positions with finite accuracy.
// They can turn the head or inform a route, never create a visible target.
BotUncertainPoint( pos, radius )
{
	yaw = randomfloatrange( -180, 180 );
	return pos + anglestoforward( ( 0, yaw, 0 ) ) * randomfloatrange( radius * 0.3, radius );
}

BotRememberCue( pos, source, confidence )
{
	if ( !isdefined( self.bot ) || !isdefined( pos ) || isdefined( self.bot.blinded ) || self isusingremote() )
		return false;

	now = gettime();
	// Repeated steps or automatic fire cannot restart a pending response
	// to the same stimulus indefinitely.
	if ( isdefined( self.bot.cue_pos ) && self.bot.cue_ready > now && self.bot.cue_source == source )
		return false;
	if ( isdefined( self.bot.cue_until ) && now < self.bot.cue_until && self.bot.cue_confidence > confidence )
		return false;

	delay = randomintrange( 130, 270 ) + ( 7 - self.pers[ "bots" ][ "skill" ][ "base" ] ) * 28;
	if ( source == "team" )
		delay += randomintrange( 180, 440 );

	self.bot.cue_source = source;
	self.bot.cue_pos = pos;
	self.bot.cue_confidence = confidence;
	self.bot.cue_ready = now + delay;
	self.bot.cue_until = self.bot.cue_ready + randomintrange( 480, 900 );
	if ( self BotAiRateAllowed( "perception", 1400 ) )
		self BotAiWrite( "perception", "cue", source, "delay_ms=" + delay + ",confidence=" + confidence );

	return true;
}

// Support actions may act on a recent sighting or a delayed report. No
// entity reference escapes this function, even if the contact is still alive.
BotRecentContact( visualAge, cueGrace )
{
	if ( !isdefined( self.bot ) || isdefined( self.bot.blinded ) || self isusingremote() )
		return undefined;

	now = gettime();
	if ( isdefined( self.bot.last_visual_at ) && now - self.bot.last_visual_at <= visualAge )
		return self.bot.last_visual_pos;
	if ( isdefined( self.bot.cue_pos ) && now >= self.bot.cue_ready && now <= self.bot.cue_until + cueGrace )
		return self.bot.cue_pos;
	return undefined;
}

BotContactEstimate( obj )
{
	if ( !isdefined( obj ) || !isdefined( obj.last_seen_pos ) )
		return undefined;
	if ( !obj.no_trace_time )
		return obj.last_seen_pos;

	// Extrapolate a short stride, then widen the search without reading the
	// target's subsequent movement. Keep one estimate per decision window.
	bucket = int( obj.no_trace_time / 550 );
	if ( isdefined( obj.estimate_bucket ) && obj.estimate_bucket == bucket )
		return obj.estimate_pos;

	age = obj.no_trace_time * 0.001;
	velocity = obj.last_seen_velocity;
	if ( lengthsquared( velocity ) > 300 * 300 )
		velocity = vectornormalize( velocity ) * 300;

	lead = clamp( age, 0.0, 0.42 );
	pos = obj.last_seen_pos + ( velocity[ 0 ], velocity[ 1 ], 0 ) * lead;
	radius = clamp( age * 48, 5, 245 );
	obj.estimate_bucket = bucket;
	obj.estimate_pos = BotUncertainPoint( pos, radius );
	return obj.estimate_pos;
}

BotInvestigationPoint( pos )
{
	if ( !isdefined( pos ) || !isdefined( level.waypoints ) || !level.waypoints.size )
		return pos;

	index = getNearestWaypoint( pos );
	if ( isdefined( index ) && index >= 0 && distancesquared( pos, level.waypoints[ index ].origin ) < 300 * 300 )
		return level.waypoints[ index ].origin;

	return pos;
}

// Preserve the public adapter for scripts which signal an attack.
setAttacker( att )
{
	self.bot.target_this_frame = att;
	self.bot.attacker_hint_until = gettime() + 150;
}

/*
	Sets the script enemy for a bot.
*/
SetScriptEnemy( enemy, offset )
{
	self.bot.script_target = enemy;
	self.bot.script_target_offset = offset;
}

/*
	Removes the script enemy of the bot.
*/
ClearScriptEnemy()
{
	self SetScriptEnemy( undefined, undefined );
}

/*
	Returns the entity of the bot's target.
*/
getThreat()
{
	if ( !isdefined( self.bot.target ) )
	{
		return undefined;
	}
	
	return self.bot.target.entity;
}

/*
	Returns if the bot has a script enemy.
*/
HasScriptEnemy()
{
	return ( isdefined( self.bot.script_target ) );
}

/*
	Returns if the bot has a threat.
*/
hasThreat()
{
	return ( isdefined( self getThreat() ) );
}

/*
	If the player is defusing
*/
isDefusing()
{
	return ( isdefined( self.isdefusing ) && self.isdefusing );
}

/*
	If the play is planting
*/
isPlanting()
{
	return ( isdefined( self.isplanting ) && self.isplanting );
}

/*
	If the player is carrying a bomb
*/
isBombCarrier()
{
	return ( isdefined( self.isbombcarrier ) && self.isbombcarrier );
}

/*
	If the site is in use
*/
isInUse()
{
	return ( isdefined( self.inuse ) && self.inuse );
}

/*
	If the player is in laststand
*/
inLastStand()
{
	return ( isdefined( self.laststand ) && self.laststand );
}

/*
	Is being revived
*/
isBeingRevived()
{
	return ( isdefined( self.beingrevived ) && self.beingrevived );
}

/*
	If the player is in final stand
*/
inFinalStand()
{
	return ( isdefined( self.infinalstand ) && self.infinalstand );
}

/*
	If the player is the flag carrier
*/
isFlagCarrier()
{
	// carryFlag contains the attached flag model name, not a boolean. IW4 cannot
	// cast that string to bool; the gametype clears the field to undefined when
	// the flag is dropped or scored.
	return isdefined( self.carryflag );
}

/*
	Returns if we are stunned.
*/
isStunned()
{
	return ( isdefined( self.concussionendtime ) && self.concussionendtime > gettime() );
}

/*
	Returns if we are beingArtilleryShellshocked
*/
isArtShocked()
{
	return ( isdefined( self.beingartilleryshellshocked ) && self.beingartilleryshellshocked );
}

/*
	Returns a valid grenade launcher weapon
*/
getValidTube()
{
	weaps = self getweaponslistall();
	
	for ( i = 0; i < weaps.size; i++ )
	{
		weap = weaps[ i ];
		
		if ( !self getammocount( weap ) )
		{
			continue;
		}
		
		if ( ( issubstr( weap, "gl_" ) && !issubstr( weap, "_gl_" ) ) || maps\mp\bots\_bw_secondary::isTube( weap ) )
		{
			return weap;
		}
	}
	
	return undefined;
}

/*
	iw5
*/
allowClassChoiceUtil()
{
	entry = tablelookup( "mp/gametypesTable.csv", 0, level.gametype, 4 );
	
	if ( !isdefined( entry ) || entry == "" )
	{
		return true;
	}
	
	return int( entry );
}

/*
	iw5
*/
allowTeamChoiceUtil()
{
	entry = tablelookup( "mp/gametypesTable.csv", 0, level.gametype, 5 );
	
	if ( !isdefined( entry ) || entry == "" )
	{
		return true;
	}
	
	return int( entry );
}

/*
	helper
*/
waittill_either_return_( str1, str2 )
{
	self endon( str1 );
	self waittill( str2 );
	return true;
}

/*
	Returns which string gets notified first
*/
waittill_either_return( str1, str2 )
{
	if ( !isdefined( self waittill_either_return_( str1, str2 ) ) )
	{
		return str1;
	}
	
	return str2;
}

/*
	Returns a random grenade in the bot's inventory.
*/
getValidGrenade()
{
	grenadeTypes = [];
	grenadeTypes[ grenadeTypes.size ] = "frag_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "smoke_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "flash_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "concussion_grenade_mp";
	grenadeTypes[ grenadeTypes.size ] = "semtex_mp";
	grenadeTypes[ grenadeTypes.size ] = "throwingknife_mp";
	
	possibles = [];
	
	for ( i = 0; i < grenadeTypes.size; i++ )
	{
		if ( !self hasweapon( grenadeTypes[ i ] ) )
		{
			continue;
		}
		
		if ( !self getammocount( grenadeTypes[ i ] ) )
		{
			continue;
		}
		
		possibles[ possibles.size ] = grenadeTypes[ i ];
	}
	
	return random( possibles );
}

/*
	Returns whether a grenade can damage the thrower or nearby teammates.
*/
grenadeIsLethal( nade )
{
	return ( nade == "frag_grenade_mp" || nade == "semtex_mp" );
}

/*
	Avoids throws that are likely to punish the bot's own team. Smoke is harmless
	here and is allowed through this check.
*/
botGrenadeIsSafe( pos, nade )
{
	if ( !isdefined( pos ) || nade == "smoke_grenade_mp" )
	{
		return true;
	}

	radius = 190;

	if ( grenadeIsLethal( nade ) )
	{
		radius = 280;

		if ( distancesquared( self.origin, pos ) < radius * radius )
		{
			return false;
		}
	}

	if ( !level.teambased )
	{
		return true;
	}

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( player == self || !isalive( player ) || player.team != self.team )
		{
			continue;
		}

		if ( distancesquared( player.origin, pos ) < radius * radius )
		{
			return false;
		}
	}

	return true;
}

/*
	Chooses the offhand that fits a known target position instead of selecting
	randomly. The normal inventory rules still decide what is available.
*/
getBestGrenadeForPosition( pos, targetVisible )
{
	frag = undefined;
	semtex = undefined;
	knife = undefined;
	tactical = undefined;
	smokeNade = undefined;

	if ( self hasweapon( "frag_grenade_mp" ) && self getammocount( "frag_grenade_mp" ) )
	{
		frag = "frag_grenade_mp";
	}

	if ( self hasweapon( "semtex_mp" ) && self getammocount( "semtex_mp" ) )
	{
		semtex = "semtex_mp";
	}

	if ( self hasweapon( "throwingknife_mp" ) && self getammocount( "throwingknife_mp" ) )
	{
		knife = "throwingknife_mp";
	}

	if ( self hasweapon( "concussion_grenade_mp" ) && self getammocount( "concussion_grenade_mp" ) )
	{
		tactical = "concussion_grenade_mp";
	}
	else if ( self hasweapon( "flash_grenade_mp" ) && self getammocount( "flash_grenade_mp" ) )
	{
		tactical = "flash_grenade_mp";
	}

	if ( self hasweapon( "smoke_grenade_mp" ) && self getammocount( "smoke_grenade_mp" ) )
	{
		smokeNade = "smoke_grenade_mp";
	}

	if ( !isdefined( pos ) )
	{
		return self getValidGrenade();
	}

	dist = distance( self.origin, pos );
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	if ( targetVisible && isdefined( knife ) && dist > 280 && dist < 650 && self botGrenadeIsSafe( pos, knife ) && randomint( 100 ) < 12 + skill * 5 )
	{
		return knife;
	}

	// Inside lethal splash range a stun or flash is the sensible offhand.
	if ( dist < 400 )
	{
		if ( isdefined( tactical ) && self botGrenadeIsSafe( pos, tactical ) )
		{
			return tactical;
		}

		return undefined;
	}

	lethal = frag;

	if ( isdefined( semtex ) && ( targetVisible || !isdefined( frag ) ) )
	{
		lethal = semtex;
	}

	lethalChance = 52 + skill * 5;

	if ( !targetVisible )
	{
		lethalChance += 8;
	}

	if ( isdefined( lethal ) && self botGrenadeIsSafe( pos, lethal ) && randomint( 100 ) < lethalChance )
	{
		return lethal;
	}

	if ( isdefined( tactical ) && self botGrenadeIsSafe( pos, tactical ) )
	{
		return tactical;
	}

	if ( isdefined( lethal ) && self botGrenadeIsSafe( pos, lethal ) )
	{
		return lethal;
	}

	if ( isdefined( smokeNade ) )
	{
		return smokeNade;
	}

	return undefined;
}

/*
	Computes a useful aim point for a grenade landing position.
*/
botGetGrenadeAimPosition( pos, nade )
{
	dist = distancesquared( self.origin, pos );
	arc = dist / 3000;

	if ( nade == "throwingknife_mp" )
	{
		arc = dist / 16000;
	}

	return pos + ( 0, 0, self getplayerviewheight() + arc );
}

/*
	Basic launch-lane validation. It intentionally does not peek at the target's
	current hidden position; callers pass only the bot's remembered position.
*/
botGrenadePathClear( pos, nade, ignoreEnt )
{
	myEye = self geteye();
	aimpos = self botGetGrenadeAimPosition( pos, nade );
	traceIgnore = self;

	if ( isdefined( ignoreEnt ) )
	{
		traceIgnore = ignoreEnt;
	}

	if ( !bullettracepassed( myEye, aimpos, false, traceIgnore ) )
	{
		return false;
	}

	if ( nade != "throwingknife_mp" && !bullettracepassed( pos + ( 0, 0, 5 ), pos + ( 0, 0, 96 ), false, undefined ) )
	{
		return false;
	}

	return true;
}

/*
	Close frags are cooked longer; distant throws leave more fuse for flight time.
*/
botGetGrenadeCookTime( nade, pos )
{
	if ( nade != "frag_grenade_mp" || !isdefined( pos ) )
	{
		return 0.05;
	}

	dist = distance( self.origin, pos );
	time = 2.45 - ( dist - 256 ) / 700;

	if ( time < 1.15 )
	{
		time = 1.15;
	}
	else if ( time > 2.5 )
	{
		time = 2.5;
	}

	return time;
}

/*
	If the weapon is not a script weapon (bomb, killstreak, etc, grenades)
*/
isWeaponPrimary( weap )
{
	return ( maps\mp\gametypes\_weapons::isprimaryweapon( weap ) || maps\mp\gametypes\_weapons::isaltmodeweapon( weap ) );
}

/*
	If the ent is a vehicle
*/
entIsVehicle( ent )
{
	return ( ent.classname == "script_vehicle" || ent.model == "vehicle_uav_static_mp" || ent.model == "vehicle_ac130_coop" );
}

/*
	Returns if the given weapon is full auto.
*/
WeaponIsFullAuto( weap )
{
	weaptoks = strtok( weap, "_" );
	
	assert( isdefined( weaptoks[ 0 ] ) );
	assert( isstring( weaptoks[ 0 ] ) );
	
	if ( weaptoks.size == 5 && weaptoks[ 4 ] == "mp" && weaptoks[ 3 ].size > 2 && getsubstr( weaptoks[ 3 ], 0, 2 ) == "bw" )
	{
		id = getsubstr( weaptoks[ 3 ], 2 );
		if ( maps\mp\bots\_bw_profiles::profileLevel( id ) > 1 && maps\mp\bots\_bw_profiles::base( id ) == weaptoks[ 0 ] )
			return maps\mp\bots\_bw_profiles::automatic( id );
	}

	return isdefined( level.bots_fullautoguns[ weaptoks[ 0 ] ] );
}

/*
	If weap is a secondary gnade
*/
isSecondaryGrenade( gnade )
{
	return ( gnade == "concussion_grenade_mp" || gnade == "flash_grenade_mp" || gnade == "smoke_grenade_mp" );
}

/*
	If the weapon  is allowed to be dropped
*/
isWeaponDroppable( weap )
{
	return ( maps\mp\gametypes\_weapons::maydropweapon( weap ) );
}

/*
	Does a notify after a delay
*/
notifyAfterDelay( delay, not )
{
	wait delay;
	self notify( not );
}

/*
	Returns a bot to be kicked
*/
getBotToKick()
{
	bots = getBotArray();
	
	if ( !isdefined( bots ) || !isdefined( bots.size ) || bots.size <= 0 || !isdefined( bots[ 0 ] ) )
	{
		return undefined;
	}
	
	tokick = undefined;
	axis = 0;
	allies = 0;
	team = getdvar( "bots_team" );
	
	// count teams
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( bot.team == "allies" )
		{
			allies++;
		}
		else if ( bot.team == "axis" )
		{
			axis++;
		}
		else // choose bots that are not on a team first
		{
			return bot;
		}
	}
	
	// search for a bot on the other team
	if ( team == "custom" || team == "axis" )
	{
		team = "allies";
	}
	else if ( team == "autoassign" )
	{
		// get the team with the most bots
		team = "allies";
		
		if ( axis > allies )
		{
			team = "axis";
		}
	}
	else
	{
		team = "axis";
	}
	
	// get the bot on this team with lowest skill
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( bot.team != team )
		{
			continue;
		}
		
		if ( !isdefined( bot.pers ) || !isdefined( bot.pers[ "bots" ] ) || !isdefined( bot.pers[ "bots" ][ "skill" ] ) || !isdefined( bot.pers[ "bots" ][ "skill" ][ "base" ] ) )
		{
			continue;
		}
		
		if ( isdefined( tokick ) && bot.pers[ "bots" ][ "skill" ][ "base" ] > tokick.pers[ "bots" ][ "skill" ][ "base" ] )
		{
			continue;
		}
		
		tokick = bot;
	}
	
	if ( isdefined( tokick ) )
	{
		return tokick;
	}
	
	// just kick lowest skill
	for ( i = 0; i < bots.size; i++ )
	{
		bot = bots[ i ];
		
		if ( !isdefined( bot ) || !isdefined( bot.team ) )
		{
			continue;
		}
		
		if ( !isdefined( bot.pers ) || !isdefined( bot.pers[ "bots" ] ) || !isdefined( bot.pers[ "bots" ][ "skill" ] ) || !isdefined( bot.pers[ "bots" ][ "skill" ][ "base" ] ) )
		{
			continue;
		}
		
		if ( isdefined( tokick ) && bot.pers[ "bots" ][ "skill" ][ "base" ] > tokick.pers[ "bots" ][ "skill" ][ "base" ] )
		{
			continue;
		}
		
		tokick = bot;
	}
	
	return tokick;
}

/*
	Gets a player who is host
*/
GetHostPlayer()
{
	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_host() )
		{
			continue;
		}
		
		return player;
	}
	
	return undefined;
}

/*
    Waits for a host player
*/
bot_wait_for_host()
{
	host = undefined;
	
	while ( !isdefined( level ) || !isdefined( level.players ) )
	{
		wait 0.05;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		host = GetHostPlayer();
		
		if ( isdefined( host ) )
		{
			break;
		}
		
		wait 0.05;
	}
	
	if ( !isdefined( host ) )
	{
		return;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		if ( isdefined( host.pers[ "team" ] ) )
		{
			break;
		}
		
		wait 0.05;
	}
	
	if ( !isdefined( host.pers[ "team" ] ) )
	{
		return;
	}
	
	for ( i = getdvarfloat( "bots_main_waitForHostTime" ); i > 0; i -= 0.05 )
	{
		if ( host.pers[ "team" ] == "allies" || host.pers[ "team" ] == "axis" )
		{
			break;
		}
		
		wait 0.05;
	}
}

/*
	Pezbot's line sphere intersection.
	http://paulbourke.net/geometry/circlesphere/raysphere.c
*/
RaySphereIntersect( start, end, spherePos, radius )
{
	// check if the start or end points are in the sphere
	r2 = radius * radius;
	
	if ( distancesquared( start, spherePos ) < r2 )
	{
		return true;
	}
	
	if ( distancesquared( end, spherePos ) < r2 )
	{
		return true;
	}
	
	// check if the line made by start and end intersect the sphere
	dp = end - start;
	a = dp[ 0 ] * dp[ 0 ] + dp[ 1 ] * dp[ 1 ] + dp[ 2 ] * dp[ 2 ];
	b = 2 * ( dp[ 0 ] * ( start[ 0 ] - spherePos[ 0 ] ) + dp[ 1 ] * ( start[ 1 ] - spherePos[ 1 ] ) + dp[ 2 ] * ( start[ 2 ] - spherePos[ 2 ] ) );
	c = spherePos[ 0 ] * spherePos[ 0 ] + spherePos[ 1 ] * spherePos[ 1 ] + spherePos[ 2 ] * spherePos[ 2 ];
	c += start[ 0 ] * start[ 0 ] + start[ 1 ] * start[ 1 ] + start[ 2 ] * start[ 2 ];
	c -= 2.0 * ( spherePos[ 0 ] * start[ 0 ] + spherePos[ 1 ] * start[ 1 ] + spherePos[ 2 ] * start[ 2 ] );
	c -= radius * radius;
	bb4ac = b * b - 4.0 * a * c;
	
	if ( abs( a ) < 0.0001 || bb4ac < 0 )
	{
		return false;
	}
	
	mu1 = ( 0 - b + sqrt( bb4ac ) ) / ( 2 * a );
	// mu2 = (0-b - sqrt(bb4ac)) / (2 * a);
	
	// intersection points of the sphere
	ip1 = start + mu1 * dp;
	// ip2 = start + mu2 * dp;
	
	myDist = distancesquared( start, end );
	
	// check if both intersection points far
	if ( distancesquared( start, ip1 ) > myDist/* && distancesquared(start, ip2) > myDist*/ )
	{
		return false;
	}
	
	dpAngles = vectortoangles( dp );
	
	// check if the point is behind us
	if ( getConeDot( ip1, start, dpAngles ) < 0/* || getConeDot(ip2, start, dpAngles) < 0*/ )
	{
		return false;
	}
	
	return true;
}

BotAddStaticSmokeVolume( origin, yaw )
{
	volume = spawnstruct();
	volume.origin = origin;
	volume.forward = anglestoforward( ( 0, yaw, 0 ) );
	volume.half_length = 220;
	volume.radius = 95;
	level.bots_static_smoke[ level.bots_static_smoke.size ] = volume;
}

/*
	Registers permanent opaque FX that are not represented by collision or the
	grenade smoke list. Positions and yaw come from mp_showdown's createFX data;
	the capsule dimensions match the hallway_smoke_light particle spread.
*/
BotInitStaticSmokeVolumes()
{
	level.bots_static_smoke = [];

	if ( getdvar( "mapname" ) != "mp_showdown" )
	{
		return;
	}

	BotAddStaticSmokeVolume( ( -3.67769, 1068.43, 50.125 ), 272 );
	BotAddStaticSmokeVolume( ( -6.20258, 693.326, 47.125 ), 272 );
	BotAddStaticSmokeVolume( ( 3.87154, -869.234, 49.125 ), 272 );
	BotAddStaticSmokeVolume( ( 698.067, 48.5627, 48.125 ), 272 );
	BotAddStaticSmokeVolume( ( -703.001, -92.0622, 64.125 ), 272 );
	BotAddStaticSmokeVolume( ( -562.924, -436.897, 50.125 ), 0 );
	BotAddStaticSmokeVolume( ( -37.0429, -443.918, 47.125 ), 0 );
	BotAddStaticSmokeVolume( ( 402.347, -446.428, 58.125 ), 0 );
	BotAddStaticSmokeVolume( ( 685.417, -194.254, 220.125 ), 88 );
	BotAddStaticSmokeVolume( ( 690.581, 391.067, 213.125 ), 88 );
	BotAddStaticSmokeVolume( ( -702.32, -215.862, 205.125 ), 88 );
	BotAddStaticSmokeVolume( ( -690.674, 374.937, 226.125 ), 88 );
	BotAddStaticSmokeVolume( ( -452.833, 582.863, 210.125 ), 180 );
	BotAddStaticSmokeVolume( ( -60.4314, 579.063, 218.125 ), 180 );
	BotAddStaticSmokeVolume( ( 339.57, 571.046, 208.125 ), 180 );
	BotAddStaticSmokeVolume( ( 351.095, -437.19, 208.125 ), 180 );
	BotAddStaticSmokeVolume( ( -375.021, -440.109, 217.125 ), 180 );
}

/*
	Returns false when the sight segment crosses one of the permanent smoke
	capsules. Five overlapping samples are enough for the short straight FX while
	keeping the per-target trace inexpensive.
*/
BotStaticSmokeTrace( start, end )
{
	if ( !isdefined( level.bots_static_smoke ) || !level.bots_static_smoke.size )
	{
		return true;
	}

	for ( i = 0; i < level.bots_static_smoke.size; i++ )
	{
		volume = level.bots_static_smoke[ i ];
		broadRadius = volume.half_length + volume.radius;

		if ( BotDistanceToSegmentSquared( volume.origin, start, end ) > broadRadius * broadRadius )
		{
			continue;
		}

		for ( offset = 0 - volume.half_length; offset <= volume.half_length; offset += 110 )
		{
			point = volume.origin + volume.forward * offset;

			if ( BotDistanceToSegmentSquared( point, start, end ) <= volume.radius * volume.radius )
			{
				return false;
			}
		}
	}

	return true;
}

BotDynamicSmokeTrace( start, end, rad )
{
	for ( i = level.bots_smokelist.count - 1; i >= 0; i-- )
	{
		nade = level.bots_smokelist.data[ i ];
		
		if ( nade.state != "smoking" )
		{
			continue;
		}
		
		if ( !RaySphereIntersect( start, end, nade.origin, rad ) )
		{
			continue;
		}
		
		return false;
	}

	return true;
}

/*
	Returns if dynamic or map-authored smoke would intersect start to end line.
*/
SmokeTrace( start, end, rad )
{
	return BotStaticSmokeTrace( start, end ) && BotDynamicSmokeTrace( start, end, rad );
}

/*
	Returns the cone dot (like fov, or distance from the center of our screen).
*/
getConeDot( to, from, dir )
{
	dirToTarget = vectornormalize( to - from );
	forward = anglestoforward( dir );
	return vectordot( dirToTarget, forward );
}

/*
	Returns the distance squared in a 2d space
*/
distancesquared2D( to, from )
{
	to = ( to[ 0 ], to[ 1 ], 0 );
	from = ( from[ 0 ], from[ 1 ], 0 );
	
	return distancesquared( to, from );
}

/*
	Rounds to the nearest whole number.
*/
Round( x )
{
	y = int( x );
	
	if ( abs( x ) - abs( y ) > 0.5 )
	{
		if ( x < 0 )
		{
			return y - 1;
		}
		else
		{
			return y + 1;
		}
	}
	else
	{
		return y;
	}
}

/*
	converts a string into a float
*/
float_old( num )
{
	setdvar( "temp_dvar_bot_util", num );
	
	return getdvarfloat( "temp_dvar_bot_util" );
}

/*
	If the string starts with
*/
isStrStart( string1, subStr )
{
	return ( getsubstr( string1, 0, subStr.size ) == subStr );
}

/*
	Parses tokens into a waypoint obj
*/
parseTokensIntoWaypoint( tokens )
{
	waypoint = spawnstruct();
	
	orgStr = tokens[ 0 ];
	orgToks = strtok( orgStr, " " );
	waypoint.origin = ( float_old( orgToks[ 0 ] ), float_old( orgToks[ 1 ] ), float_old( orgToks[ 2 ] ) );
	
	childStr = tokens[ 1 ];
	childToks = strtok( childStr, " " );
	waypoint.children = [];
	seen = [];

	for ( j = 0; j < childToks.size; j++ )
	{
		child = int( childToks[ j ] );
		// Older editor exports can list the same edge twice. Keep one entry
		// so route choice and branch counts are independent of CSV duplicates.
		if ( !isdefined( seen[ child ] ) )
		{
			waypoint.children[ waypoint.children.size ] = child;
			seen[ child ] = true;
		}
	}
	
	type = tokens[ 2 ];
	waypoint.type = type;
	
	anglesStr = tokens[ 3 ];
	
	if ( isdefined( anglesStr ) && anglesStr != "" )
	{
		anglesToks = strtok( anglesStr, " " );
		
		if ( anglesToks.size >= 3 )
		{
			waypoint.angles = ( float_old( anglesToks[ 0 ] ), float_old( anglesToks[ 1 ] ), float_old( anglesToks[ 2 ] ) );
		}
	}
	
	javStr = tokens[ 4 ];
	
	if ( isdefined( javStr ) && javStr != "" )
	{
		javToks = strtok( javStr, " " );
		
		if ( javToks.size >= 3 )
		{
			waypoint.jav_point = ( float_old( javToks[ 0 ] ), float_old( javToks[ 1 ] ), float_old( javToks[ 2 ] ) );
		}
	}
	
	// Legacy exports wrote a Javelin world position in the fourth column.
	// strtok can also collapse the empty angles field of a five-column row.
	if ( type == "javelin" && !isdefined( waypoint.jav_point ) && isdefined( waypoint.angles ) )
	{
		pos = waypoint.angles;
		if ( abs( pos[ 0 ] ) > 180 || abs( pos[ 1 ] ) > 360 || abs( pos[ 2 ] ) > 90 )
		{
			waypoint.jav_point = pos;
			waypoint.angles = vectortoangles( pos - waypoint.origin );
		}
	}

	// Optional last column, jump:x:y:z:range. Target coordinates survive
	// editor renumbering. A removed or relocated link simply stops matching.
	if ( tokens.size > 3 )
	{
		last = tokens[ tokens.size - 1 ];
		if ( isdefined( last ) && last.size >= 12 && getsubstr( last, 0, 5 ) == "jump:" )
		{
			jumpData = strtok( last, ":" );
			if ( jumpData.size == 5 )
			{
				range = int( jumpData[ 4 ] );
				if ( range >= 30 && range <= 160 )
				{
					waypoint.jump_landing = ( int( jumpData[ 1 ] ), int( jumpData[ 2 ] ), int( jumpData[ 3 ] ) );
					waypoint.jump_range = range;
				}
			}
		}
	}

	return waypoint;
}

// Split bounded blocks in the native tokenizer. Scanning every character
// in the VM can hit the script watchdog during a busy map restart. Keep
// full CSV records together, including files with Windows line endings.
getWaypointLinesFromFile( filename )
{
	result = spawnstruct();
	result.lines = [];
	if ( isdefined( level.bot_builtins ) && isdefined( level.bot_builtins[ "waypointlines" ] ) )
		return [[ level.bot_builtins[ "waypointlines" ] ]]( filename );

	// Compatibility with adapters without the IW4x stream API.
	data = BotBuiltinFileRead( filename );
	if ( !isdefined( data ) || !data.size )
		return result;

	start = 0;
	while ( start < data.size )
	{
		// getsubstr rejects large return strings even when fileread succeeded.
		stop = start + 832;
		if ( stop >= data.size )
			stop = data.size;
		else
		{
			while ( stop > start && data[ stop - 1 ] != "\n" && data[ stop - 1 ] != "\r" )
				stop--;
			if ( stop <= start )
			{
				result.lines = [];
				return result;
			}
		}

		lines = strtok( getsubstr( data, start, stop ), "\r\n" );
		foreach ( line in lines )
		{
			if ( isdefined( line ) && line.size )
				result.lines[ result.lines.size ] = line;
		}
		start = stop;
	}
	return result;
}

/*
	Loads waypoints from file
*/
readWpsFromFile( mapname )
{
	waypoints = [];
	filename = "waypoints/" + mapname + "_wp.csv";
	
	if ( !BotBuiltinFileExists( filename ) )
	{
		return waypoints;
	}
	
	res = getWaypointLinesFromFile( filename );
	
	if ( !res.lines.size )
	{
		return waypoints;
	}
	
	BotBuiltinPrintConsole( "Attempting to read waypoints from " + filename );
	
	waypointCount = int( res.lines[ 0 ] );
	if ( waypointCount < 1 || res.lines.size < waypointCount + 1 )
	{
		BotBuiltinPrintConsole( "Incomplete waypoint data: " + filename );
		return waypoints;
	}

	for ( i = 1; i <= waypointCount; i++ )
	{
		if ( !( i % 176 ) )
			wait 0.05;
		tokens = strtok( res.lines[ i ], "," );
		
		waypoint = parseTokensIntoWaypoint( tokens );
		
		waypoints[ i - 1 ] = waypoint;
	}
	
	return waypoints;
}

// Sub Base. The nearest two cover points to the charge are on the
// opposite side of the solid barrier. Place a junction in the open
// passage between the original through points, in memory only.
routeSubBasePassage( wps )
{
	if ( wps.size != 347 || getdvarint( "bots_main_debug" ) )
		return wps;
	if ( distance( wps[ 133 ].origin, ( 363, 482, 32 ) ) > 3 || distance( wps[ 153 ].origin, ( 281, 1046, 32 ) ) > 3 ||
		distance( wps[ 281 ].origin, ( 92, 874, 33 ) ) > 3 || distance( wps[ 282 ].origin, ( 86, 733, 33 ) ) > 3 )
		return wps;

	node = spawnstruct();
	node.origin = ( 308, 767, 32 );
	node.type = "stand";
	node.children = [];
	node.children[ 0 ] = 133;
	node.children[ 1 ] = 153;
	foreach ( index in node.children )
		wps[ index ].children[ wps[ index ].children.size ] = wps.size;
	wps[ wps.size ] = node;
	return wps;
}

// The stream bank is too steep from below. Keep the downhill links, and
// approach the yard by the crossing farther upstream. Editor data stays intact.
routeOvergrownBank( wps )
{
	if ( wps.size != 558 || getdvarint( "bots_main_debug" ) )
		return;
	if ( distance( wps[ 104 ].origin, ( -432, -3540, -162 ) ) > 3 || distance( wps[ 105 ].origin, ( -266, -3278, -315 ) ) > 3 ||
		distance( wps[ 87 ].origin, ( -304, -5102, -239 ) ) > 3 || distance( wps[ 361 ].origin, ( -414, -4968, -167 ) ) > 3 )
		return;
	for ( side = 0; side < 2; side++ )
	{
		index = 105;
		steep = 104;
		if ( side )
		{
			index = 87;
			steep = 361;
		}
		children = [];
		foreach ( j in wps[ index ].children )
		{
			if ( j != steep )
				children[ children.size ] = j;
		}
		if ( children.size )
			wps[ index ].children = children;
	}
}

// The two routes from the hill go through the wall above the HQ room.
// All indoor points stay connected through both doorways. Apply this only
// to the tested layout and never alter the editor's original connections.
routeEstateDoorways( wps )
{
	if ( wps.size != 447 || getdvarint( "bots_main_debug" ) )
		return;

	if ( distance( wps[ 330 ].origin, ( -569, 122, 65 ) ) > 3 || distance( wps[ 333 ].origin, ( -611, -51, 43 ) ) > 3 ||
		distance( wps[ 331 ].origin, ( -643, 148, 63 ) ) > 3 || distance( wps[ 334 ].origin, ( -689, -28, 44 ) ) > 3 )
		return;

	for ( i = 330; i <= 334; i++ )
	{
		if ( i == 332 )
			continue;
		children = [];
		foreach ( j in wps[ i ].children )
		{
			if ( ( i < 332 && j == i + 3 ) || ( i > 332 && j == i - 3 ) )
				continue;
			children[ children.size ] = j;
		}
		wps[ i ].children = children;
	}
}

// The original 328-point Wet Work export contains a disconnected chain
// beyond the deck railing. Do not select goals there in a match. Keep the
// user's CSV, editor indices and any newly connected revision untouched.
playableDeck( wps )
{
	if ( wps.size != 328 || getdvarint( "bots_main_debug" ) )
		return wps;

	offDeck = [];
	offDeck[ 282 ] = true;
	offDeck[ 283 ] = true;
	offDeck[ 284 ] = true;
	offDeck[ 286 ] = true;
	offDeck[ 287 ] = true;

	remap = [];
	result = [];
	for ( i = 0; i < wps.size; i++ )
	{
		outside = isdefined( offDeck[ i ] );
		foreach ( j in wps[ i ].children )
		{
			if ( outside != isdefined( offDeck[ j ] ) )
				return wps;
		}

		if ( outside )
		{
			pos = wps[ i ].origin;
			if ( pos[ 1 ] > -735 || pos[ 1 ] < -780 || pos[ 0 ] < 460 || pos[ 0 ] > 1300 )
				return wps;
			continue;
		}

		remap[ i ] = result.size;
		result[ result.size ] = wps[ i ];
	}

	foreach ( wp in result )
	{
		for ( i = 0; i < wp.children.size; i++ )
			wp.children[ i ] = remap[ wp.children[ i ] ];
	}

	return result;
}

/*
	Loads the waypoints. Populating everything needed for the waypoints.
*/
load_waypoints()
{
	level.waypointusage = [];
	level.waypointusage[ "allies" ] = [];
	level.waypointusage[ "axis" ] = [];
	level.waypointdanger = [];
	level.waypointdanger[ "allies" ] = [];
	level.waypointdanger[ "axis" ] = [];
	
	if ( !isdefined( level.waypoints ) )
	{
		level.waypoints = [];
	}
	
	mapname = getdvar( "mapname" );
	
	wps = readWpsFromFile( mapname );
	if ( mapname == "mp_cargoship" )
		wps = playableDeck( wps );
	if ( mapname == "mp_estate" || mapname == "mp_estate_tropical" )
		routeEstateDoorways( wps );
	if ( mapname == "mp_overgrown" )
		routeOvergrownBank( wps );
	if ( mapname == "mp_subbase" )
		wps = routeSubBasePassage( wps );
	
	if ( wps.size )
	{
		level.waypoints = wps;
		BotBuiltinPrintConsole( "Loaded " + wps.size + " waypoints from csv" );
	}
	else
	{
		switch ( mapname )
		{
			default:
				maps\mp\bots\waypoints\_custom_map::main( mapname );
				break;
		}
		
		if ( level.waypoints.size )
		{
			BotBuiltinPrintConsole( "Loaded " + level.waypoints.size + " waypoints from script" );
		}
	}
	
	if ( !level.waypoints.size )
	{
		BotBuiltinPrintConsole( "No waypoints loaded!" );
	}
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		if ( !isdefined( level.waypoints[ i ].children ) || !isdefined( level.waypoints[ i ].children.size ) )
		{
			level.waypoints[ i ].children = [];
		}
		
		if ( !isdefined( level.waypoints[ i ].origin ) )
		{
			level.waypoints[ i ].origin = ( 0, 0, 0 );
		}
		
		if ( !isdefined( level.waypoints[ i ].type ) )
		{
			level.waypoints[ i ].type = "crouch";
		}
		
		level.waypoints[ i ].childcount = undefined;
	}

	indexWaypointCells();
}

indexWaypointCells()
{
	// Refresh the spatial index after a live route change. The waypoint editor always uses a full
	// search so newly moved or deleted points are immediately reflected.
	level.bw_cells = undefined;
	if ( level.waypoints.size >= 160 && !getdvarint( "bots_main_debug" ) )
	{
		level.bw_cells = [];
		for ( i = 0; i < level.waypoints.size; i++ )
		{
			pos = level.waypoints[ i ].origin;
			x = int( ( pos[ 0 ] + 65536 ) / 320 );
			y = int( ( pos[ 1 ] + 65536 ) / 320 );
			cell = x + "_" + y;
			if ( !isdefined( level.bw_cells[ cell ] ) )
				level.bw_cells[ cell ] = [];
			slot = level.bw_cells[ cell ].size;
			level.bw_cells[ cell ][ slot ] = i;
		}
	}
}

/*
	Is bot near any of the given waypoints
*/
nearAnyOfWaypoints( dist, waypoints )
{
	dist *= dist;
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		waypoint = level.waypoints[ waypoints[ i ] ];
		
		if ( distancesquared( waypoint.origin, self.origin ) > dist )
		{
			continue;
		}
		
		return true;
	}
	
	return false;
}

/*
	Returns the waypoints that are near
*/
waypointsNear( waypoints, dist )
{
	dist *= dist;
	
	answer = [];
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		wp = level.waypoints[ waypoints[ i ] ];
		
		if ( distancesquared( wp.origin, self.origin ) > dist )
		{
			continue;
		}
		
		answer[ answer.size ] = waypoints[ i ];
	}
	
	return answer;
}

/*
	Returns nearest waypoint of waypoints
*/
getNearestWaypointOfWaypoints( waypoints )
{
	answer = undefined;
	closestDist = 2147483647;
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		waypoint = level.waypoints[ waypoints[ i ] ];
		thisDist = distancesquared( self.origin, waypoint.origin );
		
		if ( isdefined( answer ) && thisDist > closestDist )
		{
			continue;
		}
		
		answer = waypoints[ i ];
		closestDist = thisDist;
	}
	
	return answer;
}

/*
	Returns all waypoints of type
*/
getWaypointsOfType( type )
{
	answer = [];
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		wp = level.waypoints[ i ];
		
		if ( type == "camp" )
		{
			if ( wp.type != "crouch" )
			{
				continue;
			}
			
			if ( wp.children.size != 1 )
			{
				continue;
			}
		}
		else if ( type != wp.type )
		{
			continue;
		}
		
		answer[ answer.size ] = i;
	}
	
	return answer;
}

/*
	Returns the waypoint for index
*/
getWaypointForIndex( i )
{
	if ( !isdefined( i ) )
	{
		return undefined;
	}
	
	return level.waypoints[ i ];
}

/*
	Returns the friendly user name for a given map's codename
*/
getMapName( mapname )
{
	switch ( mapname )
	{
		case "mp_abandon":
			return "Carnival";
			
		case "mp_rundown":
			return "Rundown";
			
		case "mp_afghan":
			return "Afghan";
			
		case "mp_boneyard":
			return "Scrapyard";
			
		case "mp_brecourt":
			return "Wasteland";
			
		case "mp_cargoship":
			return "Wetwork";
			
		case "mp_checkpoint":
			return "Karachi";
			
		case "mp_compact":
			return "Salvage";
			
		case "mp_complex":
			return "Bailout";
			
		case "mp_crash":
			return "Crash";
			
		case "mp_cross_fire":
			return "Crossfire";
			
		case "mp_derail":
			return "Derail";
			
		case "mp_estate":
			return "Estate";
			
		case "mp_favela":
			return "Favela";
			
		case "mp_fuel2":
			return "Fuel";
			
		case "mp_highrise":
			return "Highrise";
			
		case "mp_invasion":
			return "Invasion";
			
		case "mp_killhouse":
			return "Killhouse";
			
		case "mp_nightshift":
			return "Skidrow";
			
		case "mp_nuked":
			return "Nuketown";
			
		case "oilrig":
			return "Oilrig";
			
		case "mp_quarry":
			return "Quarry";
			
		case "mp_rust":
			return "Rust";
			
		case "mp_storm":
			return "Storm";
			
		case "mp_strike":
			return "Strike";
			
		case "mp_subbase":
			return "Subbase";
			
		case "mp_terminal":
			return "Terminal";
			
		case "mp_trailerpark":
			return "Trailer Park";
			
		case "mp_overgrown":
			return "Overgrown";
			
		case "mp_underpass":
			return "Underpass";
			
		case "mp_vacant":
			return "Vacant";
			
		case "iw4_credits":
			return "IW4 Test Map";
			
		case "airport":
			return "Airport";
			
		case "co_hunted":
			return "Hunted";
			
		case "invasion":
			return "Burgertown";
			
		case "mp_bloc":
			return "Bloc";
			
		case "mp_bog_sh":
			return "Bog";
			
		case "contingency":
			return "Contingency";
			
		case "gulag":
			return "Gulag";
			
		case "so_ghillies":
			return "Pripyat";
			
		case "ending":
			return "Museum";
			
		case "af_chase":
			return "Afghan Chase";
			
		case "af_caves":
			return "Afghan Caves";
			
		case "arcadia":
			return "Arcadia";
			
		case "boneyard":
			return "Boneyard";
			
		case "cliffhanger":
			return "Cliffhanger";
			
		case "dcburning":
			return "DCBurning";
			
		case "dcemp":
			return "DCEMP";
			
		case "downtown":
			return "Downtown";
			
		case "estate":
			return "EstateSP";
			
		case "favela":
			return "FavelaSP";
			
		case "favela_escape":
			return "Favela Escape";
			
		case "roadkill":
			return "Roadkill";
			
		case "trainer":
			return "TH3 PIT";
			
		case "so_bridge":
			return "Bridge";
			
		case "dc_whitehouse":
			return "Whitehouse";
			
		case "mp_shipment_long":
			return "ShipmentLong";
			
		case "mp_shipment":
			return "Shipment";
			
		case "mp_firingrange":
			return "Firing Range";
			
		case "mp_rust_long":
			return "RustLong";
			
		case "mp_cargoship_sh":
			return "Freighter";
			
		case "mp_storm_spring":
			return "Chemical Plant";
			
		case "mp_crash_trop":
		case "mp_crash_tropical":
			return "Crash Tropical";
			
		case "mp_fav_tropical":
			return "Favela Tropical";
			
		case "mp_estate_trop":
		case "mp_estate_tropical":
			return "Estate Tropical";
			
		case "mp_bloc_sh":
			return "Forgotten City";
			
		default:
			return mapname;
	}
}

/*
	Returns a good amount of players.
*/
getGoodMapAmount( arena, teams )
{
	if ( !isdefined( arena ) ) arena = getdvar( "mapname" );
	if ( !isdefined( teams ) ) teams = level.teambased;

	switch ( arena )
	{
		case "mp_aground_ss":
		case "mp_burn_ss":
		case "mp_courtyard_ss":
		case "mp_crosswalk_ss":
		case "mp_hillside_ss":
		case "mp_restrepo_ss":
		case "mp_six_ss":
			if ( teams )
				return 8;
			return 6;

		case "mp_shipment_snow":
		case "mp_rust":
		case "iw4_credits":
		case "mp_nuked":
		case "oilrig":
		case "mp_killhouse":
		case "invasion":
		case "mp_bog_sh":
		case "co_hunted":
		case "contingency":
		case "gulag":
		case "so_ghillies":
		case "ending":
		case "af_chase":
		case "af_caves":
		case "arcadia":
		case "boneyard":
		case "cliffhanger":
		case "dcburning":
		case "dcemp":
		case "downtown":
		case "estate":
		case "favela":
		case "favela_escape":
		case "roadkill":
		case "so_bridge":
		case "trainer":
		case "dc_whitehouse":
		case "mp_shipment":
		case "mp_countdown":
		case "mp_showdown":
		case "mp_farm":
		case "mp_pipeline":
			if ( teams )
			{
				return 8;
			}
			else
			{
				return 4;
			}
			
		case "mp_summit":
		case "mp_bo2carrier":
		case "mp_bo2paintball":
		case "mp_box_hjacked":
		case "mp_backlot_snow":
		case "mp_seatown_snow":
		case "mp_vac_2_snow":
		case "mp_toujane_v2":
		case "mp_matmata_new":
		case "mp_vacant":
		case "mp_terminal":
		case "mp_nightshift":
		case "mp_favela":
		case "mp_highrise":
		case "mp_boneyard":
		case "mp_subbase":
		case "mp_firingrange":
		case "mp_fav_tropical":
		case "mp_shipment_long":
		case "mp_rust_long":
		case "mp_backlot":
		case "mp_carentan":
		case "mp_citystreets":
		case "mp_hardhat":
		case "mp_seatown":
		case "mp_bravo":
		case "mp_plaza2":
		case "mp_alpha":
		case "mp_dome":
			if ( teams )
			{
				return 12;
			}
			else
			{
				return 8;
			}
			
		case "mp_bakaara":
		case "mp_winter_bakaara":
		case "mp_bo2plaza":
		case "mp_bo2yemen":
		case "mp_waw_castle":
		case "mp_afghan":
		case "mp_crash":
		case "mp_brecourt":
		case "mp_cross_fire":
		case "mp_overgrown":
		case "mp_trailerpark":
		case "mp_underpass":
		case "mp_checkpoint":
		case "mp_quarry":
		case "mp_rundown":
		case "mp_cargoship":
		case "mp_estate":
		case "mp_bloc":
		case "mp_storm":
		case "mp_strike":
		case "mp_abandon":
		case "mp_complex":
		case "airport":
		case "mp_storm_spring":
		case "mp_crash_trop":
		case "mp_cargoship_sh":
		case "mp_estate_trop":
		case "mp_compact":
		case "mp_crash_tropical":
		case "mp_estate_tropical":
		case "mp_bloc_sh":
		case "mp_broadcast":
		case "mp_convoy":
		case "mp_crash_snow":
		case "mp_paris":
		case "mp_village":
			if ( teams )
			{
				return 14;
			}
			else
			{
				return 9;
			}
			
		case "mp_creek":
		case "mp_ad_bo2frost":
		case "mp_fuel2":
		case "mp_invasion":
		case "mp_derail":
		case "mp_underground":
			if ( teams )
			{
				return 16;
			}
			else
			{
				return 10;
			}
			
		default:
			return 8;
	}
}

/*
	Matches a num to a char
*/
keyCodeToString( a )
{
	b = "";
	
	switch ( a )
	{
		case 0:
			b = "a";
			break;
			
		case 1:
			b = "b";
			break;
			
		case 2:
			b = "c";
			break;
			
		case 3:
			b = "d";
			break;
			
		case 4:
			b = "e";
			break;
			
		case 5:
			b = "f";
			break;
			
		case 6:
			b = "g";
			break;
			
		case 7:
			b = "h";
			break;
			
		case 8:
			b = "i";
			break;
			
		case 9:
			b = "j";
			break;
			
		case 10:
			b = "k";
			break;
			
		case 11:
			b = "l";
			break;
			
		case 12:
			b = "m";
			break;
			
		case 13:
			b = "n";
			break;
			
		case 14:
			b = "o";
			break;
			
		case 15:
			b = "p";
			break;
			
		case 16:
			b = "q";
			break;
			
		case 17:
			b = "r";
			break;
			
		case 18:
			b = "s";
			break;
			
		case 19:
			b = "t";
			break;
			
		case 20:
			b = "u";
			break;
			
		case 21:
			b = "v";
			break;
			
		case 22:
			b = "w";
			break;
			
		case 23:
			b = "x";
			break;
			
		case 24:
			b = "y";
			break;
			
		case 25:
			b = "z";
			break;
			
		case 26:
			b = ".";
			break;
			
		case 27:
			b = " ";
			break;
	}
	
	return b;
}

/*
	Returns an array of all the bots in the game.
*/
getBotArray()
{
	result = [];
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_bot() )
		{
			continue;
		}
		
		result[ result.size ] = player;
	}
	
	return result;
}

/*
	We return a balanced KDTree from the waypoints.
*/
WaypointsToKDTree()
{
	kdTree = KDTree();
	
	kdTree _WaypointsToKDTree( level.waypoints, 0 );
	
	return kdTree;
}

/*
	Recurive function. We construct a balanced KD tree by sorting the waypoints using heap sort.
*/
_WaypointsToKDTree( waypoints, dem )
{
	if ( !waypoints.size )
	{
		return;
	}
	
	callbacksort = undefined;
	
	switch ( dem )
	{
		case 0:
			callbacksort = ::HeapSortCoordX;
			break;
			
		case 1:
			callbacksort = ::HeapSortCoordY;
			break;
			
		case 2:
			callbacksort = ::HeapSortCoordZ;
			break;
	}
	
	heap = NewHeap( callbacksort );
	
	for ( i = 0; i < waypoints.size; i++ )
	{
		heap HeapInsert( waypoints[ i ] );
	}
	
	sorted = [];
	
	while ( heap.data.size )
	{
		sorted[ sorted.size ] = heap.data[ 0 ];
		heap HeapRemove();
	}
	
	median = int( sorted.size / 2 ); // use divide and conq
	
	left = [];
	right = [];
	
	for ( i = 0; i < sorted.size; i++ )
	{
		if ( i < median )
		{
			right[ right.size ] = sorted[ i ];
		}
		else if ( i > median )
		{
			left[ left.size ] = sorted[ i ];
		}
	}
	
	self KDTreeInsert( sorted[ median ] );
	
	_WaypointsToKDTree( left, ( dem + 1 ) % 3 );
	
	_WaypointsToKDTree( right, ( dem + 1 ) % 3 );
}

/*
	Returns a new list.
*/
List()
{
	list = spawnstruct();
	list.count = 0;
	list.data = [];
	
	return list;
}

/*
	Adds a new thing to the list.
*/
ListAdd( thing )
{
	self.data[ self.count ] = thing;
	
	self.count++;
}

/*
	Adds to the start of the list.
*/
ListAddFirst( thing )
{
	for ( i = self.count - 1; i >= 0; i-- )
	{
		self.data[ i + 1 ] = self.data[ i ];
	}
	
	self.data[ 0 ] = thing;
	self.count++;
}

/*
	Removes the thing from the list.
*/
ListRemove( thing )
{
	for ( i = 0; i < self.count; i++ )
	{
		if ( self.data[ i ] == thing )
		{
			while ( i < self.count - 1 )
			{
				self.data[ i ] = self.data[ i + 1 ];
				i++;
			}
			
			self.data[ i ] = undefined;
			self.count--;
			break;
		}
	}
}

/*
	Returns a new KDTree.
*/
KDTree()
{
	kdTree = spawnstruct();
	kdTree.root = undefined;
	kdTree.count = 0;
	
	return kdTree;
}

/*
	Called on a KDTree. Will insert the object into the KDTree.
*/
KDTreeInsert( data ) // as long as what you insert has a .origin attru, it will work.
{
	self.root = self _KDTreeInsert( self.root, data, 0, -2147483647, -2147483647, -2147483647, 2147483647, 2147483647, 2147483647 );
}

/*
	Recurive function that insert the object into the KDTree.
*/
_KDTreeInsert( node, data, dem, x0, y0, z0, x1, y1, z1 )
{
	if ( !isdefined( node ) )
	{
		r = spawnstruct();
		r.data = data;
		r.left = undefined;
		r.right = undefined;
		r.x0 = x0;
		r.x1 = x1;
		r.y0 = y0;
		r.y1 = y1;
		r.z0 = z0;
		r.z1 = z1;
		
		self.count++;
		
		return r;
	}
	
	switch ( dem )
	{
		case 0:
			if ( data.origin[ 0 ] < node.data.origin[ 0 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 1, x0, y0, z0, node.data.origin[ 0 ], y1, z1 );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 1, node.data.origin[ 0 ], y0, z0, x1, y1, z1 );
			}
			
			break;
			
		case 1:
			if ( data.origin[ 1 ] < node.data.origin[ 1 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 2, x0, y0, z0, x1, node.data.origin[ 1 ], z1 );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 2, x0, node.data.origin[ 1 ], z0, x1, y1, z1 );
			}
			
			break;
			
		case 2:
			if ( data.origin[ 2 ] < node.data.origin[ 2 ] )
			{
				node.left = self _KDTreeInsert( node.left, data, 0, x0, y0, z0, x1, y1, node.data.origin[ 2 ] );
			}
			else
			{
				node.right = self _KDTreeInsert( node.right, data, 0, x0, y0, node.data.origin[ 2 ], x1, y1, z1 );
			}
			
			break;
	}
	
	return node;
}

/*
	Called on a KDTree, will return the nearest object to the given origin.
*/
KDTreeNearest( origin )
{
	if ( !isdefined( self.root ) )
	{
		return undefined;
	}
	
	return self _KDTreeNearest( self.root, origin, self.root.data, distancesquared( self.root.data.origin, origin ), 0 );
}

/*
	Recurive function that will retrieve the closest object to the query.
*/
_KDTreeNearest( node, point, closest, closestdist, dem )
{
	if ( !isdefined( node ) )
	{
		return closest;
	}
	
	thisDis = distancesquared( node.data.origin, point );
	
	if ( thisDis < closestdist )
	{
		closestdist = thisDis;
		closest = node.data;
	}
	
	if ( node Rectdistancesquared( point ) < closestdist )
	{
		near = node.left;
		far = node.right;
		
		if ( point[ dem ] > node.data.origin[ dem ] )
		{
			near = node.right;
			far = node.left;
		}
		
		closest = self _KDTreeNearest( near, point, closest, closestdist, ( dem + 1 ) % 3 );
		
		closest = self _KDTreeNearest( far, point, closest, distancesquared( closest.origin, point ), ( dem + 1 ) % 3 );
	}
	
	return closest;
}

/*
	Called on a rectangle, returns the distance from origin to the rectangle.
*/
Rectdistancesquared( origin )
{
	dx = 0;
	dy = 0;
	dz = 0;
	
	if ( origin[ 0 ] < self.x0 )
	{
		dx = origin[ 0 ] - self.x0;
	}
	else if ( origin[ 0 ] > self.x1 )
	{
		dx = origin[ 0 ] - self.x1;
	}
	
	if ( origin[ 1 ] < self.y0 )
	{
		dy = origin[ 1 ] - self.y0;
	}
	else if ( origin[ 1 ] > self.y1 )
	{
		dy = origin[ 1 ] - self.y1;
	}
	
	
	if ( origin[ 2 ] < self.z0 )
	{
		dz = origin[ 2 ] - self.z0;
	}
	else if ( origin[ 2 ] > self.z1 )
	{
		dz = origin[ 2 ] - self.z1;
	}
	
	return dx * dx + dy * dy + dz * dz;
}

/*
	Does the extra check when adding bots
*/
doExtraCheck()
{
	maps\mp\bots\_bot_internal::checkTheBots();
}

/*
	A heap invarient comparitor, used for objects, objects with a higher X coord will be first in the heap.
*/
HeapSortCoordX( item, item2 )
{
	return item.origin[ 0 ] > item2.origin[ 0 ];
}

/*
	A heap invarient comparitor, used for objects, objects with a higher Y coord will be first in the heap.
*/
HeapSortCoordY( item, item2 )
{
	return item.origin[ 1 ] > item2.origin[ 1 ];
}

/*
	A heap invarient comparitor, used for objects, objects with a higher Z coord will be first in the heap.
*/
HeapSortCoordZ( item, item2 )
{
	return item.origin[ 2 ] > item2.origin[ 2 ];
}

/*
	A heap invarient comparitor, used for numbers, numbers with the highest number will be first in the heap.
*/
Heap( item, item2 )
{
	return item > item2;
}

/*
	A heap invarient comparitor, used for numbers, numbers with the lowest number will be first in the heap.
*/
ReverseHeap( item, item2 )
{
	return item < item2;
}

/*
	A heap invarient comparitor, used for traces. Wanting the trace with the largest length first in the heap.
*/
HeapTraceFraction( item, item2 )
{
	return item[ "fraction" ] > item2[ "fraction" ];
}

/*
	Returns a new heap.
*/
NewHeap( compare )
{
	heap_node = spawnstruct();
	heap_node.data = [];
	heap_node.compare = compare;
	
	return heap_node;
}

/*
	Inserts the item into the heap. Called on a heap.
*/
HeapInsert( item )
{
	insert = self.data.size;
	self.data[ insert ] = item;
	
	current = insert + 1;
	
	while ( current > 1 )
	{
		last = current;
		current = int( current / 2 );
		
		if ( ![[ self.compare ]]( item, self.data[ current - 1 ] ) )
		{
			break;
		}
		
		self.data[ last - 1 ] = self.data[ current - 1 ];
		self.data[ current - 1 ] = item;
	}
}

/*
	Helper function to determine what is the next child of the bst.
*/
_HeapNextChild( node, hsize )
{
	left = node * 2;
	right = left + 1;
	
	if ( left > hsize )
	{
		return -1;
	}
	
	if ( right > hsize )
	{
		return left;
	}
	
	if ( [[ self.compare ]]( self.data[ left - 1 ], self.data[ right - 1 ] ) )
	{
		return left;
	}
	else
	{
		return right;
	}
}

/*
	Removes an item from the heap. Called on a heap.
*/
HeapRemove()
{
	remove = self.data.size;
	
	if ( !remove )
	{
		return remove;
	}
	
	move = self.data[ remove - 1 ];
	self.data[ 0 ] = move;
	self.data[ remove - 1 ] = undefined;
	remove--;
	
	if ( !remove )
	{
		return remove;
	}
	
	last = 1;
	next = self _HeapNextChild( 1, remove );
	
	while ( next != -1 )
	{
		if ( [[ self.compare ]]( move, self.data[ next - 1 ] ) )
		{
			break;
		}
		
		self.data[ last - 1 ] = self.data[ next - 1 ];
		self.data[ next - 1 ] = move;
		
		last = next;
		next = self _HeapNextChild( next, remove );
	}
	
	return remove;
}

/*
	A heap invarient comparitor, used for the astar's nodes, wanting the node with the lowest f to be first in the heap.
*/
ReverseHeapAStar( item, item2 )
{
	return item.f < item2.f;
}

/*
	Removes the waypoint usage
*/
RemoveWaypointUsage( wp, team )
{
	if ( !isdefined( level.waypointusage ) )
	{
		return;
	}
	
	wpstr = wp + "";
	
	if ( !isdefined( level.waypointusage[ team ][ wpstr ] ) )
	{
		return;
	}
	
	level.waypointusage[ team ][ wpstr ]--;
	
	if ( level.waypointusage[ team ][ wpstr ] <= 0 )
	{
		level.waypointusage[ team ][ wpstr ] = undefined;
	}
}

/*
	Will linearly search for the nearest waypoint to pos that has a direct line of sight.
*/
getNearestWaypointWithSight( pos )
{
	candidate = undefined;
	dist = 2147483647;
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		curdis = distancesquared( level.waypoints[ i ].origin, pos );

		// Avoid ray tests for hundreds of nodes already known to be farther away.
		if ( curdis > dist || !bullettracepassed( pos + ( 0, 0, 15 ), level.waypoints[ i ].origin + ( 0, 0, 15 ), false, undefined ) )
		{
			continue;
		}
		
		dist = curdis;
		candidate = i;
	}
	
	return candidate;
}

/*
	Search the surrounding cells and use the exact full search for outliers.
*/
getNearestWaypoint( pos )
{
	candidate = undefined;
	dist = 2147483647;
	if ( isdefined( level.bw_cells ) )
	{
		cx = int( ( pos[ 0 ] + 65536 ) / 320 );
		cy = int( ( pos[ 1 ] + 65536 ) / 320 );
		for ( x = cx - 1; x <= cx + 1; x++ )
		{
			for ( y = cy - 1; y <= cy + 1; y++ )
			{
				cell = x + "_" + y;
				if ( !isdefined( level.bw_cells[ cell ] ) )
					continue;

				foreach ( i in level.bw_cells[ cell ] )
				{
					curdis = distancesquared( level.waypoints[ i ].origin, pos );
					if ( curdis < dist || ( curdis == dist && i < candidate ) )
					{
						dist = curdis;
						candidate = i;
					}
				}
			}
		}

		// Anything outside the nine cells is at least one full cell away.
		if ( dist < 320 * 320 )
			return candidate;
	}
	
	for ( i = level.waypoints.size - 1; i >= 0; i-- )
	{
		curdis = distancesquared( level.waypoints[ i ].origin, pos );
		
		if ( curdis > dist )
		{
			continue;
		}
		
		dist = curdis;
		candidate = i;
	}
	
	return candidate;
}

/*
	Squared distance from a point to a world-space line segment.
*/
BotDistanceToSegmentSquared( point, start, finish )
{
	segment = finish - start;
	segmentLengthSq = lengthsquared( segment );

	if ( segmentLengthSq <= 1 )
	{
		return distancesquared( point, start );
	}

	t = vectordot( point - start, segment ) / segmentLengthSq;

	if ( t < 0 )
	{
		t = 0;
	}
	else if ( t > 1 )
	{
		t = 1;
	}

	nearest = start + segment * t;
	return distancesquared( point, nearest );
}

/*
	Moves an A* node whose score improved back toward the root of the heap.
	AStarSearch updates existing open nodes in place, so inserting them again would
	leave a duplicate while doing nothing would violate the heap invariant.
*/
HeapAStarRescore( item )
{
	current = 0;

	for ( i = 0; i < self.data.size; i++ )
	{
		if ( self.data[ i ].index == item.index )
		{
			current = i + 1;
			break;
		}
	}

	while ( current > 1 )
	{
		last = current;
		current = int( current / 2 );

		if ( ![[ self.compare ]]( item, self.data[ current - 1 ] ) )
		{
			break;
		}

		self.data[ last - 1 ] = self.data[ current - 1 ];
		self.data[ current - 1 ] = item;
	}
}

/*
	Marks a real-space danger corridor, not a fixed number of waypoint hops. This
	behaves consistently on graphs whose adjacent nodes range from a few units to
	several hundred units apart. FFA memories are private; team modes share them.
*/
MarkWaypointDanger( team, pos, duration, sourcePos )
{
	if ( !isdefined( level.waypoints ) || !level.waypoints.size )
	{
		return;
	}

	if ( !isdefined( sourcePos ) )
	{
		sourcePos = pos;
	}

	if ( level.teambased && ( !isdefined( team ) || !isdefined( level.waypointdanger ) || !isdefined( level.waypointdanger[ team ] ) ) )
	{
		return;
	}

	if ( !level.teambased && !isdefined( self.pers[ "bots" ][ "waypointdanger" ] ) )
	{
		self.pers[ "bots" ][ "waypointdanger" ] = [];
	}

	radius = 320;
	radiusSq = radius * radius;
	expires = gettime() + duration;

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		distSq = BotDistanceToSegmentSquared( wp.origin, pos, sourcePos );

		if ( distSq > radiusSq )
		{
			continue;
		}

		weight = 0.25 + ( 1.0 - sqrt( distSq ) / radius ) * 0.75;
		key = i + "";
		entry = undefined;

		if ( level.teambased )
		{
			entry = level.waypointdanger[ team ][ key ];
		}
		else
		{
			entry = self.pers[ "bots" ][ "waypointdanger" ][ key ];
		}

		if ( !isdefined( entry ) )
		{
			entry = spawnstruct();
			entry.expires = expires;
			entry.weight = weight;
		}
		else
		{
			if ( entry.expires < expires )
			{
				entry.expires = expires;
			}

			if ( entry.weight < weight )
			{
				entry.weight = weight;
			}
		}

		if ( level.teambased )
		{
			level.waypointdanger[ team ][ key ] = entry;
		}
		else
		{
			self.pers[ "bots" ][ "waypointdanger" ][ key ] = entry;
		}
	}
}

BotRecoveryEntry( start, fallback )
{
	// A Euclidean nearest node can be above the player's head or just
	// behind a failed ledge. Find an alternative exit at foot level.
	best = fallback;
	score = 260 * 260;
	from = start + ( 0, 0, 16 );
	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		if ( wp.children.size < 2 || ( isdefined( self.bot.failed_wp ) && i == self.bot.failed_wp ) )
			continue;
		sq = distancesquared( wp.origin, start );
		if ( sq > score || sq < 36 * 36 || abs( wp.origin[ 2 ] - start[ 2 ] ) > 45 )
			continue;

		to = wp.origin + ( 0, 0, 16 );
		if ( !bullettracepassed( from, to, false, self ) || distancesquared( playerphysicstrace( from, to, false, self ), to ) > 12 * 12 )
			continue;
		edge = distancesquared( wp.origin, self.bot.nav_failed_pos );
		if ( edge < 82 * 82 )
			continue;

		best = i;
		score = sq;
	}
	return best;
}

/*
	Modified Pezbot astar search.
	This makes use of sets for quick look up and a heap for a priority queue instead of simple lists which require to linearly search for elements everytime.
	It is also modified to make paths with bots already on more expensive and will try a less congested path first. Thus spliting up the bots onto more paths instead of just one (the smallest).
*/
AStarSearch( start, goal, team, greedy_path, route_seed )
{
	open = NewHeap( ::ReverseHeapAStar ); // heap
	searchTime = gettime();
	openset = []; // set for quick lookup
	closed = []; // set for quick lookup
	riskFactor = self BotGetPersonalityValue( "risk" ) / 100.0;
	flankFactor = self BotGetPersonalityValue( "flank" ) / 100.0;
	mobilityFactor = self BotGetPersonalityValue( "mobility" ) / 100.0;
	dangerScale = 1.35 - riskFactor * 0.90;
	trafficScale = 0.30 + flankFactor * 0.45;
	routeVariationScale = 0.55 + flankFactor * 0.90;
	routeStyle = self BotGetRouteStyle();
	routePreferenceSeed = route_seed;
	explorationStrength = 0;
	directDistance = distance( start, goal );
	directVector = goal - start;
	deviationScale = directDistance * 0.35;

	if ( deviationScale < 384 )
	{
		deviationScale = 384;
	}
	else if ( deviationScale > 1200 )
	{
		deviationScale = 1200;
	}

	if ( routeStyle == "direct" )
	{
		routeVariationScale = 0.18;
		trafficScale *= 0.75;
		routePreferenceSeed = self BotGetTeamTacticSeed();
	}
	else if ( routeStyle == "lane_left" || routeStyle == "lane_right" )
	{
		routeVariationScale = 1.25;
		trafficScale *= 1.15;
		explorationStrength = 0.14;
		routePreferenceSeed = self BotGetTeamTacticSeed();

		if ( routeStyle == "lane_right" )
		{
			routePreferenceSeed += 809;
		}
		else
		{
			routePreferenceSeed += 101;
		}
	}
	else if ( routeStyle == "deep" )
	{
		routeVariationScale = 1.80;
		trafficScale *= 1.25;
		explorationStrength = 0.48;
		routePreferenceSeed = self BotGetTeamTacticSeed() + 1601;
	}
	else if ( routeStyle == "hold" )
	{
		routeVariationScale = 0.65;
		trafficScale *= 0.65;
		routePreferenceSeed = self BotGetTeamTacticSeed() + 401;
	}
	
	
	// An escort should not pay the full congestion cost for its own
	// carrier's route. A runner returning home still respects danger.
	transit = isdefined( self.bot ) && isdefined( self.bot.objective_run ) &&
		isdefined( self.bot.script_goal ) && self.bot.script_goal == goal;
	if ( transit && self.bot.objective_run == "escort" )
	{
		trafficScale *= 0.30;
		explorationStrength *= 0.35;
		routeVariationScale *= 0.45;
	}
	else if ( transit && self.bot.objective_run == "deliver" )
	{
		trafficScale *= 0.56;
		dangerScale *= 1.22;
		explorationStrength *= 0.45;
		routeVariationScale *= 0.65;
	}

	startWp = getNearestWaypoint( start );
	
	if ( !isdefined( startWp ) )
	{
		return [];
	}
	
	_startwp = undefined;
	
	if ( !bullettracepassed( start + ( 0, 0, 15 ), level.waypoints[ startWp ].origin + ( 0, 0, 15 ), false, undefined ) )
	{
		_startwp = getNearestWaypointWithSight( start );
	}
	
	if ( isdefined( _startwp ) )
	{
		startWp = _startwp;
	}
	
	
	if ( isdefined( self.bot.nav_failed_pos ) && self.bot.nav_failed_until > searchTime &&
		distancesquared( start, self.bot.nav_failed_pos ) < 230 * 230 )
		startWp = self BotRecoveryEntry( start, startWp );

	goalWp = getNearestWaypoint( goal );
	
	if ( !isdefined( goalWp ) )
	{
		return [];
	}
	
	_goalwp = undefined;
	near = level.waypoints[ goalWp ].origin;
	if ( !bullettracepassed( goal + ( 0, 0, 15 ), near + ( 0, 0, 15 ), false, undefined ) )
	{
		// Some authored markers sit just inside a floor or a solid bomb model.
		// A trace starting there can select a distant, unrelated floor.
		if ( distancesquared( near, goal ) > 52 * 52 || abs( goal[ 2 ] - near[ 2 ] ) > 42 )
			_goalwp = getNearestWaypointWithSight( goal );
	}
	
	if ( isdefined( _goalwp ) )
	{
		// A low ray from a bomb or flag inside a prop can emerge through a gap
		// below it. A distant visible node would leave the bot trying to walk
		// through that prop for the entire final leg (Pipeline's rail yard).
		distant = distancesquared( level.waypoints[ _goalwp ].origin, goal ) > 265 * 265;
		local = distancesquared( near, goal ) <= 164 * 164 && abs( near[ 2 ] - goal[ 2 ] ) < 49;
		if ( !distant || !local )
			goalWp = _goalwp;
		else if ( self BotAiRateAllowed( "route_endpoint", 3500 ) )
			self BotAiWrite( "movement", "route_endpoint", "nearby", "chosen=" + goalWp + ",distant=" + _goalwp );
	}
	
	
	node = spawnstruct();
	node.g = 0; // path dist so far
	node.h = distance( level.waypoints[ startWp ].origin, level.waypoints[ goalWp ].origin ); // admissible linear-distance heuristic
	node.f = node.h + node.g; // combine path dist and heru, use reverse heap to sort the priority queue by this attru
	node.index = startWp;
	node.parent = undefined; // we are start, so we have no parent
	
	// push node onto queue
	openset[ node.index + "" ] = node;
	open HeapInsert( node );
	
	// while the queue is not empty
	while ( open.data.size )
	{
		// pop bestnode from queue
		bestNode = open.data[ 0 ];
		open HeapRemove();
		bestNodeStr = bestNode.index + "";
		openset[ bestNodeStr ] = undefined;
		wp = level.waypoints[ bestNode.index ];
		
		// check if we made it to the goal
		if ( bestNode.index == goalWp )
		{
			path = [];
			
			while ( isdefined( bestNode ) )
			{
				bestNodeStr = bestNode.index + "";
				
				if ( level.teambased && isdefined( team ) && isdefined( level.waypointusage ) )
				{
					if ( !isdefined( level.waypointusage[ team ][ bestNodeStr ] ) )
					{
						level.waypointusage[ team ][ bestNodeStr ] = 0;
					}
					
					level.waypointusage[ team ][ bestNodeStr ]++;
				}
				
				// construct path
				path[ path.size ] = bestNode.index;
				
				bestNode = bestNode.parent;
			}
			
			return path;
		}
		
		// for each child of bestnode
		for ( i = wp.children.size - 1; i >= 0; i-- )
		{
			child = wp.children[ i ];
			if ( isdefined( bestNode.parent ) && bestNode.parent.index == child )
				continue;

			childStr = child + "";
			// All traversal costs are non-negative. Discard provably worse
			// paths before computing lane, congestion and danger penalties.
			if ( isdefined( closed[ childStr ] ) && closed[ childStr ].g <= bestNode.g )
				continue;
			if ( isdefined( openset[ childStr ] ) && openset[ childStr ].g <= bestNode.g )
				continue;

			childWp = level.waypoints[ child ];
			
			penalty = 1.0;
			
			if ( level.teambased && !greedy_path && !self.bot.air_escape_active && isdefined( team ) && isdefined( level.waypointusage ) )
			{
				if ( isdefined( level.waypointusage[ team ][ childStr ] ) )
				{
					// Penalize the second bot already, rather than waiting until a
					// corridor has multiple bots committed to it.
					penalty += level.waypointusage[ team ][ childStr ] * trafficScale;
				}
			}
			
			dangerEntry = undefined;

			if ( !greedy_path && !self.bot.air_escape_active )
			{
				if ( level.teambased && isdefined( team ) && isdefined( level.waypointdanger ) && isdefined( level.waypointdanger[ team ] ) )
				{
					dangerEntry = level.waypointdanger[ team ][ childStr ];
				}
				else if ( !level.teambased && isdefined( self.pers[ "bots" ][ "waypointdanger" ] ) )
				{
					dangerEntry = self.pers[ "bots" ][ "waypointdanger" ][ childStr ];
				}
			}

			if ( isdefined( dangerEntry ) )
			{
				dangerLeft = dangerEntry.expires - searchTime;

				if ( dangerLeft > 0 )
				{
					dangerPenalty = ( dangerLeft / 30000.0 ) * dangerEntry.weight * 1.8 * dangerScale;

					// Some bots deliberately challenge a dangerous lane. The rest
					// prefer a flank until the shared danger memory expires.
					if ( riskFactor >= 0.78 || ( isdefined( route_seed ) && route_seed % 7 == 0 ) )
					{
						dangerPenalty *= 0.25;
					}

					penalty += dangerPenalty;
				}
			}

			if ( !greedy_path && !self.bot.air_escape_active && isdefined( route_seed ) )
			{
				// Height is part of the corridor identity. Without it, stacked paths
				// such as Highrise's underground route look identical in X/Y.
				cellX = int( childWp.origin[ 0 ] / 256 );
				cellY = int( childWp.origin[ 1 ] / 256 );
				cellZ = int( childWp.origin[ 2 ] / 192 );
				routeRoll = int( abs( cellX * 37 + cellY * 23 + cellZ * 41 + routePreferenceSeed * 17 ) ) % 41;
				penalty += ( routeRoll - 20 ) / 100.0 * routeVariationScale;

				// Split-push groups prefer opposite sides of the direct line while
				// congestion still keeps individual bots from standing on each other.
				if ( routeStyle == "lane_left" || routeStyle == "lane_right" )
				{
					offset = childWp.origin - start;
					sideValue = directVector[ 0 ] * offset[ 1 ] - directVector[ 1 ] * offset[ 0 ];

					if ( ( routeStyle == "lane_left" && sideValue >= 0 ) || ( routeStyle == "lane_right" && sideValue < 0 ) )
					{
						penalty -= 0.18;
					}
					else
					{
						penalty += 0.18;
					}
				}

				// Explorers receive a bounded discount for real geometric detours.
				// This lets valid long routes win occasionally without adding nodes.
				if ( explorationStrength > 0 && directDistance > 256 )
				{
					deviation = sqrt( BotDistanceToSegmentSquared( childWp.origin, start, goal ) ) / deviationScale;

					if ( deviation > 1 )
					{
						deviation = 1;
					}

					penalty -= deviation * explorationStrength;
				}
			}

			// A recent physical failure (usually a window mantle or blocked ledge)
			// receives a strong but temporary local penalty. If it is the only route
			// A* can still use it; otherwise the bot immediately tries another lane.
			if ( isdefined( self.bot.nav_failed_pos ) && self.bot.nav_failed_until > searchTime &&
				distancesquared( childWp.origin, self.bot.nav_failed_pos ) < 280 * 280 )
			{
				penalty += 3.5;
				if ( isdefined( self.bot.failed_wp ) && child == self.bot.failed_wp )
				{
					penalty += 8.0;
					// Prefer a real detour after two failures, including short links
					// where a multiplier alone buys only a few steps.
					if ( self.bot.repeat_failures && ( self.bot.failed_from < 0 || bestNode.index == self.bot.failed_from ) )
						penalty += 12000.0 / ( 1 + distance( wp.origin, childWp.origin ) );
					if ( isdefined( self.bot.failed_from ) && bestNode.index == self.bot.failed_from )
						penalty += 24.0;
				}
			}

			// have certain types of nodes more expensive
			if ( childWp.type == "climb" )
			{
				penalty += 1.8 - mobilityFactor * 0.9;
			}
			else if ( childWp.type == "prone" )
			{
				penalty += 0.35 + mobilityFactor * 0.65;
			}

			if ( penalty < 0.38 )
			{
				penalty = 0.38;
			}
			
			// calc the total path we have took
			newg = bestNode.g + distance( wp.origin, childWp.origin ) * penalty; // route personality, danger and congestion all influence cost
			
			// check if this child is in open or close with a g value less than newg
			inopen = isdefined( openset[ childStr ] );
			
			if ( inopen && openset[ childStr ].g <= newg )
			{
				continue;
			}
			
			inclosed = isdefined( closed[ childStr ] );
			
			if ( inclosed && closed[ childStr ].g <= newg )
			{
				continue;
			}
			
			node = undefined;
			
			if ( inopen )
			{
				node = openset[ childStr ];
			}
			else if ( inclosed )
			{
				node = closed[ childStr ];
			}
			else
			{
				node = spawnstruct();
			}
			
			node.parent = bestNode;
			node.g = newg;
			node.h = distance( childWp.origin, level.waypoints[ goalWp ].origin );
			node.f = node.g + node.h;
			node.index = child;
			
			// check if in closed, remove it
			if ( inclosed )
			{
				closed[ childStr ] = undefined;
			}
			
			// check if not in open, add it
			if ( !inopen )
			{
				open HeapInsert( node );
				openset[ childStr ] = node;
			}
			else
			{
				open HeapAStarRescore( node );
			}
		}
		
		// done with children, push onto closed
		closed[ bestNodeStr ] = bestNode;
	}
	
	return [];
}

/*
	Taken from t5 gsc.
	Returns an array of number's average.
*/
array_average( array )
{
	assert( array.size > 0 );
	total = 0;
	
	for ( i = 0; i < array.size; i++ )
	{
		total += array[ i ];
	}
	
	return ( total / array.size );
}

/*
	Taken from t5 gsc.
	Returns an array of number's standard deviation.
*/
array_std_deviation( array, mean )
{
	assert( array.size > 0 );
	tmp = [];
	
	for ( i = 0; i < array.size; i++ )
	{
		tmp[ i ] = ( array[ i ] - mean ) * ( array[ i ] - mean );
	}
	
	total = 0;
	
	for ( i = 0; i < tmp.size; i++ )
	{
		total = total + tmp[ i ];
	}
	
	return sqrt( total / array.size );
}

/*
	Taken from t5 gsc.
	Will produce a random number between lower_bound and upper_bound but with a bell curve distribution (more likely to be close to the mean).
*/
random_normal_distribution( mean, std_deviation, lower_bound, upper_bound )
{
	x1 = 0;
	x2 = 0;
	w = 1;
	y1 = 0;
	
	while ( w >= 1 || w <= 0 )
	{
		x1 = 2 * randomfloatrange( 0, 1 ) - 1;
		x2 = 2 * randomfloatrange( 0, 1 ) - 1;
		w = x1 * x1 + x2 * x2;
	}
	
	w = sqrt( ( -2.0 * log( w ) ) / w );
	y1 = x1 * w;
	number = mean + y1 * std_deviation;
	
	if ( isdefined( lower_bound ) && number < lower_bound )
	{
		number = lower_bound;
	}
	
	if ( isdefined( upper_bound ) && number > upper_bound )
	{
		number = upper_bound;
	}
	
	return ( number );
}

/*
	Patches the plant sites so it exposes the defuseObject
*/
onUsePlantObjectFix( player )
{
	// planted the bomb
	if ( !self maps\mp\gametypes\_gameobjects::isfriendlyteam( player.pers[ "team" ] ) )
	{
		level thread bombPlantedFix( self, player );
		// player logstring( "bomb planted: " + self.label );
		
		// disable all bomb zones except this one
		for ( index = 0; index < level.bombzones.size; index++ )
		{
			if ( level.bombzones[ index ] == self )
			{
				continue;
			}
			
			level.bombzones[ index ] maps\mp\gametypes\_gameobjects::disableobject();
		}
		
		player playsound( "mp_bomb_plant" );
		player notify ( "bomb_planted" );
		
		// if ( !level.hardcoremode )
		//	iprintln( &"MP_EXPLOSIVES_PLANTED_BY", player );
		
		leaderdialog( "bomb_planted" );
		
		level thread teamplayercardsplash( "callout_bombplanted", player );
		
		level.bombowner = player;
		player thread maps\mp\gametypes\_hud_message::splashnotify( "plant", maps\mp\gametypes\_rank::getscoreinfovalue( "plant" ) );
		player thread maps\mp\gametypes\_rank::giverankxp( "plant" );
		player.bombplantedtime = gettime();
		maps\mp\gametypes\_gamescore::giveplayerscore( "plant", player );
		player incplayerstat( "bombsplanted", 1 );
		player thread maps\mp\_matchdata::loggameevent( "plant", player.origin );
	}
}

/*
	Patches the plant sites so it exposes the defuseObject
*/
bombPlantedFix( destroyedObj, player )
{
	maps\mp\gametypes\_gamelogic::pausetimer();
	level.bombplanted = true;
	
	destroyedObj.visuals[ 0 ] thread maps\mp\gametypes\_gamelogic::playtickingsound();
	level.tickingobject = destroyedObj.visuals[ 0 ];
	
	level.timelimitoverride = true;
	setgameendtime( int( gettime() + ( level.bombtimer * 1000 ) ) );
	setdvar( "ui_bomb_timer", 1 );
	
	if ( !level.multibomb )
	{
		level.sdbomb maps\mp\gametypes\_gameobjects::allowcarry( "none" );
		level.sdbomb maps\mp\gametypes\_gameobjects::setvisibleteam( "none" );
		level.sdbomb maps\mp\gametypes\_gameobjects::setdropped();
		level.sdbombmodel = level.sdbomb.visuals[ 0 ];
	}
	else
	{
		for ( index = 0; index < level.players.size; index++ )
		{
			if ( isdefined( level.players[ index ].carryicon ) )
			{
				level.players[ index ].carryicon destroyelem();
			}
		}
		
		trace = bullettrace( player.origin + ( 0, 0, 20 ), player.origin - ( 0, 0, 2000 ), false, player );
		
		tempAngle = randomfloat( 360 );
		forward = ( cos( tempAngle ), sin( tempAngle ), 0 );
		forward = vectornormalize( forward - vector_multiply( trace[ "normal" ], vectordot( forward, trace[ "normal" ] ) ) );
		dropAngles = vectortoangles( forward );
		
		level.sdbombmodel = spawn( "script_model", trace[ "position" ] );
		level.sdbombmodel.angles = dropAngles;
		level.sdbombmodel setmodel( "prop_suitcase_bomb" );
	}
	
	destroyedObj maps\mp\gametypes\_gameobjects::allowuse( "none" );
	destroyedObj maps\mp\gametypes\_gameobjects::setvisibleteam( "none" );
	/*
	    destroyedObj maps\mp\gametypes\_gameobjects::set2dicon( "friendly", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set2dicon( "enemy", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set3dicon( "friendly", undefined );
	    destroyedObj maps\mp\gametypes\_gameobjects::set3dicon( "enemy", undefined );
	*/
	label = destroyedObj maps\mp\gametypes\_gameobjects::getlabel();
	
	// create a new object to defuse with.
	trigger = destroyedObj.bombdefusetrig;
	trigger.origin = level.sdbombmodel.origin;
	visuals = [];
	defuseObject = maps\mp\gametypes\_gameobjects::createuseobject( game[ "defenders" ], trigger, visuals, ( 0, 0, 32 ) );
	defuseObject maps\mp\gametypes\_gameobjects::allowuse( "friendly" );
	defuseObject maps\mp\gametypes\_gameobjects::setusetime( level.defusetime );
	defuseObject maps\mp\gametypes\_gameobjects::setusetext( &"MP_DEFUSING_EXPLOSIVE" );
	defuseObject maps\mp\gametypes\_gameobjects::setusehinttext( &"PLATFORM_HOLD_TO_DEFUSE_EXPLOSIVES" );
	defuseObject maps\mp\gametypes\_gameobjects::setvisibleteam( "any" );
	defuseObject maps\mp\gametypes\_gameobjects::set2dicon( "friendly", "waypoint_defuse" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set2dicon( "enemy", "waypoint_defend" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set3dicon( "friendly", "waypoint_defuse" + label );
	defuseObject maps\mp\gametypes\_gameobjects::set3dicon( "enemy", "waypoint_defend" + label );
	defuseObject.label = label;
	defuseObject.onbeginuse = maps\mp\gametypes\sd::onbeginuse;
	defuseObject.onenduse = maps\mp\gametypes\sd::onenduse;
	defuseObject.onuse = maps\mp\gametypes\sd::onusedefuseobject;
	defuseObject.useweapon = "briefcase_bomb_defuse_mp";
	
	defuseObject.bw_defuse_case = true;
	level.defuseobject = defuseObject;
	
	maps\mp\gametypes\sd::bombtimerwait();
	setdvar( "ui_bomb_timer", 0 );
	
	destroyedObj.visuals[ 0 ] maps\mp\gametypes\_gamelogic::stoptickingsound();
	
	if ( level.gameended || level.bombdefused )
	{
		return;
	}
	
	level.bombexploded = true;
	
	explosionOrigin = level.sdbombmodel.origin;
	level.sdbombmodel hide();
	
	if ( isdefined( player ) )
	{
		destroyedObj.visuals[ 0 ] radiusdamage( explosionOrigin, 512, 200, 20, player );
		player incplayerstat( "targetsdestroyed", 1 );
	}
	else
	{
		destroyedObj.visuals[ 0 ] radiusdamage( explosionOrigin, 512, 200, 20 );
	}
	
	rot = randomfloat( 360 );
	explosionEffect = spawnfx( level._effect[ "bombexplosion" ], explosionOrigin + ( 0, 0, 50 ), ( 0, 0, 1 ), ( cos( rot ), sin( rot ), 0 ) );
	triggerfx( explosionEffect );
	
	playrumbleonposition( "grenade_rumble", explosionOrigin );
	earthquake( 0.75, 2.0, explosionOrigin, 2000 );
	
	thread playsoundinspace( "exp_suitcase_bomb_main", explosionOrigin );
	
	if ( isdefined( destroyedObj.exploderindex ) )
	{
		exploder( destroyedObj.exploderindex );
	}
	
	for ( index = 0; index < level.bombzones.size; index++ )
	{
		level.bombzones[ index ] maps\mp\gametypes\_gameobjects::disableobject();
	}
	
	defuseObject maps\mp\gametypes\_gameobjects::disableobject();
	
	setgameendtime( 0 );
	
	wait 3;
	
	maps\mp\gametypes\sd::sd_endgame( game[ "attackers" ], game[ "strings" ][ "target_destroyed" ] );
}


/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botGiveLoadout( team, class, allowCopycat )
{
	self endon( "death" );
	
	self takeallweapons();
	
	primaryIndex = 0;
	
	// initialize specialty array
	self.specialty = [];
	
	if ( !isdefined( allowCopycat ) )
	{
		allowCopycat = true;
	}
	
	primaryWeapon = undefined;
	
	if ( isdefined( self.pers[ "copyCatLoadout" ] ) && self.pers[ "copyCatLoadout" ][ "inUse" ] && allowCopycat )
	{
		self maps\mp\gametypes\_class::setclass( "copycat" );
		self.class_num = maps\mp\gametypes\_class::getclassindex( "copycat" );
		
		clonedLoadout = self.pers[ "copyCatLoadout" ];
		
		loadoutPrimary = clonedLoadout[ "loadoutPrimary" ];
		loadoutPrimaryAttachment = clonedLoadout[ "loadoutPrimaryAttachment" ];
		loadoutPrimaryAttachment2 = clonedLoadout[ "loadoutPrimaryAttachment2" ] ;
		loadoutPrimaryCamo = clonedLoadout[ "loadoutPrimaryCamo" ];
		loadoutSecondary = clonedLoadout[ "loadoutSecondary" ];
		loadoutSecondaryAttachment = clonedLoadout[ "loadoutSecondaryAttachment" ];
		loadoutSecondaryAttachment2 = clonedLoadout[ "loadoutSecondaryAttachment2" ];
		loadoutSecondaryCamo = clonedLoadout[ "loadoutSecondaryCamo" ];
		loadoutEquipment = clonedLoadout[ "loadoutEquipment" ];
		loadoutPerk1 = clonedLoadout[ "loadoutPerk1" ];
		loadoutPerk2 = clonedLoadout[ "loadoutPerk2" ];
		loadoutPerk3 = clonedLoadout[ "loadoutPerk3" ];
		loadoutOffhand = clonedLoadout[ "loadoutOffhand" ];
		loadoutDeathStreak = "specialty_copycat";
	}
	else if ( issubstr( class, "custom" ) )
	{
		class_num = maps\mp\gametypes\_class::getclassindex( class );
		self.class_num = class_num;
		
		loadoutPrimary = maps\mp\gametypes\_class::cac_getweapon( class_num, 0 );
		loadoutPrimaryAttachment = maps\mp\gametypes\_class::cac_getweaponattachment( class_num, 0 );
		loadoutPrimaryAttachment2 = maps\mp\gametypes\_class::cac_getweaponattachmenttwo( class_num, 0 );
		loadoutPrimaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 0 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 1 );
		loadoutSecondary = maps\mp\gametypes\_class::cac_getweapon( class_num, 1 );
		loadoutSecondaryAttachment = maps\mp\gametypes\_class::cac_getweaponattachment( class_num, 1 );
		loadoutSecondaryAttachment2 = maps\mp\gametypes\_class::cac_getweaponattachmenttwo( class_num, 1 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::cac_getweaponcamo( class_num, 1 );
		loadoutEquipment = maps\mp\gametypes\_class::cac_getperk( class_num, 0 );
		loadoutPerk1 = maps\mp\gametypes\_class::cac_getperk( class_num, 1 );
		loadoutPerk2 = maps\mp\gametypes\_class::cac_getperk( class_num, 2 );
		loadoutPerk3 = maps\mp\gametypes\_class::cac_getperk( class_num, 3 );
		loadoutOffhand = maps\mp\gametypes\_class::cac_getoffhand( class_num );
		loadoutDeathStreak = maps\mp\gametypes\_class::cac_getdeathstreak( class_num );
	}
	else
	{
		class_num = maps\mp\gametypes\_class::getclassindex( class );
		self.class_num = class_num;
		
		loadoutPrimary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, class_num, 0 );
		loadoutPrimaryAttachment = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 0, 0 );
		loadoutPrimaryAttachment2 = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 0, 1 );
		loadoutPrimaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 0 );
		loadoutSecondaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 1 );
		loadoutSecondary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, class_num, 1 );
		loadoutSecondaryAttachment = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 1, 0 );
		loadoutSecondaryAttachment2 = maps\mp\gametypes\_class::table_getweaponattachment( level.classtablename, class_num, 1, 1 );;
		loadoutSecondaryCamo = maps\mp\gametypes\_class::table_getweaponcamo( level.classtablename, class_num, 1 );
		loadoutEquipment = maps\mp\gametypes\_class::table_getequipment( level.classtablename, class_num, 0 );
		loadoutPerk1 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 1 );
		loadoutPerk2 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 2 );
		loadoutPerk3 = maps\mp\gametypes\_class::table_getperk( level.classtablename, class_num, 3 );
		loadoutOffhand = maps\mp\gametypes\_class::table_getoffhand( level.classtablename, class_num );
		loadoutDeathStreak = maps\mp\gametypes\_class::table_getdeathstreak( level.classtablename, class_num );
	}
	
	if ( loadoutPerk1 != "specialty_bling" )
	{
		loadoutPrimaryAttachment2 = "none";
		loadoutSecondaryAttachment2 = "none";
	}
	
	if ( loadoutPerk1 != "specialty_onemanarmy" && loadoutSecondary == "onemanarmy" )
	{
		loadoutSecondary = maps\mp\gametypes\_class::table_getweapon( level.classtablename, 10, 1 );
	}
	
	// loadoutSecondaryCamo = "none";
	
	// stop default class op'ness
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	
	if ( !allowOp )
	{
		loadoutDeathStreak = "specialty_null";
		
		if ( loadoutPrimary == "riotshield" )
		{
			loadoutPrimary = "m4";
		}
		
		if ( loadoutSecondary == "at4" )
		{
			loadoutSecondary = "usp";
		}
		
		if ( loadoutPrimaryAttachment == "gl" )
		{
			loadoutPrimaryAttachment = "none";
		}
		
		if ( loadoutPerk2 == "specialty_coldblooded" )
		{
			loadoutPerk2 = "specialty_null";
		}
		
		if ( loadoutPerk3 == "specialty_localjammer" )
		{
			loadoutPerk3 = "specialty_null";
		}
	}
	
	
	if ( level.killstreakrewards )
	{
		if ( getdvarint( "scr_classic" ) == 1 )
		{
			loadoutKillstreak1 = "uav";
			loadoutKillstreak2 = "precision_airstrike";
			loadoutKillstreak3 = "helicopter";
		}
		else
		{
			loadoutKillstreak1 = self getplayerdata( "killstreaks", 0 );
			loadoutKillstreak2 = self getplayerdata( "killstreaks", 1 );
			loadoutKillstreak3 = self getplayerdata( "killstreaks", 2 );
		}
	}
	else
	{
		loadoutKillstreak1 = "none";
		loadoutKillstreak2 = "none";
		loadoutKillstreak3 = "none";
	}
	
	secondaryName = maps\mp\gametypes\_class::buildweaponname( loadoutSecondary, loadoutSecondaryAttachment, loadoutSecondaryAttachment2 );
	self _giveweapon( secondaryName, int( tablelookup( "mp/camoTable.csv", 1, loadoutSecondaryCamo, 0 ) ) );
	
	self.loadoutprimarycamo = int( tablelookup( "mp/camoTable.csv", 1, loadoutPrimaryCamo, 0 ) );
	self.loadoutprimary = loadoutPrimary;
	self.loadoutsecondary = loadoutSecondary;
	self.loadoutsecondarycamo = int( tablelookup( "mp/camoTable.csv", 1, loadoutSecondaryCamo, 0 ) );
	
	self setoffhandprimaryclass( "other" );
	
	// Action Slots
	// self _setactionslot( 1, "" );
	self _setactionslot( 1, "nightvision" );
	self _setactionslot( 3, "altMode" );
	self _setactionslot( 4, "" );
	
	// Perks
	self _clearperks();
	self maps\mp\gametypes\_class::_detachall();
	
	// these special case giving pistol death have to come before
	// perk loadout to ensure player perk icons arent overwritten
	if ( level.diehardmode )
	{
		self maps\mp\perks\_perks::giveperk( "specialty_pistoldeath" );
	}
	
	// only give the deathstreak for the initial spawn for this life.
	if ( loadoutDeathStreak != "specialty_null" && ( gettime() - self.spawntime ) < 0.1 )
	{
		deathVal = int( tablelookup( "mp/perkTable.csv", 1, loadoutDeathStreak, 6 ) );
		
		if ( self botGetPerkUpgrade( loadoutPerk1 ) == "specialty_rollover" || self botGetPerkUpgrade( loadoutPerk2 ) == "specialty_rollover" || self botGetPerkUpgrade( loadoutPerk3 ) == "specialty_rollover" )
		{
			deathVal -= 1;
		}
		
		if ( self.pers[ "cur_death_streak" ] == deathVal )
		{
			self thread maps\mp\perks\_perks::giveperk( loadoutDeathStreak );
			self thread maps\mp\gametypes\_hud_message::splashnotify( loadoutDeathStreak );
		}
		else if ( self.pers[ "cur_death_streak" ] > deathVal )
		{
			self thread maps\mp\perks\_perks::giveperk( loadoutDeathStreak );
		}
	}
	
	self botLoadoutAllPerks( loadoutEquipment, loadoutPerk1, loadoutPerk2, loadoutPerk3 );
	
	self maps\mp\gametypes\_class::setkillstreaks( loadoutKillstreak1, loadoutKillstreak2, loadoutKillstreak3 );
	
	if ( self hasperk( "specialty_extraammo", true ) && getweaponclass( secondaryName ) != "weapon_projectile" )
	{
		self givemaxammo( secondaryName );
	}
	
	// Primary Weapon
	primaryName = maps\mp\gametypes\_class::buildweaponname( loadoutPrimary, loadoutPrimaryAttachment, loadoutPrimaryAttachment2 );
	self _giveweapon( primaryName, self.loadoutprimarycamo );
	
	// fix changing from a riotshield class to a riotshield class during grace period not giving a shield
	if ( maps\mp\bots\_bw_secondary::shield( primaryName ) && level.ingraceperiod )
	{
		self notify ( "weapon_change", primaryName );
	}
	
	if ( self hasperk( "specialty_extraammo", true ) )
	{
		self givemaxammo( primaryName );
	}
	
	self setspawnweapon( primaryName );
	
	primaryTokens = strtok( primaryName, "_" );
	self.pers[ "primaryWeapon" ] = primaryTokens[ 0 ];
	
	// Primary Offhand was given by giveperk (it's your perk1)
	
	// Secondary Offhand
	offhandSecondaryWeapon = loadoutOffhand + "_mp";
	
	if ( loadoutOffhand == "flash_grenade" )
	{
		self setoffhandsecondaryclass( "flash" );
	}
	else
	{
		self setoffhandsecondaryclass( "smoke" );
	}
	
	self giveweapon( offhandSecondaryWeapon );
	
	if ( loadoutOffhand == "smoke_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 1 );
	}
	else if ( loadoutOffhand == "flash_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 2 );
	}
	else if ( loadoutOffhand == "concussion_grenade" )
	{
		self setweaponammoclip( offhandSecondaryWeapon, 2 );
	}
	else
	{
		self setweaponammoclip( offhandSecondaryWeapon, 1 );
	}
	
	primaryWeapon = primaryName;
	self.primaryweapon = primaryWeapon;
	self.secondaryweapon = secondaryName;
	
	self botPlayerModelForWeapon( self.pers[ "primaryWeapon" ], getbaseweaponname( secondaryName ) );
	
	self.issniper = ( weaponclass( self.primaryweapon ) == "sniper" );
	
	self maps\mp\gametypes\_weapons::updatemovespeedscale( "primary" );
	
	// cac specialties that require loop threads
	self maps\mp\perks\_perks::cac_selector();
	
	self notify ( "changed_kit" );
	self notify( "bot_giveLoadout", allowCopycat );
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botGetPerkUpgrade( perkName )
{
	perkUpgrade = tablelookup( "mp/perktable.csv", 1, perkName, 8 );
	
	if ( perkUpgrade == "" || perkUpgrade == "specialty_null" )
	{
		return "specialty_null";
	}
	
	if ( !isdefined( self.pers[ "bots" ][ "unlocks" ][ "upgraded_" + perkName ] ) || !self.pers[ "bots" ][ "unlocks" ][ "upgraded_" + perkName ] )
	{
		return "specialty_null";
	}
	
	return ( perkUpgrade );
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botLoadoutAllPerks( loadoutEquipment, loadoutPerk1, loadoutPerk2, loadoutPerk3 )
{
	loadoutEquipment = maps\mp\perks\_perks::validateperk( 1, loadoutEquipment );
	loadoutPerk1 = maps\mp\perks\_perks::validateperk( 1, loadoutPerk1 );
	loadoutPerk2 = maps\mp\perks\_perks::validateperk( 2, loadoutPerk2 );
	loadoutPerk3 = maps\mp\perks\_perks::validateperk( 3, loadoutPerk3 );
	
	self maps\mp\perks\_perks::giveperk( loadoutEquipment );
	self maps\mp\perks\_perks::giveperk( loadoutPerk1 );
	self maps\mp\perks\_perks::giveperk( loadoutPerk2 );
	self maps\mp\perks\_perks::giveperk( loadoutPerk3 );
	
	perks[ 0 ] = loadoutPerk1;
	perks[ 1 ] = loadoutPerk2;
	perks[ 2 ] = loadoutPerk3;
	
	perkUpgrd[ 0 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk1, 8 );
	perkUpgrd[ 1 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk2, 8 );
	perkUpgrd[ 2 ] = tablelookup( "mp/perktable.csv", 1, loadoutPerk3, 8 );
	
	for ( i = 0; i < perkUpgrd.size; i++ )
	{
		upgrade = perkUpgrd[ i ];
		perk = perks[ i ];
		
		if ( upgrade == "" || upgrade == "specialty_null" )
		{
			continue;
		}
		
		if ( isdefined( self.pers[ "bots" ][ "unlocks" ][ "upgraded_" + perk ] ) && self.pers[ "bots" ][ "unlocks" ][ "upgraded_" + perk ] )
		{
			self maps\mp\perks\_perks::giveperk( upgrade );
		}
	}
	
}

/*
	Patches giveLoadout so that it doesn't use IsItemUnlocked
*/
botPlayerModelForWeapon( weapon, secondary )
{
	team = self.team;
	
	
	if ( isdefined( game[ team + "_model" ][ weapon ] ) )
	{
		[[ game[ team + "_model" ][ weapon ] ]]();
		return;
	}
	
	
	weaponclass = tablelookup( "mp/statstable.csv", 4, weapon, 2 );
	
	switch ( weaponclass )
	{
		case "weapon_smg":
			[[ game[ team + "_model" ][ "SMG" ] ]]();
			break;
			
		case "weapon_assault":
			weaponclass = tablelookup( "mp/statstable.csv", 4, secondary, 2 );
			
			if ( weaponclass == "weapon_shotgun" )
			{
				[[ game[ team + "_model" ][ "SHOTGUN" ] ]]();
			}
			else
			{
				[[ game[ team + "_model" ][ "ASSAULT" ] ]]();
			}
			
			break;
			
		case "weapon_sniper":
			if ( level.environment != "" && isdefined( self.pers[ "bots" ][ "unlocks" ][ "ghillie" ] ) && self.pers[ "bots" ][ "unlocks" ][ "ghillie" ] )
			{
				[[ game[ team + "_model" ][ "GHILLIE" ] ]]();
			}
			else
			{
				[[ game[ team + "_model" ][ "SNIPER" ] ]]();
			}
			
			break;
			
		case "weapon_lmg":
			[[ game[ team + "_model" ][ "LMG" ] ]]();
			break;
			
		case "weapon_riot":
			[[ game[ team + "_model" ][ "RIOT" ] ]]();
			break;
			
		default:
			[[ game[ team + "_model" ][ "ASSAULT" ] ]]();
			break;
	}
}

/*
	Make player ref attach to rocket ent
*/
tryUsePredatorMissileFix( lifeId )
{
	if ( isdefined( level.civilianjetflyby ) )
	{
		self iprintlnbold( &"MP_CIVILIAN_AIR_TRAFFIC" );
		return false;
	}
	
	self setusingremote( "remotemissile" );
	result = self maps\mp\killstreaks\_killstreaks::initridekillstreak();
	
	if ( result != "success" )
	{
		if ( result != "disconnect" )
		{
			self clearusingremote();
		}
		
		return false;
	}
	
	level thread _fireFix( lifeId, self );
	
	return true;
}

/*
	Make player ref attach to rocket ent
*/
_fireFix( lifeId, player )
{
	remoteMissileSpawnArray = getentarray( "remoteMissileSpawn", "targetname" );
	//assertEX( remoteMissileSpawnArray.size > 0 && getMapCustom( "map" ) != "", "No remote missile spawn points found.  Contact friendly neighborhood designer" );
	
	foreach ( spawn in remoteMissileSpawnArray )
	{
		if ( isdefined( spawn.target ) )
		{
			spawn.targetent = getent( spawn.target, "targetname" );
		}
	}
	
	if ( remoteMissileSpawnArray.size > 0 )
	{
		remoteMissileSpawn = player maps\mp\killstreaks\_remotemissile::getbestspawnpoint( remoteMissileSpawnArray );
	}
	else
	{
		remoteMissileSpawn = undefined;
	}
	
	if ( isdefined( remoteMissileSpawn ) )
	{
		startPos = remoteMissileSpawn.origin;
		targetPos = remoteMissileSpawn.targetent.origin;
		
		//thread drawLine( startPos, targetPos, 30, (0,1,0) );
		
		vector = vectornormalize( startPos - targetPos );
		startPos = vector_multiply( vector, 14000 ) + targetPos;
		
		//thread drawLine( startPos, targetPos, 15, (1,0,0) );
		
		rocket = magicbullet( "remotemissile_projectile_mp", startpos, targetPos, player );
	}
	else
	{
		upVector = ( 0, 0, level.missileremotelaunchvert );
		backDist = level.missileremotelaunchhorz;
		targetDist = level.missileremotelaunchtargetdist;
		
		forward = anglestoforward( player.angles );
		startpos = player.origin + upVector + forward * backDist * -1;
		targetPos = player.origin + forward * targetDist;
		
		rocket = magicbullet( "remotemissile_projectile_mp", startpos, targetPos, player );
	}
	
	if ( !isdefined( rocket ) )
	{
		player clearusingremote();
		return;
	}
	
	rocket thread maps\mp\gametypes\_weapons::addmissiletosighttraces( player.team );
	
	rocket thread maps\mp\killstreaks\_remotemissile::handledamage();
	
	rocket.lifeid = lifeId;
	rocket.type = "remote";
	MissileEyesFix( player, rocket );
}

/*
	Make player ref attach to rocket ent
*/
MissileEyesFix( player, rocket )
{
	//level endon ( "game_ended" );
	player endon( "joined_team" );
	player endon( "joined_spectators" );
	
	rocket thread maps\mp\killstreaks\_remotemissile::rocket_cleanupondeath();
	player thread maps\mp\killstreaks\_remotemissile::player_cleanupongameended( rocket );
	player thread maps\mp\killstreaks\_remotemissile::player_cleanuponteamchange( rocket );
	
	player visionsetmissilecamforplayer( "black_bw", 0 );
	
	player endon ( "disconnect" );
	
	if ( isdefined( rocket ) )
	{
		player visionsetmissilecamforplayer( game["thermal_vision"], 1.0 );
		player thread maps\mp\killstreaks\_remotemissile::delayedfofoverlay();
		player cameralinkto( rocket, "tag_origin" );
		player controlslinkto( rocket );
		
		// our additions
		player.rocket = rocket;
		rocket.owner = player;
		
		if ( getdvarint( "camera_thirdPerson" ) )
		{
			player setthirdpersondof( false );
		}
		
		rocket waittill( "death" );
		
		// is defined check required because remote missile doesnt handle lifetime explosion gracefully
		// instantly deletes its self after an explode and death notify
		if ( isdefined( rocket ) )
		{
			player maps\mp\_matchdata::logkillstreakevent( "predator_missile", rocket.origin );
		}
		
		player controlsunlink();
		player freezecontrolswrapper( true );
		player.rocket = undefined; // our addition
		
		// If a player gets the final kill with a hellfire, level.gameEnded will already be true at this point
		if ( !level.gameended || isdefined( player.finalkill ) )
		{
			player thread maps\mp\killstreaks\_remotemissile::staticeffect( 0.5 );
		}
		
		wait ( 0.5 );
		
		player thermalvisionfofoverlayoff();
		
		player cameraunlink();
		
		if ( getdvarint( "camera_thirdPerson" ) )
		{
			player setthirdpersondof( true );
		}
		
	}
	
	player clearusingremote();
}
