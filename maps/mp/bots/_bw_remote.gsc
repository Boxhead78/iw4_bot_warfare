// First-person remote equipment. Link only the weapon view. The operator
// stays where the device was activated and can still be killed normally.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	scripts\mp\bw_strikes::register( "reaper", "assault", 9, "Reaper", "Guide air-to-ground missiles", "", ::start );
	scripts\mp\bw_strikes::register( "assaultdrone", "assault", 10, "Assault Drone", "Drive and fire a ground unit", "", ::start );
	scripts\mp\bw_strikes::register( "recon", "support", 10, "Recon Drone", "Fly and mark visible enemies", "", ::start );
	scripts\mp\bw_strikes::register( "remote", "support", 12, "Remote Sentry", "Control a stationary turret", "", ::start );
	precachemodel( "tag_origin" );
	precachemodel( "sentry_minigun" );
	precachemodel( "prop_remotecontrol" );
	precachemodel( "vehicle_uav_static_mp" );
}

watchButton( command, event, key, value )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self notifyonplayercommand( event, command );
	for ( ;; )
	{
		self waittill( event );
		if ( !isdefined( self.bw_remote ) )
			continue;
		self.bw_remote.keys[key] = value;
		if ( key == "fire" && value )
			self.bw_remote.pressed = true;
	}
}

buttons()
{
	if ( isdefined( self.bw_bound ) )
		return;
	self.bw_bound = true;
	self thread watchButton( "+forward", "bw_go", "go", 1 );
	self thread watchButton( "-forward", "bw_stop", "go", 0 );
	self thread watchButton( "+back", "bw_backpedal", "back", 1 );
	self thread watchButton( "-back", "bw_brake", "back", 0 );
	self thread watchButton( "+attack", "bw_trigger", "fire", 1 );
	self thread watchButton( "-attack", "bw_lift", "fire", 0 );
	self thread watchButton( "+melee", "bw_cancel", "cancel", 1 );
}

start( id )
{
	if ( isdefined( self.bw_remote ) || self isUsingRemote() || self inLastStand() || self isonladder() ||
		self ismantling() || isdefined( self.bw_armor ) && self.bw_armor != "vest" )
		return false;
	angles = self getplayerangles();
	base = self.origin;
	health = 400;
	duration = 42;
	height = 54;
	model = "sentry_minigun";
	if ( id == "reaper" )
	{
		model = "vehicle_uav_static_mp";
		health = 700;
		height = -96;
		duration = 39;
		if ( isdefined( level.mapCenter ) )
			base = level.mapCenter;
		base += (0,0,1800);
	}
	else
	{
		base = self maps\mp\bots\_bw_field::site( false );
		if ( !isdefined( base ) )
		{
			if ( !self istestclient() )
				self iprintln( "Face clear ground to deploy." );
			return false;
		}
		if ( id == "recon" )
		{
			model = "prop_remotecontrol";
			health = 145;
			height = 11;
			base += (0,0,45);
			duration = 47;
		}
		if ( id == "assaultdrone" )
		{
			model = "sentry_minigun_folded";
			health = 525;
			height = 41;
		}
		if ( !bullettracepassed( base + (0,0,4), base + (0,0,height + 8), false, self ) )
			return false;
	}

	unit = self maps\mp\bots\_bw_field::create( id, base, angles[1], model, health, duration );
	session = spawnstruct();
	session.unit = unit;
	session.user = self;
	session.body = self.origin;
	session.life = self.pers["deaths"];
	session.oldAngles = angles;
	session.oldWeapon = self getcurrentweapon();
	session.mode = "bw_" + id;
	session.id = id;
	session.height = height;
	session.keys = [];
	session.keys["go"] = 0;
	session.keys["back"] = 0;
	session.keys["fire"] = 0;
	session.keys["cancel"] = 0;
	session.pressed = false;
	session.burst = 0;
	session.rounds = 12;
	session.nextFire = gettime() + 850;
	session.nextScan = 0;
	session.nextMove = 0;
	session.nextRoute = 0;
	session.recent = [];
	session.turn = 0;
	session.heading = ( 0, angles[1], 0 );
	if ( id == "reaper" )
		session.heading = ( 61, angles[1], 0 );
	session.eye = base + ( 0, 0, height );
	session.camera = spawn( "script_model", session.eye );
	session.camera setmodel( "tag_origin" );
	session.camera.angles = (0,0,0);
	session.bot = self istestclient() && self is_bot();
	session.hud = [];
	unit.bw_session = session;
	self.bw_remote = session;

	if ( session.bot )
	{
		session.frozen = self BotIsFrozen();
		self BotFreezeControls( true );
	}
	else
	{
		self buttons();
		self interface( session );
	}
	self setUsingRemote( session.mode );
	self freezecontrolsallowlook( 1 );
	self setmovespeedscale( 0 );
	self playerlinkweaponviewtodelta( session.camera, "tag_origin", 1, 180, 180, 85, 85, true );
	self setplayerangles( session.heading );
	self notify( "bw_remote", "start", id );
	level thread control( session );
	return true;
}

