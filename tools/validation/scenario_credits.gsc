// A real capture with eligible packages. Do not synthesize the award.
armCaptureCheck()
{
	picks = scripts\mp\bw_strikes::starterList( "support" );
	foreach ( actor in level.players )
	{
		for ( i = 0; i < 15; i++ )
			actor.pers["bw_set_" + i] = picks;
		actor scripts\mp\bw_strikes::beginKit();
		if ( !isdefined( actor.bw_live ) || actor.bw_live.kind != "support" )
			continue;
		record( "eligible", actor getentitynumber() );
		actor thread captureEntry();
		actor thread nukeStart();
	}
	level thread marker( "hq_captured" );
	level thread marker( "hq_destroyed" );
}

marker( event )
{
	level endon( "game_ended" );
	for ( ;; )
	{
		level waittill( event );
		record( event, 1 );
	}
}

captureEntry()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "bw_point", reason, current, kills );
		record( "credit", self getentitynumber() + "|" + reason + "|" + current + "|" + kills );
	}
}

nukeStart()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self waittill( "used_nuke" );
	record( "nuke_start", self.team + "|" + self getentitynumber() );
}
