// Separate Expert progress for each additional primary. IW4's platform
// still owns the original weapon, its stock attachments and its class data.
// Do not derive a finish from a platform challenge or a client dvar.
primary( id )
{
	return isdefined( id ) && maps\mp\bots\_bw_profiles::profileLevel( id ) > 1 &&
		scripts\mp\bw_arsenal::weaponSlot( id ) == 0;
}

// Model slots are camoTable indices. The two tiger slots are deliberately
// ordered differently in unlockTable and in the Create-a-Class popup.
target( slot )
{
	switch ( slot )
	{
		case 0:
		case 2:
		case 3: return 0;
		case 1: return 5;
		case 4: return 15;
		case 5: return 30;
		case 7: return 75;
		case 6: return 150;
		case 8: return 250;
	}
	return -1;
}

encode( counts, prestige )
{
	data = "paint1," + prestige;
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		if ( isdefined( counts[id] ) && counts[id] > 0 )
			data += "," + id + "," + counts[id];
	}
	return data;
}

// Keys stay symbolic across new weapons and catalog reordering. Preserve
// malformed files, data from another prestige and concurrent disk edits.
decode( data, prestige )
{
	if ( !isdefined( data ) || data.size > 4096 )
		return undefined;
	parts = strtok( data, "," );
	check = "paint1," + prestige;
	if ( parts.size < 2 || parts.size % 2 || parts[0] + "," + parts[1] != check )
		return undefined;
	counts = [];
	for ( i = 2; i < parts.size; i += 2 )
	{
		id = parts[i];
		value = parts[i + 1];
		if ( !primary( id ) || isdefined( counts[id] ) || value.size > 6 )
			return undefined;
		for ( j = 0; j < value.size; j++ )
		{
			if ( !issubstr( "0123456789", getsubstr( value, j, j + 1 ) ) )
				return undefined;
		}
		if ( int( value ) < 1 )
			return undefined;
		counts[id] = int( value );
		check += "," + id + "," + counts[id];
	}
	if ( data != check )
		return undefined;
	return counts;
}

progress()
{
	prestige = self getplayerdata( "prestige" );
	if ( isdefined( self.bw_paint ) && self.bw_paint.prestige == prestige )
		return self.bw_paint;
	book = spawnstruct();
	book.prestige = prestige;
	book.counts = [];
	book.key = "paint_" + prestige;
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
	if ( !isdefined( data ) && !isdefined( book.invalid ) )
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
			book.counts = saved;
		else
			book.invalid = true;
	}
	self.bw_paint = book;
	return book;
}

save( book )
{
	if ( self istestclient() || isdefined( book.invalid ) )
		return;
	data = encode( book.counts, book.prestige );
	self scripts\mp\bw_arsenal::keep( 0, book.key, data );
	if ( !isdefined( book.file ) )
		return;
	exists = fileexists( book.file );
	if ( exists != isdefined( book.previous ) || ( exists && fileread( book.file ) != book.previous ) )
	{
		book.invalid = true;
		return;
	}
	filewrite( book.file, data, "write" );
	if ( !fileexists( book.file ) || fileread( book.file ) != data )
	{
		book.invalid = true;
		return;
	}
	book.previous = data;
}

countFor( book, id )
{
	if ( !isdefined( book.counts[id] ) )
		return 0;
	return book.counts[id];
}

sync()
{
	if ( self istestclient() )
		return;
	book = self progress();
	keys = maps\mp\bots\_bw_profiles::ids();
	for ( i = 0; i + 3 < keys.size; i += 4 )
	{
		self setclientdvars( "bwc_" + keys[i], countFor( book, keys[i] ),
			"bwc_" + keys[i + 1], countFor( book, keys[i + 1] ),
			"bwc_" + keys[i + 2], countFor( book, keys[i + 2] ),
			"bwc_" + keys[i + 3], countFor( book, keys[i + 3] ) );
	}
	for ( ; i < keys.size; i++ )
		self setclientdvar( "bwc_" + keys[i], countFor( book, keys[i] ) );
	self setclientdvar( "bwc_prestige", book.prestige );
}

eligible( id, value )
{
	if ( !isdefined( value ) || value == "none" )
		return true;
	if ( !primary( id ) || !isstring( value ) || value.size != 1 || !issubstr( "12345678", value ) )
		return false;
	return countFor( self progress(), id ) >= target( int( value ) );
}

