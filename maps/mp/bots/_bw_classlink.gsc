// An IW4 menu response carries a literal string. Send only known choices,
// validate the complete class and apply it once. Partial frames expire.
// No binding, player stat, saved class or live reward is changed here.
classAvailable( index )
{
	if ( index < 0 || index >= 15 || !self isitemunlocked( "cac" ) )
		return false;
	if ( index < 5 )
		return true;
	prestige = self getplayerdata( "prestige" );
	if ( index >= 10 )
		return prestige >= 10;
	return prestige >= ( 2 * ( index - 5 ) + 1 );
}

// IW4 delivers every reply of a frame before resuming the first plain
// waittill listener. Match the fixed tokens independently during a short,
// requested transfer. No listeners are kept between menu transactions.
setup()
{
	if ( getdvar( "bw_save_classes" ) == "" )
		setdvar( "bw_save_classes", 1 );
	level.bw_ticket = 0;
	level.bw_fields = [];
	fields = strtok( "p,a,b,s,c,d,x,y,z,v", "," );
	for ( i = 0; i < fields.size; i++ )
	{
		level.bw_fields[i] = [];
		level.bw_fields[i]["none"] = fields[i] + "_none";
	}
	for ( i = 1; i <= 8; i++ )
		level.bw_fields[9]["" + i] = "v_" + i;
	foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
	{
		foreach ( gun in scripts\mp\bw_arsenal::weaponList( title ) )
		{
			i = scripts\mp\bw_arsenal::weaponSlot( gun ) * 3;
			if ( i < 0 )
				continue;
			level.bw_fields[i][gun] = fields[i] + "_" + gun;
			foreach ( item in maps\mp\bots\_bot_script::getAttachmentsForGun( maps\mp\bots\_bw_profiles::base( gun ) ) )
			{
				level.bw_fields[i + 1][item] = fields[i + 1] + "_" + item;
				level.bw_fields[i + 2][item] = fields[i + 2] + "_" + item;
			}
		}
	}
	if ( isdefined( level.bw_defs ) )
	{
		foreach ( d in level.bw_defs )
		{
			for ( i = 6; i <= 8; i++ )
				level.bw_fields[i][d.id] = fields[i] + "_" + d.id;
		}
	}
	level.bw_class = level.class;
	level.class = ::pickClass;
}

install()
{
	level endon( "game_ended" );
	wait 0.1;
	while ( !isdefined( level.class ) || !isdefined( level.classMap ) )
		wait 0.05;
	setup();
	maps\mp\bots\_bw_paint::install();
}

// An ordinary waittill can lose a second menu result in the same frame.
// Match only the fixed class names. Let the stock listener do its work,
// then forward a missed choice through that same listener at most once.
watchChoice( response )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittillmatch( "menuresponse", game["menu_changeclass"], response );
		if ( isdefined( self.bw_retried_at ) && self.bw_retried_at == gettime() && self.bw_retried == response )
			continue;
		if ( isdefined( self.team ) && ( self.team == "allies" || self.team == "axis" ) )
			self thread retryChoice( response, self.team, gettime() );
	}
}

retryChoice( response, team, at )
{
	self endon( "disconnect" );
	self endon( "joined_team" );
	self endon( "joined_spectators" );
	level endon( "game_ended" );
	wait 0.05;
	if ( !getdvarint( "bw_arsenal" ) || level.gameEnded || !isdefined( self.team ) || self.team != team ||
		( isdefined( self.bw_chosen_at ) && self.bw_chosen_at >= at ) ||
		( isdefined( level.forceclassselection ) && level.forceclassselection != "" ) ||
		isdefined( self.bw_replay ) || !isdefined( level.classMap[response] ) )
		return;
	if ( issubstr( response, "custom" ) && !self classAvailable( level.classMap[response] ) )
		return;
	self.bw_retried_at = gettime();
	self.bw_retried = response;
	self notify( "menuresponse", game["menu_changeclass"], response );
}

nextChoice()
{
	if ( !isdefined( self.bw_choice ) )
		self.bw_choice = 0;
	self.bw_choice++;
	self.bw_chosen_at = gettime();
	return self.bw_choice;
}

