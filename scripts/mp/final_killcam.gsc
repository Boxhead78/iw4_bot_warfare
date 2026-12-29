/*
	One IW4x round replay. The score-limit path in _damage starts a second
	camera after round_end_finished regardless of scr_forceKillcam. Replace
	only that entry point. Use IW4's own spectator and scoring paths.
*/
#include maps\mp\_utility;

init()
{
	if ( getdvar( "scr_finalkillcam_addon" ) == "" )
		setdvar( "scr_finalkillcam_addon", 1 );
	if ( getdvar( "scr_finalkillcam_time" ) == "" )
		setdvar( "scr_finalkillcam_time", 5 );

	if ( !getdvarint( "scr_finalkillcam_addon" ) )
		return;

	replacefunc( maps\mp\gametypes\_damage::doFinalKillcam, ::nativeRequest );
	level.bw_winning_shots = [];
	level.bw_replay_open = true;
	level thread resetReplayFlag();
	level thread roundReplay();
}

// A client that left during playback may still have the private display
// flag. Clear it on the next connection, before any regular killcam.
resetReplayFlag()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		if ( !player istestclient() )
			player setclientdvar( "bw_final_view", 0 );
	}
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

// An autonomous kill may be far away from its owner. Keep a short
// camera path in the normal snapshot archive. This entity has neither
// collision nor a damage callback. The native camera supplies the gaze.
watch( actor )
{
	if ( ( !isdefined( level.bw_replay_open ) || !level.bw_replay_open ) &&
		( !isdefined( level.killcam ) || !level.killcam ) )
		return;
	self.bw_focus = actor;
	camera = spawn( "script_model", self.origin );
	camera setmodel( "tag_origin" );
	camera.birthtime = gettime();
	self.bw_camera = camera;
	camera thread follow( self );
}

// The IW4 camera rides above its reference point. Test the boom at
// head and shoulder height. Retract before a wall and ease back out.
room( unit, direction )
{
	eye = unit.origin + (0,0,44);
	scan = bullettrace( eye, eye + direction * 197 + (0,0,30), false, unit );
	span = scan["fraction"] * 197;
	low = unit.origin + (0,0,19);
	hit = bullettrace( low, low + direction * span + (0,0,21), false, unit );
	return max( 0, span * hit["fraction"] - 14 );
}

follow( unit )
{
	yaw = unit.angles[1];
	sign = 1;
	reach = 184;
	first = true;
	while ( isdefined( unit ) && !level.gameEnded && !isdefined( unit.bw_disposed ) )
	{
		// Follow changes in heading without an instant orbit at corners.
		yaw = angleclamp180( yaw + max( -24, min( 24, angleclamp180( unit.angles[1] - yaw ) ) ) );
		rear = anglestoforward( (0,yaw + 180 + sign * 24,0) );
		clear = room( unit, rear );
		if ( clear < 104 )
		{
			alt = anglestoforward( (0,yaw + 180 - sign * 24,0) );
			space = room( unit, alt );
			if ( space > clear + 30 )
			{
				sign *= -1;
				rear = alt;
				clear = space;
			}
		}
		reach = min( clear, reach + 23 );
		goal = unit.origin + rear * reach;
		if ( first || !bullettracepassed( self.origin + (0,0,60), goal + (0,0,60), false, unit ) )
			self.origin = goal;
		else
			self moveto( goal, 0.1 );
		first = false;
		wait 0.1;
	}
	// Keep the final point through the short slow-motion tail.
	wait 1.65;
	self delete();
}

// IW4 ignores a script model when it chooses a regular death camera.
// Keep the original victim timer, controls, card and ranking. At the end
// of the setup frame, select the same archived view used by the final
// replay. The recorded entity numbers may already be gone from live play.
trackAttack( shooter, camera, target, birth, hit )
{
	self endon( "disconnect" );
	self endon( "spawned" );
	level endon( "game_ended" );
	self waittill( "begin_killcam" );
	self endon( "killcam_ended" );
	waittillframeend;
	if ( isdefined( self.bw_replay ) || self.sessionstate != "spectator" ||
		self.forcespectatorclient != shooter || self.archivetime <= 0 ||
		self.killcamentity >= 0 || !isdefined( birth ) )
		return;

	// Leave two snapshots for the view and focus to enter the buffer.
	// Stock code recalculates both timers from archivetime on its next tick.
	if ( hit - birth >= 450 )
	{
		span = ( gettime() - birth - 100 ) / 1000.0;
		if ( span < self.archivetime )
			self.archivetime = span;
	}
	self.killcamentitylookat = target;
	self thread clearAttack( target );
	self thread maps\mp\gametypes\_killcam::setKillCamEntity( camera, self.archivetime, birth + 100 );
}

