// First-person remote equipment. Link only the weapon view. The operator
// stays where the device was activated and can still be killed normally.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	setupSight();
	scripts\mp\bw_strikes::register( "reaper", "assault", 9, "Reaper", "Guide air-to-ground missiles", "", ::start );
	scripts\mp\bw_strikes::register( "assaultdrone", "assault", 10, "Assault Drone", "Drive and fire a ground unit", "", ::start );
	scripts\mp\bw_strikes::register( "recon", "support", 10, "Recon Drone", "Fly and mark visible enemies", "", ::start );
	scripts\mp\bw_strikes::register( "remote", "support", 12, "Remote Sentry", "Control a stationary turret", "", ::start );
	scripts\mp\bw_strikes::register( "rcxd", "assault", 3, "RC-XD", "Drive and detonate a remote car", "", ::start );
	scripts\mp\bw_strikes::register( "hellstorm", "assault", 6, "Hellstorm Missile", "Guide a missile or split its payload", "", ::start );
	scripts\mp\bw_strikes::register( "valkyrie", "assault", 7, "Valkyrie Rockets", "Steer two ground-launched rockets", "", ::start );
	scripts\mp\bw_strikes::register( "dragonfire", "assault", 8, "Dragonfire", "Pilot an armed quadrotor", "", ::start );
	scripts\mp\bw_strikes::register( "gunship", "assault", 13, "Gunship", "Pilot a gunship with rockets and cannon", "", ::start );
	precachemodel( "bw_rcxd" );
	precachemodel( "bw_dragon" );
	precachempanim( "bw_dragon_spin" );
	foreach ( motion in strtok( "drive,reverse,stop", "," ) )
	{
		precachempanim( "bw_rcxd_" + motion );
		precachempanim( "bw_rover_" + motion );
	}
	precachemodel( "tag_origin" );
	precachemodel( "bw_operator_eye" );
	precachemodel( "projectile_hellfire_missile" );
	level.bw_rocketTrail = loadfx( "smoke/smoke_geotrail_hellfire" );
	precachemodel( "sentry_minigun" );
	precachemodel( "bw_scout" );
	precacheshader( "remotemissile_target_hostile" );
	precachempanim( "bw_scout_spin" );
	precachemodel( "bw_rover" );
	precachemodel( "vehicle_uav_static_mp" );
}

// A masked script model assigns visibility per client slot. Players can
// connect for the first time in a slot that was empty when the pilot took over.
joined()
{
	foreach ( pilot in level.players )
	{
		if ( pilot == self || !isdefined( pilot.bw_remote ) )
			continue;
		s = pilot.bw_remote;
		if ( isdefined( s.internal ) && isdefined( s.unit ) && !isdefined( s.closed ) )
			s.unit showtoplayer( self );
	}
}

needsCover( id )
{
	return id == "recon" || id == "assaultdrone" || id == "reaper" || id == "remote" ||
		id == "gunship" || id == "dragonfire" || id == "valkyrie" || id == "hellstorm" || id == "rcxd";
}

mobile( id )
{
	return id == "recon" || id == "assaultdrone" || id == "dragonfire" || id == "rcxd";
}

guided( id )
{
	return id == "valkyrie" || id == "hellstorm";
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
		if ( key == "alt" && value )
			self.bw_remote.altPressed = true;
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
	self thread watchButton( "+moveleft", "bw_port", "left", 1 );
	self thread watchButton( "-moveleft", "bw_port_off", "left", 0 );
	self thread watchButton( "+moveright", "bw_starboard", "right", 1 );
	self thread watchButton( "-moveright", "bw_starboard_off", "right", 0 );
	self thread watchButton( "+speed_throw", "bw_alt", "alt", 1 );
	self thread watchButton( "-speed_throw", "bw_alt_off", "alt", 0 );
	self thread watchButton( "+toggleads_throw", "bw_toggle", "alt", 1 );
	self thread watchButton( "-toggleads_throw", "bw_toggle_off", "alt", 0 );
	self thread watchButton( "+melee", "bw_cancel", "cancel", 1 );
}

start( id )
{
	return self takeControl( id, undefined );
}

