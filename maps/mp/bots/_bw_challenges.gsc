// IW4's stat enum describes the native platforms only. Store progress for
// each additional weapon server-side. No client menu value grants an item.
parts()
{
	return strtok( "reflex,silencer,fmj,xmags,eotech,acog,thermal,heartbeat,grip,rof", "," );
}

bit( part )
{
	switch ( part )
	{
		case "reflex": return 1;
		case "silencer": return 2;
		case "fmj": return 4;
		case "xmags": return 8;
		case "eotech": return 16;
		case "acog": return 32;
		case "thermal": return 64;
		case "heartbeat": return 128;
		case "grip": return 256;
		case "rof": return 512;
	}
	return 0;
}

// Stable groups keep the string used for a single save below 1 KiB even
// with every weapon complete. Never renumber a gun when the list changes.
page( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) )
		return 7;
	head = getsubstr( id, 0, 1 );
	if ( issubstr( "abcde", head ) )
		return 0;
	if ( issubstr( "fghijkl", head ) )
		return 1;
	if ( head == "m" )
	{
		if ( id.size > 1 && issubstr( "01234", getsubstr( id, 1, 2 ) ) )
			return 2;
		return 3;
	}
	if ( issubstr( "nopqr", head ) )
		return 4;
	if ( head == "s" )
		return 5;
	return 6;
}

emptyRecord()
{
	row = spawnstruct();
	row.kills = 0;
	row.heads = 0;
	row.owned = 0;
	row.tasks = 0;
	row.rapid = 0;
	row.veteran = 0;
	row.master = 0;
	return row;
}

encodeWeapon( id, row )
{
	return "," + id + "," + row.kills + "," + row.heads + "," + row.owned + "," + row.tasks + "," +
		row.rapid + "," + row.veteran + "," + row.master;
}

encode( sheet )
{
	result = "arms1," + sheet.prestige + "," + sheet.index;
	foreach ( id in sheet.ids )
	{
		text = encodeWeapon( id, sheet.rows[id] );
		if ( result.size + text.size > 1022 )
			return undefined;
		result += text;
	}
	return result;
}

// Only the anti-air prestige challenge reaches a fourth tier at 5000.
// The ordinary seven-page ledger retains the original bounds.
veteranLimit( id )
{
	if ( maps\mp\bots\_bw_secondary::known( id ) && level.bw_side[id].platform == "stinger" )
		return 5000;
	return 2500;
}

readCount( value, maxValue )
{
	if ( !value.size || value.size > 8 )
		return -1;
	for ( i = 0; i < value.size; i++ )
	{
		if ( !issubstr( "0123456789", getsubstr( value, i, i + 1 ) ) )
			return -1;
	}
	n = int( value );
	if ( n > maxValue || "" + n != value )
		return -1;
	return n;
}

// Reject bits that would equip an unsupported item. Each packed
// counter has a different limit in the stock multiplayer tables.
validRecord( id, row )
{
	if ( row.kills < 0 || row.heads < 0 || row.owned < 0 || row.tasks < 0 || row.rapid < 0 ||
		row.veteran < 0 || row.master < 0 )
		return false;
	if ( row.tasks % 64 > 40 || int( row.tasks / 64 ) % 64 > 60 ||
		int( row.tasks / 4096 ) % 64 > 15 || int( row.tasks / 262144 ) > 20 )
		return false;
	if ( row.owned )
	{
		foreach ( option in parts() )
		{
			if ( ( row.owned & bit( option ) ) && !maps\mp\bots\_bw_profiles::supports( id, option ) )
				return false;
		}
	}
	return true;
}

// The sheet and the preview share an object. A failed compare/write must
// never grant an unlock in RAM, nor pay XP for an unsaved challenge.
copyRecord( src )
{
	row = spawnstruct();
	row.kills = src.kills;
	row.heads = src.heads;
	row.owned = src.owned;
	row.tasks = src.tasks;
	row.rapid = src.rapid;
	row.veteran = src.veteran;
	row.master = src.master;
	return row;
}

