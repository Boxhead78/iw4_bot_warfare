/*
	_bot
	Author: INeedGames
	Date: 09/26/2020
	The entry point and manager of the bots.
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;
#include maps\mp\bots\_bot_utility;

// A failed script thread must not leave the entire round without routes.
verify_waypoint_start()
{
	level endon( "game_ended" );
	wait 0.9;
	if ( getdvarint( "bots_main_debug" ) || ( isdefined( level.waypoints ) && level.waypoints.size ) )
		return;
	file = "waypoints/" + getdvar( "mapname" ) + "_wp.csv";
	if ( !BotBuiltinFileExists( file ) )
		return;

	BotBuiltinPrintConsole( "Retrying waypoint initialization: " + file );
	load_waypoints();
}

init()
{
	level.bw_version = "2.3.0";
	
	if ( getdvar( "bots_main" ) == "" )
	{
		setdvar( "bots_main", true );
	}
	
	if ( !getdvarint( "bots_main" ) )
	{
		// The server-side final-killcam add-on still needs the global death
		// callback when bot gameplay itself is disabled.
		thread hook_callbacks();
		return;
	}
	
	if ( !wait_for_builtins() )
	{
		println( "FATAL: NO BUILT-INS FOR BOTS" );
	}
	
	thread load_waypoints();
	thread verify_waypoint_start();
	thread hook_callbacks();
	
	if ( getdvar( "bots_main_GUIDs" ) == "" )
	{
		setdvar( "bots_main_GUIDs", "" ); // guids of players who will be given host powers, comma seperated
	}
	
	if ( getdvar( "bots_main_firstIsHost" ) == "" )
	{
		setdvar( "bots_main_firstIsHost", false ); // first play to connect is a host
	}
	
	if ( getdvar( "bots_main_waitForHostTime" ) == "" )
	{
		setdvar( "bots_main_waitForHostTime", 10.0 ); // how long to wait to wait for the host player
	}
	
	if ( getdvar( "bots_main_kickBotsAtEnd" ) == "" )
	{
		setdvar( "bots_main_kickBotsAtEnd", false ); // kicks the bots at game end
	}
	
	if ( getdvar( "bots_manage_add" ) == "" )
	{
		setdvar( "bots_manage_add", 0 ); // amount of bots to add to the game
	}
	
	if ( getdvar( "bots_manage_fill" ) == "" )
	{
		setdvar( "bots_manage_fill", 0 ); // amount of bots to maintain
	}
	
	if ( getdvar( "bots_manage_fill_spec" ) == "" )
	{
		setdvar( "bots_manage_fill_spec", true ); // to count for fill if player is on spec team
	}
	
	if ( getdvar( "bots_manage_fill_mode" ) == "" )
	{
		setdvar( "bots_manage_fill_mode", 0 ); // fill mode, 0 adds everyone, 1 just bots, 2 maintains at maps, 3 is 2 with 1
	}
	
	if ( getdvar( "bots_manage_fill_kick" ) == "" )
	{
		setdvar( "bots_manage_fill_kick", false ); // kick bots if too many
	}
	
	if ( getdvar( "bots_manage_fill_watchplayers" ) == "" )
	{
		setdvar( "bots_manage_fill_watchplayers", false ); // add bots when player exists, kick if not
	}
	
	if ( getdvar( "bots_team" ) == "" )
	{
		setdvar( "bots_team", "autoassign" ); // which team for bots to join
	}
	
	if ( getdvar( "bots_team_amount" ) == "" )
	{
		setdvar( "bots_team_amount", 0 ); // amount of bots on axis team
	}
	
	if ( getdvar( "bots_team_force" ) == "" )
	{
		setdvar( "bots_team_force", false ); // force bots on team
	}
	
	if ( getdvar( "bots_team_mode" ) == "" )
	{
		setdvar( "bots_team_mode", 0 ); // counts just bots when 1
	}
	
	if ( getdvar( "bots_skill" ) == "" )
	{
		setdvar( "bots_skill", 0 ); // 0 is random, 1 is easy, 7 is hard, 8 is custom, 9 is the original weighted 17-profile mix
	}
	
	if ( getdvar( "bots_skill_axis_hard" ) == "" )
	{
		setdvar( "bots_skill_axis_hard", 0 ); // amount of hard bots on axis team
	}
	
	if ( getdvar( "bots_skill_axis_med" ) == "" )
	{
		setdvar( "bots_skill_axis_med", 0 );
	}
	
	if ( getdvar( "bots_skill_allies_hard" ) == "" )
	{
		setdvar( "bots_skill_allies_hard", 0 );
	}
	
	if ( getdvar( "bots_skill_allies_med" ) == "" )
	{
		setdvar( "bots_skill_allies_med", 0 );
	}
	
	if ( getdvar( "bots_skill_min" ) == "" )
	{
		setdvar( "bots_skill_min", 1 );
	}
	
	if ( getdvar( "bots_skill_max" ) == "" )
	{
		setdvar( "bots_skill_max", 7 );
	}
	
	if ( getdvar( "bots_loadout_reasonable" ) == "" ) // filter out the bad 'guns' and perks
	{
		setdvar( "bots_loadout_reasonable", false );
	}
	
	if ( getdvar( "bots_loadout_allow_op" ) == "" ) // allows jug, marty and laststand
	{
		setdvar( "bots_loadout_allow_op", true );
	}
	
	if ( getdvar( "bots_loadout_rank" ) == "" ) // what rank the bots should be around, -1 is around the players, 0 is all random
	{
		setdvar( "bots_loadout_rank", -1 );
	}
	
	if ( getdvar( "bots_loadout_prestige" ) == "" ) // what pretige the bots will be, -1 is the players, -2 is random
	{
		setdvar( "bots_loadout_prestige", -1 );
	}
	
	if ( getdvar( "bots_play_move" ) == "" ) // bots move
	{
		setdvar( "bots_play_move", true );
	}
	
	if ( getdvar( "bots_play_knife" ) == "" ) // bots knife
	{
		setdvar( "bots_play_knife", true );
	}
	
	if ( getdvar( "bots_play_fire" ) == "" ) // bots fire
	{
		setdvar( "bots_play_fire", true );
	}
	
	if ( getdvar( "bots_play_hearing" ) == "" )
		setdvar( "bots_play_hearing", true );

	if ( getdvar( "bots_play_suppressive_fire" ) == "" ) // bots occasionally spray through smoke and penetrable cover
	{
		setdvar( "bots_play_suppressive_fire", true );
	}

	if ( getdvar( "bots_play_nade" ) == "" ) // bots grenade
	{
		setdvar( "bots_play_nade", true );
	}
	
	if ( getdvar( "bots_play_take_carepackages" ) == "" ) // bots take carepackages
	{
		setdvar( "bots_play_take_carepackages", true );
	}
	
	if ( getdvar( "bots_play_obj" ) == "" ) // bots play the obj
	{
		setdvar( "bots_play_obj", true );
	}
	
	if ( getdvar( "bots_play_camp" ) == "" ) // bots camp and follow
	{
		setdvar( "bots_play_camp", true );
	}

	if ( getdvar( "bots_play_airstreak_avoidance" ) == "" ) // bots seek protected camp spots during enemy air streaks
	{
		setdvar( "bots_play_airstreak_avoidance", true );
	}

	if ( getdvar( "bots_play_airstreak_attackers" ) == "" ) // launcher bots assigned to fight each persistent enemy air streak
	{
		setdvar( "bots_play_airstreak_attackers", 1 );
	}

	if ( getdvar( "bots_play_adaptive_loadouts" ) == "" ) // one suitable bot may prepare an anti-air class for the next spawn
	{
		setdvar( "bots_play_adaptive_loadouts", true );
	}

	if ( getdvar( "bots_play_search" ) == "" ) // bots search likely exits from a last-known position
	{
		setdvar( "bots_play_search", true );
	}

	if ( getdvar( "bots_play_turrets" ) == "" ) // bots use stationary map-mounted miniguns
	{
		setdvar( "bots_play_turrets", true );
	}

	if ( getdvar( "bots_debug_decisions" ) == "" ) // print high-level AI decisions for balancing
	{
		setdvar( "bots_debug_decisions", false );
	}

	if ( getdvar( "bots_test_mode" ) == "" ) // structured AI telemetry in scriptdata/bot_ai_test.log
	{
		setdvar( "bots_test_mode", false );
	}

	if ( getdvar( "bots_test_log_interval" ) == "" ) // seconds between per-bot state snapshots
	{
		setdvar( "bots_test_log_interval", 2.0 );
	}

	if ( getdvar( "bots_test_log_reset" ) == "" ) // one-shot reset on the next map initialization
	{
		setdvar( "bots_test_log_reset", false );
	}

	if ( getdvar( "bots_play_personalities" ) == "" ) // stable match archetypes, weapon styles and bounded situational states
	{
		setdvar( "bots_play_personalities", true );
	}

	if ( getdvar( "bots_play_combat_classes" ) == "" ) // stable loadout and combat-method classes
	{
		setdvar( "bots_play_combat_classes", true );
	}

	if ( getdvar( "bots_loadout_iw4x" ) == "" ) // include the IW4x additions in bot classes
	{
		setdvar( "bots_loadout_iw4x", true );
	}

	if ( getdvar( "bots_play_team_tactics" ) == "" ) // coordinated per-round rushes, splits, flanks and holds
	{
		setdvar( "bots_play_team_tactics", true );
	}

	if ( getdvar( "bots_play_jumpdrop" ) == "" ) // bots jump and dropshot
	{
		setdvar( "bots_play_jumpdrop", true );
	}
	
	if ( getdvar( "bots_play_target_other" ) == "" ) // bot target non play ents (vehicles)
	{
		setdvar( "bots_play_target_other", true );
	}
	
	if ( getdvar( "bots_exception_chance" ) == "" )
		setdvar( "bots_exception_chance", 5 );
	if ( getdvar( "bots_streak_bonus" ) == "" )
		setdvar( "bots_streak_bonus", 1 );

	if ( getdvar( "bots_streak_chance" ) == "" ) // eligible elite loadouts, subject to rank and class
	{
		setdvar( "bots_streak_chance", 36 );
	}

	if ( getdvar( "bots_play_killstreak" ) == "" ) // bot use killstreaks
	{
		setdvar( "bots_play_killstreak", true );
	}
	
	if ( getdvar( "bots_play_ads" ) == "" ) // bot ads
	{
		setdvar( "bots_play_ads", true );
	}
	
	if ( getdvar( "bots_play_aim" ) == "" )
	{
		setdvar( "bots_play_aim", true );
	}
	
	if ( !isdefined( game[ "botWarfare" ] ) )
	{
		game[ "botWarfare" ] = true;
		game[ "botWarfareInitTime" ] = gettime();
	}
	
	level.bot_inittime = gettime();
	
	level.defuseobject = undefined;
	level.bots_smokelist = List();
	level.bots_fraglist = List();
	BotInitStaticSmokeVolumes();
	
	level.bots_minsprintdistance = 315;
	level.bots_minsprintdistance *= level.bots_minsprintdistance;
	level.bots_mingrenadedistance = 256;
	level.bots_mingrenadedistance *= level.bots_mingrenadedistance;
	level.bots_maxgrenadedistance = 1024;
	level.bots_maxgrenadedistance *= level.bots_maxgrenadedistance;
	level.bots_maxknifedistance = 128;
	level.bots_maxknifedistance *= level.bots_maxknifedistance;
	level.bots_goaldistance = 27.5;
	level.bots_goaldistance *= level.bots_goaldistance;
	level.bots_noadsdistance = 200;
	level.bots_noadsdistance *= level.bots_noadsdistance;
	level.bots_maxshotgundistance = 500;
	level.bots_maxshotgundistance *= level.bots_maxshotgundistance;
	level.bots_listendist = 100;
	
	level.smokeradius = 255;
	
	level.bots = [];
	// Each team independently has a one-in-four chance to coordinate as a full
	// competitive squad for this match. bots_skill 9 still controls the actual
	// aim/weapon skill profile of every individual bot.
	level.bots_team_tryhard = [];
	level.bots_team_tryhard[ "allies" ] = randomint( 100 ) < 25;
	level.bots_team_tryhard[ "axis" ] = randomint( 100 ) < 25;
	level.bots_team_tactic = [];
	level.bots_team_tactic_seed = [];
	level.bots_team_tactic_started = [];
	level.bots_team_tactic_epoch = 0;
	level.bots_team_tactic_round = -1;
	bot_select_round_tactics( "map_start" );

	level.bots_fullautoguns = [];
	level.bots_fullautoguns[ "aa12" ] = true;
	level.bots_fullautoguns[ "ak47" ] = true;
	level.bots_fullautoguns[ "aug" ] = true;
	level.bots_fullautoguns[ "fn2000" ] = true;
	level.bots_fullautoguns[ "glock" ] = true;
	level.bots_fullautoguns[ "kriss" ] = true;
	level.bots_fullautoguns[ "m4" ] = true;
	level.bots_fullautoguns[ "m240" ] = true;
	level.bots_fullautoguns[ "masada" ] = true;
	level.bots_fullautoguns[ "mg4" ] = true;
	level.bots_fullautoguns[ "mp5k" ] = true;
	level.bots_fullautoguns[ "p90" ] = true;
	level.bots_fullautoguns[ "pp2000" ] = true;
	level.bots_fullautoguns[ "rpd" ] = true;
	level.bots_fullautoguns[ "sa80" ] = true;
	level.bots_fullautoguns[ "scar" ] = true;
	level.bots_fullautoguns[ "tavor" ] = true;
	level.bots_fullautoguns[ "tmp" ] = true;
	level.bots_fullautoguns[ "ump45" ] = true;
	level.bots_fullautoguns[ "uzi" ] = true;
	
	level.bots_fullautoguns[ "ac130" ] = true;
	level.bots_fullautoguns[ "heli" ] = true;
	
	level.bots_fullautoguns[ "ak47classic" ] = true;
	level.bots_fullautoguns[ "ak74u" ] = true;
	level.bots_fullautoguns[ "peacekeeper" ] = true;
	
	level thread fixGamemodes();
	level thread maps\mp\bots\_bw_sites::init();
	level thread fixPredMissile();
	
	level thread onPlayerConnect();
	level thread addNotifyOnAirdrops();
	level thread watchScrabler();
	
	maps\mp\bots\_bw_match::init();
	maps\mp\bots\_bw_balance::init();
	level thread handleBots();
	level thread onPlayerChat();
	level thread bot_round_tactic_watch();
	BotAiStartMapLog();

	if ( isdefined( level.bots_static_smoke ) && level.bots_static_smoke.size )
	{
		BotAiWriteLevel( "visibility", "static_smoke", "initialized", "volumes=" + level.bots_static_smoke.size );
	}

	array_thread( getentarray( "misc_turret", "classname" ), ::turret_monitoruse_watcher );
}

/*
	Picks a recognizable team plan. Round-based elimination/bomb modes get more
	frequent executes; respawn modes retain more balanced rounds so tactics remain
	surprising instead of becoming constant noise.
*/
bot_pick_round_tactic()
{
	if ( !getdvarint( "bots_play_team_tactics" ) )
	{
		return "balanced";
	}

	roll = randomint( 100 );
	roundMode = level.gametype == "sd" || level.gametype == "arena" || level.gametype == "sab" || level.gametype == "dd";

	if ( roundMode )
	{
		if ( roll < 18 )
		{
			return "coordinated_rush";
		}

		if ( roll < 34 )
		{
			return "split_push";
		}

		if ( roll < 48 )
		{
			return "deep_flank";
		}

		if ( roll < 60 )
		{
			return "slow_execute";
		}

		if ( roll < 70 )
		{
			return "defensive_trap";
		}

		return "balanced";
	}

	if ( roll < 10 )
	{
		return "coordinated_rush";
	}

	if ( roll < 24 )
	{
		return "split_push";
	}

	if ( roll < 35 )
	{
		return "deep_flank";
	}

	if ( roll < 43 )
	{
		return "slow_execute";
	}

	if ( roll < 51 )
	{
		return "defensive_trap";
	}

	return "balanced";
}

