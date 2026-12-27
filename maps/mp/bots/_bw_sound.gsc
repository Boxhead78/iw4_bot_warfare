// Field cues are part of the private character build. Avoid looking up
// unmounted names in a public release or on an unreviewed map.
setup()
{
	map = getdvar( "mapname" );
	level.bw_localAudio = tablelookup( "mp/bw_hounds.csv", 0, map, 1 ) == "bw_patrol" &&
		tablelookup( "mp/bw_hounds.csv", 0, map, 3 ) == "bw_sound";
}

motor( name )
{
	if ( isdefined( self.bw_loop ) )
	{
		if ( self.bw_loop == name )
			return;
		self stoploopsound( self.bw_loop );
	}
	self.bw_loop = name;
	self playloopsound( name );
}

// Change pitch family when the unit actually moves, including bot pilots.
// A short coast keeps individual movement ticks from restarting the loop.
travel( idle, moving )
{
	self endon( "death" );
	self endon( "bw_removed" );
	level endon( "game_ended" );
	start = self.origin;
	coast = 0;
	self motor( idle );
	while ( !isdefined( self.bw_disposed ) )
	{
		wait .2;
		if ( isdefined( self.bw_disposed ) )
			return;
		if ( distancesquared( self.origin, start ) > 36 )
			coast = gettime() + 390;
		start = self.origin;
		if ( coast > gettime() )
			self motor( moving );
		else
			self motor( idle );
	}
}

remote( id )
{
	if ( id == "dragonfire" || id == "recon" )
		self thread travel( "bw_m_dragon", "bw_m_flight" );
	else if ( id == "assaultdrone" )
	{
		self playsound( "bw_f_tank" );
		self thread travel( "bw_m_treads", "bw_m_moving" );
	}
	else if ( id == "remote" )
		self playsound( "bw_f_sentry" );
}

// Death, melee contact and alert calls have distinct recording banks.
// Pick a different take when the same dog repeats a movement.
voice( event, count )
{
	next = randomint( count );
	if ( isdefined( self.bw_lastTake ) && isdefined( self.bw_lastTake[event] ) && self.bw_lastTake[event] == next )
		next = ( next + 1 ) % count;
	if ( !isdefined( self.bw_lastTake ) )
		self.bw_lastTake = [];
	self.bw_lastTake[event] = next;
	name = "bw_pack_" + event + next;
	if ( isdefined( self.bw_rig ) )
		self.bw_rig playsound( name );
	else
		self playsound( name );
}
