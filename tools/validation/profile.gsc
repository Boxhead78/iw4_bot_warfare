// Aggregate wall time per call without writing to disk in the measured interval.
// IW4x GetSystemMilliseconds returns the millisecond part of system time.
init()
{
	level.bw_calls = [];
	level.bw_ms = [];
	level.bw_maxms = [];
	level.bw_slow = [];
	for ( i = 0; i < 2; i++ )
	{
		level.bw_calls[ i ] = 0;
		level.bw_ms[ i ] = 0;
		level.bw_maxms[ i ] = 0;
		level.bw_slow[ i ] = 0;
	}

	level thread report();
}

count( category, begin )
{
	elapsed = ( getsystemmilliseconds() + 1000 - begin ) % 1000;
	level.bw_calls[ category ]++;
	level.bw_ms[ category ] += elapsed;
	if ( elapsed > level.bw_maxms[ category ] )
		level.bw_maxms[ category ] = elapsed;
	if ( elapsed >= 10 )
		level.bw_slow[ category ]++;
}

report()
{
	level waittill( "game_ended" );
	for ( i = 0; i < 2; i++ )
	{
		scripts\mp\bw_observer::emit( "profile", i + "|" + level.bw_calls[ i ] + "|" + level.bw_ms[ i ] + "|" + level.bw_maxms[ i ] + "|" + level.bw_slow[ i ] );
	}
}
