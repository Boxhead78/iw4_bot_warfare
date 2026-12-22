// A session-local layer over IW4x custom classes. The normal class code still
// issues the weapons, builds variants, applies camo, perks and movement speed.
// Never write player stats, client bindings or customClasses.
init()
{
	if ( getdvar( "bw_arsenal" ) == "" )
		setdvar( "bw_arsenal", 1 );
	if ( !getdvarint( "bw_arsenal" ) )
		return;

	precachemenu( "bw_arsenal" );
	replacefunc( maps\mp\gametypes\_class::cac_getWeapon, ::readWeapon );
	replacefunc( maps\mp\gametypes\_class::cac_getWeaponAttachment, ::readFirst );
	replacefunc( maps\mp\gametypes\_class::cac_getWeaponAttachmentTwo, ::readSecond );
	onplayersay( ::chat );
	level thread connections();
	level thread closeAll();
}

connections()
{
	for ( ;; )
	{
		level waittill( "connected", player );
		if ( player istestclient() )
			continue;
		player thread watchInput();
		player thread watchResponses();
		player thread watchExit( "death" );
		player thread watchExit( "joined_team" );
		player thread watchExit( "joined_spectators" );
		player thread watchExit( "changed_kit" );
		player thread hint();
	}
}

hint()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( isdefined( self.pers["bw_hint"] ) )
		return;
	self waittill( "spawned_player" );
	wait 3;
	if ( isalive( self ) && !level.gameEnded )
	{
		self.pers["bw_hint"] = true;
		self iprintln( "Arsenal    [{+actionslot 1}]    ^2!arsenal    !streaks    !rewards" );
	}
}

chat( message, mode )
{
	if ( !isdefined( message ) )
		return true;
	message = tolower( message );
	if ( message != "!arsenal" && message != "!streaks" && message != "!rewards" )
		return true;
	self thread openArsenal( message == "!streaks", message == "!rewards" );
	return false;
}

watchInput()
{
	self endon( "disconnect" );
	self notifyonplayercommand( "bw_arsenal_key", "+actionslot 1" );
	for ( ;; )
	{
		self waittill( "bw_arsenal_key" );
		self openArsenal( false );
	}
}

closeAll()
{
	level waittill( "game_ended" );
	foreach ( player in level.players )
		player closeArsenal();
}

watchExit( reason )
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( reason );
		self closeArsenal();
	}
}

closeArsenal()
{
	if ( !isdefined( self.bw_panel ) )
		return;
	self.bw_panel = undefined;
	self closemenu( "bw_arsenal" );
}

activeClass()
{
	if ( !isdefined( self.class ) || !issubstr( self.class, "custom" ) || !isdefined( level.classMap[self.class] ) )
		return -1;
	return level.classMap[self.class];
}

canOpen()
{
	return isalive( self ) && self.sessionstate == "playing" && !level.gameEnded &&
		!( isdefined( level.showingFinalKillcam ) && level.showingFinalKillcam ) &&
		!( isdefined( self.menuopen ) && self.menuopen ) && !isdefined( self.selectingLocation ) &&
		!isdefined( self.lastStand ) && !self maps\mp\_utility::isUsingRemote();
}

openArsenal( strikes, rewards )
{
	if ( isdefined( self.bw_panel ) )
	{
		self closeArsenal();
		return;
	}
	if ( !self canOpen() || ( isdefined( self.bw_opened ) && gettime() - self.bw_opened < 500 ) )
		return;
	self.bw_opened = gettime();
	index = self activeClass();
	if ( index < 0 )
	{
		self iprintln( "Choose a custom class to use the arsenal." );
		return;
	}
	panel = spawnstruct();
	panel.index = index;
	panel.page = "home";
	panel.offset = 0;
	self.bw_panel = panel;
	if ( strikes && isdefined( level.bw_strikes ) )
		panel.page = "packages";
	if ( isdefined( rewards ) && rewards && isdefined( level.bw_strikes ) )
		panel.page = "rewards";
	self showPage();
}

