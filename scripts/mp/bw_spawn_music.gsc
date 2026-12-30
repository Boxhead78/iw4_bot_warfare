// Hand off to the native faction aliases after the client enters the round.
// During a fast restart the connection and the spawn can share a frame.
init()
{
	replacefunc( maps\mp\gametypes\_music_and_dialog::onPlayerSpawned, ::firstLife );
	// Leave result music to the stock match winner/loser handlers.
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
	// IW4 ignores local sounds for the first half second on a fast
	// restart. Leave one server frame of margin. After class selection
	// this window has usually elapsed, so play on the spawn frame.
	delay = connectedAt + 550 - gettime();
	if ( delay > 0 )
		wait ( delay / 1000.0 );
	if ( self.sessionstate != "playing" || !isalive( self ) || self.team != team )
		return;
	cue = game["music"]["spawn_" + team];
	if ( isdefined( cue ) && cue != "" )
		self playlocalsound( cue );
}
