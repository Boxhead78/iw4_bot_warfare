// Private dedicated test instances only. Excluded from the play package.
init()
{
	level.bw_audit_shots = 0;
	level.bw_audit_hits = 0;
	level.bw_audit_spawns = 0;
	level.bw_audit_peak = 0;
	level.bw_audit_steps = 0;
	level.bw_audit_distance = 0;
	level.bw_audit_rotation = getdvar( "mapname" ) + "|" + getdvar( "g_gametype" );
	emit( "init", "ready" );
	level thread monitor();
	if ( getdvarint( "bw_music_test" ) && getdvarint( "sv_lanonly" ) && getdvarint( "bots_test_mode" ) )
		level thread musicProbe();
	level thread ended();
	if ( getdvarint( "bw_hud_test" ) && getdvarint( "sv_lanonly" ) )
	{
		emit( "hud_test", 1 );
		if ( getdvarint( "bw_archive_trim" ) )
			emit( "trim_test", 1 );
		level thread signalResultComplete();
		level thread stageOldHud();
	}
	if ( getdvarint( "bw_rotation_test" ) && getdvarint( "sv_lanonly" ) )
		level thread keepOtherClient();
	level thread connected();
}

// Exempt one synthetic connection at the scoreboard. It is still an engine
// test client, but no longer belongs to Bot Warfare when exitLevel runs.
keepOtherClient()
{
	level waittill( "spawning_intermission" );
	foreach ( player in level.players )
	{
		if ( player istestclient() && isdefined( player.pers[ "isBotWarfare" ] ) && player.pers[ "isBotWarfare" ] )
		{
			player.pers[ "isBotWarfare" ] = false;
			emit( "exempt_slot", player getentitynumber() + "|" + level.players.size );
			break;
		}
	}
}

signalResultComplete()
{
	level waittill( "round_end_finished" );
	emit( "result_finished", getdvarint( "scr_gameended" ) );
}

// Stage a previous death camera, an award and a nested Bot Warfare menu.
// Only touch a test client. Neither the dummy fields nor this file ship in play.
stageOldHud()
{
	level waittill( "game_ended" );
	wait 0.4;
	foreach ( player in level.players )
	{
		if ( !player istestclient() || !player maps\mp\bots\_bot_utility::is_bot() )
			continue;
		player maps\mp\gametypes\_killcam::initKCElements();
		if ( !isdefined( player.notifyText2 ) )
			player.notifyText2 = player maps\mp\gametypes\_hud_util::createFontString( "objective", 1 );
		player.kc_timer setTenthsTimer( 30 );
		player.kc_timer.alpha = 1;
		player.kc_skiptext.alpha = 1;
		player.notifyText2.alpha = 1;
		player.menuopen = true;
		player.submenu = "Test";
		player.menutexty[ 0 ] = player maps\mp\gametypes\_hud_util::createFontString( "default", 1 );
		player.menutexty[ 0 ].alpha = 1;
		player.bw_old_hud = true;
		emit( "prior_hud", player getentitynumber() );
		break;
	}
}

// Test the selected aliases after the map and faction scripts finish.
// A successful lookup does not prove that the local mixer played the sound.
musicProbe()
{
	wait 1;
	foreach ( team in strtok( "allies,axis", "," ) )
	{
		faction = game[team];
		if ( !isdefined( faction ) || faction == "" )
			faction = "-";
		foreach ( key in strtok( "spawn,victory,defeat,winning,losing", "," ) )
			musicAlias( team, faction, key, game["music"][key + "_" + team] );
	}
	for ( index = 0; index < 6; index++ )
		musicAlias( "shared", "-", "suspense_" + index, game["music"]["suspense"][index] );
	foreach ( key in strtok( "nuke_music,ui_pulse_text_type,ui_pulse_text_delete", "," ) )
		musicAlias( "shared", "-", key, key );
	emit( "music_end", soundexists( "bw_qa_missing_music_control" ) );
}

musicAlias( team, faction, key, cue )
{
	ok = false;
	if ( !isdefined( cue ) || cue == "" )
		cue = "-";
	else
		ok = soundexists( cue );
	emit( "music", team + "|" + faction + "|" + key + "|" + cue + "|" + ok );
}

emit( event, data )
{
	filewrite( "scriptdata/audit.log", level.bw_audit_rotation + "|" + gettime() + "|" + event + "|" + data + "\n", "append" );
}

connected()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread spawns();
		player thread watchReplays();
		player thread events();
		player thread hold();
		if ( level.gametype == "sd" || level.gametype == "sab" || level.gametype == "dd" )
		{
			player thread bombAction( "bomb_planted" );
			player thread bombAction( "bomb_defused" );
		}
	}
}

