// Specialist abilities that have no matching IW4 perk bit. Keep them on
// the earning life. Never submit invented perk names to the engine.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

custom( id )
{
	return id == "paint" || id == "marksman";
}

has( id )
{
	if ( !custom( id ) )
		return self _hasperk( "specialty_" + id );
	if ( !isdefined( self.bw_live ) || self.bw_live.kind != "specialist" || !getdvarint( "scr_game_perks" ) )
		return false;
	state = self.pers["bw_counter"];
	if ( !isdefined( state ) || state.life != self.pers["deaths"] || state.team != self.team )
		return false;
	foreach ( key in state.perks )
	{
		if ( key == id )
			return true;
	}
	return false;
}

apply( id )
{
	if ( !custom( id ) )
	{
		name = "specialty_" + id;
		if ( !self _hasperk( name ) )
			self maps\mp\perks\_perks::givePerk( name );
	}
	else if ( id == "marksman" && !self istestclient() )
		self thread identify();
}

// Only called following a confirmed, non-stun hit. A single time-limited
// sample at impact survives movement. Never stream a hidden enemy's route.
paint( enemy, cause, weapon )
{
	if ( cause != "MOD_GRENADE_SPLASH" && cause != "MOD_PROJECTILE_SPLASH" && cause != "MOD_EXPLOSIVE" )
		return;
	if ( !self has( "paint" ) || !isReallyAlive( self ) || !isdefined( weapon ) || isKillstreakWeapon( weapon ) ||
		!maps\mp\bots\_bw_field::hostile( self, enemy ) || enemy _hasperk( "specialty_coldblooded" ) )
		return;
	self maps\mp\bots\_bw_intel::report( enemy, false, 3500 );
}

canRead( enemy, eye, forward )
{
	if ( !maps\mp\bots\_bw_field::hostile( self, enemy ) || enemy _hasperk( "specialty_coldblooded" ) )
		return false;
	point = enemy geteye();
	range = distancesquared( eye, point );
	if ( range < 1650 * 1650 || range > 4800 * 4800 || vectordot( vectornormalize( point - eye ), forward ) < 0.9995 )
		return false;
	if ( !SmokeTrace( eye, point, level.smokeradius ) )
		return false;
	trace = bullettrace( eye, point, true, self );
	return trace["fraction"] >= 1 || ( isdefined( trace["entity"] ) && trace["entity"] == enemy );
}

focused()
{
	return self playerads() > 0.8 && isReallyAlive( self ) && self.sessionstate == "playing" &&
		!self isUsingRemote() && !self isUsingTurret() && !self isStunned() &&
		!isdefined( self.selectingLocation ) && !( isdefined( self.menuopen ) && self.menuopen );
}

// Bots still need to acquire this player normally. The name tag only
// helps them identify a distant, exposed target already under their sight.
readable( enemy )
{
	return self has( "marksman" ) && self focused() &&
		self canRead( enemy, self geteye(), anglestoforward( self getplayerangles() ) );
}

clear()
{
	self notify( "bw_stop_identify" );
	self hideName();
}

hideName()
{
	if ( isdefined( self.bw_nameplate ) )
		self.bw_nameplate destroy();
	self.bw_nameplate = undefined;
	self.bw_identified = undefined;
}

identify()
{
	self clear();
	self endon( "disconnect" );
	self endon( "bw_stop_identify" );
	while ( !level.gameEnded && self has( "marksman" ) && isReallyAlive( self ) )
	{
		found = undefined;
		if ( self focused() && !level.hardcoreMode && !( isdefined( level.showingFinalKillcam ) && level.showingFinalKillcam ) )
		{
			eye = self geteye();
			forward = anglestoforward( self getplayerangles() );
			foreach ( other in level.players )
			{
				if ( !self canRead( other, eye, forward ) )
					continue;
				found = other;
				break;
			}
		}
		if ( !isdefined( found ) )
			self hideName();
		else if ( !isdefined( self.bw_identified ) || found != self.bw_identified )
		{
			self hideName();
			self.bw_identified = found;
			h = newclienthudelem( self );
			h.horzalign = "center";
			h.vertalign = "middle";
			h.alignx = "center";
			h.aligny = "bottom";
			h.y = -31;
			h.font = "objective";
			h.fontscale = 1.35;
			h.color = ( 0.96, 0.27, 0.22 );
			h.archived = false;
			h.hidewheninmenu = true;
			h setplayernamestring( found );
			self.bw_nameplate = h;
			self notify( "bw_identify", found );
		}
		wait 0.05;
	}
	self hideName();
}
