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
	level thread ended();
	level thread connected();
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
		player thread events();
		player thread hold();
		if ( level.gametype == "sd" || level.gametype == "sab" || level.gametype == "dd" )
		{
			player thread bombAction( "bomb_planted" );
			player thread bombAction( "bomb_defused" );
		}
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
	}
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
	emit( event, line );
}