takeControl( id, launcher )
{
	if ( isdefined( self.bw_remote ) || self isUsingRemote() || self inLastStand() || self isonladder() ||
		self ismantling() || isdefined( self.bw_armor ) && self.bw_armor != "vest" )
		return false;
	if ( id == "valkyrie" && level.bw_hasLauncher && !isdefined( launcher ) )
		return self maps\mp\bots\_bw_ordnance::issue( id );
	angles = self getplayerangles();
	base = self.origin;
	path = undefined;
	health = 400;
	duration = 42;
	height = 54;
	model = "sentry_minigun";
	if ( id == "gunship" || id == "reaper" || id == "hellstorm" )
	{
		model = "vehicle_uav_static_mp";
		health = 700;
		height = -96;
		duration = 39;
		base = maps\mp\bots\_bw_air::reaperOrigin( base );
		if ( id == "hellstorm" )
		{
			path = maps\mp\bots\_bw_guided::approach( self.origin, angles );
			if ( !isdefined( path ) )
				return false;
			base = path.start;
			model = "projectile_stinger_missile";
			height = 0;
			duration = 14;
		}
		if ( id == "gunship" )
		{
			duration = 37;
			height = -160;
			base -= (0,0,240);
		}
	}
	else if ( id == "valkyrie" )
	{
		base = self maps\mp\bots\_bw_guided::launchSpot( angles );
		if ( !isdefined( base ) )
		{
			if ( !self istestclient() )
				self iprintln( "Face an open launch path." );
			return false;
		}
		model = "projectile_stinger_missile";
		height = 0;
		duration = 23;
		if ( isdefined( launcher ) )
		{
			model = "projectile_javelin_missile";
			duration = 20;
		}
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
			model = "bw_scout";
			health = 145;
			height = -6;
			base += (0,0,45);
			if ( !bullettracepassed( base - (0,0,42), base + (0,0,11), true, self ) )
				return false;
			duration = 47;
		}
		if ( id == "dragonfire" )
		{
			model = "bw_dragon";
			health = 160;
			height = -9;
			base += (0,0,53);
			if ( !bullettracepassed( base - (0,0,50), base + (0,0,14), true, self ) )
				return false;
			duration = 36;
		}
		if ( id == "rcxd" )
		{
			model = "bw_rcxd";
			health = 80;
			duration = 29;
			height = 12;
			base -= (0,0,1.75);
		}
		if ( id == "assaultdrone" )
		{
			model = "bw_rover";
			health = 525;
			height = 25;
			base -= (0,0,1.75);
		}
		if ( !bullettracepassed( base + (0,0,4), base + (0,0,height + 8), false, self ) )
			return false;
	}

	if ( id == "gunship" )
		unit = self maps\mp\bots\_bw_air::gunship( base, angles[1], duration );
	else
		unit = self maps\mp\bots\_bw_field::create( id, base, angles[1], model, health, duration );
	if ( !isdefined( unit ) )
		return false;
	if ( id == "rcxd" )
	{
		unit maps\mp\bots\_bw_patrol::initRoute( self getentitynumber() % 3 );
		unit wheels( 0 );
	}
	else if ( id == "assaultdrone" )
		unit wheels( 0 );
	else if ( id == "recon" || id == "dragonfire" )
	{
		if ( id == "recon" )
			unit scriptmodelplayanim( "bw_scout_spin" );
		else
			unit scriptmodelplayanim( "bw_dragon_spin" );
	}
	session = spawnstruct();
	session.unit = unit;
	session.user = self;
	if ( isdefined( launcher ) )
	{
		session.launcher = launcher;
		unit.lifeId = launcher.earned;
		launcher.flying = true;
		// Hold only the remaining reserve. Otherwise IW4 begins a
		// hidden automatic reload while the pilot is still in flight.
		session.reserve = self getweaponammostock( launcher.weapon );
		self setweaponammostock( launcher.weapon, 0 );
	}
	session.feed = spawnstruct();
	session.body = self.origin;
	session.home = base;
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
	session.keys["left"] = 0;
	session.keys["right"] = 0;
	session.keys["alt"] = 0;
	session.nextRocket = gettime() + 1200;
	session.rockets = 8;
	session.pressed = false;
	session.altPressed = false;
	session.burst = 0;
	session.rounds = 12;
	session.nextFire = gettime() + 850;
	session.nextScan = 0;
	session.nextMove = 0;
	session.nextRoute = 0;
	session.recent = [];
	session.turn = 0;
	session.heading = ( 0, angles[1], 0 );
	if ( id == "reaper" || id == "gunship" )
		session.heading = ( 61, angles[1], 0 );
	if ( id == "hellstorm" )
		session.path = path;
	if ( guided( id ) )
		maps\mp\bots\_bw_guided::arm( session, angles );
	session.eye = base + ( 0, 0, height );
	// IW4 resolves the view parent of an archived player by its current
	// entity number. Deleting the socket on exit can restart the map
	// during a death or round replay. Keep one hidden socket per slot
	// for this level, even when the owner disconnects or changes class.
	slot = self getentitynumber();
	if ( !isdefined( level.bw_viewSockets ) )
		level.bw_viewSockets = [];
	session.camera = level.bw_viewSockets[slot];
	if ( !isdefined( session.camera ) )
	{
		session.camera = spawn( "script_model", session.eye );
		session.camera setmodel( "bw_operator_eye" );
		session.camera hide();
		session.camera notsolid();
		level.bw_viewSockets[slot] = session.camera;
	}
	else
		session.camera.origin = session.eye;
	session.camera.angles = (0,0,0);
	session.bot = self istestclient() && self is_bot();
	session.hud = [];
	unit.bw_session = session;
	self.bw_remote = session;
	// Keep the lens inside its housing. Only the operator should see through it.
	if ( !session.bot && ( id == "recon" || id == "dragonfire" || id == "assaultdrone" || guided( id ) ) )
	{
		session.internal = true;
		unit hide();
		foreach ( viewer in level.players )
		{
			if ( viewer != self )
				unit showtoplayer( viewer );
		}
	}

	unit maps\mp\bots\_bw_sound::remote( session );
	if ( session.bot )
	{
		session.frozen = self BotIsFrozen();
		self BotFreezeControls( true );
	}
	else
	{
		// Use MW2's remote seat so the owner's rifle counter is not displayed while piloting.
		session.loan = !self hasweapon( "heli_remote_mp" );
		if ( session.loan )
			self giveweapon( "heli_remote_mp" );
		self switchtoweapon( "heli_remote_mp" );
		self buttons();
		self interface( session );
	}
	self setUsingRemote( session.mode );
	self freezecontrolsallowlook( 1 );
	self setmovespeedscale( 0 );
	self playerlinkweaponviewtodelta( session.camera, "tag_player", 1, 180, 180, 85, 85, true );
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
	hud.fontscale = 1.55;
	hud.sort = 5;
	hud.color = ( 0.94, 0.98, 0.94 );
	hud.hidewheninmenu = true;
	hud.archived = false;
	s.hud[s.hud.size] = hud;
	return hud;
}