clearAttack( target )
{
	self endon( "disconnect" );
	self waittill( "killcam_ended" );
	// After a respawn IW4 ignores a negative look-at assignment.
	// Restore the viewer's normal target even when skip spawned them
	// on this same tick. A newer final camera owns its own focus.
	if ( !isdefined( self.bw_replay ) && self.killcamentitylookat == target )
		self.killcamentitylookat = self getentitynumber();
}

// The bot callback receives ordinary deaths before stock scoring. The game
// may credit an earlier last-stand attacker when the victim finally dies.
record_kill( victim, inflictor, attacker, cause, weapon, offset )
{
	if ( isdefined( victim ) && isplayer( victim ) && !victim istestclient() &&
		isdefined( inflictor ) && isdefined( inflictor.bw_camera ) && isdefined( inflictor.bw_focus ) &&
		isdefined( attacker ) && isplayer( attacker ) && attacker != victim &&
		isdefined( level.killcam ) && level.killcam && !level.gameEnded )
	{
		victim thread trackAttack( attacker getentitynumber(), inflictor.bw_camera getentitynumber(),
			inflictor.bw_focus getentitynumber(), inflictor.bw_camera.birthtime, gettime() );
	}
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

	attacker = maps\mp\bots\_bot_utility::BotKillOwner( attacker );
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
	target = undefined;
	if ( isdefined( inflictor ) && isdefined( inflictor.bw_camera ) && isdefined( inflictor.bw_focus ) )
	{
		index = inflictor.bw_camera getentitynumber();
		birth = inflictor.bw_camera.birthtime;
		target = inflictor.bw_focus getentitynumber();
	}
	remember( victim, attacker, weapon, index, birth, offset, at );
	level.bw_last_shot.track = target;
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
	if ( !shot.posthumous && isdefined( attacker.bw_remote ) )
		shot.feed = attacker.bw_remote.feed;
	shot.side = "player_" + shot.shooter;
	if ( level.teambased )
		shot.side = attacker.team;
	level.bw_winning_shots[shot.side] = shot;
	level.bw_last_shot = shot;
	replayLog( "record", "attacker=" + shot.shooter + ",victim=" + shot.lookAt + ",weapon=" + weapon +
		",entity=" + index + ",shot_ms=" + at + ",side=" + shot.side );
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
		if ( !isdefined( shot.track ) )
		{
			shot.index = index;
			shot.birth = birth;
		}
		shot.offset = offset;
	}
	replayLog( "native", "attacker=" + shooter );
}

// The score notification carries a team name or the FFA winner entity.
// Keep the side *at the time of the kill*. A late trade or side switch
// must never turn a losing player's kill into a winning replay.
winningShot( result )
{
	if ( !isdefined( result ) )
		return level.bw_last_shot;

	if ( isstring( result ) )
	{
		if ( level.teambased && ( result == "axis" || result == "allies" ) )
			return level.bw_winning_shots[result];

		// A draw or an intermediate side switch has no winning side.
		return level.bw_last_shot;
	}

	if ( !isplayer( result ) )
		return undefined;

	shot = level.bw_winning_shots["player_" + result getentitynumber()];
	if ( !isdefined( shot ) || !isdefined( shot.attacker ) || shot.attacker != result )
		return undefined;
	return shot;
}

// Wait for the game's own score and award phase. Starting during that
// phase lets later server notifications draw on top of the playback.
// An impact filmed through a linked camera has a finite view. Reserve
// three snapshots before the operator returns to the ground. An immediate
// release (e.g. the RC-XD) records the blast from the operator instead.
feedTail( shot, tail )
{
	if ( !isdefined( shot.feed ) || !isdefined( shot.feed.stopped ) )
		return tail;
	visible = shot.feed.stopped - shot.at - 150;
	if ( visible >= 400 && visible < tail )
		return int( visible / 50 ) * 50;
	return tail;
}

