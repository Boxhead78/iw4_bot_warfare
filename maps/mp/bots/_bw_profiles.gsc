// Optional IW4x configurations. The vanilla class validates and issues the
// underlying platform first. Keep its playerdata and native unlock checks.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	if ( getdvar( "bw_weapon_profiles" ) == "" )
		setdvar( "bw_weapon_profiles", 1 );
	if ( getdvar( "bots_weapon_profile_chance" ) == "" )
		setdvar( "bots_weapon_profile_chance", 32 );
	if ( getdvarint( "bw_weapon_profiles" ) )
		preload();
}

// Remote IW4x clients need the weapon registered in the initial game state.
// Late first use can stall a client even though the server issues the kit.
// Use the same lexical order and optic exclusions as the shared IWD.
preload()
{
	foreach ( parent in strtok( "famas,kriss,scar,fal,aug,masada,m21", "," ) )
	{
		id = profile( parent );
		precacheitem( weapon( id, parent + "_mp" ) );
		parts = strtok( "acog,eotech,fmj,reflex,silencer,xmags", "," );
		for ( i = 0; i < parts.size; i++ )
		{
			if ( !supports( id, parts[i] ) )
				continue;
			precacheitem( weapon( id, parent + "_" + parts[i] + "_mp" ) );
			for ( j = i + 1; j < parts.size; j++ )
			{
				if ( !supports( id, parts[j] ) || ( optic( parts[i] ) && optic( parts[j] ) ) )
					continue;
				precacheitem( weapon( id, parent + "_" + parts[i] + "_" + parts[j] + "_mp" ) );
			}
		}
	}
}

optic( item )
{
	return item == "acog" || item == "reflex" || item == "eotech";
}

base( id )
{
	switch ( id )
	{
		case "famasauto": return "famas";
		case "augrifle": return "aug";
		case "falauto": return "fal";
		case "scar30": return "scar";
		case "vectorfast": return "kriss";
		case "acr68": return "masada";
		case "m14ebr": return "m21";
	}
	return id;
}

// Public, one-based levels. Use empty places in the native IW4x schedule.
// A profile can never unlock before the platform if a mod changes its table.
profileLevel( id )
{
	switch ( id )
	{
		case "famasauto": return 6;
		case "vectorfast": return 15;
		case "scar30": return 23;
		case "falauto": return 31;
		case "augrifle": return 39;
		case "acr68": return 51;
		case "m14ebr": return 59;
	}
	return 1;
}

unlockLevel( id )
{
	gun = base( id );
	// The shield is available with Create-a-Class and has no weapon row.
	if ( gun == "riotshield" )
		return 1;
	if ( tablelookup( "mp/unlocktable.csv", 0, gun, 1 ) != "weapon" )
		return -1;
	required = int( tablelookup( "mp/unlocktable.csv", 0, gun, 2 ) ) + 1;
	extra = profileLevel( id );
	if ( extra > required )
		return extra;
	return required;
}

reached( id )
{
	required = unlockLevel( id );
	if ( required < 1 || required > level.maxRank + 1 )
		return false;
	return self getplayerdata( "experience" ) >= maps\mp\gametypes\_rank::getrankinfominxp( required - 1 );
}

promotions()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self waittill( "spawned_player" );
	last = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	for ( ;; )
	{
		self waittill( "update_rank" );
		now = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
		if ( now > last && getdvarint( "bw_weapon_profiles" ) && getdvarint( "bw_arsenal" ) && !level.gameEnded )
		{
			foreach ( parent in strtok( "famas,kriss,scar,fal,aug,masada,m21", "," ) )
			{
				id = profile( parent );
				required = unlockLevel( id );
				if ( last < required && required <= now && self isitemunlocked( parent ) )
					self iprintln( "^2Arsenal  ^7" + scripts\mp\bw_arsenal::gunName( id ) + " unlocked  /  Level " + required );
			}
		}
		if ( now > last && !level.gameEnded )
			self scripts\mp\bw_strikes::promotions( last, now );
		last = now;
	}
}