pickClass( response )
{
	if ( self istestclient() || !isdefined( response ) || !isdefined( level.classMap[response] ) ||
		!isdefined( self.team ) || level.gameEnded || !getdvarint( "bw_arsenal" ) )
	{
		self [[ level.bw_class ]]( response );
		return;
	}
	// The stock menu listener must never block on a client profile. A
	// later choice supersedes an older transfer, including Save and Select.
	order = self nextChoice();
	self thread resolveChoice( response, self.team, order );
}

resolveChoice( response, team, order )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	// A team change invalidates the order in watchExit. Let an in-flight
	// profile transfer release its ticket and notify its field listeners.
	if ( issubstr( response, "custom" ) )
	{
		index = level.classMap[response];
		// A locally edited menu can show slots that have not been unlocked
		// in the connected profile. Stock menuClass accepts any mapped name.
		if ( !self classAvailable( index ) )
		{
			if ( !isdefined( level.forceclassselection ) || level.forceclassselection != response )
			{
				if ( ( team == "allies" || team == "axis" ) && !isdefined( self.bw_replay ) &&
					!self maps\mp\_utility::isInKillcam() && game["state"] == "playing" )
					self openpopupmenu( game["menu_changeclass_" + team] );
				return;
			}
		}
		else if ( !isdefined( self.bw_requested[index] ) )
			self fetch( index );
	}
	if ( order != self.bw_choice || !isdefined( self.team ) || self.team != team || level.gameEnded ||
		!isdefined( self.pers["team"] ) || self.pers["team"] != team )
		return;

	// IW4 ignores a duplicate class and primary before it checks whether
	// the player ever spawned. Clear only the transient duplicate marker
	// for a legal first spawn. The normal menu owns team, class and spawn
	// decisions, including the round timer and all limited-life rules.
	if ( ( team == "allies" || team == "axis" ) && self.sessionstate == "spectator" &&
		isdefined( self.pers["class"] ) && self.pers["class"] == response &&
		isdefined( self.pers["primary"] ) && self.pers["primary"] == 0 &&
		!self.hasSpawned && !self.waitingToSpawn && game["state"] == "playing" &&
		!isdefined( self.bw_replay ) && !self maps\mp\_utility::isInKillcam() &&
		self maps\mp\gametypes\_playerlogic::maySpawn() )
		self.pers["primary"] = undefined;
	self [[ level.bw_class ]]( response );
	if ( order == self.bw_choice )
		self publishFocus();
}

// Read only this player's confirmed native class. A spectator may be
// looking through a different character's eyes when opening the menu.
publishFocus()
{
	if ( !isdefined( self.pers["class"] ) )
		return;
	selected = self.pers["class"];
	if ( isdefined( level.classMap ) && isdefined( level.classMap[selected] ) &&
		level.classMap[selected] >= 0 && ( !issubstr( selected, "custom" ) ||
			self classAvailable( level.classMap[selected] ) ) )
		self setclientdvar( "bwa_focus", selected );
}

request( reply )
{
	if ( !isdefined( reply ) || !getdvarint( "bw_arsenal" ) || level.gameEnded || !isdefined( level.bw_fields ) )
		return;
	for ( i = 0; i < 15; i++ )
	{
		if ( reply == "select_" + i && self classAvailable( i ) )
		{
			self thread selectClass( i );
			return;
		}
		if ( reply == "start_" + i && self classAvailable( i ) )
		{
			self thread fetch( i );
			return;
		}
	}
}

// Forward an explicit in-match choice only after a complete, accepted
// transfer. The ordinary changeclass listener still enforces the mode's
// class restrictions and takes care of spawn timing. Do not mark the
// underlying MW2 class in use or touch its saved weapon setups.
selectClass( index )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self istestclient() || isdefined( self.bw_selecting ) || !isdefined( self.team ) ||
		self.team == "spectator" || !isdefined( game["menu_changeclass"] ) )
		return;
	response = "custom" + ( index + 1 );
	if ( !isdefined( level.classMap[response] ) || level.classMap[response] != index )
		return;
	team = self.team;
	order = self nextChoice();
	self.bw_selecting = true;
	while ( isdefined( self.bw_waiting[index] ) )
		wait 0.05;
	applied = self fetch( index );
	self.bw_selecting = undefined;
	if ( order != self.bw_choice || !isdefined( applied ) || !applied || !self classAvailable( index ) || !isdefined( self.team ) ||
		team != self.team || level.gameEnded || isdefined( self.bw_replay ) )
		return;
	self notify( "menuresponse", game["menu_changeclass"], response );
}

