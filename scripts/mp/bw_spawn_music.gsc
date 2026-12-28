// Hand off to the native faction aliases after the client enters the round.
// A connected player can already be spawning in the same server frame.
init()
{
	replacefunc( maps\mp\gametypes\_music_and_dialog::onPlayerSpawned, ::firstLife );
}

firstLife()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self istestclient() )
		return;

	connectedAt = gettime();
	self waittill( "spawned_player" );
	if ( self.team != "axis" && self.team != "allies" )
		return;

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

startCue( connectedAt, team )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "joined_spectators" );
	level endon( "game_ended" );
	level endon( "round_switch" );
	// Preserve the regular start time when a player chooses a class later.
	delay = connectedAt + 500 - gettime();
	if ( delay > 0 )
		wait ( delay / 1000.0 );
	if ( self.sessionstate != "playing" || !isalive( self ) || self.team != team )
		return;
	cue = game["music"]["spawn_" + team];
	if ( isdefined( cue ) && cue != "" )
		self playlocalsound( cue );
}
