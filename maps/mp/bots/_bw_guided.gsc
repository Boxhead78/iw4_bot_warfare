// Manual rockets use a continuously traced flight path. A cluster samples
// the pilot's last aim, not a list of targets behind the terrain.
#include maps\mp\_utility;

launchSpot( angles )
{
	eye = self geteye();
	dir = anglestoforward( angles );
	if ( !bullettracepassed( eye, eye + dir * 92, true, self ) )
		return undefined;
	return eye + dir * 48;
}

// Start on the sky side of a playable, exposed lane. Some ported maps
// have a cinematic map center below the deck, or a very low sky brush.
// Measure clearance over a route without using any player as an aim aid.
approach( origin, angles )
{
	center = maps\mp\bots\_bw_air::reaperOrigin( origin );
	if ( getdvar( "mapname" ) == "mp_bo2carrier" )
		center = ( -4480, -240, 0 );
	center = ( center[0], center[1], origin[2] );
	path = spawnstruct();
	path.score = 99999999;
	path.left = origin[0];
	path.right = origin[0];
	path.bottom = origin[1];
	path.top = origin[1];
	path.floor = origin[2];
	path.forward = anglestoforward( ( 0, angles[1], 0 ) );
	// Sample a bounded number of lanes spread over the full network.
	if ( isdefined( level.waypoints ) && level.waypoints.size )
	{
		stride = int( level.waypoints.size / 48 ) + 1;
		for ( i = 0; i < level.waypoints.size; i += stride )
		{
			wp = level.waypoints[i];
			if ( !wp.children.size || wp.type == "climb" )
				continue;
			path.left = min( path.left, wp.origin[0] );
			path.right = max( path.right, wp.origin[0] );
			path.bottom = min( path.bottom, wp.origin[1] );
			path.top = max( path.top, wp.origin[1] );
			path.floor = min( path.floor, wp.origin[2] );
			path lane( wp.origin, center );
		}
	}
	if ( !isdefined( path.start ) )
		path lane( origin, center );
	if ( !isdefined( path.start ) )
		return undefined;
	// Permit steering on maps without a waypoint network as well.
	if ( path.right - path.left < 128 || path.top - path.bottom < 128 )
	{
		path.left = path.ground[0] - 1600;
		path.right = path.ground[0] + 1600;
		path.bottom = path.ground[1] - 1600;
		path.top = path.ground[1] + 1600;
	}
	path.safe = path.ground;
	return path;
}

lane( ground, center )
{
	score = distancesquared( ground, center );
	if ( score >= self.score )
		return;
	start = ground + (0,0,42);
	cast = bullettrace( start, start + (0,0,2880), false, undefined );
	top = cast["position"][2];
	if ( isdefined( level.bw_ceiling ) )
		top = min( top, level.bw_ceiling );
	height = top - ground[2] - 96;
	if ( height < 600 )
		return;
	if ( cast["fraction"] < 1 && cast["surfacetype"] != "sky" &&
		!maps\mp\bots\_bw_field::atCeiling( cast, start ) && height < 1400 )
		return;
	// Looking back along the initial dive prevents steering out of
	// the play area before a human has even acquired the crosshair.
	end = ground + (0,0,height) - self.forward * ( height * 0.39 );
	if ( !bullettracepassed( start, end, false, undefined ) )
		end = ground + (0,0,height) - self.forward * ( height * 0.16 );
	if ( !bullettracepassed( start, end, false, undefined ) )
		return;
	self.ground = ground;
	self.start = end;
	self.heading = vectortoangles( ground - end );
	self.range = distance( ground, end );
	self.score = score;
}

// An internal view hides its vehicle from the owner. The loop needs a
// separate spatial source at the real projectile, including for the pilot.
motor( s )
{
	s.motor = spawn( "script_origin", s.unit.origin );
	s.motor playloopsound( s.cue );
}

silence( s )
{
	if ( !isdefined( s.motor ) )
		return;
	s.motor stoploopsound( s.cue );
	s.motor delete();
	s.motor = undefined;
}

