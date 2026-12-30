// The local menu builder lists each optional launcher and shield once.
// Keep an unavailable item out of both the class picker and the precache.
// The separate progress page is stable even if a local kit is reduced.
load()
{
	if ( isdefined( level.bw_side ) )
		return;
	level.bw_side = [];
	level.bw_sideKeys = [];
	if ( !soundexists( "bw_sp_000" ) )
		return;
	names = tablelookup( "mp/bw_bling.csv", 0, "secondary", 1 );
	if ( !isdefined( names ) || names == "" )
		return;
	foreach ( id in strtok( names, "|" ) )
	{
		row = "side_" + id;
		item = spawnstruct();
		item.platform = tablelookup( "mp/bw_bling.csv", 0, row, 1 );
		item.rank = int( tablelookup( "mp/bw_bling.csv", 0, row, 2 ) );
		item.label = tablelookup( "mp/bw_bling.csv", 0, row, 3 );
		item.sourceTitle = tablelookup( "mp/bw_bling.csv", 0, row, 4 );
		item.active = tablelookup( "mp/bw_bling.csv", 0, row, 5 ) == "1" &&
			tablelookup( "mp/statstable.csv", 4, "bw_view_" + id, 6 ) == "card_bw_" + id;
		if ( item.rank <= 1 || item.rank > 100 || item.label == "" ||
			( item.platform != "at4" && item.platform != "stinger" && item.platform != "m79" && item.platform != "usp" &&
			!( id == "ashield" && item.platform == "riotshield" ) ) )
			continue;
		gun = record( id );
		if ( gun != id && ( !isdefined( level.bw_side[gun] ) || !level.bw_side[gun].active ||
			level.bw_side[gun].rank != item.rank || level.bw_side[gun].platform != item.platform ) )
			continue;
		item.weapon = item.platform + "_none_none_bw" + id + "_mp";
		level.bw_side[id] = item;
		level.bw_sideKeys[level.bw_sideKeys.size] = id;
	}
}

// An alternate body has its own class ID and obituary card. Unlocks and
// challenge progress belong to the weapon, even after changing its body.
record( id )
{
	if ( id == "smaw2" )
		return "smaw";
	if ( id == "knife2" )
		return "ballistic";
	return id;
}

// Match the single direct choice in the weapon list. The original
// class IDs still work when restoring a saved loadout.
preferredBody( id )
{
	if ( id == "ballistic" )
		return "knife2";
	return id;
}

known( id )
{
	if ( !isdefined( level.bw_side ) )
		load();
	return isdefined( id ) && isstring( id ) && isdefined( level.bw_side[id] );
}

append( list, title, ledger )
{
	load();
	foreach ( id in level.bw_sideKeys )
	{
		item = level.bw_side[id];
		if ( isdefined( title ) && item.sourceTitle != title )
			continue;
		if ( isdefined( ledger ) && ledger && record( id ) != id )
			continue;
		if ( item.active || ( isdefined( ledger ) && ledger ) )
			list[list.size] = id;
	}
	return list;
}

// Shields use engine attachments for protection. Retain the actual model
// until it is detached, including a drop or a swap in the same frame.
shield( name )
{
	return isdefined( name ) && ( name == "riotshield_mp" || name == "riotshield_none_none_bwashield_mp" );
}

hasShield()
{
	return self hasweapon( "riotshield_mp" ) || ( known( "ashield" ) && level.bw_side["ashield"].active &&
		self hasweapon( level.bw_side["ashield"].weapon ) );
}

shieldModel()
{
	if ( isdefined( self.bwShieldModel ) )
		return self.bwShieldModel;
	return "weapon_riot_shield_mp";
}

setShieldModel( name, reset )
{
	if ( name == "riotshield_none_none_bwashield_mp" )
		model = "weapon_bw_ashield";
	else
		model = "weapon_riot_shield_mp";

	if ( !reset && isdefined( self.hasRiotShield ) && self.hasRiotShield && model != self shieldModel() )
	{
		tag = "tag_shield_back";
		if ( self.hasRiotShieldEquipped )
			tag = "tag_weapon_left";
		self detachshieldmodel( self shieldModel(), tag );
		self.hasRiotShieldEquipped = false;
		self.hasRiotShield = false;
	}
	self.bwShieldModel = model;
}

shieldAtSpawn()
{
	weapon = self.currentWeaponAtSpawn;
	if ( !shield( weapon ) && known( "ashield" ) && level.bw_side["ashield"].active &&
		self hasweapon( level.bw_side["ashield"].weapon ) )
		weapon = level.bw_side["ashield"].weapon;
	self setShieldModel( weapon, true );
}

// A direct projectile hit can kill before an explosion or a planted bolt.
// The obituary and the challenge ledger must recognize the same cases.
directImpact( id, method )
{
	return method == "MOD_IMPACT" && ( id == "ballistic" || id == "knife2" || id == "chinalake" ||
		id == "m320" || id == "xm25" || id == "crossbow" || id == "crossbow3" );
}