matchField( batch, slot, token )
{
	self endon( "disconnect" );
	self endon( "bw_packet_done" );
	level endon( "game_ended" );
	self waittillmatch( "menuresponse", "bw_packet", token );
	if ( slot == -1 )
		batch.done = true;
	else if ( slot == -2 )
		batch.empty = true;
	else if ( slot == -3 )
		batch.addressed = true;
	else if ( slot == -4 )
		batch.package = true;
	else if ( slot >= 6 && slot <= 8 )
	{
		if ( isdefined( batch.series[slot - 6] ) )
			batch.invalid = true;
		batch.series[slot - 6] = getsubstr( token, 2 );
	}
	else
	{
		if ( isdefined( batch.fields[slot] ) )
			batch.invalid = true;
		batch.fields[slot] = token;
	}
}

// A lobby can contain several explicitly saved drafts. Request only the
// dirty slots advertised during the first valid transaction. A hint never
// contains a loadout and never authorizes selecting another class.
pendingSlot( batch, index )
{
	self endon( "disconnect" );
	self endon( "bw_packet_done" );
	level endon( "game_ended" );
	self waittillmatch( "menuresponse", "bw_packet", "pending_" + index );
	batch.pending[index] = true;
}

checkLobby( batch )
{
	if ( !isdefined( batch.pending ) || isdefined( self.bw_scanned ) )
		return;
	self.bw_scanned = true;
	if ( batch.pending.size )
		self thread importLobby( batch.pending );
}

importLobby( pending )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	// Let the requested class spawn first. Each subsequent slot still
	// uses the normal transfer queue, validation and acknowledgement.
	wait 0.4;
	for ( i = 0; i < 15; i++ )
	{
		if ( level.gameEnded || isdefined( self.bw_replay ) || !getdvarint( "bw_arsenal" ) )
			return;
		if ( isdefined( pending[i] ) && !isdefined( self.bw_requested[i] ) && self classAvailable( i ) )
			self fetch( i );
	}
}

// IW4 has a fixed pool of script variables. Queue the short transactions
// in arrival order, counting only players still present on this map.
// A disconnect automatically releases a place, including during a timeout.
hasTurn()
{
	ahead = 0;
	foreach ( player in level.players )
	{
		if ( isdefined( player.bw_ticket ) && player.bw_ticket < self.bw_ticket )
			ahead++;
	}
	return ahead < 3;
}

fetch( index )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( isdefined( self.bw_waiting[index] ) )
	{
		while ( isdefined( self.bw_waiting[index] ) )
			wait 0.05;
		return;
	}
	self.bw_waiting[index] = true;
	while ( isdefined( self.bw_ticket ) || ( isdefined( self.bw_fetched ) && gettime() - self.bw_fetched < 300 ) )
		wait 0.05;
	level.bw_ticket++;
	self.bw_ticket = level.bw_ticket;
	while ( !self hasTurn() )
		wait 0.05;
	applied = self collect( index );
	self.bw_ticket = undefined;
	self.bw_waiting[index] = undefined;
	return applied;
}

