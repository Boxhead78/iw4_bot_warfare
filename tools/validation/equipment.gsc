// Opt-in LAN exercise. Never included in a play package.
init()
{
	if ( !getdvarint( "sv_lanonly" ) || !getdvarint( "bw_arsenal_test" ) )
		return;
	// Keep the large exercise suite out of the main script's dependency
	// chain. Only these two callbacks need to enter through a play hook.
	level.bw_testpilot = ::pilotEvent;
	level.bw_testmeter = ::audit;
	level thread devices();
	level thread watchHardpoints();
	if ( getdvarint( "bw_arsenal_test" ) == 33 && getdvar( "mapname" ) == "mp_rust" &&
		getdvar( "g_gametype" ) == "war" )
	{
		replacefunc( maps\mp\bots\_bw_remote::autopilot, ::driveTestCar );
		level thread remoteReplayTrial();
	}
	if ( getdvarint( "bw_arsenal_test" ) == 20 )
		level thread mapSupport();
	for ( ;; )
	{
		level waittill( "connected", player );
		if ( player istestclient() )
			player thread exercise();
	}
}

// End a Rust match after the car has been released. A spectator must
// still be able to resolve the operator's archived view-link socket.
remoteReplayTrial()
{
	level endon( "game_ended" );
	level waittill( "prematch_over" );
	if ( getdvarint( "bw_socket_ran" ) )
	{
		// If the engine restarts the map on an error, fail once instead
		// of launching the same exercise indefinitely.
		wait 1;
		scripts\mp\bw_observer::emit( "socket_restart", "1" );
		thread maps\mp\gametypes\_gamelogic::endGame( "tie", game["strings"]["time_limit_reached"] );
		return;
	}
	setdvar( "bw_socket_ran", 1 );
	wait 5;
	pilot = undefined;
	victim = undefined;
	foreach ( player in level.players )
	{
		if ( !player istestclient() )
			return;
		if ( !isalive( player ) || player.sessionstate != "playing" )
			continue;
		player maps\mp\bots\_bot_utility::BotFreezeControls( true );
		if ( player.team == "allies" && !isdefined( pilot ) )
			pilot = player;
		if ( player.team == "axis" && !isdefined( victim ) )
			victim = player;
	}
	if ( !isdefined( pilot ) || !isdefined( victim ) )
		return;
	pilot setorigin( (1504,1101,-232) );
	pilot maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (0,90,0) );
	victim setorigin( (1504,1539,-230) );
	wait 0.6;
	pilot scripts\mp\bw_strikes::reward( "rcxd", 3 );
	wait 1.7;
	pilot scripts\mp\bw_strikes::deploy();
	if ( !isdefined( pilot.bw_remote ) )
		return;
	socket = pilot.bw_remote.camera;
	pilot audit( "socket_linked", socket getentitynumber() );
	for ( i = 0; i < 125 && isdefined( pilot.bw_remote ); i++ )
		wait 0.05;
	wait 3.5;
	if ( isdefined( socket ) && !isdefined( pilot.bw_remote ) && !isdefined( pilot.usingRemote ) )
		pilot audit( "socket_retained", socket getentitynumber() );
	thread maps\mp\gametypes\_gamelogic::endGame( "allies", game["strings"]["time_limit_reached"] );
}

driveTestCar( session, now )
{
	if ( !isdefined( session.testStart ) )
		session.testStart = now;
	elapsed = now - session.testStart;
	session.heading = (0,90,0);
	session.keys["go"] = 0;
	if ( elapsed >= 1700 && elapsed < 3650 && session.unit.origin[1] < 1480 )
		session.keys["go"] = 1;
	if ( elapsed >= 3850 )
		session.keys["fire"] = 1;
}

// LAN play has no ranked challenge callback. Observe the actual native
// acceptance and then verify that the same ticket left the inventory.
// This never chooses a target, presses the action slot or removes an item.
watchHardpoints()
{
	test = getdvarint( "bw_arsenal_test" );
	if ( test != 1 && test != 11 && test != 4 )
		return;
	wait 1.05;
	if ( !isdefined( level.bw_defs ) || !isdefined( level.killstreakFuncs ) )
		return;
	level.bw_auditCalls = [];
	foreach ( def in level.bw_defs )
	{
		name = def.native;
		if ( name == "" || isdefined( level.bw_auditCalls[name] ) || !isdefined( level.killstreakFuncs[name] ) )
			continue;
		level.bw_auditCalls[name] = level.killstreakFuncs[name];
		level.killstreakFuncs[name] = ::watchCall;
	}
	scripts\mp\bw_observer::emit( "hardpoint_watch", level.bw_auditCalls.size );
}

watchCall( life, ticket )
{
	item = self.pers["killstreaks"][0];
	name = item.streakName;
	if ( isdefined( ticket ) )
		ok = self [[ level.bw_auditCalls[name] ]]( life, ticket );
	else
		ok = self [[ level.bw_auditCalls[name] ]]( life );
	if ( self istestclient() && isdefined( item.bw_rewardId ) )
	{
		ref = item.bw_rewardId + "|" + name + "|" + item.kID;
		if ( ok )
		{
			self audit( "hardpoint_accepted", ref );
			self thread verifyCall( item, ref );
		}
		else
			self audit( "hardpoint_deferred", ref );
	}
	return ok;
}

verifyCall( item, ref )
{
	self endon( "disconnect" );
	wait 0.05;
	foreach ( other in self.pers["killstreaks"] )
	{
		if ( isdefined( other ) && other.kID == item.kID )
		{
			self audit( "hardpoint_retained", ref );
			return;
		}
	}
	self audit( "hardpoint_used", ref );
}

audit( event, info )
{
	scripts\mp\bw_observer::emit( event, self getentitynumber() + "|" + info );
}

exercise()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self thread inventory();
	self thread events( "bw_point" );
	self thread events( "bw_perk" );
	self thread events( "bw_equipped" );
	self thread events( "bw_reward" );
	self thread events( "bw_deployed" );
	self thread events( "bw_collected" );
	self thread events( "bw_radar" );
	self thread events( "bw_air" );
	self thread events( "bw_remote" );
	self thread events( "bw_tagged" );
	self thread events( "bw_counterfire" );
	self thread events( "bw_stat_weapon" );
	self thread events( "bw_profile" );
	foreach ( stream in strtok( "bw_pack,bw_bite,bw_issued,bw_mission,bw_launched,bw_lock,bw_impact,bw_contact", "," ) )
		self thread events( stream );
	self thread downed();
	if ( getdvarint( "bw_arsenal_test" ) == 20 )
	{
		if ( getdvar( "bw_exercise" ) != "scan" )
			self fieldTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 32 )
	{
		self slugTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 31 )
	{
		self magazineTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 29 )
	{
		self segmentTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 28 )
	{
		self paintTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 26 )
	{
		self specialtyTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 25 )
	{
		self pointsTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 24 )
	{
		self pairedTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 23 )
	{
		self fieldTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 22 )
	{
		self rewardDraws();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 21 )
	{
		self recallTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 19 )
	{
		self specialistTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 18 )
	{
		self packageTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 17 )
	{
		self packetTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 16 )
	{
		self classTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 15 )
	{
		self levelTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 14 || getdvarint( "bw_arsenal_test" ) == 27 ||
		getdvarint( "bw_arsenal_test" ) == 30 )
	{
		self profileTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 12 )
	{
		self scoring();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 13 )
	{
		self protection();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 8 || getdvarint( "bw_arsenal_test" ) == 9 )
	{
		self catalog();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 7 )
	{
		self storageTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 6 )
	{
		self rewardMenu();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 4 || getdvarint( "bw_arsenal_test" ) == 5 ||
		getdvarint( "bw_arsenal_test" ) == 10 || getdvarint( "bw_arsenal_test" ) == 11 )
	{
		self fieldTrial();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) == 3 )
	{
		self drill();
		return;
	}
	if ( getdvarint( "bw_arsenal_test" ) != 2 )
		return;
	self waittill( "spawned_player" );
	wait 0.4;
	index = self scripts\mp\bw_arsenal::activeClass();
	self audit( "class_index", self.class + "|" + index + "|" + self scripts\mp\bw_arsenal::canOpen() );
	if ( index < 0 || !isalive( self ) )
		return;

	self thread scripts\mp\bw_arsenal::watchResponses();
	self scripts\mp\bw_arsenal::openArsenal( false );
	if ( !isdefined( self.bw_panel ) )
		return;
	wait 0.1;
	self notify( "menuresponse", "bw_arsenal", "bw_pick99" );
	wait 0.1;
	self audit( "reject", self.bw_panel.page );
	source = self getentitynumber() % 4;
	self notify( "menuresponse", "bw_arsenal", "bw_pick" + source );
	wait 0.1;
	if ( !isdefined( self.bw_panel ) || self.bw_panel.page != "weapons" )
		return;
	list = scripts\mp\bw_arsenal::weaponList( self.bw_panel.title );
	// Sorting by rank can put a secondary first. Respect the current
	// class restrictions and test the slot the player actually edited.
	pick = -1;
	for ( i = 0; i < list.size; i++ )
	{
		gun = list[i];
		enabled = self scripts\mp\bw_arsenal::canEquip( gun );
		self audit( "library", self.bw_panel.title + "|" + gun + "|" + scripts\mp\bw_arsenal::weaponSlot( gun ) + "|" + enabled );
		if ( pick < 0 && enabled && i < 8 )
			pick = i;
	}
	if ( pick < 0 )
		return;
	slot = scripts\mp\bw_arsenal::weaponSlot( list[pick] );
	old = self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" );
	oldAtt = self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 0 );
	self notify( "menuresponse", "bw_arsenal", "bw_pick" + pick );
	wait 0.1;
	if ( !isdefined( self.bw_panel ) || self.bw_panel.page != "attachment" )
		return;
	self notify( "menuresponse", "bw_arsenal", "bw_pick0" );
	wait 0.1;
	read = self maps\mp\gametypes\_class::cac_getWeapon( index, slot );
	first = self maps\mp\gametypes\_class::cac_getWeaponAttachment( index, slot );
	second = self maps\mp\gametypes\_class::cac_getWeaponAttachmentTwo( index, slot );
	active = self scripts\mp\bw_arsenal::selection( index, slot );
	if ( !isdefined( active ) )
		return;
	self audit( "quick_profile", slot + "|" + active.gun + "|" + read );
	self audit( "selected", list[pick] + "|" + active.gun + "|" + first + "|" + second );
	self scripts\mp\bw_arsenal::closeArsenal();
	same = ( old == self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" ) &&
		oldAtt == self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 0 ) );
	self.pers["bw_arm_" + index] = undefined;
	self audit( "restored", same + "|" + old + "|" + self maps\mp\gametypes\_class::cac_getWeapon( index, slot ) );
}

devices()
{
	for ( ;; )
	{
		level waittill( "bw_device", device );
		device.owner.bw_sample = device;
		device.owner audit( "device", device.bw_type + "|" + device getentitynumber() );
		level thread removed( device, device.owner getentitynumber(), device.bw_type, device getentitynumber() );
		if ( ( device.bw_type == "dogs" || device.bw_type == "rcxd" || device.bw_type == "dragonfire" ) &&
			getdvarint( "bw_arsenal_test" ) != 1 )
			device thread trail();
		if ( device.bw_type == "sam" )
			device thread intercept();
	}
}

// Track real field units without influencing navigation or target choice.
trail()
{
	self endon( "bw_removed" );
	level endon( "game_ended" );
	slot = self getentitynumber();
	origin = self.origin;
	travel = 0;
	ticks = 0;
	pickups = 0;
	while ( isdefined( self.owner ) )
	{
		wait 0.25;
		travel += distance( origin, self.origin );
		origin = self.origin;
		ticks++;
		target = -1;
		if ( isdefined( self.bw_quarry ) )
			target = self.bw_quarry getentitynumber();
		if ( isdefined( self.bw_session ) && isdefined( self.bw_session.focus ) )
			target = self.bw_session.focus getentitynumber();
		if ( target >= 0 )
			pickups++;
		if ( ticks % 8 == 1 )
		{
			where = "" + int( origin[0] ) + "," + int( origin[1] ) + "," + int( origin[2] );
			self.owner audit( "trail", self.bw_type + "|" + slot + "|" + int( travel ) + "|" + target + "|" +
				pickups + "|" + where + "|" + int( self.angles[1] ) );
		}
	}
}

intercept()
{
	self endon( "death" );
	for ( ;; )
	{
		self waittill( "bw_intercept", target );
		if ( isdefined( target ) )
			self.owner audit( "intercept", target getentitynumber() );
	}
}

downed()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "destroyed_killstreak" );
		self audit( "downed", self.pers["deaths"] );
	}
}

removed( device, index, id, entity )
{
	device waittill( "bw_removed" );
	scripts\mp\bw_observer::emit( "removed", index + "|" + id );
	// A controller that ends on bw_removed can signal removal yet
	// leave its hit body in the level. Retain the original reference
	// instead of treating a later occupant of this slot as the device.
	wait 0.1;
	if ( isdefined( device ) && isdefined( device.bw_disposed ) )
		scripts\mp\bw_observer::emit( "stale_device", index + "|" + id + "|" + entity );
}

// Use the original action-slot weapon. The stock listener handles the
// activation and removes its kID only when the game accepts the call.
nativeTrial( id )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	item = self.pers["killstreaks"][0];
	name = level.bw_defs[id].native;
	if ( !isdefined( item ) || !isdefined( item.bw_rewardId ) || item.bw_rewardId != id || item.streakName != name )
		return;
	weapon = maps\mp\killstreaks\_killstreaks::getKillstreakWeapon( name );
	if ( !self hasweapon( weapon ) )
		return;

	// An idle frozen actor otherwise throws horizontally, often onto an
	// inaccessible roof. Use the same nearby sky and cover search as a bot.
	if ( getdvarint( "bw_arsenal_test" ) == 20 && ( id == "airdrop" || id == "sentry" || id == "emergency" ) )
	{
		aim = undefined;
		for ( move = 0; move < 4; move++ )
		{
			aim = self maps\mp\bots\_bot_script::bot_get_safe_airdrop_position( name );
			if ( isdefined( aim ) )
				break;
			self outdoorRetry( self getentitynumber() * 5 + move * 2 );
			wait 0.35;
		}
		if ( isdefined( aim ) )
		{
			target = self maps\mp\bots\_bot_script::bot_airdrop_marker_aim( aim );
			self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( target - self geteye() ) );
			self audit( "marker_target", move + "|" + int( distance( self.origin, aim ) ) );
			self.bw_marker_target = aim;
			self thread observeThrow();
			wait 0.2;
		}
	}
	self switchtoweapon( weapon );
	confirmed = false;
	for ( i = 0; i < 160; i++ )
	{
		wait 0.05;
		if ( !isdefined( self.pers["killstreaks"][0] ) || self.pers["killstreaks"][0].kID != item.kID )
			break;
		if ( !confirmed && isdefined( self.selectingLocation ) )
		{
			foreach ( other in level.players )
			{
				if ( !maps\mp\bots\_bw_field::hostile( self, other ) )
					continue;
				self notify( "confirm_location", other.origin, 90 );
				confirmed = true;
				break;
			}
		}
		if ( ( id == "airdrop" || id == "sentry" || id == "emergency" ) && ( i == 17 || i == 47 ) )
			self thread maps\mp\bots\_bot_utility::BotPressAttack( 0.4 );
	}
	self audit( "native", id + "|" + name + "|" + i + "|" + self.pers["killstreaks"].size );
}

