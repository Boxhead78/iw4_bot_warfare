// One balance across all packages. Derive grants from the current career.
// A prestige tier owns an independent purchase history.
milestones()
{
	return strtok( "5,7,10,11,13,15,17,19,23,25,27,29,31,33,35,37,41,43,47,49,51,53,55,57,59,63,65,66,68,69,71,75,77,81,83,85,89,91,95,99", "," );
}

catalogue()
{
	return strtok( "counter,sentry,precision,harrier,heli,emergency,pave,bomber,chopper,ac130,emp,nuke,ims,strafe,overwatch,reaper,assaultdrone,jugger,osprey,trap,recon,advanced,remote,escort,reconarmor,rcxd,hunter,napalm,hellstorm,valkyrie,guardian,mortar,deathmachine,dragonfire,warmachine,stealthhelo,dogs,gunship,swarm,moab", "," );
}

// Read MW2 ownership directly, once per connection and prestige.
// The three MW2 starter series and both free Support items cost nothing.
// Platform purchases and purchases from this server share one allowance.
stock()
{
	return strtok( "counter,sentry,precision,harrier,heli,emergency,pave,bomber,chopper,ac130,emp,nuke", "," );
}

inherit( native, order )
{
	// A later MW2 purchase outside this mod can overlap an existing
	// receipt. Count the item once and retain the other receipts in order.
	unique = [];
	foreach ( id in order )
	{
		if ( !isdefined( native[id] ) && paid( id ) )
			unique[unique.size] = id;
	}
	return unique;
}

allowance( book, rank )
{
	available = earned( rank ) - book.native.size;
	if ( available < 0 )
		return 0;
	return available;
}

paid( id )
{
	if ( !isdefined( id ) )
		return false;
	foreach ( key in catalogue() )
	{
		if ( key == id )
			return true;
	}
	return false;
}

earned( rank )
{
	count = 0;
	foreach ( step in milestones() )
	{
		if ( rank < int( step ) )
			break;
		count++;
	}
	return count;
}

rank()
{
	return maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
}

// A saved order has no balance field. A lower rank temporarily suspends
// the newest entries without granting a second point when XP is restored.
owns( order, allowance, id )
{
	for ( i = 0; i < order.size && i < allowance; i++ )
	{
		if ( order[i] == id )
			return true;
	}
	return false;
}

decode( data, prestige )
{
	if ( !isdefined( data ) || data.size > 480 )
		return undefined;
	parts = strtok( data, "," );
	if ( parts.size < 2 || parts.size > 48 || parts[0] != "points1" || parts[1] != "" + prestige )
		return undefined;
	order = [];
	check = "points1," + prestige;
	for ( i = 2; i < parts.size; i++ )
	{
		id = parts[i];
		if ( ( !paid( id ) && id != "vest" && id != "sam" ) || owns( order, order.size, id ) )
			return undefined;
		order[order.size] = id;
		check += "," + id;
	}
	if ( data != check )
		return undefined;
	return order;
}

encode( order, prestige )
{
	data = "points1," + prestige;
	foreach ( id in order )
		data += "," + id;
	return data;
}

// Produce a new list so a rejected request cannot partially spend points.
extend( order, allowance, requested )
{
	if ( !isdefined( order ) || !isdefined( requested ) || !requested.size || requested.size > 46 )
		return undefined;
	next = [];
	foreach ( old in order )
		next[next.size] = old;
	foreach ( id in requested )
	{
		if ( !paid( id ) )
			return undefined;
		if ( owns( next, allowance, id ) )
			continue;
		if ( next.size >= allowance )
			return undefined;
		next[next.size] = id;
	}
	return next;
}

account()
{
	prestige = self getplayerdata( "prestige" );
	if ( isdefined( self.bw_points ) && self.bw_points.prestige == prestige )
		return self.bw_points;
	book = spawnstruct();
	book.prestige = prestige;
	book.order = [];
	book.key = "points_" + prestige;
	book.file = self maps\mp\bots\_bw_classlink::pathFor( 0 );
	if ( isdefined( book.file ) )
	{
		book.file = getsubstr( book.file, 0, book.file.size - 6 ) + "_" + book.key + ".txt";
		if ( fileexists( book.file ) )
		{
			book.previous = fileread( book.file );
			if ( !isdefined( book.previous ) )
				book.invalid = true;
		}
	}
	data = book.previous;
	if ( !isdefined( data ) )
	{
		cached = self scripts\mp\bw_arsenal::recall( 0, book.key );
		if ( isdefined( cached ) && cached.size > 1 )
		{
			data = cached[0];
			for ( i = 1; i < cached.size; i++ )
				data += "," + cached[i];
		}
	}
	if ( isdefined( data ) )
	{
		saved = decode( data, prestige );
		if ( isdefined( saved ) )
			book.order = saved;
		else
			book.invalid = true;
	}
	book.native = [];
	if ( !self istestclient() && isdefined( level.bw_defs ) )
	{
		foreach ( id in stock() )
		{
			if ( self getplayerdata( "killstreakUnlocked", level.bw_defs[id].native ) )
				book.native[id] = true;
		}
	}
	book.order = inherit( book.native, book.order );
	self.bw_points = book;
	return book;
}

has( id )
{
	book = self account();
	return isdefined( book.native[id] ) || ( !isdefined( book.invalid ) && owns( book.order, allowance( book, self rank() ), id ) );
}

balance()
{
	book = self account();
	free = allowance( book, self rank() ) - book.order.size;
	if ( free < 0 )
		return 0;
	return free;
}

