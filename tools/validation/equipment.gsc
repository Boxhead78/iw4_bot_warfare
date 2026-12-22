// Opt-in LAN exercise. Never included in a play package.
init()
{
	if ( !getdvarint( "sv_lanonly" ) || !getdvarint( "bw_arsenal_test" ) )
		return;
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
