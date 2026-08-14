/*
	Server-side final killcam add-on.

	IW4 already retains the snapshots needed for projectile and remote-weapon
	cameras. This script plays the latest valid kill from either team through one
	synchronized manual path. Keeping it separate from the bot behavior also makes
	it work when bots_main is disabled.

	DVAR:
	- scr_finalkillcam_addon <bool>
	  1 - enable the add-on (default)
	- scr_finalkillcam_time <float>
	  total final-killcam duration in seconds (default 5, range 2-10)
*/

init()
{
	if ( getdvar( "scr_finalkillcam_addon" ) == "" )
	{
		setdvar( "scr_finalkillcam_addon", true );
	}

	if ( getdvar( "scr_finalkillcam_time" ) == "" )
	{
		setdvar( "scr_finalkillcam_time", 5 );
	}

	// A map restart can interrupt a compatibility replay on unusual game-script
	// packs. Restore any temporary stock killcam settings left by that round.
	final_killcam_restore_duration();

	if ( !getdvarint( "scr_finalkillcam_addon" ) )
	{
		// Keep the add-on's master switch authoritative on builds that support
		// the native force-killcam dvar as well.
		setdvar( "scr_forceKillcam", false );
		return;
	}

	// The AlterWare game scripts used by this server do not expose the native
	// final-killcam fields. Keep their playback disabled so it cannot race the
	// add-on for level.showingFinalKillcam or cut the compatibility replay short.
	setdvar( "scr_forceKillcam", false );
	setdvar( "scr_forceKillcam_winnersKill", false );
	setdvar( "scr_game_allowFinalKillcam", false );

	level thread final_killcam_apply();
	level thread final_killcam_prepare_round_end();
}

final_killcam_get_duration()
{
	duration = getdvarfloat( "scr_finalkillcam_time" );

	if ( duration < 2 )
	{
		duration = 2;
	}
	else if ( duration > 10 )
	{
		duration = 10;
	}

	return duration;
}

/*
	The native IW4 killcam separates footage before the kill from its post-kill
	tail. Explicitly setting both values makes the complete replay five seconds by
	default. These stock dvars also cover the native final-killcam implementation;
	the compatibility call below additionally receives an exact total-time cap.
*/
final_killcam_apply_duration()
{
	duration = final_killcam_get_duration();
	postTime = 2;
	originalTime = getdvar( "scr_killcam_time" );
	originalPostTime = getdvar( "scr_killcam_posttime" );

	if ( originalTime == "" )
	{
		originalTime = "<empty>";
	}

	if ( originalPostTime == "" )
	{
		originalPostTime = "<empty>";
	}

	setdvar( "scr_finalkillcam_saved_time", originalTime );
	setdvar( "scr_finalkillcam_saved_posttime", originalPostTime );
	setdvar( "scr_finalkillcam_duration_active", true );

	if ( duration < postTime + 0.05 )
	{
		postTime = duration - 0.05;
	}

	setdvar( "scr_killcam_time", duration - postTime );
	setdvar( "scr_killcam_posttime", postTime );
}

final_killcam_restore_duration()
{
	if ( !getdvarint( "scr_finalkillcam_duration_active" ) )
	{
		return;
	}

	originalTime = getdvar( "scr_finalkillcam_saved_time" );
	originalPostTime = getdvar( "scr_finalkillcam_saved_posttime" );

	if ( originalTime == "<empty>" )
	{
		originalTime = "";
	}

	if ( originalPostTime == "<empty>" )
	{
		originalPostTime = "";
	}

	setdvar( "scr_killcam_time", originalTime );
	setdvar( "scr_killcam_posttime", originalPostTime );
	setdvar( "scr_finalkillcam_duration_active", false );
}

final_killcam_apply()
{
	// Apply the level fields when a script pack happens to define them, but keep
	// the add-on authoritative on every build. Mixing native and compatibility
	// playback is what allowed halftime/map-restart code to end a replay early.
	wait 0.05;

	if ( isdefined( level.forceFinalKillcam ) )
	{
		level.forceFinalKillcam = false;
	}

	if ( isdefined( level.forceFinalKillcamWinnersKill ) )
	{
		level.forceFinalKillcamWinnersKill = false;
	}

	if ( isdefined( level.allowFinalKillcam ) )
	{
		level.allowFinalKillcam = false;
	}

	level.finalKillcamAddonNative = false;
	println( "[FINAL KILLCAM] enabled: synchronized compatibility playback, latest valid kill" );
	final_killcam_log( "compatibility", "single_path=1" );
}

