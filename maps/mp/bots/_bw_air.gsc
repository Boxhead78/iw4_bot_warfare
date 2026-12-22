// The engine owns vehicle physics, lock-on tracking and the gunner camera.
// This module owns only the extra flight plans, crew and cargo.
#include maps\mp\_utility;

setup()
{
	scripts\mp\bw_strikes::register( "strafe", "assault", 9, "Strafe Run", "Five Little Birds sweep ahead", "", ::flight );
	scripts\mp\bw_strikes::register( "overwatch", "assault", 9, "AH-6 Overwatch", "A close protection helicopter", "", ::flight );
	scripts\mp\bw_strikes::register( "osprey", "assault", 17, "Osprey Gunner", "IW4x gunship and supply drops", "helicopter_minigun" );
	scripts\mp\bw_strikes::register( "escort", "support", 18, "Escort Airdrop", "Guard a multi-crate drop", "", ::flight );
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
	height = center[2] + 950;
	if ( isdefined( level.mapCenter ) && level.mapCenter[2] + 800 > height )
		height = level.mapCenter[2] + 800;
	center = ( center[0], center[1], height );
	formation = [];
	for ( i = 0; i < count; i++ )
	{
		lane = center;
		if ( count > 1 )
			lane += right * ( ( i - 2 ) * 395 ) + (0,0,abs( i - 2 ) * 72);
		start = lane - front * ( 3260 + 240 * abs( i - 2 ) );
		bird = spawnhelicopter( self, start, (0,yaw,0), "littlebird_mp", "vehicle_little_bird_armed" );
		if ( !isdefined( bird ) )
		{
			foreach ( other in formation )
				other depart( false );
			return false;
		}
		bird.owner = self;
		bird.team = self.team;
		bird.bw_type = id;
		bird.bw_lane = lane;
		bird.bw_axis = front;
		bird.lifeId = self.bw_using.life;
		bird.health = 850;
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

vehicleDamage( source, attacker, damage, flags, cause, weapon, point, dir, location, offset, index, part )
{
	if ( !isdefined( attacker ) || !isplayer( attacker ) || !maps\mp\bots\_bw_field::hostile( self.owner, attacker ) )
		return;
	if ( weapon == "stinger_mp" || weapon == "javelin_mp" )
		damage = self.health;
	attacker maps\mp\gametypes\_damagefeedback::updateDamageFeedback( "" );
	if ( damage >= self.health )
	{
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
	self maps\mp\killstreaks\_airdrop::trimActiveBirdList();
	self notify( "helicopter_gone" );
	if ( isdefined( self.owner ) )
		self.owner notify( "bw_air", "depart", self getentitynumber() );
	if ( explode )
	{
		playfx( level._effect["sentry_explode_mp"], self.origin );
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
		orbit = center + anglestoforward( ( 0, i * 19, 0 ) ) * 415;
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
