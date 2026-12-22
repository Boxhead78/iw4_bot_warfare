// Receiver-local contacts. Only fresh observations are shared, never
// a live target handle that would follow somebody through cover.
#include maps\mp\_utility;

setup()
{
	scripts\mp\bw_strikes::register( "advanced", "support", 12, "Advanced UAV", "Sweep with facing indicators", "", ::advanced );
	precacheShader( "white" );
	level thread shutdown();
}

advanced( id )
{
	if ( !isdefined( level.uavRig ) || self jammed() )
		return false;
	if ( !self maps\mp\killstreaks\_uav::useUAV( "uav" ) )
		return false;
	list = level.uavModels;
	if ( level.teambased )
		list = list[self.team];
	// launchUAV registers the model synchronously. Its own damage, timer
	// and Stinger handling remain authoritative.
	active = undefined;
	foreach ( craft in list )
	{
		if ( isdefined( craft.owner ) && craft.owner == self && !isdefined( craft.bw_link ) )
			active = craft;
	}
	if ( isdefined( active ) )
	{
		active.bw_link = true;
		active thread scan();
	}
	return true;
}

scan()
{
	self endon( "death" );
	level endon( "game_ended" );
	while ( isdefined( self.owner ) && self.owner.team == self.team && self.health > 0 )
	{
		self.owner pulse( self.origin, 0, true, 1300 );
		wait 1;
	}
}

jammed()
{
	if ( self isEMPed() || ( isdefined( self.isRadarBlocked ) && self.isRadarBlocked ) )
		return true;
	if ( level.teambased && isdefined( level.activeCounterUAVs[level.otherTeam[self.team]] ) &&
		level.activeCounterUAVs[level.otherTeam[self.team]] )
		return true;
	return false;
}

pulse( pos, radius, heading, duration )
{
	foreach ( other in level.players )
	{
		if ( !maps\mp\bots\_bw_field::hostile( self, other ) || other _hasperk( "specialty_coldblooded" ) )
			continue;
		if ( radius && distancesquared( pos, other.origin ) > radius * radius )
			continue;
		self report( other, heading, duration );
	}
}

report( target, heading, duration )
{
	if ( self isEMPed() || level.gameEnded || !maps\mp\bots\_bw_field::hostile( self, target ) )
		return;
	track = spawnstruct();
	track.sample = gettime();
	track.until = track.sample + duration;
	track.pos = target.origin;
	track.forward = anglestoforward( ( 0, ( target getplayerangles() )[1], 0 ) );
	track.heading = heading;
	slot = target getentitynumber();
	foreach ( receiver in level.players )
	{
		if ( receiver != self && ( !level.teambased || self.team != receiver.team ) )
			continue;
		if ( !isReallyAlive( receiver ) || receiver.sessionstate != "playing" || receiver jammed() )
			continue;
		if ( !isdefined( receiver.bw_tracks ) )
			receiver.bw_tracks = [];
		previous = receiver.bw_tracks[slot];
		if ( isdefined( previous ) && previous.until > track.until && !heading )
			continue;
		receiver.bw_tracks[slot] = track;
		if ( !receiver istestclient() && !isdefined( receiver.bw_scope ) )
			receiver thread scope();
	}
	self notify( "bw_radar", slot, heading );
}

shutdown()
{
	level waittill( "game_ended" );
	foreach ( player in level.players )
		player clear();
}

clear()
{
	self notify( "bw_clear_scope" );
	if ( isdefined( self.bw_scope ) )
	{
		foreach ( item in self.bw_scope )
			item destroy();
	}
	self.bw_scope = undefined;
	self.bw_tracks = undefined;
}

tile( x, y, width, height, color, alpha, order )
{
	hud = newclienthudelem( self );
	hud.horzalign = "center";
	hud.vertalign = "top";
	hud.alignx = "center";
	hud.aligny = "middle";
	hud.x = x;
	hud.y = y;
	hud.archived = false;
	hud.hidewheninmenu = true;
	hud.sort = order;
	hud.color = color;
	hud.alpha = alpha;
	hud setshader( "white", width, height );
	self.bw_scope[self.bw_scope.size] = hud;
	return hud;
}

// The native minimap still shows the whole UAV sweep. Below the compass,
// show the closest five sampled headings relative to the viewer. The light
// tip of each red mark points forward. The cross represents the viewer.
scope()
{
	self endon( "disconnect" );
	self endon( "bw_clear_scope" );
	level endon( "game_ended" );
	self.bw_scope = [];
	self tile( 0, 60, 75, 58, (0.03,0.07,0.085), 0.62, 1 );
	self tile( 0, 60, 9, 1, (0.65,0.95,0.75), 0.86, 2 );
	self tile( 0, 60, 1, 9, (0.65,0.95,0.75), 0.86, 2 );
	pips = [];
	tips = [];
	for ( i = 0; i < 5; i++ )
	{
		pips[i] = self tile( 0, 60, 4, 4, (1,0.23,0.15), 0, 3 );
		tips[i] = self tile( 0, 60, 2, 2, (1,0.95,0.71), 0, 4 );
	}
	while ( isdefined( self.bw_scope ) && !level.gameEnded && isReallyAlive( self ) &&
		self.sessionstate == "playing" && !self isUsingRemote() && !self jammed() )
	{
		visible = [];
		range = [];
		foreach ( t in self.bw_tracks )
		{
			if ( t.until <= gettime() )
				continue;
			dist = distancesquared( t.pos, self.origin );
			i = visible.size;
			while ( i > 0 && range[i - 1] > dist )
			{
				range[i] = range[i - 1];
				visible[i] = visible[i - 1];
				i--;
			}
			range[i] = dist;
			visible[i] = t;
		}
		if ( !visible.size )
			break;
		yaw = ( self getplayerangles() )[1];
		front = anglestoforward( ( 0, yaw, 0 ) );
		right = anglestoforward( ( 0, yaw - 90, 0 ) );
		for ( i = 0; i < 5; i++ )
		{
			pips[i].alpha = 0;
			tips[i].alpha = 0;
			if ( i >= visible.size )
				continue;
			t = visible[i];
			scale = 0.018;
			if ( range[i] > 1440000 )
				scale = 22 / sqrt( range[i] );
			delta = ( t.pos - self.origin ) * scale;
			pips[i].x = vectordot( right, delta );
			pips[i].y = 60 - vectordot( front, delta );
			pips[i].alpha = 0.95;
			if ( t.heading )
			{
				tips[i].x = pips[i].x + vectordot( right, t.forward ) * 3.5;
				tips[i].y = pips[i].y - vectordot( front, t.forward ) * 3.5;
				tips[i].alpha = 1;
			}
		}
		wait 0.15;
	}
	self thread clear();
}
