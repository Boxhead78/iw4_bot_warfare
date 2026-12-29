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
travel( source, idle, moving )
{
	self endon( "death" );
	self endon( "bw_removed" );
	level endon( "game_ended" );
	start = self.origin;
	coast = 0;
	source motor( idle );
	while ( !isdefined( self.bw_disposed ) )
	{
		wait .2;
		if ( isdefined( self.bw_disposed ) || !isdefined( source ) )
			return;
		if ( distancesquared( self.origin, start ) > 36 )
			coast = gettime() + 390;
		start = self.origin;
		if ( coast > gettime() )
			source motor( moving );
		else
			source motor( idle );
	}
}

// A remote camera suppresses its own vehicle model. IW4 also omits
// loops on that entity for the pilot. Use one moving source for all
// listeners so nearby players do not hear the same motor twice.
remote( s )
{
	rotor = s.id == "dragonfire" || s.id == "recon";
	if ( !rotor && ( s.id != "assaultdrone" || !level.bw_localAudio ) )
	{
		if ( level.bw_localAudio && s.id == "remote" )
			self playsound( "bw_f_sentry" );
		return;
	}

	source = self;
	if ( isdefined( s.internal ) )
	{
		s.engine = spawn( "script_origin", self.origin );
		source = s.engine;
	}
	if ( !level.bw_localAudio )
		source motor( "bw_rotors" );
	else if ( rotor )
		self thread travel( source, "bw_m_dragon", "bw_m_flight" );
	else
	{
		self playsound( "bw_f_tank" );
		self thread travel( source, "bw_m_treads", "bw_m_moving" );
	}
}

shutdown( s )
{
	if ( !isdefined( s.engine ) )
		return;
	if ( isdefined( s.engine.bw_loop ) )
		s.engine stoploopsound( s.engine.bw_loop );
	s.engine delete();
	s.engine = undefined;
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