// Parse in a temporary set. A corrupt file must grant no parts, must
// never be partially applied, and must not be overwritten on the next kill.
decode( data, prestige, index )
{
	if ( !isdefined( data ) || data.size > 1022 )
		return undefined;
	fields = strtok( data, "," );
	check = "arms1," + prestige + "," + index;
	if ( fields.size < 3 || ( fields.size - 3 ) % 8 || fields[0] + "," + fields[1] + "," + fields[2] != check )
		return undefined;
	rows = [];
	for ( i = 3; i < fields.size; i += 8 )
	{
		id = fields[i];
		if ( maps\mp\bots\_bw_secondary::record( id ) != id ||
			maps\mp\bots\_bw_profiles::profileLevel( id ) <= 1 || page( id ) != index || isdefined( rows[id] ) )
			return undefined;
		row = emptyRecord();
		row.kills = readCount( fields[i + 1], 2500 );
		row.heads = readCount( fields[i + 2], 500 );
		row.owned = readCount( fields[i + 3], 1023 );
		row.tasks = readCount( fields[i + 4], 16777215 );
		row.rapid = readCount( fields[i + 5], 30 );
		row.veteran = readCount( fields[i + 6], veteranLimit( id ) );
		row.master = readCount( fields[i + 7], 1000 );
		if ( !validRecord( id, row ) )
			return undefined;
		rows[id] = row;
		check += encodeWeapon( id, row );
	}
	if ( data != check )
		return undefined;
	return rows;
}

loadPage( prestige, index )
{
	sheet = spawnstruct();
	sheet.index = index;
	sheet.prestige = prestige;
	sheet.key = "arms_" + prestige + "_" + index;
	sheet.ids = [];
	sheet.rows = [];
	sheet.file = self maps\mp\bots\_bw_classlink::pathFor( 0 );
	if ( isdefined( sheet.file ) )
	{
		sheet.file = getsubstr( sheet.file, 0, sheet.file.size - 6 ) + "_" + sheet.key + ".txt";
		if ( fileexists( sheet.file ) )
		{
			sheet.previous = fileread( sheet.file );
			if ( !isdefined( sheet.previous ) )
				sheet.invalid = true;
		}
	}
	data = sheet.previous;
	if ( !isdefined( data ) && !isdefined( sheet.invalid ) )
	{
		key = self scripts\mp\bw_arsenal::sessionKey( 0, sheet.key );
		if ( isdefined( key ) && storagehas( key ) )
			data = storageget( key );
	}
	if ( isdefined( data ) )
	{
		rows = decode( data, prestige, index );
		if ( isdefined( rows ) )
			sheet.rows = rows;
		else
			sheet.invalid = true;
	}
	return sheet;
}

savePage( sheet )
{
	if ( isdefined( sheet.invalid ) )
		return false;
	data = encode( sheet );
	if ( !isdefined( data ) )
	{
		sheet.invalid = true;
		return false;
	}
	if ( isdefined( sheet.file ) )
	{
		exists = fileexists( sheet.file );
		if ( exists != isdefined( sheet.previous ) || ( exists && fileread( sheet.file ) != sheet.previous ) )
		{
			sheet.invalid = true;
			return false;
		}
		filewrite( sheet.file, data, "write" );
		if ( !fileexists( sheet.file ) || fileread( sheet.file ) != data )
		{
			sheet.invalid = true;
			return false;
		}
		sheet.previous = data;
	}
	self scripts\mp\bw_arsenal::keep( 0, sheet.key, data );
	return true;
}

// The original platform counters cannot be split retrospectively. Take
// one snapshot of usable parts, never copy a kill or pay retroactive XP.
seed( id, legacy, paint )
{
	row = emptyRecord();
	parent = maps\mp\bots\_bw_profiles::base( id );
	if ( legacy )
	{
		foreach ( option in parts() )
		{
			if ( maps\mp\bots\_bw_profiles::supports( id, option ) && self isitemunlocked( parent + " " + option ) )
				row.owned += bit( option );
		}
	}
	if ( maps\mp\bots\_bw_paint::primary( id ) )
		row.heads = min( 500, maps\mp\bots\_bw_paint::countFor( paint, id ) );
	return row;
}

ledgerIDs()
{
	return maps\mp\bots\_bw_secondary::append( maps\mp\bots\_bw_profiles::standardIDs(), undefined, true );
}