ownedNow( book, count, key )
{
	return isdefined( book.native[key] ) || owns( book.order, count, key );
}

// A snapshot can refresh the lobby without erasing unsubmitted choices.
// Use the server's own XP and prestige. Never trust a client balance.
sync()
{
	if ( self istestclient() )
		return;
	book = self account();
	count = allowance( book, self rank() );
	if ( isdefined( book.invalid ) )
		count = 0;
	keys = catalogue();
	for ( i = 0; i + 7 < keys.size; i += 8 )
	{
		self setclientdvars( "bwk_" + keys[i], int( ownedNow( book, count, keys[i] ) ),
			"bwk_" + keys[i + 1], int( ownedNow( book, count, keys[i + 1] ) ),
			"bwk_" + keys[i + 2], int( ownedNow( book, count, keys[i + 2] ) ),
			"bwk_" + keys[i + 3], int( ownedNow( book, count, keys[i + 3] ) ),
			"bwk_" + keys[i + 4], int( ownedNow( book, count, keys[i + 4] ) ),
			"bwk_" + keys[i + 5], int( ownedNow( book, count, keys[i + 5] ) ),
			"bwk_" + keys[i + 6], int( ownedNow( book, count, keys[i + 6] ) ),
			"bwk_" + keys[i + 7], int( ownedNow( book, count, keys[i + 7] ) ) );
	}
	for ( ; i < keys.size; i++ )
		self setclientdvar( "bwk_" + keys[i], int( ownedNow( book, count, keys[i] ) ) );
	self setclientdvars( "bwk_prestige", book.prestige, "bwk_invalid", int( isdefined( book.invalid ) ) );
}

// Only persist a fully validated order. Never overwrite unknown data or
// a more recent order loaded by a second connection.
commitOrder( book, next )
{
	data = encode( next, book.prestige );
	if ( isdefined( book.file ) )
	{
		if ( fileexists( book.file ) != isdefined( book.previous ) )
			return false;
		if ( isdefined( book.previous ) && fileread( book.file ) != book.previous )
			return false;
		filewrite( book.file, data, "write" );
		if ( !fileexists( book.file ) || fileread( book.file ) != data )
			return false;
		book.previous = data;
	}
	self scripts\mp\bw_arsenal::keep( 0, book.key, data );
	book.order = next;
	return true;
}

spend( requested )
{
	if ( self istestclient() || !getdvarint( "bw_arsenal" ) || !isdefined( level.bw_strikes ) ||
		!getdvarint( "bw_pointstreaks" ) || level.gameEnded || isdefined( self.bw_replay ) )
		return false;
	book = self account();
	if ( isdefined( book.invalid ) || book.prestige < 0 || book.prestige > level.maxprestige )
		return false;
	cart = [];
	foreach ( key in requested )
	{
		if ( !isdefined( book.native[key] ) )
			cart[cart.size] = key;
	}
	if ( !cart.size )
		return true;
	next = extend( book.order, allowance( book, self rank() ), cart );
	if ( !isdefined( next ) )
		return false;
	if ( next.size == book.order.size )
		return true;
	old = book.order.size;
	for ( i = old; i < next.size; i++ )
	{
		if ( !isdefined( level.bw_defs[next[i]] ) )
			return false;
	}
	if ( !self commitOrder( book, next ) )
	{
		self.bw_points = undefined;
		return false;
	}
	if ( next.size == old + 1 )
	{
		d = level.bw_defs[next[old]];
		self thread scripts\mp\bw_arsenal::notice( "Killstreak unlocked", d.label, scripts\mp\bw_strikes::rewardIcon( d ), true );
	}
	else
		self thread scripts\mp\bw_arsenal::notice( "Killstreaks unlocked", ( next.size - old ) + " new rewards", undefined, true );
	return true;
}

confirm( requested )
{
	if ( !isdefined( requested ) || !requested.size || self istestclient() )
		return;
	accepted = self spend( requested );
	self sync();
	foreach ( key in requested )
	{
		if ( paid( key ) )
			self setclientdvar( "bwu_" + key, 0 );
	}
	if ( !accepted )
		self iprintln( "Unable to unlock. Check your killstreak unlock points." );
}

// A live purchase is a single explicit response from the confirmation
// dialog. Opening, focusing or equipping a reward never spends a point.
purchase( reply )
{
	if ( !isdefined( reply ) || reply.size < 5 || reply.size > 24 || getsubstr( reply, 0, 4 ) != "buy_" )
		return false;
	id = getsubstr( reply, 4, reply.size );
	if ( !paid( id ) || self istestclient() )
		return true;
	if ( isdefined( self.bw_last_purchase ) && self.bw_last_purchase == gettime() )
		return true;
	self.bw_last_purchase = gettime();
	list = [];
	list[0] = id;
	self confirm( list );
	return true;
}

listen( batch, key )
{
	self endon( "disconnect" );
	self endon( "bw_packet_done" );
	level endon( "game_ended" );
	self waittillmatch( "menuresponse", "bw_packet", "buy_" + key );
	batch.cart[batch.cart.size] = key;
}

promoted( last, now )
{
	if ( self istestclient() || !getdvarint( "bw_pointstreaks" ) || !getdvarint( "bw_arsenal" ) )
		return;
	self sync();
	if ( earned( now ) > earned( last ) && now <= last + 2 )
		self thread scripts\mp\bw_arsenal::notice( "Killstreak unlock point", "Assault or Support   /   Level " + now, undefined, true );
}
