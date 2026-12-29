#include common_scripts\utility;
#include maps\mp\_utility;

// Some older community ports have intact objective anchors but no triggers.
// Restore missing entities before the stock game type creates its game objects.
init()
{
	map = getdvar( "mapname" );
	mode = getdvar( "g_gametype" );
	if ( map == "mp_bo2carrier" )
		level thread carrierHorizon();

	if ( map == "mp_crash_tropical" && ( mode == "sd" || mode == "dd" ) )
		removeDuplicateSite();

	if ( mode == "dd" )
	{
		// MW3's third site was for its tie-breaker. IW4 ends the round after
		// two destructions. Keep the intended A and B on each known layout.
		switch ( map )
		{
			case "mp_bloc_sh":
				limitDemolitionSites( ( 1176, -5820, -16 ) );
				break;
			case "mp_estate_tropical":
				limitDemolitionSites( ( -323, 2526, -36 ) );
				break;
			case "mp_aground_ss":
				limitDemolitionSites( ( 346, -84, 177 ) );
				break;
			case "mp_burn_ss":
				limitDemolitionSites( ( -775, -17, -37 ) );
				break;
			case "mp_courtyard_ss":
				limitDemolitionSites( ( -60, -1080, 134 ) );
				break;
			case "mp_crosswalk_ss":
				limitDemolitionSites( ( -1144, -400, 828 ) );
				break;
			case "mp_hillside_ss":
				limitDemolitionSites( ( 583, -758, 2163 ) );
				break;
			case "mp_restrepo_ss":
				limitDemolitionSites( ( -357, 340, 1603 ) );
				break;
			case "mp_six_ss":
				limitDemolitionSites( ( -11, -158, 302 ) );
				break;
		}
	}

	if ( map == "mp_summit" )
		level thread watchCliff();

	placeNeutralGoals( map, mode );

	if ( mode == "gtnw" && !isdefined( getent( "gtnw_zone", "targetname" ) ) )
	{
		center = getent( "sab_bomb", "targetname" );
		if ( isdefined( center ) )
			makeZone( "gtnw_zone", ground( center.origin ), 160 );
	}

	switch ( map )
	{
		case "mp_creek":
		case "mp_bakaara":
		case "mp_summit":
		case "mp_bo2carrier":
		case "mp_bo2paintball":
		case "mp_bo2plaza":
		case "mp_box_hjacked":
		case "mp_bo2yemen":
		case "mp_waw_castle":
		case "mp_toujane_v2":
		case "mp_matmata_new":
		case "mp_backlot_snow":
		case "mp_ad_bo2frost":
		case "mp_shipment_snow":
		case "mp_vac_2_snow":
		case "mp_winter_bakaara":
		case "mp_seatown_snow":
			break;
		default:
			return;
	}

	switch ( mode )
	{
		case "dom":
		case "arena":
			setupDomination();
			break;
		case "koth":
			setupHeadquarters();
			break;
		case "sd":
		case "dd":
			setupDemolition( mode );
			if ( isdefined( level.bw_rebuilt_sites ) )
				level thread restoreHoldUse( mode );
			break;
		case "sab":
			setupSabotage();
			if ( isdefined( level.bw_rebuilt_sites ) )
				level thread restoreHoldUse( mode );
			break;
		case "oneflag":
		case "ctf":
		case "gtnw":
			setupBase( "allies" );
			setupBase( "axis" );
			break;
	}
}

// Blend the outer edge of the ocean into the sky after the map's
// startup art pass. All playable deck positions lie inside the clear
// interval. The distant escorts keep their silhouettes.
carrierHorizon()
{
	level endon( "game_ended" );
	wait 0.2;
	setexpfog( 14400, 1400, 0.618, 0.629, 0.643, 1, 0 );
}

