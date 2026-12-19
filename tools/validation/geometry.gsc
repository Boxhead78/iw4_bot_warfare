// Static map survey. Run only on an empty, isolated dedicated test server.
// Check both the projectile collision and the player hull. The two often differ.
init()
{
	if ( getdvar( "bw_survey" ) != "" && getdvarint( "sv_lanonly" ) && getdvar( "sv_hostname" ) == "Private test" )
		level thread survey();
}

survey()
{
	wait 1;
	filewrite( "scriptdata/geometry.log", getdvar( "mapname" ) + " " + getdvar( "bw_survey" ) + "\n", "write" );
	level.bw_lines = "";
	level.bw_checks = 0;
	switch ( getdvar( "bw_survey" ) )
	{
		case "floor":
			scanGround();
			break;
		default:
			scanInputs();
			break;
	}

	filewrite( "scriptdata/geometry.log", level.bw_lines + "done\n", "append" );
}

storeLine( line )
{
	level.bw_lines += line + "\n";
	if ( level.bw_lines.size > 680 )
	{
		filewrite( "scriptdata/geometry.log", level.bw_lines, "append" );
		level.bw_lines = "";
	}
}

scanGround()
{
	minX = getdvarint( "bw_minx" );
	minY = getdvarint( "bw_miny" );
	minZ = getdvarint( "bw_minz" );
	maxX = getdvarint( "bw_maxx" );
	maxY = getdvarint( "bw_maxy" );
	maxZ = getdvarint( "bw_maxz" );
	res = getdvarint( "bw_step" );
	if ( res < 24 )
		return;

	for ( x = minX; x <= maxX; x += res )
	{
		for ( y = minY; y <= maxY; y += res )
		{
			last = minZ - 100;
			for ( z = minZ + 88; z <= maxZ + 90; z += 88 )
			{
				start = ( x, y, z );
				hit = bullettrace( start, start - ( 0, 0, 94 ), false, undefined );
				if ( hit[ "fraction" ] == 1 || hit[ "normal" ][ 2 ] < 0.62 )
					continue;

				pos = hit[ "position" ];
				if ( pos[ 2 ] < last + 28 )
					continue;

				last = pos[ 2 ];
				up = bullettrace( pos + ( 0, 0, 2 ), pos + ( 0, 0, 78 ), false, undefined );
				if ( up[ "fraction" ] < 0.3 )
					continue;

				foot = playerphysicstrace( pos + ( 0, 0, 18 ), pos - ( 0, 0, 30 ), false, undefined );
				storeLine( x + " " + y + " " + int( pos[ 2 ] * 10 ) + " " + int( foot[ 2 ] * 10 ) + " " + int( up[ "fraction" ] * 76 ) + " " + int( hit[ "normal" ][ 2 ] * 100 ) );
			}

			level.bw_checks++;
			if ( !( level.bw_checks % 80 ) )
				wait 0.05;
		}
	}
}

scanInputs()
{
	mode = getdvar( "bw_survey" );
	if ( mode == "hazard" || mode == "radio" )
		prepareHazards();
	for ( j = 0; j < getdvarint( "bw_chunks" ); j++ )
	{
		body = fileread( "scriptdata/probe" + j + ".txt" );
		rows = strtok( body, ";" );
		foreach ( row in rows )
		{
			values = strtok( row, " " );
			p = ( int( values[ 1 ] ), int( values[ 2 ] ), int( values[ 3 ] ) );
			if ( mode == "view" )
				checkView( values[ 0 ], p );
			else if ( mode == "steps" )
			{
				q = ( int( values[ 4 ] ), int( values[ 5 ] ), int( values[ 6 ] ) );
				checkSteps( values[ 0 ], p, q );
			}
			else if ( mode == "hazard" || mode == "radio" )
				checkHazard( values[ 0 ], p );
			else if ( mode == "aim" )
			{
				q = ( int( values[ 4 ] ), int( values[ 5 ] ), int( values[ 6 ] ) );
				checkAim( values[ 0 ], p, q, int( values[ 7 ] ) );
			}
			else if ( mode == "sight" )
			{
				q = ( int( values[ 4 ] ), int( values[ 5 ] ), int( values[ 6 ] ) );
				torso = bullettracepassed( p + ( 0, 0, 48 ), q + ( 0, 0, 48 ), false, undefined );
				head = bullettracepassed( p + ( 0, 0, 60 ), q + ( 0, 0, 60 ), false, undefined );
				storeLine( values[ 0 ] + " " + torso + " " + head );
			}
			else if ( mode == "placement" )
			{
				if ( values.size == 4 )
					checkPlacement( values[ 0 ], p );
				else
				{
					q = ( int( values[ 4 ] ), int( values[ 5 ] ), int( values[ 6 ] ) );
					clear = bullettracepassed( p + ( 0, 0, 52 ), q + ( 0, 0, 52 ), false, undefined );
					storeLine( values[ 0 ] + " " + clear );
				}
			}
			else
			{
				q = ( int( values[ 4 ] ), int( values[ 5 ] ), int( values[ 6 ] ) );
				checkEdge( values[ 0 ], p, q );
			}

			level.bw_checks++;
			if ( !( level.bw_checks % 44 ) )
				wait 0.05;
		}
	}
	if ( mode == "hazard" || mode == "radio" )
		level.bw_probe delete();
}