setupSight()
{
	precacheshader( "missilecam_reticle" );
	precacheshader( "ac130_overlay_25mm" );
	precachestring( &"PLATFORM_PREDATOR_MISSILE_AIM" );
	precachestring( &"BW_PILOT_SPLIT" );
	precachestring( &"BW_PILOT_DETONATE" );
	precachestring( &"BW_PILOT_MARK" );
	precachestring( &"BW_PILOT_FIRE" );
	precachestring( &"BW_PILOT_BOOST" );
	precachestring( &"BW_PILOT_ROCKETS" );
	precachestring( &"BW_PILOT_MOVE" );
	precachestring( &"BW_PILOT_EXIT" );
	precachestring( &"BW_PILOT_RESERVE" );
}

readout( s, x, y )
{
	text = self piece( s, x, y, "middle" );
	text.font = "default";
	text.fontscale = 1.44;
	text.color = ( 1, 1, 1 );
	text.alpha = 1;
	return text;
}

interface( s )
{
	if ( s.id != "rcxd" )
	{
		lens = self piece( s, 0, 0, "middle" );
		lens.color = ( 1, 1, 1 );
		lens.alpha = 0.33;
		if ( guided( s.id ) || s.id == "reaper" )
			lens setshader( "missilecam_reticle", 640, 480 );
		else
		{
			// Offset only the dark backing. Keep the actual aim point on the
			// camera axis even against snow, sky and reflective decks.
			shadow = self piece( s, 0.55, 0.55, "middle" );
			shadow.sort = 4;
			shadow.color = ( 0, 0, 0 );
			shadow.alpha = 0.64;
			shadow setshader( "ac130_overlay_25mm", 352, 264 );
			lens.alpha = 1;
			lens setshader( "ac130_overlay_25mm", 352, 264 );
		}
	}
	if ( s.id == "hellstorm" || s.id == "reaper" )
	{
		self visionsetthermalforplayer( "black_bw", 0 );
		self thermalvisionon();
		self visionsetthermalforplayer( game["thermal_vision"], 0.5 );
		s.thermal = true;
	}
	keys = [];
	if ( guided( s.id ) )
		keys[keys.size] = &"PLATFORM_PREDATOR_MISSILE_AIM";
	if ( s.id == "hellstorm" )
		keys[keys.size] = &"BW_PILOT_SPLIT";
	else if ( s.id == "valkyrie" || s.id == "rcxd" )
		keys[keys.size] = &"BW_PILOT_DETONATE";
	else if ( s.id == "recon" )
		keys[keys.size] = &"BW_PILOT_MARK";
	else
		keys[keys.size] = &"BW_PILOT_FIRE";
	if ( s.id == "hellstorm" || isdefined( s.launcher ) )
		keys[keys.size] = &"BW_PILOT_BOOST";
	if ( s.id == "gunship" )
		keys[keys.size] = &"BW_PILOT_ROCKETS";
	if ( mobile( s.id ) || s.id == "gunship" )
		keys[keys.size] = &"BW_PILOT_MOVE";
	keys[keys.size] = &"BW_PILOT_EXIT";
	for ( i = 0; i < keys.size; i++ )
	{
		key = self readout( s, 183, 135 - 19 * ( keys.size - 1 - i ) );
		key.alignx = "left";
		key settext( keys[i] );
	}
	timer = self readout( s, -183, 135 );
	timer.alignx = "right";
	timer.fontscale = 1.58;
	if ( s.id == "hellstorm" )
	{
		s.timer = timer;
		timer settimer( 5.45 );
		return;
	}
	timer settimer( ( s.unit.bw_expires - gettime() ) / 1000 );
	if ( s.id == "reaper" || s.id == "gunship" || s.id == "valkyrie" )
	{
		s.status = self readout( s, -183, 115 );
		s.status.alignx = "right";
		s.status.label = &"BW_PILOT_RESERVE";
		s.status setvalue( s.rounds );
		if ( s.id == "gunship" )
			s.status setvalue( s.rockets );
		if ( isdefined( s.launcher ) )
			s.status setvalue( s.reserve );
	}
}

// Briefly frame the pilot's reticle for a confirmed scan. The server
// sends a sampled position to teammates, never a live entity link.
// Reuse this one HUD slot and let release handle an immediate exit.
confirmMark( s )
{
	if ( s.bot || !isdefined( s.user ) || isdefined( s.closed ) )
		return;
	if ( !isdefined( s.confirmation ) )
	{
		s.confirmation = s.user piece( s, 0, 0, "middle" );
		s.confirmation.sort = 6;
		s.confirmation.color = ( 1, 0.21, 0.13 );
		s.confirmation setshader( "remotemissile_target_hostile", 39, 39 );
	}
	hud = s.confirmation;
	hud.alpha = 1;
	wait 0.35;
	if ( isdefined( hud ) && !isdefined( s.closed ) )
	{
		hud fadeovertime( 0.4 );
		hud.alpha = 0;
	}
}