// Compare the intended landing site to the native marker at detonation.
// Only record positions. The projectile, bounce and delivery are native.
observeThrow()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self waittill( "grenade_fire", marker, weapon );
	if ( !isdefined( marker ) || !isdefined( self.bw_marker_target ) )
		return;
	start = self geteye();
	aim = self.bw_marker_target;
	view = self getplayerangles();
	delta = aim - start;
	az = vectortoangles( delta );
	self audit( "marker_release", int( angleclamp180( view[0] ) * 10 ) + "|" + int( angleclamp180( view[1] - az[1] ) * 10 ) +
		"|" + int( delta[2] ) + "|" + int( length( ( delta[0], delta[1], 0 ) ) ) + "|" + weapon );
	marker waittill( "explode", position );
	offset = position - start;
	impact = vectortoangles( offset );
	self audit( "marker_impact", int( length( ( offset[0], offset[1], 0 ) ) ) + "|" + int( offset[2] ) +
		"|" + int( angleclamp180( impact[1] - az[1] ) * 10 ) + "|" + int( distance( position, aim ) ) );
}

// Frozen actors cannot walk out of a terminal building after a rejected
// activation. Move only this test actor to an outdoor waypoint and repeat
// the normal deployment. The real placement and inventory checks still run.
outdoorRetry( attempt )
{
	skip = attempt;
	foreach ( wp in level.waypoints )
	{
		if ( !maps\mp\bots\_bw_field::sky( wp.origin ) || !maps\mp\bots\_bw_field::clearance( wp.origin, self ) )
			continue;
		if ( skip > 0 )
		{
			skip--;
			continue;
		}
		self setorigin( wp.origin + (0,0,4) );
		return;
	}
}

// Frozen test clients cannot leave enclosed spawn rooms. Start them at
// separate connected outdoor sites with a view from the Reaper. No change
// to the actual pilot, targeting, perks or cargo checks.
openRange()
{
	id = self getentitynumber();
	while ( gettime() < 5000 + id * 100 )
		wait 0.05;
	eye = maps\mp\bots\_bw_air::reaperOrigin( level.mapCenter ) - (0,0,96);
	for ( i = 0; i < level.waypoints.size; i++ )
	{
		index = ( i + id * 37 ) % level.waypoints.size;
		point = level.waypoints[index];
		if ( point.children.size < 2 || point.type == "climb" || point.type == "prone" )
			continue;
		pos = maps\mp\bots\_bw_field::floorPoint( point.origin + (0,0,40), self );
		if ( !isdefined( pos ) || !maps\mp\bots\_bw_field::sky( pos ) ||
			!bullettracepassed( eye, pos + (0,0,48), false, undefined ) || !maps\mp\bots\_bw_field::clearance( pos, self ) )
			continue;
		self setorigin( pos + (0,0,4) );
		self audit( "open_site", index );
		return;
	}
}

// Exercise a real temporary weapon. Confirm the original weapon inventory
// and both ammo counters after expending the complete issue.
fieldWeapon( id )
{
	self endon( "death" );
	self endon( "disconnect" );
	if ( !isdefined( self.bw_ordnance ) )
		return;
	name = self.bw_ordnance.weapon;
	old = self.bw_ordnance.old;
	was = self getweaponammoclip( old );
	spare = self getweaponammostock( old );
	wait 1.8;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (-68,90,0) );
	self notify( "bot_ads" );
	for ( i = 0; i < 10 && self playerads() < 0.95; i++ )
	{
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+ads" );
		wait 0.1;
	}
	self audit( "issue_ready", id + "|" + self getcurrentweapon() + "|" + self getweaponammoclip( name ) +
		"|" + self getweaponammostock( name ) + "|" + ( self playerads() >= 0.95 ) );
	self thread countFire( name );
	self.bw_fired = 0;
	self.bw_loads = 0;
	till = gettime() + 19200;
	while ( gettime() < till && self hasweapon( name ) )
	{
		if ( self getweaponammoclip( name ) <= 0 && self getweaponammostock( name ) > 0 )
		{
			self.bw_loads++;
			self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-ads" );
			self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+reload" );
			wait 0.2;
			self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
			wait 2.65;
			continue;
		}
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
		if ( id == "deathmachine" )
			wait 0.85;
		else
			wait 0.18;
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
		if ( id == "warmachine" )
			wait 0.35;
		else
			wait 0.1;
	}
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-ads" );
	self notify( "bw_stop_count" );
	wait 1.65;
	intact = self hasweapon( old ) && self getweaponammoclip( old ) == was && self getweaponammostock( old ) == spare;
	self audit( "issue_done", id + "|" + self.bw_fired + "|" + self.bw_loads + "|" + intact + "|" +
		( !self hasweapon( name ) ) + "|" + ( !isdefined( self.bw_ordnance ) ) + "|" + self getcurrentweapon() + "|" + old );
}

countFire( name )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "bw_stop_count" );
	for ( ;; )
	{
		self waittill( "weapon_fired" );
		if ( self getcurrentweapon() == name )
			self.bw_fired++;
	}
}

fieldTrial()
{
	self waittill( "spawned_player" );
	wait 0.6;
	if ( getdvarint( "bw_arsenal_test" ) != 11 )
		self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	if ( getdvarint( "bw_arsenal_test" ) == 20 && getdvar( "bw_exercise" ) == "escort,reaper" )
		self openRange();
	choices = strtok( getdvar( "bw_exercise" ), "," );
	idx = self getentitynumber();
	if ( idx >= choices.size )
		return;
	if ( getdvarint( "bw_arsenal_test" ) == 11 )
	{
		foreach ( choice in strtok( choices[idx], "." ) )
		{
			if ( isdefined( level.bw_defs[choice] ) )
				self scripts\mp\bw_strikes::reward( choice, level.bw_defs[choice].cost );
			// A waittill listener receives only one occurrence per frame.
			wait 0.05;
		}
		return;
	}
	if ( !isdefined( level.bw_defs[choices[idx]] ) )
		return;
	if ( getdvarint( "bw_arsenal_test" ) == 23 )
	{
		while ( gettime() < 7100 )
			wait 0.1;
		self.pers["bw_set"] = scripts\mp\bw_strikes::starterList( "assault" );
		self scripts\mp\bw_strikes::beginKit();
		if ( !isdefined( self.bw_live ) )
			return;
		self audit( "air_kit", self.bw_live.kind );
	}
	id = choices[idx];
	self scripts\mp\bw_strikes::reward( id, level.bw_defs[id].cost );
	// Reserve a firing window per device so a second test shooter does
	// not kill the first while it is still collecting the hit count.
	startAt = 8500;
	if ( getdvarint( "bw_arsenal_test" ) == 10 )
		startAt += idx * 9600;
	while ( gettime() < startAt )
		wait 0.1;
	self audit( "calling", id );
	if ( level.bw_defs[id].native != "" )
	{
		self nativeTrial( id );
		return;
	}
	for ( i = 0; i < 12; i++ )
	{
		if ( self scripts\mp\bw_strikes::deploy() )
			break;
		if ( getdvarint( "bw_arsenal_test" ) == 10 && id == "sam" )
		{
			self audit( "blocked_site", id + "|" + self.pers["bw_ready"].size );
			self outdoorRetry( i );
		}
		self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (0,i * 30,0) );
		wait 0.2;
	}
	self audit( "called", id + "|" + i + "|" + self.pers["bw_ready"].size );
	if ( i == 12 )
		return;
	if ( getdvarint( "bw_arsenal_test" ) == 10 )
	{
		self counterFire( choices.size );
		return;
	}
	if ( id == "deathmachine" || id == "warmachine" )
	{
		self fieldWeapon( id );
		return;
	}
	if ( isdefined( self.bw_remote ) )
	{
		self thread remoteAudit( self.bw_remote );
		if ( getdvarint( "bw_arsenal_test" ) == 5 )
			self thread remoteKeys( self.bw_remote, choices.size );
	}
	if ( id == "sam" )
	{
		foreach ( enemy in level.players )
		{
			if ( maps\mp\bots\_bw_field::hostile( self, enemy ) )
			{
				enemy maps\mp\killstreaks\_uav::useUAV( "uav" );
				break;
			}
		}
	}
	wait 3.2;
	if ( !isdefined( self.bw_sample ) )
		return;
	device = self.bw_sample;
	self audit( "placed", device.bw_type + "|" + int( distance( self.origin, device.origin ) ) );
	if ( id == "vest" || id == "jugger" || id == "reconarmor" )
	{
		self thread maps\mp\bots\_bot_utility::BotPressUse( 1.1 );
		wait 1.5;
		if ( isdefined( self.bw_armor ) )
			self audit( "armor", self.bw_armor + "|" + self.bw_absorb + "|" + self getcurrentweapon() );
		else
			self audit( "no_armor", id );
	}
	if ( id == "ims" || id == "trap" )
	{
		foreach ( enemy in level.players )
		{
			if ( !maps\mp\bots\_bw_field::hostile( self, enemy ) || enemy getentitynumber() < choices.size || isdefined( enemy.bw_actor ) )
				continue;
			enemy.bw_actor = true;
			enemy setorigin( self.origin );
			self audit( "entry", id + "|" + enemy getentitynumber() );
			if ( id == "trap" )
				enemy thread maps\mp\bots\_bot_utility::BotPressUse( 1.5 );
			wait 2.5;
			self audit( "result", id + "|" + isalive( enemy ) + "|" + isdefined( device ) );
			break;
		}
	}
}

countHits( sample, shooter )
{
	self endon( "bw_removed" );
	shooter endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "damage", damage, attacker );
		if ( isdefined( attacker ) && attacker == shooter && damage > 0 )
			sample.hits++;
	}
}

counterFire( reserved )
{
	wait 0.1;
	if ( !isdefined( self.bw_sample ) )
		return;
	device = self.bw_sample;
	id = device.bw_type;
	foreach ( other in level.players )
	{
		if ( other getentitynumber() < reserved || isdefined( other.bw_actor ) ||
			!maps\mp\bots\_bw_field::hostile( self, other ) )
			continue;
		other.bw_actor = true;
		sample = spawnstruct();
		sample.hits = 0;
		deaths = other.pers["deaths"];
		device thread countHits( sample, other );
		where = self.origin;
		foreach ( wp in level.waypoints )
		{
			d = distancesquared( wp.origin, device.origin );
			if ( d < 140000 || d > 470000 || !bullettracepassed( wp.origin + (0,0,50), device.origin + (0,0,20), true, device ) )
				continue;
			where = wp.origin;
			break;
		}
		other setorigin( where + (0,0,4) );
		other takeallweapons();
		other giveweapon( "m240_mp" );
		other switchtoweapon( "m240_mp" );
		wait 2.4;
		if ( !isdefined( device ) || !isdefined( other ) )
			return;
		offset = 19;
		traces = 0;
		for ( height = 4; height < 46; height += 4 )
		{
			point = device.origin + (0,0,height);
			eye = other geteye();
			hit = bullettrace( eye, point + vectornormalize( point - eye ) * 32, true, other );
			if ( isdefined( hit["entity"] ) && hit["entity"] == device )
			{
				// Prefer the center used by botCounter, never the top edge of the hitbox.
				if ( !traces || abs( height - 16 ) < abs( offset - 16 ) )
					offset = height;
				traces++;
			}
		}
		self audit( "collision", id + "|" + traces + "|" + int( distance( where, device.origin ) ) );
		other maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( device.origin + ( 0, 0, offset ) - other geteye() ) );
		other maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+ads" );
		wait 0.6;
		ammo = other getweaponammoclip( "m240_mp" );
		other maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
		wait 3.2;
		other maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
		other maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-ads" );
		left = 0;
		if ( isdefined( device ) )
			left = device.bw_hp;
		self audit( "counterfire", id + "|" + ( ammo - other getweaponammoclip( "m240_mp" ) ) + "|" + left +
			"|" + sample.hits + "|" + ( other.pers["deaths"] - deaths ) + "|" + other getentitynumber() );
		break;
	}
}

remoteAudit( s )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	maxBody = 0;
	maxTravel = 0;
	fire = 0;
	alt = 0;
	focus = 0;
	near = 9000;
	start = s.unit.origin;
	while ( !isdefined( s.closed ) )
	{
		body = distance( self.origin, s.body );
		if ( body > maxBody )
			maxBody = body;
		if ( s.keys["fire"] )
			fire++;
		if ( s.keys["alt"] )
			alt++;
		if ( isdefined( s.focus ) )
		{
			focus++;
			d = distance( s.focus.origin + (0,0,14), s.eye );
			if ( d < near )
				near = d;
		}
		travel = distance( s.unit.origin, start );
		if ( travel > maxTravel )
			maxTravel = travel;
		wait 0.1;
	}
	self audit( "remote_path", s.id + "|" + int( maxBody ) + "|" + int( maxTravel ) );
	self audit( "remote_usage", s.id + "|" + fire + "|" + alt + "|" + focus + "|" + int( near ) +
		"|" + s.rockets + "|" + s.rounds );
	wait 1.8;
	self audit( "remote_exit", s.id + "|" + self getcurrentweapon() + "|" + isdefined( self.usingRemote ) +
		"|" + isdefined( self.bw_remote ) + "|" + self.sessionstate + "|" + self.pers["deaths"] );
}