progress()
{
	prestige = self getplayerdata( "prestige" );
	if ( isdefined( self.bw_drills ) && self.bw_drills.prestige == prestige )
		return self.bw_drills;
	book = spawnstruct();
	book.prestige = prestige;
	book.pages = [];
	book.rows = [];
	paint = self maps\mp\bots\_bw_paint::progress();
	// The seven existing pages retain their previous membership and keys.
	maps\mp\bots\_bw_secondary::load();
	pages = 7;
	if ( level.bw_sideKeys.size )
		pages++;
	for ( i = 0; i < pages; i++ )
		book.pages[i] = self loadPage( prestige, i );
	foreach ( id in ledgerIDs() )
	{
		sheet = book.pages[page( id )];
		sheet.ids[sheet.ids.size] = id;
	}
	foreach ( sheet in book.pages )
	{
		// Veteran and Master start on the first prestige. Unlike the
		// ordinary challenges, their counts survive subsequent resets.
		old = undefined;
		if ( !sheet.rows.size && prestige > 1 )
		{
			for ( i = prestige - 1; i > 0; i-- )
			{
				old = self loadPage( i, sheet.index );
				if ( old.rows.size || isdefined( old.invalid ) )
					break;
			}
		}
		legacy = !sheet.rows.size && !isdefined( sheet.invalid ) && ( !isdefined( old ) || !old.rows.size );
		changed = false;
		foreach ( id in sheet.ids )
		{
			if ( !isdefined( sheet.rows[id] ) )
			{
				row = self seed( id, legacy, paint );
				if ( isdefined( old ) && isdefined( old.rows[id] ) )
				{
					row.veteran = old.rows[id].veteran;
					row.master = old.rows[id].master;
				}
				sheet.rows[id] = row;
				changed = true;
			}
			book.rows[id] = sheet.rows[id];
		}
		if ( changed && !isdefined( sheet.invalid ) )
			self savePage( sheet );
	}
	self.bw_drills = book;
	return book;
}

// Ten availability bits and the kill count fit in 22 bits. The four
// attachment objectives each occupy six bits. Both values are exact even
// in the single-precision expressions used by the native class editor.
summary( row )
{
	return row.kills * 1024 + row.owned;
}

sync()
{
	if ( self istestclient() || !getdvarint( "bw_weapon_profiles" ) )
		return;
	book = self progress();
	keys = ledgerIDs();
	for ( i = 0; i + 3 < keys.size; i += 4 )
	{
		a = keys[i];
		b = keys[i + 1];
		c = keys[i + 2];
		d = keys[i + 3];
		self setclientdvars( "bwd_" + a, summary( book.rows[a] ), "bwq_" + a, book.rows[a].tasks,
			"bwd_" + b, summary( book.rows[b] ), "bwq_" + b, book.rows[b].tasks,
			"bwd_" + c, summary( book.rows[c] ), "bwq_" + c, book.rows[c].tasks,
			"bwd_" + d, summary( book.rows[d] ), "bwq_" + d, book.rows[d].tasks );
	}
	for ( ; i < keys.size; i++ )
	{
		id = keys[i];
		self setclientdvars( "bwd_" + id, summary( book.rows[id] ), "bwq_" + id, book.rows[id].tasks );
	}
	self setclientdvar( "bwd_prestige", book.prestige );
}

eligible( id, part )
{
	parent = maps\mp\bots\_bw_profiles::base( id );
	if ( id == parent || self istestclient() )
		return self isitemunlocked( parent + " " + part );
	if ( !maps\mp\bots\_bw_profiles::supports( id, part ) || !bit( part ) )
		return false;
	book = self progress();
	return isdefined( book.rows[id] ) && ( book.rows[id].owned & bit( part ) ) != 0;
}

grant( row, id, part )
{
	flag = bit( part );
	if ( flag && !( row.owned & flag ) && maps\mp\bots\_bw_profiles::supports( id, part ) )
		row.owned += flag;
}

finish( award, name, task, tier, target )
{
	event = spawnstruct();
	event.ref = name;
	event.stage = tier;
	event.goal = target;
	event.card = "bwgun_" + award.appearance + "_" + task;
	award.items[award.items.size] = event;
}