active( s )
{
	return !level.gameEnded && !isdefined( s.closed ) && isdefined( s.unit ) && gettime() < s.unit.bw_expires &&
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
	s.feed.stopped = gettime();
	maps\mp\bots\_bw_sound::shutdown( s );
	if ( guided( s.id ) )
		maps\mp\bots\_bw_guided::silence( s );
	s.pressed = false;
	foreach ( key in getarraykeys( s.keys ) )
		s.keys[key] = 0;
	foreach ( h in s.hud )
	{
		if ( isdefined( h ) )
			h destroy();
	}
	if ( isdefined( s.user ) )
	{
		player = s.user;
		if ( isdefined( s.thermal ) )
		{
			player thermalvisionoff();
			player visionsetthermalforplayer( game["thermal_vision"], 0 );
		}
		if ( isdefined( s.overlay ) )
			player ThermalVisionFOFOverlayOff();
		player.bw_remote = undefined;
		if ( isdefined( s.loan ) && s.loan && player hasweapon( "heli_remote_mp" ) )
			player takeweapon( "heli_remote_mp" );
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
			if ( isdefined( s.launcher ) && isdefined( player.bw_ordnance ) && player.bw_ordnance == s.launcher )
			{
				s.launcher.flying = undefined;
				if ( s.reserve > 0 && player hasweapon( s.launcher.weapon ) )
				{
					player setweaponammostock( s.launcher.weapon, s.reserve );
					s.oldWeapon = s.launcher.weapon;
				}
				else
					s.oldWeapon = s.launcher.old;
			}
			if ( s.oldWeapon != "none" && player hasweapon( s.oldWeapon ) )
				player switchtoweapon( s.oldWeapon );
		}
		player notify( "bw_remote", "release", s.id );
	}
	s.camera = undefined;
}

control( s )
{
	while ( active( s ) )
	{
		now = gettime();
		if ( !isdefined( s.finished ) )
		{
			if ( s.bot )
				autopilot( s, now );
			else
				s.heading = s.user getplayerangles();
		}
		if ( guided( s.id ) )
		{
			if ( !maps\mp\bots\_bw_guided::step( s, now ) )
			{
				wait 0.05;
				break;
			}
		}
		else
		{
			if ( mobile( s.id ) )
			{
				drive( s, now );
				if ( isdefined( s.engine ) )
					s.engine.origin = s.unit.origin;
			}
			if ( s.id == "gunship" )
				fly( s, now );
			else if ( ( s.id == "rcxd" || s.id == "assaultdrone" ) && isdefined( s.slope ) )
				s.unit.angles = ( s.slope, s.heading[1], 0 );
			else if ( s.id != "reaper" )
				s.unit.angles = ( 0, s.heading[1], 0 );
			if ( s.rounds && ( s.pressed || s.keys["fire"] ) && now >= s.nextFire )
				shoot( s, now );
		}
		s.pressed = false;
		s.altPressed = false;
		if ( isdefined( s.status ) )
		{
			if ( isdefined( s.launcher ) )
				s.status setvalue( s.reserve );
			else if ( s.id == "reaper" || guided( s.id ) )
				s.status setvalue( s.rounds );
			else if ( s.id == "gunship" )
				s.status setvalue( s.rockets );
			else
				s.status setvalue( s.unit.bw_hp );
		}
		if ( !s.rounds && !isdefined( s.finished ) && now >= s.nextFire )
		{
			wait 0.05;
			break;
		}
		wait 0.05;
	}
	release( s );
	if ( !isdefined( s.unit ) )
		return;
	if ( s.id == "gunship" )
		s.unit maps\mp\bots\_bw_air::depart( false );
	else
		s.unit maps\mp\bots\_bw_field::dispose( false );
}

wheels( throttle )
{
	if ( isdefined( self.bw_drive ) && self.bw_drive == throttle )
		return;
	self.bw_drive = throttle;
	clip = "stop";
	if ( throttle > 0 )
		clip = "drive";
	else if ( throttle < 0 )
		clip = "reverse";
	if ( self.bw_type == "assaultdrone" )
	{
		self scriptmodelplayanim( "bw_rover_" + clip );
		return;
	}
	self scriptmodelplayanim( "bw_rcxd_" + clip );
	cue = "bw_rc_idle";
	if ( throttle )
		cue = "bw_rc_motor";
	if ( level.bw_localAudio )
	{
		cue = "bw_m_rc_idle";
		if ( throttle )
			cue = "bw_m_rc_run";
	}
	self maps\mp\bots\_bw_sound::motor( cue );
}