profile( gun )
{
	switch ( gun )
	{
		case "famas": return "famasauto";
		case "aug": return "augrifle";
		case "fal": return "falauto";
		case "scar": return "scar30";
		case "kriss": return "vectorfast";
		case "masada": return "acr68";
		case "m21": return "m14ebr";
	}
	return undefined;
}

supports( id, item )
{
	if ( base( id ) == id || item == "none" || item == "fmj" || item == "xmags" || item == "silencer" )
		return true;
	return id != "m14ebr" && optic( item );
}

// Token zero identifies the parent for stats and pickups. Reserve the next
// two tokens for the native attachment query before adding the profile ID.
weapon( id, normal )
{
	parts = strtok( normal, "_" );
	if ( parts.size < 2 || parts.size > 4 || parts[0] != base( id ) || parts[parts.size - 1] != "mp" )
		return undefined;
	first = "none";
	second = "none";
	if ( parts.size >= 3 )
		first = parts[1];
	if ( parts.size == 4 )
		second = parts[2];
	if ( !supports( id, first ) || !supports( id, second ) )
		return undefined;
	return parts[0] + "_" + first + "_" + second + "_bw" + id + "_mp";
}

watch()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "changed_kit" );
		self issue();
	}
}

botChoice( index, gun )
{
	if ( !getdvarint( "bots_loadout_iw4x" ) || !self is_bot() )
		return undefined;
	id = profile( gun );
	if ( !isdefined( id ) || !self scripts\mp\bw_arsenal::canEquip( id, index ) )
		return undefined;
	roll = "bw_profile_" + index + "_" + gun;
	if ( !isdefined( self.pers[roll] ) )
		self.pers[roll] = randomint( 100 );
	if ( self.pers[roll] < getdvarint( "bots_weapon_profile_chance" ) )
		return id;
	return undefined;
}

issue()
{
	if ( !getdvarint( "bw_arsenal" ) || !getdvarint( "bw_weapon_profiles" ) ||
		!isdefined( self.primaryweapon ) || !isdefined( self.loadoutPrimaryCamo ) ||
		!isdefined( self.team ) || self.team == "spectator" || !self hasweapon( self.primaryweapon ) )
		return;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	old = self.primaryweapon;
	choice = self scripts\mp\bw_arsenal::selection( index, 0 );
	if ( isdefined( choice ) )
	{
		id = choice.gun;
		// Respect class fallback, restricted equipment and non-CAC kits.
		if ( base( id ) == id || !self scripts\mp\bw_arsenal::canEquip( id, index ) )
			return;
		issued = maps\mp\gametypes\_class::buildWeaponName( base( id ), choice.attachment,
			self scripts\mp\bw_arsenal::readSecond( index, 0 ) );
		if ( old != issued )
			return;
	}
	else if ( self istestclient() )
		id = self botChoice( index, getBaseWeaponName( old ) );
	else
		return;
	if ( !isdefined( id ) )
		return;
	replacement = weapon( id, old );
	if ( !isdefined( replacement ) || weaponclipsize( replacement ) < 1 ||
		getweaponmodel( replacement ) != getweaponmodel( old ) )
		return;

	// Give and verify before removing the stock weapon. Never replace a
	// class with an empty slot if a server is missing the shared IWD.
	self giveweapon( replacement, self.loadoutPrimaryCamo );
	if ( !self hasweapon( replacement ) )
		return;
	self takeweapon( old );
	if ( self _hasperk( "specialty_extraammo" ) )
		self givemaxammo( replacement );
	self.primaryweapon = replacement;
	self.isSniper = false;
	self setspawnweapon( replacement );
	self maps\mp\gametypes\_weapons::updateMoveSpeedScale( "primary" );
	self notify( "bw_profile", id, replacement );
}
