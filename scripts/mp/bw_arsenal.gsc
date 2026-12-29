// A session-local layer over IW4x custom classes. The normal class code still
// issues the weapons, builds variants, applies camo, perks and movement speed.
// Never write player stats, client bindings or customClasses.
init()
{
	if ( getdvar( "bw_arsenal" ) == "" )
		setdvar( "bw_arsenal", 1 );
	if ( !getdvarint( "bw_arsenal" ) )
		return;

	maps\mp\bots\_bw_profiles::setup();
	precachemenu( "bw_arsenal" );
	precachemenu( "bw_sync" );
	precachemenu( "bw_packet" );
	level thread maps\mp\bots\_bw_classlink::install();
	precachemenu( "bw_live" );
	precachemenu( "bw_marks" );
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
		player thread maps\mp\bots\_bw_profiles::watch();
		if ( player istestclient() )
			continue;
		player thread maps\mp\bots\_bw_profiles::promotions();
		player thread watchInput();
		player thread watchResponses();
		player setclientdvars( "bwa_connected", "1", "bwa_focus", "", "bwa_playing", "0", "bwh_ready", "0" );
		player thread classStatus();
		player thread hideRespawnInfoInMenus();
		player thread maps\mp\bots\_bw_classlink::restore();
		player thread watchExit( "death" );
		player thread watchExit( "joined_team" );
		player thread watchExit( "joined_spectators" );
		player thread watchExit( "changed_kit" );
		if ( getdvarint( "bw_arsenal_hints" ) )
			player thread hint();
	}
}

hideRespawnInfoInMenus()
{
	self endon( "disconnect" );
	// The native message and timer are created by another connected listener.
	// Keep the elements intact so the game can restore them on menu close.
	waittillframeend;
	if ( isdefined( self.lowerMessage ) )
		self.lowerMessage.hidewheninmenu = true;
	if ( isdefined( self.lowerTimer ) )
		self.lowerTimer.hidewheninmenu = true;

	// Leave team and compass visibility to the game mode. Mask only the
	// floating world indicators while a full menu covers the scene.
	if ( isdefined( level.objPointNames ) && isdefined( level.objPoints ) )
	{
		foreach ( name in level.objPointNames )
		{
			if ( isdefined( level.objPoints[name] ) )
				level.objPoints[name].hidewheninmenu = true;
		}
	}
}

classStatus()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "spawned_player" );
		self maps\mp\bots\_bw_classlink::publishFocus();
		self setclientdvar( "bwa_playing", int( self.sessionstate == "playing" ) );
	}
}

// Use the original challenge and promotion queue. This shares its menu
// visibility, death handling and final replay cleanup. No extra HUD layer.
notice( title, detail, badge, unlock )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self istestclient() || level.gameEnded || isdefined( self.bw_replay ) )
		return;
	// Rank and challenge awards are registered just after the XP update.
	if ( isdefined( unlock ) && unlock )
		wait 0.4;
	if ( level.gameEnded || isdefined( self.bw_replay ) || self.sessionstate == "spectator" )
		return;
	if ( !isdefined( self.notifyTitle ) || !isdefined( self.splashQueue[0] ) )
	{
		self iprintln( title + "   " + detail );
		return;
	}
	card = spawnstruct();
	card.titleText = title;
	card.notifyText = detail;
	// IW4 reveals the subtitle at 100 ms per character. Leave time to
	// read the last characters before a queued notice reuses this HUD.
	card.duration = 2.5;
	if ( isdefined( unlock ) && unlock )
		card.duration = 3.5;
	if ( isstring( detail ) && detail.size * 0.1 + 1.4 > card.duration )
		card.duration = detail.size * 0.1 + 1.4;
	card.type = "bw_package";
	card.glowColor = (0.32, 0.42, 0.12);
	if ( isdefined( badge ) && badge != "" )
		card.iconName = badge;
	self thread maps\mp\gametypes\_hud_message::notifyMessage( card );
	if ( isdefined( badge ) && isstring( badge ) && getsubstr( badge, 0, 8 ) == "card_bw_" )
		self thread sizePortrait( card );
}