// This Summit revision has no lower kill plane at the cable station.
// Its lowest reachable floor is above -280. Falling through the distant
// scenery used to leave a live player under the world for the whole round.
// Use the normal death callback so lives, dropped items and team rules apply.
watchCliff()
{
	level endon( "game_ended" );
	for ( ;; )
	{
		wait 0.25;
		if ( !isdefined( level.players ) )
			continue;

		foreach ( player in level.players )
		{
			if ( !isdefined( player ) || !isalive( player ) || player.sessionstate != "playing" )
				continue;
			if ( player.origin[ 2 ] >= -730 || player isonground() )
				continue;
			velocity = player getvelocity();
			if ( velocity[ 2 ] < -320 )
				player suicide();
		}
	}
}

// Arena uses Domination B on maps without a dedicated arena flag. That
// fallback can put its only objective directly in one team's starting area.
placeNeutralGoals( map, mode )
{
	switch ( map )
	{
		case "mp_abandon":
			if ( mode == "arena" )
				placeArenaZone( ( 1844, -56, -68 ), ( 1844, -56, -68 ) );
			break;
		case "mp_afghan":
			if ( mode == "arena" )
				placeArenaZone( ( 1935, 1138, 99 ), ( 2735, 75, 134 ) );
			break;
		case "mp_alpha":
			if ( mode == "gtnw" )
				moveNukeZone( ( -236, 1240, -8 ), ( -2299, 1224, 0 ) );
			break;
		case "mp_boneyard":
			if ( mode == "arena" )
				placeArenaZone( ( 712, -105, -140 ), ( -189, -127, -140 ) );
			if ( mode == "gtnw" )
				moveNukeZone( ( 684, 394, -124 ), ( -189, -127, -140 ) );
			break;
		case "mp_bravo":
			if ( mode == "arena" )
				placeArenaZone( ( 10, -151, 1222 ), ( -41, -157, 1221 ) );
			if ( mode == "gtnw" )
				moveNukeZone( ( 10, -151, 1222 ), ( -307, 152, 1212 ) );
			break;
		case "mp_broadcast":
			if ( mode == "arena" )
				placeArenaZone( ( 44, 1329, -32 ), ( 44, 1329, -32 ) );
			break;
		case "mp_carentan":
			if ( mode == "arena" )
				placeArenaZone( ( 288, 1584, 0 ), ( 288, 1584, 0 ) );
			break;
		case "mp_compact":
			if ( mode == "arena" )
				placeArenaZone( ( 1688, 669, 0 ), ( 567, 855, 16 ) );
			break;
		case "mp_complex":
			if ( mode == "arena" )
				placeArenaZone( ( 228, -2954, 648 ), ( 228, -2954, 648 ) );
			break;
		case "mp_dome":
			if ( mode == "arena" )
				placeArenaZone( ( 520, 1061, -313 ), ( 1190, 1418, -255 ) );
			break;
		case "mp_fav_tropical":
			if ( mode == "gtnw" )
				moveNukeZone( ( 64, -32, -6 ), ( -32, 880, 144 ) );
			break;
		case "mp_favela":
			if ( mode == "gtnw" )
				moveNukeZone( ( 64, -32, -6 ), ( -30, 880, 144 ) );
			break;
		case "mp_fuel2":
			if ( mode == "arena" )
				placeArenaZone( ( 772, -172, 2 ), ( 772, -172, 2 ) );
			break;
		case "mp_hardhat":
			if ( mode == "arena" )
				placeArenaZone( ( 1256, -328, 154 ), ( 1256, -328, 154 ) );
			break;
		case "mp_invasion":
			if ( mode == "arena" )
				placeArenaZone( ( -1184, -2302, 264 ), ( -2138, -542, 272 ) );
			break;
		case "mp_nightshift":
			if ( mode == "arena" )
				placeArenaZone( ( -454, -642, -4 ), ( 389, -1887, 0 ) );
			if ( mode == "gtnw" )
				moveNukeZone( ( -591, -306, 136 ), ( -1415, -1928, -8 ) );
			break;
		case "mp_overgrown":
			if ( mode == "arena" )
				placeArenaZone( ( 301, -2428, -324 ), ( 1569, -3916, -126 ) );
			break;
		case "mp_paris":
			if ( mode == "arena" )
				placeArenaZone( ( -142, -32, 3 ), ( 310, 1649, -31 ) );
			if ( mode == "gtnw" )
				moveNukeZone( ( -142, -32, 3 ), ( 963, 2177, -18 ) );
			break;
		case "mp_pipeline":
			if ( mode == "arena" )
				placeArenaZone( ( 229, 1620, -6 ), ( -1522, 1210, 6 ) );
			break;
		case "mp_rust":
			if ( mode == "arena" )
				placeArenaZone( ( 882, 778, 10 ), ( 954, 550, -243 ) );
			break;
		case "mp_storm":
		case "mp_storm_spring":
			if ( mode == "arena" )
				placeArenaZone( ( -20, -52, 1 ), ( -439, -268, 0 ) );
			if ( mode == "gtnw" )
			{
				if ( map == "mp_storm" )
					moveNukeZone( ( -2, -48, -7 ), ( -439, -268, 0 ) );
				else
					moveNukeZone( ( 6, -48, -7 ), ( -439, -268, 0 ) );
			}
			break;
		case "mp_strike":
			if ( mode == "arena" )
				placeArenaZone( ( -244, -118, 8 ), ( -215, 1117, 16 ) );
			if ( mode == "gtnw" )
				moveNukeZone( ( -640, 480, 24 ), ( 392, 704, 16 ) );
			break;
		case "mp_terminal":
			if ( mode == "arena" )
				placeArenaZone( ( 1128, 4923, 192 ), ( 2604, 5888, 192 ) );
			break;
		case "mp_underpass":
			if ( mode == "arena" )
				placeArenaZone( ( 1235, 1078, 384 ), ( 719, 602, 230 ) );
			break;
		case "mp_village":
			if ( mode == "arena" )
				placeArenaZone( ( 799, -708, 238 ), ( -1888, 1104, 278 ) );
			break;
		case "mp_bog_sh":
			if ( mode == "gtnw" )
				moveNukeZone( ( 3944, 1400, -11 ), ( 4214, 1400, -9 ) );
			break;
		case "mp_ad_bo2frost":
			if ( mode == "dom" )
			{
				// Original B guarded one home base. Keep that site as C
				// and place B on the central crossing with its descriptor.
				moveFlag( "_c", ( 126, 843, -39 ), ( -1759, -413, 60 ) );
				moveFlag( "_b", ( -1759, -413, 60 ), ( -240, 0, 62 ) );
			}
			if ( mode == "arena" )
				makeZone( "flag_arena", ( -680, 160, 69 ), 144 );
			if ( mode == "gtnw" )
				makeZone( "gtnw_zone", ( -200, -160, 70 ), 160 );
			if ( mode == "sab" )
				moveBomb( ( 773, 732, 89 ), ( -160, 1120, -6 ) );
			break;
		case "mp_courtyard_ss":
			if ( mode == "arena" )
				makeZone( "flag_arena", ( -40, -640, 130 ), 144 );
			if ( mode == "dom" )
				moveFlag( "_b", ( -54, -1978, 126 ), ( -320, -880, 5 ) );
			break;
		case "mp_aground_ss":
			if ( mode == "arena" )
				makeZone( "flag_arena", ( 200, 40, 184 ), 144 );
			if ( mode == "dom" )
				moveFlag( "_b", ( 1199, 66, 28 ), ( 200, 40, 184 ) );
			break;
		case "mp_hillside_ss":
			if ( mode == "arena" )
				makeZone( "flag_arena", ( 80, 40, 2226 ), 144 );
			if ( mode == "gtnw" )
				makeZone( "gtnw_zone", ( 680, -280, 2214 ), 160 );
			break;
		case "mp_restrepo_ss":
			if ( mode == "arena" )
				makeZone( "flag_arena", ( 120, 200, 1706 ), 144 );
			if ( mode == "dom" )
				moveFlag( "_b", ( -788, 1000, 1673 ), ( -40, 120, 1667 ) );
			break;
	}
}

