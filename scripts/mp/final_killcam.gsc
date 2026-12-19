/*
	One IW4x round replay. The score-limit path in _damage starts a second
	camera after round_end_finished regardless of scr_forceKillcam. Replace
	only that entry point. Leave player death cameras and scoring untouched.
*/
init()
{
	if ( getdvar( "scr_finalkillcam_addon" ) == "" )
		setdvar( "scr_finalkillcam_addon", 1 );
	if ( getdvar( "scr_finalkillcam_time" ) == "" )
		setdvar( "scr_finalkillcam_time", 5 );

	if ( !getdvarint( "scr_finalkillcam_addon" ) )
		return;

	replacefunc( maps\mp\gametypes\_damage::doFinalKillcam, ::nativeRequest );
	level.bw_replay_open = true;
	level thread roundReplay();
}

durationMs()
{
	ms = int( getdvarfloat( "scr_finalkillcam_time" ) * 1000 );
	if ( ms < 2000 )
		return 2000;
	if ( ms > 10000 )
		return 10000;
	return int( ( ms + 25 ) / 50 ) * 50;
}

// The bot callback receives ordinary deaths before stock scoring. The game
// may credit an earlier last-stand attacker when the victim finally dies.
record_kill( victim, inflictor, attacker, cause, weapon, offset )
{
	if ( !isdefined( level.bw_replay_open ) || !level.bw_replay_open ||
		!isdefined( victim ) || !isplayer( victim ) || isdefined( victim.switching_teams ) ||
		( isdefined( level.gameEnded ) && level.gameEnded ) )
		return;

	at = gettime();
	if ( isdefined( victim.useLastStandParams ) && isdefined( victim.lastStandParams ) )
	{
		params = victim.lastStandParams;
		attacker = params.attacker;
		inflictor = params.eInflictor;
		weapon = params.sWeapon;
		cause = params.sMeansOfDeath;
		at = params.lastStandStartTime;
	}

	if ( !eligible( victim, attacker, weapon ) || cause == "MOD_SUICIDE" || cause == "MOD_FALLING" )
		return;

	entity = victim maps\mp\gametypes\_damage::getKillcamEntity( attacker, inflictor, weapon );
	index = -1;
	birth = 0;
	if ( isdefined( entity ) && !isplayer( entity ) )
	{
		index = entity getentitynumber();
		if ( isdefined( entity.birthtime ) )
			birth = entity.birthtime;
	}
	remember( victim, attacker, weapon, index, birth, offset, at );
}

eligible( victim, attacker, weapon )
{
	if ( !isdefined( attacker ) || !isplayer( attacker ) || !isdefined( victim ) ||
		!isplayer( victim ) || victim == attacker || !isdefined( weapon ) || weapon == "nuke_mp" )
		return false;
	return !level.teambased || victim.team != attacker.team;
}

remember( victim, attacker, weapon, index, birth, offset, at )
{
	shot = spawnstruct();
	shot.attacker = attacker;
	shot.shooter = attacker getentitynumber();
	shot.victim = victim;
	shot.lookAt = victim getentitynumber();
	// A planted bomb can kill after the owner has become a spectator.
	// That slot has no first-person player history at the instant of the
	// blast. Preserve the award but use the recorded victim perspective.
	shot.posthumous = !isalive( attacker );
	shot.view = shot.shooter;
	if ( shot.posthumous )
		shot.view = shot.lookAt;
	shot.weapon = weapon;
	shot.index = index;
	shot.birth = birth;
	shot.offset = 0;
	if ( isdefined( offset ) )
		shot.offset = offset;
	shot.at = at;
	level.bw_last_shot = shot;
	replayLog( "record", "attacker=" + shot.shooter + ",victim=" + shot.lookAt + ",weapon=" + weapon +
		",entity=" + index + ",shot_ms=" + at );
}