/*
	Older game-script packs do not expose the native force-killcam fields. Mark a
	valid compatibility replay as pending as soon as the round ends so their game
	flow waits for it before displaying the side-switch splash or restarting.

	Playback must also start here. Waiting for round_end_finished ages the stored
	kill by another five or more seconds. IW4 then trims the pre-kill snapshots and
	only the roughly two-second post-kill tail remains visible.
*/
final_killcam_prepare_round_end()
{
	level waittill( "game_ended" );

	if ( !getdvarint( "scr_finalkillcam_addon" ) )
	{
		return;
	}

	// Apply the override only after gameplay has ended. Normal mid-round killcams
	// retain the server's original settings and are restored after this replay.
	final_killcam_apply_duration();
	duration = final_killcam_get_duration();

	// The stock halftime and overtime paths restart the map after roundEndDelay
	// without checking level.showingFinalKillcam. Its default is only four
	// seconds, so keep those transitions alive for the complete replay as well.
	if ( isdefined( level.roundEndDelay ) && level.roundEndDelay < duration )
	{
		level.roundEndDelay = duration;
	}

	if ( isdefined( level.finalKillcamAddonRecordedAt ) &&
		gettime() - level.finalKillcamAddonRecordedAt <= 15000 )
	{
		level.showingFinalKillcam = true;
		level.finalKillcamAddonPending = true;
		final_killcam_log( "pending", "compatibility=1,age_ms=" +
			( gettime() - level.finalKillcamAddonRecordedAt ) );

		// Ordinary death killcams clean themselves up on game_ended and the stock
		// round code frees gameplay HUD one frame later. Suppress its outcome HUD
		// immediately, then give both paths two frames to settle before playback.
		final_killcam_hide_round_hud();
		level thread final_killcam_suppress_round_hud();
		wait 0.1;
	}

	final_killcam_play_compatibility();
	final_killcam_restore_duration();
}

/*
	Called by the existing global death callback.  This retains the data that the
	engine needs to reconstruct ordinary, projectile, turret and remote-weapon
	killcams.  Suicides and environmental deaths are not valid "last kills".
*/
record_kill( victim, inflictor, attacker, meansOfDeath, weapon, timeOffset )
{
	if ( !getdvarint( "scr_finalkillcam_addon" ) ||
		!isdefined( victim ) || !isplayer( victim ) ||
		!isdefined( attacker ) || !isplayer( attacker ) || attacker == victim )
	{
		return;
	}

	level.finalKillcamAddonVictim = victim;
	level.finalKillcamAddonAttacker = attacker;
	level.finalKillcamAddonAttackerNum = attacker getentitynumber();
	level.finalKillcamAddonWeapon = weapon;
	level.finalKillcamAddonMeansOfDeath = meansOfDeath;
	level.finalKillcamAddonTimeOffset = 0;

	if ( isdefined( timeOffset ) )
	{
		level.finalKillcamAddonTimeOffset = timeOffset;
	}

	level.finalKillcamAddonEntityNum = -1;
	level.finalKillcamAddonEntityStartTime = 0;
	level.finalKillcamAddonRecordedAt = gettime();

	// Bullet kills normally use the attacker directly and therefore need no
	// auxiliary entity.  Projectiles, vehicles and turrets do.
	if ( isdefined( inflictor ) && !isplayer( inflictor ) )
	{
		level.finalKillcamAddonEntityNum = inflictor getentitynumber();

		if ( isdefined( inflictor.birthtime ) )
		{
			level.finalKillcamAddonEntityStartTime = inflictor.birthtime;
		}
	}

	final_killcam_log( "record", "attacker=" + level.finalKillcamAddonAttackerNum +
		",victim=" + victim getentitynumber() + ",weapon=" + weapon +
		",entity=" + level.finalKillcamAddonEntityNum );
}

/*
	The stock round flow creates its outcome splash and sets ui_opensummary after
	game_ended. Clear the current HUD once, then keep just those outcome elements
	suppressed while the replay runs. Menus are not repeatedly closed because the
	stock killcam uses one for the attacker's player card.
*/
final_killcam_hide_round_hud()
{
	foreach ( player in level.players )
	{
		player notify( "reset_outcome" );
		player closepopupmenu();
		player closeingamemenu();
		player setclientdvar( "ui_opensummary", 0 );
	}

	level notify( "game_cleanup" );
}

final_killcam_suppress_round_hud()
{
	level endon( "final_killcam_hud_finished" );

	while ( isdefined( level.finalKillcamAddonPending ) &&
		level.finalKillcamAddonPending )
	{
		foreach ( player in level.players )
		{
			player notify( "reset_outcome" );
			player setclientdvar( "ui_opensummary", 0 );
		}

		wait 0.05;
	}
}

final_killcam_restore_round_hud()
{
	foreach ( player in level.players )
	{
		player setclientdvar( "ui_opensummary", 1 );
	}
}