// Harm volumes are independent of floor collision. Test the actual brushes
// without moving a player or changing any of the map's lethal triggers.
prepareHazards()
{
	level.bw_probe = spawn( "script_model", ( 0, 0, 0 ) );
	if ( getdvar( "bw_survey" ) == "radio" )
	{
		level.bw_hazards = getentarray( "radiotrigger", "targetname" );
		return;
	}
	level.bw_hazards = getentarray( "trigger_hurt", "classname" );
	foreach ( trigger in getentarray( "trigger_multiple", "classname" ) )
	{
		if ( isdefined( trigger.targetname ) && issubstr( trigger.targetname, "minefield" ) )
			level.bw_hazards[ level.bw_hazards.size ] = trigger;
	}
}

checkHazard( id, p )
{
	level.bw_probe.origin = p;
	hit = 0;
	foreach ( trigger in level.bw_hazards )
	{
		if ( !isdefined( trigger ) || !( level.bw_probe istouching( trigger ) ) )
			continue;
		hit = trigger getentitynumber() + 1;
		break;
	}
	storeLine( id + " " + level.bw_hazards.size + " " + hit );
}

// Measure an actual impact surface along the proposed bearing. The stock
// Javelin checks the vertical ray from the impact offset along its normal.
checkAim( id, p, q, height )
{
	eye = p + ( 0, 0, height );
	hit = bullettrace( eye, q, false, undefined );
	target = hit[ "position" ];
	clear = 0;
	if ( hit[ "fraction" ] < 1 )
	{
		raised = target + hit[ "normal" ] * 10;
		clear = bullettracepassed( raised, raised + ( 0, 0, 2000 ), false, undefined );
	}

	sky = bullettracepassed( p + ( 0, 0, 6 ), p + ( 0, 0, 2048 ), false, undefined );
	data = id + " " + int( distance( eye, target ) ) + " " + int( hit[ "fraction" ] * 1000 );
	data += " " + sky + " " + clear + " " + int( target[ 0 ] * 10 ) + " " + int( target[ 1 ] * 10 ) + " " + int( target[ 2 ] * 10 );
	storeLine( data );
}

// Measure starts and neutral sites in the actual game world. A bullet ray
// alone would miss player-only collision, low rails, steps and drop-offs.
checkPlacement( id, p )
{
	foot = playerphysicstrace( p + ( 0, 0, 33 ), p - ( 0, 0, 138 ), false, undefined );
	eye = foot + ( 0, 0, 56 );
	headroom = bullettracepassed( foot + ( 0, 0, 3 ), eye + ( 0, 0, 12 ), false, undefined );
	exits = 0;
	cover = 0;
	lanes = 0;
	exitMask = 0;
	mask = 1;
	for ( i = 0; i < 12; i++ )
	{
		dir = anglestoforward( ( 0, 30 * i, 0 ) );
		from = foot + ( 0, 0, 17 );
		to = from + dir * 78;
		hull = playerphysicstrace( from, to, false, undefined );
		if ( distancesquared( to, hull ) < 14 * 14 )
		{
			ground = playerphysicstrace( hull + ( 0, 0, 12 ), hull - ( 0, 0, 90 ), false, undefined );
			if ( abs( ground[ 2 ] - foot[ 2 ] ) < 33 )
			{
				exits++;
				exitMask += mask;
			}
		}

		if ( !bullettracepassed( eye, eye + dir * 175, false, undefined ) )
			cover++;
		else if ( bullettracepassed( eye, eye + dir * 1000, false, undefined ) )
			lanes++;
		mask *= 2;
	}

	storeLine( id + " " + int( 10 * foot[ 2 ] ) + " " + headroom + " " + exits + " " + cover + " " + lanes + " " + exitMask );
}