// The player remains vulnerable below. The camera follows the helicopter
// instead of the movement goal. Only the aircraft receives velocity orders.
fly( s, now )
{
	bird = s.unit;
	s.eye = bird.origin + (0,0,s.height);
	s.camera.origin = s.eye;
	if ( now >= s.nextMove )
	{
		s.nextMove = now + 200;
		yaw = s.heading[1];
		bird setgoalyaw( yaw );
		forward = anglestoforward( (0,yaw,0) );
		right = anglestoforward( (0,yaw - 90,0) );
		delta = forward * ( s.keys["go"] - s.keys["back"] ) + right * ( s.keys["right"] - s.keys["left"] );
		if ( s.bot )
			delta = right * 0.65;
		goal = bird.origin + delta * 365;
		if ( distancesquared( goal, s.home ) > 2350 * 2350 )
		{
			if ( s.bot )
				goal = s.home;
			else
				goal = bird.origin;
		}
		if ( !bullettracepassed( bird.origin, goal, false, bird ) ||
			!bullettracepassed( s.eye, goal + (0,0,s.height), false, bird ) )
			goal = bird.origin;
		bird setvehgoalpos( goal, true );
	}
	if ( ( !s.keys["alt"] && !s.altPressed ) || !s.rockets || s.nextRocket > now )
		return;
	look = anglestoforward( s.heading );
	if ( look[2] > -0.07 )
		return;
	trace = bullettrace( s.eye, s.eye + look * 4800, true, bird );
	if ( trace["fraction"] == 1 || trace["surfacetype"] == "sky" )
		return;
	// The steerable sight can be pointing behind the helicopter. Vehicle
	// FireWeapon turns a homing missile from the nose, which overshoots a
	// close ground target. Use the actual rack and a fixed departure vector.
	rack = bird gettagorigin( "tag_store_r_2" );
	if ( distancesquared( rack, trace["position"] ) < 64 * 64 )
		return;
	direction = vectornormalize( trace["position"] - rack );
	if ( !bullettracepassed( rack, rack + direction * 64, false, bird ) )
		return;
	rocket = spawn( "script_model", rack );
	if ( !isdefined( rocket ) )
		return;
	rocket setmodel( "projectile_hellfire_missile" );
	rocket notsolid();
	rocket.angles = vectortoangles( direction );
	rocket.owner = s.user;
	rocket.team = bird.team;
	rocket.lifeId = bird.lifeId;
	rocket.bw_type = "gunship";
	if ( level.bw_hindReport )
	{
		thread playsoundinspace( "weap_hind_rocket_fire", rack );
		rocket playloopsound( "weap_hind_rocket_loop_close" );
	}
	else
		thread playsoundinspace( "weap_harrier_missile_fire", rack );
	rocket thread salvo( bird, direction );
	s.user notify( "bw_remote", "rocket", s.rockets );
	s.rockets--;
	s.nextRocket = now + 1350;
}

// A released round flies straight. Trace every 50 ms segment at the
// native FFAR speed, including the final segment near the ground.
// Keep the original owner's life even if the player leaves the seat.
salvo( bird, direction )
{
	pos = self.origin;
	// Schedule a single continuous movement. Reissuing MoveTo every
	// frame can send the visible model beyond its own collision trace.
	stop = bullettrace( pos, pos + direction * 9000, false, bird )["position"];
	self moveto( stop, max( 0.05, distance( pos, stop ) / 3000.0 ) );
	for ( i = 0; i < 60 && !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ); i++ )
	{
		if ( i == 1 )
			playfxontag( level.bw_rocketTrail, self, "tag_origin" );
		skip = self;
		if ( isdefined( bird ) )
			skip = bird;
		hit = bullettrace( pos, pos + direction * 150, true, skip );
		pos = hit["position"];
		wait 0.05;
		if ( hit["fraction"] == 1 )
			continue;
		if ( hit["surfacetype"] != "sky" && !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ) )
		{
			self.origin = pos;
			spot = pos + hit["normal"] * 8;
			thread playsoundinspace( "exp_airstrike_bomb", spot );
			earthquake( 0.34, 0.34, spot, 610 );
			maps\mp\bots\_bw_field::blast( self.owner, spot, 256, 300, self,
				"harrier_FFAR_mp", level.bw_droneBurst, 35 );
			self.owner notify( "bw_remote", "rocket_impact", i );
		}
		break;
	}
	if ( level.bw_hindReport )
		self stoploopsound( "weap_hind_rocket_loop_close" );
	self delete();
}