// Arena can fall back to Domination B, even when that flag is almost in
// one team's spawn. Match the measured layout and leave authored Arena
// triggers and the Domination flags themselves alone.
placeArenaZone( anchor, to )
{
	bomb = getent( "sab_bomb", "targetname" );
	if ( isdefined( bomb ) && distancesquared( bomb.origin, anchor ) <= 16 )
		makeZone( "flag_arena", to, 144 );
}

// Only replace a measured radius. A brush has its own baked collision.
moveNukeZone( from, to )
{
	zone = getent( "gtnw_zone", "targetname" );
	if ( isdefined( zone ) )
	{
		if ( zone.classname != "trigger_radius" || distancesquared( zone.origin, from ) > 4 )
			return;
		zone delete();
	}
	else
	{
		bomb = getent( "sab_bomb", "targetname" );
		if ( !isdefined( bomb ) || distancesquared( bomb.origin, from ) > 16 )
			return;
	}
	makeZone( "gtnw_zone", to, 140 );
}

moveFlag( label, from, to )
{
	foreach ( flag in getentarray( "flag_primary", "targetname" ) )
	{
		if ( !isdefined( flag.script_label ) || flag.script_label != label || distancesquared( flag.origin, from ) > 4 )
			continue;
		if ( flag.classname != "trigger_radius" || isdefined( flag.target ) )
			return;

		flag.origin = to;
		foreach ( descriptor in getentarray( "flag_descriptor", "targetname" ) )
		{
			if ( distancesquared( descriptor.origin, from ) < 170 * 170 )
			{
				descriptor.origin = to + ( 0, 0, 85 );
				break;
			}
		}
		return;
	}
}

