// The engine owns vehicle physics, lock-on tracking and the gunner camera.
// This module owns only the extra flight plans, crew and cargo.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	maps\mp\bots\_bw_flight::setup();
	restorePaths();
	scripts\mp\bw_strikes::register( "strafe", "assault", 9, "Strafe Run", "Five Little Birds sweep ahead", "", ::flight );
	scripts\mp\bw_strikes::register( "overwatch", "assault", 9, "AH-6 Overwatch", "A close protection helicopter", "", ::flight );
	scripts\mp\bw_strikes::register( "osprey", "assault", 17, "Osprey Gunner", "Man a gunship and drop supplies", "helicopter_minigun" );
	scripts\mp\bw_strikes::register( "escort", "support", 18, "Escort Airdrop", "Guard a multi-crate drop", "", ::flight );
	scripts\mp\bw_strikes::register( "stealthhelo", "assault", 10, "Stealth Chopper", "Patrol off enemy radar", "", ::flight );
	level thread connections();
}

connections()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		player thread watchGunner();
	}
}

watchGunner()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "using_remote" );
		if ( !isdefined( self.usingRemote ) || self.usingRemote != "helicopter_minigun" )
			continue;
		item = self.pers["killstreaks"][0];
		if ( isdefined( item ) && isdefined( item.bw_osprey ) )
			self thread gunnerCargo();
	}
}

// A denied request for busy airspace or an interrupted laptop grants no cargo.
gunnerCargo()
{
	self endon( "disconnect" );
	self endon( "stopped_using_remote" );
	level endon( "game_ended" );
	for ( i = 0; i < 180; i++ )
	{
		if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
		{
			level.chopper.bw_osprey = true;
			locations = self dropPoints( 4 );
			level.chopper thread releaseCargo( self, locations, 1 );
			return;
		}
		wait 0.1;
	}
}

// Prefer open, connected walking routes so the packages stay reachable.
// The fallback also works on maps without a waypoint file.
dropPoints( count )
{
	list = [];
	for ( i = 0; i < 96 && list.size < count; i++ )
	{
		if ( i < 24 || !isdefined( level.waypoints ) || !level.waypoints.size )
		{
			radius = 132 + 107 * int( i / 8 );
			offset = anglestoforward( ( 0, ( i % 8 ) * 45, 0 ) ) * radius;
			start = self.origin + (0,0,45);
			if ( !bullettracepassed( start, start + offset, false, self ) )
				continue;
			start += offset;
		}
		else
		{
			wp = level.waypoints[randomint( level.waypoints.size )];
			if ( wp.children.size < 2 || distancesquared( self.origin, wp.origin ) > 3240000 )
				continue;
			start = wp.origin + (0,0,40);
		}
		pos = maps\mp\bots\_bw_field::floorPoint( start, self );
		if ( !isdefined( pos ) || !maps\mp\bots\_bw_field::sky( pos ) || !maps\mp\bots\_bw_field::clearance( pos, self ) )
			continue;
		near = false;
		foreach ( other in list )
		{
			if ( distancesquared( pos, other ) < 11664 )
				near = true;
		}
		if ( !near )
			list[list.size] = pos;
	}
	return list;
}

releaseCargo( owner, locations, delay )
{
	self endon( "death" );
	self endon( "helicopter_done" );
	self endon( "bw_depart" );
	level endon( "game_ended" );
	team = owner.team;
	wait delay;
	foreach ( pos in locations )
	{
		if ( !isdefined( owner ) || owner.team != team || owner isEMPed() )
			return;
		if ( maps\mp\bots\_bw_field::clearance( pos, owner ) )
		{
			owner maps\mp\bots\_bw_field::supply( "supply", pos, randomint( 360 ) );
			owner notify( "bw_air", "cargo", self getentitynumber() );
		}
		wait 1.15;
	}
}