// Observe the game events and actual spectator fields independently of the
// add-on's own timer. A second start or a missing exit is a test failure.
deathEvent( shooter, weapon, cause )
{
	if ( level.gameEnded || isdefined( self.switching_teams ) )
		return;
	if ( isdefined( self.useLastStandParams ) && isdefined( self.lastStandParams ) )
	{
		shooter = self.lastStandParams.attacker;
		weapon = self.lastStandParams.sWeapon;
		cause = self.lastStandParams.sMeansOfDeath;
	}
	// Native attribution occurs after this observer. Include autonomous
	// equipment owners in the independent last-opponent check.
	if ( isdefined( shooter ) && !isplayer( shooter ) && isdefined( shooter.owner ) &&
		( shooter.code_classname == "script_vehicle" || shooter.code_classname == "misc_turret" || shooter.code_classname == "script_model" ) )
		shooter = shooter.owner;
	if ( !isdefined( shooter ) || !isplayer( shooter ) || shooter == self || !isdefined( weapon ) ||
		( level.teambased && shooter.team == self.team ) || cause == "MOD_FALLING" || cause == "MOD_SUICIDE" || weapon == "nuke_mp" )
		return;
	side = "player_" + shooter getentitynumber();
	if ( level.teambased ) side = shooter.team;
	emit( "opponent_kill", shooter getentitynumber() + "|" + self getentitynumber() + "|" + weapon + "|" + cause + "|" + isalive( shooter ) + "|" + side );
}

watchReplays()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "begin_killcam" );
		if ( !isdefined( level.gameEnded ) || !level.gameEnded )
			continue;
		if ( getdvarint( "bw_arsenal_test" ) && getdvarint( "sv_lanonly" ) )
			emit( "leftover", self getentitynumber() + "|" + isdefined( self.bw_meter ) + "|" +
				( isdefined( self.bw_actionIcon ) || isdefined( self.bw_prompt ) || isdefined( self.bw_readyIcon ) ) + "|" + isdefined( self.bw_scope ) + "|" +
				isdefined( self.bw_remote ) + "|" + isdefined( self.bw_panel ) );
		emit( "replay_begin", self getentitynumber() + "|" + self maps\mp\bots\_bot_utility::is_bot() );
		self thread watchReplayExit( gettime() );
		if ( isdefined( self.bw_old_hud ) && self istestclient() && getdvarint( "sv_lanonly" ) && getdvarint( "bw_archive_trim" ) )
			self thread trimReplay();
		if ( getdvarint( "bw_hud_test" ) && getdvarint( "sv_lanonly" ) && self maps\mp\bots\_bot_utility::is_bot() )
			self thread lateOutcome();
	}
}

// Reproduce a live buffer contraction on one synthetic viewer. An early
// change precedes the effect, the second cuts the ramp while it is active.
trimReplay()
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	wait 0.1;
	if ( !isdefined( level.bw_last_shot ) )
		return;
	shot = level.bw_last_shot.at;
	while ( shot + int( self.archivetime * 1000 + 0.5 ) - gettime() > 2250 )
		wait 0.05;
	self cutHistory( 600 );
	while ( shot + int( self.archivetime * 1000 + 0.5 ) - gettime() > 500 )
		wait 0.05;
	self cutHistory( 200 );
}

cutHistory( amount )
{
	history = int( self.archivetime * 1000 + 0.5 );
	if ( history > amount )
	{
		self.archivetime = ( history - amount ) / 1000.0;
		emit( "trim_history", history + "|" + amount + "|" + self getentitynumber() );
	}
}

// The stock result scripts can register after a camera has started, for
// example while waiting for a challenge splash. Use an empty element and
// the game's own HUD teardown. This measures lifetime, never rendered pixels.
lateOutcome()
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	delay = 150 + ( self getentitynumber() % 6 ) * 250;
	wait ( delay / 1000.0 );
	title = self maps\mp\gametypes\_hud_util::createFontString( "objective", 1 );
	title.alpha = 0;
	title.archived = false;
	if ( level.teambased )
		self thread maps\mp\gametypes\_hud_message::resetTeamOutcomeNotify( title );
	else
		self thread maps\mp\gametypes\_hud_message::resetOutcomeNotify( title );
	wait 0.1;
	emit( "late_outcome", self getentitynumber() + "|" + delay + "|" + isdefined( title ) );
	if ( isdefined( title ) )
		title maps\mp\gametypes\_hud_util::destroyElem();
}

