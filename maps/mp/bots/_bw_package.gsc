// Strike packages belong to a player and prestige. A weapon-only class
// change must never reset a support counter, change the next package or
// charge an unlock point. Bonuses and rewards in play still belong to
// bw_strikes::beginKit, including its team and death handling.
human()
{
	return !self istestclient();
}

encode( ids, tier )
{
	return "pack1," + tier + "," + ids[0] + "," + ids[1] + "," + ids[2];
}

decode( data, tier )
{
	if ( !isdefined( data ) || data.size > 144 )
		return undefined;
	fields = strtok( data, "," );
	if ( fields.size != 5 )
		return undefined;
	ids = [];
	for ( i = 0; i < 3; i++ )
	{
		id = fields[2 + i];
		if ( !isdefined( level.bw_defs[id] ) )
			return undefined;
		ids[i] = id;
	}
	if ( encode( ids, tier ) != data )
		return undefined;
	return ids;
}

// A class preference predates account packages. Import it only on the
// first tier encountered, even if a starter trio is legal after prestige.
migrated( tier, prefix )
{
	for ( i = 0; i <= 10; i++ )
	{
		if ( i == tier )
			continue;
		key = "package_" + i;
		if ( isdefined( prefix ) && fileexists( prefix + key + ".txt" ) )
			return true;
		if ( isdefined( self scripts\mp\bw_arsenal::recall( 0, key ) ) )
			return true;
	}
	return false;
}

// Only the first usable previous choice seeds a missing player record.
// Scan in class order, never in the order clients happen to request slots.
// Keep the original preference files intact until their weapons are edited.
prior()
{
	for ( i = 0; i < 15; i++ )
	{
		if ( !self maps\mp\bots\_bw_classlink::classAvailable( i ) )
			continue;
		file = self maps\mp\bots\_bw_classlink::pathFor( i );
		if ( isdefined( file ) && fileexists( file ) )
		{
			data = fileread( file );
			if ( !isdefined( data ) || data.size > 480 )
				continue;
			values = strtok( data, "," );
			if ( !( ( values.size == 12 && values[0] == "bw1" ) || ( values.size == 13 && values[0] == "bw2" ) ) )
				continue;
			ids = [];
			for ( j = 0; j < 3; j++ )
				ids[j] = values[7 + j];
		}
		else
			ids = self scripts\mp\bw_arsenal::recall( i, "package" );
		if ( isdefined( self scripts\mp\bw_strikes::checkedKit( ids, true ) ) )
			return ids;
	}
	return undefined;
}

persist( book, ids )
{
	data = encode( ids, book.tier );
	self scripts\mp\bw_arsenal::keep( 0, book.key, data );
	if ( !isdefined( book.file ) )
		return true;
	if ( isdefined( book.invalid ) )
		return false;
	if ( fileexists( book.file ) )
	{
		if ( !isdefined( book.previous ) || fileread( book.file ) != book.previous )
			return false;
		if ( book.previous == data )
			return true;
	}
	else if ( isdefined( book.previous ) )
		return false;
	filewrite( book.file, data, "write" );
	if ( !fileexists( book.file ) || fileread( book.file ) != data )
		return false;
	book.previous = data;
	return true;
}

load()
{
	if ( !self human() || !isdefined( level.bw_strikes ) )
		return;
	tier = self getplayerdata( "prestige" );
	if ( isdefined( self.bw_package ) && self.bw_package.tier == tier )
		return;
	self.pers["bw_set"] = undefined;
	book = spawnstruct();
	book.tier = tier;
	book.key = "package_" + tier;
	ids = undefined;
	prefix = undefined;
	book.file = self maps\mp\bots\_bw_classlink::pathFor( 0 );
	self.bw_package = book;
	if ( isdefined( book.file ) )
	{
		prefix = getsubstr( book.file, 0, book.file.size - 6 ) + "_";
		book.file = prefix + book.key + ".txt";
	}
	if ( isdefined( book.file ) && fileexists( book.file ) )
	{
		book.previous = fileread( book.file );
		ids = decode( book.previous, tier );
		if ( !isdefined( ids ) )
			book.invalid = true;
	}
	else
	{
		cached = self scripts\mp\bw_arsenal::recall( 0, book.key );
		if ( isdefined( cached ) && cached.size == 5 )
			ids = decode( cached[0] + "," + cached[1] + "," + cached[2] + "," + cached[3] + "," + cached[4], tier );
		else if ( !self migrated( tier, prefix ) )
		{
			ids = self prior();
			if ( isdefined( ids ) )
				self persist( book, ids );
		}
	}
	// A temporary map restriction must not replace the saved preference.
	if ( isdefined( ids ) && isdefined( self scripts\mp\bw_strikes::checkedKit( ids, true ) ) )
		self.pers["bw_set"] = ids;
}

publish()
{
	if ( !self human() || !isdefined( level.bw_strikes ) )
		return;
	self load();
	ids = self.pers["bw_set"];
	if ( !isdefined( ids ) )
	{
		kit = self scripts\mp\bw_strikes::classicKit();
		if ( isdefined( kit ) )
			ids = kit.ids;
		else
			ids = strtok( "none,none,none", "," );
	}
	self setclientdvars( "bwh_x", ids[0], "bwh_y", ids[1], "bwh_z", ids[2], "bwh_tier", self.bw_package.tier );
}

select( ids )
{
	if ( !isdefined( level.bw_strikes ) || !isdefined( self scripts\mp\bw_strikes::kit( ids ) ) )
		return false;
	self load();
	self.pers["bw_set"] = ids;
	if ( self human() )
	{
		if ( !self persist( self.bw_package, ids ) )
			self iprintln( "Strike package saved for this session only." );
		self publish();
		self setclientdvar( "bwg_dirty", 0 );
	}
	return true;
}

apply( batch )
{
	if ( !batch.package )
		return;
	if ( batch.series.size == 3 && isdefined( batch.series[0] ) && isdefined( batch.series[1] ) &&
		isdefined( batch.series[2] ) && self select( batch.series ) )
		return;
	self publish();
	self setclientdvar( "bwg_dirty", 0 );
	self iprintln( "Strike package unavailable. Check your unlocked rewards." );
}