bot_select_round_tactics( reason )
{
	level.bots_team_tactic[ "allies" ] = bot_pick_round_tactic();
	level.bots_team_tactic[ "axis" ] = bot_pick_round_tactic();
	level.bots_team_tactic_seed[ "allies" ] = randomint( 10000 );
	level.bots_team_tactic_seed[ "axis" ] = randomint( 10000 );
	level.bots_team_tactic_started[ "allies" ] = gettime();
	level.bots_team_tactic_started[ "axis" ] = gettime();

	detail = "epoch=" + level.bots_team_tactic_epoch + ",reason=" + reason +
		",allies=" + level.bots_team_tactic[ "allies" ] + ",axis=" + level.bots_team_tactic[ "axis" ] +
		",allies_seed=" + level.bots_team_tactic_seed[ "allies" ] + ",axis_seed=" + level.bots_team_tactic_seed[ "axis" ];
	BotAiWriteLevel( "strategy", "team_tactic", "selected", detail );
}

bot_get_round_tactic_key()
{
	if ( isdefined( game[ "roundsplayed" ] ) )
	{
		return game[ "roundsplayed" ];
	}

	return -1;
}

/*
	Refreshes the plan on a real round transition. The prematch edge is a fallback
	for custom modes that do not publish game["roundsplayed"].
*/
bot_round_tactic_watch()
{
	level endon( "game_ended" );
	lastRound = bot_get_round_tactic_key();
	wasPrematch = gameflag( "prematch_done" );
	sawFirstPrematch = wasPrematch;

	for ( ;; )
	{
		wait 0.25;
		currentRound = bot_get_round_tactic_key();
		prematch = gameflag( "prematch_done" );
		newRound = false;

		if ( currentRound >= 0 )
		{
			if ( lastRound < 0 )
			{
				lastRound = currentRound;
			}
			else if ( currentRound != lastRound )
			{
				lastRound = currentRound;
				newRound = true;
			}
		}
		else if ( !wasPrematch && prematch )
		{
			if ( sawFirstPrematch )
			{
				newRound = true;
			}
			else
			{
				sawFirstPrematch = true;
				level.bots_team_tactic_started[ "allies" ] = gettime();
				level.bots_team_tactic_started[ "axis" ] = gettime();
			}
		}

		wasPrematch = prematch;

		if ( newRound )
		{
			level.bots_team_tactic_epoch++;
			level.bots_team_tactic_round = currentRound;
			bot_select_round_tactics( "round_change" );
		}
	}
}

