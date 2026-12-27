// Fire missions, area denial and autonomous drones. Every hit has a real
// origin, an earning life and a trace to the target.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	scripts\mp\bw_strikes::register( "napalm", "assault", 5, "Napalm Strike", "Lay a line of fire across the map", "", ::fireMission );
	scripts\mp\bw_strikes::register( "mortar", "support", 8, "Mortar Team", "Mark three positions for shelling", "", ::fireMission );
	scripts\mp\bw_strikes::register( "guardian", "support", 7, "Guardian", "Slow and burn enemies in a narrow arc", "", ::guardian );
	scripts\mp\bw_strikes::register( "hunter", "assault", 4, "Hunter Killer", "Launch a homing drone", "", ::hunters );
	scripts\mp\bw_strikes::register( "swarm", "assault", 18, "Swarm", "Dispatch a wave of hunter drones", "", ::hunters );
	level.bw_flame = loadfx( "fire/firelp_small_pm" );
	precachemodel( "bw_guardian" );
	precachemodel( "bw_hunter" );
}

// Use the native tactical map. Cancellation, death, EMP and an expired
// selection leave the unspent reward with its original owner.
listen( mission, confirm )
{
	self endon( "disconnect" );
	self endon( "bw_mission_close" );
	if ( confirm )
	{
		self waittill( "confirm_location", point, yaw );
		mission.point = point;
		mission.yaw = yaw;
	}
	else
		self waittill( "cancel_location" );
	mission.answered = true;
}

selectPoint( directional, index )
{
	mission = spawnstruct();
	mission.answered = false;
	size = 280;
	if ( directional )
		size = 520;
	else
		self iprintln( "Mortar Team   " + ( index + 1 ) + " / 3" );
	self beginlocationselection( "map_artillery_selector", directional, size );
	self.selectingLocation = true;
	self setblurforplayer( 4, 0.25 );
	self thread listen( mission, true );
	self thread listen( mission, false );
	expires = gettime() + 18000;
	while ( !mission.answered && isReallyAlive( self ) && !level.gameEnded && !self isEMPed() &&
		self.sessionstate == "playing" && gettime() < expires )
		wait 0.05;
	self notify( "bw_mission_close" );
	self endlocationselection();
	self.selectingLocation = undefined;
	self setblurforplayer( 0, 0.25 );
	if ( !isdefined( mission.point ) || !isReallyAlive( self ) || level.gameEnded || self isEMPed() )
		return undefined;
	return mission;
}

surface( pos )
{
	// Trace down from navigable airspace, so a mark inside a building
	// hits the roof. Never move an impact to the closest player.
	top = maps\mp\bots\_bw_air::reaperOrigin( pos );
	above = ( pos[0], pos[1], top[2] );
	trace = bullettrace( above, above - (0,0,7000), false, undefined );
	if ( trace["fraction"] <= 0.001 || trace["fraction"] >= 1 || trace["surfacetype"] == "sky" ||
		trace["surfacetype"] == "water" || trace["normal"][2] < 0.2 )
		return undefined;
	return trace["position"] + (0,0,7);
}

botMark( taken )
{
	for ( attempt = 0; attempt < 8; attempt++ )
	{
		candidate = self maps\mp\bots\_bot_script::getKillstreakTargetLocation();
		if ( !isdefined( candidate ) )
			continue;
		mark = surface( candidate );
		if ( !isdefined( mark ) || abs( mark[2] - candidate[2] ) > 82 )
			continue;
		separate = true;
		foreach ( point in taken )
		{
			if ( distancesquared( point, mark ) < 245 * 245 )
				separate = false;
		}
		if ( separate )
			return mark;
	}
	return undefined;
}