flight( id )
{
	count = 1;
	if ( id == "strafe" )
		count = 5;
	if ( isdefined( level.civilianJetFlyBy ) || level.littlebird.size + count > 6 )
	{
		if ( !self istestclient() )
			self iprintln( &"MP_AIR_SPACE_TOO_CROWDED" );
		return false;
	}
	yaw = ( self getplayerangles() )[1];
	front = anglestoforward( ( 0, yaw, 0 ) );
	right = anglestoforward( ( 0, yaw - 90, 0 ) );
	center = self.origin;
	drops = [];
	if ( id == "escort" )
	{
		drops = self dropPoints( 5 );
		if ( drops.size < 2 )
		{
			if ( !self istestclient() )
				self iprintln( "Move nearer an open drop zone." );
			return false;
		}
		center = drops[0];
	}
	if ( id == "strafe" )
		center += front * 850;
	if ( id == "stealthhelo" )
	{
		// Area patrol, independent of the owner. Never register the
		// chopper with the regular overhead radar marker.
		center = reaperOrigin( self.origin );
		center = ( center[0], center[1], self.origin[2] );
		if ( self istestclient() && self is_bot() )
		{
			likely = self maps\mp\bots\_bot_script::getKillstreakTargetLocation();
			if ( isdefined( likely ) )
				center = likely;
		}
	}
	height = center[2] + 950;
	if ( isdefined( level.mapCenter ) && level.mapCenter[2] + 800 > height )
		height = level.mapCenter[2] + 800;
	// Leave room for the higher outer pair of the five-ship formation.
	if ( isdefined( level.bw_ceiling ) && height > level.bw_ceiling - 280 )
		height = level.bw_ceiling - 280;
	center = ( center[0], center[1], height );
	formation = [];
	for ( i = 0; i < count; i++ )
	{
		lane = center;
		if ( count > 1 )
			lane += right * ( ( i - 2 ) * 395 ) + (0,0,abs( i - 2 ) * 72);
		start = lane - front * ( 3260 + 240 * abs( i - 2 ) );
		vehicle = "bw_" + id + "_mp";
		shape = "vehicle_little_bird_armed";
		if ( id == "stealthhelo" || id == "escort" )
			shape = "vehicle_apache_mp";
		bird = spawnhelicopter( self, start, (0,yaw,0), vehicle, shape );
		if ( !isdefined( bird ) )
		{
			foreach ( other in formation )
				other depart( false );
			return false;
		}
		if ( id == "escort" )
			bird maps\mp\bots\_bw_flight::mount();
		bird.owner = self;
		bird.team = self.team;
		bird.bw_type = id;
		bird.bw_lane = lane;
		bird.bw_axis = front;
		bird.lifeId = self.bw_using.life;
		bird.health = 850;
		if ( id == "stealthhelo" )
			bird.health = 1150;
		if ( count > 1 )
			bird.health = 360;
		bird.damageCallback = ::vehicleDamage;
		bird setcandamage( true );
		bird setmaxpitchroll( 30, 45 );
		bird sethoverparams( 45, 65, 32 );
		bird vehicle_setspeed( 110, 75 );
		level.littlebird[level.littlebird.size] = bird;
		formation[i] = bird;
	}
	foreach ( bird in formation )
	{
		self notify( "bw_air", id, bird getentitynumber() );
		bird thread monitor();
		bird thread weapons();
		if ( id == "strafe" )
			bird thread sweep();
		else
			bird thread guard();
	}
	if ( id == "escort" )
		formation[0] thread releaseCargo( self, drops, 3.5 );
	return true;
}

// Manual flight uses a real helicopter so lock-on, counterfire and
// collision use the same vehicle path as the other attack aircraft.
gunship( pos, yaw, duration )
{
	if ( isdefined( level.civilianJetFlyBy ) || level.littlebird.size >= 6 )
	{
		if ( !self istestclient() )
			self iprintln( &"MP_AIR_SPACE_TOO_CROWDED" );
		return undefined;
	}
	bird = spawnhelicopter( self, pos, (0,yaw,0), "bw_gunship_mp", "vehicle_mi24p_hind_mp" );
	if ( !isdefined( bird ) )
		return undefined;
	bird.owner = self;
	bird.team = self.team;
	bird.bw_type = "gunship";
	bird.bw_expires = gettime() + int( duration * 1000 );
	bird.lifeId = self.bw_using.life;
	bird.health = 1600;
	bird.bw_hp = bird.health;
	bird.damageCallback = ::vehicleDamage;
	bird setcandamage( true );
	bird setmaxpitchroll( 24, 35 );
	bird sethoverparams( 20, 42, 24 );
	bird vehicle_setspeed( 56, 38 );
	bird setvehgoalpos( pos, true );
	level.littlebird[level.littlebird.size] = bird;
	self notify( "bw_air", "gunship", bird getentitynumber() );
	bird thread monitor();
	return bird;
}