/*
	Change func pointer to ours, so that we can link the player ref to the rocket
*/
fixPredMissile()
{
	for ( i = 0; i < 19; i++ )
	{
		if ( isdefined( level.killstreakfuncs ) && isdefined( level.killstreakfuncs[ "predator_missile" ] ) )
		{
			level.killstreakfuncs[ "predator_missile" ] = ::tryUsePredatorMissileFix;
			break;
		}
		
		wait 0.05;
	}
}

/*
	Starts the threads for bots.
*/
handleBots()
{
	level thread bot_prepare_port_rotation();
	level thread teamBots();
	level thread diffBots();
	level addBots();
	
	while ( !level.intermission )
	{
		wait 0.05;
	}
	
	setdvar( "bots_manage_add", getBotArray().size );
	
	if ( !getdvarint( "bots_main_kickBotsAtEnd" ) )
	{
		return;
	}
	
	bots = getBotArray();
	
	for ( i = 0; i < bots.size; i++ )
	{
		kick( bots[ i ] getentitynumber(), "EXE_PLAYERKICKED" );
	}
}

// IW4x computes a complete usermap hash for each connected slot when
// announcing the new map. Retain the match roster through the scoreboard.
// Only the launcher marks transitions whose destination is a usermap.
bot_prepare_port_rotation()
{
	if ( getdvarint( "bots_main_kickBotsAtEnd" ) || getdvar( "bots_before_usermap" ) == "" )
		return;

	current = getdvar( "mapname" );
	scheduled = false;
	foreach ( name in strtok( getdvar( "bots_before_usermap" ), " " ) )
	{
		if ( name == current )
		{
			scheduled = true;
			break;
		}
	}
	if ( !scheduled && !isdefined( level.bw_room ) )
		return;

	level waittill( "exitLevel_called" );
	if ( !level.intermission || !level.gameEnded || getdvarint( "sv_randomMapRotation" ) ||
		getdvar( "sv_nextMap" ) == "map_restart" )
		return;
	if ( isdefined( level.bw_room ) && isdefined( level.bw_room.winner ) )
	{
		if ( !level.bw_room.port )
			return;
	}
	else if ( !scheduled || getdvar( "sv_mapRotationCurrent" ) != "" )
		return;

	count = 0;
	bots = getBotArray();
	foreach ( bot in bots )
	{
		if ( !isdefined( bot ) || !isplayer( bot ) || !bot istestclient() ||
			!isdefined( bot.pers[ "isBotWarfare" ] ) || !bot.pers[ "isBotWarfare" ] )
			continue;
		kick( bot getentitynumber(), "EXE_PLAYERKICKED" );
		count++;
	}

	// Adaptive rosters must be calculated for the destination rather than
	// queuing the previous map's total. Preserve manual bot counts.
	mode = getdvarint( "bots_manage_fill_mode" );
	if ( mode == 2 || mode == 3 || mode == 5 )
		setdvar( "bots_manage_add", 0 );
	else
		setdvar( "bots_manage_add", count );

	if ( getdvarint( "bots_test_mode" ) )
		BotAiWriteLevel( "server", "port_rotation", "released", "clients=" + count + ",mode=" + mode );
}