// A request for a stock award supplies the authoritative projectile and
// latency fields. Never replay a different award in place of a later kill.
nativeRequest( delay, victim, attacker, shooter, index, birth, weapon, deathOffset, offset )
{
	if ( !level.bw_replay_open || !eligible( victim, attacker, weapon ) )
		return;
	shot = level.bw_last_shot;
	if ( isdefined( shot ) && ( shot.attacker != attacker || shot.victim != victim ) )
		return;
	if ( !isdefined( shot ) )
		remember( victim, attacker, weapon, index, birth, offset, gettime() - int( deathOffset * 1000 ) );
	else
	{
		shot.index = index;
		shot.birth = birth;
		shot.offset = offset;
	}
	replayLog( "native", "attacker=" + shooter );
}

roundReplay()
{
	level waittill( "game_ended", result );
	duration = durationMs();
	special = isdefined( result ) && isstring( result ) && ( result == "halftime" || result == "overtime" );

	// These two branches skip the final-camera wait in _gamelogic. Reserve
	// time before their first script frame, including the post-hit footage.
	if ( special && isdefined( level.bw_last_shot ) )
		level.roundEndDelay = 2.0 + duration / 1000.0;

	// Let scoring, the normal camera cleanup and the outcome HUD run once.
	wait 0.1;
	level.bw_replay_open = false;
	shot = level.bw_last_shot;
	if ( !isdefined( shot ) )
	{
		replayLog( "skipped", "no_valid_kill" );
		return;
	}
	if ( !isdefined( shot.attacker ) || ( shot.posthumous && !isdefined( shot.victim ) ) )
	{
		replayLog( "skipped", "shooter_left" );
		return;
	}

	level.showingFinalKillcam = true;
	replayLog( "pending", "age_ms=" + ( gettime() - shot.at ) );
	// The engine stops following the shooter when it catches up to live
	// time. Build enough history for the entire tail before starting.
	tail = int( duration / 4 );
	if ( tail > 1450 )
		tail = 1450;
	// An older kill already has a tail. Start it earlier to save archive
	// space, especially on objective wins after a lull in combat.
	leadIn = 1550;
	age = gettime() - shot.at;
	if ( age > 2500 )
		leadIn = 900;
	if ( age > 7000 )
		leadIn = 150;
	wait ( leadIn / 1000.0 );
	if ( isdefined( shot.attacker ) && ( !shot.posthumous || isdefined( shot.victim ) ) )
		play( shot, duration, tail, special );
	else
		replayLog( "skipped", "shooter_left" );
	level.showingFinalKillcam = false;
}

prepareViewer( shot, offset, duration )
{
	self notify( "reset_outcome" );
	if ( isdefined( self.menuopen ) && self.menuopen )
		self maps\mp\bots\_menu::ExitMenu();
	self closepopupmenu();
	self closeingamemenu();
	self closemenu( "killedby_card_display" );
	self setclientdvars( "ui_opensummary", 0, "cg_drawSpectatorMessages", 0, "cg_draw2D", 0 );
	self visionsetnakedforplayer( getdvar( "mapname" ), 0 );
	self setdepthoffield( 0, 0, 512, 512, 4, 0 );

	// Use IW4's actual snapshot playback without the ordinary death menu,
	// Copycat prompt, timer, button handlers or separate per-client waits.
	self.bw_replay = true;
	self thread clearLateOutcome();
	self notify( "begin_killcam", gettime() );
	self.sessionstate = "spectator";
	self.forcespectatorclient = shot.view;
	self.killcamentity = -1;
	if ( isdefined( shot.victim ) && !shot.posthumous )
		self.killcamentitylookat = shot.lookAt;
	else
		self.killcamentitylookat = -1;
	self.archivetime = offset / 1000.0;
	self.killcamlength = duration / 1000.0;
	self.psoffsettime = shot.offset;
	self.killcam = true;
	self allowspectateteam( "allies", true );
	self allowspectateteam( "axis", true );
	self allowspectateteam( "freelook", true );
	self allowspectateteam( "none", true );
	if ( shot.index >= 0 && !shot.posthumous )
		self thread maps\mp\gametypes\_killcam::setKillCamEntity( shot.index, offset / 1000.0, shot.birth );
}