roundReplay()
{
	level waittill( "game_ended", result );
	duration = durationMs();
	switchDelay = 2;
	special = isdefined( result ) && isstring( result ) && ( result == "halftime" || result == "overtime" );

	// The two switch paths restart as soon as roundEndWait returns.
	// Keep their normal result display, then reserve space for one replay.
	if ( special && isdefined( level.bw_last_shot ) )
	{
		switchDelay = level.roundEndDelay;
		if ( switchDelay < 2 )
			switchDelay = 2;
		level.roundEndDelay = switchDelay + duration / 1000.0 + 0.5;
		setdvar( "scr_gameended", 2 );
	}

	wait 0.1;
	level.bw_replay_open = false;
	shot = winningShot( result );
	if ( !isdefined( shot ) )
	{
		if ( isdefined( level.bw_last_shot ) )
			replayLog( "skipped", "no_winner_kill" );
		else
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
	if ( special )
	{
		wait switchDelay;
		level notify( "game_cleanup" );
	}
	else
	{
		level waittill( "round_end_finished" );
		// Let _gamelogic issue game_cleanup and block the intermission first.
		wait 0.05;
	}

	tail = int( duration / 4 );
	if ( tail > 1450 )
		tail = 1450;
	tail = feedTail( shot, tail );
	// Do not open on a stationary owner before the dog was dispatched.
	if ( isdefined( shot.track ) && shot.at - shot.birth >= 450 )
		duration = min( duration, max( 2000, shot.at - shot.birth - 100 + tail ) );
	while ( gettime() - shot.at < tail + 150 )
		wait 0.05;

	if ( isdefined( shot.attacker ) && ( !shot.posthumous || isdefined( shot.victim ) ) )
		play( shot, duration, tail, special );
	else
		replayLog( "skipped", "shooter_left" );
	level.showingFinalKillcam = false;
}

// These are leftovers from the *ordinary* death camera or an award splash.
// Let IW4 render its own localized round heading and the shooter's card.
clearPreviousHud()
{
	if ( isdefined( self.lowerMessage ) )
		self.lowerMessage.alpha = 0;
	if ( isdefined( self.lowerTimer ) )
		self.lowerTimer.alpha = 0;
	if ( isdefined( self.kc_skiptext ) )
		self.kc_skiptext.alpha = 0;
	if ( isdefined( self.kc_othertext ) )
		self.kc_othertext.alpha = 0;
	if ( isdefined( self.kc_icon ) )
		self.kc_icon.alpha = 0;
	if ( isdefined( self.notifyTitle ) )
		self.notifyTitle.alpha = 0;
	if ( isdefined( self.notifyText ) )
		self.notifyText.alpha = 0;
	if ( isdefined( self.notifyText2 ) )
		self.notifyText2.alpha = 0;
	if ( isdefined( self.notifyIcon ) )
		self.notifyIcon.alpha = 0;
	if ( isdefined( self.notifyOverlay ) )
		self.notifyOverlay.alpha = 0;
	if ( isdefined( self.hintMessage ) )
		self.hintMessage.alpha = 0;
}

prepareViewer( shot, offset, duration )
{
	self notify( "reset_outcome" );
	if ( isdefined( self.menuopen ) && self.menuopen )
		self maps\mp\bots\_menu::ExitMenu();
	self closepopupmenu();
	self closeingamemenu();
	self maps\mp\gametypes\_killcam::initKCElements();
	if ( isdefined( self.kc_timer ) )
		self.kc_timer.alpha = 0;
	self clearPreviousHud();
	// The stock menu closes itself after setting a client-local timestamp.
	// Reset that state using the matching menu, then set the real attacker.
	self openmenu( "killedby_card_hide" );
	self setclientdvars( "ui_opensummary", 0, "cg_drawSpectatorMessages", 0, "bw_final_view", 1 );
	self visionsetnakedforplayer( getdvar( "mapname" ), 0 );
	self setdepthoffield( 0, 0, 512, 512, 4, 0 );

	// Use IW4's actual snapshot playback without the ordinary death menu,
	// Copycat prompt, button handlers or separate per-client waits.
	self.bw_replay = true;
	self thread clearLateOutcome();
	self notify( "begin_killcam", gettime() );
	self.sessionstate = "spectator";
	self.forcespectatorclient = shot.view;
	self.killcamentity = -1;
	if ( isdefined( shot.track ) )
		self.killcamentitylookat = shot.track;
	else if ( isdefined( shot.victim ) && !shot.posthumous )
		self.killcamentitylookat = shot.lookAt;
	else
		self.killcamentitylookat = -1;
	self.archivetime = offset / 1000.0;
	self.killcamlength = duration / 1000.0;
	self.psoffsettime = shot.offset;
	self.killcam = true;
	self setcarddisplayslot( shot.attacker, 7 );
	// A team picker left open at the buzzer can bring up the modal score header.
	self closemenu( "scoreboard" );
	self openmenu( "killedby_card_display" );
	self allowspectateteam( "allies", true );
	self allowspectateteam( "axis", true );
	self allowspectateteam( "freelook", true );
	self allowspectateteam( "none", true );
	if ( shot.index >= 0 && ( !shot.posthumous || isdefined( shot.track ) ) )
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
		{
			self notify( "reset_outcome" );
			self clearPreviousHud();
		}
		wait 0.05;
	}
}