selection( choice )
{
	if ( isdefined( choice ) && isdefined( choice.paint ) && self eligible( choice.gun, choice.paint ) )
		return choice.paint;
	return "none";
}

equipped( index, id, choice )
{
	if ( !primary( id ) )
		return 0;
	if ( !isdefined( choice ) && self istestclient() )
	{
		// Keep the same choice between lives. Newly earned patterns enter
		// the draw on the next spawn. Test clients never have disk files.
		book = self progress();
		count = countFor( book, id );
		skins = [];
		for ( i = 0; i <= 8; i++ )
		{
			if ( count >= target( i ) )
				skins[skins.size] = i;
		}
		key = "bw_skin_" + index + "_" + id + "_" + skins.size;
		if ( !isdefined( self.pers[key] ) )
			self.pers[key] = skins[randomint( skins.size )];
		return self.pers[key];
	}
	value = self selection( choice );
	if ( value == "none" || !isdefined( choice ) || choice.gun != id )
		return 0;
	return int( value );
}

// Keep IW4's own kill, XP, Marksman, attachment and class-wide challenges.
// Its ordinary stats see the platform name. For a profile headshot, make
// the two platform-specific Expert challenges ineligible for this one
// invocation of ch_kills. This is the player's in-memory eligibility
// cache, never an edit to challengeState, challengeProgress or XP.
install()
{
	if ( !isdefined( level.missionCallbacks ) || !isdefined( level.missionCallbacks["playerKilled"] ) )
		return;
	for ( i = 0; i < level.missionCallbacks["playerKilled"].size; i++ )
	{
		if ( level.missionCallbacks["playerKilled"][i] == maps\mp\gametypes\_missions::ch_kills )
		{
			level.missionCallbacks["playerKilled"][i] = ::routeExpert;
			return;
		}
	}
}

routeExpert( data )
{
	if ( data.sMeansOfDeath == "MOD_HEAD_SHOT" && isdefined( data.victim ) && isdefined( data.victim.bw_mastery ) )
	{
		hit = data.victim.bw_mastery;
		if ( isdefined( hit.actor ) && isdefined( data.attacker ) && data.attacker == hit.actor &&
			hit.stat == data.sWeapon && data.time == hit.at && primary( hit.id ) )
		{
			player = data.attacker;
			data.victim.bw_mastery = undefined;
			platform = maps\mp\bots\_bw_profiles::base( hit.id );
			expert = "ch_expert_" + platform;
			veteran = "pr_expert_" + platform;
			a = player.challengeData[expert];
			b = player.challengeData[veteran];
			if ( isdefined( a ) )
				player.challengeData[expert] = 0;
			if ( isdefined( b ) )
				player.challengeData[veteran] = 0;
			// ch_kills processes Expert synchronously. A separate child
			// thread ensures restoration before any subsequent frame.
			thread maps\mp\gametypes\_missions::ch_kills( data );
			if ( isdefined( a ) )
				player.challengeData[expert] = a;
			if ( isdefined( b ) )
				player.challengeData[veteran] = b;
			player notify( "bw_expert_routed", hit.id, platform );
			return;
		}
	}
	maps\mp\gametypes\_missions::ch_kills( data );
}

// Called once at the native obituary, after Last Stand attribution and
// IW4's headshot override. A piercing headshot may kill several enemies.
// Each victim owns a separate, single-use fatal-hit record.
headshot( victim, id )
{
	if ( !primary( id ) || !isdefined( victim ) || !isplayer( victim ) || victim == self ||
		level.gameEnded || victim maps\mp\gametypes\_damage::isSwitchingTeams() ||
		maps\mp\gametypes\_damage::isFriendlyFire( victim, self ) )
		return;
	book = self progress();
	count = countFor( book, id );
	if ( count >= 999999 )
		return;
	count++;
	book.counts[id] = count;
	self notify( "bw_headshot", id, count );
	if ( self istestclient() )
		return;
	self save( book );
	self setclientdvars( "bwc_" + id, count, "bwc_prestige", book.prestige );
	for ( i = 1; i <= 8; i++ )
	{
		if ( count != target( i ) )
			continue;
		title = tablelookupistring( "mp/camoTable.csv", 0, "" + i, 2 );
		self thread scripts\mp\bw_arsenal::notice( scripts\mp\bw_arsenal::gunName( id ),
			title, maps\mp\bots\_bw_profiles::promotionBadge( id ), true );
		break;
	}
}