arm( s, angles )
{
	s.rounds = 2;
	s.heading = angles;
	if ( isdefined( s.launcher ) )
	{
		s.rounds = 1;
		thread trail( s.unit );
	}
	if ( s.id == "hellstorm" )
	{
		s.rounds = 1;
		s.heading = s.path.heading;
		s.clock = 0;
		s.expected = 1.0;
		thread trail( s.unit );
	}
	s.launched = gettime();
	s.course = anglestoforward( s.heading );
	s.unit.angles = s.heading;
	s.cue = "bw_glide";
	if ( level.bw_localAudio )
		s.cue = "bw_m_cruise";
	if ( isdefined( s.launcher ) )
		s.cue = "bw_valk_flight";
	motor( s );
	s.nextFire = s.launched + 375;
	if ( s.id == "hellstorm" )
		s.nextFire = s.launched + 700;
}

// Distances per 50 ms server frame. Preserve the time available to
// steer over low roofs as well as over a tall skybox. Boost is optional.
dive( s, ms )
{
	if ( ms < 450 )
		return 0;
	scale = 0.62 + min( 1, ( ms - 450 ) / 5000.0 ) * 0.76;
	if ( s.keys["alt"] )
		scale *= 1.95;
	return s.path.range * scale / 100.0;
}

trail( unit )
{
	unit endon( "death" );
	unit endon( "bw_removed" );
	wait 0.1;
	if ( isdefined( unit ) && !level.gameEnded )
		playfxontag( level.fx_airstrike_contrail, unit, "tag_origin" );
}

blast( unit, spot, radius, damage, large )
{
	// Use a spatial sound whose lifetime is independent of the missile.
	// Deleting a short-lived source must not cut off the explosion.
	if ( unit.bw_type == "valkyrie" && level.bw_hasLauncher )
	{
		thread playsoundinspace( "bw_valk_hit", spot );
		earthquake( 0.55, 0.5, spot, 850 );
		maps\mp\bots\_bw_field::blast( unit.owner, spot, radius, damage, unit,
			maps\mp\bots\_bw_ordnance::gun( "valkyrie" ), level.bw_tubeBlast, 100 );
		return;
	}
	thread playsoundinspace( "exp_airstrike_bomb", spot );
	// Pair a bright initial flash with the surface plume. Six small
	// charges must not produce six full-size missile fireballs.
	if ( large && unit.bw_type == "hellstorm" && isdefined( level.stingerFXid ) )
		playfx( level.stingerFXid, spot );
	else if ( isdefined( level.chopper_fx ) && isdefined( level.chopper_fx["explode"] ) &&
	          isdefined( level.chopper_fx["explode"]["large"] ) )
		playfx( level.chopper_fx["explode"]["large"], spot );
	if ( large )
		earthquake( 0.55, 0.5, spot, 850 );
	else
		earthquake( 0.22, 0.3, spot, 425 );
	maps\mp\bots\_bw_field::blast( unit.owner, spot, radius, damage, unit,
		"remotemissile_projectile_mp", level.mortareffect );
}

// Keep the video feed alive through the individual bursts. The camera
// no longer occupies the projectile's nose once the charge has fired.
observe( s, spot, spread )
{
	s.unit hide();
	s.unit setcandamage( false );
	if ( !s.bot )
	{
		foreach ( item in s.hud )
		{
			if ( isdefined( item ) )
			{
				item fadeovertime( 0.12 );
				item.alpha = 0;
			}
		}
	}
	s.pending = 0;
	s.finished = gettime() + 1050;
	s.nextFire = s.finished;
	back = 448;
	if ( isdefined( s.launcher ) )
		back = min( 274, distance( spot, s.home ) );
	if ( spread )
		back = 110;
	eye = bullettrace( spot, spot - s.course * back, false, s.unit )["position"];
	s.camera moveto( eye, 0.15 );
	s.eye = eye;
}

// Restrict only trajectories that would leave the playable flight corridor.
// A shallow pitch used to send the entire salvo off the far side of the
// map. Project the requested bearing onto the deck and keep the last
// valid sight line when a gap in the terrain leads into sky or void.
steer( s )
{
	start = s.unit.origin;
	path = s.path;
	down = angleclamp180( s.heading[0] );
	pitch = max( 35, min( 87, down ) );
	dir = anglestoforward( (pitch, s.heading[1], 0) );
	height = start[2] - path.ground[2];
	adjust = pitch != down;
	if ( height > 240 )
	{
		point = start + dir * ( height / ( 0 - dir[2] ) );
		x = max( path.left, min( path.right, point[0] ) );
		y = max( path.bottom, min( path.top, point[1] ) );
		if ( abs( x - point[0] ) > 1 || abs( y - point[1] ) > 1 )
		{
			point = ( x, y, path.ground[2] );
			adjust = true;
		}
		dir = vectornormalize( point - start );
		hit = bullettrace( start, start + dir * 6200, false, s.unit );
		if ( hit["fraction"] >= 1 || hit["surfacetype"] == "sky" ||
			hit["position"][2] < path.floor - 128 )
		{
			dir = vectornormalize( path.safe - start );
			adjust = true;
		}
		else
			path.safe = point;
	}
	if ( adjust )
	{
		s.heading = vectortoangles( dir );
		if ( !s.bot )
			s.user setplayerangles( s.heading );
	}
	return dir;
}