// The original challenge table supplies the thresholds and rank XP. Do
// not read or write a platform's challengeState to advance an added gun.
checkTier( award, stem, code, count )
{
	name = stem + award.base;
	if ( award.id == "ashield" )
	{
		if ( code != "m" )
			return;
		name = "ch_shieldvet";
	}
	if ( !isdefined( level.challengeInfo[name] ) )
		return;
	goals = level.challengeInfo[name]["targetval"];
	for ( i = 1; i <= goals.size; i++ )
	{
		if ( count != goals[i] )
			continue;
		if ( code == "m" && award.id != "ashield" )
		{
			part = tablelookup( "mp/unlockTable.csv", 0, name, i + 3 );
			grant( award.row, award.id, part );
		}
		finish( award, name, code + i, i, count );
		return;
	}
}

task( award, part, divider, unlock )
{
	key = "ch_" + award.base + "_" + part;
	if ( !isdefined( level.challengeInfo[key] ) )
		return;
	goal = level.challengeInfo[key]["targetval"][1];
	row = award.row;
	if ( divider )
		count = int( row.tasks / divider ) % 64;
	else
		count = row.rapid;
	if ( count >= goal )
		return;
	if ( divider )
		row.tasks += divider;
	else
		row.rapid++;
	if ( count + 1 == goal )
	{
		grant( row, award.id, unlock );
		finish( award, key, part, 1, goal );
	}
}

// Mastery means unlocking every attachment actually offered on this
// weapon. The donor can have a different number of attachments. A
// migration or a repeat kill must never trigger this reward.
mastery( award, previous )
{
	if ( previous == award.row.owned )
		return;
	name = "ch_" + award.base + "_mastery";
	if ( !isdefined( level.challengeInfo[name] ) )
		return;
	total = 0;
	foreach ( option in parts() )
	{
		if ( !maps\mp\bots\_bw_profiles::supports( award.id, option ) )
			continue;
		if ( !( award.row.owned & bit( option ) ) )
			return;
		total++;
	}
	if ( total )
		finish( award, name, "mastery", 1, total );
}

checkParts( award, data, hit )
{
	equipped = strtok( data.sWeapon, "_" );
	for ( i = 1; i < equipped.size - 1; i++ )
	{
		switch ( equipped[i] )
		{
			case "fmj":
				if ( hit.penetrated )
					task( award, "fmj", 1, "xmags" );
				break;
			case "reflex":
				if ( hit.aimed )
					task( award, "reflex", 64, "eotech" );
				break;
			case "silencer":
				task( award, "silencer", 4096, "heartbeat" );
				break;
			case "acog":
				if ( hit.aimed )
					task( award, "acog", 262144, "thermal" );
				break;
			case "rof":
				task( award, "rof", 0, "" );
				break;
		}
	}
	// The MK14 is issued with a magnified sight. It has no separate
	// ACOG option. Keep the M21's prerequisites and 20 aimed kills.
	if ( award.id == "m14ebr" && hit.aimed && !issubstr( data.sWeapon, "_thermal_" ) &&
		award.row.kills >= level.challengeInfo["ch_marksman_m21"]["targetval"][2] )
		task( award, "acog", 262144, "thermal" );
}

announce( id, event )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( level.gameEnded || isdefined( self.bw_replay ) )
		return;
	if ( tablelookup( "mp/splashtable.csv", 0, event.card, 0 ) != event.card )
	{
		self thread scripts\mp\bw_arsenal::notice( scripts\mp\bw_arsenal::gunName( id ),
			tablelookupistring( "mp/allChallengesTable.csv", 0, event.ref, 2 ), maps\mp\bots\_bw_profiles::promotionBadge( id ), true );
		return;
	}
	waittillframeend;
	wait 0.05;
	card = spawnstruct();
	card.type = "challenge";
	card.name = event.card;
	card.optionalNumber = event.goal;
	card.slot = 0;
	card.sound = tablelookup( "mp/splashtable.csv", 0, card.name, 9 );
	self thread maps\mp\gametypes\_hud_message::actionNotify( card );
}