vehicleDamage( source, attacker, damage, flags, cause, weapon, point, dir, location, offset, index, part )
{
	if ( !isdefined( attacker ) || !isplayer( attacker ) || !maps\mp\bots\_bw_field::hostile( self.owner, attacker ) )
		return;
	if ( maps\mp\bots\_bw_secondary::isLockOnly( weapon ) || weapon == "javelin_mp" )
		damage = self.health;
	attacker maps\mp\gametypes\_damagefeedback::updateDamageFeedback( "" );
	if ( damage >= self.health )
	{
		if ( weapon != "stinger_mp" && maps\mp\bots\_bw_secondary::isLockOnly( weapon ) )
			attacker notify( "destroyed_killstreak", weapon );
		else
			attacker notify( "destroyed_killstreak" );
		self depart( true );
		return;
	}
	self vehicle_finishdamage( source, attacker, damage, flags, cause, weapon, point, dir, location, offset, index, part );
}

monitor()
{
	self endon( "bw_depart" );
	while ( !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ) && !self.owner isEMPed() && self.health > 0 )
		wait 0.2;
	self thread depart( !level.gameEnded );
}

depart( explode )
{
	if ( isdefined( self.bw_gone ) )
		return;
	self.bw_gone = true;
	self notify( "bw_depart" );
	if ( isdefined( self.bw_session ) )
		maps\mp\bots\_bw_remote::release( self.bw_session );
	self maps\mp\killstreaks\_airdrop::trimActiveBirdList();
	self notify( "helicopter_gone" );
	if ( isdefined( self.owner ) )
		self.owner notify( "bw_air", "depart", self getentitynumber() );
	if ( explode )
	{
		playfx( level._effect["sentry_explode_mp"], self.origin );
		if ( isdefined( self.bw_frame ) )
			self maps\mp\bots\_bw_flight::impact();
		else
			self playsound( "cobra_helicopter_crash" );
	}
	self delete();
}

sweep()
{
	self endon( "bw_depart" );
	for ( pass = 0; pass < 2; pass++ )
	{
		direction = self.bw_axis;
		if ( pass )
			direction *= -1;
		destination = self.bw_lane + direction * 3750;
		self vehicle_setspeed( 78, 55 );
		self setvehgoalpos( destination, true );
		for ( t = 0; t < 115; t++ )
		{
			if ( distancesquared( self.origin, destination ) < 250000 )
				break;
			wait 0.1;
		}
	}
	self thread depart( false );
}

guard()
{
	self endon( "bw_depart" );
	self setvehgoalpos( self.bw_lane, true );
	wait 2.4;
	self vehicle_setspeed( 42, 30 );
	for ( i = 0; i < 32; i++ )
	{
		if ( !maps\mp\bots\_bw_field::hasOwner( self ) )
			return;
		center = self.bw_lane;
		if ( self.bw_type == "overwatch" && isReallyAlive( self.owner ) )
			center = ( self.owner.origin[0], self.owner.origin[1], center[2] );
		radius = 415;
		if ( self.bw_type == "stealthhelo" )
			radius = 720;
		orbit = center + anglestoforward( ( 0, i * 19, 0 ) ) * radius;
		if ( bullettracepassed( self.origin, orbit, false, self ) )
			self setvehgoalpos( orbit, true );
		wait 1;
	}
	self.bw_leaving = true;
	self vehicle_setspeed( 140, 80 );
	self setvehgoalpos( self.origin + self.bw_axis * 6000 + (0,0,800), true );
	wait 4;
	self thread depart( false );
}

weapons()
{
	self endon( "bw_depart" );
	wait 1.15;
	while ( !isdefined( self.bw_leaving ) )
	{
		eye = self.origin + (0,0,-68);
		target = self maps\mp\bots\_bw_field::contact( eye, 2150, true );
		if ( !isdefined( target ) || ( isdefined( target.spawntime ) && gettime() - target.spawntime < 5000 ) )
		{
			wait 0.25;
			continue;
		}
		// Track, burst, then break lock and reacquire. Do not shoot an
		// unseen target, someone who reached cover, or into friendly feet.
		wait 0.4;
		for ( j = 0; j < 5; j++ )
		{
			if ( !maps\mp\bots\_bw_field::hostile( self.owner, target ) || target _hasperk( "specialty_coldblooded" ) )
				break;
			eye = self.origin + (0,0,-68);
			aim = target.origin + (0,0,36);
			if ( distancesquared( aim, eye ) > 5760000 || !bullettracepassed( eye, aim, false, self ) )
				break;
			aim += ( randomfloatrange( -26, 26 ), randomfloatrange( -26, 26 ), randomfloatrange( -12, 12 ) );
			self maps\mp\bots\_bw_field::fireRound( eye, vectornormalize( aim - eye ), 2550, "cobra_20mm_mp", 28 );
			if ( !j )
				self.owner notify( "bw_air", "burst", target getentitynumber() );
			wait 0.12;
		}
		wait 1.1;
	}
}