moveBomb( from, to )
{
	bomb = getent( "sab_bomb", "targetname" );
	if ( !isdefined( bomb ) || distancesquared( bomb.origin, from ) > 4 )
		return;

	// A baked pickup brush need not move with its model. Replace both
	// anchors before the stock game creates the carry object.
	pickup = getent( "sab_bomb_pickup_trig", "targetname" );
	if ( isdefined( pickup ) )
		pickup delete();
	bomb.origin = to;
	createPickup( "sab_bomb" );
}

// These ports include a third bomb. IW4 Demolition has only A and B
// respawn states, and a second explosion ends the round. Mark just the
// verified extra set for normal game-object filtering before DD starts.
limitDemolitionSites( point )
{
	sites = getentarray( "dd_bombzone", "targetname" );
	if ( sites.size != 3 )
		return;
	labels = [];
	foreach ( site in sites )
	{
		if ( !isdefined( site.script_label ) )
			return;
		labels[ site.script_label ] = site;
	}
	if ( !isdefined( labels[ "_a" ] ) || !isdefined( labels[ "_b" ] ) || !isdefined( labels[ "_c" ] ) ||
		distancesquared( labels[ "_c" ].origin, point ) > 4 )
		return;
	foreach ( item in getentarray() )
	{
		if ( isdefined( item.script_gameobjectname ) && item.script_gameobjectname == "dd_bombzone" &&
			isdefined( item.origin ) && distancesquared( item.origin, point ) < 46 * 46 )
			item.script_gameobjectname = "bw_inactive_site";
	}
}

// One IW4x revision registers the same use brush twice for site B. Without
// this check the game creates three bomb objects for two physical sites.
removeDuplicateSite()
{
	first = undefined;
	foreach ( site in getentarray( "bombzone", "targetname" ) )
	{
		if ( !isdefined( site.script_label ) || site.script_label != "_b" || !isdefined( site.target ) )
			continue;
		if ( isdefined( first ) && first.target == site.target && distancesquared( first.origin, site.origin ) < 1 )
		{
			site delete();
			return;
		}
		first = site;
	}
}

// A radius is initially treated as a proximity capture. Stop only that object's
// listeners and let the stock use/hold code handle the key, timer and weapon.
bindHoldUse( site )
{
	if ( !isdefined( site ) || !isdefined( site.trigger ) || site.triggerType == "use" )
		return;

	site notify( "deleted" );
	site.triggerType = "use";
	site.useRate = 1;
	site thread holdInRadius();
}

