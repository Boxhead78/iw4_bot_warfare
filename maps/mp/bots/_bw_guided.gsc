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

arm( s, angles )
{
	s.rounds = 2;
	s.heading = angles;
	if ( s.id == "hellstorm" )
	{
		s.rounds = 1;
		s.heading = ( 66, angles[1], 0 );
	}
	s.launched = gettime();
	s.course = anglestoforward( s.heading );
	s.unit.angles = s.heading;
	s.unit.bw_loop = "bw_glide";
	if ( level.bw_localAudio )
		s.unit.bw_loop = "bw_m_cruise";
	s.unit playloopsound( s.unit.bw_loop );
	s.nextFire = s.launched + 375;
}

step( s, now )
{
	unit = s.unit;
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
		unit playloopsound( unit.bw_loop );
		s.pressed = false;
		s.focus = undefined;
		s.launched = now;
		s.nextFire = now + 375;
	}
	look = anglestoforward( s.heading );
	if ( s.id == "hellstorm" && look[2] > -0.3 )
		look = vectornormalize( (look[0],look[1],-0.31) );
	// Limit the turn rate and accelerate away from the muzzle.
	s.course = vectornormalize( s.course * 0.79 + look * 0.21 );
	ms = now - s.launched;
	if ( level.bw_localAudio && !isdefined( s.bw_incoming ) && s.id == "hellstorm" && ms > 300 &&
		!bullettracepassed( unit.origin, unit.origin + s.course * 810, false, unit ) )
	{
		s.bw_incoming = true;
		unit playsound( "bw_f_incoming" );
	}
	speed = min( 61, 17 + ms * 0.036 );
	if ( s.id == "hellstorm" )
		speed = min( 64, 18 + ms * 0.022 );
	start = unit.origin;
	next = start + s.course * speed;
	trace = bullettrace( start, next, true, unit );
	impact = trace["position"];
	split = ( s.pressed || s.keys["fire"] ) && now >= s.nextFire;
	if ( ms > 9350 || trace["fraction"] < 1 || split )
	{
		unit stoploopsound( unit.bw_loop );
		if ( trace["surfacetype"] != "sky" )
		{
			spot = impact - s.course * 6;
			unit playsound( "sentry_explode" );
			if ( s.id == "hellstorm" && split && trace["fraction"] == 1 )
				unit separate( spot, s.course );
			else if ( s.id == "hellstorm" )
				maps\mp\bots\_bw_field::blast( s.user, spot, 310, 340, unit, "remotemissile_projectile_mp" );
			else
				maps\mp\bots\_bw_field::blast( s.user, spot, 235, 265, unit, "remotemissile_projectile_mp" );
			s.user notify( "bw_remote", "impact", s.rounds );
		}
		s.rounds--;
		if ( !s.rounds )
			return false;
		s.rearm = now + 675;
		unit hide();
		return true;
	}
	unit.angles = vectortoangles( s.course );
	unit moveto( impact, 0.05 );
	// Follow the nose and keep the weapon model outside the near plane.
	eye = impact + s.course * 24;
	if ( !bullettracepassed( impact, eye, false, unit ) )
		eye = impact;
	s.camera moveto( eye, 0.05 );
	s.eye = eye;
	return true;
}

separate( pos, course )
{
	playfx( level._effect["sentry_explode_mp"], pos );
	self.owner notify( "bw_remote", "cluster", 6 );
	for ( i = 0; i < 6; i++ )
	{
		velocity = course;
		if ( i )
		{
			angle = i * 72 + randomint( 13 );
			spread = anglestoforward( (0,angle,0) ) * 0.34;
			velocity = vectornormalize( course + spread + (0,0,-0.09) );
		}
		child = spawn( "script_model", pos );
		child setmodel( "projectile_m67fraggrenade" );
		child.owner = self.owner;
		child.team = self.team;
		child.bw_type = "hellstorm";
		child.lifeId = self.lifeId;
		child thread fall( velocity * ( 52 + randomint( 15 ) ) );
	}
}

fall( velocity )
{
	for ( i = 0; i < 67 && !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ); i++ )
	{
		velocity -= (0,0,1.3);
		trace = bullettrace( self.origin, self.origin + velocity, true, self );
		end = trace["position"];
		self moveto( end, 0.05 );
		wait 0.05;
		if ( trace["fraction"] >= 1 )
			continue;
		if ( trace["surfacetype"] != "sky" && maps\mp\bots\_bw_field::hasOwner( self ) && !level.gameEnded )
		{
			self playsound( "sentry_explode" );
			maps\mp\bots\_bw_field::blast( self.owner, end - vectornormalize( velocity ) * 5, 180, 214,
				self, "remotemissile_projectile_mp" );
			self.owner notify( "bw_remote", "bomblet", i );
		}
		break;
	}
	self delete();
}