watchResponses()
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( "menuresponse", menu, reply );
		if ( menu != "bw_arsenal" || !isdefined( self.bw_panel ) )
			continue;
		if ( !self canOpen() || self activeClass() != self.bw_panel.index )
		{
			self closeArsenal();
			continue;
		}
		if ( isdefined( self.bw_reply ) && gettime() == self.bw_reply )
			continue;
		self.bw_reply = gettime();
		self respond( reply );
	}
}

// Only resolve an index in the last server-built page. A response cannot
// introduce a new item, unlock an attachment or select another class slot.
respond( reply )
{
	panel = self.bw_panel;
	command = "";
	if ( reply == "bw_back" )
		command = "back";
	else
	{
		for ( i = 0; i < panel.options.size; i++ )
		{
			if ( reply == "bw_pick" + i )
				command = panel.options[i].key;
		}
	}
	if ( command == "" )
		return;
	if ( command == "exit" || ( command == "back" && panel.page == "home" ) )
	{
		self closeArsenal();
		return;
	}
	if ( command == "back" )
	{
		if ( panel.page == "bling" )
			panel.page = "attachment";
		else if ( panel.page == "attachment" )
			panel.page = "weapons";
		else if ( panel.page == "strike_options" )
			panel.page = "packages";
		else
			panel.page = "home";
		panel.offset = 0;
	}
	else if ( command == "more" )
		panel.offset += 8;
	else if ( command == "prev" )
		panel.offset -= 8;
	else if ( command == "reset" )
	{
		self.pers["bw_arm_" + panel.index] = undefined;
		self keep( panel.index, "gun0" );
		self keep( panel.index, "gun1" );
		panel.page = "home";
	}
	else if ( panel.page == "home" )
	{
		panel.offset = 0;
		if ( command == "packages" )
			panel.page = command;
		else if ( command == "rewards" )
			panel.page = command;
		else
		{
			panel.title = command;
			panel.page = "weapons";
		}
	}
	else if ( panel.page == "weapons" )
	{
		if ( self canEquip( command ) )
		{
			panel.gun = command;
			panel.offset = 0;
			panel.page = "attachment";
		}
	}
	else if ( panel.page == "attachment" || panel.page == "bling" )
	{
		first = command;
		second = "none";
		if ( panel.page == "bling" )
		{
			first = panel.first;
			second = command;
		}
		else if ( first != "none" && self canBling( panel.index, panel.gun ) && ( self attachmentList( panel.gun, first ) ).size > 1 )
		{
			panel.page = "bling";
			panel.first = first;
			panel.offset = 0;
			self showPage();
			return;
		}
		if ( self chooseWeapon( panel.index, panel.gun, first, second ) )
		{
			panel.page = "home";
			panel.offset = 0;
		}
	}
	else if ( isdefined( level.bw_strikes ) )
		self [[ level.bw_strikes.select ]]( command );
	if ( isdefined( self.bw_panel ) )
		self showPage();
}

option( key, label, title, detail, art )
{
	entry = spawnstruct();
	entry.key = key;
	entry.label = label;
	entry.title = title;
	entry.detail = detail;
	entry.art = "";
	if ( isdefined( art ) )
		entry.art = art;
	self.bw_panel.options[self.bw_panel.options.size] = entry;
}