final_killcam_play_compatibility()
{
	if ( !isdefined( level.finalKillcamAddonRecordedAt ) ||
		!isdefined( level.finalKillcamAddonVictim ) ||
		!isdefined( level.finalKillcamAddonAttacker ) )
	{
		println( "[FINAL KILLCAM] skipped: round contained no valid kill" );
		final_killcam_log( "skipped", "no_valid_kill" );
		final_killcam_clear_pending();
		return;
	}

	// IW4 retains roughly fifteen seconds of snapshots for killcam replay.  An
	// older kill cannot be reconstructed safely and would show invalid footage.
	age = ( gettime() - level.finalKillcamAddonRecordedAt ) / 1000.0;

	if ( age > 15.0 )
	{
		println( "[FINAL KILLCAM] skipped: last valid kill is outside the replay buffer" );
		final_killcam_log( "skipped", "outside_buffer,age_ms=" + int( age * 1000 ) );
		final_killcam_clear_pending();
		return;
	}

	victim = level.finalKillcamAddonVictim;
	attacker = level.finalKillcamAddonAttacker;

	if ( !isdefined( victim ) || !isplayer( victim ) ||
		!isdefined( attacker ) || !isplayer( attacker ) )
	{
		println( "[FINAL KILLCAM] skipped: attacker or victim disconnected" );
		final_killcam_log( "skipped", "player_disconnected" );
		final_killcam_clear_pending();
		return;
	}

	level.showingFinalKillcam = true;
	attacker.finalKill = true;

	duration = final_killcam_get_duration();
	playbackStartedAt = gettime();
	playbackDeadline = playbackStartedAt + int( duration * 1000 );
	println( "[FINAL KILLCAM] playback started" );
	final_killcam_log( "started", "age_ms=" + int( age * 1000 ) +
		",duration_ms=" + int( duration * 1000 ) +
		",weapon=" + level.finalKillcamAddonWeapon + ",entity=" + level.finalKillcamAddonEntityNum );

	foreach ( player in level.players )
	{
		player closepopupmenu();
		player closeingamemenu();
		player.killcamentitylookat = victim getentitynumber();

		player thread maps\mp\gametypes\_killcam::killcam(
			level.finalKillcamAddonAttackerNum,
			level.finalKillcamAddonEntityNum,
			level.finalKillcamAddonEntityStartTime,
			level.finalKillcamAddonWeapon,
			age,
			level.finalKillcamAddonTimeOffset,
			0,
			duration,
			attacker,
			victim
		);
	}

	wait 0.1;
	watchingAtStart = final_killcam_count_players_watching();
	clientDuration = final_killcam_shortest_client_duration();
	final_killcam_log( "client_started", "watching=" + watchingAtStart +
		",client_duration_ms=" + clientDuration );

	if ( clientDuration >= 0 && clientDuration < int( duration * 1000 ) - 250 )
	{
		final_killcam_log( "buffer_limited", "requested_ms=" +
			int( duration * 1000 ) + ",client_duration_ms=" + clientDuration +
			",age_ms=" + int( age * 1000 ) );
	}

	clientsFinishedLogged = watchingAtStart <= 0;

	// level.showingFinalKillcam is also the stock round-restart gate. Keep it true
	// for the requested visible duration even if a client reports killcam cleanup
	// a frame early. This prevents halftime/switching-sides from racing playback.
	while ( gettime() < playbackDeadline )
	{
		level.showingFinalKillcam = true;

		if ( !clientsFinishedLogged && !final_killcam_any_player_watching() )
		{
			clientsFinishedLogged = true;
			final_killcam_log( "clients_finished", "client_visible_ms=" +
				( gettime() - playbackStartedAt ) );
		}

		wait 0.05;
	}

	// Normal playback ends at the same deadline. Allow only a short frame grace
	// for its cleanup rather than extending the round by an unbounded wait.
	cleanupDeadline = gettime() + 500;

	while ( final_killcam_any_player_watching() && gettime() < cleanupDeadline )
	{
		wait 0.05;
	}

	level.showingFinalKillcam = false;
	level.finalKillcamAddonPending = undefined;
	level notify( "final_killcam_hud_finished" );
	final_killcam_restore_round_hud();
	println( "[FINAL KILLCAM] playback finished" );
	final_killcam_log( "finished", "gate_ms=" + ( gettime() - playbackStartedAt ) +
		",players_still_watching=" + final_killcam_any_player_watching() );
}

final_killcam_clear_pending()
{
	if ( isdefined( level.finalKillcamAddonPending ) && level.finalKillcamAddonPending )
	{
		level.showingFinalKillcam = false;
		level.finalKillcamAddonPending = undefined;
		level notify( "final_killcam_hud_finished" );
	}
}

final_killcam_count_players_watching()
{
	count = 0;

	foreach ( player in level.players )
	{
		if ( isdefined( player.killcam ) )
		{
			count++;
		}
	}

	return count;
}

final_killcam_shortest_client_duration()
{
	shortest = -1;

	foreach ( player in level.players )
	{
		if ( !isdefined( player.killcam ) || !isdefined( player.killcamlength ) )
		{
			continue;
		}

		duration = int( player.killcamlength * 1000 );

		if ( shortest < 0 || duration < shortest )
		{
			shortest = duration;
		}
	}

	return shortest;
}

final_killcam_any_player_watching()
{
	foreach ( player in level.players )
	{
		if ( isdefined( player.killcam ) )
		{
			return true;
		}
	}

	return false;
}

final_killcam_log( state, detail )
{
	if ( getdvarint( "bots_test_mode" ) )
	{
		maps\mp\bots\_bot_utility::BotAiWriteLevel( "server", "final_killcam", state, detail );
	}
}