// These maps trace the skybox as ordinary solid material. Only accept
// the measured plane, never an intervening roof at a lower elevation.
skyLimit( map )
{
	switch ( map )
	{
		case "mp_backlot": return 2304;
		case "mp_backlot_snow": return 2594;
		case "mp_bo2paintball": return 3536;
		case "mp_bo2yemen": return 3036;
		case "mp_box_hjacked": return 2358;
		case "mp_broadcast": return 2816;
		case "mp_cargoship": return 4288;
		case "mp_citystreets": return 3840;
		case "mp_convoy": return 4032;
		case "mp_crash_snow": return 2176;
		case "mp_farm": return 3328;
		case "mp_matmata_new": return 1216;
		case "mp_pipeline": return 3328;
		case "mp_shipment": return 2304;
		case "mp_showdown": return 2752;
		case "mp_summit": return 2880;
		case "mp_waw_castle": return 1600;
	}
	return undefined;
}

reaperOrigin( base )
{
	if ( isdefined( level.mapCenter ) )
		base = level.mapCenter;
	// On Matmata the map entity sits south of the playable courtyard.
	if ( getdvar( "mapname" ) == "mp_matmata_new" )
		base = ( 4260, 6200, 0 );
	height = base[2] + 1800;
	if ( isdefined( level.bw_ceiling ) && height > level.bw_ceiling - 165 )
		height = level.bw_ceiling - 165;
	return ( base[0], base[1], height );
}

// IW4 registers three native rewards only when both the entry and patrol
// markers exist at map start. Keep a mapper's own network whenever present.
restorePaths()
{
	map = getdvar( "mapname" );
	// Classic keeps the stock aircraft. Its bot drop-site checks still
	// need the surveyed sky plane even on maps with native patrols.
	level.bw_ceiling = skyLimit( map );
	if ( map == "mp_bo2carrier" )
	{
		center = ( -4480, -240, 1360 );
		span = ( 1620, 1120, 0 );
	}
	else if ( map == "mp_matmata_new" )
	{
		center = ( 4260, 6200, 758 );
		span = ( 1340, 1320, 0 );
	}
	else
		return;
	if ( getentarray( "heli_start", "targetname" ).size || getentarray( "heli_loop_start", "targetname" ).size )
		return;

	// Give each approach a distinct end, then let the stock pilot join
	// the orbit. A gunner should get a pass over both teams' spawn areas.
	leave = !getentarray( "heli_leave", "targetname" ).size;
	for ( i = 0; i < 3; i++ )
	{
		out = anglestoforward( ( 0, 120 * i + 25, 0 ) );
		gate = "bw_in_" + i;
		airNode( "heli_start", center + out * 6650 + ( 0, 0, 265 ), center, gate );
		airNode( gate, center + out * 1850, center );
		if ( leave )
			airNode( "heli_leave", center + out * 8700 + ( 0, 0, 430 ), center );
	}
	airNode( "heli_loop_start", center, center + ( 1, 0, 0 ), "bw_patrol_0" );
	for ( i = 0; i < 8; i++ )
	{
		radial = anglestoforward( ( 0, i * 45, 0 ) );
		position = center + ( span[0] * radial[0], span[1] * radial[1], 90 * ( i % 2 ) );
		airNode( "bw_patrol_" + i, position, center, "bw_patrol_" + ( ( i + 1 ) % 8 ) );
	}

	if ( !getentarray( "heli_crash_start", "targetname" ).size )
	{
		impact = ( center[0] + 2820, center[1] - 2390, 64 );
		airNode( "heli_crash_start", center, impact, "bw_heli_impact" );
		airNode( "bw_heli_impact", impact, center );
	}
}

airNode( name, position, facing, target )
{
	node = spawn( "script_origin", position );
	node.targetname = name;
	node.angles = ( 0, ( vectortoangles( facing - position ) )[1], 0 );
	if ( isdefined( target ) )
		node.target = target;
}