fireMission( id )
{
	count = 1;
	if ( id == "mortar" )
		count = 3;
	team = self.team;
	life = self.pers["deaths"];
	yaw = undefined;
	points = [];
	for ( i = 0; i < count; i++ )
	{
		if ( self istestclient() && self is_bot() )
		{
			mark = self botMark( points );
			if ( !isdefined( mark ) )
			{
				if ( !points.size )
					return false;
				// On narrow maps concentrate fire on the open lane.
				mark = points[randomint( points.size )];
			}
			yaw = ( vectortoangles( mark - self.origin ) )[1];
		}
		else
		{
			selection = self selectPoint( count == 1, i );
			if ( !isdefined( selection ) || self.team != team || life != self.pers["deaths"] )
				return false;
			mark = surface( selection.point );
			if ( !isdefined( mark ) )
			{
				self iprintln( "Target outside the strike area." );
				return false;
			}
			yaw = selection.yaw;
			if ( count > 1 && i < 2 )
				wait 0.18;
		}
		points[points.size] = mark;
	}
	if ( !isdefined( self.bw_using ) || !isReallyAlive( self ) || self.team != team ||
		self.pers["deaths"] != life || level.gameEnded || self isEMPed() )
		return false;
	if ( !isdefined( yaw ) )
		yaw = ( self getplayerangles() )[1];
	self notify( "bw_mission", id, points.size );
	self thread barrage( id, points, yaw, team, self.bw_using.life );
	return true;
}

marker( id, pos, life )
{
	unit = spawn( "script_model", pos );
	unit setmodel( "tag_origin" );
	unit.owner = self;
	unit.team = self.team;
	unit.lifeId = life;
	unit.bw_type = id;
	unit thread maps\mp\bots\_bw_field::onEnd();
	return unit;
}

barrage( id, points, yaw, team, life )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	wait 1.65;
	if ( self.team != team )
		return;
	if ( id == "mortar" )
	{
		for ( wave = 0; wave < 3; wave++ )
		{
			foreach ( point in points )
			{
				if ( self.team != team )
					return;
				fall = point;
				if ( wave )
					fall = surface( point + anglestoforward( (0,randomint( 360 ),0) ) * randomintrange( 48, 150 ) );
				if ( !isdefined( fall ) || abs( fall[2] - point[2] ) > 185 )
					continue;
				shell = self marker( id, fall, life );
				shell playsound( "exp_airstrike_bomb" );
				playfx( level.mortareffect, fall );
				maps\mp\bots\_bw_field::blast( self, fall, 182, 198, shell, "artillery_mp" );
				self notify( "bw_impact", id, fall );
				wait 0.35;
				shell delete();
			}
			wait 0.9;
		}
		return;
	}
	axis = anglestoforward( (0,yaw,0) );
	for ( j = -5; j <= 5 && self.team == team; j++ )
	{
		point = surface( points[0] + axis * ( j * 108 ) );
		if ( !isdefined( point ) || abs( point[2] - points[0][2] ) > 230 )
			continue;
		fire = self marker( id, point, life );
		fire thread burn();
		self notify( "bw_impact", id, point );
		wait 0.11;
	}
}

burn()
{
	level endon( "game_ended" );
	self playsound( "exp_airstrike_bomb" );
	maps\mp\bots\_bw_field::blast( self.owner, self.origin, 132, 155, self, "artillery_mp" );
	playfxontag( level.bw_flame, self, "tag_origin" );
	for ( t = 0; t < 34 && maps\mp\bots\_bw_field::hasOwner( self ); t++ )
	{
		wait 0.25;
		if ( !maps\mp\bots\_bw_field::hasOwner( self ) )
			break;
		foreach ( target in level.players )
		{
			if ( !maps\mp\bots\_bw_field::hostile( self.owner, target ) || distancesquared( target.origin, self.origin ) > 115 * 115 ||
				( isdefined( target.bw_fire_until ) && target.bw_fire_until > gettime() ) )
				continue;
			body = target.origin + (0,0,28);
			if ( !bullettracepassed( self.origin, body, false, self ) )
				continue;
			target.bw_fire_until = gettime() + 210;
			target thread [[ level.callbackplayerdamage ]]( self, self.owner, 21, 0, "MOD_EXPLOSIVE", "artillery_mp",
				body, vectornormalize( body - self.origin ), "none", 0 );
			self.owner notify( "bw_contact", self.bw_type, target getentitynumber() );
		}
	}
	self delete();
}

