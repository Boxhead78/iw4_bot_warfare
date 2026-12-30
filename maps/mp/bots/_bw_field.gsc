// Field equipment uses stock IW4x materials, weapon IDs and the stock
// damage callback. Placement and capture are authoritative on the server.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	scripts\mp\bw_strikes::register( "ims", "assault", 5, "I.M.S.", "Four proximity charges", "", ::place );
	scripts\mp\bw_strikes::register( "jugger", "assault", 15, "Juggernaut", "Armor and an M240", "", ::place );
	scripts\mp\bw_strikes::register( "vest", "support", 5, "Ballistic Vests", "Supply armor to your team", "", ::place );
	scripts\mp\bw_strikes::register( "trap", "support", 5, "Airdrop Trap", "Booby-trapped supply crate", "", ::place );
	scripts\mp\bw_strikes::register( "sam", "support", 8, "SAM Turret", "Engage hostile aircraft", "", ::place );
	scripts\mp\bw_strikes::register( "reconarmor", "support", 18, "Recon Juggernaut", "Armor, shield and radar", "", ::place );
	maps\mp\bots\_bw_armor::setup();
	level.bw_carBurst = loadfx( "explosions/small_vehicle_explosion" );
	level.bw_chargeBurst = loadfx( "explosions/grenadeexp_default" );
	level.bw_droneBurst = loadfx( "explosions/clusterbomb_exp" );
	precachemodel( "projectile_m67fraggrenade" );
	precachemodel( "projectile_stinger_missile" );
	precachemodel( "sentry_minigun_folded" );
	precachemodel( "com_plasticcase_friendly" );
	precachemodel( "com_plasticcase_enemy" );
}

hostile( owner, player )
{
	return isdefined( owner ) && isdefined( player ) && player != owner && player.sessionstate == "playing" &&
		isReallyAlive( player ) && ( !level.teambased || owner.team != player.team );
}

hasOwner( device )
{
	return isdefined( device.owner ) && device.owner.team == device.team && device.owner.team != "spectator";
}

sky( pos )
{
	start = pos + ( 0, 0, 32 );
	cast = bullettrace( start, start + ( 0, 0, 4096 ), false, undefined );
	if ( cast["fraction"] > 0.99 || cast["surfacetype"] == "sky" )
		return true;
	return atCeiling( cast, start );
}

// The original bot probes cover and delivery lanes with a 2,048 unit ray.
// Keep its fast path everywhere except maps with a measured low ceiling.
clearApproach( start, ignore )
{
	if ( !isdefined( level.bw_ceiling ) || start[2] + 2048 < level.bw_ceiling - 2 )
		return bullettracepassed( start, start + ( 0, 0, 2048 ), false, ignore );
	cast = bullettrace( start, start + ( 0, 0, 2048 ), false, ignore );
	return cast["fraction"] == 1 || cast["surfacetype"] == "sky" || atCeiling( cast, start );
}

atCeiling( cast, start )
{
	return isdefined( level.bw_ceiling ) && cast["surfacetype"] == "default" &&
		abs( cast["position"][2] - level.bw_ceiling ) <= 2 && cast["position"][2] - start[2] >= 800;
}

// Yemen's out-of-bounds floor can stop a native crate far below the
// street even after a valid marker. Pair the marker with its own single
// delivery when the aircraft appears. Never repurpose a later marker.
rememberMarker( player, weapon )
{
	player endon( "disconnect" );
	level endon( "game_ended" );
	kind = "airdrop";
	if ( weapon == "airdrop_sentry_marker_mp" )
		kind = "airdrop_sentry_minigun";
	self waittill( "explode", position );
	if ( !isdefined( position ) )
		return;
	site = spawnstruct();
	site.point = position;
	site.time = gettime();
	player.bw_delivery_site[kind] = site;
}