advance( id, data, hit )
{
	if ( !getdvarint( "bw_weapon_profiles" ) || self istestclient() || !maps\mp\gametypes\_missions::mayProcessChallenges() ||
		level.players.size < 2 || !self maps\mp\_utility::rankingEnabled() || data.victim == self ||
		!isdefined( hit.inRound ) || !hit.inRound ||
		data.victim maps\mp\gametypes\_damage::isSwitchingTeams() ||
		maps\mp\gametypes\_damage::isFriendlyFire( data.victim, self ) )
		return;
	if ( maps\mp\bots\_bw_secondary::known( id ) )
	{
		// Lock-only launchers progress on credited aircraft, never on a
		// splash casualty below a destroyed vehicle.
		if ( level.bw_side[id].platform == "stinger" )
			return;
		method = data.sMeansOfDeath;
		if ( id == "ashield" )
		{
			if ( method != "MOD_MELEE" )
				return;
		}
		else if ( method != "MOD_PROJECTILE" && method != "MOD_PROJECTILE_SPLASH" &&
			method != "MOD_GRENADE" && method != "MOD_GRENADE_SPLASH" &&
			method != "MOD_EXPLOSIVE" && method != "MOD_HEAD_SHOT" &&
			!maps\mp\bots\_bw_secondary::directImpact( id, method ) &&
			!( maps\mp\bots\_bw_secondary::record( id ) == "ballistic" && method == "MOD_MELEE" ) )
			return;
	}
	else if ( data.sMeansOfDeath != "MOD_HEAD_SHOT" && data.sMeansOfDeath != "MOD_RIFLE_BULLET" &&
		data.sMeansOfDeath != "MOD_PISTOL_BULLET" )
		return;
	self credit( id, data, hit );
}

shootdown( id )
{
	if ( !getdvarint( "bw_weapon_profiles" ) || self istestclient() || !maps\mp\gametypes\_missions::mayProcessChallenges() ||
		level.players.size < 2 || !self maps\mp\_utility::rankingEnabled() || level.gameEnded ||
		!maps\mp\bots\_bw_secondary::known( id ) || level.bw_side[id].platform != "stinger" )
		return;
	self credit( id );
}

credit( id, data, hit )
{
	if ( !self maps\mp\bots\_bw_profiles::reached( id ) )
		return;
	appearance = id;
	id = maps\mp\bots\_bw_secondary::record( id );
	book = self progress();
	sheet = book.pages[page( id )];
	if ( isdefined( sheet.invalid ) )
		return;
	row = copyRecord( book.rows[id] );
	award = spawnstruct();
	award.id = id;
	award.appearance = appearance;
	award.row = row;
	award.items = [];
	award.base = maps\mp\bots\_bw_profiles::base( id );
	// Use the attachments on the recorded fatal hit. A weapon switch or
	// Last Stand can make getCurrentWeapon() refer to a different gun.
	if ( !maps\mp\bots\_bw_secondary::known( id ) )
		self checkParts( award, data, hit );
	if ( row.kills < 2500 )
	{
		row.kills++;
		checkTier( award, "ch_marksman_", "m", row.kills );
	}
	if ( book.prestige && id != "ashield" && row.veteran < veteranLimit( id ) )
	{
		row.veteran++;
		checkTier( award, "pr_marksman_", "v", row.veteran );
	}
	if ( isdefined( data ) && data.sMeansOfDeath == "MOD_HEAD_SHOT" && ( !maps\mp\bots\_bw_secondary::known( id ) || id == "ballistic" ) )
	{
		if ( row.heads < 500 )
		{
			row.heads++;
			checkTier( award, "ch_expert_", "e", row.heads );
		}
		if ( book.prestige && row.master < 1000 )
		{
			row.master++;
			checkTier( award, "pr_expert_", "x", row.master );
		}
	}
	mastery( award, book.rows[id].owned );
	sheet.rows[id] = row;
	if ( !self savePage( sheet ) )
	{
		sheet.rows[id] = book.rows[id];
		return;
	}
	book.rows[id] = row;
	self setclientdvars( "bwd_" + id, summary( row ), "bwq_" + id, row.tasks, "bwd_prestige", book.prestige );
	foreach ( event in award.items )
	{
		self thread maps\mp\gametypes\_missions::giveRankXpAfterWait( event.ref, event.stage );
		self thread announce( appearance, event );
	}
}
