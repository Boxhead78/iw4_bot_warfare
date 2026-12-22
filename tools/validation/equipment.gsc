// Opt-in LAN exercise. Never included in a play package.
init()
{
	if ( !getdvarint( "sv_lanonly" ) || !getdvarint( "bw_arsenal_test" ) )
		return;
	level thread devices();
	for ( ;; )
	{
		level waittill( "connected", player );
		if ( player istestclient() )
			player thread exercise();
	}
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
	if ( getdvarint( "bw_arsenal_test" ) == 4 || getdvarint( "bw_arsenal_test" ) == 5 )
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
	old = self getplayerdata( "customClasses", index, "weaponSetups", 0, "weapon" );
	oldAtt = self getplayerdata( "customClasses", index, "weaponSetups", 0, "attachment", 0 );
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
	foreach ( gun in list )
		self audit( "library", self.bw_panel.title + "|" + gun + "|" + scripts\mp\bw_arsenal::weaponSlot( gun ) + "|" + self scripts\mp\bw_arsenal::canEquip( gun ) );
	self notify( "menuresponse", "bw_arsenal", "bw_pick0" );
	wait 0.1;
	if ( !isdefined( self.bw_panel ) || self.bw_panel.page != "attachment" )
		return;
	self notify( "menuresponse", "bw_arsenal", "bw_pick0" );
	wait 0.1;
	read = self maps\mp\gametypes\_class::cac_getWeapon( index, 0 );
	first = self maps\mp\gametypes\_class::cac_getWeaponAttachment( index, 0 );
	second = self maps\mp\gametypes\_class::cac_getWeaponAttachmentTwo( index, 0 );
	self audit( "selected", list[0] + "|" + read + "|" + first + "|" + second );
	self scripts\mp\bw_arsenal::closeArsenal();
	same = ( old == self getplayerdata( "customClasses", index, "weaponSetups", 0, "weapon" ) &&
		oldAtt == self getplayerdata( "customClasses", index, "weaponSetups", 0, "attachment", 0 ) );
	self.pers["bw_arm_" + index] = undefined;
	self audit( "restored", same + "|" + old + "|" + self maps\mp\gametypes\_class::cac_getWeapon( index, 0 ) );
}

devices()
{
	for ( ;; )
	{
		level waittill( "bw_device", device );
		device.owner.bw_sample = device;
		device.owner audit( "device", device.bw_type + "|" + device getentitynumber() );
		device thread removed( device.owner getentitynumber(), device.bw_type );
		if ( device.bw_type == "sam" )
			device thread intercept();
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

removed( index, id )
{
	self waittill( "bw_removed" );
	scripts\mp\bw_observer::emit( "removed", index + "|" + id );
}

fieldTrial()
{
	self waittill( "spawned_player" );
	wait 0.6;
	self maps\mp\bots\_bot_utility::BotFreezeControls( true );
	choices = strtok( getdvar( "bw_exercise" ), "," );
	idx = self getentitynumber();
	if ( idx >= choices.size || !isdefined( level.bw_defs[choices[idx]] ) )
		return;
	id = choices[idx];
	self scripts\mp\bw_strikes::reward( id, level.bw_defs[id].cost );
	while ( gettime() < 8500 )
		wait 0.1;
	self audit( "calling", id );
	if ( id == "osprey" )
	{
		used = self maps\mp\killstreaks\_killstreaks::killstreakUsePressed();
		self audit( "gunner", id + "|" + used );
		return;
	}
	for ( i = 0; i < 12; i++ )
	{
		if ( self scripts\mp\bw_strikes::deploy() )
			break;
		self maps\mp\bots\_bot_utility::BotBuiltinBotAngles( (0,i * 30,0) );
		wait 0.2;
	}
	self audit( "called", id + "|" + i + "|" + self.pers["bw_ready"].size );
	if ( i == 12 )
		return;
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

remoteAudit( s )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	maxBody = 0;
	maxTravel = 0;
	start = s.unit.origin;
	while ( !isdefined( s.closed ) )
	{
		body = distance( self.origin, s.body );
		if ( body > maxBody )
			maxBody = body;
		travel = distance( s.unit.origin, start );
		if ( travel > maxTravel )
			maxTravel = travel;
		wait 0.1;
	}
	self audit( "remote_path", s.id + "|" + int( maxBody ) + "|" + int( maxTravel ) );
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
			if ( s.id != "reaper" && dst > 1000000 )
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
		self notify( "bw_trigger" );
		wait 1.3;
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
	if ( !isdefined( self.pers["bw_set_" + index] ) )
		return;
	self scripts\mp\bw_strikes::beginKit();
	if ( !isdefined( self.bw_live ) )
		return;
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
	if ( id != 2 )
		return;
	for ( i = 8; i < 25; i++ )
		self scripts\mp\bw_strikes::score( "direct" );
	self audit( "moab_ready", self.pers["bw_counter"].direct + "|" + self.pers["bw_ready"].size );
	self scripts\mp\bw_strikes::updatePrompt();
	wait 0.1;
	self scripts\mp\bw_strikes::hidePrompt();
	while ( level.inGracePeriod )
		wait 0.1;
	self audit( "moab_press", self scripts\mp\bw_strikes::deploy() + "|" + self.pers["bw_ready"].size );
	level waittill( "bw_moab_ended" );
	wait 0.15;
	if ( level.teambased )
		self audit( "moab_done", level.gameEnded + "|" + level.teamEMPed[level.otherTeam[self.team]] );
	else
		self audit( "moab_done", level.gameEnded + "|" + ( level.empPlayer == self ) );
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