drive( s, now )
{
	if ( now < s.nextMove )
		return;
	s.nextMove = now + 100;
	interval = 0.1;
	if ( s.id == "rcxd" )
	{
		s.nextMove = now + 50;
		interval = 0.05;
	}
	throttle = s.keys["go"] - s.keys["back"];
	if ( !throttle && ( s.id != "dragonfire" || s.keys["left"] == s.keys["right"] ) )
	{
		if ( s.id == "rcxd" || s.id == "assaultdrone" )
			s.unit wheels( 0 );
		return;
	}
	direction = anglestoforward( s.heading );
	unit = s.unit;
	// Use the last accepted axle position. A script_model can still
	// be between movement snapshots at the start of this server tick.
	start = unit.origin;
	if ( s.id == "rcxd" || s.id == "assaultdrone" )
		start = s.eye - (0,0,s.height);
	if ( s.id == "assaultdrone" || s.id == "rcxd" )
	{
		direction = anglestoforward( ( 0, s.heading[1], 0 ) );
		speed = 17;
		if ( s.id == "rcxd" )
			speed = 16;
		goal = start + direction * ( throttle * speed );
		if ( s.id == "rcxd" )
		{
			// Slow at a curb instead of driving level into the riser.
			hit = unit maps\mp\bots\_bw_patrol::footing( goal, 26, 23 );
			if ( !isdefined( hit ) || abs( hit[2] - start[2] ) > 11 )
			{
				goal = start + direction * ( throttle * 8 );
				hit = unit maps\mp\bots\_bw_patrol::footing( goal, 19, 16 );
			}
			if ( !isdefined( hit ) || abs( hit[2] - start[2] ) > 11 )
			{
				obstacle( s, now );
				return;
			}
			goal = hit;
		}
		else
		{
			hit = maps\mp\bots\_bw_field::floorPoint( goal + (0,0,20), unit );
			if ( !isdefined( hit ) || abs( hit[2] - start[2] ) > 13 )
			{
				obstacle( s, now );
				return;
			}
			goal = hit - (0,0,1.75);
		}
	}
	else
	{
		goal = start + direction * ( throttle * 25 );
		if ( s.id == "dragonfire" )
		{
			right = anglestoforward( (0,s.heading[1] - 90,0) );
			goal += right * ( s.keys["right"] - s.keys["left"] ) * 18;
		}
		if ( goal[2] < s.body[2] - 720 || goal[2] > s.body[2] + 800 )
			return;
	}
	if ( distancesquared( goal, s.body ) > 14400000 )
	{
		if ( s.id == "assaultdrone" )
			s.unit wheels( 0 );
		s.turn = now + 880;
		return;
	}
	side = anglestoforward( ( 0, s.heading[1] + 90, 0 ) );
	if ( s.id == "rcxd" )
	{
		if ( !unit maps\mp\bots\_bw_patrol::passage( start, goal, side * 6, direction * throttle, 11, 6, true ) )
		{
			obstacle( s, now );
			return;
		}
	}
	for ( i = -1; i <= 1 && s.id != "rcxd"; i++ )
	{
		delta = side * ( i * 12 ) + (0,0,14);
		if ( s.id == "recon" )
			delta = side * ( i * 13 ) + (0,0,6);
		if ( s.id == "dragonfire" )
			delta = side * ( i * 14 );
		reach = 11;
		if ( s.id == "assaultdrone" )
		{
			reach = 17;
			delta = side * ( i * 14 ) + (0,0,9);
		}
		if ( !bullettracepassed( start + delta, goal + delta + direction * ( throttle * reach ), true, unit ) )
		{
			obstacle( s, now );
			return;
		}
	}
	eye = goal + ( 0, 0, s.height );
	if ( !bullettracepassed( s.eye, eye, true, unit ) || !bullettracepassed( goal, eye + (0,0,4), false, unit ) )
	{
		obstacle( s, now );
		return;
	}
	if ( s.id == "rcxd" || s.id == "assaultdrone" )
	{
		unit wheels( throttle );
		// Blend the chassis pitch across adjacent steps. Keep the driver's
		// view independent, including while rolling backwards downhill.
		tilt = vectortoangles( ( goal - start ) * throttle );
		pitch = max( -31, min( 31, angleclamp180( tilt[0] ) ) );
		if ( !isdefined( s.slope ) )
			s.slope = 0;
		s.slope = 0.62 * s.slope + 0.38 * pitch;
	}
	unit moveto( goal, interval );
	s.camera moveto( eye, interval );
	s.eye = eye;
}

// Scout junctions on the same local route graph as infantry. Use only a
// visible leg and reject steps that a ground unit cannot climb. Memory
// discourages cycling between two adjacent nodes.
// The RC-XD uses ground-level sight and the same bounded lane search as
// the hounds. Pilot turns and the physical sweep are still independent.
steerCar( s, now )
{
	unit = s.unit;
	if ( detour( s, now ) )
		return true;
	if ( s.turn > now )
		return false;
	if ( !isdefined( s.carUntil ) || s.carUntil <= now )
	{
		s.carGoal = unit maps\mp\bots\_bw_patrol::report( now );
		s.carUntil = now + 380;
		if ( isdefined( s.carGoal ) )
			s.carUntil = now + 2600;
	}
	point = unit maps\mp\bots\_bw_patrol::destination( now, s.carGoal );
	if ( !isdefined( point ) )
		return false;
	dir = vectortoangles( point - unit.origin );
	yaw = angleclamp180( dir[1] - s.heading[1] );
	s.heading = ( 0, angleclamp180( s.heading[1] + max( -13, min( 13, yaw ) ) ), 0 );
	if ( abs( yaw ) < 36 )
		s.keys["go"] = 1;
	return true;
}

