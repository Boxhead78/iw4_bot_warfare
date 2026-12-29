// Equipment weapons are separate from class data and use a finite issue.
// Keep the two original weapons in place, including camo and reserve ammo.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	scripts\mp\bw_strikes::register( "deathmachine", "assault", 8, "Death Machine", "Heavy automatic gun with 150 rounds", "", ::issue );
	scripts\mp\bw_strikes::register( "warmachine", "assault", 9, "War Machine", "Rapid launcher with twelve grenades", "", ::issue );
	precacheitem( gun( "deathmachine" ) );
	precacheitem( gun( "warmachine" ) );
}

gun( id )
{
	if ( id == "deathmachine" )
		return "m240_none_none_bwdeathmachine_mp";
	return "m79_none_none_bwwarmachine_mp";
}

isReward( name )
{
	return name == "m240_none_none_bwdeathmachine_mp" || name == "m79_none_none_bwwarmachine_mp";
}

issue( id )
{
	if ( isdefined( self.bw_ordnance ) || ( isdefined( self.bw_armor ) && self.bw_armor != "vest" ) )
		return false;
	w = gun( id );
	old = self getcurrentweapon();
	if ( old == "none" || self hasweapon( w ) || !self hasweapon( old ) )
		return false;
	self giveweapon( w );
	if ( !self hasweapon( w ) )
		return false;
	ammo = 150;
	reserve = 0;
	if ( id == "warmachine" )
	{
		ammo = 6;
		reserve = 6;
	}
	self setweaponammoclip( w, ammo );
	self setweaponammostock( w, reserve );
	if ( !self switchtoweapon( w ) )
	{
		self takeweapon( w );
		return false;
	}
	issue = spawnstruct();
	issue.id = id;
	issue.weapon = w;
	issue.old = old;
	issue.life = self.pers["deaths"];
	issue.earned = self.bw_using.life;
	self.bw_ordnance = issue;
	self thread inventory( issue );
	self notify( "bw_issued", id, ammo, reserve );
	return true;
}

inventory( issued )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( isdefined( self.bw_ordnance ) && self.bw_ordnance == issued &&
		isReallyAlive( self ) && self.pers["deaths"] == issued.life && self hasweapon( issued.weapon ) )
	{
		if ( self getammocount( issued.weapon ) <= 0 )
		{
			wait 0.4;
			break;
		}
		wait 0.1;
	}
	if ( isdefined( self.bw_ordnance ) && self.bw_ordnance == issued )
		self revoke( true );
}

revoke( restore )
{
	if ( !isdefined( self.bw_ordnance ) )
		return;
	issued = self.bw_ordnance;
	self.bw_ordnance = undefined;
	if ( !self hasweapon( issued.weapon ) )
		return;
	active = self getcurrentweapon() == issued.weapon;
	self takeweapon( issued.weapon );
	if ( restore && active && isReallyAlive( self ) && self.pers["deaths"] == issued.life && self hasweapon( issued.old ) )
		self switchtoweapon( issued.old );
}

// Prefer the reward while it is available. Switch away from explosives
// at point blank range, when carrying an objective, or near teammates.
botPreference( threat )
{
	if ( !isdefined( self.bw_ordnance ) || self HasBotJavelinLocation() || isdefined( self.bot_oma_class ) )
		return undefined;
	gear = self.bw_ordnance;
	if ( !self hasweapon( gear.weapon ) || !self getammocount( gear.weapon ) )
		return undefined;
	if ( self isFlagCarrier() || self isBombCarrier() )
		return gear.old;
	if ( gear.id == "warmachine" && isdefined( threat ) && isplayer( threat ) )
	{
		dist = distance( self.origin, threat.origin );
		if ( dist < 290 || dist > 1780 )
			return gear.old;
		if ( level.teambased )
		{
			foreach ( mate in level.players )
			{
				if ( mate != self && mate.team == self.team && isReallyAlive( mate ) &&
					distancesquared( mate.origin, threat.origin ) < 175 * 175 )
					return gear.old;
			}
		}
	}
	return gear.weapon;
}

// Only make the safety decision from a current sighting. Keep the usual
// suppression and last-known-position logic available to small arms.
holdGrenade( areaOnly )
{
	if ( ( isdefined( areaOnly ) && areaOnly ) || !isdefined( self.bot.target ) ||
		!isdefined( self.bot.target.entity ) || !self.bot.target.trace_time || self.bot.target.no_trace_time )
		return true;

	preferred = self botPreference( self.bot.target.entity );
	gear = self.bw_ordnance;
	if ( isdefined( preferred ) && preferred == gear.weapon )
		return false;

	now = gettime();
	if ( !isdefined( gear.nextCheck ) || now >= gear.nextCheck )
	{
		gear.nextCheck = now + 500;
		self notify( "bot_force_check_switch" );
	}
	return true;
}