finishViewer( special )
{
	self.bw_replay = undefined;
	self setclientdvar( "bw_final_view", 0 );
	if ( isdefined( self.kc_timer ) )
		self.kc_timer.alpha = 0;
	self.killcam = undefined;
	self maps\mp\_utility::ClearKillcamState();
	self.killcamentitylookat = -1;
	self notify( "killcam_ended" );
	self openmenu( "killedby_card_hide" );
	if ( !special )
		self setclientdvar( "ui_opensummary", 1 );
	self thread maps\mp\gametypes\_playerlogic::spawnEndOfGame();
}

// IW4's own effect eases to 30% at impact and returns to real time.
// All viewers share one clock. End it early if a participant leaves.
stockImpact( seconds )
{
	level endon( "bw_stop_final_fx" );
	maps\mp\gametypes\_killcam::doFinalKillCamFX( seconds );
}

// The snapshot buffer can contract again while a full lobby is watching.
// Keep all viewers on the same recorded frame and retime the single shared
// effect. Never restart the camera, its duration, the card or the outcome.
syncClock( available, remaining )
{
	foreach ( viewer in level.players )
	{
		if ( !isdefined( viewer.bw_replay ) )
			continue;
		if ( int( viewer.archivetime * 1000 + 0.5 ) > available )
			viewer.archivetime = available / 1000.0;
		if ( isdefined( viewer.kc_timer ) && remaining > 0 )
		{
			viewer.kc_timer setTenthsTimer( remaining / 1000.0 );
			viewer.kc_timer.alpha = 1;
		}
	}
}

// A trim inside the native one-second ramp must continue from its current
// scale. Replaying the whole effect there would jump back to full speed.
resumeImpact( seconds, speed )
{
	level endon( "bw_stop_final_fx" );
	level.doingFinalKillcamFx = true;
	setslowmotion( speed, 0.3, seconds );
	wait seconds;
	setslowmotion( 0.3, 1.0, 1.0 );
	level.doingFinalKillcamFx = undefined;
}

play( shot, duration, tail, special )
{
	start = gettime();
	age = start - shot.at;
	offset = age + duration - tail;
	level notify( "cancel_notify" );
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
		if ( !isdefined( shot.feed ) && available - age >= 800 && available >= duration + 100 )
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
	impactMs = available - age - ( gettime() - start );
	syncClock( available, impactMs );
	foreach ( player in level.players )
	{
		if ( !isdefined( player.bw_replay ) )
			continue;
		player.killcamlength = length / 1000.0;
		player notify( "showing_final_killcam" );
	}

	useFx = impactMs >= 150 && impactMs < length && !isdefined( level.doingFinalKillcamFx );
	if ( useFx )
		level thread stockImpact( impactMs / 1000.0 );
	feed = -1;
	if ( isdefined( shot.feed ) && isdefined( shot.feed.stopped ) )
		feed = shot.feed.stopped - shot.at;
	replayLog( "presentation", "result=" + getdvarint( "scr_gameended" ) + ",card_slot=7,impact_ms=" + impactMs + ",native_fx=" + useFx + ",feed_ms=" + feed );

	ramp = 1000;
	if ( impactMs < ramp )
		ramp = impactMs;
	speed = 1.0;
	while ( gettime() < start + length && isdefined( shot.attacker ) && ( !shot.posthumous || isdefined( shot.victim ) ) )
	{
		wait 0.05;
		until = shot.at + available - gettime();
		if ( until <= 50 )
			continue;
		observed = available;
		foreach ( viewer in level.players )
		{
			if ( !isdefined( viewer.bw_replay ) )
				continue;
			history = int( viewer.archivetime * 1000 + 0.5 );
			if ( history > 0 && history < observed )
				observed = history;
		}
		if ( observed >= available - 25 )
			continue;

		available = observed;
		left = shot.at + available - gettime();
		if ( left < 50 )
			left = 50;
		syncClock( available, left );
		if ( useFx )
		{
			level notify( "bw_stop_final_fx" );
			level.doingFinalKillcamFx = undefined;
			if ( until >= ramp )
				level thread stockImpact( left / 1000.0 );
			else
			{
				speed = 0.3 + ( speed - 0.3 ) * until / ramp;
				level thread resumeImpact( left / 1000.0, speed );
			}
			if ( left < ramp )
				ramp = left;
		}
		replayLog( "retimed", "archive_ms=" + available + ",impact_ms=" + left + ",previous_ms=" + until );
	}

	if ( useFx )
	{
		level notify( "bw_stop_final_fx" );
		level.doingFinalKillcamFx = undefined;
		setslowmotion( 1.0, 1.0, 0.05 );
	}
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
