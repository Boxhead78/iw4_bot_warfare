// Hand off to the native faction aliases after the client enters the round.
// During a fast restart the connection and the spawn can share a frame.
init()
{
	replacefunc( maps\mp\gametypes\_music_and_dialog::onPlayerSpawned, ::firstLife );
	level thread roundScore();
}

firstLife()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self istestclient() )
		return;

	connectedAt = gettime();
	while ( !self playableLife() )
		self waittill( "spawned_player" );

	if ( !level.splitscreen || !isdefined( level.playedStartingMusic ) )
	{
		if ( level.splitscreen )
			level.playedStartingMusic = true;
		self thread startCue( connectedAt, self.team );
	}

	if ( isdefined( game["dialog"]["gametype"] ) && ( !level.splitscreen || self == level.players[0] ) )
		self maps\mp\_utility::leaderDialogOnPlayer( "gametype" );

	maps\mp\_utility::gameFlagWait( "prematch_done" );
	if ( self.team == game["attackers"] )
		instruction = "offense_obj";
	else
		instruction = "defense_obj";
	self maps\mp\_utility::leaderDialogOnPlayer( instruction, "introboost" );
}

playableLife()
{
	return isdefined( self.team ) && ( self.team == "axis" || self.team == "allies" )
		&& self.sessionstate == "playing" && isalive( self );
}

startCue( connectedAt, team )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "joined_spectators" );
	level endon( "game_ended" );
	level endon( "round_switch" );
	// The client can discard local sound events through the first half
	// second after a fast restart. Count from connection so class selection
	// and late spawns do not incur an extra wait. Send the alias only once.
	delay = connectedAt + 1200 - gettime();
	if ( delay > 0 )
		wait ( delay / 1000.0 );
	if ( self.sessionstate != "playing" || !isalive( self ) || self.team != team )
		return;
	cue = game["music"]["spawn_" + team];
	if ( isdefined( cue ) && cue != "" )
		self playlocalsound( cue );
}

// The stock result path sends round_win only for an intermediate round.
// game_win, ties, nukes, halftime and the two radio calls remain native.
roundScore()
{
	level endon( "game_win" );
	level waittill( "round_win", winner );
	if ( !isdefined( winner ) || isdefined( level.nukeDetonated ) )
		return;

	if ( level.teamBased )
	{
		if ( winner != "allies" && winner != "axis" )
			return;
	}
	else if ( !isplayer( winner ) )
		return;

	foreach ( player in level.players )
	{
		if ( player istestclient() || isdefined( player.connectedPostGame ) )
			continue;
		if ( level.splitscreen && player != level.players[0] )
			continue;
		team = player.pers["team"];
		if ( !isdefined( team ) || ( team != "allies" && team != "axis" ) )
			continue;

		key = "defeat_";
		if ( ( level.teamBased && team == winner ) || ( !level.teamBased && player == winner ) )
			key = "victory_";
		cue = game["music"][key + team];
		if ( isdefined( cue ) && cue != "" )
			player playlocalsound( cue );
	}
}