showPage()
{
	panel = self.bw_panel;
	panel.options = [];
	panel.note = "Applies at next loadout. Selections last until server restart. Your MW2 classes stay intact.";
	panel.heading = "ARSENAL";
	panel.context = "CUSTOM CLASS  " + ( panel.index + 1 );
	panel.current = "Primary    " + gunName( self readWeapon( panel.index, 0 ) );
	panel.next = "Secondary    " + gunName( self readWeapon( panel.index, 1 ) );
	switch ( panel.page )
	{
		case "home":
			foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
			{
				list = weaponList( title );
				self option( title, titleName( title ), "IW4x weapons", list.size + " available weapon platforms", icon( list[0] ) );
			}
			if ( isdefined( level.bw_strikes ) )
			{
				self option( "packages", "Strike packages", "Pointstreaks", "Select rewards for this class" );
				if ( self [[ level.bw_strikes.hasRewards ]]() )
					self option( "rewards", "Ready rewards", "Earned rewards", "Choose which one to use" );
			}
			self option( "reset", "Restore class weapons", "Original class", "Remove both arsenal choices" );
			self option( "exit", "Return to game", "Resume", "Keep current selections" );
			break;
		case "weapons":
			panel.heading = titleName( panel.title );
			list = weaponList( panel.title );
			for ( i = panel.offset; i < list.size && i < panel.offset + 8; i++ )
			{
				gun = list[i];
				section = "Primary weapon";
				if ( weaponSlot( gun ) )
					section = "Secondary weapon";
				label = gunName( gun );
				detail = "IW4x model and handling";
				if ( !self canEquip( gun ) )
				{
					label += "    [locked]";
					detail = "Requires unlock or class change";
				}
				self option( gun, label, section, detail, icon( gun ) );
			}
			self pages( list.size );
			break;
		case "attachment":
		case "bling":
			panel.heading = gunName( panel.gun );
			list = self attachmentList( panel.gun );
			if ( panel.page == "bling" )
			{
				panel.heading += "  /  Bling";
				list = self attachmentList( panel.gun, panel.first );
				panel.note = "Select a second attachment or keep only " + attachmentName( panel.first ) + ".";
			}
			for ( i = panel.offset; i < list.size && i < panel.offset + 8; i++ )
			{
				att = list[i];
				self option( att, attachmentName( att ), panel.heading, "Equip at the next loadout", icon( panel.gun ) );
			}
			self pages( list.size );
			break;
		default:
			self [[ level.bw_strikes.draw ]]();
			break;
	}
	self render();
}

pages( count )
{
	if ( self.bw_panel.offset > 0 )
		self option( "prev", "< Previous", "Previous page", "Browse earlier entries" );
	if ( self.bw_panel.offset + 8 < count )
		self option( "more", "More >", "Next page", "Browse more entries" );
}

render()
{
	panel = self.bw_panel;
	badges = ( panel.page == "strike_options" || panel.page == "rewards" );
	self setclientdvars( "bw_page", panel.heading, "bw_note", panel.note, "bw_context", panel.context,
		"bw_current", panel.current, "bw_next", panel.next, "bw_badge", int( badges ) );
	for ( i = 0; i < 10; i++ )
	{
		if ( i < panel.options.size )
		{
			entry = panel.options[i];
			self setclientdvars( "bw_line" + i, entry.label, "bw_hint" + i, entry.title,
				"bw_info" + i, entry.detail, "bw_art" + i, entry.art );
		}
		else
			self setclientdvars( "bw_line" + i, "", "bw_art" + i, "" );
	}
	self openmenu( "bw_arsenal" );
}

titleName( title )
{
	switch ( title )
	{
		case "mw1": return "Modern Warfare";
		case "bo1": return "Black Ops";
		case "bo2": return "Black Ops II";
		case "mw3": return "Modern Warfare 3";
	}
	return "";
}

// The engine, attachment rules and models come from the mounted game.
// These are shared platforms, never renamed stand-ins for missing guns.
weaponList( title )
{
	switch ( title )
	{
		case "mw1": return strtok( "ak47classic,m16,m4,ak74u,p90,uzi,rpd,m40a3,dragunov,barrett,m21,m1014,beretta,usp,deserteagle,deserteaglegold,rpg", "," );
		case "bo1": return strtok( "ak47classic,m16,fal,mp5k,ak74u,dragunov,wa2000,spas12,aug,famas,rpg", "," );
		case "bo2": return strtok( "peacekeeper,scar,fal,kriss,riotshield,rpg", "," );
		case "mw3": return strtok( "m4,m16,ak47,masada,ump45,p90,sa80,barrett,dragunov,riotshield,spas12,aa12,striker,model1887,usp,coltanaconda,deserteagle,glock,javelin,stinger,rpg", "," );
	}
	return [];
}