// A radius sends a trigger every frame, including when a player just runs by.
// Starting a plant then cancelling it every frame interrupts the player's gun.
holdInRadius()
{
	level endon( "game_ended" );
	self endon( "deleted" );
	for ( ;; )
	{
		self.trigger waittill( "trigger", player );
		if ( !isdefined( player ) || !isplayer( player ) || !player usebuttonpressed() || !isreallyalive( player ) )
			continue;
		if ( !player isonground() || !player isweaponenabled() || issubstr( player getcurrentweapon(), "killstreak" ) )
			continue;

		team = player.pers[ "team" ];
		if ( !self maps\mp\gametypes\_gameobjects::canInteractWith( team, player ) )
			continue;

		if ( isdefined( self.keyobject ) && ( !isdefined( player.carryobject ) || self.keyobject != player.carryobject ) )
		{
			if ( isdefined( self.oncantuse ) )
				self [[ self.oncantuse ]]( player );
			continue;
		}

		if ( isdefined( self.onbeginuse ) )
			self [[ self.onbeginuse ]]( player );
		if ( !isdefined( self.keyobject ) )
			self thread busyInRadius( player );

		completed = self maps\mp\gametypes\_gameobjects::useHoldThink( player );
		self notify( "finished_use" );
		if ( isdefined( self.onenduse ) )
			self [[ self.onenduse ]]( team, player, completed );
		if ( completed && isdefined( self.onuse ) )
			self [[ self.onuse ]]( player );
	}
}

// A radius reports every occupant each frame. Only warn a second player
// who actually tries to use this occupied site, once per attempt by the owner.
busyInRadius( owner )
{
	level endon( "game_ended" );
	self endon( "deleted" );
	self endon( "finished_use" );

	warned = [];
	for ( ;; )
	{
		self.trigger waittill( "trigger", player );
		if ( !isdefined( player ) || player == owner || !isplayer( player ) || !isreallyalive( player ) ||
		        !player usebuttonpressed() || !isdefined( self.oncantuse ) )
			continue;
		slot = player getentitynumber();
		if ( isdefined( warned[slot] ) && warned[slot] == player )
			continue;
		if ( !self maps\mp\gametypes\_gameobjects::canInteractWith( player.pers["team"], player ) )
			continue;

		warned[slot] = player;
		self [[ self.oncantuse ]]( player );
	}
}

restoreHoldUse( mode )
{
	level endon( "game_ended" );
	wait 0.25;
	if ( !isdefined( level.bombzones ) )
		return;

	foreach ( key in getarraykeys( level.bombzones ) )
		bindHoldUse( level.bombzones[ key ] );

	if ( mode != "sd" )
		return;

	while ( !isdefined( level.defuseobject ) )
		wait 0.05;

	bindHoldUse( level.defuseobject );
}

setupHeadquarters()
{
	if ( getentarray( "radiotrigger", "targetname" ).size )
		return;

	foreach ( radio in getentarray( "hq_hardpoint", "targetname" ) )
	{
		trig = spawn( "trigger_radius", radio.origin - ( 0, 0, 32 ), 0, 144, 128 );
		trig.targetname = "radiotrigger";
		trig.radius = 144;
		trig.height = 128;
	}
}

ground( pos )
{
	tr = bullettrace( pos + ( 0, 0, 20 ), pos - ( 0, 0, 220 ), false, undefined );
	if ( tr[ "fraction" ] < 1 && tr[ "normal" ][ 2 ] > 0.6 )
		return tr[ "position" ] + ( 0, 0, 2 );

	return pos;
}

makeZone( name, pos, width )
{
	obj = getent( name, "targetname" );
	if ( isdefined( obj ) )
		return obj;

	obj = spawn( "trigger_radius", pos, 0, width, 128 );
	obj.targetname = name;
	obj.height = 128;
	obj.radius = width;
	return obj;
}