collect( index )
{
	self.bw_fetching = true;
	self.bw_fetched = gettime();
	batch = spawnstruct();
	batch.fields = [];
	batch.series = [];
	batch.package = false;
	batch.cart = [];
	foreach ( key in maps\mp\bots\_bw_unlocks::catalogue() )
		self thread maps\mp\bots\_bw_unlocks::listen( batch, key );
	batch.done = false;
	batch.empty = false;
	batch.invalid = false;
	batch.addressed = false;
	self thread matchField( batch, -1, "apply" );
	self thread matchField( batch, -2, "empty" );
	self thread matchField( batch, -3, "slot_" + index );
	self thread matchField( batch, -4, "package" );
	for ( i = 0; i < level.bw_fields.size; i++ )
	{
		foreach ( token in level.bw_fields[i] )
			self thread matchField( batch, i, token );
	}
	scan = !isdefined( self.bw_scanned );
	if ( scan )
	{
		batch.pending = [];
		for ( i = 0; i < 15; i++ )
		{
			if ( i != index )
				self thread pendingSlot( batch, i );
		}
	}
	self setclientdvars( "bwa_pull", index, "bwa_scan", int( scan ) );
	self openmenu( "bw_packet" );
	for ( i = 0; i < 24 && !batch.done && !batch.empty; i++ )
		wait 0.05;
	self notify( "bw_packet_done" );
	self.bw_fetching = undefined;
	if ( batch.empty && !batch.done && !batch.fields.size && batch.addressed && !batch.invalid )
	{
		self maps\mp\bots\_bw_unlocks::confirm( batch.cart );
		self maps\mp\bots\_bw_package::apply( batch );
		self.bw_requested[index] = 1;
		self checkLobby( batch );
		return false;
	}
	self.bw_requested[index] = undefined;
	// Reserve the legacy positions in class files. Never transfer an
	// unmarked per-class reward snapshot into the player's new package.
	for ( i = 6; i <= 8; i++ )
		batch.fields[i] = level.bw_fields[i]["none"];
	// Clients without the optional final field have an unpainted weapon.
	if ( !batch.addressed || !batch.done || batch.empty || batch.invalid ||
		( batch.fields.size != 9 && batch.fields.size != 10 ) )
		return false;
	for ( i = 0; i < batch.fields.size; i++ )
	{
		if ( !isdefined( batch.fields[i] ) )
			return false;
	}
	// A confirmed purchase is independent of the chosen class. Resolve it
	// before checking ownership of a reward used by the same lobby edit.
	self maps\mp\bots\_bw_unlocks::confirm( batch.cart );
	self maps\mp\bots\_bw_package::apply( batch );
	self receive( "start_" + index );
	for ( i = 0; i < batch.fields.size; i++ )
		self receive( batch.fields[i] );
	if ( self receive( "apply" ) )
	{
		self.bw_requested[index] = 1;
		self mirror( index );
		self checkLobby( batch );
		return true;
	}
	return false;
}

receive( reply )
{
	if ( !isdefined( reply ) || !getdvarint( "bw_arsenal" ) || level.gameEnded || reply.size > 40 )
		return false;
	if ( reply == "apply" )
	{
		cmd = self.bw_incoming;
		self.bw_incoming = undefined;
		if ( !isdefined( cmd ) || ( cmd.next != 9 && cmd.next != 10 ) || gettime() > cmd.deadline )
			return false;
		if ( !self accept( cmd ) )
		{
			if ( !self istestclient() && ( !isdefined( self.bw_rejected ) || gettime() - self.bw_rejected > 2000 ) )
			{
				self.bw_rejected = gettime();
				self iprintln( "Arsenal   Check level, class, attachments or available rewards." );
			}
			return false;
		}
		return true;
	}
	parts = strtok( reply, "_" );
	if ( parts.size != 2 || parts[0] + "_" + parts[1] != reply )
	{
		self.bw_incoming = undefined;
		return false;
	}
	if ( parts[0] == "start" )
	{
		self.bw_incoming = undefined;
		for ( i = 0; i < 15; i++ )
		{
			if ( parts[1] != "" + i )
				continue;
			if ( !self classAvailable( i ) )
				return false;
			cmd = spawnstruct();
			cmd.index = i;
			cmd.deadline = gettime() + 1800;
			cmd.next = 0;
			cmd.values = [];
			self.bw_incoming = cmd;
			return true;
		}
		return false;
	}
	order = strtok( "p,a,b,s,c,d,x,y,z,v", "," );
	cmd = self.bw_incoming;
	if ( !isdefined( cmd ) || cmd.next >= order.size || order[cmd.next] != parts[0] || gettime() > cmd.deadline )
	{
		self.bw_incoming = undefined;
		return false;
	}
	cmd.values[cmd.next] = parts[1];
	cmd.next++;
	return true;
}

validWeapon( slot, gun, first, second )
{
	if ( gun == "none" )
		return first == "none" && second == "none";
	foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
	{
		foreach ( item in scripts\mp\bw_arsenal::weaponList( title ) )
		{
			if ( gun == item )
				return scripts\mp\bw_arsenal::weaponSlot( gun ) == slot;
		}
	}
	return false;
}