step( s, now )
{
	unit = s.unit;
	if ( isdefined( s.finished ) )
		return s.pending > 0 || now < s.finished;
	if ( isdefined( s.rearm ) )
	{
		if ( now < s.rearm )
			return true;
		s.rearm = undefined;
		start = s.user launchSpot( s.oldAngles );
		if ( !isdefined( start ) )
			return false;
		// Only the new projectile moves to the muzzle. The operator
		// never leaves the real launch site.
		unit.origin = start;
		unit show();
		s.heading = s.oldAngles;
		s.user setplayerangles( s.oldAngles );
		s.course = anglestoforward( s.heading );
		unit.angles = s.heading;
		motor( s );
		s.pressed = false;
		s.focus = undefined;
		s.launched = now;
		s.nextFire = now + 375;
	}
	if ( s.id == "hellstorm" )
		look = steer( s );
	else
		look = anglestoforward( s.heading );
	// Limit the turn rate and accelerate away from the muzzle.
	s.course = vectornormalize( s.course * 0.79 + look * 0.21 );
	ms = now - s.launched;
	// Let the remote view settle before enabling IW4's own target boxes.
	// The engine chooses hostile markers, including perk exclusions.
	if ( s.id == "hellstorm" && !s.bot && ms >= 150 && !isdefined( s.overlay ) )
	{
		s.user ThermalVisionFOFOverlayOn();
		s.overlay = true;
	}
	if ( level.bw_localAudio && !isdefined( s.bw_incoming ) && s.id == "hellstorm" && ms > 300 &&
		!bullettracepassed( unit.origin, unit.origin + s.course * 810, false, unit ) )
	{
		s.bw_incoming = true;
		unit playsound( "bw_f_incoming" );
	}
	speed = min( 61, 17 + ms * 0.036 );
	if ( s.id == "hellstorm" )
		speed = dive( s, ms );
	else if ( isdefined( s.launcher ) )
	{
		// 350 units/s at 20 Hz. Do not inherit the Predator's
		// acceleration from the trigger used to launch the rocket.
		speed = 17.5;
		if ( s.keys["alt"] && ms >= 375 )
			speed = 35;
	}
	if ( speed == 0 )
		return true;
	start = unit.origin;
	next = start + s.course * speed;
	trace = bullettrace( start, next, true, unit );
	impact = trace["position"];
	split = ( s.pressed || s.keys["fire"] ) && now >= s.nextFire;
	if ( isdefined( s.launcher ) )
		split = ( s.pressed || ( s.bot && s.keys["fire"] ) ) && now >= s.nextFire;
	if ( s.id == "hellstorm" )
	{
		split = ( s.pressed || ( s.bot && s.keys["fire"] ) ) && now >= s.nextFire;
		if ( isdefined( s.timer ) && now >= s.clock )
		{
			limit = bullettrace( start, start + s.course * 6400, false, unit )["position"];
			remaining = distance( start, limit ) / s.path.range;
			eta = ( 5.45 - ms / 1000.0 ) + ( remaining - s.expected ) * 4;
			if ( s.keys["alt"] )
				eta = remaining * 2.45;
			s.timer settimer( max( 0.1, eta ) );
			s.clock = now + 250;
		}
		s.expected -= speed / s.path.range;
	}
	if ( ms > 9350 || trace["fraction"] < 1 || split )
	{
		silence( s );
		if ( trace["surfacetype"] != "sky" )
		{
			spot = impact - s.course * 10;
			if ( trace["fraction"] < 1 )
				spot = impact + trace["normal"] * 12;
			if ( s.id == "hellstorm" )
			{
				spread = split && trace["fraction"] == 1;
				observe( s, spot, spread );
				if ( spread )
					unit separate( s, spot );
				else
					blast( unit, spot, 348, 360, true );
			}
			else if ( isdefined( s.launcher ) )
			{
				observe( s, spot, false );
				blast( unit, spot, 300, 400, true );
			}
			else
				blast( unit, spot, 235, 265, true );
			s.user notify( "bw_remote", "impact", s.rounds );
		}
		s.rounds--;
		if ( !s.rounds )
			return isdefined( s.finished );
		s.rearm = now + 675;
		unit hide();
		return true;
	}
	unit.angles = vectortoangles( s.course );
	unit moveto( impact, 0.05 );
	if ( isdefined( s.motor ) )
		s.motor.origin = impact;
	// Follow the nose and keep the weapon model outside the near plane.
	eye = impact + s.course * 24;
	if ( !bullettracepassed( impact, eye, false, unit ) )
		eye = impact;
	// Brake the camera above the impact point instead of interpolating
	// through a soldier, ground brush or roof for a single render frame.
	if ( s.id == "hellstorm" || isdefined( s.launcher ) )
	{
		brake = 448;
		if ( isdefined( s.launcher ) )
			brake = min( 274, distance( impact, s.home ) );
		near = bullettrace( impact, impact + s.course * ( brake + 24 ), false, unit );
		if ( near["fraction"] < 1 )
		{
			ideal = near["position"] - s.course * brake;
			eye = bullettrace( impact, ideal, false, unit )["position"];
		}
	}
	s.camera moveto( eye, 0.05 );
	s.eye = eye;
	return true;
}