setupDomination()
{
	if ( getentarray( "flag_primary", "targetname" ).size )
		return;

	foreach ( descriptor in getentarray( "flag_descriptor", "targetname" ) )
	{
		switch ( descriptor.script_linkname )
		{
			case "flag1":
				label = "_a";
				break;
			case "flag2":
				label = "_b";
				break;
			case "flag3":
				label = "_c";
				break;
			default:
				continue;
		}

		flag = spawn( "trigger_radius", ground( descriptor.origin ), 0, 144, 128 );
		flag.targetname = "flag_primary";
		flag.script_label = label;
		flag.height = 128;
		flag.radius = 144;
	}
}

createPickup( name )
{
	model = getent( name, "targetname" );
	if ( !isdefined( model ) )
		return;

	pickup = makeZone( name + "_pickup_trig", model.origin, 64 );
	pickup.target = name;
}

sites( kind )
{
	result = [];
	foreach ( model in getentarray( "script_model", "classname" ) )
	{
		if ( !isdefined( model.script_gameobjectname ) || model.script_gameobjectname != kind )
			continue;
		if ( !isdefined( model.targetname ) || !issubstr( model.targetname, "_auto1" ) )
			continue;

		result[ result.size ] = model;
	}

	return result;
}

setupDemolition( mode )
{
	if ( mode == "sd" && !isdefined( getent( "sd_bomb_pickup_trig", "targetname" ) ) )
		createPickup( "sd_bomb" );

	if ( getentarray( "bombzone", "targetname" ).size || getentarray( "dd_bombzone", "targetname" ).size )
		return;

	models = sites( "bombzone" );
	for ( i = 0; i < models.size; i++ )
	{
		model = models[ i ];
		if ( !isdefined( model.target ) )
			continue;

		zone = spawn( "trigger_radius", model.origin, 0, 84, 100 );
		level.bw_rebuilt_sites = true;
		zone.targetname = "bombzone";
		zone.target = model.targetname;
		zone.script_bombmode_original = 1;
		zone.script_label = "_a";
		if ( i == 1 )
			zone.script_label = "_b";

		makeZone( model.target, model.origin, 84 );
	}
}

baseCenter( team )
{
	points = getentarray( "mp_sab_spawn_" + team + "_start", "classname" );
	if ( !points.size )
		points = getentarray( "mp_tdm_spawn_" + team + "_start", "classname" );

	if ( !points.size )
		return undefined;

	pos = ( 0, 0, 0 );
	foreach ( point in points )
		pos += point.origin;

	return pos * ( 1.0 / points.size );
}

setupSabotage()
{
	if ( !isdefined( getent( "sab_bomb_pickup_trig", "targetname" ) ) )
		createPickup( "sab_bomb" );

	if ( isdefined( getent( "sab_bomb_axis", "targetname" ) ) )
		return;

	models = sites( "sab" );
	center = baseCenter( "allies" );
	if ( models.size != 2 || !isdefined( center ) )
		return;

	first = 0;
	if ( distancesquared( center, models[ 1 ].origin ) < distancesquared( center, models[ 0 ].origin ) )
		first = 1;

	zone = makeZone( "sab_bomb_allies", models[ first ].origin, 84 );
	level.bw_rebuilt_sites = true;
	zone.target = models[ first ].targetname;
	zone = makeZone( "sab_bomb_axis", models[ 1 - first ].origin, 84 );
	zone.target = models[ 1 - first ].targetname;
}

setupBase( team )
{
	// IW4 registers spawn classes while reading map entities. See port_adapters.py.
	name = "ctf_flag_" + team;
	flag = getent( name, "targetname" );
	if ( !isdefined( flag ) )
	{
		center = baseCenter( team );
		if ( !isdefined( center ) )
			return;

		anchor = undefined;
		// Prefer a defended objective with a clear approach over a player spawn.
		foreach ( point in sites( "sab" ) )
		{
			if ( !isdefined( anchor ) || distancesquared( point.origin, center ) < distancesquared( anchor.origin, center ) )
				anchor = point;
		}

		if ( !isdefined( anchor ) )
			return;

		flag = spawn( "script_model", ground( anchor.origin ) );
		flag.targetname = name;
	}

	makeZone( "ctf_zone_" + team, flag.origin, 72 );
	pickup = makeZone( "ctf_trig_" + team, flag.origin, 64 );
	pickup.target = name;
}