bindMarker()
{
	if ( !isdefined( self.owner ) || !isdefined( self.dropType ) || !isdefined( self.owner.bw_delivery_site ) )
		return;
	site = self.owner.bw_delivery_site[self.dropType];
	if ( !isdefined( site ) )
		return;
	self.owner.bw_delivery_site[self.dropType] = undefined;
	if ( gettime() - site.time < 4500 )
		self.bw_delivery_site = site.point;
}

// Require standing height and a clear approach from a connected node.
routeReachable( wp, point, ignore )
{
	if ( !wp.children.size || wp.type == "climb" || wp.type == "prone" ||
		abs( wp.origin[2] - point[2] ) > 80 || distancesquared( wp.origin, point ) > 256 * 256 )
		return false;
	return bullettracepassed( wp.origin + (0,0,42), point + (0,0,42), false, ignore );
}

onRoute( point, ignore )
{
	if ( !isdefined( level.waypoints ) )
		return false;
	// indexWaypointCells uses 320-unit squares. A point within 256
	// can only be in the same square or one of its eight neighbors.
	if ( isdefined( level.bw_cells ) )
	{
		cx = int( ( point[0] + 65536 ) / 320 );
		cy = int( ( point[1] + 65536 ) / 320 );
		for ( x = cx - 1; x <= cx + 1; x++ )
		{
			for ( y = cy - 1; y <= cy + 1; y++ )
			{
				cell = x + "_" + y;
				if ( !isdefined( level.bw_cells[cell] ) )
					continue;
				foreach ( i in level.bw_cells[cell] )
				{
					if ( routeReachable( level.waypoints[i], point, ignore ) )
						return true;
				}
			}
		}
		return false;
	}
	for ( i = 0; i < level.waypoints.size; i++ )
	{
		if ( routeReachable( level.waypoints[i], point, ignore ) )
			return true;
	}
	return false;
}

recoverBelowStreet()
{
	// On mp_bo2yemen the lowest connected route is at -172, the lower
	// collision plane at -1048. Do not move any in-bounds or roof drops.
	if ( !isdefined( self.bw_delivery_site ) || self.origin[2] > -600 || getdvar( "mapname" ) != "mp_bo2yemen" )
		return;
	site = self.bw_delivery_site;
	offset = site - self.origin;
	if ( offset[2] < 500 || length( ( offset[0], offset[1], 0 ) ) > 320 || !onRoute( site, self ) )
		return;
	for ( i = 0; i <= 8; i++ )
	{
		target = site + (0,0,28);
		if ( i )
			target += anglestoforward( ( 0, i * 45, 0 ) ) * 48;
		pos = floorPoint( target, self );
		if ( !isdefined( pos ) || abs( pos[2] - site[2] ) > 23 || !sky( pos ) ||
			!clearance( pos, self ) || ( i && ( !bullettracepassed( site + (0,0,28), target, false, self ) || !onRoute( pos, self ) ) ) )
			continue;
		// Move the same usable entity and its linked models. The stock
		// timer, reward, owner, theft and hold-to-use rules remain intact.
		self.origin = pos + (0,0,14);
		if ( isdefined( self.objIdFriendly ) )
			objective_position( self.objIdFriendly, self.origin );
		if ( isdefined( self.objIdEnemy ) )
			objective_position( self.objIdEnemy, self.origin );
		self.bw_street_recovery = true;
		return;
	}
}

floorPoint( point, ignore )
{
	hit = bullettrace( point, point - ( 0, 0, 126 ), false, ignore );
	if ( hit["fraction"] >= 1 || hit["fraction"] <= 0.02 || hit["normal"][2] < 0.82 )
		return undefined;
	return hit["position"] + ( 0, 0, 2 );
}