// A flat, five-point ring around the central round keeps the pattern
// centred on the reticle even for a shallow dive or an early release.
// Shorten individual rays over open water instead of faking impacts.
landing( s, impact, offset )
{
	for ( probe = 0; probe < 3; probe++ )
	{
		point = impact + offset;
		hit = bullettrace( point + (0,0,180), point - (0,0,650), false, s.unit );
		if ( hit["fraction"] < 1 && hit["surfacetype"] != "sky" &&
			hit["position"][2] >= s.path.floor - 128 )
			return hit["position"];
		offset *= 0.55;
	}
	return impact;
}

separate( s, pos )
{
	course = s.course;
	hit = bullettrace( pos, pos + course * 6200, false, self );
	impact = hit["position"];
	if ( hit["fraction"] >= 1 || hit["surfacetype"] == "sky" ||
		impact[2] < s.path.floor - 128 )
		impact = s.path.safe;
	travel = distance( pos, impact );
	span = min( 295, travel * 0.52 );
	playfx( level.airstrikefx, pos, course );
	self.owner notify( "bw_remote", "cluster", 6 );
	s.pending = 6;
	for ( i = 0; i < 6; i++ )
	{
		aim = impact;
		if ( i )
		{
			angle = i * 72 + randomint( 11 );
			aim = landing( s, impact, (cos( angle ), sin( angle ), 0) * span );
		}
		child = spawn( "script_model", pos );
		child setmodel( "projectile_m67fraggrenade" );
		child.owner = self.owner;
		child.team = self.team;
		child.bw_type = "hellstorm";
		child.lifeId = self.lifeId;
		child.angles = vectortoangles( aim - pos );
		// fall() applies gravity before each 50 ms trace. Account for
		// that exact discrete drop at launch without steering in flight.
		ticks = max( 1, min( 74, int( distance( pos, aim ) / ( 56 + randomint( 10 ) ) ) + 1 ) );
		velocity = ( aim - pos ) * ( 1.0 / ticks ) + (0,0,0.22 * ( ticks + 1 ));
		thread trail( child );
		child thread fall( s, velocity );
	}
}

fall( s, velocity )
{
	for ( i = 0; i < 86 && !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ); i++ )
	{
		velocity -= (0,0,0.44);
		trace = bullettrace( self.origin, self.origin + velocity, true, self );
		end = trace["position"];
		self moveto( end, 0.05 );
		wait 0.05;
		if ( trace["fraction"] >= 1 )
			continue;
		if ( trace["surfacetype"] != "sky" && maps\mp\bots\_bw_field::hasOwner( self ) && !level.gameEnded )
		{
			blast( self, end + trace["normal"] * 12, 234, 224, false );
			self.owner notify( "bw_remote", "bomblet", i );
		}
		break;
	}
	s.pending--;
	s.finished = gettime() + 950;
	self delete();
}