/*
	The hook callback for when any player becomes damaged.
*/
onPlayerDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset )
{
	if ( isdefined( self.bw_armor ) )
		iDamage = self maps\mp\bots\_bw_field::absorb( eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, sHitLoc );

	checkMarker = false;
	if ( iDamage > 0 && isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker != self && eAttacker is_bot() )
	{
		if ( !level.teambased || !isdefined( self.team ) || !isdefined( eAttacker.team ) || self.team != eAttacker.team )
		{
			if ( eAttacker BotAiRateAllowed( "hit", 250 ) )
			{
				eAttacker BotAiWrite( "combat", "hit", sMeansOfDeath, "victim=" + self getentitynumber() + ",damage=" + iDamage + ",weapon=" + sWeapon );
			}

			checkMarker = true;
		}
	}

	if ( self is_bot() )
	{
		self maps\mp\bots\_bot_internal::onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );
		self maps\mp\bots\_bot_script::onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );
	}
	
	if ( isdefined( level.prevcallbackplayerdamage ) && level.prevcallbackplayerdamage != ::onPlayerDamage )
	{
		self [[ level.prevcallbackplayerdamage ]]( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset );

		if ( iDamage > 0 && isdefined( self.lastStandParams ) && isdefined( self.lastStandParams.lastStandStartTime ) &&
			self.lastStandParams.lastStandStartTime == gettime() )
			self maps\mp\bots\_bw_profiles::recordStandHit( eAttacker, sWeapon, iDFlags );

		if ( iDamage > 0 && isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker != self &&
			isdefined( eAttacker.bw_live ) && eAttacker.bw_live.kind == "specialist" &&
			isdefined( self.guid ) && isdefined( eAttacker.damagedPlayers ) &&
			isdefined( eAttacker.damagedPlayers[ self.guid ] ) && eAttacker.damagedPlayers[ self.guid ] == gettime() &&
			!( iDFlags & level.iDFLAGS_STUN ) )
			eAttacker maps\mp\bots\_bw_specialist::paint( self, sMeansOfDeath, sWeapon );

		if ( isdefined( level.bw_roster ) && iDamage > 0 && isdefined( self.guid ) && isdefined( eAttacker ) &&
			isdefined( eAttacker.damagedPlayers ) && isdefined( eAttacker.damagedPlayers[ self.guid ] ) &&
			eAttacker.damagedPlayers[ self.guid ] == gettime() && !( iDFlags & level.iDFLAGS_STUN ) )
			self maps\mp\bots\_bw_form::contact( eAttacker, sMeansOfDeath, sWeapon );

		// Stock damage handling rejects protected spawns, shield blocks and
		// other non-hits. The attacker gets feedback only for accepted damage.
		if ( checkMarker && isdefined( eAttacker ) && isdefined( eAttacker.bot ) && isdefined( self.guid ) &&
			isdefined( eAttacker.damagedPlayers ) && isdefined( eAttacker.damagedPlayers[ self.guid ] ) &&
			eAttacker.damagedPlayers[ self.guid ] == gettime() && !( iDFlags & level.iDFLAGS_STUN ) )
			eAttacker maps\mp\bots\_bot_internal::onHitTarget( self, iDamage, sMeansOfDeath );
	}
}

/*
	The hook callback when any player gets killed.
*/
onPlayerKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration )
{
	if ( isdefined( level.bw_roster ) )
		self maps\mp\bots\_bw_form::elimination( eAttacker, eInflictor, sMeansOfDeath, sWeapon );
	scripts\mp\final_killcam::record_kill( self, eInflictor, eAttacker, sMeansOfDeath, sWeapon, timeOffset );
	scripts\mp\bw_strikes::record( self, eInflictor, eAttacker, sMeansOfDeath, sWeapon );

	if ( isdefined( eAttacker ) && isplayer( eAttacker ) && eAttacker is_bot() )
	{
		eAttacker BotPersonalityRecordKill();
		eAttacker BotAiWrite( "combat", "kill", sMeansOfDeath, "victim=" + self getentitynumber() + ",weapon=" + sWeapon + ",hitloc=" + sHitLoc );

		if ( eAttacker != self )
		{
			eAttacker maps\mp\bots\_bot_internal::onKilledTarget( self, sWeapon );
		}
	}

	if ( self is_bot() )
	{
		self maps\mp\bots\_bot_internal::onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
		self maps\mp\bots\_bot_script::onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
	}
	
	if ( isdefined( level.prevcallbackplayerkilled ) && level.prevcallbackplayerkilled != ::onPlayerKilled )
	{
		sWeapon = self maps\mp\bots\_bw_profiles::statDeath( eAttacker, sWeapon );
		self [[ level.prevcallbackplayerkilled ]]( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration );
	}
}