site( outdoors )
{
	facing = self getplayerangles();
	heading = ( 0, facing[1], 0 );
	eye = self geteye();
	start = self.origin + ( 0, 0, 38 );
	for ( i = 0; i < 5; i++ )
	{
		yaw = 0;
		if ( i )
		{
			yaw = 24 * int( ( i + 1 ) / 2 );
			if ( i % 2 )
				yaw *= -1;
		}
		candidate = start + anglestoforward( heading + ( 0, yaw, 0 ) ) * 72;
		if ( !bullettracepassed( eye, candidate, true, self ) )
			continue;
		pos = floorPoint( candidate, self );
		if ( !isdefined( pos ) || abs( pos[2] - self.origin[2] ) > 39 || ( outdoors && !sky( pos ) ) )
			continue;
		if ( !clearance( pos, self ) )
			continue;
		return pos;
	}
	return undefined;
}

clearance( pos, ignore )
{
	for ( i = 0; i < 4; i++ )
	{
		edge = pos + anglestoforward( ( 0, 45 + i * 90, 0 ) ) * 21;
		if ( !bullettracepassed( pos + (0,0,20), edge + (0,0,20), true, ignore ) )
			return false;
		test = floorPoint( edge + (0,0,19), ignore );
		if ( !isdefined( test ) || abs( test[2] - pos[2] ) > 13 )
			return false;
	}
	foreach ( player in level.players )
	{
		if ( player != ignore && isalive( player ) && distancesquared( pos, player.origin ) < 1764 )
			return false;
	}
	foreach ( name in strtok( "bw_emplacement,care_package", "," ) )
	{
		foreach ( item in getentarray( name, "targetname" ) )
		{
			if ( distancesquared( item.origin, pos ) < 4900 )
				return false;
		}
	}
	return true;
}

place( id )
{
	outdoors = ( id != "ims" && id != "vest" );
	pos = self site( outdoors );
	if ( !isdefined( pos ) )
	{
		if ( outdoors && self istestclient() && isdefined( self.bw_using ) )
			self.bw_using.blocked_outdoors = true;
		if ( !self istestclient() )
		{
			if ( outdoors )
				self iprintln( "Find flat ground with open sky ahead." );
			else
				self iprintln( "Find clear, level ground ahead." );
		}
		return false;
	}
	yaw = ( self getplayerangles() )[1];
	if ( id == "ims" || id == "sam" )
	{
		device = self create( id, pos, yaw, "sentry_minigun_folded", 380, 65 );
		if ( id == "ims" )
			device thread mines();
		else
		{
			if ( level.bw_localAudio )
				device playsound( "bw_f_sam" );
			device thread antiAir();
		}
	}
	else
		self supply( id, pos, yaw );
	return true;
}

create( id, pos, yaw, model, hp, duration )
{
	device = spawn( "script_model", pos );
	device setmodel( model );
	device.angles = ( 0, yaw, 0 );
	device.owner = self;
	device.team = self.team;
	device.lifeId = self.pers["deaths"];
	if ( isdefined( self.bw_using ) )
		device.lifeId = self.bw_using.life;
	device.targetname = "bw_emplacement";
	device.bw_type = id;
	device.bw_hp = hp;
	device.bw_expires = gettime() + int( duration * 1000 );
	device.health = 100000;
	device setcandamage( true );
	device thread hits();
	device thread lifetime();
	device thread onEnd();
	level notify( "bw_device", device );
	return device;
}

onEnd()
{
	self endon( "death" );
	level waittill( "game_ended" );
	if ( isdefined( self ) )
		self dispose( false );
}

lifetime()
{
	self endon( "death" );
	while ( hasOwner( self ) && gettime() < self.bw_expires && !level.gameEnded )
	{
		if ( self.bw_type != "dogs" && self.owner isemped() )
		{
			self dispose( true );
			return;
		}
		wait 0.25;
	}
	self dispose( false );
}