piece( s, x, y, anchor )
{
	hud = newclienthudelem( self );
	hud.alignx = "center";
	hud.aligny = "middle";
	hud.horzalign = "center";
	hud.vertalign = anchor;
	hud.x = x;
	hud.y = y;
	hud.font = "objective";
	hud.fontscale = 1.4;
	hud.color = ( 0.81, 0.98, 0.83 );
	hud.hidewheninmenu = true;
	hud.archived = false;
	s.hud[s.hud.size] = hud;
	return hud;
}

interface( s )
{
	a = self piece( s, 0, 0, "middle" );
	a setshader( "white", 13, 1 );
	b = self piece( s, 0, 0, "middle" );
	b setshader( "white", 1, 13 );
	label = self piece( s, 0, -72, "bottom" );
	label settext( level.bw_defs[s.id].label );
	prompt = self piece( s, 0, -54, "bottom" );
	keys = "[{+attack}] Fire";
	if ( s.id == "recon" )
		keys = "[{+attack}] Mark";
	if ( s.id == "recon" || s.id == "assaultdrone" )
		keys += "     [{+forward}] [{+back}] Move";
	prompt settext( keys + "     [{+melee}] Exit" );
	timer = self piece( s, 87, -72, "bottom" );
	timer settimer( ( s.unit.bw_expires - gettime() ) / 1000 );
	s.status = self piece( s, -87, -72, "bottom" );
	s.status setvalue( s.unit.bw_hp );
	if ( s.id == "reaper" )
		s.status setvalue( s.rounds );
}

active( s )
{
	return !level.gameEnded && !isdefined( s.closed ) && isdefined( s.unit ) &&
		maps\mp\bots\_bw_field::hasOwner( s.unit ) && isdefined( s.user ) &&
		isReallyAlive( s.user ) && s.user.sessionstate == "playing" && s.user.pers["deaths"] == s.life &&
		isdefined( s.user.usingRemote ) && s.user.usingRemote == s.mode && !s.user isEMPed() &&
		!s.user inLastStand() && !s.keys["cancel"] && !isdefined( s.user.bw_panel );
}

release( s )
{
	if ( isdefined( s.closed ) )
		return;
	s.closed = true;
	foreach ( h in s.hud )
	{
		if ( isdefined( h ) )
			h destroy();
	}
	if ( isdefined( s.user ) )
	{
		player = s.user;
		player.bw_remote = undefined;
		player freezecontrolsallowlook( 0 );
		if ( isdefined( player.usingRemote ) && player.usingRemote == s.mode )
		{
			player unlink();
			player clearUsingRemote();
		}
		if ( s.bot && isdefined( player.bot ) )
			player BotFreezeControls( s.frozen );
		if ( isReallyAlive( player ) && player.pers["deaths"] == s.life )
		{
			if ( s.bot )
				player BotBuiltinBotAngles( s.oldAngles );
			else
				player setplayerangles( s.oldAngles );
			player maps\mp\gametypes\_weapons::updateMoveSpeedScale( "primary" );
			if ( s.oldWeapon != "none" && player hasweapon( s.oldWeapon ) )
				player switchtoweapon( s.oldWeapon );
		}
		player notify( "bw_remote", "release", s.id );
	}
	if ( isdefined( s.camera ) )
		s.camera delete();
}