/*
	Installs only the callback links that a round script replaced. Comparing the
	current code pointer prevents our wrapper from ever saving itself as previous
	and recursively calling itself.
*/
bot_install_callbacks( reason )
{
	damageInstalled = false;
	killedInstalled = false;

	if ( isdefined( level.callbackplayerdamage ) && level.callbackplayerdamage != ::onPlayerDamage )
	{
		level.prevcallbackplayerdamage = level.callbackplayerdamage;
		level.callbackplayerdamage = ::onPlayerDamage;
		damageInstalled = true;
	}

	if ( isdefined( level.callbackplayerkilled ) && level.callbackplayerkilled != ::onPlayerKilled )
	{
		level.prevcallbackplayerkilled = level.callbackplayerkilled;
		level.callbackplayerkilled = ::onPlayerKilled;
		killedInstalled = true;
	}

	if ( damageInstalled || killedInstalled )
	{
		if ( !isdefined( level.bot_callback_rehooks ) )
		{
			level.bot_callback_rehooks = 0;
		}

		level.bot_callback_rehooks++;
		BotAiWriteLevel( "lifecycle", "callbacks", reason, "damage=" + damageInstalled + ",killed=" + killedInstalled + ",count=" + level.bot_callback_rehooks );
	}
}

/*
	Round-based gametypes may restore their own damage/death callbacks after the
	first prematch. Reinstall one frame after every prematch event. Event-based
	chaining also lets later third-party wrappers keep us in their own chain.
*/
hook_callbacks()
{
	level endon( "game_ended" );

	// On Alterware fast round restarts this script can initialize after the
	// round's prematch_over notification already happened. A short bounded init
	// window catches that case; equality checks make every retry idempotent.
	for ( i = 0; i < 8; i++ )
	{
		wait 0.25;
		bot_install_callbacks( "script_init" );

		if ( isdefined( level.callbackplayerdamage ) && level.callbackplayerdamage == ::onPlayerDamage &&
			isdefined( level.callbackplayerkilled ) && level.callbackplayerkilled == ::onPlayerKilled )
		{
			break;
		}
	}

	for ( ;; )
	{
		level waittill( "prematch_over" ); // iw4madmin waits this long for some reason...
		wait 0.05; // one frame after other scripts install their callbacks
		bot_install_callbacks( "prematch" );
	}
}

/*
	Fixes gamemodes when level starts.
*/
fixGamemodes()
{
	for ( i = 0; i < 19; i++ )
	{
		if ( isdefined( level.bombzones ) && level.gametype == "sd" )
		{
			for ( i = 0; i < level.bombzones.size; i++ )
			{
				level.bombzones[ i ].onuse = ::onUsePlantObjectFix;
			}
			
			break;
		}
		
		if ( isdefined( level.radios ) && level.gametype == "koth" )
		{
			level thread fixKoth();
			
			break;
		}
		
		if ( isdefined( level.bombzones ) && level.gametype == "dd" )
		{
			level thread fixDem();
			
			break;
		}
		
		wait 0.05;
	}
}

/*
	Converts t5 dd to iw4
*/
fixDem()
{
	for ( ;; )
	{
		level.bombaplanted = level.aplanted;
		level.bombbplanted = level.bplanted;
		
		for ( i = 0; i < level.bombzones.size; i++ )
		{
			bombzone = level.bombzones[ i ];
			
			if ( isdefined( bombzone.trigger.trigger_off ) )
			{
				bombzone.bombexploded = true;
			}
			else
			{
				bombzone.bombexploded = undefined;
			}
		}
		
		wait 0.05;
	}
}

/*
	Fixes the king of the hill headquarters obj
*/
fixKoth()
{
	level.radio = undefined;
	
	for ( ;; )
	{
		wait 0.05;
		
		if ( !isdefined( level.radioobject ) )
		{
			continue;
		}
		
		for ( i = level.radios.size - 1; i >= 0; i-- )
		{
			if ( level.radioobject != level.radios[ i ].gameobject )
			{
				continue;
			}
			
			level.radio = level.radios[ i ];
			break;
		}
		
		while ( isdefined( level.radioobject ) && level.radio.gameobject == level.radioobject )
		{
			wait 0.05;
		}
	}
}

/*
	Adds a notify when the airdrop is dropped
*/
addNotifyOnAirdrops_loop()
{
	dropCrates = getentarray( "care_package", "targetname" );
	
	for ( i = dropCrates.size - 1; i >= 0; i-- )
	{
		airdrop = dropCrates[ i ];
		
		if ( isdefined( airdrop.doingphysics ) )
		{
			continue;
		}
		
		airdrop.doingphysics = true;
		if ( getdvar( "mapname" ) == "mp_bo2yemen" )
			airdrop maps\mp\bots\_bw_field::bindMarker();
		airdrop thread doNotifyOnAirdrop();
	}
}

/*
	Adds a notify when the airdrop is dropped
*/
addNotifyOnAirdrops()
{
	for ( ;; )
	{
		wait 1;
		addNotifyOnAirdrops_loop();
	}
}

/*
	Does the notify
*/
doNotifyOnAirdrop()
{
	self endon( "death" );
	self waittill( "physics_finished" );
	if ( isdefined( self.bw_delivery_site ) )
		self maps\mp\bots\_bw_field::recoverBelowStreet();
	
	self.doingphysics = false;
	
	if ( isdefined( self.owner ) )
	{
		self.owner notify( "crate_physics_done" );
	}
	
	self thread onCarepackageCaptured();
}

/*
	Waits to be captured
*/
onCarepackageCaptured()
{
	self endon( "death" );
	
	self waittill( "captured", player );
	
	if ( isdefined( self.owner ) && self.owner is_bot() )
	{
		self.owner BotNotifyBotEvent( "crate_cap", "captured", self, player );
	}
}

/*
	Thread when any player connects. Starts the threads needed.
*/
onPlayerConnect()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		
		player.bot_isscrambled = false;
		
		player thread onGrenadeFire();
		player thread onWeaponFired();
		player thread maps\mp\bots\_bot_script::bot_case_sounds( "reload_start" );
		if ( level.gametype == "sd" || level.gametype == "dd" || level.gametype == "sab" )
		{
			player thread maps\mp\bots\_bot_script::bot_case_sounds( "use_hold" );
			player thread maps\mp\bots\_bot_script::bot_case_sounds( "bomb_planted" );
		}
		
		player thread connected();
	}
}