hits()
{
	self endon( "death" );
	for ( ;; )
	{
		self waittill( "damage", damage, attacker, dir, point, cause );
		self.health = 100000;
		if ( !isdefined( attacker ) || !isplayer( attacker ) || !hostile( self.owner, attacker ) )
			continue;
		if ( cause == "MOD_MELEE" )
			damage = self.bw_hp;
		else if ( attacker _hasperk( "specialty_armorpiercing" ) )
			damage *= 1.5;
		self.bw_hp -= damage;
		attacker maps\mp\gametypes\_damagefeedback::updateDamageFeedback( "" );
		if ( self.bw_hp > 0 )
			continue;
		if ( self.bw_type != "supply" && self.bw_type != "vest" )
			attacker notify( "destroyed_killstreak" );
		self dispose( true );
		return;
	}
}

dispose( fx )
{
	if ( isdefined( self.bw_disposed ) )
		return;
	self.bw_disposed = true;
	if ( isdefined( self.bw_type ) && self.bw_type == "dogs" && isdefined( level.bw_hounds ) )
	{
		slot = self getentitynumber();
		if ( isdefined( level.bw_hounds[slot] ) && level.bw_hounds[slot] == self )
			level.bw_hounds[slot] = undefined;
	}
	if ( isdefined( self.bw_session ) )
		maps\mp\bots\_bw_remote::release( self.bw_session );
	if ( isdefined( self.bw_loop ) )
		self stoploopsound( self.bw_loop );
	if ( level.bw_localAudio && self.bw_type == "guardian" && !level.gameEnded )
		self playsound( "bw_f_off" );
	if ( level.gameEnded && isdefined( self.bw_camera ) && self.bw_type == "dogs" )
		self maps\mp\bots\_bw_hounds::finishPose();
	if ( fx && !level.gameEnded && self.bw_type == "dogs" )
		self maps\mp\bots\_bw_hounds::down();
	else if ( fx && !level.gameEnded )
	{
		playfx( level._effect["sentry_explode_mp"], self.origin );
		self playsound( "sentry_explode" );
	}
	if ( isdefined( self.bw_parts ) )
	{
		foreach ( part in self.bw_parts )
		{
			if ( isdefined( part ) )
				part delete();
		}
	}
	// Pursuit and guided flight end on this very event. When either
	// retires itself, its own endon must not cancel deletion of the
	// hit body. Finish both steps on an independent script thread.
	self thread retireDevice();
}

retireDevice()
{
	self notify( "bw_removed" );
	self delete();
}

part( model, offset, angles )
{
	if ( !isdefined( self.bw_parts ) )
		self.bw_parts = [];
	part = spawn( "script_model", self.origin );
	part setmodel( model );
	part linkto( self, "tag_origin", offset, angles );
	self.bw_parts[self.bw_parts.size] = part;
	return part;
}

// Keep hostile target selection constrained to the device's own view.
contact( eye, radius, respectCold )
{
	candidate = undefined;
	best = radius * radius;
	foreach ( other in level.players )
	{
		if ( !hostile( self.owner, other ) || ( respectCold && other _hasperk( "specialty_coldblooded" ) ) )
			continue;
		dist = distancesquared( other.origin, eye );
		if ( dist >= best || !SmokeTrace( eye, other geteye(), level.smokeradius ) ||
			!bullettracepassed( eye, other geteye(), false, self ) )
			continue;
		candidate = other;
		best = dist;
	}
	return candidate;
}

// Instant shots must keep the actual emplacement and its earned life.
// Only the first server trace hit is eligible. No penetration or aim snap.
fireRound( eye, direction, range, weapon, power )
{
	if ( !hasOwner( self ) || level.gameEnded )
		return;
	self maps\mp\bots\_bw_sound::report( eye, weapon );
	if ( isdefined( level._effect["coop_muzzleflash_40mm"] ) )
		playfx( level._effect["coop_muzzleflash_40mm"], eye, direction );
	trace = bullettrace( eye, eye + direction * range, true, self );
	target = trace["entity"];
	if ( !isdefined( target ) || !isplayer( target ) || !hostile( self.owner, target ) )
		return;
	if ( isdefined( target.spawntime ) && gettime() - target.spawntime < 3000 )
		return;
	target thread [[ level.callbackplayerdamage ]]( self, self.owner, power, 0, "MOD_RIFLE_BULLET",
		weapon, trace["position"], direction, "none", 0 );
}

