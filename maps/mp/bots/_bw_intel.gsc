// Receiver-local contacts. Only fresh observations are shared, never
// a live target handle that would follow somebody through cover.
#include maps\mp\_utility;

setup()
{
	scripts\mp\bw_strikes::register( "advanced", "support", 12, "Advanced UAV", "Sweep with facing indicators", "", ::advanced );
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
	track.angle = -1;
	if ( heading )
		track.angle = int( angleclamp180( ( target getplayerangles() )[1] ) + 360 ) % 360;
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
		if ( !receiver istestclient() )
		{
			receiver.bw_refresh = true;
			if ( !isdefined( receiver.bw_scope ) )
				receiver thread scope();
		}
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
	if ( isdefined( self.bw_scope ) && !self istestclient() )
		self setclientdvar( "bw_radar_contacts", "0" );
	self.bw_scope = undefined;
	self.bw_tracks = undefined;
	self.bw_refresh = undefined;
}

// A map can rotate its north and expand its bounds to match an aspect
// ratio. Both changes preserve the midpoint of the two authored corners.
mapData()
{
	corners = getentarray( "minimap_corner", "targetname" );
	label = "," + int( getnorthyaw() * 100 );
	if ( corners.size != 2 )
		return label + ",0,0,0";
	center = ( corners[0].origin + corners[1].origin ) * 0.5;
	return label + ",1," + int( center[0] ) + "," + int( center[1] );
}

// Coalesce reports from one sweep into one private message per player.
// Never send an entity number, a future position or an unseen heading.
// The compass expires each report by server time, even on a delayed link.
scope()
{
	self endon( "disconnect" );
	self endon( "bw_clear_scope" );
	level endon( "game_ended" );
	self.bw_scope = true;
	team = self.team;
	if ( !isdefined( level.bw_compass ) )
		level.bw_compass = mapData();
	last = 0;
	for ( ;; )
	{
		wait 0.05;
		if ( level.gameEnded || self.team != team || !isReallyAlive( self ) ||
			self.sessionstate != "playing" || self jammed() )
			break;
		now = gettime();
		if ( !isdefined( self.bw_refresh ) )
		{
			if ( now >= last )
				break;
			continue;
		}
		self.bw_refresh = undefined;
		message = now + level.bw_compass;
		foreach ( t in self.bw_tracks )
		{
			if ( t.until <= now )
				continue;
			message += "," + int( t.pos[0] ) + "," + int( t.pos[1] ) + "," + t.angle + "," + ( t.until - now );
			if ( t.until > last )
				last = t.until;
		}
		if ( now >= last )
			break;
		self setclientdvar( "bw_radar_contacts", message );
	}
	self thread clear();
}