remoteKeys( s, reserved )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	wait 0.5;
	if ( !isdefined( s.unit ) )
		return;
	// Wait for the missile's fresh-input gate. Exercise a deliberate
	// mid-flight split through the same command listeners as a driver.
	if ( s.id == "hellstorm" )
	{
		wait 2.45;
		if ( !isdefined( s.unit ) || isdefined( s.closed ) )
			return;
		aim = bullettrace( s.unit.origin, s.unit.origin + s.course * 6200, false, s.unit );
		self audit( "dive", s.path.start + "|" + s.path.heading + "|" + s.unit.origin + "|" + s.heading + "|" +
			s.course + "|" + aim["position"] + "|" + aim["surfacetype"] );
	}
	if ( s.id == "hellstorm" || s.id == "valkyrie" || s.id == "rcxd" )
	{
		if ( s.id == "rcxd" )
		{
			self notify( "bw_go" );
			wait 0.4;
			self notify( "bw_stop" );
			wait 0.1;
		}
		before = s.rounds;
		self notify( "bw_trigger" );
		wait 0.05;
		self notify( "bw_lift" );
		wait 0.15;
		self audit( "input", s.id + "|" + s.keys["fire"] + "|" + s.keys["go"] + "|" + before + "|" + s.rounds );
		return;
	}
	self notify( "bw_go" );
	wait 0.6;
	self notify( "bw_stop" );
	wait 0.3;
	if ( !isdefined( s.unit ) )
		return;
	origin = s.camera.origin;
	victim = undefined;
	foreach ( other in level.players )
	{
		if ( other getentitynumber() >= reserved && !isdefined( other.bw_actor ) &&
			maps\mp\bots\_bw_field::hostile( self, other ) )
		{
			victim = other;
			other.bw_actor = true;
			break;
		}
	}
	if ( isdefined( victim ) )
	{
		point = self.origin;
		foreach ( wp in level.waypoints )
		{
			dst = distancesquared( wp.origin, origin );
			if ( dst < 62500 || dst > 9000000 || !bullettracepassed( origin, wp.origin + (0,0,45), false, s.unit ) )
				continue;
			if ( s.id != "reaper" && s.id != "gunship" && dst > 1000000 )
				continue;
			point = wp.origin;
			break;
		}
		victim setorigin( point + (0,0,4) );
		wait 0.4;
		if ( !isdefined( s.unit ) || !isdefined( victim ) )
			return;
		self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( victim geteye() - (0,0,8) - origin ) );
		wait 0.1;
		if ( s.id == "gunship" )
			self notify( "bw_alt" );
		self notify( "bw_trigger" );
		wait 1.3;
		if ( s.id == "gunship" )
			self notify( "bw_alt_off" );
		self notify( "bw_lift" );
		wait 0.3;
		self audit( "input", s.id + "|" + s.keys["fire"] + "|" + s.keys["go"] + "|" + s.burst + "|" + s.rounds );
	}
	self notify( "bw_cancel" );
}

events( name )
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( name, arg, value );
		if ( !isdefined( value ) )
			value = -1;
		self audit( name, arg + "|" + value );
		if ( name == "bw_equipped" && self istestclient() && isdefined( self.bw_live ) &&
			( !isdefined( self.auditPackage ) || self.auditPackage != self.bw_live.key ) )
		{
			// A choice, a point award and a deployment are separate observations.
			kit = self.bw_live;
			self.auditPackage = kit.key;
			rank = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
			skill = -1;
			if ( isdefined( self.pers["bots"]["skill"]["base"] ) )
				skill = self.pers["bots"]["skill"]["base"];
			self audit( "bw_choice", kit.kind + "|" + rank + "|" + skill + "|" + kit.ids[0] + "|" + kit.ids[1] + "|" + kit.ids[2] );
		}
	}
}

drill()
{
	self waittill( "spawned_player" );
	wait 0.6;
	id = self getentitynumber();
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 || !isalive( self ) )
		return;
	kinds = strtok( "assault,support,specialist", "," );
	kind = kinds[id % 3];
	self thread scripts\mp\bw_arsenal::watchResponses();
	self scripts\mp\bw_arsenal::openArsenal( true );
	wait 0.1;
	self notify( "menuresponse", "bw_arsenal", "bw_pick" + ( id % 3 ) );
	wait 0.1;
	if ( !isdefined( self.bw_panel ) || self.bw_panel.page != "strike_options" )
		return;
	self audit( "page", self.bw_panel.kind + "|" + self.bw_panel.options.size );
	self notify( "menuresponse", "bw_arsenal", "bw_pick0" );
	wait 0.1;
	self scripts\mp\bw_arsenal::closeArsenal();
	if ( !isdefined( self.pers["bw_set"] ) )
		return;
	if ( id == 1 && getdvarint( "bw_test_discount" ) )
		self maps\mp\perks\_perks::givePerk( "specialty_hardline" );
	// Exercise the selectable Support item. Other kits must never receive it.
	if ( id == 1 )
		self.pers["bw_set"] = strtok( "radar,counter,moab", "," );
	self scripts\mp\bw_strikes::beginKit();
	if ( !isdefined( self.bw_live ) )
		return;
	self audit( "allowance", int( self maps\mp\_utility::_hasperk( "specialty_hardline" ) ) );
	self audit( "kit", kind + "|" + self.bw_live.kind + "|" + self.killstreaks.size );
	self notify( "objective", "captured" );
	wait 0.05;
	self notify( "destroyed_killstreak" );
	wait 0.05;
	self scripts\mp\bw_strikes::resetLife();
	self audit( "reset", kind + "|" + self.pers["bw_counter"].points + "|" + self.pers["bw_counter"].direct );
	for ( i = 0; i < 8; i++ )
	{
		self scripts\mp\bw_strikes::score( "direct" );
		wait 0.05;
	}
	self audit( "tally", self.pers["bw_counter"].points + "|" + self.pers["bw_counter"].direct );
	if ( id != 1 )
	{
		if ( id == 0 || id == 2 )
		{
			for ( i = 8; i < 25; i++ )
				self scripts\mp\bw_strikes::score( "direct" );
			self audit( "no_automatic", kind + "|" + self.pers["bw_counter"].direct + "|" + self.pers["bw_ready"].size );
		}
		return;
	}
	state = self.pers["bw_counter"];
	for ( i = 10; i < 24 - state.bonus; i++ )
		self scripts\mp\bw_strikes::score( "direct" );
	self audit( "moab_wait", state.points + "|" + self.pers["bw_ready"].size );
	wait 0.1;
	self scripts\mp\bw_strikes::score( "direct" );
	self audit( "moab_ready", state.direct + "|" + self.pers["bw_ready"].size );
	self scripts\mp\bw_strikes::updatePrompt();
	wait 0.1;
	self scripts\mp\bw_strikes::hidePrompt();
	while ( level.inGracePeriod )
		wait 0.1;
	self audit( "moab_press", self scripts\mp\bw_strikes::deploy( self.pers["bw_ready"][0] ) + "|" + self.pers["bw_ready"].size );
	level waittill( "bw_moab_ended" );
	wait 0.15;
	if ( level.teambased )
		self audit( "moab_done", level.gameEnded + "|" + level.teamEMPed[level.otherTeam[self.team]] );
	else
		self audit( "moab_done", level.gameEnded + "|" + ( level.empPlayer == self ) );
}

catalog()
{
	self waittill( "spawned_player" );
	wait 0.6;
	self endon( "death" );
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	id = self getentitynumber();
	if ( !id )
	{
		foreach ( def in level.bw_defs )
			self audit( "art", def.id + "|" + scripts\mp\bw_strikes::rewardIcon( def ) );
	}
	guns = [];
	known = [];
	foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
	{
		foreach ( gun in scripts\mp\bw_arsenal::weaponList( title ) )
		{
			if ( isdefined( known[gun] ) )
				continue;
			known[gun] = 1;
			guns[guns.size] = gun;
		}
	}
	for ( i = id; i < guns.size; i += getdvarint( "bots_manage_fill" ) )
	{
		gun = guns[i];
		slot = scripts\mp\bw_arsenal::weaponSlot( gun );
		old = self scripts\mp\bw_arsenal::baseSlot( index, slot );
		self audit( "catalog", gun + "|" + slot + "|" + scripts\mp\bw_arsenal::icon( gun ) );
		if ( getdvarint( "bw_arsenal_test" ) == 9 )
		{
			self combinations( gun );
			continue;
		}
		foreach ( att in self scripts\mp\bw_arsenal::attachmentList( gun ) )
		{
			if ( !self scripts\mp\bw_arsenal::chooseWeapon( index, gun, att, "none" ) )
			{
				self audit( "locked", gun + "|" + att + "|" + self getplayerdata( "customClasses", index, "perks", 1 ) );
				continue;
			}
			parent = maps\mp\bots\_bw_profiles::base( gun );
			expected = maps\mp\gametypes\_class::buildWeaponName( parent, att, "none" );
			if ( parent != gun )
				expected = maps\mp\bots\_bw_profiles::weapon( gun, expected );
			self maps\mp\gametypes\_class::giveLoadout( self.team, self.class, false );
			wait 0.2;
			actual = self.primaryweapon;
			if ( slot )
				actual = self.secondaryweapon;
			self audit( "issue", gun + "|" + att + "|" + expected + "|" + actual + "|" +
				self hasweapon( expected ) + "|" + ( old == self scripts\mp\bw_arsenal::baseSlot( index, slot ) ) );
		}
		self.pers["bw_arm_" + index] = undefined;
	}
	self audit( "done", id );
}

// Physical registration test on synthetic inventory, independent of
// progression. Mode 8 separately exercises the class/unlock checks.
combinations( gun )
{
	attachments = maps\mp\bots\_bot_script::getAttachmentsForGun( maps\mp\bots\_bw_profiles::base( gun ) );
	self variant( gun, "none", "none" );
	for ( a = 0; a < attachments.size; a++ )
	{
		if ( attachments[a] == "none" || !maps\mp\bots\_bw_profiles::supports( gun, attachments[a] ) )
			continue;
		self variant( gun, attachments[a], "none" );
		for ( b = a + 1; b < attachments.size; b++ )
		{
			if ( attachments[b] == "none" || !maps\mp\bots\_bw_profiles::supports( gun, attachments[b] ) ||
				!maps\mp\bots\_bot_script::isValidAttachmentCombo( attachments[a], attachments[b] ) ||
				!maps\mp\bots\_bw_profiles::registered( gun, attachments[a], attachments[b] ) )
				continue;
			self variant( gun, attachments[a], attachments[b] );
		}
	}
}

variant( gun, a, b )
{
	parent = maps\mp\bots\_bw_profiles::base( gun );
	name = maps\mp\gametypes\_class::buildWeaponName( parent, a, b );
	if ( parent != gun )
		name = maps\mp\bots\_bw_profiles::weapon( gun, name );
	self takeallweapons();
	self giveweapon( name );
	self switchtoweapon( name );
	wait 0.15;
	normal = maps\mp\bots\_bw_profiles::statWeapon( name );
	parts = maps\mp\_utility::getWeaponAttachments( normal );
	item = "none";
	if ( parts.size == 2 )
		item = parts[1];
	self audit( "stat_variant", name + "|" + normal + "|" + parts.size + "|" + parts[0] + "|" + item );
	self audit( "variant", gun + "|" + a + "|" + b + "|" + name + "|" + self hasweapon( name ) +
		"|" + weaponclass( name ) + "|" + weaponclipsize( name ) );
}

storageTrial()
{
	self waittill( "spawned_player" );
	wait 0.3;
	if ( self getentitynumber() >= 3 )
		return;
	previous = self scripts\mp\bw_arsenal::recall( 14, "rotation" );
	if ( isdefined( previous ) )
	{
		self.bw_package = undefined;
		self.pers["bw_set"] = undefined;
		self scripts\mp\bw_strikes::beginKit();
		if ( isdefined( self.bw_live ) )
			self audit( "map_package", self.bw_live.kind + "|" + self.bw_live.key );
		self scripts\mp\bw_arsenal::keep( 0, "package_" + self getplayerdata( "prestige" ) );
		self audit( "rotation", previous[0] + "|" + getdvar( "mapname" ) );
		self scripts\mp\bw_arsenal::keep( 14, "rotation" );
		return;
	}
	self scripts\mp\bw_arsenal::keep( 14, "rotation", getdvar( "mapname" ) );
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	base = self scripts\mp\bw_arsenal::baseSlot( index, 0 );
	self scripts\mp\bw_arsenal::openArsenal( true );
	self scripts\mp\bw_strikes::selectReward( "support" );
	self scripts\mp\bw_strikes::selectReward( "apply" );
	self scripts\mp\bw_arsenal::closeArsenal();
	ok = self scripts\mp\bw_arsenal::chooseWeapon( index, "ak47classic", "none", "none" );
	account = "package_" + self getplayerdata( "prestige" );
	self audit( "stored", index + "|" + ok + "|" + isdefined( self scripts\mp\bw_arsenal::recall( 0, account ) ) );
	self.pers["bw_checked_" + index + "_0"] = undefined;
	self.pers["bw_arm_" + index] = undefined;
	self.bw_package = undefined;
	self.pers["bw_set"] = undefined;
	self scripts\mp\bw_strikes::beginKit();
	if ( isdefined( self.bw_live ) )
		self audit( "recalled", self.bw_live.kind + "|" + self scripts\mp\bw_arsenal::readWeapon( index, 0 ) );
	self scripts\mp\bw_arsenal::keep( index, "gun0", "ak47classic,none,none,different" );
	self.pers["bw_checked_" + index + "_0"] = undefined;
	self.pers["bw_arm_" + index] = undefined;
	original = self scripts\mp\bw_arsenal::readWeapon( index, 0 );
	self audit( "forget", ( base == self scripts\mp\bw_arsenal::baseSlot( index, 0 ) ) + "|" +
		isdefined( self scripts\mp\bw_arsenal::recall( index, "gun0" ) ) + "|" + isdefined( self scripts\mp\bw_arsenal::recall( 0, account ) ) );
}

rewardMenu()
{
	self waittill( "spawned_player" );
	wait 0.6;
	if ( self getentitynumber() > 2 || self scripts\mp\bw_arsenal::activeClass() < 0 )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	self thread scripts\mp\bw_arsenal::watchResponses();
	foreach ( id in strtok( "radar,counter,advanced,vest", "," ) )
		self scripts\mp\bw_strikes::reward( id, level.bw_defs[id].cost );
	while ( gettime() < 8500 )
		wait 0.1;
	self scripts\mp\bw_arsenal::openArsenal( false, true );
	wait 0.1;
	if ( !isdefined( self.bw_panel ) || self.bw_panel.items.size != 4 )
		return;
	self audit( "queue", self.bw_panel.items.size + "|" + self.pers["killstreaks"][0].streakName );
	stale = self.bw_panel.items[1];
	self notify( "menuresponse", "bw_arsenal", "bw_pick3" );
	wait 0.6;
	self audit( "reorder", self.pers["killstreaks"][0].streakName + "|" + self.pers["killstreaks"][1].streakName );
	self scripts\mp\bw_arsenal::openArsenal( false, true );
	wait 0.1;
	self notify( "menuresponse", "bw_arsenal", "bw_pick1" );
	wait 0.6;
	self thread scripts\mp\bw_strikes::chooseReady( stale );
	wait 0.3;
	self audit( "stale", self.pers["bw_ready"].size + "|" + self.pers["bw_ready"][0].id + "|" + self.pers["killstreaks"].size );
}