isLockOnly( name )
{
	return name == "stinger_mp" || name == "stinger_none_none_bwstrela_mp" || name == "stinger_none_none_bwfhj18_mp";
}

freeAim( name )
{
	return name == "at4_mp" || name == "at4_none_none_bwlaw72_mp" || name == "at4_none_none_bwsmaw_mp" ||
		name == "at4_none_none_bwsmaw2_mp";
}

isTube( name )
{
	return name == "m79_mp" || name == "m79_none_none_bwchinalake_mp" ||
		name == "m79_none_none_bwm320_mp" || name == "m79_none_none_bwxm25_mp";
}

// A picked-up launcher may no longer be the assigned secondary. Inspect the
// inventory only on builds with mounted additional weapons.
heldLauncher( aircraft )
{
	if ( !isdefined( level.bw_sideKeys ) || !level.bw_sideKeys.size )
		return undefined;
	if ( isdefined( self.secondaryweapon ) && ( freeAim( self.secondaryweapon ) ||
		( aircraft && isLockOnly( self.secondaryweapon ) ) ) && self getammocount( self.secondaryweapon ) )
		return self.secondaryweapon;

	foreach ( name in self getweaponslistprimaries() )
	{
		if ( ( freeAim( name ) || ( aircraft && isLockOnly( name ) ) ) && self getammocount( name ) )
			return name;
	}
	return undefined;
}

// A challenge needs an authoritative destruction event and the actual
// missile that was credited. The owner may already have switched weapons.
shootdowns()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( known( "fhj18" ) && level.bw_side["fhj18"].active )
		level thread lockDisplay( self, level.bw_side["fhj18"].weapon );
	for ( ;; )
	{
		self waittill( "destroyed_killstreak", weapon );
		if ( !isdefined( weapon ) || !isLockOnly( weapon ) || weapon == "stinger_mp" )
			continue;
		foreach ( id in level.bw_sideKeys )
		{
			if ( level.bw_side[id].active && level.bw_side[id].weapon == weapon )
			{
				self maps\mp\bots\_bw_challenges::shootdown( id );
				break;
			}
		}
	}
}

// The FHJ glass has no mechanical front sight. Frame the centre of its
// display using only the lock already granted by the stock Stinger logic.
lockStroke( width, height )
{
	bar = newclienthudelem( self );
	bar.alignx = "center";
	bar.aligny = "middle";
	bar.horzalign = "center";
	bar.vertalign = "middle";
	bar.sort = 5;
	bar.hidewheninmenu = true;
	bar.archived = false;
	bar setshader( "white", width, height );
	return bar;
}

lockCorners()
{
	bars = [];
	for ( i = 0; i < 4; i++ )
	{
		bars[bars.size] = self lockStroke( 8, 1 );
		bars[bars.size] = self lockStroke( 1, 6 );
	}
	return bars;
}

placeLock( bars, stage )
{
	// An open frame leaves a distant aircraft visible. The three
	// sizes distinguish the states even if colours are hard to read.
	rx = 28 - 5 * stage;
	ry = 20 - 4 * stage;
	tint = ( .37, .95, .82 );
	if ( stage == 1 )
		tint = ( 1, .74, .23 );
	if ( stage == 2 )
		tint = ( .28, 1, .49 );
	for ( i = 0; i < 4; i++ )
	{
		sx = 2 * ( i % 2 ) - 1;
		sy = 2 * int( i / 2 ) - 1;
		wide = bars[2 * i];
		tall = bars[2 * i + 1];
		wide.x = sx * ( rx - 3.5 );
		wide.y = sy * ry;
		tall.x = sx * rx;
		tall.y = sy * ( ry - 2.5 );
		wide.color = tint;
		tall.color = tint;
		wide.alpha = .85 + .07 * stage;
		tall.alpha = wide.alpha;
	}
}

lockDisplay( player, launcher )
{
	bars = undefined;
	last = -1;
	for ( ;; )
	{
		active = isdefined( player ) && !level.gameEnded;
		if ( !active || !isalive( player ) || player.sessionstate != "playing" ||
			player getcurrentweapon() != launcher || player playerads() < .95 ||
			player getweaponammoclip( launcher ) < 1 ||
			( isdefined( player.laststand ) && player.laststand ) ||
			( isdefined( player.infinalstand ) && player.infinalstand ) )
		{
			if ( isdefined( bars ) )
			{
				foreach ( item in bars )
				{
					if ( isdefined( item ) )
						item destroy();
				}
				bars = undefined;
				last = -1;
			}
			if ( !active )
				return;
			wait .1;
			continue;
		}
		if ( !isdefined( bars ) )
			bars = player lockCorners();
		stage = 0;
		if ( isdefined( player.stingerTarget ) && isdefined( player.stingerStage ) &&
			( player.stingerStage == 1 || player.stingerStage == 2 ) )
			stage = player.stingerStage;
		if ( last != stage )
		{
			placeLock( bars, stage );
			last = stage;
		}
		wait .05;
	}
}