gunName( gun )
{
	switch ( gun )
	{
		case "ak47classic": return "AK-47 Classic";
		case "ak47": return "AK-47";
		case "m4": return "M4A1";
		case "m16": return "M16A4";
		case "ak74u": return "AK-74u";
		case "uzi": return "Mini-Uzi";
		case "rpd": return "RPD";
		case "m40a3": return "M40A3";
		case "dragunov": return "Dragunov";
		case "barrett": return "Barrett .50cal";
		case "beretta": return "M9";
		case "usp": return "USP .45";
		case "deserteagle": return "Desert Eagle";
		case "deserteaglegold": return "Gold Desert Eagle";
		case "rpg": return "RPG-7";
		case "spas12": return "SPAS-12";
		case "wa2000": return "WA2000";
		case "peacekeeper": return "Peacekeeper";
		case "scar": return "SCAR-H";
		case "kriss": return "Vector";
		case "riotshield": return "Riot Shield";
		case "ump45": return "UMP45";
		case "aa12": return "AA-12";
		case "striker": return "Striker";
		case "model1887": return "Model 1887";
		case "coltanaconda": return ".44 Magnum";
		case "glock": return "G18";
		case "javelin": return "Javelin";
		case "stinger": return "Stinger";
		case "mp5k": return "MP5K";
		case "p90": return "P90";
		case "m1014": return "M1014";
		case "masada": return "ACR";
		case "sa80": return "L86 LSW";
		case "m21": return "M21 EBR";
		case "aug": return "AUG HBAR";
		case "famas": return "FAMAS (burst)";
		case "fal": return "FAL";
	}
	return gun;
}

attachmentName( att )
{
	switch ( att )
	{
		case "none": return "No attachment";
		case "reflex": return "Red Dot Sight";
		case "xmags": return "Extended Mags";
		case "acog": return "ACOG Scope";
		case "silencer": return "Silencer";
		case "gl": return "Grenade Launcher";
		case "akimbo": return "Akimbo";
		case "grip": return "Foregrip";
		case "fmj": return "FMJ";
		case "thermal": return "Thermal Scope";
		case "heartbeat": return "Heartbeat Sensor";
		case "eotech": return "Holographic Sight";
		case "shotgun": return "Shotgun";
		case "tactical": return "Tactical Knife";
		case "rof": return "Rapid Fire";
	}
	return att;
}

icon( gun )
{
	return tablelookup( "mp/statstable.csv", 4, gun, 6 );
}

weaponSlot( gun )
{
	if ( maps\mp\gametypes\_class::isValidPrimary( gun ) )
		return 0;
	if ( maps\mp\gametypes\_class::isValidSecondary( gun ) )
		return 1;
	return -1;
}

canEquip( gun, index )
{
	slot = weaponSlot( gun );
	if ( slot < 0 || icon( gun ) == "" || !self isitemunlocked( gun ) )
		return false;
	if ( !isdefined( index ) )
		index = self activeClass();
	return index >= 0 && ( !slot || self getplayerdata( "customClasses", index, "perks", 1 ) != "specialty_onemanarmy" );
}

canBling( index, gun )
{
	if ( !getdvarint( "scr_game_perks" ) || self getplayerdata( "customClasses", index, "perks", 1 ) != "specialty_bling" )
		return false;
	return !weaponSlot( gun ) || self isitemunlocked( "specialty_secondarybling" );
}

attachmentList( gun, first )
{
	result = [];
	result[0] = "none";
	foreach ( option in maps\mp\bots\_bot_script::getAttachmentsForGun( gun ) )
	{
		if ( isdefined( first ) && ( first == option || !maps\mp\bots\_bot_script::isValidAttachmentCombo( first, option ) ) )
			continue;
		if ( option != "none" && maps\mp\gametypes\_class::isValidAttachment( option ) && self isitemunlocked( gun + " " + option ) )
			result[result.size] = option;
	}
	return result;
}