control( s )
{
	while ( active( s ) )
	{
		now = gettime();
		if ( s.bot )
			autopilot( s, now );
		else
			s.heading = s.user getplayerangles();
		if ( s.id == "recon" || s.id == "assaultdrone" )
			drive( s, now );
		if ( s.id != "reaper" )
			s.unit.angles = ( 0, s.heading[1], 0 );
		if ( s.rounds && ( s.pressed || s.keys["fire"] ) && now >= s.nextFire )
			shoot( s, now );
		s.pressed = false;
		if ( isdefined( s.status ) )
		{
			if ( s.id == "reaper" )
				s.status setvalue( s.rounds );
			else
				s.status setvalue( s.unit.bw_hp );
		}
		if ( !s.rounds && now >= s.nextFire )
			break;
		wait 0.05;
	}
	release( s );
	if ( isdefined( s.unit ) )
		s.unit maps\mp\bots\_bw_field::dispose( false );
}

drive( s, now )
{
	if ( now < s.nextMove )
		return;
	s.nextMove = now + 100;
	throttle = s.keys["go"] - s.keys["back"];
	if ( !throttle )
		return;
	direction = anglestoforward( s.heading );
	unit = s.unit;
	start = unit.origin;
	if ( s.id == "assaultdrone" )
	{
		direction = anglestoforward( ( 0, s.heading[1], 0 ) );
		goal = start + direction * ( throttle * 17 );
		hit = maps\mp\bots\_bw_field::floorPoint( goal + (0,0,20), unit );
		if ( !isdefined( hit ) || abs( hit[2] - start[2] ) > 13 )
		{
			s.turn = now + 650;
			return;
		}
		goal = hit;
	}
	else
	{
		goal = start + direction * ( throttle * 25 );
		if ( goal[2] < s.body[2] - 720 || goal[2] > s.body[2] + 800 )
			return;
	}
	if ( distancesquared( goal, s.body ) > 14400000 )
	{
		s.turn = now + 880;
		return;
	}
	side = anglestoforward( ( 0, s.heading[1] + 90, 0 ) );
	for ( i = -1; i <= 1; i++ )
	{
		delta = side * ( i * 12 ) + (0,0,14);
		if ( s.id == "recon" )
			delta = side * ( i * 9 );
		if ( !bullettracepassed( start + delta, goal + delta + direction * ( throttle * 11 ), true, unit ) )
		{
			s.turn = now + 550;
			return;
		}
	}
	eye = goal + ( 0, 0, s.height );
	if ( !bullettracepassed( s.eye, eye, true, unit ) || !bullettracepassed( goal, eye + (0,0,4), false, unit ) )
		return;
	unit moveto( goal, 0.1 );
	s.camera moveto( eye, 0.1 );
	s.eye = eye;
}