watchReplayExit( started )
{
	self endon( "disconnect" );
	self thread watchReplayFrames();
	self waittill( "killcam_ended" );
	emit( "replay_end", self getentitynumber() + "|" + ( gettime() - started ) + "|" + self.sessionstate );
	wait 0.1;
	if ( isdefined( self.bw_old_hud ) )
		emit( "timer_after", isdefined( self.kc_timer ) && self.kc_timer.alpha > 0 );
	emit( "replay_exit", self getentitynumber() + "|" + isdefined( self.killcam ) + "|" +
		self.forcespectatorclient + "|" + int( self.archivetime * 1000 ) + "|" + self.killcamentity );
}

watchReplayFrames()
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	wait 0.1;
	frames = 0;
	while ( frames < 46 )
	{
		if ( isdefined( self.bw_old_hud ) )
		{
			timer = isdefined( self.kc_timer ) && self.kc_timer.alpha > 0;
			splash = isdefined( self.notifyText2 ) && self.notifyText2.alpha > 0;
			skip = isdefined( self.kc_skiptext ) && self.kc_skiptext.alpha > 0;
			menu = self.menuopen || isdefined( self.menutexty[ 0 ] );
			emit( "presentation", getdvarint( "scr_gameended" ) + "|" + timer + "|" + splash +
				"|" + isdefined( level.doingFinalKillcamFx ) + "|" + skip + "|" + menu );
		}
		emit( "replay_frame", self getentitynumber() + "|" + self.sessionstate + "|" + self.forcespectatorclient +
			"|" + int( self.archivetime * 1000 ) + "|" + self.killcamentity + "|" + isdefined( self.killcam ) );
		frames++;
		wait 0.25;
	}
}

bombAction( event )
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( event );
		emit( event, self getentitynumber() + "|" + self.team + "|" + self.origin );
	}
}

hold()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "use_hold" );
		emit( "hold", self getentitynumber() + "|" + self usebuttonpressed() + "|" + self.origin );
	}
}

spawns()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "spawned_player" );
		level.bw_audit_spawns++;
		self.bw_audit_last = self.origin;
		if ( !isdefined( self.bw_first_spawn ) )
			self.bw_first_spawn = self.origin;
		if ( getdvarint( "bw_spawn_check" ) && getdvarint( "sv_lanonly" ) )
		{
			self thread spawnExposure( gettime(), self.origin );
			self thread nextDeath( gettime(), self.origin );
		}
	}
}

// QA only. These observations never enter the bot state or spawn selection.
spawnExposure( start, pos )
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	level endon( "game_ended" );
	wait 0.25;
	if ( !isdefined( self.team ) )
		return;

	nearest = -1;
	exposed = -1;
	visible = 0;
	count = 0;
	eye = pos + ( 0, 0, 55 );
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || other == self || !isalive( other ) || !isdefined( other.team ) || other.team == "spectator" )
			continue;
		if ( level.gametype != "dm" && other.team == self.team )
			continue;

		count++;
		gap = int( distance( pos, other.origin ) );
		if ( nearest < 0 || nearest > gap )
			nearest = gap;

		if ( !bullettracepassed( eye, other geteye(), false, undefined ) )
			continue;

		visible++;
		if ( exposed < 0 || exposed > gap )
			exposed = gap;
	}

	line = self getentitynumber() + "|" + self.team + "|" + start + "|" + pos + "|" + count + "|" + nearest + "|" + visible + "|" + exposed;
	emit( "exposure", line );
}

nextDeath( start, pos )
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	level endon( "game_ended" );
	self waittill( "death" );
	emit( "lifetime", self getentitynumber() + "|" + start + "|" + ( gettime() - start ) + "|" + pos + "|" + int( distance( pos, self.origin ) ) );
}

events()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "objective", action );
		if ( isdefined( action ) )
			emit( "objective", self getentitynumber() + "|" + action + "|" + self.origin );
	}
}

shot()
{
	level.bw_audit_shots++;
	self.bw_audit_shot_id = level.bw_audit_shots;
	self.bw_audit_fired = gettime();
}

hit( cause )
{
	if ( cause != "MOD_RIFLE_BULLET" && cause != "MOD_PISTOL_BULLET" && cause != "MOD_HEAD_SHOT" )
		return;

	// One hit per fire event, even with multiple pellets or penetration.
	if ( !isdefined( self.bw_audit_fired ) || gettime() - self.bw_audit_fired > 100 )
		return;

	if ( isdefined( self.bw_audit_last_hit ) && self.bw_audit_last_hit == self.bw_audit_shot_id )
		return;

	self.bw_audit_last_hit = self.bw_audit_shot_id;
	level.bw_audit_hits++;
}