// The normal result script waits half a second and may wait for a splash
// before it installs its reset_outcome listener. A single early notification
// misses that listener. Clear at the end of each replay frame so delayed
// results cannot cover the shot. Leave scoring and the next summary alone.
clearLateOutcome()
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	while ( isdefined( self.bw_replay ) )
	{
		waittillframeend;
		if ( isdefined( self.bw_replay ) )
			self notify( "reset_outcome" );
		wait 0.05;
	}
}

finishViewer( special )
{
	self.bw_replay = undefined;
	self.killcam = undefined;
	self maps\mp\_utility::ClearKillcamState();
	self.killcamentitylookat = -1;
	self notify( "killcam_ended" );
	self setclientdvar( "cg_draw2D", 1 );
	if ( !special )
		self setclientdvar( "ui_opensummary", 1 );
	self thread maps\mp\gametypes\_playerlogic::spawnEndOfGame();
}

play( shot, duration, tail, special )
{
	start = gettime();
	age = start - shot.at;
	offset = age + duration - tail;
	level notify( "game_cleanup" );
	foreach ( player in level.players )
		player prepareViewer( shot, offset, duration );

	wait 0.05;
	available = offset;
	watching = 0;
	foreach ( player in level.players )
	{
		if ( !isdefined( player.bw_replay ) )
			continue;
		watching++;
		actual = int( player.archivetime * 1000 + 0.5 );
		if ( actual < available )
			available = actual;
	}

	length = duration;
	if ( available < offset - 50 )
	{
		// A trimmed opening can still give us a full replay when the
		// engine retained enough footage on both sides of the kill.
		length = available - age + tail;
		if ( available - age >= 800 && available >= duration + 100 )
			length = duration;
		if ( length > available - 100 )
			length = available - 100;
		if ( length < 0 )
			length = 0;
		replayLog( "buffer_limited", "requested_ms=" + duration + ",client_duration_ms=" + length + ",age_ms=" + age + ",archive_ms=" + available );
	}

	if ( !watching || available < age + 300 || length < 700 || !isdefined( shot.attacker ) )
	{
		foreach ( player in level.players )
		{
			if ( isdefined( player.bw_replay ) )
				player finishViewer( special );
		}
		replayLog( "skipped", "outside_buffer,age_ms=" + age + ",archive_ms=" + available );
		return;
	}

	replayLog( "started", "attacker=" + shot.shooter + ",victim=" + shot.lookAt + ",age_ms=" + age +
		",duration_ms=" + length + ",weapon=" + shot.weapon + ",entity=" + shot.index + ",shot_ms=" + shot.at +
		",view=" + shot.view + ",posthumous=" + shot.posthumous );
	replayLog( "client_started", "watching=" + watching + ",client_duration_ms=" + length );
	foreach ( player in level.players )
	{
		if ( !isdefined( player.bw_replay ) )
			continue;
		player.killcamlength = length / 1000.0;
		player notify( "showing_final_killcam" );
	}

	while ( gettime() < start + length && isdefined( shot.attacker ) && ( !shot.posthumous || isdefined( shot.victim ) ) )
		wait 0.05;

	foreach ( player in level.players )
	{
		if ( isdefined( player.bw_replay ) )
			player finishViewer( special );
	}
	replayLog( "finished", "gate_ms=" + ( gettime() - start ) + ",shooter_connected=" + isdefined( shot.attacker ) );
}

replayLog( state, detail )
{
	if ( getdvarint( "bots_test_mode" ) )
		maps\mp\bots\_bot_utility::BotAiWriteLevel( "server", "final_killcam", state, detail );
}