// Scout junctions on the same local route graph as infantry. Use only a
// visible leg and reject steps that a ground unit cannot climb. Memory
// discourages cycling between two adjacent nodes.
patrol( s, now )
{
	if ( s.turn > now || !isdefined( level.waypoints ) || !level.waypoints.size )
		return false;
	if ( isdefined( s.leg ) && distancesquared( s.unit.origin, s.leg ) < 4096 )
	{
		s.leg = undefined;
		s.nextRoute = 0;
	}
	if ( s.nextRoute <= now )
	{
		s.nextRoute = now + 1050;
		s.leg = undefined;
		index = getNearestWaypoint( s.unit.origin );
		if ( !isdefined( index ) || !isdefined( level.waypoints[index] ) )
			return false;
		node = level.waypoints[index];
		s.recent[index] = now + 6500;
		best = -10000;
		front = anglestoforward( ( 0, s.heading[1], 0 ) );
		foreach ( child in node.children )
		{
			if ( !isdefined( level.waypoints[child] ) )
				continue;
			wp = level.waypoints[child];
			point = wp.origin + (0,0,3);
			if ( s.id == "recon" )
				point += (0,0,123);
			else if ( abs( point[2] - s.unit.origin[2] ) > 45 )
				continue;
			delta = point - s.unit.origin;
			if ( length( delta ) < 48 || !bullettracepassed( s.eye, point + (0,0,s.height), false, s.unit ) )
				continue;
			score = vectordot( front, vectornormalize( delta ) ) * 150 + wp.children.size * 11 + randomint( 45 );
			if ( isdefined( s.recent[child] ) && s.recent[child] > now )
				score -= 250;
			if ( score > best )
			{
				s.leg = point;
				best = score;
			}
		}
	}
	if ( !isdefined( s.leg ) )
		return false;
	facing = vectortoangles( s.leg - s.unit.origin );
	pitch = 4;
	if ( s.id == "recon" )
		pitch = max( -34, min( 30, angleclamp180( facing[0] ) ) );
	yaw = angleclamp180( facing[1] - s.heading[1] );
	s.heading = ( pitch, angleclamp180( s.heading[1] + max( -6, min( 6, yaw ) ) ), 0 );
	if ( abs( yaw ) < 42 )
		s.keys["go"] = 1;
	return true;
}

autopilot( s, now )
{
	s.keys["fire"] = 0;
	s.keys["go"] = 0;
	unit = s.unit;
	if ( now >= s.nextScan )
	{
		s.nextScan = now + 300;
		focus = undefined;
		best = 6250000;
		if ( s.id == "reaper" )
			best = 25000000;
		foreach ( other in level.players )
		{
			if ( !maps\mp\bots\_bw_field::hostile( s.user, other ) || other _hasperk( "specialty_coldblooded" ) ||
				( isdefined( other.spawntime ) && now - other.spawntime < 4000 ) ||
				( s.id == "recon" && isdefined( other.bw_mark ) && other.bw_mark > now ) )
				continue;
			point = other geteye();
			dist = distancesquared( s.eye, point );
			if ( dist > best || vectordot( anglestoforward( s.heading ), vectornormalize( point - s.eye ) ) < 0.44 ||
				!bullettracepassed( s.eye, point, false, unit ) )
				continue;
			focus = other;
			best = dist;
		}
		if ( !isdefined( s.focus ) || !isdefined( focus ) || s.focus != focus )
			s.react = now + randomintrange( 240, 560 );
		s.focus = focus;
	}

	if ( !isdefined( s.focus ) || !maps\mp\bots\_bw_field::hostile( s.user, s.focus ) ||
		!bullettracepassed( s.eye, s.focus geteye(), false, unit ) )
	{
		if ( ( s.id == "assaultdrone" || s.id == "recon" ) && patrol( s, now ) )
		{
			s.user BotBuiltinBotAngles( s.heading );
			return;
		}
		turn = 2.4;
		pitch = 4;
		if ( s.id == "reaper" )
			pitch = 56;
		if ( s.id == "recon" && unit.origin[2] < s.body[2] + 165 )
			pitch = -22;
		if ( s.turn > now )
			turn = 8.5;
		else
			s.keys["go"] = 1;
		s.heading = ( pitch, angleclamp180( s.heading[1] + turn ), 0 );
	}
	else
	{
		aim = s.focus geteye() - ( 0, 0, 11 );
		if ( s.id == "reaper" )
			aim = s.focus.origin;
		goal = vectortoangles( aim - s.eye );
		error = ( angleclamp180( goal[0] - s.heading[0] ), angleclamp180( goal[1] - s.heading[1] ), 0 );
		if ( length( error ) > 5.2 )
			error = vectornormalize( error ) * 5.2;
		s.heading += error;
		if ( now >= s.react && length( error ) < 2 )
			s.keys["fire"] = 1;
	}
	s.user BotBuiltinBotAngles( s.heading );
}