/*
	Watches players with scrambler perk
*/
watchScrabler_loop()
{
	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];
		player.bot_isscrambled = false;
	}
	
	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];
		
		if ( !player _hasperk( "specialty_localjammer" ) || !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( player isemped() )
		{
			continue;
		}
		
		for ( h = level.players.size - 1; h >= 0; h-- )
		{
			player2 = level.players[ h ];
			
			if ( player2 == player )
			{
				continue;
			}
			
			if ( level.teambased && player2.team == player.team )
			{
				continue;
			}
			
			if ( distancesquared( player2.origin, player.origin ) > 256 * 256 )
			{
				continue;
			}
			
			player2.bot_isscrambled = true;
		}
	}
}

/*
	Watches players with scrambler perk
*/
watchScrabler()
{
	for ( ;; )
	{
		wait 1;
		
		watchScrabler_loop();
	}
}

/*
	When a bot disconnects.
*/
onDisconnectPlayer()
{
	name = self.name;
	
	self waittill( "disconnect" );
	waittillframeend;
	
	for ( i = 0; i < level.bots.size; i++ )
	{
		bot = level.bots[ i ];
		bot BotNotifyBotEvent( "connection", "disconnected", self, name );
	}
}

/*
	When a bot disconnects.
*/
onDisconnect()
{
	self waittill( "disconnect" );
	
	level.bots = array_remove( level.bots, self );
}

/*
	Called when a player connects.
*/
connected()
{
	self endon( "disconnect" );
	
	for ( i = 0; i < level.bots.size; i++ )
	{
		bot = level.bots[ i ];
		bot BotNotifyBotEvent( "connection", "connected", self, self.name );
	}
	
	self thread onDisconnectPlayer();
	if ( isdefined( level.bw_roster ) )
	{
		if ( !self istestclient() && isdefined( level.bw_challenger ) )
			level.bw_challenger = undefined;
		self thread maps\mp\bots\_bw_form::watch( "objective" );
		self thread maps\mp\bots\_bw_form::watch( "bomb_planted" );
		self thread maps\mp\bots\_bw_form::watch( "bomb_defused" );
	}
	
	if ( !isdefined( self.pers[ "bot_host" ] ) )
	{
		self thread doHostCheck();
	}
	
	if ( !self is_bot() )
	{
		return;
	}
	
	if ( !isdefined( self.pers[ "isBot" ] ) )
	{
		// fast_restart occured...
		self.pers[ "isBot" ] = true;
	}
	
	if ( !isdefined( self.pers[ "isBotWarfare" ] ) )
	{
		self.pers[ "isBotWarfare" ] = true;
		self thread added();
	}
	
	self thread maps\mp\bots\_bot_internal::connected();
	self thread maps\mp\bots\_bot_script::connected();
	
	level.bots[ level.bots.size ] = self;
	self thread onDisconnect();
	
	self thread watchBotDebugEvent();

	waittillframeend; // wait for waittills to process
	level notify( "bot_connected", self );
}

/*
	DEBUG
*/
watchBotDebugEvent()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "bot_event", msg, str, b, c, d, e, f, g );
		
		if ( getdvarint( "bots_main_debug" ) >= 2 )
		{
			big_str = "Bot Warfare debug: " + self.name + ": " + msg;
			
			if ( isdefined( str ) && isstring( str ) )
			{
				big_str += ", " + str;
			}
			
			if ( isdefined( b ) && isstring( b ) )
			{
				big_str += ", " + b;
			}
			
			if ( isdefined( c ) && isstring( c ) )
			{
				big_str += ", " + c;
			}
			
			if ( isdefined( d ) && isstring( d ) )
			{
				big_str += ", " + d;
			}
			
			if ( isdefined( e ) && isstring( e ) )
			{
				big_str += ", " + e;
			}
			
			if ( isdefined( f ) && isstring( f ) )
			{
				big_str += ", " + f;
			}
			
			if ( isdefined( g ) && isstring( g ) )
			{
				big_str += ", " + g;
			}
			
			BotBuiltinPrintConsole( big_str );
		}
		else if ( msg == "debug" && getdvarint( "bots_main_debug" ) )
		{
			BotBuiltinPrintConsole( "Bot Warfare debug: " + self.name + ": " + str );
		}
	}
}

/*
	When a bot gets added into the game.
*/
added()
{
	self endon( "disconnect" );
	
	self thread maps\mp\bots\_bot_internal::added();
	self thread maps\mp\bots\_bot_script::added();
}

/*
	Adds a bot to the game.
*/
add_bot()
{
	claim = maps\mp\bots\_bw_match::reserve();
	bot = addtestclient();
	
	if ( isdefined( bot ) )
	{
		bot.pers[ "isBot" ] = true;
		bot.pers[ "isBotWarfare" ] = true;
		bot maps\mp\bots\_bw_match::assigned( claim );
		bot thread added();
	}
	return isdefined( bot );
}

/*
	A server thread for monitoring all bot's difficulty levels for custom server settings.
*/
diffBots_loop()
{
	var_allies_hard = getdvarint( "bots_skill_allies_hard" );
	var_allies_med = getdvarint( "bots_skill_allies_med" );
	var_axis_hard = getdvarint( "bots_skill_axis_hard" );
	var_axis_med = getdvarint( "bots_skill_axis_med" );
	var_skill = getdvarint( "bots_skill" );
	
	allies_hard = 0;
	allies_med = 0;
	axis_hard = 0;
	axis_med = 0;
	
	if ( var_skill == 8 )
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player.pers[ "team" ] ) )
			{
				continue;
			}
			
			if ( !player is_bot() )
			{
				continue;
			}
			
			if ( player.pers[ "team" ] == "axis" )
			{
				if ( axis_hard < var_axis_hard )
				{
					axis_hard++;
					player.pers[ "bots" ][ "skill" ][ "base" ] = 7;
				}
				else if ( axis_med < var_axis_med )
				{
					axis_med++;
					player.pers[ "bots" ][ "skill" ][ "base" ] = 4;
				}
				else
				{
					player.pers[ "bots" ][ "skill" ][ "base" ] = 1;
				}
			}
			else if ( player.pers[ "team" ] == "allies" )
			{
				if ( allies_hard < var_allies_hard )
				{
					allies_hard++;
					player.pers[ "bots" ][ "skill" ][ "base" ] = 7;
				}
				else if ( allies_med < var_allies_med )
				{
					allies_med++;
					player.pers[ "bots" ][ "skill" ][ "base" ] = 4;
				}
				else
				{
					player.pers[ "bots" ][ "skill" ][ "base" ] = 1;
				}
			}
		}
	}
	else if ( var_skill != 0 && var_skill != 9 )
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !player is_bot() )
			{
				continue;
			}
			
			player.pers[ "bots" ][ "skill" ][ "base" ] = var_skill;
		}
	}
	
	playercount = level.players.size;
	min_diff = getdvarint( "bots_skill_min" );
	max_diff = getdvarint( "bots_skill_max" );
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !player is_bot() )
		{
			continue;
		}
		
		player.pers[ "bots" ][ "skill" ][ "base" ] = int( clamp( player.pers[ "bots" ][ "skill" ][ "base" ], min_diff, max_diff ) );
	}
}