ended()
{
	level waittill( "game_ended", winner );
	sample( "end" );
	result = "draw";
	if ( isdefined( winner ) && isstring( winner ) )
		result = winner;
	else if ( isdefined( winner ) && isplayer( winner ) )
		result = "player_" + winner getentitynumber();

	emit( "winner", result );
	// Round points are awarded by the game type after the first notification.
	wait 0.4;
	if ( isdefined( game[ "roundsWon" ] ) && isdefined( game[ "roundsWon" ][ "allies" ] ) && isdefined( game[ "roundsWon" ][ "axis" ] ) )
		emit( "rounds", game[ "roundsWon" ][ "allies" ] + "|" + game[ "roundsWon" ][ "axis" ] );
}

monitor()
{
	level endon( "game_ended" );
	wait 1;
	sample( "ready" );
	if ( getdvarint( "bw_spawn_check" ) && isdefined( level.waypoints ) )
	{
		if ( isdefined( level.bw_adjusted_spawns ) && isdefined( level.bw_added_spawns ) )
		{
			loaded = 0;
			if ( isdefined( level.teamspawnpoints ) && isdefined( level.teamspawnpoints[ "allies" ] ) )
				loaded = level.teamspawnpoints[ "allies" ].size;
			emit( "spawn_layout", level.bw_adjusted_spawns + "|" + level.bw_added_spawns + "|" + loaded );
		}
		rockets = 0;
		aimed = 0;
		foreach ( point in level.waypoints )
		{
			if ( point.type == "javelin" )
			{
				rockets++;
				if ( isdefined( point.jav_point ) )
					aimed++;
			}
		}
		emit( "launcher_targets", rockets + "|" + aimed );
	}
	for ( ;; )
	{
		for ( i = 0; i < 10; i++ )
		{
			wait 0.5;
			if ( isdefined( level.nukeincoming ) && !isdefined( level.bw_nuke_seen ) )
			{
				level.bw_nuke_seen = true;
				emit( "nuke", "incoming" );
			}
			foreach ( player in level.players )
			{
				if ( !isalive( player ) )
					continue;

				if ( isdefined( player.bw_audit_last ) )
				{
					d = distance( player.bw_audit_last, player.origin );
					if ( d > 16 && d < 256 )
					{
						level.bw_audit_steps++;
						level.bw_audit_distance += int( d );
					}
				}

				player.bw_audit_last = player.origin;
				if ( isdefined( player.pers[ "cur_kill_streak" ] ) && player.pers[ "cur_kill_streak" ] > level.bw_audit_peak )
				{
					level.bw_audit_peak = player.pers[ "cur_kill_streak" ];
					emit( "streak", player getentitynumber() + "|" + level.bw_audit_peak );
				}
			}
		}

		sample( "tick" );
	}
}

sample( event )
{
	allies = 0;
	axis = 0;
	alive = 0;
	players = 0;
	score = 0;
	if ( isdefined( level.players ) )
	{
		foreach ( player in level.players )
		{
			players++;
			if ( isalive( player ) )
				alive++;
			if ( isdefined( player.team ) && player.team == "allies" )
				allies++;
			if ( isdefined( player.team ) && player.team == "axis" )
				axis++;
			if ( isdefined( player.score ) )
				score += player.score;
		}
	}

	wps = 0;
	if ( isdefined( level.waypoints ) )
		wps = level.waypoints.size;

	a = 0;
	b = 0;
	if ( isdefined( game[ "teamScores" ] ) && isdefined( game[ "teamScores" ][ "allies" ] ) )
		a = game[ "teamScores" ][ "allies" ];
	if ( isdefined( game[ "teamScores" ] ) && isdefined( game[ "teamScores" ][ "axis" ] ) )
		b = game[ "teamScores" ][ "axis" ];
	line = players + "|" + alive + "|" + allies + "|" + axis + "|" + wps;
	line += "|" + level.bw_audit_spawns + "|" + level.bw_audit_steps + "|" + level.bw_audit_distance;
	line += "|" + level.bw_audit_shots + "|" + level.bw_audit_hits + "|" + level.bw_audit_peak;
	line += "|" + a + "|" + b + "|" + score;
	// Keep the full live count. Report added turns separately so an
	// incomplete CSV load cannot disappear behind a new detour.
	if ( isdefined( level.bw_site_added ) )
		line += "|" + level.bw_site_base + "|" + level.bw_site_added;
	if ( event == "end" && isdefined( level.bw_dm_checked ) )
		emit( "spawn_review", level.bw_dm_checked + "|" + level.bw_dm_changed + "|" + level.bw_dm_choices );
	emit( event, line );
}