shoot( s, now )
{
	unit = s.unit;
	forward = anglestoforward( s.heading );
	eye = s.camera.origin;
	if ( s.id == "reaper" )
	{
		s.nextFire = now + 300;
		if ( forward[2] > -0.15 || s.rounds < 1 )
			return;
		cast = bullettrace( eye, eye + forward * 10000, true, unit );
		if ( cast["fraction"] >= 1 || cast["surfacetype"] == "sky" )
			return;
		rocket = spawn( "script_model", eye );
		rocket setmodel( "projectile_stinger_missile" );
		rocket.lifeId = unit.lifeId;
		rocket thread guidance( s, forward, cast["position"] );
		s.rounds--;
		s.nextFire = now + 2400;
		s.user notify( "bw_remote", "missile", s.rounds );
		return;
	}
	if ( s.id == "recon" )
	{
		s.nextFire = now + 275;
		cast = bullettrace( eye, eye + forward * 2100, true, unit );
		target = cast["entity"];
		if ( !isdefined( target ) || !isplayer( target ) || !maps\mp\bots\_bw_field::hostile( s.user, target ) ||
			target _hasperk( "specialty_coldblooded" ) || ( isdefined( target.bw_mark ) && target.bw_mark > now ) )
			return;
		target.bw_mark = now + 5500;
		target shellshock( "concussion_grenade_mp", 0.45 );
		s.user maps\mp\bots\_bw_intel::report( target, false, 5000 );
		s.user notify( "bw_tagged", target getentitynumber(), s.id );
		s.user playlocalsound( "sentry_gun_beep" );
		s.nextFire = now + 900;
		return;
	}

	spread = 0.006;
	if ( s.bot )
		spread = 0.018;
	offset = ( randomfloatrange( 0 - spread, spread ), randomfloatrange( 0 - spread, spread ), randomfloatrange( 0 - spread, spread ) );
	unit maps\mp\bots\_bw_field::fireRound( eye, vectornormalize( forward + offset ), 2700, "sentry_minigun_mp", 25 );
	s.nextFire = now + 98;
	s.burst++;
	if ( s.burst >= 18 )
	{
		unit playsound( "sentry_gun_beep" );
		s.nextFire = now + 1300;
		s.burst = 0;
	}
}

// The native Predator accelerates only under ControlsLinkTo, which would
// take the player out of the aircraft. Steer an independent physical model
// toward the reticle instead. Trace every step to stop on roofs and walls.
guidance( s, forward, aim )
{
	owner = s.user;
	team = owner.team;
	for ( i = 0; i < 88; i++ )
	{
		if ( level.gameEnded || !isdefined( owner ) || owner.team != team )
			break;
		if ( active( s ) && i % 2 == 0 )
		{
			look = anglestoforward( s.heading );
			cast = bullettrace( s.camera.origin, s.camera.origin + look * 10000, true, s.unit );
			if ( cast["fraction"] < 1 && look[2] < -0.15 && cast["position"][2] < self.origin[2] )
				aim = cast["position"];
		}
		steer = vectornormalize( aim - self.origin );
		forward = vectornormalize( forward * 0.86 + steer * 0.14 );
		if ( distance( aim, self.origin ) < 110 )
			forward = steer;
		self.angles = vectortoangles( forward );
		speed = 95;
		if ( i < 10 )
			speed = 35 + 6 * i;
		next = self.origin + forward * speed;
		hit = bullettrace( self.origin, next, true, self );
		impact = hit["position"];
		self moveto( impact, 0.05 );
		wait 0.05;
		if ( hit["fraction"] < 1 && isdefined( owner ) && owner.team == team && !level.gameEnded )
		{
			if ( hit["surfacetype"] != "sky" )
			{
				self playsound( "sentry_explode" );
				maps\mp\bots\_bw_field::blast( owner, impact - forward * 6, 285, 290, self, "remotemissile_projectile_mp" );
				owner notify( "bw_remote", "impact", i );
			}
			break;
		}
	}
	self delete();
}