// Use the original small-vehicle flash, sparks and fragments for the car.
// An artillery column would be taller than a nearby building and would
// also draw a square of dirt in front of the returning camera.
chargeEffect( origin, source )
{
	kind = "";
	if ( isdefined( source ) && isdefined( source.bw_type ) )
		kind = source.bw_type;
	if ( kind == "rcxd" || kind == "ims" || kind == "trap" )
		cue = "grenade_explode_default";
	else
		cue = "exp_airstrike_bomb";
	// Keep the spatial sound alive when the car or shell is removed.
	thread playsoundinspace( cue, origin );

	if ( kind == "rcxd" )
		playfx( level.bw_carBurst, origin, (0,0,1) );
	else if ( kind == "ims" || kind == "trap" )
		playfx( level.bw_chargeBurst, origin, (0,0,1) );
	else if ( kind == "hunter" || kind == "swarm" )
		playfx( level.bw_droneBurst, origin, (0,0,1) );
	else if ( isdefined( level.chopper_fx ) && isdefined( level.chopper_fx["explode"] ) &&
		isdefined( level.chopper_fx["explode"]["large"] ) )
		playfx( level.chopper_fx["explode"]["large"], origin );
	else
		playfx( level._effect["sentry_explode_mp"], origin );

	if ( kind == "mortar" && isdefined( level.mortareffect ) )
		playfx( level.mortareffect, origin );
	if ( kind != "napalm" )
		earthquake( 0.18, 0.28, origin, 390 );
}
blast( owner, origin, range, peak, source, weapon, effect, outer )
{
	if ( !isdefined( owner ) || level.gameEnded )
		return;
	cause = "MOD_EXPLOSIVE";
	if ( !isdefined( weapon ) )
		weapon = "sentry_minigun_mp";
	else
		cause = "MOD_PROJECTILE_SPLASH";
	if ( isdefined( effect ) )
		playfx( effect, origin );
	else
		chargeEffect( origin, source );
	foreach ( enemy in level.players )
	{
		if ( !hostile( owner, enemy ) || ( isdefined( enemy.spawntime ) && gettime() - enemy.spawntime < 3000 ) )
			continue;
		point = enemy.origin + ( 0, 0, 28 );
		dist = distance( origin, point );
		if ( dist >= range || !bullettracepassed( origin, point, false, source ) )
			continue;
		damage = int( peak * ( 1 - dist / range ) );
		if ( isdefined( outer ) )
			damage = int( outer + ( peak - outer ) * ( 1 - dist / range ) );
		if ( damage > 0 )
			enemy thread [[ level.callbackplayerdamage ]]( source, owner, damage, 0, cause, weapon, point, vectornormalize( point - origin ), "none", 0 );
	}
}

mines()
{
	self endon( "death" );
	self.bw_parts = [];
	for ( i = 0; i < 4; i++ )
		self part( "projectile_m67fraggrenade", anglestoforward( (0,i * 90,0) ) * 8 + (0,0,20), (0,0,0) );
	wait 1.25;
	for ( i = 0; i < 4; i++ )
	{
		eye = self.origin + ( 0, 0, 31 );
		target = self contact( eye, 280, false );
		while ( !isdefined( target ) )
		{
			wait 0.2;
			target = self contact( eye, 280, false );
		}
		self playsound( "sentry_gun_beep" );
		wait 0.35;
		if ( !hostile( self.owner, target ) || !bullettracepassed( eye, target geteye(), false, self ) || distance( target.origin, eye ) > 320 )
		{
			i--;
			continue;
		}
		item = self.bw_parts[i];
		item unlink();
		point = target.origin + (0,0,18);
		up = bullettrace( eye, eye + (0,0,86), false, self );
		high = eye + ( up["position"] - eye ) * 0.85;
		item moveto( high, 0.24 );
		wait 0.25;
		cast = bullettrace( high, point, false, self );
		item moveto( cast["position"], 0.33 );
		wait 0.35;
		item delete();
		blast( self.owner, cast["position"], 165, 190, self );
		wait 1.35;
	}
	self dispose( false );
}