// The standard splash queue starts every award with a square picture.
// Use the wide class portrait only while this exact award owns the icon.
// A cancelled or superseded award must never resize a later notification.
sizePortrait( card )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		waittillframeend;
		if ( isdefined( self.doingSplash[0] ) && self.doingSplash[0] == card )
		{
			if ( isdefined( self.notifyIcon ) && self.notifyIcon.alpha > 0 )
			{
				self.notifyIcon setshader( card.iconName, 84, 42 );
				return;
			}
		}
		else
		{
			pending = false;
			foreach ( queued in self.splashQueue[0] )
			{
				if ( isdefined( queued ) && queued == card )
				{
					pending = true;
					break;
				}
			}
			if ( !pending )
				return;
		}
		wait .05;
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
		self iprintln( "Strike Packages   [{+actionslot 1}]" );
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
	{
		player closeArsenal();
		if ( !player istestclient() )
			player setclientdvars( "bwa_connected", "0", "bwa_focus", "", "bwa_playing", "0", "bwh_ready", "0" );
	}
}

watchExit( reason )
{
	self endon( "disconnect" );
	for ( ;; )
	{
		self waittill( reason );
		if ( ( reason == "joined_team" || reason == "joined_spectators" ) && isdefined( self.bw_choice ) )
			self.bw_choice++;
		self closeArsenal();
		if ( reason != "changed_kit" )
			self setclientdvar( "bwa_playing", "0" );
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
	if ( !self istestclient() && ( !isdefined( rewards ) || !rewards || !isdefined( level.bw_strikes ) ) )
	{
		self setclientdvars( "bw_badge", 0, "bwa_class", index, "bwa_strikes", int( isdefined( strikes ) && strikes ) );
		self openpopupmenu( "bw_arsenal" );
		return;
	}
	if ( index < 0 && ( !isdefined( rewards ) || !rewards ) )
		return;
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
		if ( menu == "bw_sync" )
		{
			self maps\mp\bots\_bw_classlink::request( reply );
			continue;
		}
		if ( menu == "bw_live" )
		{
			self thread maps\mp\bots\_bw_classlink::openLive( reply );
			continue;
		}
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
	if ( command == "exit" || ( command == "back" && ( panel.page == "home" || panel.page == "rewards" ) ) )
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
		self maps\mp\bots\_bw_classlink::mirror( panel.index );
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
			self maps\mp\bots\_bw_classlink::mirror( panel.index );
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
	panel.note = "Applies at next loadout. Your saved MW2 class stays intact.";
	panel.heading = "ARSENAL";
	panel.context = "CUSTOM CLASS  " + ( panel.index + 1 );
	panel.current = "Primary    " + gunName( self displayWeapon( panel.index ) );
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
				section = "Primary";
				if ( weaponSlot( gun ) )
					section = "Secondary";
				label = gunName( gun );
				detail = "IW4x model and handling";
				if ( maps\mp\bots\_bw_profiles::base( gun ) != gun )
				{
					section = "Custom profile";
					detail = "IW4x model, new handling";
					if ( gun == "m14ebr" )
						detail = "Fixed optic. Semi-automatic.";
				}
				required = maps\mp\bots\_bw_profiles::unlockLevel( gun );
				if ( required > 1 )
					section += " / Level " + required;
				if ( !self maps\mp\bots\_bw_profiles::reached( gun ) )
				{
					label += "  [Lv " + required + "]";
					detail = "Unlock at level " + required;
				}
				else if ( !self canEquip( gun ) )
				{
					label += "  [locked]";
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
	self openpopupmenu( "bw_arsenal" );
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

// List only mounted platforms and the optional raw handling profiles.
weaponList( title )
{
	result = [];
	foreach ( id in entries( title ) )
	{
		if ( getdvarint( "bw_weapon_profiles" ) || maps\mp\bots\_bw_profiles::base( id ) == id )
			result[result.size] = id;
	}
	return result;
}

entries( title )
{
	list = standardEntries( title );
	if ( title == "bo2" && maps\mp\bots\_bw_secondary::known( "ashield" ) && level.bw_side["ashield"].active )
	{
		// The BO2 catalogue previously borrowed the stock MW2 shield.
		// Keep the native weapon available in all its original locations.
		filtered = [];
		foreach ( gun in list )
		{
			if ( gun != "riotshield" )
				filtered[filtered.size] = gun;
		}
		list = filtered;
	}
	return maps\mp\bots\_bw_secondary::append( list, title );
}

standardEntries( title )
{
	switch ( title )
	{
		case "mw1": return strtok( "r700,w1200,m249saw,m60e4,skorpion,mp44,g36c,ak47classic,m16,m4classic,m4,g3,m14classic,mp5compact,ak74u,p90,uzi,rpd,m40a3,dragunov,barrett,m21classic,m21,m1014,beretta,usp,service,deserteagle,deserteaglegold,rpg", "," );
		case "bo1": return strtok( "hs10,olympia,stoner63,m60,rpk,hk21,psg1,g11,galil,enfield,python,cz75,makarov,asp,spectre,kiparis,mpl,pm63,mac11,l96a1,stakeout,skorpion,ak47classic,famasauto,augrifle,m4commando,m14classic,m16classic,m16,fal,mp5k,fulluzi,uzi,ak74u,dragunov,wa2000,spas12,aug,famas,service,rpg", "," );
		case "bo2": return strtok( "m1216,ksg,s12,hamr,lsat,qbb,mk48,xpr50,dsr50,svuas,ballista,an94,m8a1,smr,swat556,type25,m27,kap40,b23r,executioner,tac45,fiveseven,chicom,pdw57,evo,msmc,mp7,r870,peacekeeper,scar30,vectorfast,falauto,tavorcqb,scar,tavor,fal,kriss,riotshield,beretta393,rpg", "," );
		case "mw3": return strtok( "ksg12,usas12,mk46,pkp,mg36,rsass,msr,as50,cm901,type95,fad,fmg9,mp412,fiveseven,p99,pp90m1,pm9,mp7,l118a,m60e4,skorpion,g36c,m4,acr68,m14ebr,m16,scar556,ak47,masada,mp5compact,ump45,p90,sa80,barrett,dragunov,riotshield,spas12,aa12,striker,model1887,usp,coltanaconda,deserteagle,glock,tmp,mp932,javelin,stinger,rpg", "," );
	}
	return [];
}

gunName( gun )
{
	if ( maps\mp\bots\_bw_secondary::known( gun ) )
		return level.bw_side[gun].label;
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
		case "famasauto": return "FAMAS Auto";
		case "augrifle": return "AUG";
		case "m14ebr": return "MK14";
		case "m14classic": return "M14";
		case "m21classic": return "M21";
		case "tmp": return "TMP";
		case "tavor": return "TAR-21";
		case "beretta393": return "M93 Raffica";
		case "mp5compact": return "MP5";
		case "m4commando": return "Commando";
		case "m4classic": return "M4 Carbine";
		case "m16classic": return "M16";
		case "scar556": return "SCAR-L";
		case "tavorcqb": return "MTAR";
		case "mp932": return "MP9";
		case "service": return "M1911 .45";
		case "m1216": return "M1216";
		case "ksg": return "KSG";
		case "hs10": return "HS10";
		case "olympia": return "Olympia";
		case "s12": return "S12";
		case "ksg12": return "KSG 12";
		case "usas12": return "USAS 12";
		case "hamr": return "HAMR";
		case "stoner63": return "Stoner63";
		case "lsat": return "LSAT";
		case "mk46": return "MK46";
		case "pkp": return "PKP Pecheneg";
		case "m60": return "M60";
		case "mg36": return "MG36";
		case "qbb": return "QBB LSW";
		case "mk48": return "Mk 48";
		case "rpk": return "RPK";
		case "hk21": return "HK21";
		case "xpr50": return "XPR-50";
		case "dsr50": return "DSR-50";
		case "rsass": return "RSASS";
		case "msr": return "MSR";
		case "svuas": return "SVU-AS";
		case "as50": return "AS50";
		case "ballista": return "Ballista";
		case "psg1": return "PSG1";
		case "g11": return "G11";
		case "an94": return "AN-94";
		case "m8a1": return "M8A1";
		case "smr": return "SMR";
		case "cm901": return "CM901";
		case "galil": return "Galil";
		case "type95": return "Type 95";
		case "fad": return "FAD";
		case "swat556": return "SWAT-556";
		case "type25": return "Type 25";
		case "enfield": return "Enfield";
		case "m27": return "M27";
		case "fmg9": return "FMG9";
		case "kap40": return "KAP-40";
		case "b23r": return "B23R";
		case "executioner": return "Executioner";
		case "mp412": return "MP412";
		case "python": return "Python";
		case "tac45": return "TAC-45";
		case "fiveseven": return "Five-seven";
		case "p99": return "P99";
		case "cz75": return "CZ75";
		case "makarov": return "Makarov";
		case "asp": return "ASP";
		case "chicom": return "Chicom CQB";
		case "pdw57": return "PDW-57";
		case "evo": return "Skorpion EVO";
		case "pp90m1": return "PP90M1";
		case "spectre": return "Spectre";
		case "kiparis": return "Kiparis";
		case "mpl": return "MPL";
		case "msmc": return "MSMC";
		case "pm63": return "PM63";
		case "fulluzi": return "Uzi";
		case "mac11": return "MAC11";
		case "pm9": return "PM-9";
		case "mp7": return "MP7";
		case "l96a1": return "L96A1";
		case "r870": return "Remington 870 MCS";
		case "stakeout": return "Stakeout";
		case "l118a": return "L118A";
		case "r700": return "R700";
		case "w1200": return "W1200";
		case "m249saw": return "M249 SAW";
		case "m60e4": return "M60E4";
		case "skorpion": return "Skorpion";
		case "mp44": return "MP44";
		case "g36c": return "G36C";
		case "g3": return "G3";
		case "falauto": return "FAL OSW";
		case "scar30": return "SCAR-H 30";
		case "vectorfast": return "Vector K10";
		case "acr68": return "ACR 6.8";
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
	if ( maps\mp\bots\_bw_profiles::authored( gun ) )
		return "card_bw_" + gun;
	gun = maps\mp\bots\_bw_profiles::base( gun );
	return tablelookup( "mp/statstable.csv", 4, gun, 6 );
}

weaponSlot( gun )
{
	gun = maps\mp\bots\_bw_profiles::base( gun );
	if ( maps\mp\gametypes\_class::isValidPrimary( gun ) )
		return 0;
	if ( maps\mp\gametypes\_class::isValidSecondary( gun ) )
		return 1;
	return -1;
}

canEquip( gun, index )
{
	slot = weaponSlot( gun );
	parent = maps\mp\bots\_bw_profiles::base( gun );
	if ( !self maps\mp\bots\_bw_profiles::reached( gun ) || ( parent != gun && !getdvarint( "bw_weapon_profiles" ) ) )
		return false;
	if ( slot < 0 || icon( gun ) == "" || !self isitemunlocked( parent ) )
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
	parent = maps\mp\bots\_bw_profiles::base( gun );
	foreach ( option in maps\mp\bots\_bot_script::getAttachmentsForGun( parent ) )
	{
		if ( !maps\mp\bots\_bw_profiles::supports( gun, option ) )
			continue;
		if ( isdefined( first ) && ( first == option || !maps\mp\bots\_bot_script::isValidAttachmentCombo( first, option ) ||
			!maps\mp\bots\_bw_profiles::registered( gun, first, option ) ) )
			continue;
		if ( option != "none" && maps\mp\gametypes\_class::isValidAttachment( option ) && self maps\mp\bots\_bw_challenges::eligible( gun, option ) )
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
	if ( !self canEquip( choice.gun, index ) )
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

// A saved class may predate a perk change or prestige reset. Apply only
// the mounts still earned. Live menu frames always go through chooseWeapon
// with their original values, including the full pair compatibility check.
savedMounts( index, gun, first, second )
{
	if ( first != "none" && !self maps\mp\bots\_bw_challenges::eligible( gun, first ) )
	{
		first = "none";
		second = "none";
	}
	if ( second != "none" && ( !self canBling( index, gun ) || !self maps\mp\bots\_bw_challenges::eligible( gun, second ) ||
		!maps\mp\bots\_bw_profiles::registered( gun, first, second ) ) )
		second = "none";
	result = [];
	result[0] = first;
	result[1] = second;
	return result;
}

restoreWeapon( index, slot )
{
	data = self recall( index, "gun" + slot );
	if ( !isdefined( data ) || ( data.size != 4 && ( slot != 0 || data.size != 5 ) ) )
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
			mounts = self savedMounts( index, gun, data[1], data[2] );
			if ( self chooseWeapon( index, gun, mounts[0], mounts[1], true ) && data.size == 5 &&
				self maps\mp\bots\_bw_paint::eligible( gun, data[4] ) )
				self.pers["bw_arm_" + index][slot].paint = data[4];
			return;
		}
	}
}

displayWeapon( index )
{
	chosen = self selection( index, 0 );
	if ( isdefined( chosen ) )
		return chosen.gun;
	return self getplayerdata( "customClasses", index, "weaponSetups", 0, "weapon" );
}

readWeapon( index, slot )
{
	chosen = self selection( index, slot );
	if ( isdefined( chosen ) )
		return maps\mp\bots\_bw_profiles::base( chosen.gun );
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
		if ( chosen.second != "none" && self canBling( index, chosen.gun ) &&
			maps\mp\bots\_bw_profiles::registered( chosen.gun, chosen.attachment, chosen.second ) )
			return chosen.second;
		return "none";
	}
	return self getplayerdata( "customClasses", index, "weaponSetups", slot, "attachment", 1 );
}