chooseWeapon( index, gun, att, second, restoring )
{
	if ( index < 0 || ( !isdefined( restoring ) && index != self activeClass() ) || !self canEquip( gun, index ) )
		return false;
	if ( second != "none" )
	{
		if ( att == "none" || !self canBling( index, gun ) )
			return false;
		found = false;
		foreach ( extra in self attachmentList( gun, att ) )
		{
			if ( extra == second )
				found = true;
		}
		if ( !found )
			return false;
	}
	foreach ( choice in self attachmentList( gun ) )
	{
		if ( choice != att )
			continue;
		chosen = spawnstruct();
		chosen.gun = gun;
		chosen.attachment = att;
		chosen.second = second;
		slot = weaponSlot( gun );
		chosen.base = self baseSlot( index, slot );
		self.pers["bw_arm_" + index][slot] = chosen;
		if ( !isdefined( restoring ) )
			self keep( index, "gun" + slot, gun + "," + att + "," + second + "," + chosen.base );
		return true;
	}
	return false;
}

selection( index, slot )
{
	if ( getdvarint( "bw_arsenal" ) == 0 )
		return undefined;
	if ( !isdefined( self.pers["bw_checked_" + index + "_" + slot] ) )
	{
		self.pers["bw_checked_" + index + "_" + slot] = 1;
		self restoreWeapon( index, slot );
	}
	if ( !isdefined( self.pers["bw_arm_" + index] ) || !isdefined( self.pers["bw_arm_" + index][slot] ) )
		return undefined;
	choice = self.pers["bw_arm_" + index][slot];
	if ( choice.base != self baseSlot( index, slot ) )
	{
		self.pers["bw_arm_" + index][slot] = undefined;
		self keep( index, "gun" + slot );
		return undefined;
	}
	if ( !self isitemunlocked( choice.gun ) || ( slot && self getplayerdata( "customClasses", index, "perks", 1 ) == "specialty_onemanarmy" ) )
		return undefined;
	return choice;
}

// IW4x's in-memory storage survives a map load. Never serialize it to a
// file or clear the shared store. Only store selections, never rewards,
// streak counts, loadout snapshots or class unlocks.
sessionKey( index, part )
{
	if ( self istestclient() || index < 0 || index >= 15 || !getdvarint( "bw_arsenal" ) )
		return undefined;
	guid = self getguid();
	if ( !isdefined( guid ) || guid == "" || guid == "0" || guid == "0000000000000000" )
		return undefined;
	return "bw.armory.v1." + guid + "." + index + "." + part;
}

keep( index, part, value )
{
	key = self sessionKey( index, part );
	if ( !isdefined( key ) )
		return;
	if ( isdefined( value ) )
		storageset( key, value );
	else if ( storagehas( key ) )
		storageremove( key );
}

recall( index, part )
{
	key = self sessionKey( index, part );
	if ( !isdefined( key ) || !storagehas( key ) )
		return undefined;
	return strtok( storageget( key ), "," );
}

baseSlot( index, slot )
{
	return self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" ) + "/" +
		self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 0 ) + "/" +
		self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 1 );
}

restoreWeapon( index, slot )
{
	data = self recall( index, "gun" + slot );
	if ( !isdefined( data ) || data.size != 4 )
		return;
	if ( data[3] != self baseSlot( index, slot ) )
	{
		// Editing that weapon in Create-a-Class supersedes the overlay.
		self keep( index, "gun" + slot );
		return;
	}
	foreach ( title in strtok( "mw1,bo1,bo2,mw3", "," ) )
	{
		foreach ( gun in weaponList( title ) )
		{
			if ( gun != data[0] || weaponSlot( gun ) != slot )
				continue;
			self chooseWeapon( index, gun, data[1], data[2], true );
			return;
		}
	}
}

readWeapon( index, slot )
{
	chosen = self selection( index, slot );
	if ( isdefined( chosen ) )
		return chosen.gun;
	return self getplayerdata( "customClasses", index, "weaponSetups", slot, "weapon" );
}

readFirst( index, slot )
{
	chosen = self selection( index, slot );
	if ( isdefined( chosen ) )
		return chosen.attachment;
	return self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 0 );
}

readSecond( index, slot )
{
	chosen = self selection( index, slot );
	if ( isdefined( chosen ) )
	{
		if ( chosen.second != "none" && self canBling( index, chosen.gun ) )
			return chosen.second;
		return "none";
	}
	return self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 1 );
}