guardian( id )
{
	site = self maps\mp\bots\_bw_field::site( false );
	if ( !isdefined( site ) )
	{
		if ( !self istestclient() )
			self iprintln( "Find clear, level ground ahead." );
		return false;
	}
	yaw = ( self getplayerangles() )[1];
	if ( self istestclient() && self is_bot() )
	{
		if ( isdefined( self.bot.last_visual_at ) && isdefined( self.bot.last_visual_pos ) && gettime() - self.bot.last_visual_at < 4400 &&
			bullettracepassed( site + (0,0,33), self.bot.last_visual_pos + (0,0,30), false, self ) )
			yaw = ( vectortoangles( self.bot.last_visual_pos - site ) )[1];
		else
			yaw = openArc( site, yaw, self );
	}
	unit = self maps\mp\bots\_bw_field::create( id, site, yaw, "bw_guardian", 385, 55 );
	if ( level.bw_localAudio )
	{
		unit playsound( "bw_f_pulse" );
		unit maps\mp\bots\_bw_sound::motor( "bw_m_guardian" );
	}
	else
		unit maps\mp\bots\_bw_sound::motor( "bw_pulse" );
	unit thread heat();
	return true;
}

openArc( site, yaw, owner )
{
	eye = site + (0,0,30);
	best = -1;
	choice = yaw;
	for ( i = -3; i <= 3; i++ )
	{
		axis = anglestoforward( (0,yaw + i * 31,0) );
		cast = bullettrace( eye, eye + axis * 690, false, owner );
		value = cast["fraction"] - abs( i ) * 0.085;
		if ( value > best )
		{
			best = value;
			choice = yaw + i * 31;
		}
	}
	return choice;
}

heat()
{
	self endon( "bw_removed" );
	wait 0.65;
	axis = anglestoforward( self.angles );
	eye = self.origin + (0,0,31) + axis * 8;
	sounding = false;
	while ( maps\mp\bots\_bw_field::hasOwner( self ) && !level.gameEnded )
	{
		hit = false;
		foreach ( target in level.players )
		{
			if ( !maps\mp\bots\_bw_field::hostile( self.owner, target ) ||
				( isdefined( target.spawntime ) && gettime() - target.spawntime < 3000 ) )
				continue;
			body = target.origin + (0,0,31);
			range = distance( body, eye );
			if ( range > 690 || vectordot( vectornormalize( body - eye ), axis ) < 0.89 ||
				!bullettracepassed( eye, body, false, self ) )
				continue;
			hit = true;
			if ( isdefined( target.bw_heated ) && target.bw_heated > gettime() )
				continue;
			target.bw_heated = gettime() + 230;
			power = 7;
			if ( range < 335 )
				power = 14;
			target shellshock( "concussion_grenade_mp", 0.34 );
			target thread [[ level.callbackplayerdamage ]]( self, self.owner, power, 0, "MOD_EXPLOSIVE",
				"sentry_minigun_mp", body, axis, "none", 0 );
			self.owner notify( "bw_contact", self.bw_type, target getentitynumber() );
		}
		if ( hit && !sounding )
			self playsound( "sentry_gun_beep" );
		sounding = hit;
		wait 0.25;
	}
}

// A single drone must be thrown through a clear lane. Swarm arrives
// overhead in staggered flights and can be called from cover.
hunters( id )
{
	if ( id == "swarm" )
	{
		if ( isdefined( level.bw_swarm_until ) && level.bw_swarm_until > gettime() )
		{
			if ( !self istestclient() )
				self iprintln( &"MP_AIR_SPACE_TOO_CROWDED" );
			return false;
		}
		level.bw_swarm_until = gettime() + 20500;
		self thread swarm( self.bw_using.life, self.team );
		return true;
	}
	angles = self getplayerangles();
	heading = anglestoforward( ( -32, angles[1], 0 ) );
	eye = self geteye();
	if ( !bullettracepassed( eye, eye + heading * 220, true, self ) ||
		!maps\mp\bots\_bw_field::sky( eye + heading * 190 ) )
	{
		if ( !self istestclient() )
			self iprintln( "Face open sky to launch." );
		return false;
	}
	self launch( id, self.bw_using.life, eye + heading * 38, heading );
	return true;
}