inventory()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "spawned_player" );
		wait 0.3;
		if ( !isdefined( self.primaryweapon ) || !isdefined( self.secondaryweapon ) || !isalive( self ) )
			continue;
		self audit( "arms", self.primaryweapon + "|" + self hasweapon( self.primaryweapon ) + "|" +
			self.secondaryweapon + "|" + self hasweapon( self.secondaryweapon ) + "|" + self getcurrentweapon() );
	}
}

// Synthetic score inputs exercise the same callbacks without writing stats.
scoring()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	idx = self getentitynumber();
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( idx > 5 || index < 0 )
		return;
	kinds = strtok( "assault,support,specialist", "," );
	kind = kinds[idx % 3];
	self maps\mp\perks\_perks::givePerk( "specialty_hardline" );
	self maps\mp\perks\_perks::givePerk( "specialty_rollover" );
	self maps\mp\perks\_perks::givePerk( "specialty_fastreload" );
	self.pers["bw_set"] = scripts\mp\bw_strikes::defaultList( kind );
	self scripts\mp\bw_strikes::beginKit();
	state = self.pers["bw_counter"];
	if ( !isdefined( state ) )
		return;
	self audit( "hardline", kind + "|" + state.bonus + "|" + self.assists );
	if ( kind == "specialist" )
	{
		remaining = self scripts\mp\bw_strikes::remainingPerks();
		self audit( "preview", remaining[0] );
	}
	self notify( "bomb_planted" );
	wait 0.1;
	self notify( "bomb_defused" );
	wait 0.1;
	self audit( "bombs", kind + "|" + state.points + "|" + state.direct );
	self.assists++;
	wait 0.35;
	self audit( "half", kind + "|" + state.points + "|" + state.half );
	self.assists++;
	wait 0.35;
	self audit( "pair", kind + "|" + state.points + "|" + state.half );
	foreach ( enemy in level.players )
	{
		if ( !maps\mp\bots\_bw_field::hostile( self, enemy ) || enemy getentitynumber() <= 5 )
			continue;
		source = spawnstruct();
		source.lifeId = self.pers["deaths"] - 1;
		scripts\mp\bw_strikes::record( enemy, source, self, "MOD_RIFLE_BULLET", "cobra_20mm_mp" );
		scripts\mp\bw_strikes::record( enemy, self, self, "MOD_EXPLOSIVE", "nuke_mp" );
		self audit( "previous", kind + "|" + state.points + "|" + state.direct );
		source.lifeId = self.pers["deaths"];
		scripts\mp\bw_strikes::record( enemy, source, self, "MOD_RIFLE_BULLET", "sentry_minigun_mp" );
		self audit( "chain", kind + "|" + state.points + "|" + state.direct );
		for ( i = 0; i < 23; i++ )
			scripts\mp\bw_strikes::record( enemy, self, self, "MOD_RIFLE_BULLET", "m4_mp" );
		self audit( "before_bonus", kind + "|" + state.direct + "|" + self.pers["bw_ready"].size );
		scripts\mp\bw_strikes::record( enemy, self, self, "MOD_MELEE", "m4_mp" );
		self audit( "bonus", kind + "|" + state.direct + "|" + self.pers["bw_ready"].size );
		break;
	}
}

// Exercise live damage hooks and bounds with an isolated, seated target.
protection()
{
	self waittill( "spawned_player" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	idx = self getentitynumber();
	if ( idx > 5 )
		return;
	kits = strtok( "vest,jugger,reconarmor", "," );
	id = kits[idx % 3];
	self maps\mp\bots\_bw_field::armor( id );
	wait 1;
	foreach ( other in level.players )
	{
		if ( !maps\mp\bots\_bw_field::hostile( self, other ) )
			continue;
		hp = self.health;
		before = self.bw_absorb;
		melee = self maps\mp\bots\_bw_field::absorb( other, 50, 0, "MOD_MELEE", "m4_mp", "none" );
		fall = self maps\mp\bots\_bw_field::absorb( other, 50, 0, "MOD_FALLING", "none", "none" );
		shield = self maps\mp\bots\_bw_field::absorb( other, 50, 0, "MOD_RIFLE_BULLET", "m4_mp", "shield" );
		self audit( "bypass", id + "|" + melee + "|" + fall + "|" + shield + "|" + ( before == self.bw_absorb ) );
		self thread [[ level.callbackplayerdamage ]]( other, other, 50, 0, "MOD_RIFLE_BULLET", "m4_mp",
			self.origin + (0,0,45), (1,0,0), "none", 0 );
		wait 0.15;
		self audit( "protected", id + "|" + before + "|" + self.bw_absorb + "|" + ( hp - self.health ) );
		wait 3.5;
		left = self.bw_absorb;
		finalDamage = self maps\mp\bots\_bw_field::absorb( other, 1000, 0, "MOD_RIFLE_BULLET", "m4_mp", "none" );
		self audit( "depleted", id + "|" + left + "|" + finalDamage + "|" + isdefined( self.bw_armor ) );
		break;
	}
}

// Read the first actual ammo change at 20 Hz. Do not equate animation end
// with magazine insertion. Single-round actions use segmentTrial instead.
magazineTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	idx = self getentitynumber();
	total = getdvarint( "bots_manage_fill" );
	position = 0;
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		base = maps\mp\bots\_bw_profiles::base( id );
		if ( base == "spas12" || id == "hs10" || id == "r700" )
			continue;
		if ( position % total == idx )
		{
			name = maps\mp\bots\_bw_profiles::weapon( id, base + "_mp" );
			self takeallweapons();
			self giveweapon( name );
			self switchtoweapon( name );
			wait 1.65;
			for ( fast = 0; fast < 2; fast++ )
			{
				if ( fast )
					self maps\mp\_utility::_setPerk( "specialty_fastreload" );
				else
					self maps\mp\_utility::_unsetPerk( "specialty_fastreload" );
				self checkMagazine( name, fast, 1 );
				self checkMagazine( name, fast, 0 );
			}
		}
		position++;
	}
	self audit( "magazine_done", position );
}

checkMagazine( name, fast, before )
{
	clip = weaponclipsize( name );
	self setweaponammostock( name, clip );
	self setweaponammoclip( name, before );
	start = gettime();
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+reload" );
	wait 0.2;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
	while ( self getweaponammoclip( name ) == before && gettime() < start + 8500 )
		wait 0.05;
	elapsed = gettime() - start;
	ok = self getcurrentweapon() == name && weaponinheritsperks( name ) &&
		self maps\mp\_utility::_hasPerk( "specialty_fastreload" ) == fast;
	self audit( "magazine", name + "|" + fast + "|" + before + "|" + ok + "|" +
		self getweaponammoclip( name ) + "|" + self getweaponammostock( name ) + "|" + elapsed );
	// The bolt or feed cover can still be moving after the HUD changed.
	if ( weaponclass( name ) == "mg" )
		wait 3.25;
	else
		wait 2.25;
}

// Check individual inserts in live weapon state. Reading at every server
// tick catches a magazine refill disguised as a sequence of shell animations.
segmentTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 11500 )
		wait 0.1;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (-65,0,0) );
	total = getdvarint( "bots_manage_fill" );
	position = 0;
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		base = maps\mp\bots\_bw_profiles::base( id );
		if ( base != "spas12" && id != "hs10" && id != "r700" )
			continue;
		foreach ( option in strtok( "none,xmags", "," ) )
		{
			if ( position % total == self getentitynumber() )
				self checkSegments( id, base, option );
			position++;
		}
	}
	self audit( "insert_done", position );
}

checkSegments( id, base, option )
{
	old = maps\mp\gametypes\_class::buildWeaponName( base, option, "none" );
	name = maps\mp\bots\_bw_profiles::weapon( id, old );
	self takeallweapons();
	self giveweapon( name );
	self switchtoweapon( name );
	wait 1.65;
	capacity = weaponclipsize( name );
	for ( stop = 0; stop < 2; stop++ )
	{
		self setweaponammostock( name, capacity * 2 );
		self setweaponammoclip( name, 1 );
		wait 0.1;
		last = self getweaponammoclip( name );
		before = self getweaponammostock( name );
		valid = self getcurrentweapon() == name && last == 1 && before == capacity * 2;
		start = gettime();
		sent = start;
		first = 0;
		count = 0;
		shot = 0;
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+reload" );
		budget = 10000;
		if ( capacity > 16 )
			budget += 600 * ( capacity - 16 );
		while ( gettime() - start < budget )
		{
			wait 0.05;
			if ( sent && gettime() - sent >= 200 )
			{
				self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
				sent = 0;
			}
			current = self getweaponammoclip( name );
			if ( current < last )
			{
				shot = last - current;
				break;
			}
			if ( current == last )
				continue;
			count++;
			valid = valid && current == last + 1 && self getweaponammostock( name ) == before - count;
			last = current;
			if ( last == capacity )
				break;
			if ( !first )
			{
				first = gettime() - start;
				if ( stop )
					self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
			}
		}
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
		elapsed = gettime() - start;
		wait 1.58;
		reserve = self getweaponammostock( name );
		ready = self getweaponammoclip( name );
		valid = valid && self getcurrentweapon() == name && ready == 1 + count - shot && reserve == before - count;
		self audit( "insert", id + "|" + option + "|" + stop + "|" + capacity + "|" + count + "|" +
			shot + "|" + ready + "|" + reserve + "|" + valid + "|" + first + "|" + elapsed );
	}
}

// Empty or reload one inventory slot and verify the other remains intact.
pairedTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 12000 )
		wait 0.1;
	// The initial spawn can clear the first freeze while setting up input.
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	idx = self getentitynumber();
	total = getdvarint( "bots_manage_fill" );
	position = 0;
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		if ( id == "mp932" )
			continue;
		foreach ( option in strtok( "none,xmags", "," ) )
		{
			if ( !maps\mp\bots\_bw_profiles::supports( id, option ) )
				continue;
			if ( position % total == idx )
				self checkPair( id, option );
			position++;
		}
	}
	self audit( "pair_done", position );
}

checkPair( id, option )
{
	mainId = id;
	sideId = "mp932";
	if ( scripts\mp\bw_arsenal::weaponSlot( id ) )
	{
		mainId = "famasauto";
		sideId = id;
	}
	first = maps\mp\bots\_bw_profiles::base( mainId );
	second = maps\mp\bots\_bw_profiles::base( sideId );
	name = maps\mp\bots\_bw_profiles::weapon( mainId, maps\mp\gametypes\_class::buildWeaponName( first, option, "none" ) );
	side = maps\mp\bots\_bw_profiles::weapon( sideId, maps\mp\gametypes\_class::buildWeaponName( second, option, "none" ) );
	self takeallweapons();
	self giveweapon( name );
	self giveweapon( side );
	wait 0.1;
	// The belt-fed pair needs enough reserve to fill an extended box.
	// Keep the two pools distinct so a shared ammo index cannot pass.
	reserve = 47;
	if ( weaponclipsize( name ) > 56 )
		reserve = weaponclipsize( name ) + 7;
	self setweaponammostock( name, int( min( reserve, weaponclipsize( name ) * 3 ) ) );
	self setweaponammostock( side, int( min( 59, weaponclipsize( side ) * 3 ) ) );
	self setweaponammoclip( name, int( min( 9, weaponclipsize( name ) - 2 ) ) );
	self setweaponammoclip( side, int( min( 11, weaponclipsize( side ) - 2 ) ) );
	self switchtoweapon( name );
	wait 1.65;
	slots = self hasweapon( name ) && self hasweapon( side ) && self getcurrentweapon() == name;
	self audit( "pair_ready", id + "|" + option + "|" + slots + "|" + self getweaponammostock( name ) + "|" +
		self getweaponammostock( side ) + "|" + self getweaponammoclip( name ) + "|" + self getweaponammoclip( side ) );
	self reloadSlot( name, side, id, option, 0 );
	self switchtoweapon( side );
	wait 1.6;
	self reloadSlot( side, name, id, option, 1 );
}

reloadSlot( gun, other, id, option, slot )
{
	before = self getweaponammostock( gun );
	held = self getweaponammoclip( gun );
	reserve = self getweaponammostock( other );
	clip = self getweaponammoclip( other );
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+reload" );
	wait 0.3;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
	if ( weaponclass( gun ) == "mg" )
		wait 6.7;
	else if ( slot && maps\mp\bots\_bw_profiles::base( id ) == "spas12" )
	{
		// Pump guns transfer one shell at a time. The extended KSG
		// needs nine in this drill. Check both pools after the last.
		delay = max( 3.5, 1.25 + 0.6 * ( weaponclipsize( gun ) - held ) );
		wait delay;
	}
	else
		wait 3.5;
	total = self getweaponammostock( gun ) + self getweaponammoclip( gun );
	full = self getweaponammoclip( gun ) == weaponclipsize( gun );
	stable = clip == self getweaponammoclip( other ) && reserve == self getweaponammostock( other );

	self audit( "pair_reload", id + "|" + option + "|" + slot + "|" + ( self getcurrentweapon() == gun ) +
		"|" + full + "|" + ( total == before + held ) + "|" + stable );
}

