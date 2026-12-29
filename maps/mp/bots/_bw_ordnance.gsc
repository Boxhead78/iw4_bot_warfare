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
	// This pair is linked exclusively with the local launcher kit.
	level.bw_hasLauncher = soundexists( "bw_valk_flight" ) && soundexists( "bw_valk_hit" );
	if ( level.bw_hasLauncher )
	{
		precacheitem( gun( "valkyrie" ) );
		precachemodel( "projectile_javelin_missile" );
		level.bw_tubeBlast = loadfx( "explosions/javelin_explosion" );
	}
}

gun( id )
{
	if ( id == "deathmachine" )
		return "m240_none_none_bwdeathmachine_mp";
	if ( id == "valkyrie" )
		return "rpg_none_none_bwvalkyrie_mp";
	return "m79_none_none_bwwarmachine_mp";
}

isReward( name )
{
	return name == "m240_none_none_bwdeathmachine_mp" || name == "m79_none_none_bwwarmachine_mp" ||
		name == "rpg_none_none_bwvalkyrie_mp";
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
	else if ( id == "valkyrie" )
	{
		ammo = 1;
		reserve = 1;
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
	if ( id == "valkyrie" )
		self thread guide( issue );
	if ( id == "deathmachine" && level.bw_localAudio &&
		soundexists( "bw_roll_owner" ) && soundexists( "bw_roll_world" ) &&
		soundexists( "bw_tail_owner" ) && soundexists( "bw_tail_world" ) )
		self thread maps\mp\bots\_bw_sound::watchBarrel( issue );
	self thread inventory( issue );
	self notify( "bw_issued", id, ammo, reserve );
	return true;
}

// An issued launcher waits for the weapon to fire. Awarding it, moving,
// releasing ADS and returning from a flight never consume a second round.
guide( issued )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "bw_returnLauncher" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "missile_fire", missile, weapon );
		if ( !isdefined( self.bw_ordnance ) || self.bw_ordnance != issued )
			return;
		if ( !isdefined( missile ) || !isdefined( weapon ) || weapon != issued.weapon ||
		     !self hasweapon( issued.weapon ) || self.pers["deaths"] != issued.life )
			continue;
		// Transfer only after a clear launch. A point-blank collision
		// belongs to IW4, including splash damage to the operator.
		if ( !self maps\mp\bots\_bw_remote::takeControl( "valkyrie", issued ) )
			continue;
		missile delete();
	}
}

inventory( issued )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( isdefined( self.bw_ordnance ) && self.bw_ordnance == issued &&
		isReallyAlive( self ) && self.pers["deaths"] == issued.life && self hasweapon( issued.weapon ) )
	{
		if ( !isdefined( issued.flying ) && self getammocount( issued.weapon ) <= 0 )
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
	if ( issued.id == "valkyrie" )
		self notify( "bw_returnLauncher" );
	if ( issued.id == "deathmachine" )
		self notify( "bw_returnRotary" );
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
	if ( ( gear.id == "warmachine" || gear.id == "valkyrie" ) && isdefined( threat ) && isplayer( threat ) )
	{
		dist = distance( self.origin, threat.origin );
		minimum = 290;
		maximum = 1780;
		safe = 175;
		if ( gear.id == "valkyrie" )
		{
			minimum = 420;
			maximum = 3600;
			safe = 305;
		}
		if ( dist < minimum || dist > maximum )
			return gear.old;
		if ( level.teambased )
		{
			foreach ( mate in level.players )
			{
				if ( mate != self && mate.team == self.team && isReallyAlive( mate ) &&
					distancesquared( mate.origin, threat.origin ) < safe * safe )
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