swarm( life, team )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	center = maps\mp\bots\_bw_air::reaperOrigin( self.origin );
	yaw = randomint( 360 );
	for ( i = 0; i < 12 && self.team == team && !self isEMPed(); i++ )
	{
		axis = anglestoforward( (0,yaw + 137 * i,0) );
		start = center - axis * randomintrange( 650, 1440 ) - (0,0,randomint(170));
		if ( !bullettracepassed( start, center, false, undefined ) )
			start = center;
		self launch( "swarm", life, start, axis );
		wait 1.35;
	}
}

launch( id, life, start, heading )
{
	unit = self maps\mp\bots\_bw_field::create( id, start, ( vectortoangles( heading ) )[1], "bw_hunter", 55, 13 );
	unit.lifeId = life;
	unit.angles = vectortoangles( heading );
	if ( level.bw_localAudio )
	{
		if ( id == "hunter" )
			unit playsound( "bw_f_launch" );
		unit maps\mp\bots\_bw_sound::motor( "bw_m_hunter" );
	}
	else
	{
		unit playsound( "sentry_gun_beep" );
		unit maps\mp\bots\_bw_sound::motor( "bw_glide" );
	}
	unit thread hunt( heading );
	self notify( "bw_launched", id, unit getentitynumber() );
}

acquire( eye )
{
	best = 3350;
	choice = undefined;
	foreach ( other in level.players )
	{
		if ( !maps\mp\bots\_bw_field::hostile( self.owner, other ) || other _hasperk( "specialty_coldblooded" ) ||
			( isdefined( other.spawntime ) && gettime() - other.spawntime < 3200 ) ||
			( isdefined( other.bw_reserved ) && other.bw_reserved > gettime() ) )
			continue;
		pos = other.origin + (0,0,29);
		dist = distance( eye, pos );
		if ( dist >= best || !SmokeTrace( eye, pos, level.smokeradius ) || !bullettracepassed( eye, pos, false, self ) )
			continue;
		best = dist;
		choice = other;
	}
	return choice;
}

hunt( heading )
{
	self endon( "bw_removed" );
	center = maps\mp\bots\_bw_air::reaperOrigin( self.origin );
	target = undefined;
	nextScan = 0;
	if ( self.bw_type == "hunter" )
		nextScan = 17;
	for ( tick = 0; tick < 240 && !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ); tick++ )
	{
		pos = self.origin;
		if ( isdefined( target ) && ( !maps\mp\bots\_bw_field::hostile( self.owner, target ) ||
			!SmokeTrace( pos, target geteye(), level.smokeradius ) || !bullettracepassed( pos, target geteye(), false, self ) ) )
			target = undefined;
		if ( !isdefined( target ) && tick >= nextScan )
		{
			nextScan = tick + 5;
			target = self acquire( pos );
			if ( isdefined( target ) )
			{
				target.bw_reserved = gettime() + 2750;
				self.owner notify( "bw_lock", self.bw_type, target getentitynumber() );
			}
		}
		aim = undefined;
		step = 33;
		if ( isdefined( target ) )
		{
			aim = target.origin + (0,0,28);
			delta = distance( pos, aim );
			heading = vectornormalize( vectornormalize( aim - pos ) + heading * 0.53 );
			step = 63;
			if ( delta < step )
				step = delta + 3;
		}
		else if ( tick >= 17 || self.bw_type == "swarm" )
		{
			orbit = center + anglestoforward( (0,tick * 2.7 + self getentitynumber() * 37,0) ) * 650 - (0,0,270);
			heading = vectornormalize( heading + vectornormalize( orbit - pos ) * 0.18 );
		}
		next = pos + heading * step;
		cast = bullettrace( pos, next, true, self );
		if ( cast["fraction"] < 1 || ( isdefined( target ) && distance( next, aim ) < 26 ) )
		{
			if ( cast["surfacetype"] != "sky" )
			{
				hit = cast["position"] - heading * 5;
				self playsound( "exp_airstrike_bomb" );
				maps\mp\bots\_bw_field::blast( self.owner, hit, 148, 214, self, "artillery_mp" );
				self.owner notify( "bw_impact", self.bw_type, hit );
			}
			break;
		}
		self.angles = vectortoangles( heading );
		self moveto( next, 0.05 );
		wait 0.05;
	}
	self maps\mp\bots\_bw_field::dispose( false );
}