airTarget( pos )
{
	target = self.owner maps\mp\bots\_bot_script::bot_get_enemy_air_streak();
	if ( isdefined( target ) && bullettracepassed( pos, target.origin, false, self ) )
		return target;
	if ( !isdefined( level.uavmodels ) )
		return undefined;
	list = level.uavmodels;
	if ( level.teambased )
		list = level.uavmodels[level.otherteam[self.team]];
	if ( isdefined( list ) )
	{
		foreach ( uav in list )
		{
			if ( isdefined( uav ) && isdefined( uav.owner ) && uav.owner != self.owner && uav.health > 0 )
				return uav;
		}
	}
	return undefined;
}

antiAir()
{
	self endon( "death" );
	self.bw_parts = [];
	self part( "projectile_stinger_missile", (0,0,35), (-45,0,0) );
	wait 1;
	shoot = self.origin + ( 0, 0, 60 );
	for ( ;; )
	{
		target = self airTarget( shoot );
		if ( !isdefined( target ) )
		{
			wait 0.8;
			continue;
		}
		self playsound( "sentry_gun_beep" );
		wait 0.6;
		if ( !isdefined( target ) || !hasOwner( self ) )
			continue;
		missile = magicbullet( "stinger_mp", shoot, target.origin, self.owner );
		if ( isdefined( missile ) )
		{
			missile.lifeId = self.lifeId;
			missile missile_settargetent( target );
			level notify( "stinger_fired", self.owner, missile, target );
			self notify( "bw_intercept", target );
		}
		wait 6;
	}
}

supply( id, pos, yaw )
{
	height = 680;
	if ( id == "vest" )
		height = 0;
	model = "com_plasticcase_friendly";
	if ( id == "trap" )
		model = "com_plasticcase_enemy";
	crate = self create( id, pos + (0,0,height), yaw, model, 500, 48 );
	crate.targetname = "care_package";
	crate.doingphysics = true;
	crate.bw_used = [];
	crate thread land( pos, height );
	return crate;
}

land( pos, height )
{
	self endon( "death" );
	if ( height )
	{
		self moveto( pos, 2.5, 1.65, 0.1 );
		wait 2.5;
	}
	self playsound( "sentry_gun_plant" );
	self.doingphysics = false;
	self setcursorhint( "HINT_NOICON" );
	self sethintstring( &"MP_CAPTURING_CRATE" );
	self makeusable();
	self thread collect();
}

canTake( crate )
{
	if ( !isdefined( crate.bw_type ) )
		return true;
	if ( !hasOwner( crate ) || !isReallyAlive( self ) || self.sessionstate != "playing" ||
		self isUsingRemote() || self isDefusing() || self isPlanting() || self inLastStand() )
		return false;
	if ( crate.bw_type == "trap" )
		return hostile( crate.owner, self ) && ( !self istestclient() || !self _hasperk( "specialty_detectexplosive" ) );
	if ( crate.bw_type == "supply" )
		return true;
	if ( isdefined( self.bw_armor ) )
		return false;
	if ( crate.bw_type == "vest" )
		return ( self == crate.owner || ( level.teambased && self.team == crate.team ) ) &&
			!isdefined( crate.bw_used[self getentitynumber()] );
	return !self isFlagCarrier() && !self isBombCarrier() && !self isUsingTurret();
}

holdingCrate( crate )
{
	if ( distancesquared( self.origin, crate.origin ) > 8100 ||
		!self usebuttonpressed() || !self canTake( crate ) )
		return false;

	// Some metal panels block traces from only one side. The same
	// physical path must be clear from the player and from the crate.
	eye = self geteye();
	handle = crate.origin + (0,0,18);
	return bullettracepassed( eye, handle, false, crate ) &&
		bullettracepassed( handle, eye, false, crate );
}