// If the current lane repeatedly ends at a tight corner, check the ground
// and the bumper clearance before committing to the next turn. Use a short
// local detour, then resume normal waypoint navigation from the new lane.
openLane( s, now )
{
	unit = s.unit;
	best = -1;
	yaw = s.heading[1];
	side = 1;
	if ( s.reverseYaw > 0 )
		side = -1;
	for ( i = 0; i < 10; i++ )
	{
		angle = 28 + int( i / 2 ) * 31;
		test = angleclamp180( yaw + angle * side );
		side *= -1;
		forward = anglestoforward( (0,test,0) );
		start = unit.origin;
		first = unit maps\mp\bots\_bw_patrol::footing( start + forward * 27, 16, 23 );
		if ( !isdefined( first ) || abs( first[2] - start[2] ) > 11 )
			continue;
		width = anglestoforward( (0,test + 90,0) ) * 6;
		if ( !unit maps\mp\bots\_bw_patrol::passage( start, first, width, forward, 11, 6, true ) )
			continue;
		scan = bullettrace( first + (0,0,11), first + (0,0,11) + forward * 160, true, unit );
		room = 160 * scan["fraction"] - 0.21 * angle;
		if ( room <= best )
			continue;
		best = room;
		s.carYaw = test;
	}
	if ( best > 0 )
	{
		s.avoid = now + 1450;
		s.turn = 0;
	}
}

detour( s, now )
{
	if ( !isdefined( s.avoid ) || s.avoid <= now )
		return false;
	yaw = angleclamp180( s.carYaw - s.heading[1] );
	s.heading = ( 0, angleclamp180( s.heading[1] + max( -13, min( 13, yaw ) ) ), 0 );
	if ( abs( yaw ) < 19 )
	{
		s.avoid = min( s.avoid, now + 480 );
		s.keys["go"] = 1;
	}
	return true;
}

// If a wheel or bumper met a corner, back clear before asking the
// planner for another leg. Repeated obstructions change the search
// lane. Reversing uses exactly the same sweep as a human driver's.
recoverCar( s, now )
{
	s.keys["back"] = 0;
	if ( !isdefined( s.reverseUntil ) )
		return false;
	if ( now < s.reverseUntil )
	{
		s.keys["back"] = 1;
		s.heading = ( 0, angleclamp180( s.heading[1] + s.reverseYaw ), 0 );
		return true;
	}
	s.reverseUntil = undefined;
	if ( s.stalls >= 2 && ( !isdefined( s.nextLane ) || now >= s.nextLane ) )
	{
		s.nextLane = now + 940;
		openLane( s, now );
	}
	return false;
}

obstacle( s, now )
{
	s.turn = now + 550;
	if ( s.id == "assaultdrone" )
		s.unit wheels( 0 );
	if ( s.id != "rcxd" )
		return;
	s.unit wheels( 0 );
	s.avoid = undefined;
	s.turn = now + 240;
	s.unit maps\mp\bots\_bw_patrol::reject( now );
	if ( !s.bot )
		return;
	if ( s.keys["back"] )
	{
		s.reverseUntil = undefined;
		s.keys["back"] = 0;
		return;
	}
	if ( !isdefined( s.stallTime ) || s.stallTime < now )
		s.stalls = 0;
	s.stallTime = now + 1650;
	s.stalls++;
	s.reverseUntil = now + 180;
	s.reverseYaw = 4;
	if ( randomint( 2 ) )
		s.reverseYaw = -4;
	if ( s.stalls >= 2 )
	{
		s.unit.bw_assignment = 0;
		s.carGoal = undefined;
		s.reverseUntil += 95;
		s.turn = now + 580;
	}
}

patrol( s, now )
{
	if ( s.id == "rcxd" )
		return steerCar( s, now );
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
			if ( s.id == "recon" || s.id == "dragonfire" )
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
	if ( s.id == "recon" || s.id == "dragonfire" )
		pitch = max( -34, min( 30, angleclamp180( facing[0] ) ) );
	yaw = angleclamp180( facing[1] - s.heading[1] );
	s.heading = ( pitch, angleclamp180( s.heading[1] + max( -6, min( 6, yaw ) ) ), 0 );
	if ( abs( yaw ) < 42 )
		s.keys["go"] = 1;
	return true;
}

// Manual video is not a thermal lock. A car can see legs at ground
// level even if a low ceiling hides the head. It still needs a clear
// sightline at the time of detonation.
sighting( s, other )
{
	eye = other geteye();
	if ( s.id == "rcxd" )
	{
		low = other.origin + (0,0,14);
		if ( SmokeTrace( s.eye, low, level.smokeradius ) && bullettracepassed( s.eye, low, false, s.unit ) )
			return low;
	}
	if ( SmokeTrace( s.eye, eye, level.smokeradius ) && bullettracepassed( s.eye, eye, false, s.unit ) )
		return eye;
	return undefined;
}

