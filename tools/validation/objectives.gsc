// Read live stock objects. A bot choosing an objective is not proof of a capture.
init()
{
	level thread observe();
}

writeChange( key, value )
{
	if ( isdefined( level.bw_last[ key ] ) && level.bw_last[ key ] == value )
		return;

	level.bw_last[ key ] = value;
	scripts\mp\bw_observer::emit( "state", key + "|" + value );
}

flagState( key, flag )
{
	if ( !isdefined( flag ) || !isdefined( flag.trigger ) )
		return;

	status = "home";
	if ( isdefined( flag.carrier ) )
		status = "carried|" + flag.carrier getentitynumber();
	else if ( !( flag maps\mp\gametypes\_gameobjects::ishome() ) )
		status = "dropped";

	writeChange( key, status );
}

siteState( key, site )
{
	if ( !isdefined( site ) || !isdefined( site.trigger ) )
		return;

	if ( !isdefined( site.bw_registered ) )
	{
		site.bw_registered = true;
		scripts\mp\bw_observer::emit( "site", key + "|" + site.trigger.origin );
	}

	if ( isdefined( site.ownerteam ) )
		writeChange( key, site.ownerteam );

	if ( isdefined( site.interactteam ) )
		writeChange( key + "_use", site.interactteam );

	if ( isdefined( site.bombexploded ) && site.bombexploded )
		writeChange( key + "_destroyed", "yes" );
}

boolState( key, state )
{
	if ( !isdefined( state ) )
		return;
	if ( state )
		writeChange( key, "yes" );
	else
		writeChange( key, "no" );
}

observe()
{
	level endon( "game_ended" );
	level.bw_last = [];
	mode = getdvar( "g_gametype" );
	wait 0.6;
	if ( isdefined( game[ "attackers" ] ) )
		writeChange( "attackers", game[ "attackers" ] );
	boolState( "switched", game[ "switchedsides" ] );

	for ( ;; )
	{
		switch ( mode )
		{
			case "ctf":
			case "oneflag":
				if ( isdefined( level.teamflags ) && isdefined( level.capzones ) )
				{
					flagState( "flag_allies", level.teamflags[ "allies" ] );
					flagState( "flag_axis", level.teamflags[ "axis" ] );
					siteState( "base_allies", level.capzones[ "allies" ] );
					siteState( "base_axis", level.capzones[ "axis" ] );
				}
				break;
			case "dom":
				if ( isdefined( level.domflags ) )
				{
					foreach ( flag in level.domflags )
						siteState( "dom" + flag.label, flag );
				}
				break;
			case "sd":
			case "sab":
			case "dd":
				if ( isdefined( level.bombzones ) )
				{
					foreach ( key in getarraykeys( level.bombzones ) )
						siteState( "site_" + key, level.bombzones[ key ] );
				}

				flagState( "bomb", level.sdbomb );
				flagState( "bomb", level.sabbomb );
				boolState( "planted", level.bombplanted );
				boolState( "planted_a", level.bombaplanted );
				boolState( "planted_b", level.bombbplanted );
				boolState( "defused", level.bombdefused );
				break;
			case "koth":
				if ( isdefined( level.radio ) )
				{
					writeChange( "radio_origin", "" + level.radio.origin );
					siteState( "radio", level.radio.gameobject );
				}
				else
					writeChange( "radio", "absent" );

				break;
			case "arena":
				siteState( "arena", level.arenaflag );
				break;
			case "gtnw":
				siteState( "zone", level.nukesite );
				if ( isdefined( level.nukesite ) && isdefined( level.nukesite.touchlist ) &&
					isdefined( level.nukesite.touchlist[ "allies" ] ) && isdefined( level.nukesite.touchlist[ "axis" ] ) )
				{
					counts = level.nukesite.touchlist[ "allies" ].size + "|" + level.nukesite.touchlist[ "axis" ].size;
					writeChange( "zone_counts", counts );
					writeChange( "zone_indicator", getdvar( "ui_danger_team" ) );
				}
				break;
			default:
				return;
		}

		wait 0.25;
	}
}