// A sweep above the endpoints may pass over a tall lip, or cut through a steep
// slope a player would slide down. Record the floor under a full player hull and
// the surface normal separately. Keep the samples compact for the script logger.
checkSteps( id, p, q )
{
	steps = 1 + int( distance( p, q ) / 12 );
	if ( steps > 38 )
		steps = 38;
	line = id + " " + steps;
	for ( i = 0; i <= steps; i++ )
	{
		probe = p + ( q - p ) * ( i * 1.0 / steps );
		top = probe + ( 0, 0, 36 );
		bottom = probe - ( 0, 0, 106 );
		hull = playerphysicstrace( top, bottom, false, undefined );
		hit = bullettrace( top, bottom, false, undefined );
		line += " " + int( hull[ 2 ] - probe[ 2 ] ) + " " + int( hit[ "position" ][ 2 ] - probe[ 2 ] ) + " " + int( hit[ "normal" ][ 2 ] * 100 );
	}
	storeLine( line );
}

checkEdge( id, p, q )
{
	delta = ( 0, 0, 14 );
	goal = playerphysicstrace( p + delta, q + delta, false, undefined );
	goalBack = playerphysicstrace( q + delta, p + delta, false, undefined );
	low = bullettrace( p + ( 0, 0, 20 ), q + ( 0, 0, 20 ), false, undefined );
	mid = bullettrace( p + ( 0, 0, 38 ), q + ( 0, 0, 38 ), false, undefined );
	high = bullettrace( p + ( 0, 0, 58 ), q + ( 0, 0, 58 ), false, undefined );
	highLeft = bullettrace( p + ( 0, 0, 58 ), q + ( 0, 0, 105 ), false, undefined );
	samples = int( distance( p, q ) / 40 ) + 1;
	drop = 0;
	rise = 0;
	for ( i = 1; i < samples; i++ )
	{
		point = p + ( q - p ) * ( i * 1.0 / samples );
		z = playerphysicstrace( point + ( 0, 0, 32 ), point - ( 0, 0, 128 ), false, undefined );
		if ( point[ 2 ] - z[ 2 ] > drop )
			drop = point[ 2 ] - z[ 2 ];
		if ( z[ 2 ] - point[ 2 ] > rise )
			rise = z[ 2 ] - point[ 2 ];
	}

	line = id + " " + int( distance( goal, q + delta ) ) + " " + int( distance( goalBack, p + delta ) );
	line += " " + int( low[ "fraction" ] * 100 ) + " " + int( mid[ "fraction" ] * 100 ) + " " + int( high[ "fraction" ] * 100 ) + " " + int( highLeft[ "fraction" ] * 100 );
	storeLine( line + " " + int( drop ) + " " + int( rise ) );
}

checkView( id, p )
{
	eye = p + ( 0, 0, 44 );
	roof = bullettrace( eye, eye + ( 0, 0, 1500 ), false, undefined );
	line = id + " " + int( roof[ "fraction" ] * 1500 );
	for ( k = 0; k < 16; k++ )
	{
		dir = anglestoforward( ( 0, k * 22.5, 0 ) );
		low = bullettrace( eye - ( 0, 0, 23 ), eye - ( 0, 0, 23 ) + dir * 164, false, undefined );
		mid = bullettrace( eye, eye + dir * 2200, false, undefined );
		high = bullettrace( eye + ( 0, 0, 18 ), eye + ( 0, 0, 18 ) + dir * 2200, false, undefined );
		line += " " + int( low[ "fraction" ] * 164 ) + " " + int( mid[ "fraction" ] * 2200 ) + " " + int( high[ "fraction" ] * 2200 );
	}

	storeLine( line );
}