// Compare HUD consumption against a real hit on a second test player.
// A single pellet in the spread path can consume ammo without hitting.
// Increasing the pellet count can apply multiple hits to one target.
slugTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	if ( !self istestclient() || getdvar( "mapname" ) != "mp_rust" || !getdvarint( "sv_lanonly" ) )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 11500 )
		wait .1;
	if ( self getentitynumber() != 0 || level.players.size != 2 )
		return;
	target = undefined;
	foreach ( other in level.players )
	{
		if ( !other istestclient() )
			return;
		other maps\mp\bots\_bot_utility::BotFreezeControls( true );
		if ( other.team != self.team && isalive( other ) )
			target = other;
	}
	if ( !isdefined( target ) )
		return;
	target takeallweapons();
	target.maxhealth = 4000;
	target.health = target.maxhealth;
	self maps\mp\_utility::_unsetPerk( "specialty_bulletdamage" );
	options = strtok( "none,fmj,reflex,silencer,xmags", "," );
	count = 0;
	for ( i = 0; i < options.size; i++ )
	{
		for ( j = 0; j < options.size; j++ )
		{
			if ( j && ( !i || j <= i ) )
				continue;
			parent = maps\mp\gametypes\_class::buildWeaponName( "spas12", options[i], options[j] );
			gun = maps\mp\bots\_bw_profiles::weapon( "ksg", parent );
			if ( !isdefined( gun ) )
				continue;
			self takeallweapons();
			self giveweapon( gun );
			self switchtoweapon( gun );
			wait 1.5;
			self slugShot( target, gun, true );
			self slugShot( target, gun, false );
			count++;
		}
	}
	self audit( "slug_done", count );
}

slugShot( target, gun, ads )
{
	if ( !isalive( target ) || !target istestclient() )
		return;
	self setorigin( (1504,1270,-211) );
	if ( ads )
	{
		target setorigin( (1504,1020,-222) );
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+ads" );
	}
	else
	{
		target setorigin( (1504,1231,-211) );
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-ads" );
	}
	wait .62;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( target geteye() + (0,0,-20) - self geteye() ) );
	wait .37;
	eye = self geteye();
	trace = bullettrace( eye, eye + anglestoforward( self getplayerangles() ) * 400, true, self );
	aligned = isdefined( trace["entity"] ) && trace["entity"] == target;
	ready = self getcurrentweapon() == gun && ( self playerads() > .95 ) == ads;
	target.health = target.maxhealth;
	clip = self getweaponammoclip( gun );
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
	wait .25;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
	wait .15;
	self audit( "slug", gun + "|" + ads + "|" + ready + "|" + aligned + "|" +
		( clip - self getweaponammoclip( gun ) ) + "|" + ( target.maxhealth - target.health ) );
	wait .83;
}

// Validate all nine native camouflage variants or the independent
// class mesh, including each visible attachment. No unlock writes.
profileTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	idx = self getentitynumber();
	total = getdvarint( "bots_manage_fill" );
	position = 0;
	index = -1;
	drawing = getdvarint( "bw_arsenal_test" ) == 27 || getdvarint( "bw_arsenal_test" ) == 30;
	if ( drawing )
	{
		index = self scripts\mp\bw_arsenal::activeClass();
		if ( index < 0 || !self istestclient() || !getdvarint( "sv_lanonly" ) )
			return;
		self setplayerdata( "customClasses", index, "perks", 1, "specialty_bling" );
		self.pers["bw_arm_" + index] = undefined;
	}
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		gun = maps\mp\bots\_bw_profiles::base( id );
		options = strtok( "none,acog,eotech,fmj,grip,heartbeat,reflex,rof,silencer,thermal,xmags", "," );
		for ( a = 0; a < options.size; a++ )
		{
			if ( !maps\mp\bots\_bw_profiles::supports( id, options[a] ) )
				continue;
			for ( b = 0; b < options.size; b++ )
			{
				if ( b && ( !a || b <= a || !maps\mp\bots\_bw_profiles::supports( id, options[b] ) ||
					( maps\mp\bots\_bw_profiles::optic( options[a] ) && maps\mp\bots\_bw_profiles::optic( options[b] ) ) ||
					!maps\mp\bots\_bw_profiles::registered( id, options[a], options[b] ) ) )
					continue;
				if ( position % total == idx )
				{
					if ( drawing )
						self auditBotProfile( index, id, options[a], options[b] );
					else
						self cycleProfile( gun, id, options[a], options[b] );
				}
				position++;
			}
		}
	}
	self audit( "profile_done", position );
}

// Check the ordinary bot chooser first, then replay each valid index of
// the same draw to verify issue and attachment retention independently.
auditBotProfile( index, id, first, second )
{
	gun = maps\mp\bots\_bw_profiles::base( id );
	slot = scripts\mp\bw_arsenal::weaponSlot( id );
	old = maps\mp\gametypes\_class::buildWeaponName( gun, first, second );
	name = maps\mp\bots\_bw_profiles::weapon( id, old );
	xp = maps\mp\gametypes\_rank::getrankinfominxp( maps\mp\bots\_bw_profiles::unlockLevel( id ) - 1 );
	self setplayerdata( "experience", xp - 1 );
	wait 0.1;
	early = self maps\mp\bots\_bw_profiles::botOptions( index, gun, old );
	locked = true;
	foreach ( other in early )
	{
		if ( other == id )
			locked = false;
	}
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	wait 0.1;
	key = "bw_profile_" + index + "_" + gun + "_pick";
	self.pers[key] = undefined;
	firstPick = self maps\mp\bots\_bw_profiles::botChoice( index, old );
	again = self maps\mp\bots\_bw_profiles::botChoice( index, old );
	stable = isdefined( firstPick ) && isdefined( again ) && firstPick == again;
	label = "none";
	if ( stable )
		label = firstPick;
	available = self maps\mp\bots\_bw_profiles::botOptions( index, gun, old );
	pick = -1;
	for ( n = 0; n < available.size; n++ )
	{
		if ( available[n] == id )
			pick = n;
	}
	if ( pick >= 0 )
		self.pers[key] = pick;
	if ( getdvarint( "bw_arsenal_test" ) == 30 )
	{
		// Issue through the same verified exchange used at a normal spawn.
		// The second pass must grant the maximum loose reserve exactly once.
		self auditIssue( index, slot, old, name, false );
		self auditIssue( index, slot, old, name, true );
		self maps\mp\_utility::_unsetPerk( "specialty_extraammo" );
		return;
	}
	self takeallweapons();
	self giveweapon( old );
	// Start with an incorrect primary flag. A secondary must leave it alone.
	sniper = ( weaponclass( name ) == "sniper" );
	self.isSniper = !sniper;
	if ( slot )
	{
		sniper = ( first == "none" );
		self.isSniper = sniper;
	}
	self maps\mp\bots\_bw_profiles::issueSlot( index, slot, old, 0 );
	issued = self hasweapon( name ) && !self hasweapon( old ) && self.isSniper == sniper;
	blocked = !isdefined( self maps\mp\bots\_bw_profiles::botChoice( index, gun + "_gl_mp" ) );
	self audit( "bot_profile", name + "|" + locked + "|" + label + "|" + available.size +
		"|" + issued + "|" + blocked );
	wait 0.15;
}

auditIssue( index, slot, old, name, full )
{
	if ( !self istestclient() || !getdvarint( "sv_lanonly" ) )
		return;
	self takeallweapons();
	if ( full )
		self maps\mp\_utility::_setPerk( "specialty_extraammo" );
	else
		self maps\mp\_utility::_unsetPerk( "specialty_extraammo" );
	self giveweapon( old );
	self maps\mp\bots\_bw_profiles::issueSlot( index, slot, old, 0 );
	wait 0.1;
	ok = self hasweapon( name ) && !self hasweapon( old ) && weaponinheritsperks( name );
	self audit( "issue_ammo", name + "|" + full + "|" + ok + "|" +
		self getweaponammoclip( name ) + "|" + self getweaponammostock( name ) );
}

cycleProfile( gun, id, first, second )
{
	parent = maps\mp\gametypes\_class::buildWeaponName( gun, first, second );
	name = maps\mp\bots\_bw_profiles::weapon( id, parent );
	reference = parent;
	extraMuzzle = false;
	if ( gun == "m21" && !maps\mp\bots\_bw_profiles::authored( id ) && first != "thermal" && second != "thermal" )
	{
		// ACOG is standard. A native reference can encode only two
		// attachments. Account for the muzzle on a suppressed sensor kit.
		adapter = "none";
		suppressed = first == "silencer" || second == "silencer";
		if ( first == "heartbeat" || second == "heartbeat" )
		{
			adapter = "heartbeat";
			extraMuzzle = suppressed;
		}
		else if ( suppressed )
			adapter = "silencer";
		reference = maps\mp\gametypes\_class::buildWeaponName( gun, "acog", adapter );
	}
	self takeallweapons();
	self giveweapon( name );
	self givemaxammo( name );
	self switchtoweapon( name );
	wait 1.65;
	clip = weaponclipsize( name );
	ready = self hasweapon( name ) && self getcurrentweapon() == name && clip == self getweaponammoclip( name );
	if ( weaponburstcount( name ) > 0 )
		self audit( "profile_burst", name + "|" + weaponburstcount( name ) );
	self audit( "profile_trigger", name + "|" + maps\mp\bots\_bot_utility::WeaponIsFullAuto( name ) +
		"|" + self.bot.is_cur_full_auto + "|" + self maps\mp\bots\_bot_internal::botGetWeaponFamily( name ) +
		"|" + weaponfiretime( name ) );
	if ( maps\mp\bots\_bw_profiles::authored( id ) )
	{
		models = getweaponmodel( name ) == "weapon_bw_" + id && getweaponmodel( name ) != getweaponmodel( reference );
		baseHidden = [];
		complete = maps\mp\bots\_bw_profiles::retainsMounts( id );
		sight = maps\mp\bots\_bw_profiles::optic( first ) || maps\mp\bots\_bw_profiles::optic( second );
		if ( maps\mp\bots\_bw_profiles::supports( id, "reflex" ) )
		{
			if ( sight )
			{
				baseHidden[baseHidden.size] = "tag_sight_on";
				// These feed covers carry a rear aperture that moves independently of the front post.
				if ( id == "m249saw" || id == "mk46" || id == "mk48" || id == "lsat" )
					baseHidden[baseHidden.size] = "tag_rear_sight";
			}
			if ( first != "reflex" && second != "reflex" )
				baseHidden[baseHidden.size] = "tag_red_dot";
		}
		if ( complete )
		{
			if ( first != "eotech" && second != "eotech" && maps\mp\bots\_bw_profiles::supports( id, "eotech" ) )
				baseHidden[baseHidden.size] = "tag_eotech";
			if ( first != "acog" && second != "acog" && maps\mp\bots\_bw_profiles::supports( id, "acog" ) )
				baseHidden[baseHidden.size] = "tag_acog_2";
			if ( first != "thermal" && second != "thermal" && maps\mp\bots\_bw_profiles::supports( id, "thermal" ) )
				baseHidden[baseHidden.size] = "tag_thermal_scope";
			if ( first != "heartbeat" && second != "heartbeat" && maps\mp\bots\_bw_profiles::supports( id, "heartbeat" ) )
			{
				baseHidden[baseHidden.size] = "tag_heartbeat";
				baseHidden[baseHidden.size] = "tag_motion_tracker";
			}
			// The MK14 has a built-in ACOG in place of its selectable thermal optic.
			if ( id == "m14ebr" && ( first == "thermal" || second == "thermal" ) )
				baseHidden[baseHidden.size] = "tag_acog_2";
			if ( maps\mp\bots\_bw_profiles::supports( id, "grip" ) )
			{
				if ( first == "grip" || second == "grip" )
					baseHidden[baseHidden.size] = "tag_grip_folded";
				else
					baseHidden[baseHidden.size] = "tag_foregrip";
			}
		}
		foreach ( tag in strtok( "silencer,xmags", "," ) )
		{
			if ( maps\mp\bots\_bw_profiles::supports( id, tag ) && first != tag && second != tag )
				baseHidden[baseHidden.size] = "tag_" + tag;
		}
		if ( id == "g3" || id == "mp44" || id == "hk21" || id == "falauto" || id == "m14classic" )
		{
			if ( first != "xmags" && second != "xmags" )
				baseHidden[baseHidden.size] = "tag_xmags_02";
			else if ( id == "hk21" )
				baseHidden[baseHidden.size] = "tag_box_feed_02";
		}
		// Extended feeds replace the complete standard box or drum.
		if ( first == "xmags" || second == "xmags" )
		{
			switch ( id )
			{
				case "rpk":
				case "hk21":
				case "hamr":
				case "qbb":
				case "mg36":
					baseHidden[baseHidden.size] = "tag_box_feed";
					break;
			}
		}
	}
	else
	{
		models = true;
		// Native secondary platforms may ship unused finish slots. Only
		// compare the slots issued by this class, including the base model.
		slots = 1;
		if ( maps\mp\bots\_bw_paint::primary( id ) )
			slots = 9;
		for ( c = 0; c < slots; c++ )
		{
			if ( getweaponmodel( name, c ) == "" || getweaponmodel( name, c ) != getweaponmodel( reference, c ) )
				models = false;
		}
		baseHidden = getweaponhidetags( reference );
	}
	newHidden = getweaponhidetags( name );
	visibleMuzzle = false;
	tags = true;
	foreach ( old in baseHidden )
	{
		if ( extraMuzzle && old == "tag_silencer" )
		{
			visibleMuzzle = true;
			continue;
		}
		found = false;
		foreach ( item in newHidden )
		{
			if ( old == item )
				found = true;
		}
		if ( !found )
			tags = false;
	}
	if ( extraMuzzle != visibleMuzzle || baseHidden.size != newHidden.size + visibleMuzzle )
		tags = false;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (-65,0,0) );
	self notify( "bot_ads" );
	for ( i = 0; i < 10; i++ )
	{
		self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+ads" );
		wait 0.1;
		if ( self playerads() >= 0.95 )
			break;
	}
	targeting = self playerads() >= 0.95;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
	wait 0.85;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-ads" );
	if ( weaponclass( name ) == "spread" || weaponclass( name ) == "sniper" )
		wait 1.15;
	else
		wait 0.55;
	used = clip - self getweaponammoclip( name );
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+reload" );
	wait 0.25;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-reload" );
	if ( weaponclass( name ) == "mg" )
		wait 6.7;
	else
		wait 3.55;
	self audit( "profile_cycle", name + "|" + ready + "|" + models + "|" + tags + "|" + targeting +
		"|" + used + "|" + ( self getweaponammoclip( name ) == clip ) );
}

// Only connected test clients enter this isolated LAN probe. Validate the
// actual unlock, kit and downgrade paths at the exact XP boundaries.
levelTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 || !self istestclient() )
		return;
	// Bot initialization resets the early freeze. Leave the spawn
	// behavior intact and isolate weapon input for the actual test.
	self audit( "boundary_freeze", self maps\mp\bots\_bot_utility::BotIsFrozen() );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_marathon" );
	position = 0;
	done = [];
	foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
	{
		foreach ( gun in scripts\mp\bw_arsenal::weaponList( title ) )
		{
			if ( isdefined( done[gun] ) )
				continue;
			done[gun] = 1;
			position++;
			if ( ( position - 1 ) % getdvarint( "bots_manage_fill" ) != self getentitynumber() )
				continue;
			self boundary( gun, index );
		}
	}
	self audit( "level_done", position );
}