/*
	A server thread for monitoring all bot's difficulty levels for custom server settings.
*/
diffBots()
{
	for ( ;; )
	{
		wait 1.5;
		
		diffBots_loop();
	}
}

/*
	A server thread for monitoring all bot's teams for custom server settings.
*/
teamBots_loop()
{
	teamAmount = getdvarint( "bots_team_amount" );
	toTeam = getdvar( "bots_team" );
	// Factions in free-for-all are cosmetic. Forcing a balance there
	// kills a spawned bot even though it has no teammates.
	if ( toTeam == "autoassign" )
	{
		if ( !isdefined( level.teambased ) || !level.teambased ) return;
		if ( isdefined( level.bw_room ) && level.bw_room.active ) return;
		if ( maps\mp\bots\_bw_roster::pendingSeats() ) return;
	}
	
	alliesbots = 0;
	alliesplayers = 0;
	axisbots = 0;
	axisplayers = 0;
	
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( !isdefined( player.pers[ "team" ] ) )
		{
			continue;
		}
		
		if ( player is_bot() )
		{
			if ( player.pers[ "team" ] == "allies" )
			{
				alliesbots++;
			}
			else if ( player.pers[ "team" ] == "axis" )
			{
				axisbots++;
			}
		}
		else
		{
			if ( player.pers[ "team" ] == "allies" )
			{
				alliesplayers++;
			}
			else if ( player.pers[ "team" ] == "axis" )
			{
				axisplayers++;
			}
		}
	}
	
	allies = alliesbots;
	axis = axisbots;
	
	if ( !getdvarint( "bots_team_mode" ) )
	{
		allies += alliesplayers;
		axis += axisplayers;
	}
	
	if ( toTeam != "custom" )
	{
		if ( getdvarint( "bots_team_force" ) )
		{
			if ( toTeam == "autoassign" )
			{
				if ( abs( axis - allies ) > 1 )
				{
					toTeam = "axis";
					
					if ( axis > allies )
					{
						toTeam = "allies";
					}
				}
			}
			
			if ( toTeam != "autoassign" )
			{
				playercount = level.players.size;
				
				for ( i = 0; i < playercount; i++ )
				{
					player = level.players[ i ];
					
					if ( !isdefined( player.pers[ "team" ] ) )
					{
						continue;
					}
					
					if ( !player is_bot() )
					{
						continue;
					}
					
					if ( player.pers[ "team" ] == toTeam )
					{
						continue;
					}
					
					if ( getdvar( "bots_team" ) == "autoassign" )
						player = player maps\mp\bots\_bw_roster::preferSingle();
					if ( toTeam == "allies" )
					{
						player thread [[ level.allies ]]();
					}
					else if ( toTeam == "axis" )
					{
						player thread [[ level.axis ]]();
					}
					else
					{
						player thread [[ level.spectator ]]();
					}
					
					break;
				}
			}
		}
	}
	else
	{
		playercount = level.players.size;
		
		for ( i = 0; i < playercount; i++ )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player.pers[ "team" ] ) )
			{
				continue;
			}
			
			if ( !player is_bot() )
			{
				continue;
			}
			
			if ( player.pers[ "team" ] == "axis" )
			{
				if ( axis > teamAmount )
				{
					player thread [[ level.allies ]]();
					break;
				}
			}
			else
			{
				if ( axis < teamAmount )
				{
					player thread [[ level.axis ]]();
					break;
				}
				else if ( player.pers[ "team" ] != "allies" )
				{
					player thread [[ level.allies ]]();
					break;
				}
			}
		}
	}
}

/*
	A server thread for monitoring all bot's teams for custom server settings.
*/
teamBots()
{
	for ( ;; )
	{
		wait 1.5;
		teamBots_loop();
	}
}

/*
	A server thread for monitoring all bot's in game. Will add and kick bots according to server settings.
*/
addBots_loop()
{
	botsToAdd = getdvarint( "bots_manage_add" );
	
	if ( botsToAdd > 0 )
	{
		setdvar( "bots_manage_add", 0 );
		
		if ( botsToAdd > 64 )
		{
			botsToAdd = 64;
		}
		
		for ( ; botsToAdd > 0; botsToAdd-- )
		{
			level add_bot();
			wait 0.25;
		}
	}
	
	fillMode = getdvarint( "bots_manage_fill_mode" );
	
	if ( fillMode == 2 || fillMode == 3 || fillMode == 5 )
	{
		setdvar( "bots_manage_fill", getGoodMapAmount() );
	}
	
	fillAmount = getdvarint( "bots_manage_fill" );
	
	players = 0;
	bots = 0;
	spec = 0;
	axisplayers = 0;
	alliesplayers = 0;
	
	playercount = level.players.size;
	
	for ( i = 0; i < playercount; i++ )
	{
		player = level.players[ i ];
		
		if ( player is_bot() )
		{
			bots++;
		}
		else if ( !isdefined( player.pers[ "team" ] ) || ( player.pers[ "team" ] != "axis" && player.pers[ "team" ] != "allies" ) )
		{
			spec++;
		}
		else
		{
			players++;
			
			if ( player.pers[ "team" ] == "axis" )
			{
				axisplayers++;
			}
			else if ( player.pers[ "team" ] == "allies" )
			{
				alliesplayers++;
			}
		}
	}
	
	if ( getdvarint( "bots_manage_fill_spec" ) )
	{
		players += spec;
	}

	// A participant still loading the next map already has a seat.
	// Otherwise the fill loop spawns a replacement and kicks a different
	// member of the announced lineup when that player returns.
	pending = maps\mp\bots\_bw_roster::pendingSeats();
	if ( pending )
	{
		players = max( players, level.bw_travelers );
		if ( fillMode == 1 || fillMode == 3 )
			fillAmount = min( fillAmount, getdvarint( "sv_maxclients" ) - players );
	}
	
	if ( !randomint( 999 ) )
	{
		setdvar( "testclients_doreload", true );
		wait 0.1;
		setdvar( "testclients_doreload", false );
		doExtraCheck();
	}
	
	amount = bots;
	
	if ( fillMode == 0 || fillMode == 2 )
	{
		amount += players;
	}
	
	// use bots as balance
	if ( fillMode == 4 || fillMode == 5 )
	{
		diffPlayers = abs( alliesplayers - axisplayers );
		amount = fillAmount - ( diffPlayers - bots );
		
		if ( players + diffPlayers < fillAmount )
		{
			amount = players + bots;
		}
	}
	
	if ( players <= 0 && getdvarint( "bots_manage_fill_watchplayers" ) )
	{
		amount = fillAmount + bots;
	}
	
	if ( amount < fillAmount )
	{
		setdvar( "bots_manage_add", fillAmount - amount );
	}
	else if ( amount > fillAmount && getdvarint( "bots_manage_fill_kick" ) )
	{
		botsToKick = amount - fillAmount;
		
		if ( botsToKick > 64 )
		{
			botsToKick = 64;
		}
		
		for ( i = 0; i < botsToKick; i++ )
		{
			tempBot = getBotToKick();
			
			if ( isdefined( tempBot ) )
			{
				tempBot = tempBot maps\mp\bots\_bw_roster::preferSingle();
				kick( tempBot getentitynumber(), "EXE_PLAYERKICKED" );
				
				wait 0.25;
			}
		}
	}
}