collect()
{
	self endon( "death" );
	for ( ;; )
	{
		wait 0.1;
		foreach ( player in level.players )
		{
			if ( !isdefined( player ) || !player holdingCrate( self ) )
				continue;
			need = 7;
			if ( player == self.owner || self.bw_type == "vest" )
				need = 4;
			for ( i = 0; i < need; i++ )
			{
				wait 0.1;
				if ( !isdefined( player ) || !player holdingCrate( self ) )
					break;
			}
			if ( i < need )
				break;
			self grant( player );
			break;
		}
	}
}

grant( player )
{
	if ( !player canTake( self ) )
		return;
	id = self.bw_type;
	if ( id == "vest" )
	{
		self.bw_used[player getentitynumber()] = true;
		player armor( id );
	}
	else if ( id == "trap" )
	{
		self playsound( "sentry_gun_beep" );
		wait 0.3;
		blast( self.owner, self.origin + (0,0,18), 206, 225, self );
	}
	else if ( id == "supply" )
	{
		options = strtok( "uav,counter_uav,predator_missile,precision_airstrike", "," );
		weapon = options[randomint( options.size )];
		player maps\mp\killstreaks\_killstreaks::giveKillstreak( weapon, false, false, self.owner );
	}
	else
		player armor( id );
	if ( isdefined( player ) )
		player notify( "bw_collected", id );
	// A triggered trap has already played its charge and blast. Enemy
	// fire still triggers the separate equipment breakup in hits().
	if ( id != "vest" )
		self dispose( false );
}

armor( id )
{
	self.bw_armor = id;
	self.bw_absorb = 50;
	if ( !self istestclient() )
		self iprintlnbold( level.bw_defs[id].label );
	if ( id == "vest" )
		return;
	self maps\mp\bots\_bw_ordnance::revoke( false );
	self.bw_absorb = 550;
	primary = "m240_mp";
	if ( id == "reconarmor" )
	{
		self.bw_absorb = 425;
		primary = "riotshield_mp";
	}
	foreach ( gun in self getweaponslistprimaries() )
		self takeweapon( gun );
	self maps\mp\bots\_bw_armor::wear( id );
	self giveweapon( primary );
	self giveweapon( "usp_mp" );
	self givemaxammo( primary );
	self givemaxammo( "usp_mp" );
	self.primaryweapon = primary;
	self.secondaryweapon = "usp_mp";
	self.pers["primaryWeapon"] = getbaseweaponname( primary );
	self switchtoweapon( primary );
	if ( id == "jugger" && !self _hasperk( "specialty_scavenger" ) && getdvarint( "scr_game_perks" ) )
		self maps\mp\perks\_perks::giveperk( "specialty_scavenger" );
	self thread heavy( id );
}

heavy( id )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "changed_kit" );
	level endon( "game_ended" );
	nextPing = 0;
	while ( isdefined( self.bw_armor ) && self.bw_armor == id && isReallyAlive( self ) )
	{
		self setmovespeedscale( 0.63 );
		if ( id == "reconarmor" && gettime() >= nextPing && !self isEMPed() )
		{
			nextPing = gettime() + 4000;
			self maps\mp\bots\_bw_intel::pulse( self.origin, 900, false, 1850 );
		}
		wait 0.35;
	}
	if ( isalive( self ) )
		self maps\mp\gametypes\_weapons::updateMoveSpeedScale( "primary" );
}