accept( cmd )
{
	index = cmd.index;
	f = cmd.values;
	paint = "none";
	if ( isdefined( f[9] ) )
		paint = f[9];
	if ( !self maps\mp\bots\_bw_paint::eligible( f[0], paint ) )
		return false;
	if ( !self classAvailable( index ) || !validWeapon( 0, f[0], f[1], f[2] ) || !validWeapon( 1, f[3], f[4], f[5] ) )
		return false;
	picks = undefined;
	if ( f[6] != "none" || f[7] != "none" || f[8] != "none" )
	{
		if ( !isdefined( level.bw_strikes ) )
			return false;
		picks = [];
		for ( i = 0; i < 3; i++ )
			picks[i] = f[6 + i];
		if ( !isdefined( self scripts\mp\bw_strikes::kit( picks ) ) )
			return false;
	}

	// The same checks as the quick menu must pass for both weapons before
	// any selection is stored. Nothing awaits or notifies during staging.
	key = "bw_arm_" + index;
	old = self.pers[key];
	self.pers[key] = undefined;
	for ( slot = 0; slot < 2; slot++ )
	{
		i = slot * 3;
		if ( f[i] != "none" && !self scripts\mp\bw_arsenal::chooseWeapon( index, f[i], f[i + 1], f[i + 2], true ) )
		{
			self.pers[key] = old;
			return false;
		}
	}

	for ( slot = 0; slot < 2; slot++ )
	{
		self.pers["bw_checked_" + index + "_" + slot] = 1;
		i = slot * 3;
		if ( f[i] == "none" )
			self scripts\mp\bw_arsenal::keep( index, "gun" + slot );
		else
		{
			data = f[i] + "," + f[i + 1] + "," + f[i + 2] + "," + self.pers[key][slot].base;
			if ( slot == 0 && paint != "none" )
			{
				self.pers[key][slot].paint = paint;
				data += "," + paint;
			}
			self scripts\mp\bw_arsenal::keep( index, "gun" + slot, data );
		}
	}
	if ( isdefined( picks ) )
		self maps\mp\bots\_bw_package::select( picks );
	self notify( "bw_selected", index );
	return true;
}

// Keep quick selections and saved class presets consistent.
mirror( index )
{
	if ( !self istestclient() && self classAvailable( index ) )
		self publish( index, self record( index ), false );
}

openLive( reply )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self maps\mp\bots\_bw_unlocks::purchase( reply ) )
		return;
	if ( reply != "rewards" && reply != "weapons" && reply != "packages" )
		return;
	if ( !isalive( self ) || self.sessionstate != "playing" )
		return;
	self closepopupmenu();
	self closeingamemenu();
	wait 0.1;
	self scripts\mp\bw_arsenal::openArsenal( reply == "packages", reply == "rewards" );
}

// Optional server-side preferences. Write only validated symbolic choices,
// never XP, challenge state, bindings or rewards. The engine does not save
// user-created menu dvars on all clients. Use a mod-local file for each
// changed class and revalidate it against the current profile on every load.
pathFor( index )
{
	if ( !getdvarint( "bw_save_classes" ) || self istestclient() || index < 0 || index >= 15 )
		return undefined;
	id = self getguid();
	if ( !isdefined( id ) || id.size < 6 || id.size > 32 )
		return undefined;
	id = tolower( id );
	nonzero = false;
	for ( i = 0; i < id.size; i++ )
	{
		c = getsubstr( id, i, i + 1 );
		if ( !issubstr( "0123456789abcdef", c ) )
			return undefined;
		if ( c != "0" )
			nonzero = true;
	}
	if ( !nonzero )
		return undefined;
	return "scriptdata/bw_classes/v1_" + id + "_" + index + ".txt";
}

record( index )
{
	raw = [];
	for ( i = 0; i < 10; i++ )
		raw[i] = "none";
	for ( slot = 0; slot < 2; slot++ )
	{
		choice = self scripts\mp\bw_arsenal::selection( index, slot );
		if ( !isdefined( choice ) )
			continue;
		i = slot * 3;
		raw[i] = choice.gun;
		if ( slot == 0 )
			raw[9] = self maps\mp\bots\_bw_paint::selection( choice );
		raw[i + 1] = choice.attachment;
		if ( choice.second != "none" && self scripts\mp\bw_arsenal::canBling( index, choice.gun ) )
			raw[i + 2] = choice.second;
	}
	return raw;
}