/*
	A server thread for monitoring all bot's in game. Will add and kick bots according to server settings.
*/
addBots()
{
	level endon( "game_ended" );
	
	bot_wait_for_host();
	
	for ( ;; )
	{
		wait 1.5;
		
		addBots_loop();
	}
}

/*
	A thread for ALL players, will monitor and grenades thrown.
*/
onGrenadeFire()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill ( "grenade_fire", grenade, weaponName );
		
		if ( !isdefined( grenade ) )
		{
			continue;
		}
		
		grenade.name = weaponName;
		if ( ( weaponName == "airdrop_marker_mp" || weaponName == "airdrop_sentry_marker_mp" ) && getdvar( "mapname" ) == "mp_bo2yemen" )
			grenade thread maps\mp\bots\_bw_field::rememberMarker( self, weaponName );
		
		if ( weaponName == "smoke_grenade_mp" )
		{
			grenade thread AddToSmokeList();
		}
		else if ( issubstr( weaponName, "frag_" ) )
		{
			grenade thread AddToFragList( self );
		}
	}
}

/*
	Adds a frag grenade to the list of all frags
*/
AddToFragList( who )
{
	grenade = spawnstruct();
	grenade.origin = self getorigin();
	grenade.velocity = ( 0, 0, 0 );
	grenade.grenade = self;
	grenade.owner = who;
	grenade.team = who.team;
	grenade.throwback = undefined;
	grenade.track_time = gettime();
	
	grenade thread thinkFrag();
	
	level.bots_fraglist ListAdd( grenade );
}

/*
	Watches while the frag exists
*/
thinkFrag()
{
	while ( isdefined( self.grenade ) )
	{
		nowOrigin = self.grenade getorigin();
		self.velocity = ( nowOrigin - self.origin ) * 20;
		self.origin = nowOrigin;
		
		wait 0.05;
	}
	
	level.bots_fraglist ListRemove( self );
}

/*
	Adds a smoke grenade to the list of smokes in the game. Used to prevent bots from seeing through smoke.
*/
AddToSmokeList()
{
	grenade = spawnstruct();
	grenade.origin = self getorigin();
	grenade.state = "moving";
	grenade.grenade = self;
	
	grenade thread thinkSmoke();
	
	level.bots_smokelist ListAdd( grenade );
}

/*
	The smoke grenade logic.
*/
thinkSmoke()
{
	while ( isdefined( self.grenade ) )
	{
		self.origin = self.grenade getorigin();
		self.state = "moving";
		wait 0.05;
	}
	
	self.state = "smoking";
	wait 11.5;
	
	level.bots_smokelist ListRemove( self );
}

/*
	A thread for ALL players when they fire.
*/
onWeaponFired()
{
	self endon( "disconnect" );
	self.bots_firing = false;
	
	for ( ;; )
	{
		self waittill( "weapon_fired" );
		// Record the muzzle event at fire time. A player can switch weapons or
		// leave this position well before another bot hears the report.
		weapon = self getcurrentweapon();
		if ( isdefined( self.bot ) && isdefined( self.bot.manual_ms ) && self.bot.manual_ms > 0 &&
			self.bot.cycle_weapon == weapon && self is_bot() )
		{
			// Leave room for the simulation tick and a short, skill-dependent
			// reset. The next shot still requires a renewed aiming decision.
			base = self.pers[ "bots" ][ "skill" ][ "base" ];
			if ( !isdefined( base ) || base < 1 || base > 7 )
				base = 4;
			self.bot.cycle_until = gettime() + self.bot.manual_ms + 50 + randomint( 65 + ( 7 - base ) * 22 );
		}
		if ( weapon != "none" && !issubstr( weapon, "_silencer" ) && !issubstr( weapon, "_silenced" ) && isWeaponPrimary( weapon ) )
		{
			self.bot_shot_origin = self.origin;
			self.bot_shot_at = gettime();
			// A jammed minimap still leaves an audible local shot. Capture its
			// loudness at the muzzle, before a weapon change or a death.
			self.bot_shot_radius = 680;
			family = weaponclass( weapon );
			if ( family == "sniper" || family == "mg" || family == "spread" )
				self.bot_shot_radius = 910;
			else if ( family == "pistol" )
				self.bot_shot_radius = 435;
			else if ( family == "smg" )
				self.bot_shot_radius = 560;
		}
		if ( isdefined( self.bot ) && isdefined( self.bot.area_burst ) && self.bot.area_burst.weapon == weapon )
		{
			area = self.bot.area_burst;
			if ( !area.shots )
				self BotAiWrite( "combat", "area_fire", "shot", "source=" + area.source + ",smoke=" + area.smoke + ",wall=" + area.wall );
			area.shots++;
		}
		self thread doFiringThread();
	}
}

/*
	Lets bot's know that the player is firing.
*/
doFiringThread()
{
	self endon( "disconnect" );
	self endon( "weapon_fired" );
	self.bots_firing = true;
	wait 1;
	self.bots_firing = false;
}

/*
	When a player chats
*/
onPlayerChat()
{
	for ( ;; )
	{
		level waittill( "say", message, player, is_hidden );
		
		for ( i = 0; i < level.bots.size; i++ )
		{
			bot = level.bots[ i ];
			
			bot BotNotifyBotEvent( "chat", "chat", message, player, is_hidden );
		}
	}
}

/*
	Monitors turret usage
*/
turret_monitoruse_watcher()
{
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill ( "trigger", player );
		
		self monitor_player_turret( player );
		
		self.owner = undefined;
		
		if ( isdefined( player ) )
		{
			player.turret = undefined;
		}
	}
}

/*
	While player uses turret
*/
monitor_player_turret( player )
{
	player endon( "death" );
	player endon( "disconnect" );
	
	player.turret = self;
	self.owner = player;
	
	self waittill( "turret_deactivate" );
}
