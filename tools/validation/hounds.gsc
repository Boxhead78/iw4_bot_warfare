init()
{
	if ( !getdvarint( "sv_lanonly" ) || !getdvarint( "bw_survey_hounds" ) )
		return;
	level thread sample();
}

writeQA( body )
{
	filewrite( "scriptdata/bw_hound_test.log", "QA " + gettime() + " " + body + "\n", "append" );
}

sample()
{
	wait 2.5;
	pos = undefined;
	name = getdvar( "mapname" );
	if ( getdvarint( "bw_survey_pools" ) )
	{
		writeQA( "pools " + name );
		exec( "listassetpool" );
	}
	clear = 0;
	for ( i = 0; i < level.waypoints.size && i < 50; i++ )
	{
		pos = level.waypoints[i].origin + (0,0,45);
		test = bullettrace( pos + (0,-48,19), pos + (0,48,19), true, undefined );
		clear = test["fraction"];
		if ( clear == 1 )
			break;
	}
	writeQA( "free " + name + " " + i + " " + clear + " " + level.bw_nativeDogs + " " + level.waypoints.size );
	if ( !level.bw_nativeDogs || !isdefined( pos ) || clear != 1 )
		return;
	hit = spawn( "script_model", pos );
	hit setmodel( "bw_hound" );
	hit.health = 100000;
	hit setcandamage( true );
	hit hide();
	unit = spawn( "script_model", pos );
	unit setmodel( level.bw_dogModel );
	unit linkto( hit, "tag_origin", (14,0,0), (0,0,0) );
	unit scriptmodelplayanim( level.bw_dogMotion + "run" );
	wait 0.1;
	writeQA( "map " + getdvar( "mapname" ) + " head " + ( unit gettagorigin( "j_head" ) - hit.origin ) );
	test = bullettrace( pos + (0,-48,19), pos + (0,48,19), true, undefined );
	writeQA( "target " + getdvar( "mapname" ) + " " + ( isdefined( test["entity"] ) && test["entity"] == hit ) );
	unit delete();
	hit delete();
	if ( getdvar( "bw_end_map" ) != "" && name != getdvar( "bw_end_map" ) )
	{
		wait 2.45;
		exitlevel( false );
	}
}
