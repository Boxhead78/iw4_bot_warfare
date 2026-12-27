init()
{
	level.bot_builtins[ "printconsole" ] = ::do_printconsole;
	level.bot_builtins[ "filewrite" ] = ::do_filewrite;
	level.bot_builtins[ "fileread" ] = ::do_fileread;
	level.bot_builtins[ "waypointlines" ] = ::do_waypointlines;
	level.bot_builtins[ "fileexists" ] = ::do_fileexists;
	level.bot_builtins[ "botaction" ] = ::do_botaction;
	level.bot_builtins[ "botstop" ] = ::do_botstop;
	level.bot_builtins[ "botmovement" ] = ::do_botmovement;
	level.bot_builtins[ "botmeleeparams" ] = ::do_botmeleeparams;
	level.bot_builtins[ "botremoteangles" ] = ::do_botremoteangles;
	level.bot_builtins[ "botangles" ] = ::do_botangles;
}

do_printconsole( s )
{
	printconsole( s + "\n" );
}

do_filewrite( file, contents, mode )
{
	file = "scriptdata/" + file;
	filewrite( file, contents, mode );
}

do_fileread( file )
{
	file = "scriptdata/" + file;
	return fileread( file );
}

// Read the count and complete records without interning the entire CSV.
// IW4x has a single stream handle. Do not yield or return before closefile.
// ReadStream uses a 1024-byte native buffer. Reject split records.
do_waypointlines( file )
{
	result = spawnstruct();
	result.lines = [];
	if ( openfile( "scriptdata/" + file, "read" ) != 1 )
		return result;

	count = 0;
	for ( row = 0; row < 8192 && result.lines.size <= count; row++ )
	{
		line = readstream();
		if ( !isdefined( line ) || !line.size || line.size >= 1023 )
			break;

		fields = strtok( line, "\r\n" );
		if ( !fields.size )
			continue;
		if ( fields.size != 1 )
			break;
		if ( !result.lines.size )
		{
			count = int( fields[0] );
			if ( count < 1 || count > 4096 )
				break;
		}
		result.lines[result.lines.size] = fields[0];
	}
	status = closefile();
	if ( status != 0 || !count || result.lines.size != count + 1 )
		result.lines = [];
	return result;
}

do_fileexists( file )
{
	file = "scriptdata/" + file;
	return fileexists( file );
}

do_botaction( action )
{
	self botaction( action );
}

do_botstop()
{
	self botstop();
}

do_botmovement( forward, right )
{
	self botmovement( forward, right );
}

do_botmeleeparams( yaw, dist )
{
	self botmeleeparams( yaw, dist );
}

do_botremoteangles( pitch, yaw )
{
	self botremoteangles( pitch, yaw );
}

do_botangles( angles )
{
	self botangles( angles[ 0 ], angles[ 1 ], angles[ 2 ] );
}