// Only the two heavy suits protect against blades. The lighter vest
// keeps the standard melee rule. No extra pool regenerates.
absorb( attacker, damage, flags, cause, weapon, location )
{
	if ( !isdefined( self.bw_armor ) || damage <= 1 || !isdefined( attacker ) || !isplayer( attacker ) ||
		!hostile( attacker, self ) || weapon == "nuke_mp" ||
		( cause == "MOD_MELEE" && self.bw_armor == "vest" ) ||
		cause == "MOD_FALLING" || location == "shield" || ( flags & level.iDFLAGS_STUN ) )
		return damage;
	scale = 0.86;
	if ( self.bw_armor == "vest" )
		scale = 0.36;
	taken = int( damage * scale );
	if ( taken > self.bw_absorb )
		taken = self.bw_absorb;
	self.bw_absorb -= taken;
	if ( self.bw_absorb <= 0 )
	{
		self.bw_armor = undefined;
		self.bw_absorb = undefined;
		self maps\mp\bots\_bw_armor::removeSuit();
		if ( !self istestclient() )
			self iprintln( "Armor depleted" );
	}
	return damage - taken;
}

// Use the same aim, reaction, smoke and action priorities as other bot
// targets. Never lure bots off an objective to chase a moving drone.
botCounter()
{
	if ( !getdvarint( "bots_play_fire" ) || self.pers["bots"]["skill"]["base"] <= 1 ||
		self BotIsFrozen() || self hasThreat() || self HasScriptEnemy() || self isUsingRemote() ||
		self.bot_lock_goal || self.bot.air_escape_active || self.bot.air_attack_active || self inLastStand() ||
		self isUsingTurret() || self isEMPed() || self isStunned() || self isArtShocked() ||
		self maps\mp\bots\_bot_script::bot_has_critical_objective_need() )
		return false;
	eye = self geteye();
	forward = anglestoforward( self getplayerangles() );
	best = 10000;
	chosen = undefined;
	aim = (0,0,16);
	factor = self BotGetDecisionFactor();
	foreach ( item in getentarray( "bw_emplacement", "targetname" ) )
	{
		if ( !isdefined( item.bw_type ) || item.bw_type == "reaper" || !hasOwner( item ) || !hostile( item.owner, self ) )
			continue;
		offset = (0,0,16);
		if ( item.bw_type == "recon" )
			offset = (0,0,1);
		if ( item.bw_type == "guardian" )
			offset = (0,0,32);
		if ( item.bw_type == "hunter" || item.bw_type == "swarm" || item.bw_type == "dragonfire" || item.bw_type == "gunship" )
			offset = (0,0,0);
		if ( item.bw_type == "rcxd" )
			offset = (0,0,5);
		if ( item.bw_type == "remote" )
			offset = (0,0,27);
		pos = item.origin + offset;
		dist = distance( eye, pos );
		if ( dist > 570 + 720 * factor || dist >= best ||
			vectordot( forward, vectornormalize( pos - eye ) ) < 0.67 - factor * 0.31 ||
			!SmokeTrace( eye, pos, level.smokeradius ) || !bullettracepassed( eye, pos, false, item ) )
			continue;
		best = dist;
		chosen = item;
		aim = offset;
	}
	if ( !isdefined( chosen ) || randomint( 100 ) >= 36 + int( factor * 60 ) ||
		!self BotTryClaimAction( "support", 3800, 500, "visible_equipment" ) )
		return false;
	self SetScriptEnemy( chosen, aim );
	self notify( "bw_counterfire", chosen.bw_type, chosen getentitynumber() );
	for ( i = 0; i < 15; i++ )
	{
		wait 0.2;
		if ( !isdefined( chosen ) || !self HasScriptEnemy() || self.bot.script_target != chosen ||
			self isUsingRemote() || self HasPriorityObjective() || self inLastStand() ||
			( self hasThreat() && isplayer( self getThreat() ) ) ||
			!SmokeTrace( self geteye(), chosen.origin + aim, level.smokeradius ) ||
			!bullettracepassed( self geteye(), chosen.origin + aim, false, chosen ) )
			break;
	}
	if ( !self HasScriptEnemy() || ( isdefined( chosen ) && self.bot.script_target == chosen ) )
		self ClearScriptEnemy();
	self BotReleaseAction( "support", "equipment_complete" );
	return true;
}