boundary( gun, index )
{
	needed = maps\mp\bots\_bw_profiles::unlockLevel( gun );
	slot = scripts\mp\bw_arsenal::weaponSlot( gun );
	if ( needed < 1 || needed > level.maxrank + 1 || slot < 0 )
	{
		self audit( "bad_level", gun );
		return;
	}
	xp = maps\mp\gametypes\_rank::getrankinfominxp( needed - 1 );
	self.pers["bw_arm_" + index] = undefined;
	early = false;
	if ( needed > 1 )
	{
		self setplayerdata( "experience", xp - 1 );
		wait 0.1;
		early = self scripts\mp\bw_arsenal::chooseWeapon( index, gun, "none", "none" );
	}
	self setplayerdata( "experience", xp );
	wait 0.1;
	actualRank = maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	ok = self scripts\mp\bw_arsenal::chooseWeapon( index, gun, "none", "none" );
	parent = maps\mp\bots\_bw_profiles::base( gun );
	name = maps\mp\gametypes\_class::buildWeaponName( parent, "none", "none" );
	if ( parent != gun )
		name = maps\mp\bots\_bw_profiles::weapon( gun, name );
	self maps\mp\gametypes\_class::giveLoadout( self.team, self.class, false );
	wait 1.4;
	equipped = self hasweapon( name );
	if ( equipped && slot && parent != gun )
	{
		// Lowering an equipped heavy rifle can outlast the secondary raise.
		// Wait for the actual transition and report the time, including a
		// timeout if it never completes. Never credit just having the gun.
		fromWeapon = self getcurrentweapon();
		start = gettime();
		self switchtoweapon( name );
		while ( gettime() - start < 2500 && self getcurrentweapon() != name )
			wait 0.05;
		self audit( "draw_time", gun + "|" + fromWeapon + "|" + ( gettime() - start ) + "|" + self getcurrentweapon() );
	}
	drawn = self getcurrentweapon() == name;
	used = 0;
	if ( parent != gun )
	{
		before = self getweaponammoclip( name );
		self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (-65,0,0) );
		for ( trigger = 0; trigger < 2; trigger++ )
		{
			if ( self getcurrentweapon() != name )
			{
				self audit( "draw_interrupted", gun + "|" + name + "|" + self getcurrentweapon() );
				break;
			}
			self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "+fire" );
			wait 0.6;
			self maps\mp\bots\_bot_utility::BotBuiltinBotAction( "-fire" );
			used = before - self getweaponammoclip( name );
			if ( used > 0 )
				break;
			// A kit can be current while the raise animation is still active.
			self audit( "draw_retry", gun + "|" + name );
			wait 0.25;
		}
	}
	retained = false;
	if ( needed > 1 )
	{
		self setplayerdata( "experience", xp - 1 );
		wait 0.1;
		retained = isdefined( self scripts\mp\bw_arsenal::selection( index, slot ) );
	}
	self audit( "boundary", gun + "|" + needed + "|" + actualRank + "|" + early + "|" + ok + "|" +
		equipped + "|" + retained + "|" + drawn + "|" + used );
	self.pers["bw_arm_" + index] = undefined;
}

// The UI sends only fixed menu responses. Exercise the transaction decoder
// with complete frames, including incomplete and out-of-order transactions.
frame( index, values, n )
{
	self maps\mp\bots\_bw_classlink::receive( "start_" + index );
	keys = strtok( "p,a,b,s,c,d,x,y,z,v", "," );
	tokens = strtok( values, "," );
	for ( i = 0; i < n; i++ )
	{
		self maps\mp\bots\_bw_classlink::receive( keys[i] + "_" + tokens[i] );
	}
	return self maps\mp\bots\_bw_classlink::receive( "apply" );
}

// Isolated test clients only. Exercise each profile separately, including
// rejection one headshot early and revalidation after losing eligibility.
paintTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	if ( !self istestclient() || !getdvarint( "sv_lanonly" ) )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_marathon" );
	wait 0.15;
	book = self maps\mp\bots\_bw_paint::progress();
	count = 0;
	foreach ( id in maps\mp\bots\_bw_profiles::ids() )
	{
		run = count % getdvarint( "bots_manage_fill" ) == self getentitynumber();
		count++;
		if ( !run )
			continue;
		if ( !maps\mp\bots\_bw_paint::primary( id ) )
		{
			self audit( "paint_secondary", id + "|" + self maps\mp\bots\_bw_paint::eligible( id, "2" ) );
			continue;
		}
		gun = maps\mp\bots\_bw_profiles::base( id );
		old = gun + "_mp";
		weapon = maps\mp\bots\_bw_profiles::weapon( id, old );
		packet = id + ",none,none,none,none,none,none,none,none";
		keep = self scripts\mp\bw_arsenal::baseSlot( index, 0 );
		for ( i = 0; i <= 8; i++ )
		{
			slot = "" + i;
			if ( !i )
				slot = "none";
			book.counts = [];
			gate = maps\mp\bots\_bw_paint::target( i );
			early = true;
			if ( gate )
			{
				self frame( index, packet, 9 );
				book.counts[id] = gate - 1;
				blocked = self frame( index, packet + "," + slot, 10 );
				info = self maps\mp\bots\_bw_classlink::record( index );
				early = !blocked && info[0] == id && info[9] == "none";
			}
			book.counts[id] = gate;
			valid = self frame( index, packet + "," + slot, 10 );
			choice = self scripts\mp\bw_arsenal::selection( index, 0 );
			equipped = self maps\mp\bots\_bw_paint::equipped( index, id, choice );
			model = getweaponmodel( weapon, equipped );
			self takeallweapons();
			self giveweapon( old );
			self maps\mp\bots\_bw_profiles::issueSlot( index, 0, old, 8 );
			issued = self hasweapon( weapon ) && !self hasweapon( old ) &&
				self.isSniper == ( weaponclass( weapon ) == "sniper" );
			info = self maps\mp\bots\_bw_classlink::record( index );
			saved = info[0] == id && info[9] == slot && keep == self scripts\mp\bw_arsenal::baseSlot( index, 0 );
			recheck = true;
			if ( gate )
			{
				book.counts[id] = 0;
				recheck = self maps\mp\bots\_bw_paint::equipped( index, id, choice ) == 0;
			}
			draw = self maps\mp\bots\_bw_paint::equipped( index, id, undefined );
			stable = ( draw == 0 || draw == 2 || draw == 3 ) &&
				self maps\mp\bots\_bw_paint::equipped( index, id, undefined ) == draw;
			self audit( "paint_slot", id + "|" + i + "|" + gate + "|" + early + "|" + valid + "|" + equipped +
				"|" + model + "|" + issued + "|" + saved + "|" + recheck + "|" + stable );
			wait 0.1;
		}
	}
	foreach ( bad in strtok( "paint1,2,g3,5;paint1,0,mp932,2;paint1,0,service,8;paint1,0,g3,0;paint1,0,g3,6,g3,2;paint1,0,g3,12a;paint1,0,g3,2,;paint1,0,unknown,12;paint1,0,g3,010;paint1,0,g3,-1;paint1,0,g3,1234567", ";" ) )
	{
		if ( isdefined( maps\mp\bots\_bw_paint::decode( bad, 0 ) ) )
			return;
	}
	data = maps\mp\bots\_bw_paint::decode( "paint1,0,g3,6,g36c,2", 0 );
	same = maps\mp\bots\_bw_paint::decode( maps\mp\bots\_bw_paint::encode( data, 0 ), 0 );
	self audit( "paint_done", count + "|" + same["g3"] + "|" + same["g36c"] );
}

classTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_marathon" );
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	old = self scripts\mp\bw_arsenal::baseSlot( index, 0 );
	wait 0.1;
	good = "scar30,none,none,deserteaglegold,none,none,radar,counter,emp";
	self frame( index, good, 9 );
	wait 0.05;
	self auditKit( index, "chosen", old );
	self maps\mp\gametypes\_class::giveLoadout( self.team, self.class, false );
	wait 1.2;
	self audit( "class_spawn", self.primaryweapon + "|" + self.secondaryweapon + "|" + self getcurrentweapon() );
	bad = strtok( "m4,none,none,usp,none,none,uav,predator,uav;m4,none,none,usp,none,none,uav,predator,emp;m4,none,none,usp,none,none,uav,ims,predator;m4,none,none,usp,none,none,uav,predator,moab;m4,none,none,usp,none,silencer,uav,predator,ac130;m4,none,none,spoof,none,none,uav,predator,ac130;usp,none,none,m4,none,none,uav,predator,ac130;m4,none,none,usp,none,none,uav,predator,missing", ";" );
	foreach ( packet in bad )
	{
		self frame( index, packet, 9 );
		self auditKit( index, "reject", old );
	}
	next = "m4,none,none,usp,none,none,uav,predator,ac130";
	self frame( index, next, 8 );
	self auditKit( index, "partial", old );
	self frame( 15, next, 9 );
	self auditKit( index, "overflow", old );
	self maps\mp\bots\_bw_classlink::receive( "start_" + index );
	self maps\mp\bots\_bw_classlink::receive( "b_none" );
	self maps\mp\bots\_bw_classlink::receive( "apply" );
	self auditKit( index, "order", old );
	self frame( index, next, 9 );
	self auditKit( index, "assault", old );
	self frame( index, "famasauto,none,none,none,none,none,fastreload,coldblooded,bulletaccuracy", 9 );
	self auditKit( index, "specialist", old );
	self frame( index, "none,none,none,none,none,none,none,none,none", 9 );
	self auditKit( index, "clear", old );
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( 5 ) - 1 );
	wait 0.05;
	self frame( index, "famasauto,none,none,none,none,none,none,none,none", 9 );
	self auditKit( index, "under", old );
}

auditKit( index, test, old )
{
	a = self scripts\mp\bw_arsenal::selection( index, 0 );
	b = self scripts\mp\bw_arsenal::selection( index, 1 );
	k = self.pers["bw_set"];
	first = "none";
	second = "none";
	kind = "classic";
	if ( isdefined( a ) )
		first = a.gun;
	if ( isdefined( b ) )
		second = b.gun;
	if ( isdefined( k ) )
		kind = level.bw_defs[k[0]].kind;
	self audit( "editor", test + "|" + first + "|" + second + "|" + kind + "|" +
		( old == self scripts\mp\bw_arsenal::baseSlot( index, 0 ) ) );
}

// Start a transfer for every test client at the same instant. Actual IW4x
// clients send a menu response per field within a single frame.
packetTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 || !self istestclient() )
		return;
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	while ( gettime() < 10500 )
		wait 0.05;
	self audit( "packet_start", index );
	self packet( index, "p_famasauto,a_none,b_none,s_none,c_none,d_none,x_uav,y_predator,z_ac130,apply", "complete" );
	self packet( index, "p_m4,p_scar30,a_none,b_none,s_none,c_none,d_none,x_none,y_none,z_none,apply", "duplicate" );
	self packet( index, "p_m4,a_none,b_none,apply", "incomplete" );
	self packet( index, "p_m4,a_none,b_none,s_none,c_none,d_none,x_none,y_none,z_none,apply", "misdirected" );
	self packet( index, "empty", "empty" );
	self packet( index, "p_scar30,a_none,b_none,s_none,c_none,d_none,x_radar,y_counter,z_emp,apply", "next" );
}

packet( index, payload, event )
{
	self thread maps\mp\bots\_bw_classlink::fetch( index );
	for ( j = 0; j < 80 && !isdefined( self.bw_fetching ); j++ )
		wait 0.05;
	wait 0.1;
	address = index;
	if ( event == "misdirected" )
		address = ( index + 1 ) % 5;
	self notify( "menuresponse", "bw_packet", "slot_" + address );
	if ( event == "complete" || event == "next" )
		self notify( "menuresponse", "bw_packet", "package" );
	foreach ( response in strtok( payload, "," ) )
		self notify( "menuresponse", "bw_packet", response );
	wait 0.25;
	choice = self scripts\mp\bw_arsenal::selection( index, 0 );
	weapon = "none";
	if ( isdefined( choice ) )
		weapon = choice.gun;
	picks = self.pers["bw_set"];
	first = "none";
	if ( isdefined( picks ) )
		first = picks[0];
	self audit( "packet", event + "|" + weapon + "|" + first + "|" + isdefined( self.bw_fetching ) );
}

// Assert the exact XP boundary of every selectable strike and specialist
// perk. Reapply the same saved class after a simulated prestige downgrade.
packageTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 || !self istestclient() )
		return;
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( 3 ) );
	wait 0.05;
	foreach ( kind in strtok( "assault,support,specialist", "," ) )
	{
		suggested = self scripts\mp\bw_strikes::suggested( kind );
		self audit( "starter", kind + "|" + isdefined( self scripts\mp\bw_strikes::kit( suggested ) ) );
	}
	i = 0;
	foreach ( d in level.bw_defs )
	{
		i++;
		if ( ( i - 1 ) % getdvarint( "bots_manage_fill" ) != self getentitynumber() )
			continue;
		ids = [];
		ids[0] = d.id;
		foreach ( key in scripts\mp\bw_strikes::starterList( d.kind ) )
		{
			if ( key != d.id && ( !d.cost || d.cost != level.bw_defs[key].cost ) && ids.size < 3 )
				ids[ids.size] = key;
		}
		x = scripts\mp\bw_strikes::packageLevel( d.id );
		xp = maps\mp\gametypes\_rank::getrankinfominxp( x - 1 );
		data = "none,none,none,none,none,none," + ids[0] + "," + ids[1] + "," + ids[2];
		self.pers["bw_set"] = undefined;
		self setplayerdata( "experience", xp - 1 );
		wait 0.05;
		self frame( index, data, 9 );
		early = isdefined( self.pers["bw_set"] ) || isdefined( self scripts\mp\bw_strikes::kit( ids ) );
		self setplayerdata( "experience", xp );
		wait 0.05;
		self frame( index, data, 9 );
		self scripts\mp\bw_strikes::beginKit();
		valid = isdefined( self.bw_live ) && self.bw_live.kind == d.kind && self.bw_live.ids[0] == d.id;
		self setplayerdata( "experience", xp - 1 );
		wait 0.05;
		self scripts\mp\bw_strikes::beginKit();
		self audit( "strike_level", d.id + "|" + x + "|" + early + "|" + valid + "|" + ( isdefined( self.bw_live ) && self.bw_live.key == ids[0] + "/" + ids[1] + "/" + ids[2] ) );
	}
	self audit( "strike_done", i );
}

