// Separate progression for the added Assault and Support rewards. Derive
// the grant from current XP so reconnects and repeated promotions are safe.
// The new milestones avoid the original token grants and weapon levels.
// A prestige tier owns an independent purchase history.
milestones()
{
	return strtok( "5,11,17,25,31,37,43,49,57,65,71,77,83,89,95,99", "," );
}

catalogue()
{
	return strtok( "ims,strafe,overwatch,reaper,assaultdrone,jugger,osprey,vest,trap,sam,recon,advanced,remote,escort,reconarmor,moab", "," );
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
	if ( !isdefined( data ) || data.size > 256 )
		return undefined;
	parts = strtok( data, "," );
	if ( parts.size < 2 || parts.size > 18 || parts[0] != "points1" || parts[1] != "" + prestige )
		return undefined;
	order = [];
	check = "points1," + prestige;
	for ( i = 2; i < parts.size; i++ )
	{
		id = parts[i];
		if ( !paid( id ) || owns( order, order.size, id ) )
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
	if ( !isdefined( order ) || !isdefined( requested ) || !requested.size || requested.size > 16 )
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
	self.bw_points = book;
	return book;
}

has( id )
{
	book = self account();
	return !isdefined( book.invalid ) && owns( book.order, earned( self rank() ), id );
}

balance()
{
	book = self account();
	free = earned( self rank() ) - book.order.size;
	if ( free < 0 )
		return 0;
	return free;
}

// A snapshot can refresh the lobby without erasing unsubmitted choices.
// Use the server's own XP and prestige. Never trust a client balance.
sync()
{
	if ( self istestclient() )
		return;
	book = self account();
	count = earned( self rank() );
	if ( isdefined( book.invalid ) )
		count = 0;
	keys = catalogue();
	for ( i = 0; i < keys.size; i += 8 )
	{
		self setclientdvars( "bwk_" + keys[i], int( owns( book.order, count, keys[i] ) ),
			"bwk_" + keys[i + 1], int( owns( book.order, count, keys[i + 1] ) ),
			"bwk_" + keys[i + 2], int( owns( book.order, count, keys[i + 2] ) ),
			"bwk_" + keys[i + 3], int( owns( book.order, count, keys[i + 3] ) ),
			"bwk_" + keys[i + 4], int( owns( book.order, count, keys[i + 4] ) ),
			"bwk_" + keys[i + 5], int( owns( book.order, count, keys[i + 5] ) ),
			"bwk_" + keys[i + 6], int( owns( book.order, count, keys[i + 6] ) ),
			"bwk_" + keys[i + 7], int( owns( book.order, count, keys[i + 7] ) ) );
	}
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
	next = extend( book.order, earned( self rank() ), requested );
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