publish( index, raw, snapshot )
{
	// One reliable message per slot, including complete default slots.
	self setclientdvars( "bwh_p" + index, raw[0], "bwh_a" + index, raw[1], "bwh_b" + index, raw[2],
		"bwh_s" + index, raw[3], "bwh_c" + index, raw[4], "bwh_d" + index, raw[5],
		"bwh_v" + index, raw[9] );
	if ( snapshot )
		return;
	self setclientdvar( "bwa_dirty" + index, 0 );
	file = self pathFor( index );
	if ( !isdefined( file ) )
		return;
	if ( raw[0] == "none" && raw[3] == "none" && !fileexists( file ) )
		return;
	data = "bw1";
	if ( raw[9] != "none" )
		data = "bw2";
	for ( i = 0; i < 9; i++ )
		data += "," + raw[i];
	for ( slot = 0; slot < 2; slot++ )
		data += "," + self scripts\mp\bw_arsenal::baseSlot( index, slot );
	if ( raw[9] != "none" )
		data += "," + raw[9];
	if ( fileexists( file ) )
	{
		previous = fileread( file );
		if ( !isdefined( previous ) || previous.size < 4 || previous == data ||
			( getsubstr( previous, 0, 4 ) != "bw1," && getsubstr( previous, 0, 4 ) != "bw2," ) )
			return;
	}
	filewrite( file, data, "write" );
	if ( !fileexists( file ) || fileread( file ) != data )
		self iprintln( "Arsenal   Saved for this session only." );
}

restore()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( !isdefined( level.bw_fields ) )
		wait 0.05;
	if ( !self istestclient() && isdefined( game["menu_changeclass"] ) )
	{
		for ( i = 0; i < 15; i++ )
		{
			if ( i < 5 )
				self thread watchChoice( "class" + i );
			self thread watchChoice( "custom" + ( i + 1 ) );
		}
	}
	self maps\mp\bots\_bw_unlocks::sync();
	self maps\mp\bots\_bw_paint::sync();
	self maps\mp\bots\_bw_challenges::sync();
	self maps\mp\bots\_bw_package::publish();
	for ( i = 0; i < 15; i++ )
	{
		if ( !self classAvailable( i ) )
			continue;
		file = self pathFor( i );
		if ( isdefined( file ) && fileexists( file ) )
		{
			data = fileread( file );
			if ( isdefined( data ) && data.size <= 480 && self restoreOne( i, data ) )
				continue;
		}
		// The client may have visited another server. Refresh its preview
		// from this session even if there is no preference file. Publishing
		// a snapshot must never acknowledge or overwrite a pending draft.
		self publish( i, self record( i ), true );
	}
	// The client may now mirror a complete set for its next offline start.
	self setclientdvar( "bwh_ready", "1" );
	// A lobby purchase or class edit is saved on joining, including when
	// the player chooses to spectate. Never change that player's team.
	wait 1;
	if ( !level.gameEnded && !isdefined( self.bw_scanned ) && self classAvailable( 0 ) )
		self fetch( 0 );
}

restoreOne( index, data )
{
	split = strtok( data, "," );
	painted = split.size == 13 && split[0] == "bw2";
	if ( !painted && ( split.size != 12 || split[0] != "bw1" ) )
		return false;
	if ( painted && !isdefined( level.bw_fields[9][split[12]] ) )
		return false;
	cmd = spawnstruct();
	cmd.index = index;
	cmd.values = [];
	for ( i = 0; i < 9; i++ )
	{
		value = split[i + 1];
		if ( i >= 6 )
			value = "none";
		if ( !isdefined( level.bw_fields[i][value] ) )
			return false;
		cmd.values[i] = value;
	}
	for ( slot = 0; slot < 2; slot++ )
	{
		i = slot * 3;
		gun = cmd.values[i];
		if ( !validWeapon( slot, gun, cmd.values[i + 1], cmd.values[i + 2] ) )
			return false;
		if ( gun == "none" )
			continue;
		if ( split[10 + slot] != self scripts\mp\bw_arsenal::baseSlot( index, slot ) ||
			!self scripts\mp\bw_arsenal::canEquip( gun, index ) )
		{
			for ( j = 0; j < 3; j++ )
				cmd.values[i + j] = "none";
			continue;
		}
		mounts = self scripts\mp\bw_arsenal::savedMounts( index, gun, cmd.values[i + 1], cmd.values[i + 2] );
		cmd.values[i + 1] = mounts[0];
		cmd.values[i + 2] = mounts[1];
	}
	cmd.values[9] = "none";
	if ( painted && self maps\mp\bots\_bw_paint::eligible( cmd.values[0], split[12] ) )
		cmd.values[9] = split[12];
	if ( !self accept( cmd ) )
		return false;
	self publish( index, cmd.values, true );
	return true;
}