// Count the actual perks in the engine, including those granted in the
// same frame. A notification listener alone can miss simultaneous grants.
passives( loadout )
{
	result = "";
	foreach ( d in level.bw_defs )
	{
		if ( d.kind != "specialist" )
			continue;
		name = "specialty_" + d.id;
		if ( !isdefined( loadout ) )
			result += "" + int( self maps\mp\bots\_bw_specialist::has( d.id ) );
		else
			result += "" + int( name == loadout[1] || name == loadout[2] || name == loadout[3] );
	}
	return result;
}

specialistTrial()
{
	self waittill( "spawned_player" );
	wait 0.6;
	while ( level.inGracePeriod )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 || !isalive( self ) )
		return;
	if ( self getentitynumber() % 2 )
		self maps\mp\perks\_perks::givePerk( "specialty_hardline" );
	picks = scripts\mp\bw_strikes::starterList( "specialist" );
	self.pers["bw_set"] = picks;
	self scripts\mp\bw_strikes::beginKit();
	if ( !isdefined( self.bw_live ) || self.bw_live.kind != "specialist" )
		return;
	state = self.pers["bw_counter"];
	before = self passives();
	deaths = self.pers["deaths"];
	self audit( "perk_start", before + "|" + state.bonus + "|" + index );
	for ( i = 1; i <= 8; i++ )
	{
		self scripts\mp\bw_strikes::score( "direct" );
		wait 0.1;
		self audit( "perk_step", i + "|" + self passives() + "|" + state.perks.size + "|" + state.points );
	}
	self suicide();
	self waittill( "spawned_player" );
	wait 0.6;
	next = self scripts\mp\bw_arsenal::activeClass();
	if ( !isdefined( self.bw_live ) || self.bw_live.kind != "specialist" || next < 0 )
		return;
	// Bots may choose another class or rebuild the same slot on death.
	// Compare against the fresh loadout, never the first spawn's class.
	loadout = [];
	for ( i = 1; i <= 3; i++ )
		loadout[i] = maps\mp\perks\_perks::validatePerk( i, self maps\mp\gametypes\_class::cac_getPerk( next, i ) );
	newState = self.pers["bw_counter"];
	self audit( "perk_return", self passives() + "|" + newState.perks.size + "|" + newState.points + "|" +
		newState.direct + "|" + ( self.pers["deaths"] - deaths ) + "|" + next + "|" + self passives( loadout ) );
}

// Sample the live callbacks after map initialization, including the M.O.A.B.
// Some maps support crate physics without an authored collision template.
mapSupport()
{
	level endon( "game_ended" );
	if ( getdvar( "bw_exercise" ) == "scan" )
		level thread surveyAirspace();
	wait 2.5;
	for ( pass = 0; pass < 2; pass++ )
	{
		count = 0;
		missing = "";
		foreach ( def in level.bw_defs )
		{
			count++;
			if ( !scripts\mp\bw_strikes::available( def.id ) )
				missing += "," + def.id;
		}
		scripts\mp\bw_observer::emit( "services", pass + "|" + count + "|" + int( isdefined( level.airDropCrateCollision ) ) +
			"|" + int( isdefined( level.heli_start_nodes ) && level.heli_start_nodes.size > 0 ) +
			"|" + int( isdefined( level.heli_loop_nodes ) && level.heli_loop_nodes.size > 0 ) +
			"|" + int( isdefined( level.heli_crash_nodes ) && level.heli_crash_nodes.size > 0 ) +
			"|" + int( isdefined( level.heli_leave_nodes ) && level.heli_leave_nodes.size > 0 ) + "|" + missing );
		wait 4;
	}
	if ( getdvar( "bw_exercise" ) == "scan" )
		return;
	for ( ;; )
	{
		foreach ( item in getentarray( "care_package", "targetname" ) )
		{
			if ( !isdefined( item.dropType ) || isdefined( item.bw_flight_test ) )
				continue;
			item.bw_flight_test = true;
			item thread followCrate();
		}
		if ( isdefined( level.chopper ) && !isdefined( level.chopper.bw_flight_test ) )
		{
			level.chopper.bw_flight_test = true;
			level.chopper thread followFlight();
		}
		wait 0.1;
	}
}

followFlight()
{
	self endon( "death" );
	level endon( "game_ended" );
	kind = "heli";
	if ( self.heliType == "minigun" )
		kind = "osprey";
	else if ( self.heliType == "flares" )
		kind = "pave";
	while ( isdefined( self ) )
	{
		sight = 0;
		foreach ( other in level.players )
		{
			if ( other.team != self.team && isalive( other ) && distance( self.origin, other.origin ) < 3500 &&
				bullettracepassed( self.origin, other geteye(), false, self ) )
				sight++;
		}
		crew = isdefined( self.gunner ) && isdefined( self.owner ) && self.gunner == self.owner;
		turrets = isdefined( self.mgTurretLeft ) && isdefined( self.mgTurretRight );
		scripts\mp\bw_observer::emit( "flight", kind + "|" + int( self.origin[0] ) + "|" + int( self.origin[1] ) +
			"|" + int( self.origin[2] ) + "|" + sight + "|" + int( crew ) + "|" + int( turrets ) );
		wait 1;
	}
}

followCrate()
{
	self endon( "death" );
	level endon( "game_ended" );
	expected = self.crateType;
	info = self.dropType + "|" + expected + "|" + self getentitynumber();
	scripts\mp\bw_observer::emit( "crate_flight", info );
	while ( !isdefined( self.mode ) )
		wait 0.1;
	scripts\mp\bw_observer::emit( "crate_landed", info );
	// Evaluate each actual resting point. A crate can successfully land
	// on a roof without any path from a player to its contents.
	if ( self.dropType == "airdrop_mega" )
	{
		reachable = maps\mp\bots\_bw_field::onRoute( self.origin, self );
		scripts\mp\bw_observer::emit( "crate_strip", info + "|" + int( reachable ) );
		return;
	}
	if ( isdefined( self.owner ) && isalive( self.owner ) )
		self.owner thread claimDelivery( self );
	self waittill( "captured", player );
	player thread checkDelivery( info, expected );
}

claimDelivery( item )
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	// Never move an actor underneath the map to count a pickup.
	// Standing room beside the item must face a connected route.
	if ( !maps\mp\bots\_bw_field::onRoute( item.origin, item ) )
	{
		self audit( "crate_unreachable", item getentitynumber() );
		return;
	}
	self audit( "crate_route", item getentitynumber() + "|" + isdefined( item.bw_delivery_site ) +
		"|" + isdefined( item.bw_street_recovery ) );
	if ( item.crateType == "ammo" )
	{
		// Deplete a real equipped weapon so that the native refill is observable.
		self.bw_empty_gun = undefined;
		foreach ( gun in self getweaponslistprimaries() )
		{
			if ( self getweaponammostock( gun ) < 1 )
				continue;
			self setweaponammostock( gun, 0 );
			if ( self getweaponammostock( gun ) != 0 )
				continue;
			self.bw_empty_gun = gun;
			self audit( "crate_empty", item getentitynumber() );
			break;
		}
	}
	if ( getdvarint( "bw_walk_crates" ) )
	{
		self walkDelivery( item );
		return;
	}
	// A fixed offset can place the frozen operator in a wall on a narrow
	// street. Find actual standing room and let the actor land before Use.
	standing = false;
	for ( i = 0; i < 12; i++ )
	{
		if ( !isdefined( item ) )
			return;
		center = item.origin + (0,0,35);
		test = center + anglestoforward( (0,i * 30,0) ) * 43;
		pos = maps\mp\bots\_bw_field::floorPoint( test, self );
		if ( !isdefined( pos ) || abs( pos[2] - item.origin[2] ) > 30 ||
			!bullettracepassed( test, center, false, item ) ||
			!bullettracepassed( pos, pos + (0,0,65), true, self ) )
			continue;
		self setorigin( pos + (0,0,3) );
		wait 0.35;
		if ( self isonground() )
		{
			standing = true;
			break;
		}
	}
	if ( !isdefined( item ) )
		return;
	if ( isdefined( self.bw_marker_target ) )
		self audit( "marker_result", int( distance( item.origin, self.bw_marker_target ) ) + "|" + standing );
	if ( !standing )
		return;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( item.origin - self geteye() ) );
	wait 0.25;
	self maps\mp\bots\_bot_utility::BotPressUse( 4 );
}

// Start from the thrower's actual position. Sample physical motion and
// Use separately from the native reward listener. No positioning shortcut.
sampleApproach( box, walk )
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	old = self.origin;
	while ( walk.active && isdefined( box ) )
	{
		step = distance( self.origin, old );
		old = self.origin;
		if ( step > walk.peak )
			walk.peak = step;
		if ( step > 0.1 )
			walk.steps++;
		if ( self usebuttonpressed() )
		{
			walk.use++;
			gap = distance( self.origin, box.origin );
			if ( gap < walk.closest )
				walk.closest = gap;
		}
		wait 0.05;
	}
}

walkDelivery( box )
{
	id = box getentitynumber();
	start = int( distance( self.origin, box.origin ) );
	self maps\mp\bots\_bot_utility::BotFreezeControls( false );
	walk = spawnstruct();
	walk.active = true;
	walk.closest = 9999;
	walk.peak = 0;
	walk.use = 0;
	walk.steps = 0;
	self thread sampleApproach( box, walk );
	choice = self maps\mp\bots\_bot_script::bot_find_best_crate();
	owned = isdefined( choice ) && choice == box;
	reached = owned && self maps\mp\bots\_bot_script::bot_approach_crate( box );
	if ( reached )
		self maps\mp\bots\_bot_script::bot_capture_crate( box );
	walk.active = false;
	self audit( "crate_walk", id + "|" + start + "|" + int( walk.closest ) + "|" + walk.steps +
		"|" + int( walk.peak ) + "|" + walk.use + "|" + owned + "|" + reached );
}

checkDelivery( info, expected )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	wait 0.25;
	got = "none";
	if ( expected == "ammo" && isdefined( self.bw_empty_gun ) && self getweaponammostock( self.bw_empty_gun ) > 0 )
		got = "ammo";
	else if ( isdefined( self.pers["killstreaks"][0] ) )
		got = self.pers["killstreaks"][0].streakName;
	self audit( "crate_claimed", info + "|" + got );
}

// Compare the old vertical trace and camera with the live placement code
// on a bounded sample of connected walkable points. No item is awarded.
surveyAirspace()
{
	level endon( "game_ended" );
	wait 4;
	if ( !isdefined( level.mapCenter ) || !isdefined( level.waypoints ) )
		return;
	oldEye = level.mapCenter + (0,0,1704);
	eye = maps\mp\bots\_bw_air::reaperOrigin( level.mapCenter ) - (0,0,96);
	limit = 0;
	if ( isdefined( level.bw_ceiling ) )
		limit = level.bw_ceiling;
	step = int( level.waypoints.size / 112 ) + 1;
	count = 0;
	for ( i = 0; i < level.waypoints.size; i += step )
	{
		wp = level.waypoints[i];
		if ( wp.children.size < 2 )
			continue;
		at = maps\mp\bots\_bw_field::floorPoint( wp.origin + (0,0,45), undefined );
		if ( !isdefined( at ) )
			continue;

		start = at + (0,0,32);
		tr = bullettrace( start, start + (0,0,4096), false, undefined );
		direct = tr["fraction"] > 0.99 || tr["surfacetype"] == "sky";
		open = maps\mp\bots\_bw_field::sky( at );
		visible = bullettracepassed( eye, start, false, undefined );
		oldVisible = bullettracepassed( oldEye, start, false, undefined );
		approach = maps\mp\bots\_bw_field::clearApproach( start, undefined );
		cover = maps\mp\bots\_bot_script::bot_get_air_cover_protection( wp, undefined );
		scripts\mp\bw_observer::emit( "airspace", i + "|" + int( start[2] ) + "|" + int( tr["position"][2] ) +
			"|" + int( direct ) + "|" + int( open ) + "|" + int( oldVisible ) + "|" + int( visible ) + "|" + tr["surfacetype"] +
			"|" + int( approach ) + "|" + cover );
		count++;
		if ( !( count % 8 ) )
			wait 0.05;
	}
	scripts\mp\bw_observer::emit( "airspace_done", count + "|" + limit );
}

// Reopen a symbolic preset on a private bot after changes in the normal
// Create-a-Class menu. The disk format and the live dispatcher are distinct.
recallTrial()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	if ( !self istestclient() || !getdvarint( "sv_lanonly" ) )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	weapon = self scripts\mp\bw_arsenal::baseSlot( index, 0 );
	side = self scripts\mp\bw_arsenal::baseSlot( index, 1 );
	stamp = "," + weapon + "," + side;
	preset = "bw1,scar30,reflex,silencer,deserteaglegold,none,none,radar,counter,emp";
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_bling" );
	self setplayerdata( "challengeProgress", "ch_marksman_scar", 75 );
	self setplayerdata( "challengeState", "ch_marksman_scar", 4 );
	wait 0.1;
	// Once migrated, class reads must leave the account choice untouched.
	if ( !self maps\mp\bots\_bw_package::select( strtok( "radar,counter,emp", "," ) ) )
		return;
	self recallPhase( index, stamp, "bling", preset + stamp );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_onemanarmy" );
	wait 0.1;
	self recallPhase( index, stamp, "switch" );
	self recallPhase( index, stamp, "reserved", preset + stamp );
	// Live frames cannot silently downgrade an invalid selection.
	self frame( index, "m4,none,none,usp,none,none,uav,predator,ac130", 9 );
	self recallPhase( index, stamp, "blocked" );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_marathon" );
	wait 0.1;
	self recallPhase( index, stamp, "ordinary", preset + stamp );
	self frame( index, "scar30,reflex,silencer,none,none,none,uav,predator,ac130", 9 );
	self recallPhase( index, stamp, "pair" );
	self recallPhase( index, stamp, "replaced", preset + ",changed," + side );
	self recallPhase( index, stamp, "invalid", "bw1,unknown,none,none,none,none,none,none,none,none" + stamp );
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( 42 ) );
	wait 0.1;
	self recallPhase( index, stamp, "demoted", preset + stamp );
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( 5 ) );
	wait 0.1;
	self recallPhase( index, stamp, "starter", "bw1,scar30,none,none,deserteaglegold,none,none,radar,counter,sam" + stamp );
	self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( level.maxrank ) );
	self setplayerdata( "customClasses", index, "perks", 1, "specialty_bling" );
	wait 0.1;
	// Both attachments must be individually owned. A retired pair loads
	// with its first mount, but an invalid new request must fail atomically.
	if ( tablelookup( "mp/bw_bling.csv", 0, "mode", 1 ) == "standard" )
	{
		self setplayerdata( "challengeProgress", "ch_marksman_scar", 1000 );
		self setplayerdata( "challengeState", "ch_marksman_scar", 7 );
		wait 0.1;
		if ( !self isitemunlocked( "scar fmj" ) || !self isitemunlocked( "scar reflex" ) )
			return;
		legacy = "bw1,scar30,reflex,fmj,deserteaglegold,none,none,radar,counter,emp";
		self recallPhase( index, stamp, "retired", legacy + stamp );
		self recallPhase( index, stamp, "reverse", "bw1,scar30,silencer,reflex,deserteaglegold,none,none,radar,counter,emp" + stamp );
		self frame( index, "scar30,reflex,fmj,none,none,none,none,none,none", 9 );
		self recallPhase( index, stamp, "denied" );
	}
	self recallPhase( index, stamp, "again", preset + stamp );
}