autopilot( s, now )
{
	s.keys["fire"] = 0;
	s.keys["go"] = 0;
	s.keys["alt"] = 0;
	if ( s.id == "rcxd" && recoverCar( s, now ) )
	{
		s.user BotBuiltinBotAngles( s.heading );
		return;
	}
	unit = s.unit;
	if ( now >= s.nextScan )
	{
		s.nextScan = now + 300;
		if ( s.id == "rcxd" )
			s.nextScan = now + 180;
		focus = undefined;
		best = 6250000;
		if ( s.id == "reaper" || s.id == "gunship" || s.id == "hellstorm" )
			best = 25000000;
		foreach ( other in level.players )
		{
			if ( !maps\mp\bots\_bw_field::hostile( s.user, other ) ||
				( s.id != "rcxd" && other _hasperk( "specialty_coldblooded" ) ) ||
				( isdefined( other.spawntime ) && now - other.spawntime < 4000 ) ||
				( s.id == "recon" && isdefined( other.bw_mark ) && other.bw_mark > now ) )
				continue;
			point = other geteye();
			if ( s.id == "rcxd" )
				point = other.origin + (0,0,14);
			dist = distancesquared( s.eye, point );
			close = s.id == "rcxd" && dist < 135 * 135;
			if ( dist > best || ( !close && vectordot( anglestoforward( s.heading ), vectornormalize( point - s.eye ) ) < 0.44 ) ||
				!isdefined( sighting( s, other ) ) )
				continue;
			focus = other;
			best = dist;
		}
		if ( !isdefined( s.focus ) || !isdefined( focus ) || s.focus != focus )
			s.react = now + randomintrange( 240, 560 );
		s.focus = focus;
	}

	if ( !isdefined( s.focus ) || !maps\mp\bots\_bw_field::hostile( s.user, s.focus ) ||
		!isdefined( sighting( s, s.focus ) ) )
	{
		// The rifle AI aimed a real launcher at a visible threat.
		// When the feed loses sight or cannot mark a cold target,
		// coast on that bearing instead of starting an aerial search.
		if ( isdefined( s.launcher ) )
		{
			s.heading = vectortoangles( s.course );
			s.user BotBuiltinBotAngles( s.heading );
			return;
		}
		if ( mobile( s.id ) && patrol( s, now ) )
		{
			s.user BotBuiltinBotAngles( s.heading );
			return;
		}
		turn = 2.4;
		pitch = 4;
		if ( s.id == "reaper" || s.id == "gunship" )
			pitch = 56;
		if ( s.id == "hellstorm" )
			pitch = 68;
		if ( s.id == "valkyrie" && now < s.launched + 650 )
			pitch = -20;
		if ( ( s.id == "recon" || s.id == "dragonfire" ) && unit.origin[2] < s.body[2] + 165 )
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
		if ( s.id == "reaper" || s.id == "hellstorm" )
			aim = s.focus.origin;
		if ( s.id == "rcxd" )
			aim = s.focus.origin + (0,0,15);
		goal = vectortoangles( aim - s.eye );
		error = ( angleclamp180( goal[0] - s.heading[0] ), angleclamp180( goal[1] - s.heading[1] ), 0 );
		if ( length( error ) > 5.2 )
			error = vectornormalize( error ) * 5.2;
		s.heading += error;
		if ( s.id == "rcxd" )
		{
			// Retain the last observed position briefly. Never update
			// it from a runner after the car has lost line of sight.
			s.carGoal = s.focus.origin;
			s.carUntil = now + 1650;
			dist = distancesquared( aim, s.eye );
			if ( now >= s.react && dist <= 123 * 123 &&
				bullettracepassed( s.eye, s.carGoal + (0,0,28), false, unit ) )
				s.keys["fire"] = 1;
			// Brake before the bumper reaches an opponent, especially
			// if the pilot is still reacting to the first glimpse.
			else if ( dist > 70 * 70 && abs( angleclamp180( goal[1] - s.heading[1] ) ) < 38 )
				s.keys["go"] = 1;
			if ( s.turn > now && !s.keys["fire"] && dist > 125 * 125 )
			{
				s.focus = undefined;
				s.nextScan = now + 490;
			}
		}
		else if ( now >= s.react && length( error ) < 2 )
		{
			if ( !guided( s.id ) || ( s.id == "valkyrie" && distance( aim, s.eye ) < 128 ) ||
				( s.id == "hellstorm" && distance( aim, s.eye ) < 930 && distance( aim, s.eye ) > 360 ) )
				s.keys["fire"] = 1;
			if ( s.id == "gunship" && distance( aim, s.eye ) > 380 )
				s.keys["alt"] = 1;
		}
	}
	s.user BotBuiltinBotAngles( s.heading );
}

shoot( s, now )
{
	unit = s.unit;
	forward = anglestoforward( s.heading );
	eye = s.camera.origin;
	if ( s.id == "rcxd" )
	{
		maps\mp\bots\_bw_field::blast( s.user, unit.origin + (0,0,10), 215, 245, unit );
		s.user notify( "bw_remote", "impact", 1 );
		s.rounds = 0;
		s.nextFire = now;
		return;
	}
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
		rocket.bw_type = s.id;
		rocket.owner = s.user;
		rocket.team = s.user.team;
		thread maps\mp\bots\_bw_guided::trail( rocket );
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
		thread confirmMark( s );
		s.user notify( "bw_tagged", target getentitynumber(), s.id );
		s.user playlocalsound( "sentry_gun_beep" );
		s.nextFire = now + 900;
		return;
	}

	spread = 0.006;
	if ( s.bot )
		spread = 0.018;
	offset = ( randomfloatrange( 0 - spread, spread ), randomfloatrange( 0 - spread, spread ), randomfloatrange( 0 - spread, spread ) );
	if ( s.id == "gunship" )
		unit maps\mp\bots\_bw_field::fireRound( eye, vectornormalize( forward + offset ), 4700, "cobra_20mm_mp", 48 );
	else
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
				maps\mp\bots\_bw_guided::blast( self, impact + hit["normal"] * 12, 285, 290, true );
				owner notify( "bw_remote", "impact", i );
			}
			break;
		}
	}
	self delete();
}