recallPhase( index, stamp, stage, data )
{
	ok = true;
	if ( isdefined( data ) )
		ok = self maps\mp\bots\_bw_classlink::restoreOne( index, data );
	raw = self maps\mp\bots\_bw_classlink::record( index );
	tag = "";
	for ( i = 0; i < 6; i++ )
		tag += "|" + raw[i];
	ids = self.pers["bw_set"];
	if ( !isdefined( ids ) || ids.size != 3 || ids[0] != "radar" || ids[1] != "counter" || ids[2] != "emp" )
		return;
	usable = isdefined( self scripts\mp\bw_strikes::kit( ids ) );
	for ( i = 0; i < 3; i++ )
	{
		if ( raw[i + 6] != "none" )
			return;
		if ( usable )
			tag += "|" + ids[i];
		else
			tag += "|none";
	}
	same = stamp == ( "," + self scripts\mp\bw_arsenal::baseSlot( index, 0 ) + "," + self scripts\mp\bw_arsenal::baseSlot( index, 1 ) );
	self audit( "recall", stage + "|" + ok + "|" + same + tag );
}

// Guard the bot package lottery against dead ends at low ranks.
rewardDraws()
{
	self waittill( "spawned_player" );
	self endon( "death" );
	if ( !self istestclient() || !getdvarint( "sv_lanonly" ) )
		return;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	while ( gettime() < 8500 )
		wait 0.1;
	foreach ( n in strtok( "3,4,8,14,30,70,94,95,100", "," ) )
	{
		rank = int( n );
		self setplayerdata( "experience", maps\mp\gametypes\_rank::getrankinfominxp( rank - 1 ) );
		wait 0.1;
		foreach ( kind in strtok( "assault,support,specialist", "," ) )
		{
			for ( turn = 0; turn < 8; turn++ )
			{
				ids = self scripts\mp\bw_strikes::pickRewards( kind );
				kit = self scripts\mp\bw_strikes::kit( ids );
				picks = "none|none|none";
				if ( isdefined( kit ) && kit.kind == kind )
					picks = ids[0] + "|" + ids[1] + "|" + ids[2];
				self audit( "draw", rank + "|" + kind + "|" + turn + "|" + picks );
				wait 0.1;
			}
		}
	}
}

// Check the pre-score bot callback independently against the raw vehicle
// and its native owner. The package and replay are production code.
pilotEvent( source, actor, weapon )
{
	if ( !getdvarint( "sv_lanonly" ) || getdvarint( "bw_arsenal_test" ) != 23 ||
		!isdefined( weapon ) || ( weapon != "cobra_20mm_mp" && weapon != "pavelow_minigun_mp" ) )
		return;
	if ( !isdefined( actor ) || !isdefined( actor.owner ) || !isplayer( actor.owner ) )
	{
		self audit( "pilot_unknown", weapon );
		return;
	}
	owner = actor.owner;
	shot = level.bw_last_shot;
	matched = isdefined( shot ) && shot.at == gettime() && shot.attacker == owner &&
		shot.victim == self && shot.weapon == weapon;
	view = maps\mp\gametypes\_damage::getKillcamEntity( owner, source, weapon );
	camera = -1;
	if ( isdefined( view ) && !isplayer( view ) )
		camera = view getentitynumber();
	seen = matched && shot.index == camera;
	life = -1;
	if ( isdefined( actor.lifeId ) )
		life = actor.lifeId;
	direct = -1;
	if ( isdefined( owner.pers["bw_counter"] ) )
		direct = owner.pers["bw_counter"].direct;
	self audit( "pilot", owner getentitynumber() + "|" + actor.code_classname + "|" + weapon +
		"|" + life + "|" + owner.pers["deaths"] + "|" + direct + "|" + int( matched ) + "|" + int( seen ) + "|" + camera );
}

// Pure progression exercise. No account files, player stat changes or grants.
pointsTrial()
{
	if ( self getentitynumber() != 0 )
		return;
	self waittill( "spawned_player" );
	keys = maps\mp\bots\_bw_unlocks::catalogue();
	order = [];
	for ( n = 1; n <= 100; n++ )
	{
		allowance = maps\mp\bots\_bw_unlocks::earned( n );
		cart = [];
		if ( order.size < keys.size )
			cart[0] = keys[order.size];
		else
			cart[0] = "unknown";
		next = maps\mp\bots\_bw_unlocks::extend( order, allowance, cart );
		if ( isdefined( next ) )
			order = next;
		repeat = maps\mp\bots\_bw_unlocks::extend( order, allowance, cart );
		stable = !isdefined( repeat ) || repeat.size == order.size;
		self audit( "point_level", n + "|" + allowance + "|" + order.size + "|" + stable );
		if ( n % 5 == 0 )
			wait 0.05;
	}
	for ( prestige = 0; prestige <= 10; prestige++ )
	{
		data = maps\mp\bots\_bw_unlocks::encode( order, prestige );
		decoded = maps\mp\bots\_bw_unlocks::decode( data, prestige );
		valid = isdefined( decoded ) && decoded.size == keys.size && maps\mp\bots\_bw_unlocks::encode( decoded, prestige ) == data;
		other = maps\mp\bots\_bw_unlocks::decode( data, ( prestige + 1 ) % 11 );
		self audit( "point_tier", prestige + "|" + valid + "|" + isdefined( other ) );
		wait 0.05;
	}
	bad = 0;
	foreach ( value in strtok( "other,0;points1,1;points1,0,;points1,0,ims,ims;points1,0,unknown;points1,0,uav;points1,0,,ims", ";" ) )
	{
		if ( isdefined( maps\mp\bots\_bw_unlocks::decode( value, 0 ) ) )
			bad++;
	}
	if ( isdefined( maps\mp\bots\_bw_unlocks::extend( [], 1, strtok( "ims,osprey", "," ) ) ) )
		bad++;
	if ( isdefined( maps\mp\bots\_bw_unlocks::extend( [], keys.size, strtok( "ims,uav", "," ) ) ) )
		bad++;
	if ( !maps\mp\bots\_bw_unlocks::owns( order, keys.size, "moab" ) || maps\mp\bots\_bw_unlocks::owns( order, keys.size - 1, "moab" ) )
		bad++;
	book = spawnstruct();
	book.native = [];
	book.native["harrier"] = true;
	book.native["nuke"] = true;
	filtered = maps\mp\bots\_bw_unlocks::inherit( book.native, order );
	if ( filtered.size != keys.size - 2 || maps\mp\bots\_bw_unlocks::allowance( book, 100 ) != filtered.size ||
		maps\mp\bots\_bw_unlocks::allowance( book, 1 ) || maps\mp\bots\_bw_unlocks::owns( filtered, filtered.size, "nuke" ) )
		bad++;
	self audit( "point_checks", bad + "|" + order.size );
}

// Verify the real damage callback, timed radar sample and the aimed identification
// filter. No actor is moved or given an input by a production script.
longSightLine( other )
{
	queries = 0;
	for ( a = 0; a < level.waypoints.size; a++ )
	{
		start = level.waypoints[a];
		if ( a % 20 == 0 )
			wait 0.05;
		if ( start.type == "climb" )
			continue;
		for ( b = a + 1; b < level.waypoints.size; b++ )
		{
			finish = level.waypoints[b];
			if ( finish.type == "climb" ||
				distancesquared( start.origin, finish.origin ) < 1760 * 1760 ||
				distancesquared( start.origin, finish.origin ) > 3900 * 3900 )
				continue;
			queries++;
			if ( queries % 200 == 0 )
				wait 0.05;
			if ( !bullettracepassed( start.origin + (0,0,60), finish.origin + (0,0,60), false, undefined ) ||
				!bullettracepassed( start.origin + (0,0,44), finish.origin + (0,0,44), false, undefined ) )
				continue;
			self audit( "specialty_trace", a + "|" + b + "|" + queries );
			self setorigin( start.origin + (0,0,3) );
			other setorigin( finish.origin + (0,0,3) );
			wait 0.2;
			if ( self maps\mp\bots\_bw_specialist::canRead( other, self geteye(), vectornormalize( other geteye() - self geteye() ) ) )
				return true;
		}
	}
	return false;
}

specialtyTrial()
{
	self waittill( "spawned_player" );
	wait 0.65;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	if ( self getentitynumber() != 0 )
		return;
	while ( level.inGracePeriod )
		wait 0.1;
	wait 3.8;
	other = undefined;
	foreach ( player in level.players )
	{
		if ( maps\mp\bots\_bw_field::hostile( self, player ) && !player maps\mp\_utility::_hasperk( "specialty_coldblooded" ) )
		{
			other = player;
			break;
		}
	}
	if ( !isdefined( other ) || !self longSightLine( other ) )
		return;
	index = self scripts\mp\bw_arsenal::activeClass();
	if ( index < 0 )
		return;
	self.pers["bw_set"] = strtok( "paint,marksman,marathon", "," );
	self scripts\mp\bw_strikes::beginKit();
	if ( !isdefined( self.bw_live ) || self.bw_live.kind != "specialist" )
		return;
	self maps\mp\bots\_bw_intel::clear();
	self scripts\mp\bw_strikes::score( "direct" );
	self scripts\mp\bw_strikes::score( "direct" );
	self audit( "specialty_gate", self maps\mp\bots\_bw_specialist::has( "paint" ) + "|" +
		self maps\mp\bots\_bw_specialist::has( "marksman" ) );
	slot = other getentitynumber();
	other thread [[ level.callbackplayerdamage ]]( self, self, 6, 0, "MOD_RIFLE_BULLET",
		"m4_mp", other.origin + (0,0,30), (1,0,0), "none", 0 );
	wait 0.25;
	ordinary = isdefined( self.bw_tracks ) && isdefined( self.bw_tracks[slot] );
	point = other.origin;
	other thread [[ level.callbackplayerdamage ]]( self, self, 8, 0, "MOD_GRENADE_SPLASH",
		"frag_grenade_mp", other.origin + (0,0,30), (1,0,0), "none", 0 );
	wait 0.25;
	if ( !isdefined( self.bw_tracks ) || !isdefined( self.bw_tracks[slot] ) )
		return;
	track = self.bw_tracks[slot];
	friends = 0;
	leaked = 0;
	foreach ( viewer in level.players )
	{
		if ( viewer == self || !isdefined( viewer.bw_tracks ) || !isdefined( viewer.bw_tracks[slot] ) ||
			viewer.bw_tracks[slot].sample != track.sample )
			continue;
		if ( viewer.team == self.team )
			friends++;
		else
			leaked++;
	}
	self audit( "specialty_team", ( friends > 0 ) + "|" + leaked );
	self audit( "specialty_paint", ordinary + "|" + ( track.until - track.sample ) + "|" +
		( distance( point, track.pos ) < 4 ) + "|" + track.heading );
	self scripts\mp\bw_strikes::score( "direct" );
	self scripts\mp\bw_strikes::score( "direct" );
	self giveweapon( "m4_mp" );
	self switchtoweapon( "m4_mp" );
	wait 1.0;
	self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( other geteye() - self geteye() ) );
	wait 0.1;
	noAim = self maps\mp\bots\_bw_specialist::readable( other );
	self thread maps\mp\bots\_bot_utility::BotPressADS( 3.5 );
	self thread maps\mp\bots\_bw_specialist::identify();
	for ( i = 0; i < 16; i++ )
	{
		self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( vectortoangles( other geteye() - self geteye() ) );
		wait 0.05;
	}
	visible = self maps\mp\bots\_bw_specialist::readable( other );
	label = isdefined( self.bw_nameplate ) && self.bw_identified == other;
	contact = spawnstruct();
	contact.entity = other;
	contact.last_seen_velocity = (64,0,0);
	contact.last_seen_firing = false;
	contact.dist = distancesquared( self geteye(), other geteye() );
	clear = self maps\mp\bots\_bot_internal::getTargetReadabilityFactor( contact );
	// In the same frame, add and remove one opaque smoke volume on the ray.
	smoke = spawnstruct();
	smoke.state = "smoking";
	smoke.origin = ( self geteye() + other geteye() ) * 0.5;
	n = level.bots_smokelist.count;
	old = level.bots_smokelist.data[n];
	level.bots_smokelist.data[n] = smoke;
	level.bots_smokelist.count++;
	obscured = self maps\mp\bots\_bw_specialist::readable( other );
	blocked = self maps\mp\bots\_bot_internal::getTargetReadabilityFactor( contact );
	level.bots_smokelist.count--;
	level.bots_smokelist.data[n] = old;
	self audit( "specialty_read", ( clear < 1 ) + "|" + ( blocked > 1 ) );
	other maps\mp\perks\_perks::givePerk( "specialty_coldblooded" );
	wait 0.25;
	self audit( "specialty_marksman", noAim + "|" + visible + "|" + label + "|" + obscured + "|" +
		self maps\mp\bots\_bw_specialist::readable( other ) + "|" + isdefined( self.bw_nameplate ) );
	wait 1.5;
	self audit( "specialty_expiry", ( track.until <= gettime() ) + "|" +
		self maps\mp\bots\_bw_specialist::has( "marksman" ) );
	self suicide();
	wait 0.2;
	self audit( "specialty_clean", self maps\mp\bots\_bw_specialist::has( "paint" ) + "|" +
		self maps\mp\bots\_bw_specialist::has( "marksman" ) + "|" + isdefined( self.bw_nameplate ) );
}
