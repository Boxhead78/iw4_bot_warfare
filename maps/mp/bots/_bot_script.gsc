/*
	_bot_script
	Author: INeedGames
	Date: 09/26/2020
	Tells the bots what to do.
	Similar to t5's _bot
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;
#include maps\mp\bots\_bot_utility;

restoreMatchIdentity()
{
	if ( !isdefined( self.bwl_identity ) || !self maps\mp\bots\_bw_match::isMember() ) return false;
	data = self.bwl_identity;
	self setplayerdata( "experience", int( data[1] ) );
	self setplayerdata( "prestige", int( data[2] ) );
	if ( tablelookup( "mp/cardTitleTable.csv", 0, data[10], 0 ) == data[10] )
		self setplayerdata( "cardTitle", data[10] );
	if ( tablelookup( "mp/cardIconTable.csv", 0, data[11], 0 ) == data[11] )
		self setplayerdata( "cardIcon", data[11] );
	return true;
}

/*
	When the bot gets added into the game.
*/
added()
{
	self endon( "disconnect" );
	
	if ( !getdvarint( "developer_script" ) && !self restoreMatchIdentity() )
	{
		self setplayerdata( "experience", self bot_get_rank() );
		self setplayerdata( "prestige", self bot_get_prestige() );
		
		self setplayerdata( "cardTitle", random( getCardTitles() ) );
		self setplayerdata( "cardIcon", random( getCardIcons() ) );
	}

	if ( isdefined( level.bw_room ) ) self maps\mp\bots\_bw_roster::begin();
	self BotInitPersonality();
	self maps\mp\bots\_bw_match::remember();
	self set_diff();
	self setClasses();
	self setKillstreaks();

	self bot_apply_combat_class_behavior();
}

/*
	When the bot connects to the game.
*/
connected()
{
	self endon( "disconnect" );
	
	self.killerlocation = undefined;
	self.lastkiller = undefined;
	self.bot_change_class = true;

	if ( !isdefined( self.pers[ "bots" ][ "decision_roll" ] ) )
	{
		self.pers[ "bots" ][ "decision_roll" ] = randomint( 100 );
	}
	
	self thread difficulty();
	self thread teamWatch();
	self thread classWatch();
	
	self thread onBotSpawned();
	self thread onSpawned();
	
	self thread onDeath();
	self thread onGiveLoadout();
	
	self thread onKillcam();
	
	wait 0.1;
	self.challengedata = [];
}

/*
	Gets the prestige
*/
bot_get_prestige()
{
	p_dvar = getdvarint( "bots_loadout_prestige" );
	p = 0;
	
	if ( p_dvar == -1 )
	{
		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( player is_bot() )
			{
				continue;
			}
			
			p = player getplayerdata( "prestige" );
			break;
		}
	}
	else if ( p_dvar == -2 )
	{
		p = randomint( 12 );
	}
	else
	{
		p = p_dvar;
	}
	
	return p;
}

/*
	Gets an exp amount for the bot that is nearish the host's xp.
*/
bot_get_rank()
{
	rank = 1;
	rank_dvar = getdvarint( "bots_loadout_rank" );
	// Keep the same relative spread when the career extends past level 70.
	rankScale = level.maxrank / 69.0;
	
	if ( rank_dvar == -1 )
	{
		ranks = [];
		bot_ranks = [];
		human_ranks = [];
		
		for ( i = level.players.size - 1; i >= 0; i-- )
		{
			player = level.players[ i ];
			
			if ( player == self )
			{
				continue;
			}
			
			if ( !isdefined( player.pers[ "rank" ] ) )
			{
				continue;
			}
			
			if ( player is_bot() )
			{
				bot_ranks[ bot_ranks.size ] = player.pers[ "rank" ];
			}
			else
			{
				human_ranks[ human_ranks.size ] = player.pers[ "rank" ];
			}
		}
		
		if ( !human_ranks.size )
		{
			human_ranks[ human_ranks.size ] = Round( random_normal_distribution( 45 * rankScale, 20 * rankScale, 0, level.maxrank ) );
		}
		
		human_avg = array_average( human_ranks );
		
		while ( bot_ranks.size + human_ranks.size < 5 )
		{
			// add some random ranks for better random number distribution
			rank = human_avg + randomintrange( -10, 10 );
			human_ranks[ human_ranks.size ] = rank;
		}
		
		ranks = array_combine( human_ranks, bot_ranks );
		
		avg = array_average( ranks );
		s = array_std_deviation( ranks, avg );
		
		rank = Round( random_normal_distribution( avg, s, 0, level.maxrank ) );
	}
	else if ( rank_dvar == 0 )
	{
		rank = Round( random_normal_distribution( 45 * rankScale, 20 * rankScale, 0, level.maxrank ) );
	}
	else
	{
		rank = Round( random_normal_distribution( rank_dvar, 5, 0, level.maxrank ) );
	}
	
	return maps\mp\gametypes\_rank::getrankinfominxp( rank );
}

/*
	returns an array of all card titles
*/
getCardTitles()
{
	cards = [];
	
	for ( i = 0; i < 600; i++ )
	{
		card_name = tablelookupbyrow( "mp/cardTitleTable.csv", i, 0 );
		
		if ( card_name == "" )
		{
			continue;
		}
		
		if ( !issubstr( card_name, "cardtitle_" ) )
		{
			continue;
		}
		
		cards[ cards.size ] = card_name;
	}
	
	return cards;
}

/*
	returns an array of all card icons
*/
getCardIcons()
{
	cards = [];
	
	for ( i = 0; i < 300; i++ )
	{
		card_name = tablelookupbyrow( "mp/cardIconTable.csv", i, 0 );
		
		if ( card_name == "" )
		{
			continue;
		}
		
		if ( !issubstr( card_name, "cardicon_" ) )
		{
			continue;
		}
		
		cards[ cards.size ] = card_name;
	}
	
	return cards;
}

/*
	returns if attachment is valid with attachment 2
*/
isValidAttachmentCombo( att1, att2 )
{
	colIndex = tablelookuprownum( "mp/attachmentCombos.csv", 0, att1 );
	
	if ( tablelookup( "mp/attachmentCombos.csv", 0, att2, colIndex ) == "no" )
	{
		return false;
	}
	
	return true;
}

/*
	returns all attachments for the given gun
*/
getAttachmentsForGun( gun )
{
	row = tablelookuprownum( "mp/statStable.csv", 4, gun );
	
	attachments = [];
	
	for ( h = 0; h < 10; h++ )
	{
		attachmentName = tablelookupbyrow( "mp/statStable.csv", row, h + 11 );
		
		if ( attachmentName == "" )
		{
			attachments[ attachments.size ] = "none";
			break;
		}
		
		attachments[ attachments.size ] = attachmentName;
	}
	
	return attachments;
}

/*
	returns all primaries
*/
getPrimaries()
{
	primaries = [];
	
	for ( i = 0; i < 160; i++ )
	{
		weapon_type = tablelookupbyrow( "mp/statstable.csv", i, 2 );
		
		if ( weapon_type != "weapon_assault" && weapon_type != "weapon_riot" && weapon_type != "weapon_smg" && weapon_type != "weapon_sniper" && weapon_type != "weapon_lmg" )
		{
			continue;
		}
		
		weapon_name = tablelookupbyrow( "mp/statstable.csv", i, 4 );
		
		if ( bot_weapon_available( weapon_name ) )
			primaries[ primaries.size ] = weapon_name;
	}
	
	return primaries;
}

/*
	returns all secondaries
*/
getSecondaries()
{
	secondaries = [];
	
	for ( i = 0; i < 160; i++ )
	{
		weapon_type = tablelookupbyrow( "mp/statstable.csv", i, 2 );
		
		if ( weapon_type != "weapon_pistol" && weapon_type != "weapon_machine_pistol" && weapon_type != "weapon_projectile" && weapon_type != "weapon_shotgun" )
		{
			continue;
		}
		
		weapon_name = tablelookupbyrow( "mp/statstable.csv", i, 4 );
		
		if ( weapon_name == "gl" )
		{
			continue;
		}
		
		if ( bot_weapon_available( weapon_name ) )
			secondaries[ secondaries.size ] = weapon_name;
	}
	
	return secondaries;
}

/*
	returns all camos
*/
getCamos()
{
	camos = [];
	
	for ( i = 0; i < 15; i++ )
	{
		camo_name = tablelookupbyrow( "mp/camoTable.csv", i, 1 );
		
		if ( camo_name == "" )
		{
			continue;
		}
		
		camos[ camos.size ] = camo_name;
	}
	
	return camos;
}

/*
	returns all perks for the given type
*/
getPerks( perktype )
{
	perks = [];
	
	for ( i = 0; i < 50; i++ )
	{
		perk_type = tablelookupbyrow( "mp/perktable.csv", i, 5 );
		
		if ( perk_type != perktype )
		{
			continue;
		}
		
		perk_name = tablelookupbyrow( "mp/perktable.csv", i, 1 );
		
		if ( perk_name == "specialty_c4death" )
		{
			continue;
		}
		
		if ( perk_name == "_specialty_blastshield" )
		{
			continue;
		}
		
		perks[ perks.size ] = perk_name;
	}
	
	return perks;
}

/*
	returns kill cost for a streak
*/
getKillsNeededForStreak( streak )
{
	return int( tablelookup( "mp/killstreakTable.csv", 1, streak, 4 ) );
}

/*
	returns all killstreaks
*/
getKillstreaks()
{
	killstreaks = [];
	
	for ( i = 0; i < 40; i++ )
	{
		streak_name = tablelookupbyrow( "mp/killstreakTable.csv", i, 1 );
		
		if ( streak_name == "" || streak_name == "none" )
		{
			continue;
		}
		
		if ( streak_name == "b1" )
		{
			continue;
		}
		
		if ( streak_name == "sentry" ) // theres an airdrop version
		{
			continue;
		}
		
		if ( issubstr( streak_name, "KILLSTREAKS_" ) )
		{
			continue;
		}
		
		killstreaks[ killstreaks.size ] = streak_name;
	}
	
	return killstreaks;
}

/*
	bots chooses a random perk
*/
chooseRandomPerk( perkkind, primary, primaryAtts )
{
	perks = getPerks( perkkind );
	rank = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) );
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	reasonable = getdvarint( "bots_loadout_reasonable" );
	
	while ( true )
	{
		perk = random( perks );
		
		if ( !allowOp )
		{
			if ( perkkind == "perk4" )
			{
				return "specialty_null";
			}
			
			if ( perk == "specialty_pistoldeath" )
			{
				continue;
			}
			
			if ( perk == "specialty_coldblooded" )
			{
				continue;
			}
			
			if ( perk == "specialty_localjammer" )
			{
				continue;
			}
		}
		
		if ( reasonable )
		{
			if ( perk == "specialty_bling" )
			{
				continue;
			}
			
			if ( perk == "specialty_localjammer" )
			{
				continue;
			}
			
			if ( perk == "throwingknife_mp" )
			{
				continue;
			}
			
			if ( perk == "specialty_blastshield" )
			{
				continue;
			}
			
			if ( perk == "frag_grenade_mp" )
			{
				continue;
			}
			
			if ( perk == "specialty_copycat" )
			{
				continue;
			}
			
			if ( perkkind == "perk1" )
			{
				if ( perk == "specialty_onemanarmy" )
				{
					if ( primaryAtts[ 0 ] != "gl"/* && primaryAtts[ 1 ] != "gl"*/ )
					{
						continue;
					}
				}
			}
			
			if ( perkkind == "perk2" )
			{
				if ( perk != "specialty_bulletdamage" )
				{
					if ( perk == "specialty_explosivedamage" )
					{
						if ( primaryAtts[ 0 ] != "gl"/* && primaryAtts[ 1 ] != "gl"*/ )
						{
							continue;
						}
					}
					else
					{
						if ( randomint( 100 ) < 10 )
						{
							continue;
						}
						
						if ( primary == "cheytac" )
						{
							continue;
						}
						
						if ( primary == "rpd" )
						{
							continue;
						}
						
						if ( primary == "ak47" && randomint( 100 ) < 80 )
						{
							continue;
						}
						
						if ( primary == "aug" )
						{
							continue;
						}
						
						if ( primary == "barrett" && randomint( 100 ) < 80 )
						{
							continue;
						}
						
						if ( primary == "tavor" && randomint( 100 ) < 80 )
						{
							continue;
						}
						
						if ( primary == "scar" )
						{
							continue;
						}
						
						if ( primary == "masada" && randomint( 100 ) < 60 )
						{
							continue;
						}
						
						if ( primary == "m4" && randomint( 100 ) < 80 )
						{
							continue;
						}
						
						if ( primary == "m16" )
						{
							continue;
						}
						
						if ( primary == "fal" )
						{
							continue;
						}
						
						if ( primary == "famas" )
						{
							continue;
						}
					}
				}
			}
		}
		
		if ( perk == "specialty_null" )
		{
			continue;
		}
		
		if ( !self isitemunlocked( perk ) )
		{
			continue;
		}
		
		if ( randomfloatrange( 0, 1 ) < ( ( rank / level.maxrank ) + 0.1 ) )
		{
			self.pers[ "bots" ][ "unlocks" ][ "upgraded_" + perk ] = true;
		}
		
		return perk;
	}
}

/*
	choose a random camo
*/
chooseRandomCamo()
{
	camos = getCamos();
	
	while ( true )
	{
		camo = random( camos );
		
		if ( camo == "gold" || camo == "prestige" )
		{
			continue;
		}
		
		return camo;
	}
}

/*
	choose a random primary
*/
chooseRandomPrimary( slot )
{
	if ( getdvarint( "bots_play_combat_classes" ) && self BotCombatClassIs( "flex_player" ) )
	{
		return self bot_combat_class_weapon( "ump45,m4,scar,ak74u,famas,mp5k,tavor,peacekeeper,kriss,rpd,cheytac,ak47classic,barrett,p90,aug,m40a3,fal,m16,masada,dragunov,ak47,uzi,sa80,mg4,m240,wa2000,m21,fn2000", slot, false );
	}

	primaries = getPrimaries();
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	reasonable = getdvarint( "bots_loadout_reasonable" );
	
	while ( true )
	{
		primary = random( primaries );
		
		if ( !allowOp )
		{
			if ( primary == "riotshield" )
			{
				continue;
			}
		}
		
		if ( reasonable )
		{
			if ( primary == "riotshield" )
			{
				continue;
			}
			
			if ( primary == "wa2000" )
			{
				continue;
			}
			
			if ( primary == "uzi" )
			{
				continue;
			}
			
			if ( primary == "sa80" )
			{
				continue;
			}
			
			if ( primary == "fn2000" )
			{
				continue;
			}
			
			if ( primary == "m240" )
			{
				continue;
			}
			
			if ( primary == "mg4" )
			{
				continue;
			}
		}
		
		if ( !self isitemunlocked( primary ) )
		{
			continue;
		}
		
		return primary;
	}
}

/*
	choose a random secondary
*/
chooseRandomSecondary( perk1, slot )
{
	if ( perk1 == "specialty_onemanarmy" )
	{
		return "onemanarmy";
	}

	if ( getdvarint( "bots_play_combat_classes" ) && self BotCombatClassIs( "flex_player" ) )
	{
		return self bot_combat_class_weapon( "usp,spas12,coltanaconda,beretta393,glock,pp2000,m79,aa12,beretta,striker,at4,tmp,m1014,ranger,stinger,javelin,deserteagle,model1887,rpg,deserteaglegold", slot, true );
	}

	secondaries = getSecondaries();
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	reasonable = getdvarint( "bots_loadout_reasonable" );
	
	while ( true )
	{
		secondary = random( secondaries );
		
		if ( !allowOp )
		{
			if ( secondary == "at4" || secondary == "rpg" || secondary == "m79" )
			{
				continue;
			}
		}
		
		if ( reasonable )
		{
			if ( secondary == "ranger" )
			{
				continue;
			}
			
			if ( secondary == "model1887" )
			{
				continue;
			}
		}
		
		if ( !self isitemunlocked( secondary ) )
		{
			continue;
		}
		
		if ( secondary == "onemanarmy" )
		{
			continue;
		}
		
		return secondary;
	}
}

/*
	chooses random attachements for a gun
*/
chooseRandomAttachmentComboForGun( gun )
{
	atts = getAttachmentsForGun( gun );
	rank = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) );
	allowOp = ( getdvarint( "bots_loadout_allow_op" ) >= 1 );
	reasonable = getdvarint( "bots_loadout_reasonable" );
	
	if ( randomfloatrange( 0, 1 ) >= ( ( rank / level.maxrank ) + 0.1 ) )
	{
		retAtts = [];
		retAtts[ 0 ] = "none";
		retAtts[ 1 ] = "none";
		
		return retAtts;
	}
	
	while ( true )
	{
		att1 = random( atts );
		att2 = random( atts );
		
		if ( !isValidAttachmentCombo( att1, att2 ) )
		{
			continue;
		}
		
		if ( !allowOp )
		{
			if ( att1 == "gl" || att2 == "gl" )
			{
				continue;
			}
		}
		
		if ( reasonable )
		{
			if ( att1 == "shotgun" || att2 == "shotgun" )
			{
				continue;
			}
			
			if ( att1 == "akimbo" || att2 == "akimbo" )
			{
				if ( gun != "ranger" && gun != "model1887" && gun != "glock" )
				{
					continue;
				}
			}
			
			if ( att1 == "acog" || att2 == "acog" )
			{
				continue;
			}
			
			if ( att1 == "thermal" || att2 == "thermal" )
			{
				continue;
			}
			
			if ( att1 == "rof" || att2 == "rof" )
			{
				continue;
			}
			
			if ( att1 == "silencer" || att2 == "silencer" )
			{
				if ( gun == "spas12" || gun == "aa12" || gun == "striker" || gun == "rpd" || gun == "m1014" || gun == "cheytac" || gun == "barrett" || gun == "aug" || gun == "m240" || gun == "mg4" || gun == "sa80" || gun == "wa2000" )
				{
					continue;
				}
			}
		}
		
		retAtts = [];
		retAtts[ 0 ] = att1;
		retAtts[ 1 ] = att2;
		
		return retAtts;
	}
}

/*
	choose a random tacticle grenade
*/
chooseRandomTactical()
{
	tacts = strtok( "flash_grenade,smoke_grenade,concussion_grenade", "," );
	reasonable = getdvarint( "bots_loadout_reasonable" );
	
	while ( true )
	{
		tact = random( tacts );
		
		if ( reasonable )
		{
			if ( tact == "smoke_grenade" )
			{
				continue;
			}
		}
		
		return tact;
	}
}

bot_combat_class_item( values, slot )
{
	items = strtok( values, "," );
	roll = self.pers[ "bots" ][ "personality" ].class_loadout_roll;
	return items[ ( slot + roll ) % items.size ];
}

/*
	Rotates a role's lethal-equipment choices while respecting the bot's current
	unlock level. Semtex and frag are level-one fallbacks, so a specialist never
	loses its equipment slot because its preferred claymore, C4 or throwing knife
	is not unlocked yet.
*/
bot_combat_class_equipment( values, slot )
{
	items = strtok( values, "," );
	roll = self.pers[ "bots" ][ "personality" ].class_loadout_roll;
	start = ( slot + roll ) % items.size;

	for ( i = 0; i < items.size; i++ )
	{
		item = items[ ( start + i ) % items.size ];

		if ( self isitemunlocked( item ) )
		{
			return item;
		}
	}

	if ( self isitemunlocked( "semtex_mp" ) )
	{
		return "semtex_mp";
	}

	return "frag_grenade_mp";
}

// Missing references may pass isItemUnlocked on some builds. Require the
// native weapon class and unlock row before writing an extended enum value.
bot_iw4x_category( item )
{
	switch ( item )
	{
		case "ak74u":
		case "peacekeeper":
			return "weapon_smg";
		case "m40a3":
		case "dragunov":
			return "weapon_sniper";
		case "ak47classic":
			return "weapon_assault";
		case "deserteaglegold":
			return "weapon_pistol";
	}
	return "";
}

bot_weapon_available( item )
{
	category = bot_iw4x_category( item );
	if ( category == "" )
		return true;

	return getdvarint( "bots_loadout_iw4x" ) && tablelookup( "mp/statstable.csv", 4, item, 2 ) == category &&
		tablelookup( "mp/unlocktable.csv", 0, item, 1 ) == "weapon";
}

// Several of the extra guns have no thermal, heartbeat, FMJ or reflex
// variants. Never request a weapon name the local class editor cannot build.
bot_iw4x_attachments( gun, atts )
{
	if ( bot_iw4x_category( gun ) == "" )
		return atts;

	options = getAttachmentsForGun( gun );
	for ( i = 0; i < 2; i++ )
	{
		if ( atts[ i ] == "none" )
			continue;
		supported = false;
		foreach ( option in options )
		{
			if ( option == atts[ i ] )
				supported = true;
		}
		if ( !supported )
			atts[ i ] = "none";
	}

	if ( atts[ 0 ] == "none" )
	{
		atts[ 0 ] = atts[ 1 ];
		atts[ 1 ] = "none";
	}
	if ( atts[ 1 ] != "none" && ( atts[ 0 ] == atts[ 1 ] || !isValidAttachmentCombo( atts[ 0 ], atts[ 1 ] ) ) )
		atts[ 1 ] = "none";
	return atts;
}

/*
	Builds a stable, progression-correct weapon choice for a combat-class slot.
	The ordered pool starts with the most characteristic choices for that role.
	Level controls availability, while bot difficulty favors those proven choices
	without making every strong bot use the same gun. Five custom slots avoid
	repeats until the currently unlocked pool has been exhausted.
*/
bot_combat_class_weapon( values, slot, secondary )
{
	items = strtok( values, "," );
	unlocked = [];
	p = self.pers[ "bots" ][ "personality" ];

	for ( i = 0; i < items.size; i++ )
	{
		if ( bot_weapon_available( items[ i ] ) && self isitemunlocked( items[ i ] ) )
		{
			unlocked[ unlocked.size ] = items[ i ];
		}
	}

	// Every role pool deliberately contains a level-one fallback. Retain a safe
	// fallback if a custom unlock table ever reports otherwise.
	if ( !unlocked.size )
	{
		unlocked[ 0 ] = items[ 0 ];
	}

	choices = [];

	for ( i = 0; i < unlocked.size; i++ )
	{
		weapon = unlocked[ i ];
		used = isdefined( p.loadout_primary_used[ weapon ] );

		if ( secondary )
		{
			used = isdefined( p.loadout_secondary_used[ weapon ] );
		}

		if ( !used )
		{
			choices[ choices.size ] = weapon;
		}
	}

	if ( !choices.size )
	{
		choices = unlocked;
	}

	loadoutLevel = self BotGetLoadoutLevel();
	difficulty = self BotGetLoadoutDifficulty();
	seed = p.class_loadout_roll * 13 + p.class_roll * 3 + slot * 29 + loadoutLevel * 7 + difficulty * 11;

	if ( secondary )
	{
		seed += 17;
	}

	selectCount = choices.size;
	focusChance = 12 + difficulty * 9;

	// Stronger bots more often choose from the characteristic first half
	// of a role pool, but the remaining roll preserves casual and unusual kits.
	if ( choices.size > 2 && seed % 100 < focusChance )
	{
		selectCount = int( ( choices.size + 1 ) / 2 );
	}

	weapon = choices[ int( abs( seed ) ) % selectCount ];

	if ( secondary )
	{
		p.loadout_secondary_used[ weapon ] = true;
	}
	else
	{
		p.loadout_primary_used[ weapon ] = true;
	}

	return weapon;
}

/*
	Turns the stable combat class into five compatible loadout variants. Strategic
	archetypes remain independent, so the same breacher can still be an objective
	player, flanker or supporter.
*/
bot_apply_combat_class_loadout( slot, loadout )
{
	if ( !getdvarint( "bots_play_combat_classes" ) )
	{
		return loadout;
	}

	combatClass = self BotGetCombatClass();

	if ( combatClass == "flex_player" )
	{
		return loadout;
	}

	loadout.primaryAtts[ 0 ] = "none";
	loadout.primaryAtts[ 1 ] = "none";
	loadout.secondaryAtts[ 0 ] = "none";
	loadout.secondaryAtts[ 1 ] = "none";

	switch ( combatClass )
	{
		case "shotgun_breacher":
			loadout.primary = self bot_combat_class_weapon( "ump45,mp5k,kriss,ak74u,m4,tavor,scar,peacekeeper,p90,uzi,masada", slot, false );
			loadout.secondary = self bot_combat_class_weapon( "spas12,aa12,striker,m1014,ranger,model1887", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp,claymore_mp", slot );
			loadout.tactical = self bot_combat_class_item( "flash_grenade,concussion_grenade", slot );
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_lightweight";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "quickscoper":
			loadout.primary = self bot_combat_class_weapon( "cheytac,m40a3,barrett,wa2000,m21", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "usp,coltanaconda,beretta393,tmp,glock,beretta,pp2000,spas12,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "throwingknife_mp,semtex_mp", slot );
			loadout.tactical = "concussion_grenade";
			loadout.perk1 = "specialty_fastreload";
			loadout.perk2 = "specialty_bulletdamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "overwatch_sniper":
			loadout.primary = self bot_combat_class_weapon( "barrett,m40a3,cheytac,wa2000,m21,dragunov", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "thermal,fmj,heartbeat", slot );
			loadout.secondary = self bot_combat_class_weapon( "usp,beretta,coltanaconda,tmp,beretta393,spas12,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "counter_sniper":
			loadout.primary = self bot_combat_class_weapon( "cheytac,dragunov,barrett,wa2000,m21,m40a3", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "thermal,fmj", slot );
			loadout.secondary = self bot_combat_class_weapon( "tmp,beretta393,usp,glock,coltanaconda,spas12,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_fastreload";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_quieter";
			break;

		case "akimbo_rusher":
			loadout.primary = self bot_combat_class_weapon( "ump45,mp5k,kriss,p90,uzi", slot, false );
			loadout.primaryAtts[ 0 ] = "akimbo";
			loadout.secondary = self bot_combat_class_weapon( "glock,beretta393,tmp,coltanaconda,usp,pp2000,ranger,model1887", slot, true );
			loadout.secondaryAtts[ 0 ] = "akimbo";
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "concussion_grenade";
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_lightweight";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "lmg_suppressor":
			loadout.primary = self bot_combat_class_weapon( "rpd,sa80,mg4,aug,m240", slot, false );
			loadout.primaryAtts[ 0 ] = "grip";
			loadout.secondary = self bot_combat_class_weapon( "usp,beretta393,tmp,coltanaconda,m1014,spas12,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_bulletdamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "combat_engineer":
			loadout.primary = self bot_combat_class_weapon( "m4,scar,ump45,ak47classic,famas,tavor,fal,masada,m16,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "usp,beretta,coltanaconda,tmp,beretta393,m1014,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,c4_mp,semtex_mp", slot );
			loadout.tactical = "flash_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "tactical_grenadier":
			loadout.primary = self bot_combat_class_weapon( "famas,m4,scar,ak47classic,tavor,m16,fal,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "reflex,fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "m79,usp,beretta393,rpg,coltanaconda,tmp,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp,frag_grenade_mp", slot );
			loadout.tactical = self bot_combat_class_item( "flash_grenade,concussion_grenade", slot );
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_explosivedamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "bomb_technician":
			loadout.primary = self bot_combat_class_weapon( "ump45,mp5k,kriss,ak47classic,m4,tavor,p90,scar,masada,uzi", slot, false );
			loadout.primaryAtts[ 0 ] = "silencer";
			loadout.secondary = self bot_combat_class_weapon( "usp,tmp,coltanaconda,beretta393,beretta,glock,spas12,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp,claymore_mp,c4_mp", slot );
			loadout.tactical = self bot_combat_class_item( "smoke_grenade,flash_grenade", slot );
			loadout.perk1 = "specialty_fastreload";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_quieter";
			break;

		case "objective_bodyguard":
			loadout.primary = self bot_combat_class_weapon( "m4,ump45,scar,ak74u,tavor,rpd,famas,peacekeeper,masada,aug,m16,ak47classic,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "spas12,m1014,beretta393,coltanaconda,tmp,usp,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_bulletdamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "retake_specialist":
			loadout.primary = self bot_combat_class_weapon( "ump45,mp5k,kriss,ak74u,m4,tavor,scar,peacekeeper,p90,masada,uzi,ak47classic", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "reflex,fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "m1014,spas12,aa12,beretta393,glock,tmp,usp,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = self bot_combat_class_item( "flash_grenade,concussion_grenade", slot );
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_lightweight";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "spawn_controller":
			loadout.primary = self bot_combat_class_weapon( "scar,m4,famas,ak47classic,fal,m16,rpd,tavor,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "heartbeat,fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "usp,coltanaconda,tmp,beretta393,beretta,m1014,spas12,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "anti_camper_breacher":
			loadout.primary = self bot_combat_class_weapon( "famas,m4,scar,ak47classic,tavor,ump45,m16,fal,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = "fmj";
			loadout.secondary = self bot_combat_class_weapon( "m79,spas12,m1014,rpg,beretta393,tmp,usp,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "concussion_grenade";
			loadout.perk1 = "specialty_fastreload";
			loadout.perk2 = "specialty_explosivedamage";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "stealth_infiltrator":
			loadout.primary = self bot_combat_class_weapon( "ump45,mp5k,kriss,ak47classic,m4,p90,tavor,scar,uzi,masada", slot, false );
			loadout.primaryAtts[ 0 ] = "silencer";
			loadout.secondary = self bot_combat_class_weapon( "usp,tmp,glock,beretta,beretta393,pp2000", slot, true );
			loadout.secondaryAtts[ 0 ] = "silencer";
			loadout.equipment = self bot_combat_class_equipment( "throwingknife_mp,claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_quieter";
			break;

		case "scavenger_gunner":
			loadout.primary = self bot_combat_class_weapon( "rpd,ump45,m4,ak47classic,scar,aug,tavor,mg4,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = "fmj";
			loadout.secondary = self bot_combat_class_weapon( "m1014,striker,tmp,beretta393,coltanaconda,usp,spas12,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "flash_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_bulletdamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "launcher_engineer":
			loadout.primary = self bot_combat_class_weapon( "m4,ump45,famas,ak74u,scar,tavor,rpd,peacekeeper,masada,m16,ak47classic", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "reflex,fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "stinger,at4,javelin", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_coldblooded";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "bait_and_trade":
			loadout.primary = self bot_combat_class_weapon( "ump45,tavor,m4,ak74u,mp5k,kriss,p90,peacekeeper,scar,masada,ak47classic", slot, false );
			loadout.primaryAtts[ 0 ] = self bot_combat_class_item( "reflex,fmj,none", slot );
			loadout.secondary = self bot_combat_class_weapon( "spas12,aa12,glock,tmp,coltanaconda,beretta393,usp,pp2000", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "flash_grenade";
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_bulletdamage";
			loadout.perk3 = "specialty_bulletaccuracy";
			break;

		case "shield_breacher":
			loadout.primary = "riotshield";
			loadout.secondary = self bot_combat_class_weapon( "glock,beretta393,tmp,usp,coltanaconda,spas12,pp2000,deserteaglegold", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "throwingknife_mp,semtex_mp", slot );
			loadout.tactical = self bot_combat_class_item( "smoke_grenade,concussion_grenade", slot );
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_lightweight";
			loadout.perk3 = "specialty_extendedmelee";
			break;

		case "knife_runner":
			loadout.primary = self bot_combat_class_weapon( "mp5k,ump45,kriss,p90,uzi,tavor", slot, false );
			loadout.primaryAtts[ 0 ] = "silencer";
			loadout.secondary = self bot_combat_class_weapon( "usp,beretta,coltanaconda,deserteagle", slot, true );
			loadout.secondaryAtts[ 0 ] = "tactical";
			loadout.equipment = self bot_combat_class_equipment( "throwingknife_mp", slot );
			loadout.tactical = "smoke_grenade";
			loadout.perk1 = "specialty_marathon";
			loadout.perk2 = "specialty_lightweight";
			loadout.perk3 = "specialty_extendedmelee";
			break;

		case "noobtuber":
			loadout.primary = self bot_combat_class_weapon( "famas,m4,scar,ak47classic,tavor,m16,fal,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = "gl";
			loadout.secondary = self bot_combat_class_weapon( "m79,at4,rpg", slot, true );
			loadout.equipment = self bot_combat_class_equipment( "semtex_mp", slot );
			loadout.tactical = "concussion_grenade";
			loadout.perk1 = "specialty_scavenger";
			loadout.perk2 = "specialty_explosivedamage";
			loadout.perk3 = "specialty_detectexplosive";
			break;

		case "one_man_army_explosives":
			loadout.primary = self bot_combat_class_weapon( "famas,m4,scar,ak47classic,tavor,m16,fal,masada,ak47", slot, false );
			loadout.primaryAtts[ 0 ] = "gl";
			loadout.secondary = "onemanarmy";
			loadout.equipment = self bot_combat_class_equipment( "claymore_mp,semtex_mp", slot );
			loadout.tactical = "concussion_grenade";
			loadout.perk1 = "specialty_onemanarmy";
			loadout.perk2 = "specialty_explosivedamage";
			loadout.perk3 = "specialty_detectexplosive";
			break;
	}

	// Copycat is intentionally a flex-only behaviour (see doKillcamStuff).
	// Leaving it on a specialist class produced a deathstreak that could never
	// activate. Preserve the slot when Painkiller is unlocked, otherwise use the
	// same neutral value as a class without an available deathstreak.
	if ( loadout.deathstreak == "specialty_copycat" )
	{
		if ( self isitemunlocked( "specialty_combathigh" ) )
		{
			loadout.deathstreak = "specialty_combathigh";
		}
		else
		{
			loadout.deathstreak = "specialty_null";
		}
	}

	return loadout;
}

/*
	sets up all classes for a bot
*/
setClasses()
{
	n = 5;
	
	if ( !self is_bot() )
	{
		n = 15;
	}
	
	rank = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) );
	
	if ( randomfloatrange( 0, 1 ) < ( ( rank / level.maxrank ) + 0.1 ) )
	{
		self.pers[ "bots" ][ "unlocks" ][ "ghillie" ] = true;
		self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = true;
	}
	
	self.pers[ "bots" ][ "personality" ].loadout_primary_used = [];
	self.pers[ "bots" ][ "personality" ].loadout_secondary_used = [];
	self.pers[ "bots" ][ "personality" ].loadout_generated_level = self BotGetLoadoutLevel();
	self.pers[ "bots" ][ "personality" ].loadout_generated_difficulty = self BotGetLoadoutDifficulty();

	for ( i = 0; i < n; i++ )
	{
		loadout = spawnstruct();
		loadout.equipment = chooseRandomPerk( "equipment" );
		loadout.perk3 = chooseRandomPerk( "perk3" );
		loadout.deathstreak = chooseRandomPerk( "perk4" );
		loadout.tactical = chooseRandomTactical();
		loadout.primary = chooseRandomPrimary( i );
		loadout.primaryAtts = chooseRandomAttachmentComboForGun( loadout.primary );
		loadout.perk1 = chooseRandomPerk( "perk1", loadout.primary, loadout.primaryAtts );
		
		if ( loadout.perk1 != "specialty_bling" )
		{
			loadout.primaryAtts[ 1 ] = "none";
		}
		
		loadout.perk2 = chooseRandomPerk( "perk2", loadout.primary, loadout.primaryAtts );
		loadout.primaryCamo = chooseRandomCamo();
		loadout.secondary = chooseRandomSecondary( loadout.perk1, i );
		loadout.secondaryAtts = chooseRandomAttachmentComboForGun( loadout.secondary );
		
		if ( loadout.perk1 != "specialty_bling" || !isdefined( self.pers[ "bots" ][ "unlocks" ][ "upgraded_specialty_bling" ] ) )
		{
			loadout.secondaryAtts[ 1 ] = "none";
		}

		loadout = self bot_apply_combat_class_loadout( i, loadout );
		if ( isdefined( level.bw_roster ) ) self maps\mp\bots\_bw_balance::choosePerk( i, loadout );
		if ( loadout.primary == "ak74u" && loadout.primaryAtts[ 0 ] == "reflex" )
			loadout.primaryAtts[ 0 ] = "xmags";
		loadout.primaryAtts = bot_iw4x_attachments( loadout.primary, loadout.primaryAtts );
		loadout.secondaryAtts = bot_iw4x_attachments( loadout.secondary, loadout.secondaryAtts );
		self BotAiWrite( "loadout", "class_slot", "generated", "slot=" + i + ",type=" + self BotGetCombatClass() +
			",primary=" + loadout.primary + ",primary_att1=" + loadout.primaryAtts[ 0 ] + ",primary_att2=" + loadout.primaryAtts[ 1 ] +
			",secondary=" + loadout.secondary + ",secondary_att1=" + loadout.secondaryAtts[ 0 ] + ",secondary_att2=" + loadout.secondaryAtts[ 1 ] +
			",equipment=" + loadout.equipment + ",tactical=" + loadout.tactical + ",perk1=" + loadout.perk1 +
			",perk2=" + loadout.perk2 + ",perk3=" + loadout.perk3 + ",deathstreak=" + loadout.deathstreak );

		if ( !getdvarint( "developer_script" ) )
		{
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "weapon", loadout.primary );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "attachment", 0, loadout.primaryAtts[ 0 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "attachment", 1, loadout.primaryAtts[ 1 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "camo", loadout.primaryCamo );
			
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "weapon", loadout.secondary );
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "attachment", 0, loadout.secondaryAtts[ 0 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "attachment", 1, loadout.secondaryAtts[ 1 ] );
			
			self setplayerdata( "customClasses", i, "perks", 0, loadout.equipment );
			self setplayerdata( "customClasses", i, "perks", 1, loadout.perk1 );
			self setplayerdata( "customClasses", i, "perks", 2, loadout.perk2 );
			self setplayerdata( "customClasses", i, "perks", 3, loadout.perk3 );
			self setplayerdata( "customClasses", i, "perks", 4, loadout.deathstreak );
			self setplayerdata( "customClasses", i, "specialGrenade", loadout.tactical );
		}
	}
}

/*
	returns if killstreak is going to have the same kill cost
*/
isColidingKillstreak( killstreaks, killstreak )
{
	ksVal = getKillsNeededForStreak( killstreak );
	
	for ( i = 0; i < killstreaks.size; i++ )
	{
		ks = killstreaks[ i ];
		
		if ( ks == "" )
		{
			continue;
		}
		
		if ( ks == "none" )
		{
			continue;
		}
		
		ksV = getKillsNeededForStreak( ks );
		
		if ( ksV <= 0 )
		{
			continue;
		}
		
		if ( ksV != ksVal )
		{
			continue;
		}
		
		return true;
	}
	
	return false;
}

/*
	bots set their killstreaks
*/
bot_loadout_allows_killstreak( streak, reasonable, allowOp )
{
	if ( reasonable && ( streak == "stealth_airstrike" || streak == "airdrop_mega" || streak == "emp" || streak == "airdrop_sentry_minigun" || streak == "airdrop" || streak == "precision_airstrike" || streak == "helicopter" ) )
	{
		return false;
	}

	return allowOp || streak != "nuke";
}

/*
	The weapon kit is independent of the difficulty lottery.
	Only the legacy mode still shares a specialist slot.
*/
bot_claim_streak_loadout( rankId, allowOp, pool )
{
	if ( !allowOp || rankId < 22 || getdvarint( "bots_skill" ) != 9 || !getdvarint( "bots_play_killstreak" ) ||
		!getdvarint( "scr_game_hardpoints" ) || getdvarint( "developer_script" ) || getdvarint( "bots_streak_chance" ) <= 0 )
		return false;

	profile = self.pers[ "bots" ][ "skill" ][ "skill9_profile" ];
	if ( !isdefined( profile ) || profile < 7 )
		return false;

	// Keep the original classes. Save this slot for an elite who chose a firearm.
	role = self BotGetCombatClass();
	if ( role == "shield_breacher" || role == "knife_runner" || role == "quickscoper" || role == "akimbo_rusher" )
		return false;

	if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
	{
		// Every eligible elite can pick this kit. An exceptional player
		// prefers it whenever the standard rank / server checks permit.
		slot = self.pers["bots"]["skill"]["band"];
		if ( slot < 7 || ( slot == 7 && randomint( 100 ) >= getdvarint( "bots_streak_chance" ) ) )
			return false;
	}
	else if ( isdefined( game[ "bw_streak_slot" ] ) || !self legacy_streak_roll( profile ) )
		return false;

	return self claim_streak_slot( pool, profile );
}

legacy_streak_roll( profile )
{
	if ( !isdefined( game[ "bw_streak_roll" ] ) )
		game[ "bw_streak_roll" ] = randomint( 100 );

	chance = getdvarint( "bots_streak_chance" );
	if ( game[ "bw_streak_roll" ] >= chance )
		return false;

	weak = 0;
	foreach ( other in level.players )
	{
		if ( other == self || !isdefined( other.pers[ "bots" ] ) || !isdefined( other.pers[ "bots" ][ "skill" ] ) )
			continue;
		skill = other.pers[ "bots" ][ "skill" ][ "skill9_profile" ];
		if ( isdefined( skill ) && skill <= 4 )
			weak++;
	}

	// More selective in evenly matched games. Keep both legacy elite rolls
	// intact, with a preference for a steady top-tier gunner when available.
	if ( profile == 7 && ( weak < 3 || game[ "bw_streak_roll" ] >= chance * 0.38 ) )
		return false;
	if ( !weak || ( weak == 1 && game[ "bw_streak_roll" ] >= chance * 0.5 ) )
		return false;

	return true;
}

claim_streak_slot( pool, profile )
{
	// Respect custom killstreak tables. No score, health, accuracy or rank changes.
	if ( getKillsNeededForStreak( "nuke" ) <= getKillsNeededForStreak( "ac130" ) )
		return false;

	foreach ( required in strtok( "harrier_airstrike,ac130,helicopter_minigun,nuke", "," ) )
	{
		found = false;
		foreach ( option in pool )
		{
			if ( option == required )
				found = true;
		}

		if ( !found || getKillsNeededForStreak( required ) <= 0 )
			return false;
	}

	if ( !isdefined( self.pers["bots"]["skill"]["band"] ) )
		game[ "bw_streak_slot" ] = self getentitynumber();
	self.pers[ "bots" ][ "streak_specialist" ] = true;
	self BotAiWrite( "personality", "streak_specialist", "selected", "profile=" + profile );
	return true;
}

setKillstreaks()
{
	rankId = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	
	allStreaks = getKillstreaks();
	
	killstreaks = [];
	killstreaks[ 0 ] = "";
	killstreaks[ 1 ] = "";
	killstreaks[ 2 ] = "";
	
	reasonable = getdvarint( "bots_loadout_reasonable" );
	allowOp = getdvarint( "bots_loadout_allow_op" );

	// Rank unlocks replace slots rather than adding duplicate rewards at the
	// same cost. A finite pool avoids retry loops with a restricted table.
	defaults = strtok( "uav,airdrop,predator_missile", "," );
	if ( reasonable )
		defaults[ 1 ] = "counter_uav";

	thresholds = [];
	thresholds[ 0 ] = 10;
	thresholds[ 1 ] = 15;
	thresholds[ 2 ] = 22;
	for ( i = 0; i < 3; i++ )
	{
		if ( rankId < thresholds[ i ] )
			killstreaks[ i ] = defaults[ i ];
	}

	if ( self bot_claim_streak_loadout( rankId, allowOp, allStreaks ) )
	{
		killstreaks[ 0 ] = "harrier_airstrike";
		killstreaks[ 1 ] = "helicopter_minigun";
		if ( rankId >= 38 && randomint( 100 ) < 38 )
			killstreaks[ 1 ] = "ac130";
		killstreaks[ 2 ] = "nuke";
	}
	else
	{
		for ( i = 0; i < 3; i++ )
		{
			if ( killstreaks[ i ] != "" )
				continue;

			choices = [];
			foreach ( streak in allStreaks )
			{
				if ( !bot_loadout_allows_killstreak( streak, reasonable, allowOp ) || getKillsNeededForStreak( streak ) <= 0 )
					continue;
				if ( !isColidingKillstreak( killstreaks, streak ) )
					choices[ choices.size ] = streak;
			}

			if ( choices.size )
				killstreaks[ i ] = random( choices );
			else
				killstreaks[ i ] = "none";
		}
	}

	self BotAiWrite( "loadout", "rewards", "selected", "rank=" + rankId + ",specialist=" + self BotStreakSpecialist() + ",first=" + killstreaks[ 0 ] + ",second=" + killstreaks[ 1 ] + ",third=" + killstreaks[ 2 ] );

	if ( !getdvarint( "developer_script" ) )
	{
		self setplayerdata( "killstreaks", 0, killstreaks[ 0 ] );
		self setplayerdata( "killstreaks", 1, killstreaks[ 1 ] );
		self setplayerdata( "killstreaks", 2, killstreaks[ 2 ] );
	}
}

/*
	The callback for when the bot gets killed.
*/
onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration )
{
	self.killerlocation = undefined;
	self.lastkiller = undefined;
	attackerId = -1;

	if ( isdefined( eAttacker ) && isplayer( eAttacker ) )
	{
		attackerId = eAttacker getentitynumber();
	}

	self BotAiWrite( "lifecycle", "death", sMeansOfDeath, "attacker=" + attackerId + ",weapon=" + sWeapon + ",hitloc=" + sHitLoc );

	if ( !isdefined( self ) || !isdefined( self.team ) )
	{
		return;
	}
	
	if ( sMeansOfDeath == "MOD_FALLING" || sMeansOfDeath == "MOD_SUICIDE" )
	{
		return;
	}
	
	if ( iDamage <= 0 )
	{
		return;
	}
	
	if ( !isdefined( eAttacker ) || !isdefined( eAttacker.team ) )
	{
		return;
	}
	
	if ( eAttacker == self )
	{
		return;
	}
	
	if ( level.teambased && eAttacker.team == self.team )
	{
		return;
	}
	
	self BotRememberLifeResult();
	if ( isdefined( level.bw_roster ) && isplayer( eAttacker ) && !isdefined( self.switching_teams ) )
		self maps\mp\bots\_bw_turnover::afterDeath();

	if ( !isdefined( eInflictor ) || eInflictor.classname != "player" )
	{
		return;
	}

	if ( !isalive( eAttacker ) )
	{
		return;
	}
	
	self.killerlocation = self bot_damage_bearing( eAttacker, vDir );
	self.lastkiller = eAttacker;
	self.pers[ "bots" ][ "route_epoch" ]++;
	self MarkWaypointDanger( self.team, self.origin, 30000, self.killerlocation );
}

/*
	Use the observed contact or the direction of incoming fire. The indicator
	does not reveal the range or floor of an unseen attacker.
*/
bot_damage_bearing( attacker, direction )
{
	if ( isdefined( self.bot ) && isdefined( self.bot.target ) && self.bot.target.entity == attacker &&
		self.bot.target.no_trace_time < 750 )
		return BotContactEstimate( self.bot.target );
	if ( !isdefined( direction ) )
		return self.origin;
	flat = ( direction[ 0 ], direction[ 1 ], 0 );
	if ( lengthsquared( flat ) < 0.001 )
		return self.origin;

	incoming = vectornormalize( flat ) * randomintrange( 285, 570 );
	return BotUncertainPoint( self.origin - incoming, 64 );
}

/*
	The callback for when the bot gets damaged.
*/
onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset )
{
	if ( !isdefined( self ) || !isdefined( self.team ) )
	{
		return;
	}
	
	if ( !isalive( self ) )
	{
		return;
	}
	
	if ( sMeansOfDeath == "MOD_FALLING" || sMeansOfDeath == "MOD_SUICIDE" )
	{
		return;
	}
	
	if ( iDamage <= 0 )
	{
		return;
	}
	
	if ( !isdefined( eAttacker ) || !isdefined( eAttacker.team ) )
	{
		return;
	}
	
	if ( eAttacker == self )
	{
		return;
	}
	
	if ( level.teambased && eAttacker.team == self.team )
	{
		return;
	}
	
	if ( !isdefined( eInflictor ) || eInflictor.classname != "player" )
	{
		return;
	}
	
	if ( !isalive( eAttacker ) )
	{
		return;
	}

	if ( self BotAiRateAllowed( "damage", 500 ) )
	{
		self BotAiWrite( "combat", "damage", sMeansOfDeath, "attacker=" + eAttacker getentitynumber() + ",damage=" + iDamage + ",weapon=" + sWeapon );
	}

	bearing = self bot_damage_bearing( eAttacker, vDir );
	if ( !isdefined( self.bot.damage_cue_at ) || gettime() > self.bot.damage_cue_at + 500 )
	{
		self.bot.damage_cue_at = gettime();
		self BotRememberCue( bearing, "impact", 4 );
		if ( !issubstr( sWeapon, "_silencer" ) && !issubstr( sWeapon, "_silenced" ) )
			self bot_cry_for_help( bearing );
	}

	if ( !isdefined( self.bot_danger_update_time ) || gettime() - self.bot_danger_update_time > 2000 )
	{
		self.bot_danger_update_time = gettime();
		self MarkWaypointDanger( self.team, self.origin, 12000, bearing );
	}

	// A shield breacher caught during a sidearm, grenade or knife opening should
	// immediately protect themselves again instead of waiting up to four seconds
	// for the ordinary weapon-selection interval.
	if ( getdvarint( "bots_play_combat_classes" ) && self BotCombatClassIs( "shield_breacher" ) &&
		self maps\mp\bots\_bw_secondary::hasShield() && !maps\mp\bots\_bw_secondary::shield( self getcurrentweapon() ) )
	{
		self.bot.shield_guard_until = gettime() + 2600;
		self notify( "bot_force_check_switch" );

		if ( self BotAiRateAllowed( "shield_guard", 750 ) )
		{
			self BotAiWrite( "combat", "shield", "guard", "attacker=" + eAttacker getentitynumber() + ",damage=" + iDamage );
		}
	}

	self.bot.peek_force_switch = true;
	
	self setAttacker( eAttacker );
}

/*
	When the bot gets attacked, have the bot ask for help from teammates.
*/
bot_cry_for_help( bearing )
{
	if ( !level.teambased )
	{
		return;
	}
	
	theTime = gettime();
	
	if ( isdefined( self.help_time ) && theTime - self.help_time < 1000 )
	{
		return;
	}
	
	self.help_time = theTime;
	
	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];
		
		if ( !player is_bot() )
		{
			continue;
		}
		
		if ( !isdefined( player.team ) )
		{
			continue;
		}
		
		if ( !isalive( player ) )
		{
			continue;
		}
		
		if ( player == self )
		{
			continue;
		}
		
		if ( player.team != self.team )
		{
			continue;
		}
		
		dist = player.pers[ "bots" ][ "skill" ][ "help_dist" ];
		dist *= dist;
		
		if ( distancesquared( self.origin, player.origin ) > dist )
		{
			continue;
		}
		
		helpChance = 30 + int( player BotGetDecisionFactor() * 25 ) + int( player BotGetPersonalityValue( "teamwork" ) * 0.35 );

		if ( helpChance > 92 )
		{
			helpChance = 92;
		}

		if ( randomint( 100 ) < helpChance )
		{
			if ( player BotPersonalityCriticalObjective() || player hasThreat() )
				continue;

			player BotRememberCue( BotUncertainPoint( bearing, 150 ), "team", 1 );
			
			if ( randomint( 100 ) > 70 )
			{
				break;
			}
		}
	}
}

/*
	watches when the bot enters a killcam
*/
onKillcam()
{
	level endon( "game_ended" );
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "begin_killcam" );
		
		if ( !level.gameEnded && !level.showingFinalKillcam )
			self thread doKillcamStuff();
	}
}

/*
	bots use copy cat and skip killcams
*/
doKillcamStuff()
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	
	self BotNotifyBotEvent( "killcam", "start" );
	
	wait 0.5 + randomint( 3 );
	
	canCopycat = !getdvarint( "bots_play_combat_classes" ) || self BotCombatClassIs( "flex_player" );

	if ( canCopycat && randomint( 100 ) > 25 )
	{
		self.bot_copycat_pending = true;
		self notify( "use_copycat" );
	}
	
	wait 0.1;
	
	self notify( "abort_killcam" );
	
	self BotNotifyBotEvent( "killcam", "stop" );
}

/*
	Selects a class for the bot.
*/
bot_apply_combat_class_behavior()
{
	combatClass = self BotGetCombatClass();

	if ( combatClass == "quickscoper" )
	{
		self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = true;
	}
	else if ( combatClass == "overwatch_sniper" || combatClass == "counter_sniper" )
	{
		self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = false;
	}

	switch ( combatClass )
	{
		case "knife_runner":
			self.pers[ "bots" ][ "behavior" ][ "camp" ] = 0;
			self.pers[ "bots" ][ "behavior" ][ "initswitch" ] = 100;
			self.pers[ "bots" ][ "behavior" ][ "switch" ] = 18;
			break;

		case "shotgun_breacher":
		case "akimbo_rusher":
			self.pers[ "bots" ][ "behavior" ][ "camp" ] = 2;
			self.pers[ "bots" ][ "behavior" ][ "initswitch" ] = 60;
			self.pers[ "bots" ][ "behavior" ][ "switch" ] = 12;
			break;

		case "overwatch_sniper":
		case "spawn_controller":
			self.pers[ "bots" ][ "behavior" ][ "camp" ] = 75;
			self.pers[ "bots" ][ "behavior" ][ "switch" ] = 1;
			break;

		case "lmg_suppressor":
			self.pers[ "bots" ][ "behavior" ][ "camp" ] = 55;
			self.pers[ "bots" ][ "behavior" ][ "switch" ] = 1;
			break;

		case "objective_bodyguard":
		case "bait_and_trade":
			self.pers[ "bots" ][ "behavior" ][ "follow" ] = 90;
			break;

		case "retake_specialist":
		case "bomb_technician":
			self.pers[ "bots" ][ "behavior" ][ "camp" ] = 4;
			break;

		case "combat_engineer":
		case "tactical_grenadier":
		case "noobtuber":
		case "one_man_army_explosives":
			self.pers[ "bots" ][ "behavior" ][ "nade" ] = 90;
			break;
	}
}

classWatch()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		while ( !isdefined( self.pers[ "team" ] ) || !allowClassChoiceUtil() )
		{
			wait .05;
		}
		
		wait 0.5;

		classChanged = self BotFinalizeCombatClass();

		if ( classChanged )
		{
			self setClasses();
		}

		self bot_apply_combat_class_behavior();
		
		if ( !isvalidclass( self.class ) || !isdefined( self.bot_change_class ) )
		{
			self notify( "menuresponse", game[ "menu_changeclass" ], self chooseRandomClass() );
		}
		
		self.bot_change_class = true;
		
		while ( isdefined( self.pers[ "team" ] ) && isvalidclass( self.class ) && isdefined( self.bot_change_class ) )
		{
			wait .05;
		}
	}
}

/*
	Chooses a random class
*/
bot_get_class_secondary( class )
{
	classNum = maps\mp\gametypes\_class::getclassindex( class );

	if ( issubstr( class, "custom" ) )
	{
		return maps\mp\gametypes\_class::cac_getweapon( classNum, 1 );
	}

	return maps\mp\gametypes\_class::table_getweapon( level.classtablename, classNum, 1 );
}

bot_get_anti_air_class_choices( classes )
{
	choices = [];

	for ( i = 0; i < classes.size; i++ )
	{
		secondary = self bot_get_class_secondary( classes[ i ] );

		if ( issubstr( secondary, "stinger" ) || issubstr( secondary, "at4" ) || issubstr( secondary, "javelin" ) )
		{
			choices[ choices.size ] = classes[ i ];
		}
	}

	return choices;
}

/*
	Finds one of this bot's existing classes with a real anti-air secondary. Class
	contents are never rewritten. Role-compatible custom classes take precedence;
	stock classes are only a fallback when none of the five custom slots has AA.
*/
chooseAntiAirClass()
{
	classes = [];
	classes[ classes.size ] = "custom1";
	classes[ classes.size ] = "custom2";
	classes[ classes.size ] = "custom3";
	classes[ classes.size ] = "custom4";
	classes[ classes.size ] = "custom5";
	choices = self bot_get_anti_air_class_choices( classes );

	if ( !choices.size )
	{
		classes = [];
		classes[ classes.size ] = "class0";
		classes[ classes.size ] = "class1";
		classes[ classes.size ] = "class2";
		classes[ classes.size ] = "class3";
		classes[ classes.size ] = "class4";
		choices = self bot_get_anti_air_class_choices( classes );
	}

	if ( !choices.size )
	{
		return "";
	}

	return choices[ ( self.bot.route_seed + self getentitynumber() ) % choices.size ];
}

chooseRandomClass()
{
	reasonable = getdvarint( "bots_loadout_reasonable" );
	class = "";
	rank = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;

	if ( getdvarint( "bots_play_adaptive_loadouts" ) && isdefined( self.bot_aa_class_assigned ) && gettime() < self.bot_aa_class_until )
	{
		class = self chooseAntiAirClass();

		if ( class != "" )
		{
			self BotDecisionLog( "air_attack", "class", class );
			return class;
		}
	}

	if ( rank >= 4 && getdvarint( "bots_play_combat_classes" ) && self.pers[ "bots" ][ "personality" ].class_finalized )
	{
		return "custom" + ( randomint( 5 ) + 1 );
	}
	
	if ( rank < 4 || ( randomint( 100 ) < 2 && !reasonable ) )
	{
		while ( class == "" )
		{
			switch ( randomint( 5 ) )
			{
				case 0:
					class = "class0";
					break;
					
				case 1:
					class = "class1";
					break;
					
				case 2:
					class = "class2";
					break;
					
				case 3:
					if ( rank >= 2 )
					{
						class = "class3";
					}
					
					break;
					
				case 4:
					if ( rank >= 3 )
					{
						class = "class4";
					}
					
					break;
			}
		}
	}
	else
	{
		class = "custom" + ( randomint( 5 ) + 1 );
	}
	
	return class;
}

/*
	Makes sure the bot is on a team.
*/
teamWatch()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		while ( !isdefined( self.pers[ "team" ] ) || !allowTeamChoiceUtil() )
		{
			wait .05;
		}
		
		wait 0.1;
		
		if ( self.team != "axis" && self.team != "allies" )
		{
			side = getdvar( "bots_team" );
			if ( isdefined( self.bwl_nextTeam ) && side == "autoassign" )
			{
				side = self.bwl_nextTeam;
				self.bwl_nextTeam = undefined;
			}
			self notify( "menuresponse", game[ "menu_team" ], side );
		}
		
		while ( isdefined( self.pers[ "team" ] ) )
		{
			wait .05;
		}
	}
}

/*
	Updates the bot's difficulty variables.
*/
bot_apply_aim_skill( base, aimTime, initReactTime, reactionTime, semiTime, shootAfterTime, aimOffsetTime, aimOffsetAmount, boneUpdateInterval, bones )
{
	self.pers[ "bots" ][ "skill" ][ "base" ] = base;
	self.pers[ "bots" ][ "skill" ][ "aim_time" ] = aimTime;
	self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = initReactTime;
	self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = reactionTime;
	self.pers[ "bots" ][ "skill" ][ "semi_time" ] = semiTime;
	self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = shootAfterTime;
	self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = aimOffsetTime;
	self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = aimOffsetAmount;
	self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = boneUpdateInterval;
	self.pers[ "bots" ][ "skill" ][ "bones" ] = bones;
}

bot_apply_awareness_skill( noTraceAdsTime, noTraceLookTime, rememberTime, fov, distMax, distStart, spawnTime, helpDist )
{
	self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = noTraceAdsTime;
	self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = noTraceLookTime;
	self.pers[ "bots" ][ "skill" ][ "remember_time" ] = rememberTime;
	self.pers[ "bots" ][ "skill" ][ "fov" ] = fov;
	self.pers[ "bots" ][ "skill" ][ "dist_max" ] = distMax;
	self.pers[ "bots" ][ "skill" ][ "dist_start" ] = distStart;
	self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = spawnTime;
	self.pers[ "bots" ][ "skill" ][ "help_dist" ] = helpDist;
	self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
	self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
}

bot_apply_behavior_skill( strafe, nade, sprint, crouch, jump, randomPersonality )
{
	self.pers[ "bots" ][ "behavior" ][ "strafe" ] = strafe;
	self.pers[ "bots" ][ "behavior" ][ "nade" ] = nade;
	self.pers[ "bots" ][ "behavior" ][ "sprint" ] = sprint;

	if ( randomPersonality )
	{
		self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
		self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
	}
	else
	{
		self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
		self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
	}

	self.pers[ "bots" ][ "behavior" ][ "crouch" ] = crouch;
	self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
	self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
	self.pers[ "bots" ][ "behavior" ][ "jump" ] = jump;
}

bot_apply_skill_profile( skill, randomPersonality )
{
	switch ( skill )
	{
		case 1:
			self bot_apply_aim_skill( 1, 0.65, 1500, 1000, 0.9, 1, 1.5, 4, 1.6, "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri" );
			self bot_apply_awareness_skill( 500, 600, 750, 0.7, 2500, 1000, 0.75, 0 );
			self bot_apply_behavior_skill( 0, 10, 30, 20, 0, randomPersonality );
			break;

		case 2:
			self bot_apply_aim_skill( 2, 0.58, 1050, 850, 0.75, 0.75, 1, 3, 1.35, "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head" );
			self bot_apply_awareness_skill( 1000, 1250, 1500, 0.65, 3000, 1500, 0.65, 500 );
			self bot_apply_behavior_skill( 10, 15, 45, 15, 10, randomPersonality );
			break;

		case 3:
			self bot_apply_aim_skill( 3, 0.46, 800, 550, 0.65, 0.65, 0.75, 2.5, 1.15, "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head" );
			self bot_apply_awareness_skill( 1000, 1500, 2000, 0.6, 4000, 2250, 0.5, 750 );
			self bot_apply_behavior_skill( 20, 20, 50, 10, 25, randomPersonality );
			break;

		case 4:
			self bot_apply_aim_skill( 4, 0.38, 650, 450, 0.5, 0.5, 0.5, 2, 0.95, "j_spineupper,j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head,j_head" );
			self bot_apply_awareness_skill( 1500, 2000, 3000, 0.55, 5000, 3350, 0.35, 1000 );
			self bot_apply_behavior_skill( 30, 25, 55, 10, 35, randomPersonality );
			break;

		case 5:
			self bot_apply_aim_skill( 5, 0.31, 500, 340, 0.4, 0.35, 0.35, 1.5, 0.8, "j_spineupper,j_spineupper,j_head,j_head" );
			self bot_apply_awareness_skill( 2500, 3000, 4000, 0.5, 7500, 5000, 0.25, 1500 );
			self bot_apply_behavior_skill( 40, 35, 60, 10, 50, randomPersonality );
			break;

		case 6:
			self bot_apply_aim_skill( 6, 0.25, 300, 210, 0.25, 0.25, 0.25, 1, 0.65, "j_spineupper,j_spineupper,j_head,j_head" );
			self bot_apply_awareness_skill( 2500, 4000, 5000, 0.45, 10000, 7500, 0.2, 2000 );
			self bot_apply_behavior_skill( 50, 45, 65, 10, 75, randomPersonality );
			break;

		case 7:
			self bot_apply_aim_skill( 7, 0.2, 180, 120, 0.1, 0, 0, 0, 0.55, "j_spineupper,j_head,j_head" );
			self bot_apply_awareness_skill( 2500, 4000, 7500, 0.4, 15000, 10000, 0.05, 3000 );
			self bot_apply_behavior_skill( 65, 65, 70, 5, 90, randomPersonality );
			break;
	}
}

/*
	Recreates the original bots_skill 9 lottery without duplicating all seventeen
	old switch cases. The roll weights and every aim/awareness/behavior value are
	kept exactly as in the legacy script; modern personalities still provide the
	human variation around these difficulty limits.
*/
bot_apply_legacy_skill9_profile( roll )
{
	if ( roll == 0 )
	{
		profile = 1;
	}
	else if ( roll == 1 )
	{
		profile = 2;
	}
	else if ( roll == 2 )
	{
		profile = 3;
	}
	else if ( roll <= 4 )
	{
		profile = 4;
	}
	else if ( roll <= 7 )
	{
		profile = 5;
	}
	else if ( roll <= 13 )
	{
		profile = 6;
	}
	else if ( roll == 14 )
	{
		profile = 7;
	}
	else
	{
		profile = 8;
	}

	switch ( profile )
	{
		case 1:
			self bot_apply_aim_skill( 1, 0.6, 1500, 1000, 0.9, 1, 1.5, 4, 2, "j_spineupper,j_ankle_le,j_ankle_ri" );
			self bot_apply_awareness_skill( 500, 600, 750, 0.7, 2500, 1000, 0.75, 0 );
			self bot_apply_behavior_skill( 0, 10, 30, 20, 0, true );
			break;

		case 2:
			self bot_apply_aim_skill( 2, 0.55, 1000, 800, 0.75, 0.75, 1, 3, 1.5, "j_spineupper,j_ankle_le,j_ankle_ri,j_head" );
			self bot_apply_awareness_skill( 1000, 1250, 1500, 0.65, 3000, 1500, 0.65, 500 );
			self bot_apply_behavior_skill( 10, 15, 45, 15, 10, true );
			break;

		case 3:
			self bot_apply_aim_skill( 3, 0.4, 750, 500, 0.65, 0.65, 0.75, 2.5, 1, "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head" );
			self bot_apply_awareness_skill( 1000, 1500, 2000, 0.6, 4000, 2250, 0.5, 750 );
			self bot_apply_behavior_skill( 20, 20, 50, 10, 25, true );
			break;

		case 4:
			self bot_apply_aim_skill( 4, 0.3, 600, 400, 0.5, 0.5, 0.5, 2, 0.75, "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head,j_head" );
			self bot_apply_awareness_skill( 1500, 2000, 3000, 0.55, 5000, 3350, 0.35, 1000 );
			self bot_apply_behavior_skill( 30, 25, 55, 10, 35, true );
			break;

		case 5:
			self bot_apply_aim_skill( 5, 0.25, 500, 300, 0.4, 0.35, 0.35, 1.5, 0.5, "j_spineupper,j_head" );
			self bot_apply_awareness_skill( 2500, 3000, 4000, 0.5, 7500, 5000, 0.25, 1500 );
			self bot_apply_behavior_skill( 40, 35, 60, 10, 50, true );
			break;

		case 6:
			self bot_apply_aim_skill( 6, 0.2, 250, 150, 0.25, 0.25, 0.25, 1, 0.25, "j_spineupper,j_head,j_head" );
			self bot_apply_awareness_skill( 2500, 4000, 5000, 0.45, 10000, 7500, 0.2, 2000 );
			self bot_apply_behavior_skill( 50, 45, 65, 10, 75, true );
			break;

		case 7:
			self bot_apply_aim_skill( 7, 0.1, 100, 50, 0.1, 0, 0, 0, 0.05, "j_head" );
			self bot_apply_awareness_skill( 2500, 4000, 7500, 0.4, 15000, 10000, 0.05, 3000 );
			self bot_apply_behavior_skill( 65, 65, 70, 5, 90, true );
			break;

		case 8:
			self bot_apply_aim_skill( 7, 0.05, 50, 25, 0.1, 0, 0, 0, 0.05, "j_head" );
			self bot_apply_awareness_skill( 2500, 4000, 7500, 0.4, 15000, 10000, 0.05, 3000 );
			self bot_apply_behavior_skill( 65, 65, 70, 5, 90, true );
			break;
	}

	self.pers[ "bots" ][ "skill" ][ "skill9_roll" ] = roll;
	self.pers[ "bots" ][ "skill" ][ "skill9_profile" ] = profile;
}

/*
	Updates the bot's difficulty variables.
*/
difficulty()
{
	self endon( "disconnect" );

	for ( ;; )
	{
		if ( getdvarint( "bots_skill" ) != 9 )
		{
			self bot_apply_skill_profile( self.pers[ "bots" ][ "skill" ][ "base" ], false );
		}

		self bot_apply_combat_class_behavior();

		wait 5;
	}
}

/*
	Sets the bot difficulty.
*/
set_diff()
{
	rankVar = getdvarint( "bots_skill" );

	switch ( rankVar )
	{
		case 0:
			self.pers[ "bots" ][ "skill" ][ "base" ] = Round( random_normal_distribution( 3.5, 1.75, 1, 7 ) );
			break;

		case 8:
			break;

		case 9:
			if ( isdefined( level.bw_roster ) && maps\mp\bots\_bw_balance::enabled() )
			{
				self maps\mp\bots\_bw_balance::assign();
				break;
			}
			roll = randomint( 17 );
			self bot_apply_legacy_skill9_profile( roll );

			break;

		default:
			self.pers[ "bots" ][ "skill" ][ "base" ] = rankVar;
			break;
	}
}

/*
	Allows the bot to spawn when force respawn is disabled
	Watches when the bot dies
*/
onDeath()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "death" );
		
		self.wantsafespawn = true;
	}
}

/*
	Watches when the bot is given a loadout
*/
onGiveLoadout_loop()
{
	class = self.class;
	loadoutContext = "combat_class";

	if ( isdefined( self.bot_oma_class ) )
	{
		class = self.bot_oma_class;
		loadoutContext = "one_man_army";
	}
	else if ( isdefined( self.bot_copycat_pending ) )
	{
		loadoutContext = "copycat";
	}
	else if ( getdvarint( "bots_play_adaptive_loadouts" ) && isdefined( self.bot_aa_class_assigned ) && gettime() < self.bot_aa_class_until )
	{
		loadoutContext = "anti_air";
	}
	else if ( !issubstr( class, "custom" ) )
	{
		loadoutContext = "default";
	}

	if ( allowClassChoiceUtil() )
	{
		self botGiveLoadout( self.team, class, !isdefined( self.bot_oma_class ) );
		self BotAiWrite( "loadout", "combat_class", "given", "type=" + self BotGetCombatClass() + ",class=" + class +
			",primary=" + self.loadoutprimary + ",secondary=" + self.loadoutsecondary +
			",primary_full=" + self.primaryweapon + ",secondary_full=" + self.secondaryweapon +
			",context=" + loadoutContext + ",level=" + self BotGetLoadoutLevel() + ",difficulty=" + self BotGetLoadoutDifficulty() );
	}

	self.bot_oma_class = undefined;
	self.bot_copycat_pending = undefined;
}

/*
	Watches when the bot is given a loadout
*/
onGiveLoadout()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "giveLoadout" );
		
		self onGiveLoadout_loop();
	}
}

/*
	When the bot spawns.
*/
onSpawned()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "spawned_player" );

		p = self.pers[ "bots" ][ "personality" ];

		if ( getdvarint( "bots_play_combat_classes" ) &&
			( !isdefined( p.loadout_generated_level ) || p.loadout_generated_level != self BotGetLoadoutLevel() ||
			!isdefined( p.loadout_generated_difficulty ) || p.loadout_generated_difficulty != self BotGetLoadoutDifficulty() ) )
		{
			self setClasses();
			self.bot_change_class = undefined;
			self BotAiWrite( "loadout", "progression", "refreshed", "level=" + self BotGetLoadoutLevel() +
				",difficulty=" + self BotGetLoadoutDifficulty() );
		}

		if ( randomint( 100 ) <= self.pers[ "bots" ][ "behavior" ][ "class" ] )
		{
			self.bot_change_class = undefined;
		}

		self.bot_lock_goal = false;
		self.bot.dom_spawnkill_active = false;
		self.bot_oma_class = undefined;
		self.help_time = undefined;
		self.bot_was_follow_script_update = undefined;

		if ( isdefined( self.bot_aa_class_assigned ) && gettime() >= self.bot_aa_class_until )
		{
			self.bot_aa_class_assigned = undefined;
			self.bot_change_class = undefined;
		}
		
		if ( getdvarint( "bots_play_obj" ) )
		{
			self thread bot_dom_cap_think();
		}
	}
}

/*
	When the bot spawned, after the difficulty wait. Start the logic for the bot.
*/
onBotSpawned()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	for ( ;; )
	{
		self waittill( "bot_spawned" );
		
		self thread start_bot_threads();
	}
}

/*
	Expires leases that completed naturally so telemetry and later arbitration see
	a clean state even when the owning behavior has no explicit completion event.
*/
bot_intent_watch()
{
	self endon( "death" );
	self endon( "disconnect" );

	for ( ;; )
	{
		wait 0.25;

		if ( isdefined( self.bot.intent_name ) && self.bot.intent_name != "none" && self.bot.intent_until <= gettime() )
		{
			action = self.bot.intent_name;
			self BotReleaseAction( action, "expired" );
		}
	}
}

/*
	Starts all the bot thinking
*/
start_bot_threads()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "death" );
	
	gameflagwait( "prematch_done" );
	self thread bot_intent_watch();
	
	// inventory usage
	if ( getdvarint( "bots_play_killstreak" ) )
	{
		self thread bot_killstreak_think();
	}
	
	self thread bot_weapon_think();
	self thread doReloadCancel();
	self thread bot_reload_emergency_swap();
	self thread bot_perk_think();
	
	// script targeting
	if ( getdvarint( "bots_play_target_other" ) )
	{
		self thread bot_target_vehicle();
		self thread bot_equipment_kill_think();
		self thread bot_turret_think();
	}

	if ( getdvarint( "bots_play_turrets" ) )
	{
		self thread bot_use_stationary_turret();
	}
	
	// airdrop
	if ( getdvarint( "bots_play_take_carepackages" ) )
	{
		self thread bot_crate_think();
	}
	
	// awareness
	self thread bot_revenge_think();
	self thread bot_uav_think();
	self thread bot_listen_to_steps();
	self thread follow_target();

	if ( getdvarint( "bots_play_airstreak_avoidance" ) )
	{
		self thread bot_air_streak_avoidance();
	}
	
	// camp and follow
	if ( getdvarint( "bots_play_camp" ) )
	{
		self thread bot_think_follow();
		self thread bot_think_camp();
	}
	
	// nades
	if ( getdvarint( "bots_play_nade" ) )
	{
		self thread bot_jav_loc_think();
		self thread bot_use_tube_think();
		self thread bot_use_grenade_think();
		self thread bot_use_equipment_think();
		self thread bot_watch_riot_weapons();
		self thread bot_watch_think_mw2(); // bots play mw2
	}
	
	// obj
	if ( getdvarint( "bots_play_obj" ) )
	{
		self thread bot_dom_def_think();
		self thread bot_dom_spawn_kill_think();
		
		self thread bot_hq();
		
		self thread bot_cap();
		
		self thread bot_sab();
		
		self thread bot_sd_defenders();
		self thread bot_sd_attackers();
		
		self thread bot_dem_attackers();
		self thread bot_dem_defenders();
		
		self thread bot_gtnw();
		self thread bot_oneflag();
		self thread bot_arena();
		self thread bot_vip();
	}
	
	self thread bot_think_revive();
}

/*
	Increments the number of bots approching the obj, decrements when needed
	Used for preventing too many bots going to one obj, or unreachable objs
*/
bot_inc_bots( obj, unreach )
{
	level endon( "game_ended" );
	
	if ( !isdefined( obj ) )
	{
		return;
	}
	
	if ( !isdefined( obj.bots ) )
	{
		obj.bots = 0;
	}
	
	obj.bots++;
	
	ret = self waittill_any_return( "death", "disconnect", "bad_path", "goal", "new_goal" );
	
	if ( isdefined( obj ) && ( ret != "bad_path" || !isdefined( unreach ) ) )
	{
		obj.bots--;
	}
}

/*
	Watches when the bot is touching the obj and calls 'goal'
*/
bots_watch_touch_obj( obj )
{
	self endon ( "death" );
	self endon ( "disconnect" );
	self endon ( "bad_path" );
	self endon ( "goal" );
	self endon ( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( obj ) )
		{
			self notify( "bad_path" );
			return;
		}
		
		if ( self istouching( obj ) )
		{
			self notify( "goal" );
			return;
		}
	}
}

// The HUD can mark the carrier, but it is not a continuous sighting.
// A cached, imprecise route estimate never feeds a firing solution.
bot_carrier_report( obj, carrier )
{
	if ( !isdefined( carrier ) )
		return undefined;
	if ( carrier.team == self.team )
		return carrier.origin;

	if ( isdefined( self.bot.target ) && self.bot.target.entity == carrier && self.bot.target.no_trace_time < 1200 )
		return BotContactEstimate( self.bot.target );

	now = gettime();
	if ( isdefined( self.bot.carrier_id ) && self.bot.carrier_id == carrier getentitynumber() && self.bot.carrier_refresh > now )
		return self.bot.carrier_report;

	if ( isdefined( self.bot.blinded ) || !isdefined( obj.visibleteam ) || obj.visibleteam != "any" )
		return undefined;
	if ( carrier _hasperk( "specialty_coldblooded" ) || self isemped() )
		return undefined;

	self.bot.carrier_id = carrier getentitynumber();
	self.bot.carrier_refresh = now + randomintrange( 1600, 2850 );
	self.bot.carrier_report = BotInvestigationPoint( BotUncertainPoint( carrier.origin, 185 ) );
	return self.bot.carrier_report;
}

/*
	Watches while the obj is being carried, calls 'goal' when complete
*/
bot_escort_obj( obj, carrier, side )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	last = undefined;
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( obj ) )
		{
			break;
		}
		
		if ( !isdefined( obj.carrier ) || carrier != obj.carrier )
		{
			break;
		}

		// Keep following the carrier instead of walking only to the position they
		// occupied when this escort decision was first made.
		estimate = self bot_carrier_report( obj, carrier );
		if ( !isdefined( estimate ) )
			break;

		if ( isdefined( side ) && carrier.team == self.team )
		{
			if ( isdefined( last ) && distancesquared( last, carrier.origin ) < 220 * 220 )
				continue;
			last = carrier.origin;
			wing = bot_escort_point( carrier, side );
			if ( isdefined( wing ) )
			{
				estimate = wing;
				self.bot.script_goal_dist = 85;
			}
			else
				self.bot.script_goal_dist = 225;
		}
		if ( isdefined( self.bot.script_goal ) && distancesquared( self.bot.script_goal, estimate ) > 286 * 286 )
		{
			self.bot.script_goal = estimate;
			self notify( "new_goal_internal" );
		}
	}

	self notify( "goal" );
}

/*
	Keeps a moving teammate goal fresh without restarting the outer mode logic.
*/
bot_follow_player( player )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );

	for ( ;; )
	{
		wait 0.5;

		if ( !isdefined( player ) || !isalive( player ) )
		{
			break;
		}

		if ( isdefined( self.bot.script_goal ) && distancesquared( self.bot.script_goal, player.origin ) > 384 * 384 )
		{
			self.bot.script_goal = player.origin;
			self notify( "new_goal_internal" );
		}
	}
	
	self notify( "goal" );
}

/*
	Watches while the obj is not being carried, calls 'goal' when complete
*/
bot_get_obj( obj )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	initial = obj.curorigin;
	for ( ;; )
	{
		wait 0.2;
		if ( !isdefined( obj ) || isdefined( obj.carrier ) )
			break;
		// An ally can return a loose flag without becoming its carrier.
		// Release the other runners instead of chasing its former location.
		if ( isdefined( initial ) && isdefined( obj.curorigin ) && distancesquared( initial, obj.curorigin ) > 60 * 60 )
			break;
	}

	self notify( "goal" );
}

/*
	bots will defend their site from a planter/defuser
*/
bot_defend_site( site )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !self bot_suspects_use( site ) )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
}

// The S&D plant flag stays set after a defuse. The use trigger is moved
// out of play before the round finishes. Never chase the hidden trigger.
bot_sd_finished()
{
	return level.gametype == "sd" && ( ( isdefined( level.bombdefused ) && level.bombdefused ) ||
		( isdefined( level.bombexploded ) && level.bombexploded ) );
}

bot_bomb_in_play( site )
{
	if ( !isdefined( site ) || !isdefined( site.trigger ) || bot_sd_finished() )
		return false;
	return !isdefined( site.curorigin ) || abs( site.curorigin[2] - site.trigger.origin[2] ) < 256;
}

/*
	Bots will go plant the bomb
*/
bot_go_plant( plant )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		// Slow polling at range, then react while still inside the trigger.
		if ( distancesquared( self.origin, plant.trigger.origin ) < 300 * 300 )
			wait 0.1;
		else
			wait 0.45;

		if ( level.bombplanted || !bot_bomb_in_play( plant ) )
		{
			break;
		}

		if ( self istouching( plant.trigger ) )
		{
			break;
		}
	}
	
	if ( level.bombplanted || !bot_bomb_in_play( plant ) )
	{
		self notify( "bad_path" );
	}
	else
	{
		self notify( "goal" );
	}
}

/*
	Bots will go defuse the bomb
*/
bot_go_defuse( plant )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		// Slow polling at range, then react while still inside the trigger.
		if ( distancesquared( self.origin, plant.trigger.origin ) < 300 * 300 )
			wait 0.1;
		else
			wait 0.45;

		if ( !level.bombplanted || !bot_bomb_in_play( plant ) )
		{
			break;
		}

		if ( self istouching( plant.trigger ) )
		{
			break;
		}
	}
	
	if ( !level.bombplanted || !bot_bomb_in_play( plant ) )
	{
		self notify( "bad_path" );
	}
	else
	{
		self notify( "goal" );
	}
}

/*
	Waits for the bot to stop moving
*/
bot_wait_stop_move()
{
	deadline = gettime() + 1350;
	while ( gettime() < deadline && ( !self isonground() || lengthsquared( self getvelocity() ) > 1 ) )
	{
		wait 0.25;
	}
}

/*
	Fires the bots weapon until told to stop
*/
fire_current_weapon()
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "weapon_change" );
	self endon( "stop_firing_weapon" );
	
	for ( ;; )
	{
		self thread BotPressAttack( 0.05 );
		wait 0.1;
	}
}

/*
	Changes to the weap
*/
changeToWeapon( weap )
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	if ( !self hasweapon( weap ) )
	{
		return false;
	}
	
	self switchtoweapon( weap );
	
	if ( self getcurrentweapon() == weap )
	{
		return true;
	}
	
	self waittill_any_timeout( 5, "weapon_change" );
	
	return ( self getcurrentweapon() == weap );
}

/*
	Bots throw the grenade
*/
botThrowGrenade( nade, time )
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	if ( !self getammocount( nade ) )
	{
		return false;
	}
	
	if ( isSecondaryGrenade( nade ) )
	{
		self thread BotPressSmoke( time );
	}
	else
	{
		self thread BotPressFrag( time );
	}
	
	ret = self waittill_any_timeout( 5, "grenade_fire" );
	
	return ( ret == "grenade_fire" );
}

/*
	Waits for the crosshair to settle instead of relying on a fixed one-second
	delay. A short minimum delay keeps the preparation readable and human-like.
*/
botWaitForAimPosition( pos, maxTime )
{
	startTime = gettime();
	minimumTime = 250;

	while ( gettime() - startTime < maxTime * 1000 )
	{
		if ( gettime() - startTime >= minimumTime && getConeDot( pos, self geteye(), self getplayerangles() ) > 0.995 )
		{
			return true;
		}

		wait 0.05;
	}

	return ( getConeDot( pos, self geteye(), self getplayerangles() ) > 0.985 );
}

/*
	Gets the object thats the closest in the array
*/
bot_array_nearest_curorigin( array )
{
	result = undefined;
	
	for ( i = 0; i < array.size; i++ )
	{
		if ( !isdefined( result ) || distancesquared( self.origin, array[ i ].curorigin ) < distancesquared( self.origin, result.curorigin ) )
		{
			result = array[ i ];
		}
	}
	
	return result;
}

/*
	Returns a stable rank for this life so teammates can take different roles.
	Ranks are recalculated after a death, so another living bot takes over key roles.
*/
bot_get_team_rank()
{
	if ( !level.teambased )
	{
		return 0;
	}

	rank = 0;
	myNum = self getentitynumber();
	myScore = self.pers[ "bots" ][ "skill" ][ "base" ] * 20 + self BotGetPersonalityValue( "objective" ) * 0.70 + self BotGetPersonalityValue( "teamwork" ) * 0.20;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() )
		{
			continue;
		}

		if ( level.teambased && player.team != self.team )
		{
			continue;
		}

		playerScore = player.pers[ "bots" ][ "skill" ][ "base" ] * 20 + player BotGetPersonalityValue( "objective" ) * 0.70 + player BotGetPersonalityValue( "teamwork" ) * 0.20;

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank;
}

/*
	Returns the number of living bots on this bot's team. Humans still influence
	actual objective state (for example GTNW touch counts), but bot role slots are
	allocated only among agents that this script can coordinate.
*/
bot_get_alive_team_bot_count()
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !isalive( player ) || !player is_bot() || player.team != self.team )
		{
			continue;
		}

		count++;
	}

	return count;
}

bot_get_alive_team_count()
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !isalive( player ) || player.team != self.team )
		{
			continue;
		}

		count++;
	}

	return count;
}

/*
	Stable skill rank while excluding a carrier/VIP from the available role slots.
	This prevents the identity of the objective carrier from shifting every escort
	into a different job.
*/
bot_get_team_role_rank_excluding( excluded )
{
	rank = 0;
	myNum = self getentitynumber();
	myScore = self.pers[ "bots" ][ "skill" ][ "base" ] * 20 + self BotGetPersonalityValue( "objective" ) * 0.70 + self BotGetPersonalityValue( "teamwork" ) * 0.20;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || player == excluded || !isalive( player ) || !player is_bot() || player.team != self.team )
		{
			continue;
		}

		playerScore = player.pers[ "bots" ][ "skill" ][ "base" ] * 20 + player BotGetPersonalityValue( "objective" ) * 0.70 + player BotGetPersonalityValue( "teamwork" ) * 0.20;

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank;
}

/*
	Keeps a mode role stable for a short lease. A real state transition (carrier
	change, point majority change, overtime, etc.) invalidates the lease at once.
*/
bot_select_mode_role( mode, state, proposedRole, duration )
{
	now = gettime();

	if ( isdefined( self.bot.mode_role_mode ) && self.bot.mode_role_mode == mode &&
		self.bot.mode_role_state == state && self.bot.mode_role_until > now )
	{
		return self.bot.mode_role_name;
	}

	if ( isdefined( self.bot.mode_role_mode ) && self.bot.mode_role_mode == mode && self.bot.mode_role_name != proposedRole )
	{
		self BotDecisionLog( mode + "_" + self.bot.mode_role_name, "switch", proposedRole );
	}

	self.bot.mode_role_mode = mode;
	self.bot.mode_role_state = state;
	self.bot.mode_role_name = proposedRole;
	self.bot.mode_role_until = now + duration;
	self BotAiWrite( "role", mode, proposedRole, state );
	self BotDecisionLog( mode + "_" + proposedRole, "role", state );
	return proposedRole;
}

/*
	Higher base skills use tighter role limits and commit to objectives sooner.
	bots_skill 9 already distributes bots over the base skill profiles, so this
	also gives a useful casual/competitive mix without another dvar.
*/
bot_is_competitive()
{
	if ( level.teambased && isdefined( level.bots_team_tryhard ) && isdefined( self.team ) &&
		isdefined( level.bots_team_tryhard[ self.team ] ) && level.bots_team_tryhard[ self.team ] )
	{
		return true;
	}

	factor = self BotGetDecisionFactor();
	threshold = 15 + int( factor * 80 );

	if ( !isdefined( self.pers[ "bots" ][ "decision_roll" ] ) )
	{
		self.pers[ "bots" ][ "decision_roll" ] = randomint( 100 );
	}

	return self.pers[ "bots" ][ "decision_roll" ] < threshold;
}

/*
	Returns a gentle 0..1 urgency value for objective modes. Time pressure starts
	after roughly 45 percent of the configured match/round time has elapsed. Score
	progress also covers modes such as Domination that commonly have no time limit.
	A lead softens the value so winning teams do not mindlessly pile onto objectives.
*/
bot_get_objective_urgency()
{
	urgency = 0;
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;
	timeLimit = getdvarfloat( "scr_" + level.gametype + "_timelimit" ) * 60;

	if ( timeLeft > 0 && timeLimit > 0 )
	{
		progress = 1.0 - timeLeft / timeLimit;

		if ( progress > 0.45 )
		{
			urgency = ( progress - 0.45 ) / 0.55;
		}
	}

	if ( level.teambased && isdefined( self.team ) && isdefined( game[ "teamScores" ] ) && isdefined( game[ "teamScores" ][ self.team ] ) )
	{
		otherTeam = getotherteam( self.team );
		myScore = game[ "teamScores" ][ self.team ];
		theirScore = myScore;

		if ( isdefined( game[ "teamScores" ][ otherTeam ] ) )
		{
			theirScore = game[ "teamScores" ][ otherTeam ];
		}

		scoreLimit = getdvarfloat( "scr_" + level.gametype + "_scorelimit" );

		if ( scoreLimit > 0 )
		{
			leadingScore = myScore;

			if ( theirScore > leadingScore )
			{
				leadingScore = theirScore;
			}

			scoreProgress = leadingScore / scoreLimit;

			if ( scoreProgress > 0.55 )
			{
				scoreUrgency = ( scoreProgress - 0.55 ) / 0.45;

				if ( scoreUrgency > urgency )
				{
					urgency = scoreUrgency;
				}
			}
		}

		if ( myScore < theirScore )
		{
			urgency += ( 1.0 - urgency ) * 0.12;
		}
		else if ( myScore > theirScore )
		{
			urgency *= 0.75;
		}
	}

	if ( urgency < 0 )
	{
		return 0;
	}

	if ( urgency > 1 )
	{
		return 1;
	}

	return urgency;
}

/*
	At most one extra direct actor is enabled by callers. The stable 20-second
	bucket prevents bots from changing their mind every think tick while still
	allowing the stronger late-match focus to spread naturally across a team.
*/
bot_should_escalate_objective( maxChance )
{
	urgency = self bot_get_objective_urgency();
	chance = int( urgency * maxChance );
	chance += int( urgency * ( self BotGetPersonalityValue( "objective" ) - 50 ) * 0.20 );

	if ( self BotCombatClassIs( "retake_specialist" ) )
	{
		chance += 10 + int( urgency * 15 );
	}
	else if ( self BotCombatClassIs( "bomb_technician" ) &&
		( level.gametype == "sd" || level.gametype == "sab" || level.gametype == "dd" || level.gametype == "dem" ) )
	{
		chance += 8 + int( urgency * 12 );
	}

	if ( chance <= 0 )
	{
		return false;
	}

	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( timeLeft > 0 )
	{
		phase = int( timeLeft / 20 );
	}
	else
	{
		phase = int( gettime() / 20000 );
	}

	seed = self getentitynumber() * 17 + phase * 13;

	if ( isdefined( self.bot.route_seed ) )
	{
		seed += self.bot.route_seed * 31;
	}

	return int( abs( seed ) ) % 100 < chance;
}

/*
	Keeps the common "few actors now, one more when time is running out" policy
	in one place. Competitive teams use fewer direct objective actors so the
	rest can hold lanes and trade kills.
*/
bot_objective_actor_limit( casualLimit, competitiveLimit, escalationChance )
{
	limit = casualLimit;

	if ( self bot_is_competitive() )
	{
		limit = competitiveLimit;
	}

	if ( self bot_should_escalate_objective( escalationChance ) )
	{
		limit++;
	}

	tactic = self BotGetTeamTactic();
	phase = self BotGetTeamTacticPhase();

	if ( tactic == "coordinated_rush" || ( tactic == "slow_execute" && phase == "execute" ) )
	{
		limit++;
	}
	else if ( ( tactic == "defensive_trap" || ( tactic == "slow_execute" && phase == "setup" ) ) && limit > 1 )
	{
		limit--;
	}

	return limit;
}

bot_close_escort_limit()
{
	limit = 1;

	if ( self bot_get_alive_team_bot_count() >= 5 )
	{
		limit = 2;
	}

	if ( self bot_should_escalate_objective( 35 ) )
	{
		limit++;
	}

	return limit;
}

// Give a nearby teammate a chance to take over instead of sending the
// strongest bot back across the entire map after each death.
bot_flag_runner_cost( point )
{
	cost = distance( self.origin, point ) + abs( self.origin[ 2 ] - point[ 2 ] ) * 1.5;
	cost -= self BotGetPersonalityValue( "objective" ) * 6;
	cost -= self BotGetPersonalityValue( "mobility" ) * 3;
	cost -= self.pers[ "bots" ][ "skill" ][ "base" ] * 28;
	return cost;
}

bot_flag_runner_rank( flag, excluded )
{
	point = flag.curorigin;
	cost = self bot_flag_runner_cost( point );
	rank = 0;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || other == self || other == excluded || !isalive( other ) || other.team != self.team || !other is_bot() )
			continue;
		if ( !isdefined( other.pers[ "bots" ][ "skill" ][ "base" ] ) || !isdefined( other.bot ) ||
			other isusingremote() || other inLastStand() || other BotIsFrozen() )
			continue;
		otherCost = other bot_flag_runner_cost( point );
		if ( otherCost < cost || ( otherCost == cost && other getentitynumber() < self getentitynumber() ) )
			rank++;
	}
	return rank;
}

bot_flag_attack_limit()
{
	limit = 1;
	available = self bot_get_alive_team_bot_count();
	if ( available >= 4 )
		limit = 2;
	if ( available >= 7 || ( available >= 5 && level.gametype == "oneflag" ) )
		limit = 3;
	else if ( available > limit + 1 && self bot_should_escalate_objective( 45 ) )
		limit++;

	return limit;
}

bot_flag_return_limit()
{
	limit = 2;

	if ( self bot_get_alive_team_bot_count() <= 3 )
	{
		limit = 1;
	}

	if ( self bot_should_escalate_objective( 40 ) )
	{
		limit++;
	}

	return limit;
}

bot_carrier_hunter_limit()
{
	teamBots = self bot_get_alive_team_bot_count();
	limit = 2;

	if ( teamBots <= 3 )
	{
		limit = 1;
	}
	else if ( teamBots >= 6 )
	{
		limit = 3;
	}

	if ( self bot_should_escalate_objective( 40 ) )
	{
		limit++;
	}

	return limit;
}

/*
	Waits for the standard script-goal result and applies the shared cleanup rule.
	A replacement goal owns the existing state; every other result releases it.
*/
bot_wait_for_script_goal()
{
	result = self waittill_any_return( "goal", "bad_path", "new_goal", "bw_order_changed" );

	if ( result != "new_goal" )
	{
		self ClearScriptGoal();
	}

	return result;
}

/*
	Bomb carriers should create pressure without turning every round into an
	immediate blind plant. Better decision makers and coordinated teams are less
	likely to waste the opening and more willing to finish a plant under fire.
*/
bot_bomb_plant_delay_chance()
{
	chance = 45 - int( self BotGetDecisionFactor() * 20 );
	chance -= int( self bot_get_objective_urgency() * 15 );
	chance -= int( ( self BotGetPersonalityValue( "objective" ) - 50 ) * 0.20 );

	if ( self bot_is_competitive() )
	{
		chance -= 10;
	}

	if ( self BotCombatClassIs( "bomb_technician" ) )
	{
		chance -= 20;
	}

	tactic = self BotGetTeamTactic();

	if ( tactic == "coordinated_rush" )
	{
		chance -= 22;
	}
	else if ( tactic == "slow_execute" )
	{
		if ( self BotGetTeamTacticPhase() == "setup" )
		{
			chance += 28;
		}
		else
		{
			chance -= 22;
		}
	}
	else if ( tactic == "defensive_trap" )
	{
		chance += 12;
	}

	return chance;
}

bot_bomb_plant_blocked_by_threat( timeleft )
{
	if ( !self hasThreat() || timeleft <= 20 )
	{
		return false;
	}

	chance = 75 - int( self BotGetDecisionFactor() * 20 );
	chance -= int( ( self BotGetPersonalityValue( "risk" ) - 50 ) * 0.25 );
	chance -= int( ( self BotGetPersonalityValue( "objective" ) - 50 ) * 0.15 );

	if ( self bot_is_competitive() )
	{
		chance -= 20;
	}

	if ( self BotCombatClassIs( "bomb_technician" ) )
	{
		chance -= 18;
	}

	chance -= int( self bot_get_objective_urgency() * 15 );

	return randomint( 100 ) < chance;
}

/*
	Turns the round plan into a stable bomb-site assignment. Rush/execute attackers
	collapse on one site, split teams divide lanes, and defenders retain at least
	one player away from a stacked site so the tactic has a real counterweight.
*/
bot_get_tactic_bomb_site( sites, rank, defending )
{
	if ( !isdefined( sites ) || !sites.size )
	{
		return undefined;
	}

	tactic = self BotGetTeamTactic();
	seed = self BotGetTeamTacticSeed();
	primary = int( abs( seed ) ) % sites.size;

	if ( tactic == "split_push" )
	{
		return sites[ ( primary + rank ) % sites.size ];
	}

	if ( tactic == "coordinated_rush" || tactic == "slow_execute" || tactic == "deep_flank" )
	{
		if ( defending )
		{
			stackLimit = int( ( self bot_get_alive_team_bot_count() * 2 + 2 ) / 3 );

			if ( rank >= stackLimit )
			{
				return sites[ ( primary + rank + 1 ) % sites.size ];
			}
		}

		return sites[ primary ];
	}

	if ( tactic == "defensive_trap" && defending )
	{
		return sites[ ( primary + rank ) % sites.size ];
	}

	return undefined;
}

bot_mode_event( mode, state, action, target, includeTarget )
{
	if ( includeTarget )
	{
		self BotNotifyBotEvent( mode, state, action, target );
	}
	else
	{
		self BotNotifyBotEvent( mode, state, action );
	}
}

/*
	Shared final interaction for plant and defuse actions. Callers validate that
	the bot reached the trigger and own the approach-specific priority state.
*/
bot_complete_bomb_use( mode, action, site, includeTarget )
{
	self bot_mode_event( mode, "start", action, site, includeTarget );
	self BotRandomStance();
	self SetScriptGoal( self.origin, 64 );
	self bot_wait_stop_move();
	self SetPriorityObjective();

	self bot_hold_bomb_key( site, action );

	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self bot_mode_event( mode, "stop", action, site, includeTarget );
}

// Approach on the near side of the suitcase. A hard-coded diagonal can
// point into a wall, outside a short trigger or off a balcony.
bot_bomb_approach( site )
{
	center = site.trigger.origin;
	// Enter Favela B from the open side of the courtyard. The centre
	// line from the street runs into a wall outside the trigger.
	if ( distancesquared( center, ( -1471, 140, 16 ) ) < 4 )
	{
		map = getdvar( "mapname" );
		if ( map == "mp_favela" || map == "mp_fav_tropical" )
			return ( -1434, 188, 8 );
	}
	// The upper crate at Bloc A blocks the low probe at the centre.
	// Sight alone chooses a ledge across the gap and drops the carrier
	// to the ground floor. Approach along the upstairs path by the crate.
	if ( distancesquared( center, ( 1376, -6718, 152 ) ) < 4 )
	{
		map = getdvar( "mapname" );
		if ( map == "mp_bloc" || map == "mp_bloc_sh" )
			return ( 1366, -6780, 144 );
	}
	entry = self maps\mp\bots\_bw_sites::approach( site );
	if ( isdefined( entry ) )
		return entry;

	offset = self.origin - center;
	dir = vectornormalize( ( offset[ 0 ], offset[ 1 ], 0 ) );
	anchor = center + dir * 36;
	floor = playerphysicstrace( anchor + ( 0, 0, 32 ), anchor - ( 0, 0, 64 ), false, self );
	if ( abs( floor[ 2 ] - center[ 2 ] ) < 31 && bullettracepassed( center + ( 0, 0, 44 ), floor + ( 0, 0, 44 ), false, self ) )
		return floor;

	return center;
}

bot_try_plant_bomb( mode, site, requireVisible, includeTarget )
{
	if ( !bot_bomb_in_play( site ) )
		return false;
	self bot_mode_event( mode, "go", "plant", site, includeTarget );
	self.bot_lock_goal = true;
	self SetScriptGoal( self bot_bomb_approach( site ), 15, "deliver" );
	self thread bot_go_plant( site );
	event = self bot_wait_for_script_goal();
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( event != "goal" || level.bombplanted || !bot_bomb_in_play( site ) || ( requireVisible && site.visibleteam == "none" ) ||
		!self istouching( site.trigger ) || site isInUse() || self inLastStand() || self bot_bomb_plant_blocked_by_threat( timeLeft ) )
	{
		self.bot_lock_goal = false;
		return false;
	}

	self bot_complete_bomb_use( mode, "plant", site, includeTarget );
	return true;
}

bot_try_defuse_bomb( mode, site, includeTarget )
{
	if ( !bot_bomb_in_play( site ) )
		return false;
	self bot_mode_event( mode, "go", "defuse", site, includeTarget );
	self SetPriorityObjective();
	self.bot_lock_goal = true;
	self SetScriptGoal( self bot_bomb_approach( site ), 15 );
	self thread bot_inc_bots( site );
	self thread bot_go_defuse( site );
	event = self bot_wait_for_script_goal();
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( event != "goal" || !level.bombplanted || !bot_bomb_in_play( site ) || site isInUse() || !self istouching( site.trigger ) ||
		self inLastStand() || ( self hasThreat() && timeLeft > 28 && !self bot_is_competitive() ) )
	{
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		return false;
	}

	self bot_complete_bomb_use( mode, "defuse", site, includeTarget );
	return true;
}

// Approach time matters more than a global skill ranking when the clock
// is running. Count only live volunteers on this bot's team.
bot_response_cost( point )
{
	cost = distance( self.origin, point ) + abs( self.origin[ 2 ] - point[ 2 ] ) * 1.25;
	cost -= self BotGetPersonalityValue( "objective" ) * 3;
	cost -= self BotGetPersonalityValue( "teamwork" ) * 1.5;
	if ( self BotCombatClassIs( "bomb_technician" ) )
		cost -= 130;
	if ( self.health < 40 )
		cost += 168;
	return cost;
}

bot_response_rank( point )
{
	score = self bot_response_cost( point );
	rank = 0;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || other == self || other.team != self.team || !other is_bot() ||
			!isreallyalive( other ) || !isdefined( other.bot ) || other isusingremote() || other inLastStand() )
			continue;
		theirs = other bot_response_cost( point );
		if ( theirs < score || ( theirs == score && other getentitynumber() < self getentitynumber() ) )
			rank++;
	}
	return rank;
}

bot_cover_user( site, action )
{
	if ( !isdefined( site ) || !isdefined( site.trigger ) || self.bot_lock_goal )
		return;
	if ( self BotAiRateAllowed( "assist_use", 1800 ) )
		self BotAiWrite( "support", level.gametype, action, "role=watch_approach" );
	self bot_move_to_tactical_position( site.trigger.origin, 138, 456, site );
}

// If a human or bot is already working on the device, cover the approaches.
// Keep a backup in range, and free it as soon as the device is unattended.
bot_answer_plant( mode, site )
{
	if ( !bot_bomb_in_play( site ) )
		return;
	rank = self bot_response_rank( site.trigger.origin );
	if ( site isInUse() )
	{
		self bot_cover_user( site, "cover_defuse" );
		return;
	}

	limit = 1;
	if ( self bot_get_alive_team_bot_count() >= 4 )
		limit = 2;
	if ( ( isdefined( site.waitTime ) && site.waitTime <= 12 ) ||
		( mode != "dd" && maps\mp\gametypes\_gamelogic::gettimeremaining() < 13000 ) )
		limit++;

	if ( rank >= limit && !self istouching( site.trigger ) )
	{
		self bot_cover_user( site, "guard_defuser" );
		return;
	}
	if ( mode == "dd" )
		self bot_dem_use_site( site, "defuse" );
	else
		self bot_try_defuse_bomb( mode, site, false );
}

// The normal use logic determines progress. The extra timeout accommodates
// weapon changes and interrupted starts. Once the actual objective changes
// state the actor can release the key and help defend the result.
bot_hold_bomb_key( site, action )
{
	if ( !bot_bomb_in_play( site ) || !self istouching( site.trigger ) )
		return;
	start = gettime();
	limit = int( site.usetime ) + 2500;
	hold = spawnstruct();
	hold.active = true;
	self thread BotPressUse( limit * 0.001, hold );
	while ( isdefined( site ) && gettime() - start < limit )
	{
		wait 0.1;
		if ( !bot_bomb_in_play( site ) )
			break;
		if ( level.gametype == "dd" )
			armed = self bot_dem_site_is_planted( site );
		else
			armed = level.bombplanted;
		if ( armed != ( action == "defuse" ) )
			break;
		if ( gettime() - start > 750 && !self istouching( site.trigger ) && !self isPlanting() && !self isDefusing() )
			break;
	}
	hold.active = false;
	if ( self BotAiRateAllowed( "objective_use", 700 ) )
		self BotAiWrite( "support", level.gametype, "release", "action=" + action + ",held_ms=" + ( gettime() - start ) );
	wait 0.1;
}

// Compare public game state, not the current positions of opponents. A
// teammate picking up a flag or a radio opening can invalidate a long run.
bot_item_phase( item )
{
	if ( !isdefined( item ) || !isdefined( item.trigger ) )
		return "off";
	if ( isdefined( item.carrier ) )
		return "held" + item.carrier getentitynumber();
	if ( item maps\mp\gametypes\_gameobjects::ishome() )
		return "base";
	return "loose";
}

bot_support_phase()
{
	if ( level.gametype == "ctf" || level.gametype == "oneflag" )
	{
		if ( !isdefined( level.teamflags ) )
			return "off";
		return bot_item_phase( level.teamflags[ "allies" ] ) + "_" + bot_item_phase( level.teamflags[ "axis" ] );
	}
	if ( level.gametype == "sab" || level.gametype == "sd" )
	{
		if ( bot_sd_finished() )
			return "off";
		if ( isdefined( level.bombplanted ) && level.bombplanted )
			return "planted";
		if ( level.gametype == "sab" )
			return bot_item_phase( level.sabbomb );
		if ( self.team == game[ "attackers" ] )
			return bot_item_phase( level.sdbomb );
		return "defend";
	}
	if ( level.gametype == "dd" )
	{
		key = "dd";
		if ( isdefined( level.aplanted ) && level.aplanted )
			key += "a";
		if ( isdefined( level.bplanted ) && level.bplanted )
			key += "b";
		return key;
	}
	if ( level.gametype == "koth" )
	{
		if ( !isdefined( level.radio ) || !isdefined( level.radio.gameobject ) )
			return "offline";
		obj = level.radio.gameobject;
		if ( !isdefined( obj.ownerteam ) || !isdefined( obj.interactteam ) )
			return "inactive";
		return "hq_" + level.radio.origin + "_" + obj.ownerteam + "_" + obj.interactteam;
	}
	if ( level.gametype == "gtnw" )
	{
		if ( !isdefined( level.nukesite ) || !isdefined( level.nukesite.ownerteam ) )
			return "inactive";
		return "zone_" + level.nukesite.ownerteam + "_" + self bot_gtnw_touch_count( self.team );
	}
	if ( level.gametype == "dom" && isdefined( level.flags ) )
	{
		owners = "";
		foreach ( flag in level.flags )
			owners += "_" + flag maps\mp\gametypes\dom::getflagteam();
		return owners;
	}
	return "";
}

// A support assignment can outlive the collector it was made for. Wait
// for a believable reaction, then let an available teammate fill the gap.
bot_watch_support_order( guard )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "new_goal" );
	self endon( "goal" );
	self endon( "bad_path" );

	phase = self bot_support_phase();
	if ( phase == "" )
		return;
	start = gettime();
	limit = start + randomintrange( 7400, 11500 );
	nextCheck = start + 1400;
	if ( isdefined( self.bot.mode_role_name ) && self.bot.mode_role_name == "advance_screen" )
		limit = start + randomintrange( 3500, 5200 );

	for ( ;; )
	{
		wait randomfloatrange( 0.32, 0.51 );
		now = gettime();
		reason = "";
		if ( self bot_support_phase() != phase )
			reason = "phase";
		else if ( self bot_heard_case() && !self HasPriorityObjective() && !self hasThreat() && !isdefined( guard ) )
			reason = "case_sound";
		else if ( now >= limit )
			reason = "refresh";
		else if ( now > nextCheck )
		{
			nextCheck = now + 1150;
			if ( level.gametype == "gtnw" && self bot_gtnw_is_required_occupant() )
				reason = "reinforce";
			if ( isdefined( guard ) && isdefined( guard.trigger ) && !guard isInUse() &&
				self bot_response_rank( guard.trigger.origin ) < 2 )
				reason = "backup";
			if ( level.gametype == "sd" && self.team == game[ "attackers" ] && isdefined( level.sdbomb ) &&
				!level.bombplanted && !isdefined( level.sdbomb.carrier ) &&
				( !isdefined( level.sdbomb.bot_pickup_owner ) || !isalive( level.sdbomb.bot_pickup_owner ) ) )
				reason = "collector";
			if ( level.gametype == "ctf" || level.gametype == "oneflag" )
			{
				item = level.teamflags[ getotherteam( self.team ) ];
				if ( isdefined( item ) && !isdefined( item.carrier ) && !self bot_pickup_runners( item ) &&
					( level.gametype == "ctf" || self.team == game[ "attackers" ] ) &&
					!self bot_flag_runner_rank( item, undefined ) )
					reason = "runner";
			}
			if ( level.gametype == "koth" && isdefined( level.radio ) && isdefined( level.radio.gameobject ) )
			{
				obj = level.radio.gameobject;
				if ( isdefined( obj.trigger ) && obj.ownerteam != self.team && obj.interactteam != "none" &&
					self istouching( obj.trigger ) )
					reason = "radio";
			}
		}

		if ( reason == "" )
			continue;
		if ( reason != "refresh" )
		{
			wait randomfloatrange( 0.10, 0.30 );
			self.bot.mode_role_until = 0;
			self.bot.order_changed_at = gettime();
		}
		self BotAiWrite( "support", level.gametype, reason, "age_ms=" + ( gettime() - start ) );
		self notify( "bw_order_changed" );
		return;
	}
}

bot_order_delay( normalMin, normalMax )
{
	if ( ( isdefined( self.bot.order_changed_at ) && gettime() - self.bot.order_changed_at < 950 ) ||
		self isFlagCarrier() || self isBombCarrier() )
		return randomfloatrange( 0.24, 0.50 );
	return randomfloatrange( normalMin, normalMax );
}

bot_run_locked_goal( origin, radius, reservation )
{
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, radius );
	// SetScriptGoal announces new_goal at frame end. Register after it.
	if ( isdefined( reservation ) )
		self thread bot_inc_bots( reservation );
	self thread bot_watch_support_order();
	result = self bot_wait_for_script_goal();
	self.bot_lock_goal = false;
	return result;
}

bot_defend_mode_objective( mode, action, site, origin, includeTarget )
{
	self bot_mode_event( mode, "start", action, site, includeTarget );
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 64 );
	self thread bot_defend_site( site );
	self bot_wait_for_script_goal();
	self.bot_lock_goal = false;
	self bot_mode_event( mode, "stop", action, site, includeTarget );
}

bot_cover_planted_bomb( mode, site, origin, rank, includeTarget )
{
	if ( !isdefined( site ) || !isdefined( level.bombplanted ) || !level.bombplanted )
	{
		return;
	}

	directLimit = 2;

	if ( self bot_is_competitive() )
	{
		directLimit = 1;
	}

	// Only the closest assigned players collapse onto an active defuse. The rest
	// keep crossfire angles instead of gifting the defender one multikill.
	if ( self bot_suspects_use( site ) && rank < directLimit )
	{
		self bot_defend_mode_objective( mode, "defuser", site, origin, includeTarget );
		return;
	}

	if ( rank == 0 )
	{
		minDist = 96;
		maxDist = 320;
	}
	else if ( rank <= 2 )
	{
		minDist = 192;
		maxDist = 512;
	}
	else
	{
		minDist = 288;
		maxDist = 640;
	}

	if ( self bot_suspects_use( site ) )
	{
		minDist = 96;
		maxDist = 384;
	}

	if ( !self BotTryClaimAction( "objective", 9000, 1000, mode + "_post_plant" ) )
	{
		return;
	}

	cover = self bot_get_tactical_position( origin, minDist, maxDist );
	self bot_mode_event( mode, "start", "post_plant_cover", site, includeTarget );
	self.bot_lock_goal = true;
	result = "goal";

	if ( distancesquared( cover, self.origin ) > 144 * 144 )
	{
		self SetScriptGoal( cover, 96 );
		self thread bot_watch_support_order();
		result = self bot_wait_for_script_goal();
	}

	if ( result == "goal" && isdefined( site ) && level.bombplanted )
	{
		self SetScriptGoal( cover, 128 );
		holdUntil = gettime() + randomintrange( 4, 8 ) * 1000;

		while ( gettime() < holdUntil && isdefined( site ) && level.bombplanted )
		{
			if ( self bot_suspects_use( site ) && rank < directLimit )
			{
				break;
			}

			wait 0.25;
		}

		self ClearScriptGoal();
	}

	self.bot_lock_goal = false;
	self bot_mode_event( mode, "stop", "post_plant_cover", site, includeTarget );

	if ( result != "new_goal" )
	{
		self BotReleaseAction( "objective", mode + "_post_plant_complete" );
	}

	// React in this same think pass when a defuse began during the hold.
	if ( isdefined( site ) && level.bombplanted && self bot_suspects_use( site ) && rank < directLimit )
	{
		self bot_defend_mode_objective( mode, "defuser", site, origin, includeTarget );
	}
}

/*
	Uses a stable per-life score for the one S&D bot that should collect a grounded
	bomb. The spawn origin keeps the opening assignment from oscillating while the
	team starts moving; after the bomb has been carried, current distance makes the
	closest surviving teammate the natural recovery player.
*/
bot_sd_bomb_picker_score( bomb )
{
	scoreOrigin = self.origin;

	if ( ( !isdefined( bomb.bot_was_carried ) || !bomb.bot_was_carried ) && isdefined( self.bot.life_spawn_origin ) )
	{
		scoreOrigin = self.bot.life_spawn_origin;
	}

	score = self.pers[ "bots" ][ "skill" ][ "base" ] * 25;
	score += self BotGetPersonalityValue( "objective" ) * 3;
	score += self BotGetPersonalityValue( "teamwork" );
	score += self BotGetPersonalityValue( "mobility" ) * 0.5;
	score -= sqrt( distancesquared( scoreOrigin, bomb.curorigin ) ) * 0.10;

	if ( self BotCombatClassIs( "bomb_technician" ) )
	{
		score += 75;
	}
	else if ( self BotCombatClassIs( "objective_bodyguard" ) || self BotCombatClassIs( "shield_breacher" ) )
	{
		score += 25;
	}

	return score;
}

bot_sd_bomb_picker_is_valid( player, bomb )
{
	if ( !isdefined( player ) || !isdefined( bomb ) || !isalive( player ) || !player is_bot() || player.team != self.team || player isBombCarrier() )
	{
		return false;
	}

	if ( player isusingremote() || player BotIsFrozen() || player inLastStand() )
	{
		return false;
	}

	if ( isdefined( player.bot.sd_bomb_pickup_retry ) && player.bot.sd_bomb_pickup_retry > gettime() )
	{
		return false;
	}

	return true;
}

/*
	Stores the winner on the shared bomb entity before yielding. GSC threads execute
	sequentially until a wait, so every attacker entering this function in the same
	server frame observes the same owner instead of all passing a delayed counter.
*/
bot_sd_get_bomb_picker( bomb )
{
	if ( isdefined( bomb.bot_pickup_owner ) && self bot_sd_bomb_picker_is_valid( bomb.bot_pickup_owner, bomb ) )
	{
		return bomb.bot_pickup_owner;
	}

	best = undefined;
	bestScore = -2147483647;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !self bot_sd_bomb_picker_is_valid( player, bomb ) )
		{
			continue;
		}

		playerScore = player bot_sd_bomb_picker_score( bomb );

		if ( !isdefined( best ) || playerScore > bestScore || ( playerScore == bestScore && player getentitynumber() < best getentitynumber() ) )
		{
			best = player;
			bestScore = playerScore;
		}
	}

	bomb.bot_pickup_owner = best;

	if ( isdefined( best ) )
	{
		best BotAiWrite( "role", "sd", "bomb_picker", "assigned" );
	}

	return best;
}

/*
	Releases a collector that cannot reach the bomb. The short personal cooldown
	ensures the next selection actually chooses a backup instead of immediately
	reassigning the same stuck bot.
*/
bot_sd_bomb_picker_timeout( bomb )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	level endon( "game_ended" );

	wait 8;

	if ( !isdefined( bomb ) || isdefined( bomb.carrier ) || !isdefined( bomb.bot_pickup_owner ) || bomb.bot_pickup_owner != self )
	{
		return;
	}

	self.bot.sd_bomb_pickup_retry = gettime() + 3000;
	bomb.bot_pickup_owner = undefined;
	self BotDecisionLog( "sd_bomb_picker", "timeout", "backup_requested" );
	self notify( "bad_path" );
}

/*
	Non-carriers take separated forward positions between the grounded bomb and the
	team's selected site. This gets the entry players and flankers moving immediately
	instead of forming a ring around the bomb pickup.
*/
bot_sd_stage_for_bomb_pickup( bomb, rank )
{
	if ( !isdefined( bomb ) || !isdefined( level.bombzones ) || !level.bombzones.size )
	{
		return;
	}

	sites = level.bombzones;
	site = self bot_get_tactic_bomb_site( sites, rank, false );

	if ( !isdefined( site ) )
	{
		site = sites[ int( abs( self.bot.route_seed + rank ) ) % sites.size ];
	}

	progress = 0.50;
	tactic = self BotGetTeamTactic();

	if ( tactic == "coordinated_rush" || ( tactic == "slow_execute" && self BotGetTeamTacticPhase() == "execute" ) )
	{
		progress = 0.65;
	}
	else if ( tactic == "slow_execute" || tactic == "defensive_trap" )
	{
		progress = 0.35;
	}

	stageCenter = bomb.curorigin + ( site.curorigin - bomb.curorigin ) * progress;
	origin = self bot_get_tactical_position( stageCenter, 192, 640 );

	if ( !self BotTryClaimAction( "support", 8000, 1000, "sd_bomb_stage" ) )
	{
		return;
	}

	if ( self HasScriptGoal() && !self.bot_lock_goal )
	{
		self ClearScriptGoal();
	}

	if ( distancesquared( self.origin, origin ) <= 160 * 160 )
	{
		self BotReleaseAction( "support", "sd_stage_reached" );
		return;
	}

	self BotNotifyBotEvent( "sd", "start", "bomb_stage" );
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 128 );
	self thread bot_watch_support_order();
	result = self bot_wait_for_script_goal();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "sd", "stop", "bomb_stage" );

	if ( result != "new_goal" )
	{
		self BotReleaseAction( "support", "sd_stage_complete" );
	}
}

// Flags and the Sabotage bomb can be contested by both teams. A runner
// must never reserve a pickup slot on behalf of the opposing side.
bot_pickup_runners( item )
{
	if ( !isdefined( item.bw_runners ) )
		item.bw_runners = [];
	if ( !isdefined( item.bw_runners[ self.team ] ) )
		item.bw_runners[ self.team ] = 0;
	return item.bw_runners[ self.team ];
}

bot_reserve_pickup( item )
{
	level endon( "game_ended" );
	side = self.team;
	item.bw_runners[ side ]++;
	self waittill_any_return( "death", "disconnect", "bad_path", "goal", "new_goal" );
	if ( isdefined( item ) && isdefined( item.bw_runners[ side ] ) )
		item.bw_runners[ side ]--;
}

// Commit to the last few steps of an exposed pickup for a moment. The bot
// can keep aiming and firing, but will not keep strafing past the trigger.
bot_finish_pickup( origin, decision )
{
	level endon( "game_ended" );
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "new_goal" );
	self endon( "goal" );
	self endon( "bad_path" );

	while ( distancesquared( self.origin, origin ) > 315 * 315 )
		wait 0.2;

	if ( self.bot.prio_objective || !self.bot_lock_goal || self.health < 28 || self.bot.isreloading )
		return;
	if ( abs( origin[ 2 ] - self.origin[ 2 ] ) > 65 || !bullettracepassed( self geteye(), origin + ( 0, 0, 25 ), false, undefined ) )
		return;
	chance = 20 + self BotGetPersonalityValue( "objective" ) * 0.52 + self BotGetPersonalityValue( "risk" ) * 0.30;
	if ( randomint( 100 ) >= chance )
		return;

	decision.committed = true;
	self SetPriorityObjective();
	wait randomfloatrange( 1.15, 2.05 );
	decision.committed = false;
	self ClearPriorityObjective();
}

bot_run_to_pickup( item, origin, radius )
{
	decision = spawnstruct();
	decision.committed = false;
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, radius, "collect" );
	if ( !isdefined( item ) )
	{
		self ClearScriptGoal();
		self.bot_lock_goal = false;
		return "bad_path";
	}

	// SetScriptGoal fires new_goal. Starting the timeout before that signal
	// cancels the backup request on the same frame.
	if ( level.gametype == "sd" && isdefined( item.bot_pickup_owner ) && item.bot_pickup_owner == self )
		self thread bot_sd_bomb_picker_timeout( item );
	self thread bot_reserve_pickup( item );
	self thread bot_get_obj( item );
	self thread bot_finish_pickup( origin, decision );
	result = self bot_wait_for_script_goal();
	if ( decision.committed )
		self ClearPriorityObjective();
	return result;
}

bot_get_mode_bomb( mode, bomb )
{
	origin = ( bomb.curorigin[ 0 ], bomb.curorigin[ 1 ], bomb.curorigin[ 2 ] + 5 );

	actorLimit = self bot_objective_actor_limit( 2, 1, 35 );
	if ( self bot_pickup_runners( bomb ) >= actorLimit )
	{
		self bot_move_to_tactical_position( origin, 192, 576 );
		return "support";
	}

	self BotNotifyBotEvent( mode, "start", "bomb" );
	result = self bot_run_to_pickup( bomb, origin, 22 );
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( mode, "stop", "bomb" );
	return result;
}

// Prefer a nearby teammate who can actually get into position. This is
// independent of combat skill and does not order human players around.
bot_escort_rank( carrier )
{
	point = carrier.origin;
	cost = distance( self.origin, point ) - self BotGetPersonalityValue( "teamwork" ) * 5;
	rank = 0;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || other == self || other == carrier || other.team != self.team ||
			!other is_bot() || !isreallyalive( other ) || !isdefined( other.bot ) || other isusingremote() )
			continue;
		value = distance( other.origin, point ) - other BotGetPersonalityValue( "teamwork" ) * 5;
		if ( value < cost || ( value == cost && other getentitynumber() < self getentitynumber() ) )
			rank++;
	}
	return rank;
}

// Walk on the shoulder of a friendly runner. Follow the runner's movement
// instead of cutting through the carrier on a corner or a bomb trigger.
bot_escort_point( carrier, side )
{
	velocity = carrier getvelocity();
	heading = ( velocity[ 0 ], velocity[ 1 ], 0 );
	if ( lengthsquared( heading ) < 54 * 54 )
		heading = anglestoforward( ( 0, carrier.angles[ 1 ], 0 ) );
	else
		heading = vectornormalize( heading );
	shoulder = ( 0 - heading[ 1 ], heading[ 0 ], 0 ) * side;
	best = undefined;
	cost = 2147483647;
	origin = carrier.origin;
	// The first wing tries to get around the next corner before the
	// bomb carrier. The second keeps the rear flank clear.
	lead = -85;
	front = 110;
	if ( side > 0 && carrier isBombCarrier() && lengthsquared( velocity ) > 80 * 80 )
	{
		lead = 164;
		front = 302;
	}
	desired = origin + shoulder * 185 + heading * lead;
	eye = origin + ( 0, 0, 44 );
	foreach ( wp in level.waypoints )
	{
		gap = distancesquared( wp.origin, desired );
		if ( gap > 345 * 345 || gap >= cost || abs( wp.origin[ 2 ] - origin[ 2 ] ) > 80 )
			continue;
		if ( wp.type == "climb" || wp.type == "prone" || wp.children.size < 2 )
			continue;
		delta = wp.origin - origin;
		if ( lengthsquared( delta ) < 125 * 125 || vectordot( delta, heading ) > front )
			continue;
		if ( !bullettracepassed( eye, wp.origin + ( 0, 0, 44 ), false, carrier ) )
			continue;
		best = wp.origin;
		cost = gap;
	}
	return best;
}

bot_cover_carrier( item, carrier )
{
	if ( !isdefined( carrier ) || carrier.team != self.team || carrier == self || self.bot_lock_goal )
		return;

	side = 1;
	if ( self bot_escort_rank( carrier ) % 2 )
		side = -1;
	point = bot_escort_point( carrier, side );
	radius = 85;
	if ( !isdefined( point ) )
	{
		point = carrier.origin;
		radius = 225;
	}
	if ( distancesquared( self.origin, point ) <= radius * radius )
		return;

	self.bot_lock_goal = true;
	self SetScriptGoal( point, radius, "escort" );
	if ( isdefined( item ) && isdefined( carrier ) && isdefined( item.carrier ) && item.carrier == carrier )
	{
		self thread bot_escort_obj( item, carrier, side );
		if ( self BotAiRateAllowed( "escort", 2500 ) )
			self BotAiWrite( "support", level.gametype, "escort", "side=" + side + ",radius=" + radius );
		self bot_wait_for_script_goal();
	}
	else
		self ClearScriptGoal();
	self.bot_lock_goal = false;
}

bot_escort_bomb_carrier( bomb, carrier, rank )
{
	if ( !isdefined( carrier ) || carrier == self || carrier.team != self.team )
		return;

	near = self bot_escort_rank( carrier );
	if ( near == 0 || ( near == 1 && self bot_get_alive_team_bot_count() >= 5 ) )
	{
		self bot_cover_carrier( bomb, carrier );
		return;
	}

	// Select the agreed approach to the site, even when the carrier
	// is still at the pickup. Spread the rest across the route.
	site = undefined;
	if ( level.gametype == "sab" )
		site = level.bombzones[ getotherteam( self.team ) ];
	else if ( isdefined( level.bombzones ) && level.bombzones.size )
		site = self bot_get_tactic_bomb_site( level.bombzones, rank, false );

	if ( isdefined( site ) && isdefined( site.curorigin ) )
		self bot_move_to_route_screen( carrier, site.curorigin, 385, 135, 410 );
	else
		self bot_move_to_tactical_position( carrier.origin, 208, 565 );
}

/*
	Finds a real waypoint around an objective for an escort/defender role.
	This deliberately consumes the waypoint graph without changing waypoint data.
*/
bot_get_tactical_position( center, minDist, maxDist, guard )
{
	minDistSq = minDist * minDist;
	maxDistSq = maxDist * maxDist;
	middleDist = ( minDist + maxDist ) * 0.5;
	rank = self bot_get_team_rank();
	desiredYaw = ( self.bot.route_seed * 7 + rank * 137 ) % 360;
	bestPosition = undefined;
	bestScore = 2147483647;

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		distSq = distancesquared( center, wp.origin );

		if ( distSq < minDistSq || distSq > maxDistSq )
		{
			continue;
		}

		if ( wp.type == "climb" || wp.type == "prone" )
		{
			continue;
		}

		if ( !isdefined( wp.children ) || !wp.children.size )
		{
			continue;
		}

		candidateAngles = vectortoangles( wp.origin - center );
		candidateYaw = candidateAngles[ 1 ];
		yawError = abs( angleclamp180( candidateYaw - desiredYaw ) );
		dist = sqrt( distSq );
		score = yawError * 7 + abs( dist - middleDist );
		if ( isdefined( guard ) )
		{
			if ( abs( wp.origin[ 2 ] - center[ 2 ] ) > 95 )
				continue;
			score += distance( self.origin, wp.origin ) * 0.19;
		}

		if ( level.gametype == "gtnw" )
		{
			score += abs( wp.origin[ 2 ] - center[ 2 ] ) * 1.65;
			score += distance( self.origin, wp.origin ) * 0.14;
			if ( dist < 155 )
				score += 325;
		}

		// Visibility can improve this score by at most 140. Skip the trace
		// and the entire occupancy loop when the point cannot win.
		if ( score - 140 >= bestScore )
			continue;

		if ( bullettracepassed( wp.origin + ( 0, 0, 42 ), center + ( 0, 0, 42 ), false, undefined ) )
		{
			score -= 140;
		}
		else
		{
			score += 60;
			if ( isdefined( guard ) )
				score += 780;
			else if ( level.gametype == "gtnw" && maxDist <= 350 )
				score += 310;
		}

		if ( level.teambased )
		{
			for ( j = 0; j < level.players.size; j++ )
			{
				player = level.players[ j ];

				if ( !isdefined( player ) || player == self || !isalive( player ) || player.team != self.team )
				{
					continue;
				}

				if ( distancesquared( player.origin, wp.origin ) < 192 * 192 )
				{
					score += 900;
				}
			}
		}

		// Use coarse world cells instead of waypoint indices so dense clusters do
		// not receive more lottery tickets than long, sparsely connected segments.
		cellX = int( wp.origin[ 0 ] / 192 );
		cellY = int( wp.origin[ 1 ] / 192 );
		cellRoll = int( abs( cellX * 31 + cellY * 17 + self.bot.route_seed * 13 ) ) % 23;
		score += cellRoll;

		if ( score < bestScore )
		{
			bestScore = score;
			bestPosition = wp.origin;
		}
	}

	if ( !isdefined( bestPosition ) )
	{
		return center;
	}

	return bestPosition;
}
/*
	Moves support players to a separated perimeter point instead of stacking the
	whole team on the objective trigger and taking the same approach route.
*/
bot_move_to_tactical_position( center, minDist, maxDist, guard )
{
	if ( !self BotTryClaimAction( "support", 12000, 2500, "tactical_position" ) )
		return;

	origin = self bot_get_tactical_position( center, minDist, maxDist, guard );
	if ( isdefined( guard ) && distancesquared( origin, center ) < 98 * 98 )
	{
		self BotReleaseAction( "support", "no_cover" );
		return;
	}
	// Release the old roaming destination even if we already cover the point.
	if ( self HasScriptGoal() && !self.bot_lock_goal )
	{
		self ClearScriptGoal();
	}

	if ( distancesquared( self.origin, origin ) <= 160 * 160 )
	{
		return;
	}

	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 96 );
	self thread bot_watch_support_order( guard );

	result = self bot_wait_for_script_goal();

	self.bot_lock_goal = false;

	if ( result != "goal" )
	{
		self BotReleaseAction( "support", "position_failed" );
	}
}

/*
	Returns an weapon thats a rocket with ammo
*/
getRocketAmmo()
{
	answer = self getLockonAmmo();
	
	if ( isdefined( answer ) )
	{
		return answer;
	}
	
	if ( self getammocount( "rpg_mp" ) )
	{
		answer = "rpg_mp";
	}
	
	return answer;
}

/*
	Returns a weapon thats lockon with ammo
*/
getLockonAmmo()
{
	answer = self maps\mp\bots\_bw_secondary::heldLauncher( true );
	
	if ( self getammocount( "at4_mp" ) )
	{
		answer = "at4_mp";
	}
	
	if ( self getammocount( "stinger_mp" ) )
	{
		answer = "stinger_mp";
	}
	
	if ( self getammocount( "javelin_mp" ) )
	{
		answer = "javelin_mp";
	}
	
	return answer;
}

/*
	Clears goal when events death
*/
stop_go_target_on_death( tar )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "new_goal" );
	self endon( "bad_path" );
	self endon( "goal" );
	
	tar waittill_either( "death", "disconnect" );
	
	self ClearScriptGoal();
}

/*
	Goes to the target's location if it had one
*/
follow_target_loop()
{
	threat = self getThreat();
	
	if ( !isplayer( threat ) )
	{
		return;
	}
	
	if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "follow" ] * 5 )
	{
		return;
	}
	
	self BotNotifyBotEvent( "follow_threat", "start", threat );
	
	estimate = BotContactEstimate( self.bot.target );
	self SetScriptGoal( BotInvestigationPoint( estimate ), 84 );

	self bot_wait_for_script_goal();

	self BotNotifyBotEvent( "follow_threat", "stop", threat );
}

/*
	Goes to the target's location if it had one
*/
follow_target()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self HasScriptGoal() || self.bot_lock_goal || self BotActionBlocksPriority( 55 ) )
		{
			continue;
		}
		
		if ( !self hasThreat() )
		{
			continue;
		}
		
		self follow_target_loop();
	}
}

/*
	Returns whether an air-streak owner is hostile to this bot.
*/
bot_is_enemy_air_owner( owner )
{
	if ( !isdefined( owner ) )
	{
		return true;
	}

	if ( owner == self )
	{
		return false;
	}

	if ( level.teambased && isdefined( owner.team ) && owner.team == self.team )
	{
		return false;
	}

	return true;
}

/*
	Returns an active hostile persistent air-streak entity. Short one-pass
	airstrikes are intentionally excluded because routing would finish too late.
*/
bot_get_enemy_air_streak()
{
	if ( isdefined( level.ac130player ) && self bot_is_enemy_air_owner( level.ac130player ) )
	{
		// The operator is on the ground and is not an aircraft target.
		if ( isdefined( level.ac130 ) && isdefined( level.ac130.planemodel ) && !isdefined( level.ac130.planemodel.crashed ) )
			return level.ac130.planemodel;
	}

	standardChopper = undefined;

	if ( isdefined( level.chopper ) )
	{
		chopperOwner = undefined;
		chopperIsHostile = false;

		if ( isdefined( level.chopper.gunner ) )
		{
			chopperOwner = level.chopper.gunner;
		}
		else if ( isdefined( level.chopper.owner ) )
		{
			chopperOwner = level.chopper.owner;
		}

		// owner is populated earlier than gunner on some Hind/Pavelow scripts.
		// A known hostile team is sufficient; an entity with no ownership data is
		// ignored rather than making both teams run from their own helicopter.
		if ( isdefined( chopperOwner ) && self bot_is_enemy_air_owner( chopperOwner ) )
		{
			chopperIsHostile = true;
		}
		else if ( !isdefined( chopperOwner ) && isdefined( level.chopper.team ) && ( !level.teambased || level.chopper.team != self.team ) )
		{
			chopperIsHostile = true;
		}

		if ( chopperIsHostile )
		{
			// Pavelow and Chopper Gunner remain high priority. Keep a regular
			// Hind/Cobra as the fallback so a simultaneous Harrier is not hidden by
			// the weaker helicopter merely because level.chopper is checked first.
			if ( isdefined( level.chopper.heliType ) && level.chopper.heliType != "" )
			{
				return level.chopper;
			}

			standardChopper = level.chopper;
		}
	}

	if ( isdefined( level.harriers ) )
	{
		for ( i = 0; i < level.harriers.size; i++ )
		{
			plane = level.harriers[ i ];

			if ( !isdefined( plane ) || ( isdefined( plane.health ) && plane.health <= 0 ) )
				continue;

			if ( isdefined( plane.owner ) )
			{
				if ( !self bot_is_enemy_air_owner( plane.owner ) )
				{
					continue;
				}
			}
			else if ( level.teambased && isdefined( plane.team ) && plane.team == self.team )
			{
				continue;
			}

			return plane;
		}
	}

	if ( isdefined( level.littlebird ) )
	{
		foreach ( bird in level.littlebird )
		{
			if ( isdefined( bird ) && isdefined( bird.bw_type ) && !isdefined( bird.bw_leaving ) &&
				isdefined( bird.owner ) && self bot_is_enemy_air_owner( bird.owner ) )
			{
				if ( bird.bw_type == "stealthhelo" && ( !isReallyAlive( self ) ||
					vectordot( anglestoforward( self getplayerangles() ), vectornormalize( bird.origin - self geteye() ) ) < 0.28 ||
					!SmokeTrace( self geteye(), bird.origin, level.smokeradius ) ||
					!bullettracepassed( self geteye(), bird.origin, false, bird ) ) )
					continue;
				return bird;
			}
		}
	}

	if ( isdefined( standardChopper ) )
	{
		return standardChopper;
	}

	return undefined;
}

/*
	Returns true for an objective state that is worth accepting air-streak risk.
	Besides an action already in progress, planted-bomb defenders must be able to
	leave shelter immediately so the air-cover lock cannot hide the defuse thread.
*/
bot_has_critical_objective_need()
{
	if ( self HasPriorityObjective() || self isPlanting() || self isDefusing() || self isBombCarrier() || self isFlagCarrier() || self BotActionIs( "critical_objective" ) )
	{
		return true;
	}

	if ( level.gametype == "koth" && self bot_hq_has_immediate_objective_role() )
	{
		return true;
	}

	if ( level.gametype == "sd" && isdefined( level.bombplanted ) && level.bombplanted )
	{
		return true;
	}

	if ( level.gametype == "sab" && isdefined( level.bombplanted ) && level.bombplanted )
	{
		return true;
	}

	if ( level.gametype == "dd" &&
		( ( isdefined( level.bombaplanted ) && level.bombaplanted ) ||
		( isdefined( level.bombbplanted ) && level.bombbplanted ) ||
		( isdefined( level.bombcplanted ) && level.bombcplanted ) ) )
	{
		return true;
	}

	if ( level.gametype == "gtnw" && self bot_gtnw_is_required_occupant() )
	{
		return true;
	}

	// Arena's flag appears late and immediately becomes the round's only win
	// condition. No bot should keep chasing a crate, aircraft or distant side
	// activity while its team still needs the capture.
	if ( level.gametype == "arena" && isdefined( level.arenaflag ) && level.arenaflag.ownerteam != self.team )
	{
		return true;
	}

	if ( level.gametype == "vip" && isdefined( self.isvip ) && self.isvip && isdefined( level.extractionzone ) )
	{
		return true;
	}

	return false;
}

/*
	Arena, Search & Destroy and One-Flag CTF have valuable lives. During persistent
	air support, only the player who must perform the immediate win-condition may
	stay exposed; teammates are allowed to preserve their life in air cover.
	Other bot systems still use bot_has_critical_objective_need(), so this narrower
	rule changes only the air-streak decision.
*/
bot_air_streak_has_critical_objective()
{
	if ( self HasPriorityObjective() || self isPlanting() || self isDefusing() || self isBombCarrier() || self isFlagCarrier() || self BotActionIs( "critical_objective" ) )
	{
		return true;
	}

	if ( level.gametype == "koth" && self bot_hq_has_immediate_objective_role() )
	{
		return true;
	}

	if ( level.gametype == "arena" )
	{
		if ( !isdefined( level.arenaflag ) || level.arenaflag.ownerteam == self.team )
		{
			return false;
		}

		capturer = self bot_arena_get_capturer( level.arenaflag, self.team );

		if ( isdefined( capturer ) )
		{
			return capturer == self;
		}

		// Reserve the best candidate before the Arena thread has formally claimed
		// the slot; otherwise a newly spawned Harrier could send everybody away.
		return self bot_arena_capture_candidate_rank( level.arenaflag ) == 0;
	}

	if ( level.gametype == "sd" )
	{
		if ( !isdefined( level.bombplanted ) || !level.bombplanted )
		{
			return false;
		}

		directLimit = 2;

		if ( self bot_is_competitive() )
		{
			directLimit = 1;
		}

		// These are the same leading ranks that directly defuse or collapse on an
		// active defuse. Everyone else may hold the round from protected cover.
		return self bot_get_team_rank() < directLimit;
	}

	if ( level.gametype == "oneflag" )
	{
		if ( isdefined( game[ "attackers" ] ) && self.team == game[ "attackers" ] )
		{
			otherTeam = getotherteam( self.team );

			if ( isdefined( level.teamflags ) && isdefined( level.teamflags[ otherTeam ] ) && isdefined( level.teamflags[ otherTeam ].carrier ) )
			{
				// Keep one escort moving with the carrier; the carrier itself was
				// already caught by isFlagCarrier() above and must not consume the
				// escort's rank-zero slot.
				carrier = level.teamflags[ otherTeam ].carrier;
				return self bot_get_team_role_rank_excluding( carrier ) == 0;
			}
		}
		else if ( isdefined( level.teamflags ) && isdefined( level.teamflags[ self.team ] ) && !level.teamflags[ self.team ] maps\mp\gametypes\_gameobjects::ishome() )
		{
			// One defender remains responsible for a stolen/dropped flag while the
			// rest stop donating limited lives to the aircraft.
			return self bot_get_team_rank() == 0;
		}

		return false;
	}

	return self bot_has_critical_objective_need();
}

bot_air_streak_life_is_valuable()
{
	return level.gametype == "arena" || level.gametype == "sd" || level.gametype == "oneflag";
}

/*
	Standard CTF has unlimited respawns and two continuously relevant flags. A
	regular Hind/Cobra should create pressure without making the entire team abandon
	the flag game. One-Flag CTF intentionally keeps the early shelter behavior;
	Pavelow, Chopper Gunner, AC-130 and Harrier remain cover-worthy in every mode.
*/
bot_should_seek_air_cover( streak )
{
	if ( level.gametype != "ctf" || !isdefined( streak ) || !isdefined( level.chopper ) || streak != level.chopper )
	{
		return true;
	}

	return isdefined( streak.heliType ) && streak.heliType != "";
}

// Cover is a short reaction, not a team-wide order to abandon the map.
// Use only the warning, our perks, our own life and visible team activity.
bot_accept_air_cover( streak )
{
	valuable = self bot_air_streak_life_is_valuable();
	priority = isdefined( self.pers[ "cur_kill_streak" ] ) && self.pers[ "cur_kill_streak" ] >= 6;
	manual = ( isdefined( level.ac130 ) && isdefined( level.ac130.planemodel ) && level.ac130.planemodel == streak ) ||
		( isdefined( streak.heliType ) && streak.heliType == "minigun" );

	if ( !manual && self _hasperk( "specialty_coldblooded" ) )
		return false;

	// Leave room for runners and flankers in respawning team modes.
	if ( level.teambased && !valuable )
	{
		living = 0;
		sheltering = 0;
		foreach ( mate in level.players )
		{
			if ( !isdefined( mate ) || !isalive( mate ) || mate.team != self.team )
				continue;
			living++;
			if ( isdefined( mate.bot ) && isdefined( mate.bot.air_escape_active ) && mate.bot.air_escape_active )
				sheltering++;
		}
		if ( living > 1 && ( sheltering * 2 >= living || sheltering >= living - 1 ) && !priority )
			return false;
	}

	chance = 61 + int( ( self BotGetPersonalityValue( "survival" ) - self BotGetPersonalityValue( "risk" ) ) * 0.48 );
	if ( valuable || priority )
		chance += 23;
	if ( manual )
		chance += 12;
	if ( self BotGetPersonalityValue( "objective" ) > 72 && !valuable )
		chance -= 14;

	return randomint( 100 ) < clamp( chance, 18, 96 );
}

bot_air_shelter_time()
{
	duration = randomintrange( 3000, 6500 ) + self BotGetPersonalityValue( "survival" ) * 32;
	if ( self bot_air_streak_life_is_valuable() )
		duration += 4700;
	if ( isdefined( self.pers[ "cur_kill_streak" ] ) && self.pers[ "cur_kill_streak" ] >= 6 )
		duration += 2700;

	return duration;
}

/*
	Coarse threat tier used for response timing and FFA willingness. One-pass
	airstrikes are not returned by the persistent-air detector.
*/
bot_get_air_target_threat( streak )
{
	if ( !isdefined( streak ) )
	{
		return 1;
	}

	if ( isdefined( level.ac130 ) && isdefined( level.ac130.planemodel ) && streak == level.ac130.planemodel )
	{
		return 3;
	}

	if ( isdefined( level.chopper ) && streak == level.chopper )
	{
		return 3;
	}

	if ( isdefined( streak.model ) && streak.model == "vehicle_uav_static_mp" )
	{
		return 1;
	}

	return 2;
}

/*
	When no living teammate currently has lock-on ammunition, reserves at most one
	bot to select one of its existing anti-air classes for the next spawn. FFA uses
	an independent personal decision and never shares this reservation.
*/
bot_request_adaptive_air_class( streak )
{
	if ( gettime() < self.bot.aa_class_check_time )
	{
		return;
	}

	self.bot.aa_class_check_time = gettime() + 3000;

	if ( !getdvarint( "bots_play_adaptive_loadouts" ) || !isdefined( streak ) || isdefined( self getLockonAmmo() ) || self chooseAntiAirClass() == "" || ( isdefined( self.bot_aa_class_assigned ) && gettime() < self.bot_aa_class_until ) )
	{
		return;
	}

	if ( !level.teambased )
	{
		factor = self BotGetDecisionFactor();
		chance = 12 + int( factor * 30 );
		roll = int( abs( self.bot.route_seed + streak getentitynumber() * 41 + self.deaths * 17 ) ) % 100;

		if ( roll < chance )
		{
			self.bot_aa_class_assigned = true;
			self.bot_aa_class_until = gettime() + 90000;
			self.bot_change_class = undefined;
			self BotDecisionLog( "air_attack", "reserve_class", "ffa" );
		}

		return;
	}

	myScore = self.pers[ "bots" ][ "skill" ][ "base" ] * 100 - self getentitynumber();

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !player is_bot() || !isdefined( player.team ) || player.team != self.team )
		{
			continue;
		}

		if ( isdefined( player.bot_aa_class_assigned ) && gettime() < player.bot_aa_class_until )
		{
			return;
		}

		if ( isalive( player ) && isdefined( player getLockonAmmo() ) )
		{
			return;
		}

		if ( player == self || !isalive( player ) || player.bot_lock_goal || player HasPriorityObjective() || player isBombCarrier() || player isFlagCarrier() || player chooseAntiAirClass() == "" )
		{
			continue;
		}

		playerScore = player.pers[ "bots" ][ "skill" ][ "base" ] * 100 - player getentitynumber();

		if ( playerScore > myScore )
		{
			return;
		}
	}

	self.bot_aa_class_assigned = true;
	self.bot_aa_class_until = gettime() + 90000;
	self.bot_change_class = undefined;
	self BotDecisionLog( "air_attack", "reserve_class", "team" );
}

/*
	Scores this bot as the team's exposed anti-air player. A real lock-on launcher,
	usable ammunition and a clear firing lane dominate skill, so the role follows
	the loadout instead of always selecting the strongest aimer.
*/
bot_get_air_defender_score( streak )
{
	if ( self.bot.air_attack_active )
	{
		if ( isdefined( self.bot.air_attack_target ) && self.bot.air_attack_target == streak )
		{
			return 100000;
		}

		return -1;
	}

	if ( !isdefined( streak ) || !entIsVehicle( streak ) || self.bot.air_escape_active || self.bot.vehicle_attack_active || self bot_air_streak_has_critical_objective() || self isusingremote() || self BotIsFrozen() || self inLastStand() || gettime() < self.bot.air_attack_cooldown )
	{
		return -1;
	}

	if ( isdefined( streak.health ) && streak.health <= 0 )
	{
		return -1;
	}

	launcher = self getLockonAmmo();

	if ( !isdefined( launcher ) || ( launcher == "javelin_mp" && self isemped() ) )
	{
		return -1;
	}

	if ( !bullettracepassed( self geteye(), streak.origin, false, streak ) )
	{
		return -1;
	}

	score = 3000;

	if ( maps\mp\bots\_bw_secondary::isLockOnly( launcher ) )
	{
		score += 900;
	}
	else if ( maps\mp\bots\_bw_secondary::freeAim( launcher ) )
	{
		score += 650;
	}
	else
	{
		score += 450;
	}

	score += self getammocount( launcher ) * 100;
	score += self.pers[ "bots" ][ "skill" ][ "base" ] * 35;
	score -= int( distance( self.origin, streak.origin ) / 24 );

	if ( self _hasperk( "specialty_coldblooded" ) )
	{
		score += 180;
	}

	return score;
}

/*
	Deterministically elects a small number of launcher bots. Every bot sees the
	same ranking, avoiding a race where the whole team volunteers simultaneously.
*/
bot_should_attack_air_streak( streak )
{
	attackerLimit = getdvarint( "bots_play_airstreak_attackers" );

	if ( attackerLimit <= 0 )
	{
		return false;
	}

	if ( attackerLimit > 3 )
	{
		attackerLimit = 3;
	}

	myScore = self bot_get_air_defender_score( streak );

	if ( myScore < 0 )
	{
		return false;
	}

	if ( !level.teambased )
	{
		// FFA opponents do not coordinate. Each bot makes a stable personal choice
		// for this aircraft/life, avoiding both global teamwork and per-tick rerolls.
		factor = self BotGetDecisionFactor();
		threat = self bot_get_air_target_threat( streak );
		chance = 18 + int( factor * 38 ) + threat * 4;
		roll = int( abs( self.bot.route_seed + streak getentitynumber() * 37 + self.deaths * 11 ) ) % 100;
		return roll < chance;
	}

	myNum = self getentitynumber();
	rank = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || ( level.teambased && player.team != self.team ) )
		{
			continue;
		}

		playerScore = player bot_get_air_defender_score( streak );

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank < attackerLimit;
}

/*
	Leaves normal movement goals intact, but temporarily stops the bot to expose
	itself and engage the aircraft. Once its short salvo ends it joins the bots
	seeking cover if the streak survived.
*/
bot_attack_enemy_air_streak( streak )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );

	launcher = self getLockonAmmo();

	if ( !isdefined( launcher ) || !isdefined( streak ) || ( launcher == "javelin_mp" && self isemped() ) )
	{
		self.bot.air_attack_active = false;
		self.bot.air_attack_target = undefined;
		self BotReleaseAction( "air_attack", "launcher_unavailable" );
		return;
	}

	self.bot.air_attack_active = true;
	self.bot.air_attack_target = streak;
	self notify( "kill_camp_bot" );
	self notify( "kill_follow_bot" );
	self ClearScriptAimPos();
	self SetScriptEnemy( streak, ( 0, 0, 0 ) );
	self BotNotifyBotEvent( "air_attack", "start", streak, launcher );

	if ( !self changeToWeapon( launcher ) )
	{
		if ( isdefined( self.bot.script_target ) && self.bot.script_target == streak )
		{
			self ClearScriptEnemy();
		}

		self BotNotifyBotEvent( "air_attack", "stop", streak, "switch_failed" );
		self.bot.air_attack_active = false;
		self.bot.air_attack_target = undefined;
		self.bot.air_attack_cooldown = gettime() + 1500;
		self notify( "bot_force_check_switch" );
		self BotReleaseAction( "air_attack", "switch_failed" );
		return;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	threat = self bot_get_air_target_threat( streak );
	responseDelay = 1.65 - skill * 0.12 - threat * 0.12 + randomfloatrange( 0, 0.35 );

	if ( responseDelay < 0.45 )
	{
		responseDelay = 0.45;
	}

	wait responseDelay;
	self bot_attack_vehicle( streak, launcher, randomintrange( 6, 9 ) );

	if ( isdefined( self.bot.script_target ) && self.bot.script_target == streak )
	{
		self ClearScriptEnemy();
	}

	self BotNotifyBotEvent( "air_attack", "stop", streak, launcher );
	self.bot.air_attack_active = false;
	self.bot.air_attack_target = undefined;
	self.bot.air_attack_cooldown = gettime() + 3000;
	self notify( "bot_force_check_switch" );
	self BotReleaseAction( "air_attack", "salvo_complete" );
}

/*
	Scores how well a camp waypoint is protected from the sky and from the current
	aircraft's direct line of sight. Lower is safer.
*/
bot_get_air_cover_protection( campSpot, streak )
{
	offsets = [];
	offsets[ offsets.size ] = ( 0, 0, 0 );
	offsets[ offsets.size ] = ( 48, 0, 0 );
	offsets[ offsets.size ] = ( -48, 0, 0 );
	offsets[ offsets.size ] = ( 0, 48, 0 );
	offsets[ offsets.size ] = ( 0, -48, 0 );
	roofHits = 0;

	for ( i = 0; i < offsets.size; i++ )
	{
		start = campSpot.origin + offsets[ i ] + ( 0, 0, 32 );

		if ( !maps\mp\bots\_bw_field::clearApproach( start, undefined ) )
		{
			roofHits++;
		}
	}

	if ( roofHits >= 3 )
	{
		return 0;
	}

	if ( roofHits )
	{
		return 1;
	}

	if ( isdefined( streak ) && !bullettracepassed( streak.origin, campSpot.origin + ( 0, 0, 42 ), false, streak ) )
	{
		return 2;
	}

	return 3;
}

/*
	Chooses the nearest waypoint in the safest protection class and spreads
	teammates over equivalent shelters when possible.
*/
bot_get_air_cover_waypoint( streak )
{
	indices = getWaypointsOfType( "camp" );
	bestIndex = -1;
	bestProtection = 4;
	bestScore = 2147483647;

	for ( i = 0; i < indices.size; i++ )
	{
		index = indices[ i ];

		if ( index == self.bot.air_cover_failed_wp && gettime() < self.bot.air_cover_failed_until )
		{
			continue;
		}

		campSpot = getWaypointForIndex( index );

		if ( !isdefined( campSpot ) )
		{
			continue;
		}

		score = distance( self.origin, campSpot.origin );
		if ( score > 1750 )
			continue;

		protection = self bot_get_air_cover_protection( campSpot, streak );
		if ( protection == 3 || protection > bestProtection )
			continue;

		for ( j = 0; j < level.players.size; j++ )
		{
			player = level.players[ j ];

			if ( !level.teambased || !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team )
			{
				continue;
			}

			if ( isdefined( player.bot.air_cover_wp ) && player.bot.air_cover_wp == index )
			{
				score += 640;
			}
		}

		if ( protection > bestProtection || ( protection == bestProtection && score >= bestScore ) )
		{
			continue;
		}

		bestProtection = protection;
		bestScore = score;
		bestIndex = index;
	}

	return bestIndex;
}

/*
	Releases state owned by the air-streak escape behavior.
*/
bot_finish_air_streak_escape()
{
	self ClearScriptGoal();
	self ClearScriptAimPos();
	self.bot_lock_goal = false;
	self.bot.air_escape_active = false;
	self.bot.air_cover_wp = -1;
	self notify( "kill_camp_bot" );
	self notify( "kill_goal" );
	self BotReleaseAction( "survive", "air_clear" );
}

/*
	Yields an existing shelter run to a newly critical objective without clearing
	the new objective's goal, lock or critical-action lease.
*/
bot_yield_air_escape_to_objective()
{
	objectiveAlreadyOwnsGoal = self HasPriorityObjective() || self BotActionIs( "critical_objective" );

	if ( !objectiveAlreadyOwnsGoal )
	{
		self ClearScriptGoal();
		self.bot_lock_goal = false;
	}

	self ClearScriptAimPos();
	self.bot.air_escape_active = false;
	self.bot.air_cover_wp = -1;
	self BotReleaseAction( "survive", "critical_objective" );
	self BotDecisionLog( "air_cover", "yield", "critical_objective" );
}

/*
	Preempts normal roaming and runs to a protected existing camp waypoint.
*/
bot_escape_enemy_air_streak( streak )
{
	self endon( "death" );
	self endon( "disconnect" );

	coverIndex = self bot_get_air_cover_waypoint( streak );

	if ( coverIndex < 0 )
	{
		retryDelay = 2000;

		if ( self bot_air_streak_life_is_valuable() )
		{
			retryDelay = 750;
		}

		self.bot.air_escape_retry_time = gettime() + retryDelay;
		self.bot.air_escape_active = false;
		self BotReleaseAction( "survive", "no_air_cover" );
		return;
	}

	campSpot = getWaypointForIndex( coverIndex );
	self.bot.air_cover_wp = coverIndex;
	self.bot_lock_goal = true;
	self notify( "kill_camp_bot" );
	self notify( "kill_follow_bot" );
	self notify( "kill_goal" );
	self ClearScriptAimPos();
	self ClearScriptEnemy();
	self ClearBotJavelinLocation();
	self notify( "kill_goal" );
	self BotNotifyBotEvent( "air_cover", "go", campSpot, streak );
	arriveBy = gettime() + 11500;

	for ( ;; )
	{
		if ( self bot_air_streak_has_critical_objective() )
		{
			self bot_yield_air_escape_to_objective();
			return;
		}

		self.bot_lock_goal = true;
		self SetScriptGoal( campSpot.origin, 32 );
		remaining = arriveBy - gettime();
		if ( remaining <= 0 )
		{
			result = "timeout";
			break;
		}

		result = self waittill_any_timeout( remaining * 0.001, "goal", "bad_path", "new_goal" );

		if ( result != "new_goal" )
		{
			break;
		}

		if ( self bot_air_streak_has_critical_objective() )
		{
			self bot_yield_air_escape_to_objective();
			return;
		}

		activeStreak = self bot_get_enemy_air_streak();

		if ( !isdefined( activeStreak ) || !self bot_should_seek_air_cover( activeStreak ) )
		{
			self bot_finish_air_streak_escape();
			return;
		}

	}

	if ( result != "goal" )
	{
		if ( result == "bad_path" || result == "timeout" )
		{
			self.bot.air_escape_retry_time = gettime() + randomintrange( 2600, 4700 );
			self.bot.air_cover_failed_wp = coverIndex;
			failedDelay = 5000;

			if ( self bot_air_streak_life_is_valuable() )
			{
				failedDelay = 2500;
			}

			self.bot.air_cover_failed_until = gettime() + failedDelay;
		}

		self bot_finish_air_streak_escape();
		return;
	}

	self BotNotifyBotEvent( "air_cover", "start", campSpot, streak );
	self BotSetStance( "crouch" );
	// The active aircraft can be replaced without a clear frame between
	// waves. Keep a personal exit time independent of the aircraft's life.
	leaveBy = gettime() + self bot_air_shelter_time();
	nextCheck = gettime() + randomintrange( 1450, 3100 );

	if ( isdefined( campSpot.angles ) )
	{
		self SetScriptAimPos( campSpot.origin + anglestoforward( campSpot.angles ) * 2048 );
	}

	while ( gettime() < leaveBy )
	{
		if ( gettime() >= nextCheck && isdefined( campSpot.angles ) && !self hasThreat() )
		{
			nextCheck = gettime() + randomintrange( 1300, 3050 );
			angles = campSpot.angles + ( randomfloatrange( -3, 3 ), randomfloatrange( -23, 23 ), 0 );
			self SetScriptAimPos( self geteye() + anglestoforward( angles ) * 1400 );
		}
		activeStreak = self bot_get_enemy_air_streak();

		if ( !isdefined( activeStreak ) || !self bot_should_seek_air_cover( activeStreak ) )
		{
			break;
		}

		wait 0.25;

		if ( self bot_air_streak_has_critical_objective() )
		{
			self BotNotifyBotEvent( "air_cover", "stop", campSpot, streak );
			self bot_yield_air_escape_to_objective();
			return;
		}
	}

	self BotNotifyBotEvent( "air_cover", "stop", campSpot, streak );
	self.bot.air_escape_retry_time = gettime() + randomintrange( 8000, 16000 );
	if ( self bot_air_streak_life_is_valuable() )
		self.bot.air_escape_retry_time = gettime() + randomintrange( 3500, 7000 );

	self bot_finish_air_streak_escape();
}

/*
	Detects persistent enemy aircraft quickly. Objective use animations are allowed
	to finish, after which the shelter goal takes priority over normal behavior.
*/
bot_air_streak_avoidance()
{
	self endon( "death" );
	self endon( "disconnect" );

	for ( ;; )
	{
		if ( self bot_air_streak_life_is_valuable() )
		{
			wait 0.1;
		}
		else
		{
			wait 0.25;
		}

		if ( self.bot.air_escape_active || self.bot.air_attack_active || self.bot.vehicle_attack_active || self isusingremote() || self BotIsFrozen() || self inLastStand() || self bot_air_streak_has_critical_objective() || !getdvarint( "bots_play_move" ) )
		{
			continue;
		}

		streak = self bot_get_enemy_air_streak();

		if ( !isdefined( streak ) )
		{
			continue;
		}

		self bot_request_adaptive_air_class( streak );

		if ( self bot_should_attack_air_streak( streak ) )
		{
			if ( !self BotTryClaimAction( "air_attack", 12000, 2500, "enemy_air" ) )
			{
				continue;
			}

			self.bot.air_attack_active = true;
			self.bot.air_attack_target = streak;
			self thread bot_attack_enemy_air_streak( streak );
			continue;
		}

		if ( gettime() < self.bot.air_escape_retry_time || !self bot_should_seek_air_cover( streak ) )
			continue;

		if ( !self bot_accept_air_cover( streak ) )
		{
			self.bot.air_escape_retry_time = gettime() + randomintrange( 3950, 7300 );
			continue;
		}

		if ( self BotTryClaimAction( "survive", 30000, 3500, "enemy_air" ) )
		{
			self.bot.air_escape_active = true;

			if ( self bot_air_streak_life_is_valuable() )
			{
				self BotDecisionLog( "air_cover", "early", level.gametype );
			}

			self thread bot_escape_enemy_air_streak( streak );
		}
	}
}

/*
	Bot logic for bot determining to camp.
*/
bot_think_camp_loop()
{
	campIndices = self waypointsNear( getWaypointsOfType( "camp" ), 1024 );
	validCamps = [];

	// Do not turn a spawn-adjacent decorative camp node into a 30-second opening
	// hold. Filter once so a valid alternative cannot be missed by repeated rolls.
	for ( campIndex = 0; campIndex < campIndices.size; campIndex++ )
	{
		candidate = getWaypointForIndex( campIndices[ campIndex ] );

		if ( !isdefined( candidate ) )
		{
			continue;
		}

		if ( self.bot.life_active_time && gettime() - self.bot.life_active_time < 25000 &&
			isdefined( self.bot.life_spawn_origin ) && distancesquared( candidate.origin, self.bot.life_spawn_origin ) < 700 * 700 )
		{
			continue;
		}

		validCamps[ validCamps.size ] = campIndices[ campIndex ];
	}

	if ( !validCamps.size )
	{
		return;
	}

	campSpot = getWaypointForIndex( random( validCamps ) );
	
	if ( !isdefined( campSpot ) )
	{
		return;
	}

	if ( !self BotTryClaimAction( "utility", 20000, 2000, "camp" ) )
	{
		return;
	}
	
	campValue = self BotGetPersonalityValue( "camp" );
	time = randomintrange( 12 + int( campValue * 0.18 ), 28 + int( campValue * 0.52 ) );
	
	self BotNotifyBotEvent( "camp", "go", campSpot, time );
	
	self SetScriptGoal( campSpot.origin, 16 );
	
	ret = self bot_wait_for_script_goal();
	
	if ( ret != "goal" )
	{
		self BotReleaseAction( "utility", "camp_path_failed" );
		return;
	}
	
	self BotNotifyBotEvent( "camp", "start", campSpot, time );
	
	self thread killCampAfterTime( time );
	self CampAtSpot( campSpot.origin, campSpot.origin + anglestoforward( campSpot.angles ) * 2048 );

	self BotNotifyBotEvent( "camp", "stop", campSpot, time );
	self BotReleaseAction( "utility", "camp_finished" );
}

/*
	Bot logic for bot determining to camp.
*/
bot_think_camp()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	for ( ;; )
	{
		wait randomintrange( 4, 7 );

		// Prematch time does not count. Every bot first gets a real opening route
		// before ordinary personality camping may claim the utility action.
		if ( !self.bot.life_active_time || gettime() - self.bot.life_active_time < 12000 )
		{
			continue;
		}

		if ( self HasScriptGoal() || self.bot_lock_goal || self HasScriptAimPos() || self BotPersonalityCriticalObjective() )
		{
			continue;
		}

		campChance = ( self.pers[ "bots" ][ "behavior" ][ "camp" ] + self BotGetPersonalityValue( "camp" ) ) / 2;

		if ( randomint( 100 ) > campChance )
		{
			continue;
		}
		
		self bot_think_camp_loop();
	}
}

/*
	Kills the camping thread when time
*/
killCampAfterTime( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "kill_camp_bot" );
	
	timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;
	
	while ( time > 0 && timeleft >= 60 )
	{
		wait 1;
		timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;
		time--;
	}
	
	wait 0.05;
	
	self ClearScriptGoal();
	self ClearScriptAimPos();
	
	self notify( "kill_camp_bot" );
}

/*
	Kills the camping thread when ent gone
*/
killCampAfterEntGone( ent )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "kill_camp_bot" );
	
	for ( ;; )
	{
		wait 0.05;
		
		if ( !isdefined( ent ) )
		{
			break;
		}
	}
	
	self ClearScriptGoal();
	self ClearScriptAimPos();
	
	self notify( "kill_camp_bot" );
}

/*
	Camps at the spot
*/
CampAtSpot( origin, anglePos )
{
	self endon( "kill_camp_bot" );
	
	self SetScriptGoal( origin, 64 );
	
	if ( isdefined( anglePos ) )
	{
		self SetScriptAimPos( anglePos );
	}
	
	self waittill( "new_goal" );
	self ClearScriptAimPos();
	
	self notify( "kill_camp_bot" );
}

/*
	Bot logic for bot determining to follow another player.
*/
bot_choose_combat_class_follow( follows )
{
	combatClass = self BotGetCombatClass();

	if ( combatClass != "objective_bodyguard" && combatClass != "bait_and_trade" )
	{
		return random( follows );
	}

	best = undefined;
	bestScore = -1;

	for ( i = 0; i < follows.size; i++ )
	{
		player = follows[ i ];
		score = randomint( 20 );

		if ( combatClass == "objective_bodyguard" )
		{
			if ( player isBombCarrier() || player isFlagCarrier() )
			{
				score += 1000;
			}

			if ( player isPlanting() || player isDefusing() )
			{
				score += 800;
			}

			if ( player is_bot() && isdefined( player.pers[ "bots" ][ "personality" ] ) )
			{
				score += player BotGetPersonalityValue( "objective" );
			}
		}
		else
		{
			if ( isdefined( player.bots_firing ) && player.bots_firing )
			{
				score += 500;
			}

			if ( player is_bot() && isdefined( player.pers[ "bots" ][ "personality" ] ) )
			{
				score += player BotGetPersonalityValue( "aggression" ) * 2;
			}
		}

		if ( !isdefined( best ) || score > bestScore )
		{
			best = player;
			bestScore = score;
		}
	}

	return best;
}

bot_think_follow_loop()
{
	follows = [];
	distSq = self.pers[ "bots" ][ "skill" ][ "help_dist" ] * self.pers[ "bots" ][ "skill" ][ "help_dist" ];

	for ( i = level.players.size - 1; i >= 0; i-- )
	{
		player = level.players[ i ];

		if ( player == self )
		{
			continue;
		}

		if ( !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( player.team != self.team )
		{
			continue;
		}
		
		if ( distancesquared( player.origin, self.origin ) > distSq )
		{
			continue;
		}
		
		follows[ follows.size ] = player;
	}
	
	toFollow = self bot_choose_combat_class_follow( follows );
	
	if ( !isdefined( toFollow ) )
	{
		return;
	}
	
	time = randomintrange( 10, 20 );
	actionName = "utility";

	if ( self BotCombatClassIs( "objective_bodyguard" ) || self BotCombatClassIs( "bait_and_trade" ) )
	{
		time = randomintrange( 18, 31 );
		actionName = "support";
	}

	if ( !self BotTryClaimAction( actionName, time * 1000, 1500, "follow_teammate" ) )
	{
		return;
	}

	self BotNotifyBotEvent( "follow", "start", toFollow, time );
	
	self thread killFollowAfterTime( time );
	self followPlayer( toFollow );
	
	self BotNotifyBotEvent( "follow", "stop", toFollow, time );
	self BotReleaseAction( actionName, "follow_finished" );
}

/*
	Bot logic for bot determining to follow another player.
*/
bot_think_follow()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	for ( ;; )
	{
		wait randomintrange( 3, 5 );

		if ( !self.bot.life_active_time || gettime() - self.bot.life_active_time < 10000 )
		{
			continue;
		}

		if ( self HasScriptGoal() || self.bot_lock_goal || self HasScriptAimPos() || self BotPersonalityCriticalObjective() )
		{
			continue;
		}
		
		followChance = ( self.pers[ "bots" ][ "behavior" ][ "follow" ] + self BotGetPersonalityValue( "teamwork" ) ) / 2;

		if ( self BotCombatClassIs( "objective_bodyguard" ) || self BotCombatClassIs( "bait_and_trade" ) )
		{
			followChance = 92;
		}

		if ( randomint( 100 ) > followChance )
		{
			continue;
		}
		
		if ( !level.teambased )
		{
			continue;
		}
		
		self bot_think_follow_loop();
	}
}

/*
	Kills follow when new goal
*/
watchForFollowNewGoal()
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "kill_follow_bot" );
	
	for ( ;; )
	{
		self waittill( "new_goal" );
		
		if ( !isdefined( self.bot_was_follow_script_update ) )
		{
			break;
		}
	}
	
	self ClearScriptAimPos();
	self notify( "kill_follow_bot" );
}

/*
	Kills follow when time
*/
killFollowAfterTime( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "kill_follow_bot" );
	
	wait time;
	
	self ClearScriptGoal();
	self ClearScriptAimPos();
	self notify( "kill_follow_bot" );
}

/*
	Determine bot to follow a player
*/
followPlayer( who )
{
	self endon( "kill_follow_bot" );
	
	self thread watchForFollowNewGoal();
	followDist = 32;

	if ( self BotCombatClassIs( "objective_bodyguard" ) )
	{
		followDist = 96;
	}
	else if ( self BotCombatClassIs( "bait_and_trade" ) )
	{
		followDist = 160;
	}
	
	for ( ;; )
	{
		wait 0.05;
		
		if ( !isdefined( who ) || !isreallyalive( who ) )
		{
			break;
		}
		
		self SetScriptAimPos( who.origin + ( 0, 0, 42 ) );
		myGoal = self GetScriptGoal();
		
		if ( isdefined( myGoal ) && distancesquared( myGoal, who.origin ) < ( followDist + 32 ) * ( followDist + 32 ) )
		{
			continue;
		}
		
		self.bot_was_follow_script_update = true;
		self SetScriptGoal( who.origin, followDist );
		waittillframeend;
		self.bot_was_follow_script_update = undefined;
		
		self waittill_either( "goal", "bad_path" );
	}
	
	self ClearScriptGoal();
	self ClearScriptAimPos();
	
	self notify( "kill_follow_bot" );
}

/*
	Bots thinking of using one man army and blast shield
*/
bot_perk_think_loop()
{
	for ( ; self _hasperk( "specialty_blastshield" ); )
	{
		if ( !self _hasperk( "_specialty_blastshield" ) )
		{
			if ( randomint( 100 ) < 65 )
			{
				break;
			}
			
			self _setperk( "_specialty_blastshield" );
		}
		else
		{
			if ( randomint( 100 ) < 90 )
			{
				break;
			}
			
			self _unsetperk( "_specialty_blastshield" );
		}
		
		break;
	}
	
	for ( ; self _hasperk( "specialty_onemanarmy" ) && self hasweapon( "onemanarmy_mp" ); )
	{
		if ( self hasThreat() || self HasBotJavelinLocation() )
		{
			break;
		}
		
		if ( self inLastStand() && !self inFinalStand() )
		{
			break;
		}
		
		anyWeapout = false;
		weaponsList = self getweaponslistall();
		
		for ( i = 0; i < weaponsList.size; i++ )
		{
			weap = weaponsList[ i ];
			
			if ( self getammocount( weap ) || weap == "onemanarmy_mp" )
			{
				continue;
			}
			
			anyWeapout = true;
		}
		
		if ( self BotCombatClassIs( "one_man_army_explosives" ) )
		{
			if ( ( !anyWeapout && randomint( 100 ) < 65 ) || randomint( 100 ) < 5 )
			{
				break;
			}
		}
		else if ( ( !anyWeapout && randomint( 100 ) < 90 ) || randomint( 100 ) < 10 )
		{
			break;
		}
		
		class = self chooseRandomClass();
		
		self.bot_oma_class = class;
		
		if ( !self changeToWeapon( "onemanarmy_mp" ) )
		{
			self.bot_oma_class = undefined;
			break;
		}
		
		self BotFreezeControls( true );
		wait 1;
		self BotFreezeControls( false );
		
		self notify ( "menuresponse", game[ "menu_onemanarmy" ], self.bot_oma_class );
		
		self waittill_any_timeout ( 10, "changed_kit" );
		break;
	}
}

/*
	Bots thinking of using one man army and blast shield
*/
bot_perk_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	for ( ;; )
	{
		wait randomintrange( 5, 7 );
		
		if ( self isusingremote() )
		{
			continue;
		}
		
		if ( self BotIsFrozen() )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		self bot_perk_think_loop();
	}
}

bot_begin_delayed_weapon_action( data, minWait, maxWait, actionType )
{
	if ( data.dofastcontinue )
	{
		data.dofastcontinue = false;
		return true;
	}

	wait randomintrange( minWait, maxWait );
	chance = ( self.pers[ "bots" ][ "behavior" ][ "nade" ] + self BotGetPersonalityValue( "utility" ) ) / 4;
	combatClass = self BotGetCombatClass();
	maxChance = 35;

	if ( actionType == "tube" && ( combatClass == "noobtuber" || combatClass == "one_man_army_explosives" ) )
	{
		chance += 45;
		maxChance = 80;
	}
	else if ( actionType == "grenade" && combatClass == "tactical_grenadier" )
	{
		chance += 35;
		maxChance = 75;
	}
	else if ( actionType == "equipment" && combatClass == "combat_engineer" )
	{
		chance += 35;
		maxChance = 75;
	}
	else if ( ( actionType == "tube" || actionType == "grenade" ) && combatClass == "anti_camper_breacher" )
	{
		chance += 18;
		maxChance = 55;
	}

	if ( chance > maxChance )
	{
		chance = maxChance;
	}

	return randomint( 100 ) <= chance;
}

bot_can_use_aimed_weapon( allowLastStandOffhand, allowPlayerThreat )
{
	if ( ( self hasThreat() && !allowPlayerThreat ) || self HasBotJavelinLocation() || self HasScriptAimPos() || self BotIsFrozen() || self IsBotFragging() || self IsBotSmoking() )
	{
		return false;
	}

	if ( self isDefusing() || self isPlanting() || self isusingremote() )
	{
		return false;
	}

	if ( self inLastStand() && !self inFinalStand() && ( !allowLastStandOffhand || !self _hasperk( "specialty_laststandoffhand" ) ) )
	{
		return false;
	}

	return true;
}

bot_try_weapon_waypoint( data, waypointType, eventName, weapon )
{
	waypoint = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( waypointType ), 1024 ) ) );

	if ( !isdefined( waypoint ) || self HasScriptGoal() || self.bot_lock_goal )
	{
		return false;
	}

	self BotNotifyBotEvent( eventName, "go", waypoint, weapon );
	self SetScriptGoal( waypoint.origin, 16 );
	result = self bot_wait_for_script_goal();

	if ( result == "goal" )
	{
		data.dofastcontinue = true;
	}

	return true;
}

bot_get_forward_projectile_location( traceRange, maxDistance, arcDivisor )
{
	myEye = self geteye();
	trace = bullettrace( myEye, myEye + anglestoforward( self getplayerangles() ) * traceRange, false, self );
	location = trace[ "position" ];
	dist = distancesquared( self.origin, location );

	if ( dist < level.bots_mingrenadedistance || dist > maxDistance )
	{
		return undefined;
	}

	if ( !bullettracepassed( self.origin + ( 0, 0, 5 ), self.origin + ( 0, 0, 2048 ), false, self ) || !bullettracepassed( location + ( 0, 0, 5 ), location + ( 0, 0, 2048 ), false, self ) )
	{
		return undefined;
	}

	return location + ( 0, 0, dist / arcDivisor );
}

/*
	Bots thinking of using a noobtube
*/
bot_use_tube_think_loop( data )
{
	if ( !self bot_begin_delayed_weapon_action( data, 3, 7, "tube" ) )
	{
		return;
	}
	
	tube = self getValidTube();

	if ( !isdefined( tube ) )
	{
		return;
	}

	combatClass = self BotGetCombatClass();
	allowPlayerThreat = false;

	if ( ( combatClass == "noobtuber" || combatClass == "one_man_army_explosives" ) && self hasThreat() && isplayer( self getThreat() ) )
	{
		allowPlayerThreat = true;
	}

	if ( !self bot_can_use_aimed_weapon( false, allowPlayerThreat ) )
	{
		return;
	}

	loc = undefined;

	if ( ( combatClass == "noobtuber" || combatClass == "one_man_army_explosives" ) && self hasThreat() )
	{
		threat = self getThreat();

		if ( isplayer( threat ) && self.bot.target.trace_time )
		{
			targetPos = self.bot.target.last_seen_pos + self.bot.target.last_seen_velocity * 0.18;
			targetDist = distancesquared( self.origin, targetPos );
			targetAim = targetPos + ( 0, 0, self getplayerviewheight() + targetDist / 16000 );

			if ( targetDist > level.bots_mingrenadedistance && self botGrenadeIsSafe( targetPos, tube ) && bullettracepassed( self geteye(), targetAim, false, threat ) )
			{
				loc = targetAim;
			}
		}
	}

	nearWaypoint = self nearAnyOfWaypoints( 128, getWaypointsOfType( "tube" ) );

	if ( !isdefined( loc ) && !nearWaypoint && self bot_try_weapon_waypoint( data, "tube", "tube", tube ) )
	{
		return;
	}

	if ( !isdefined( loc ) && !nearWaypoint )
	{
		loc = self bot_get_forward_projectile_location( 900 * 5, level.bots_maxgrenadedistance * 5, 16000 );
	}
	else if ( !isdefined( loc ) )
	{
		tubeWp = getWaypointForIndex( self getNearestWaypointOfWaypoints( getWaypointsOfType( "tube" ) ) );
		loc = tubeWp.origin + anglestoforward( tubeWp.angles ) * 2048;
	}
	
	if ( !isdefined( loc ) )
	{
		return;
	}
	
	self BotNotifyBotEvent( "tube", "start", loc, tube );
	
	self SetScriptAimPos( loc );
	self BotStopMoving( true );
	wait 1;
	
	if ( self changeToWeapon( tube ) )
	{
		self thread fire_current_weapon();
		self waittill_any_timeout( 5, "missile_fire", "weapon_change" );
		self notify( "stop_firing_weapon" );
	}
	
	self ClearScriptAimPos();
	self BotStopMoving( false );
}

/*
	Bots thinking of using a noobtube
*/
bot_use_tube_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.dofastcontinue = false;
	
	for ( ;; )
	{
		self bot_use_tube_think_loop( data );
	}
}

/*
	Bots thinking of using claymores and TIs
*/
bot_use_equipment_think_loop( data )
{
	if ( !self bot_begin_delayed_weapon_action( data, 2, 4, "equipment" ) )
	{
		return;
	}
	
	nade = undefined;
	
	if ( self getammocount( "claymore_mp" ) )
	{
		nade = "claymore_mp";
	}
	
	if ( self getammocount( "flare_mp" ) )
	{
		nade = "flare_mp";
	}
	
	if ( self getammocount( "c4_mp" ) )
	{
		nade = "c4_mp";
	}
	
	if ( !isdefined( nade ) )
	{
		return;
	}
	
	if ( !self bot_can_use_aimed_weapon( true, false ) )
	{
		return;
	}
	
	loc = undefined;
	
	nearWaypoint = self nearAnyOfWaypoints( 128, getWaypointsOfType( "claymore" ) );

	if ( !nearWaypoint && self bot_try_weapon_waypoint( data, "claymore", "equ", nade ) )
	{
		return;
	}

	if ( !nearWaypoint )
	{
		myEye = self geteye();
		loc = myEye + anglestoforward( self getplayerangles() ) * 256;

		if ( !bullettracepassed( myEye, loc, false, self ) )
		{
			return;
		}
	}
	else
	{
		clayWp = getWaypointForIndex( self getNearestWaypointOfWaypoints( getWaypointsOfType( "claymore" ) ) );
		loc = clayWp.origin + anglestoforward( clayWp.angles ) * 2048;
	}
	
	if ( !isdefined( loc ) )
	{
		return;
	}
	
	self BotNotifyBotEvent( "equ", "start", loc, nade );
	
	self SetScriptAimPos( loc );
	self BotStopMoving( true );
	wait 1;
	
	self botThrowGrenade( nade, 0.05 );
	
	self ClearScriptAimPos();
	self BotStopMoving( false );
}

/*
	Bots thinking of using claymores and TIs
*/
bot_use_equipment_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.dofastcontinue = false;
	
	for ( ;; )
	{
		self bot_use_equipment_think_loop( data );
	}
}

/*
	Bots thinking of using grenades
*/
bot_use_grenade_think_loop( data )
{
	if ( !self bot_begin_delayed_weapon_action( data, 4, 7, "grenade" ) )
	{
		return;
	}
	
	nade = self getValidGrenade();
	
	if ( !isdefined( nade ) )
	{
		return;
	}
	
	if ( !self bot_can_use_aimed_weapon( true, false ) )
	{
		return;
	}

	loc = undefined;

	nearWaypoint = self nearAnyOfWaypoints( 128, getWaypointsOfType( "grenade" ) );

	if ( !nearWaypoint && self bot_try_weapon_waypoint( data, "grenade", "nade", nade ) )
	{
		return;
	}

	if ( !nearWaypoint )
	{
		loc = self bot_get_forward_projectile_location( 900, level.bots_maxgrenadedistance, 3000 );
	}
	else
	{
		nadeWp = getWaypointForIndex( self getNearestWaypointOfWaypoints( getWaypointsOfType( "grenade" ) ) );
		loc = nadeWp.origin + anglestoforward( nadeWp.angles ) * 2048;
	}
	
	if ( !isdefined( loc ) )
	{
		return;
	}

	smartNade = self getBestGrenadeForPosition( loc, false );

	if ( isdefined( smartNade ) )
	{
		nade = smartNade;
	}
	
	self BotNotifyBotEvent( "nade", "start", loc, nade );
	
	self SetScriptAimPos( loc );
	self BotStopMoving( true );
	self botWaitForAimPosition( loc, 1.5 );
	
	time = self botGetGrenadeCookTime( nade, loc );
	
	self botThrowGrenade( nade, time );
	
	self ClearScriptAimPos();
	self BotStopMoving( false );
}

/*
	Bots thinking of using grenades
*/
bot_use_grenade_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.dofastcontinue = false;
	
	for ( ;; )
	{
		self bot_use_grenade_think_loop( data );
	}
}

/*
	Bots play mw2
*/
bot_watch_think_mw2_loop()
{
	tube = self getValidTube();
	if ( !isdefined( tube ) )
		tube = self maps\mp\bots\_bw_secondary::heldLauncher( false );
	
	if ( !isdefined( tube ) )
	{
		if ( self getammocount( "at4_mp" ) )
		{
			tube = "at4_mp";
		}
		else if ( self getammocount( "rpg_mp" ) )
		{
			tube = "rpg_mp";
		}
		else
		{
			return;
		}
	}
	
	if ( self getcurrentweapon() == tube )
	{
		return;
	}
	
	chance = self.pers[ "bots" ][ "behavior" ][ "nade" ];
	
	if ( randomint( 100 ) > chance )
	{
		return;
	}
	
	self thread changeToWeapon( tube );
}

/*
	Bots play mw2
*/
bot_watch_think_mw2()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	for ( ;; )
	{
		wait randomintrange( 1, 4 );
		
		if ( self BotIsFrozen() )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		if ( self isusingremote() )
		{
			continue;
		}
		
		if ( self inLastStand() && !self inFinalStand() )
		{
			continue;
		}
		
		if ( self hasThreat() )
		{
			continue;
		}
		
		self bot_watch_think_mw2_loop();
	}
}

/*
	Bots will use gremades/wweapons while having a target while using a shield
*/
bot_watch_riot_weapons_loop()
{
	if ( !isdefined( self.bot.target ) || !self.bot.target.trace_time )
		return;

	threat = self getThreat();
	dist = self.bot.target.dist;
	curWeap = self getcurrentweapon();
	shieldBreacher = getdvarint( "bots_play_combat_classes" ) && self BotCombatClassIs( "shield_breacher" );

	if ( shieldBreacher && self BotShieldTargetFiresAtBot( threat ) )
	{
		return;
	}
	
	if ( randomint( 2 ) )
	{
		targetPos = self.bot.target.last_seen_pos;
		velocity = self.bot.target.last_seen_velocity;

		if ( lengthsquared( velocity ) > 320 * 320 )
		{
			velocity = vectornormalize( velocity ) * 320;
		}

		targetPos += velocity * 0.35;
		nade = self getBestGrenadeForPosition( targetPos, true );
		
		if ( !isdefined( nade ) )
		{
			return;
		}
		
		dist = distancesquared( targetPos, self.origin );

		if ( dist <= level.bots_mingrenadedistance || dist >= level.bots_maxgrenadedistance || !self botGrenadeIsSafe( targetPos, nade ) || !self botGrenadePathClear( targetPos, nade ) )
		{
			return;
		}
		
		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "nade" ] )
		{
			return;
		}
		
		self.bot.grenade_aim_pos = targetPos;
		self.bot.grenade_aim_nade = nade;
		aimpos = self botGetGrenadeAimPosition( targetPos, nade );
		self botWaitForAimPosition( aimpos, 0.7 );

		if ( self botGrenadeIsSafe( targetPos, nade ) && self botGrenadePathClear( targetPos, nade ) )
		{
			self botThrowGrenade( nade, self botGetGrenadeCookTime( nade, targetPos ) );
		}
		else
		{
			self.bot.grenade_aim_pos = undefined;
			self.bot.grenade_aim_nade = undefined;
		}
	}
	else
	{
		// The combat-class selector owns deliberate shield/sidearm windows. The
		// legacy random switch would otherwise fight it every two to four seconds.
		if ( shieldBreacher )
		{
			return;
		}

		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "switch" ] * 10 )
		{
			return;
		}
		
		weaponslist = self getweaponslistall();
		weap = "";
		
		while ( weaponslist.size )
		{
			weapon = weaponslist[ randomint( weaponslist.size ) ];
			weaponslist = array_remove( weaponslist, weapon );
			
			if ( !self getammocount( weapon ) )
			{
				continue;
			}
			
			if ( !isWeaponPrimary( weapon ) )
			{
				continue;
			}
			
			if ( curWeap == weapon || weapon == "none" || weapon == "" || weapon == "javelin_mp" || maps\mp\bots\_bw_secondary::isLockOnly( weapon ) || weapon == "onemanarmy_mp" )
			{
				continue;
			}
			
			weap = weapon;
			break;
		}
		
		if ( weap == "" )
		{
			return;
		}
		
		self thread changeToWeapon( weap );
	}
}

/*
	Bots will use gremades/wweapons while having a target while using a shield
*/
bot_watch_riot_weapons()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	for ( ;; )
	{
		wait randomintrange( 2, 4 );
		
		if ( self BotIsFrozen() )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		if ( self isusingremote() )
		{
			continue;
		}
		
		if ( self inLastStand() && !self inFinalStand() )
		{
			continue;
		}
		
		if ( !self hasThreat() )
		{
			continue;
		}
		
		if ( !self.hasriotshieldequipped )
		{
			continue;
		}
		
		self bot_watch_riot_weapons_loop();
	}
}

/*
	BOts thinking of using javelins
*/
bot_jav_loc_think_loop( data )
{
	if ( data.dofastcontinue )
	{
		data.dofastcontinue = false;
	}
	else
	{
		wait randomintrange( 2, 4 );
		
		chance = self.pers[ "bots" ][ "behavior" ][ "nade" ] / 2;
		
		if ( chance > 20 )
		{
			chance = 20;
		}
		
		if ( randomint( 100 ) > chance && self getcurrentweapon() != "javelin_mp" )
		{
			return;
		}
	}
	
	if ( !self getammocount( "javelin_mp" ) )
	{
		return;
	}
	
	if ( self hasThreat() || self HasBotJavelinLocation() || self HasScriptAimPos() )
	{
		return;
	}
	
	if ( self BotIsFrozen() )
	{
		return;
	}
	
	if ( self isDefusing() || self isPlanting() )
	{
		return;
	}
	
	if ( self isusingremote() )
	{
		return;
	}
	
	if ( self inLastStand() && !self inFinalStand() )
	{
		return;
	}
	
	if ( self isemped() )
	{
		return;
	}
	
	loc = undefined;
	
	if ( !self nearAnyOfWaypoints( 128, getWaypointsOfType( "javelin" ) ) )
	{
		javWp = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "javelin" ), 1024 ) ) );
		
		if ( !isdefined( javWp ) || self HasScriptGoal() || self.bot_lock_goal )
		{
			traceForward = self maps\mp\_javelin::eyetraceforward();
			
			if ( !isdefined( traceForward ) )
			{
				return;
			}
			
			loc = traceForward[ 0 ];
			
			if ( self maps\mp\_javelin::targetpointtooclose( loc ) )
			{
				return;
			}
			
			if ( !bullettracepassed( self.origin + ( 0, 0, 5 ), self.origin + ( 0, 0, 2048 ), false, self ) )
			{
				return;
			}
			
			if ( !bullettracepassed( loc + ( 0, 0, 5 ), loc + ( 0, 0, 2048 ), false, self ) )
			{
				return;
			}
		}
		else
		{
			self BotNotifyBotEvent( "jav", "go", javWp );
			
			self SetScriptGoal( javWp.origin, 16 );
			
			ret = self bot_wait_for_script_goal();
			
			if ( ret != "goal" )
			{
				return;
			}
			
			data.dofastcontinue = true;
			return;
		}
	}
	else
	{
		javWp = getWaypointForIndex( self getNearestWaypointOfWaypoints( getWaypointsOfType( "javelin" ) ) );
		loc = javWp.jav_point;
	}
	
	if ( !isdefined( loc ) )
	{
		return;
	}
	
	self BotNotifyBotEvent( "jav", "start", loc );
	
	self SetBotJavelinLocation( loc );
	
	if ( self changeToWeapon( "javelin_mp" ) )
	{
		self waittill_any_timeout( 10, "missile_fire", "weapon_change" );
	}
	
	self ClearBotJavelinLocation();
}

/*
	BOts thinking of using javelins
*/
bot_jav_loc_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.dofastcontinue = false;
	
	for ( ;; )
	{
		self bot_jav_loc_think_loop( data );
	}
}

/*
	Bots thinking of targeting equipment, c4, claymores and TIs
*/
bot_equipment_kill_think_loop()
{
	myTeam = self.pers[ "team" ];
	hasSitrep = self _hasperk( "specialty_detectexplosive" );
	grenades = getentarray( "grenade", "classname" );
	myEye = self geteye();
	myAngles = self getplayerangles();
	dist = 512 * 512;
	target = undefined;
	
	for ( i = 0; i < grenades.size; i++ )
	{
		item = grenades[ i ];
		
		if ( !isdefined( item ) )
		{
			continue;
		}
		
		if ( !isdefined( item.name ) )
		{
			continue;
		}
		
		if ( isdefined( item.owner ) && ( ( level.teambased && item.owner.team == self.team ) || item.owner == self ) )
		{
			continue;
		}
		
		if ( item.name != "c4_mp" && item.name != "claymore_mp" )
		{
			continue;
		}
		
		if ( !hasSitrep && !bullettracepassed( myEye, item.origin, false, item ) )
		{
			continue;
		}
		
		if ( getConeDot( item.origin, self.origin, myAngles ) < 0.6 )
		{
			continue;
		}
		
		if ( distancesquared( item.origin, self.origin ) < dist )
		{
			target = item;
			break;
		}
	}
	
	grenades = undefined;
	
	if ( !isdefined( target ) )
	{
		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			
			if ( player == self )
			{
				continue;
			}
			
			if ( !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( level.teambased && player.team == myTeam )
			{
				continue;
			}
			
			ti = player.setspawnpoint;
			
			if ( !isdefined( ti ) )
			{
				continue;
			}
			
			if ( !isdefined( ti.bots ) )
			{
				ti.bots = 0;
			}
			
			if ( ti.bots >= 2 )
			{
				continue;
			}
			
			if ( !hasSitrep && !bullettracepassed( myEye, ti.origin, false, ti ) )
			{
				continue;
			}
			
			if ( getConeDot( ti.origin, self.origin, myAngles ) < 0.6 )
			{
				continue;
			}
			
			if ( distancesquared( ti.origin, self.origin ) < dist )
			{
				target = ti;
				break;
			}
		}
	}
	
	if ( !isdefined( target ) )
	{
		return;
	}
	
	if ( isdefined( target.enemytrigger ) && !self HasScriptGoal() && !self.bot_lock_goal )
	{
		self BotNotifyBotEvent( "attack_equ", "go_ti", target );
		
		self SetScriptGoal( target.origin, 64 );
		self thread bot_inc_bots( target, true );
		self thread bots_watch_touch_obj( target );
		
		path = self bot_wait_for_script_goal();
		
		if ( path != "goal" || !isdefined( target ) )
		{
			return;
		}
		
		if ( randomint( 100 ) < self.pers[ "bots" ][ "behavior" ][ "camp" ] * 8 )
		{
			self BotNotifyBotEvent( "attack_equ", "camp_ti", target );
			
			self thread killCampAfterTime( randomintrange( 10, 20 ) );
			self thread killCampAfterEntGone( target );
			self CampAtSpot( target.origin, target.origin + ( 0, 0, 42 ) );
		}
		
		if ( isdefined( target ) )
		{
			self BotNotifyBotEvent( "attack_equ", "trigger_ti", target );
			self thread BotPressUse();
		}
		
		return;
	}
	
	self BotNotifyBotEvent( "attack_equ", "start", target );
	
	self SetScriptEnemy( target );
	self bot_equipment_attack( target );
	self ClearScriptEnemy();
	
	self BotNotifyBotEvent( "attack_equ", "stop", target );
}

/*
	Bots thinking of targeting equipment, c4, claymores and TIs
*/
bot_equipment_kill_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon ( "game_ended" );
	
	for ( ;; )
	{
		wait( randomintrange( 1, 3 ) );
		
		if ( self HasScriptEnemy() )
		{
			continue;
		}
		
		if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 )
		{
			continue;
		}
		
		self bot_equipment_kill_think_loop();
	}
}

/*
	Bots target the equipment for a time then stop
*/
bot_equipment_attack( equ )
{
	wait_time = randomintrange( 7, 10 );
	
	for ( i = 0; i < wait_time; i++ )
	{
		wait( 1 );
		
		if ( !isdefined( equ ) )
		{
			return;
		}
	}
}

// Listen for the action itself on every player, including the human host.
// The case has shared weapon handling sounds. Keep private button presses,
// progress and cancellation private. A tap can therefore draw a response.
bot_case_sounds( event )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( event );
		if ( !isreallyalive( self ) || !isdefined( self.team ) )
			continue;
		if ( event == "reload_start" )
		{
			if ( !self isPlanting() && !self isDefusing() && isWeaponPrimary( self getcurrentweapon() ) )
				self bot_emit_noise( "reload", 166, 2 );
			continue;
		}
		if ( event == "bomb_planted" )
		{
			self bot_emit_noise( "plant_complete", 444, 3 );
			continue;
		}
		if ( !( self isPlanting() || self isDefusing() ) )
			continue;
		if ( isdefined( self.bw_case_sound_at ) && gettime() < self.bw_case_sound_at + 650 )
			continue;
		self.bw_case_sound_at = gettime();
		// SD and DD also play the world defuse sound at the initial tap.
		// Sabotage only has the much quieter case movement at this point.
		if ( self isDefusing() && level.gametype != "sab" )
			self bot_emit_noise( "defuse_tap", 388, 4 );
		else
			self bot_emit_noise( "case_open", 208, 3 );
	}
}

bot_emit_noise( source, radius, confidence )
{
	// Freeze the sound at the source once. Listeners receive a noisy
	// estimate with their own delay and never receive a player reference.
	if ( !getdvarint( "bots_play_hearing" ) )
		return;
	pos = self.origin;
	heard = 0;
	foreach ( listener in level.players )
	{
		if ( self == listener || !isdefined( listener.bot ) || !isdefined( listener.pers[ "bots" ] ) ||
			!isdefined( listener.pers[ "bots" ][ "skill" ] ) || !isreallyalive( listener ) ||
			( level.teambased && listener.team == self.team ) || distancesquared( pos, listener.origin ) > radius * radius * 2 )
			continue;
		if ( listener bot_hear_noise( pos, source, radius, confidence ) )
			heard++;
	}
	if ( source != "reload" )
		BotAiWriteLevel( "perception", "case_noise", source, "heard=" + heard );
}

bot_hear_noise( pos, source, radius, confidence )
{
	if ( isdefined( self.bot.blinded ) || self isusingremote() || self inLastStand() || self BotIsFrozen() ||
		self maps\mp\_flashgrenades::isflashbanged() || self isStunned() || self isArtShocked() )
		return false;
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	amplified = self _hasperk( "specialty_selectivehearing" );
	if ( amplified )
		radius *= 1.35;
	if ( self.bot.issprinting || ( isdefined( self.bots_firing ) && self.bots_firing ) )
		radius *= 0.67;
	if ( abs( pos[ 2 ] - self.origin[ 2 ] ) > 104 )
		radius *= 0.65;
	if ( distancesquared( self.origin, pos ) > radius * radius )
		return false;

	eye = self geteye();
	blocked = !bullettracepassed( eye, pos + ( 0, 0, 34 ), false, self );
	if ( blocked )
		radius *= 0.55;
	if ( distancesquared( self.origin, pos ) > radius * radius )
		return false;

	attention = 52 + skill * 5;
	if ( amplified || source == "defuse_tap" )
		attention += 12;
	if ( self hasThreat() )
		attention -= 23;
	if ( randomint( 100 ) >= attention )
		return false;

	error = 65 - skill * 3;
	if ( amplified )
		error *= 0.70;
	if ( blocked )
	{
		error *= 1.6;
		pos = ( pos[ 0 ], pos[ 1 ], self.origin[ 2 ] );
	}
	estimate = BotUncertainPoint( pos, error );
	if ( !self BotRememberCue( estimate, source, confidence ) )
		return false;
	if ( source == "reload" )
		return true;

	self BotAiWrite( "perception", "bomb_sound", source, "blocked=" + blocked + ",delay_ms=" +
		( self.bot.cue_ready - gettime() ) + ",range=" + int( radius ) );
	if ( source == "plant_complete" )
		return true;

	notice = spawnstruct();
	notice.ready = self.bot.cue_ready;
	notice.pos = estimate;
	notice.until = notice.ready + randomintrange( 1850, 3170 );
	self.bot.case_notice = notice;
	self thread bot_check_case_sound( notice );
	return true;
}

bot_check_case_sound( notice )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	while ( gettime() < notice.ready )
		wait 0.05;

	if ( !isdefined( self.bot.case_notice ) || notice != self.bot.case_notice ||
		!self bot_heard_case() || self isusingremote() || self isPlanting() || self isDefusing() ||
		self HasPriorityObjective() || self hasThreat() || self BotIsFrozen() || self isBombCarrier() )
		return;
	// Release a support route, but do not override a live gunfight or a
	// player's assigned objective. An audible feint survives a quick release.
	if ( self.bot_lock_goal && self HasScriptGoal() && self BotActionIs( "objective" ) )
		self notify( "bw_order_changed" );
	self BotAiWrite( "perception", "case_check", "listen", "distance=" + int( distance( self.origin, notice.pos ) ) );
}

bot_heard_case()
{
	notice = self.bot.case_notice;
	return isdefined( notice ) && !isdefined( self.bot.blinded ) && gettime() >= notice.ready && gettime() < notice.until;
}

bot_suspects_use( site )
{
	if ( !isdefined( site ) || !isdefined( site.trigger ) )
		return false;

	if ( self bot_heard_case() && distancesquared( site.trigger.origin, self.bot.case_notice.pos ) < 236 * 236 )
		return true;

	target = self.bot.target;
	if ( !isdefined( target ) || !target.trace_time || target.no_trace_time ||
		!isdefined( target.entity ) || !isplayer( target.entity ) || !isdefined( target.last_seen_pos ) )
		return false;
	if ( distancesquared( site.trigger.origin, target.last_seen_pos ) > 220 * 220 )
		return false;
	return target.entity isPlanting() || target.entity isDefusing();
}

// Preserve the perception delay for movement as well as aim. Another
// assignment, a more urgent sound or a real sighting can supersede it.
bot_investigate_cue( pos, source, confidence, event, radius )
{
	if ( !self BotRememberCue( pos, source, confidence ) || self hasThreat() || self HasScriptGoal() || self.bot_lock_goal )
		return;

	started = gettime();
	ready = self.bot.cue_ready;
	while ( gettime() < ready )
		wait 0.05;

	if ( !isdefined( self.bot.cue_pos ) || self.bot.cue_ready != ready || self.bot.cue_source != source ||
		gettime() >= self.bot.cue_until || self hasThreat() || self HasScriptGoal() || self.bot_lock_goal ||
		self HasPriorityObjective() || self BotIsFrozen() || self isusingremote() || self inLastStand() ||
		isdefined( self.bot.blinded ) || self isStunned() || self isArtShocked() || self isPlanting() || self isDefusing() )
		return;

	self BotNotifyBotEvent( event, "start", source, "delay_ms=" + ( ready - started ), "elapsed_ms=" + ( gettime() - started ) );
	self SetScriptGoal( BotInvestigationPoint( pos ), radius );
	result = self bot_wait_for_script_goal();
	self BotNotifyBotEvent( event, "stop", source, "reason=" + result );
}

// Hear nearby movement or read an equipped heartbeat sensor.
bot_listen_to_steps_loop()
{
	if ( self isusingremote() || isdefined( self.bot.blinded ) || self HasPriorityObjective() ||
		self isStunned() || self isArtShocked() || self inLastStand() )
		return;

	now = gettime();
	amplified = self _hasperk( "specialty_selectivehearing" );
	range = level.bots_listendist * 2.45;
	if ( amplified )
		range *= 1.4;
	if ( !getdvarint( "bots_play_hearing" ) )
		range = 0;
	else if ( self.bot.issprinting || ( isdefined( self.bots_firing ) && self.bots_firing ) )
		range *= 0.67;

	sensor = issubstr( self getcurrentweapon(), "_heartbeat" ) && !self isemped() && !self.bot_isscrambled;
	if ( sensor && isdefined( self.bot.heartbeat_next ) && self.bot.heartbeat_next > now )
		sensor = false;
	if ( !sensor && !range )
		return;
	if ( sensor )
		self.bot.heartbeat_next = now + randomintrange( 2400, 3301 );

	source = "";
	best = 999999;
	heard = undefined;
	foreach ( player in level.players )
	{
		if ( player == self || ( level.teambased && self.team == player.team ) || !isreallyalive( player ) )
			continue;
		sq = distancesquared( player.origin, self.origin );
		if ( sq > 360 * 360 || sq >= best )
			continue;

		footstep = false;
		if ( sq < range * range && !player _hasperk( "specialty_quieter" ) && player isonground() && player getstance() == "stand" )
		{
			speed = lengthsquared( player getvelocity() );
			audible = range;
			if ( speed < 170 * 170 )
				audible *= 0.68;
			if ( abs( player.origin[ 2 ] - self.origin[ 2 ] ) > 104 )
				audible *= 0.65;
			if ( !bullettracepassed( self geteye(), player.origin + ( 0, 0, 26 ), false, player ) )
				audible *= 0.55;

			footstep = speed > 104 * 104 && sq <= audible * audible;
		}

		if ( footstep )
			source = "steps";
		else if ( sensor && sq <= 350 * 350 && !player _hasperk( "specialty_heartbreaker" ) && getConeDot( player.origin, self.origin, self getplayerangles() ) >= 0.60 )
			source = "heartbeat";
		else
			continue;

		best = sq;
		heard = player;
	}

	if ( !isdefined( heard ) )
		return;

	error = 65;
	if ( source == "heartbeat" || amplified )
		error = 40;

	estimate = BotUncertainPoint( heard.origin, error );
	if ( source == "heartbeat" || abs( estimate[ 2 ] - self.origin[ 2 ] ) > 78 )
		estimate = ( estimate[ 0 ], estimate[ 1 ], self.origin[ 2 ] );

	self bot_investigate_cue( estimate, source, 3, "heard_target", 76 );
}

/*
	Bots will listen to foot steps and target nearby targets
*/
bot_listen_to_steps()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait randomfloatrange( 0.42, 0.68 );

		if ( self.pers[ "bots" ][ "skill" ][ "base" ] < 3 )
		{
			continue;
		}
		
		self bot_listen_to_steps_loop();
	}
}

/*
	Bots will look at the uav and target targets
*/
bot_uav_think_loop()
{
	if ( isdefined( self.bot.blinded ) || self HasPriorityObjective() || self isStunned() || self isArtShocked() )
		return;

	jammed = self isemped() || self.bot_isscrambled || self _hasperk( "_specialty_blastshield" ) ||
		( level.teambased && level.activecounteruavs[ level.otherteam[ self.team ] ] ) || ( !level.teambased && self.isradarblocked );
	hasRadar = !jammed && ( ( level.teambased && level.activeuavs[ self.team ] ) || ( !level.teambased && level.activeuavs[ self.guid ] ) );
	audioOnly = jammed || ( level.hardcoremode && !hasRadar );
	if ( audioOnly && !getdvarint( "bots_play_hearing" ) )
		return;

	now = gettime();
	sweep = hasRadar && ( !isdefined( self.bot.radar_next ) || self.bot.radar_next <= now );
	if ( sweep )
		self.bot.radar_next = now + randomintrange( 2600, 3601 );

	range = self.pers[ "bots" ][ "skill" ][ "help_dist" ];
	best = range * range * 8;
	estimate = undefined;
	source = "";
	foreach ( player in level.players )
	{
		if ( player == self || !isdefined( player.team ) || ( level.teambased && player.team == self.team ) )
			continue;

		// Reports are sampled when the shot is fired. They must not move with
		// the shooter or acquire a new position after a weapon switch.
		if ( isdefined( player.bot_shot_at ) && now - player.bot_shot_at <= 850 && isdefined( player.bot_shot_origin ) )
		{
			pos = player.bot_shot_origin;
			kind = "report";
			if ( audioOnly )
			{
				if ( !isdefined( player.bot_shot_radius ) || now - player.bot_shot_at > 650 )
					continue;
				radius = player.bot_shot_radius;
				if ( self.bot.issprinting || ( isdefined( self.bots_firing ) && self.bots_firing ) )
					radius *= 0.67;
				if ( abs( pos[ 2 ] - self.origin[ 2 ] ) > 104 )
					radius *= 0.65;
				if ( distancesquared( pos, self.origin ) > radius * radius )
					continue;
				if ( !bullettracepassed( self geteye(), pos + ( 0, 0, 42 ), false, self ) )
					radius *= 0.55;
				if ( distancesquared( pos, self.origin ) > radius * radius )
					continue;
				kind = "gunfire";
			}
		}
		else if ( !jammed && isdefined( self.bw_tracks ) && isdefined( self.bw_tracks[player getentitynumber()] ) &&
			self.bw_tracks[player getentitynumber()].until > now )
		{
			// A contact is a time-stamped position, not a live aim target.
			pos = self.bw_tracks[player getentitynumber()].pos;
			kind = "uav";
		}
		else if ( sweep && isreallyalive( player ) && !player _hasperk( "specialty_coldblooded" ) )
		{
			pos = player.origin;
			kind = "uav";
		}
		else
			continue;

		sq = distancesquared( self.origin, pos );
		if ( sq >= best )
			continue;
		best = sq;
		estimate = pos;
		source = kind;
	}

	if ( !isdefined( estimate ) )
		return;

	error = 56 + sqrt( best ) * 0.055;
	event = "uav_target";
	if ( source == "gunfire" )
	{
		error *= 1.55;
		event = "heard_target";
	}
	pos = BotUncertainPoint( estimate, error );
	pos = ( pos[ 0 ], pos[ 1 ], self.origin[ 2 ] );
	self bot_investigate_cue( pos, source, 2, event, 128 );
}

/*
	Bots will look at the uav and target targets
*/
bot_uav_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	for ( ;; )
	{
		wait 0.75;
		
		if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 || self isusingremote() )
		{
			continue;
		}
		
		self bot_uav_think_loop();
	}
}

/*
	bots will go to their target's kill location
*/
bot_revenge_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 )
	{
		return;
	}
	
	if ( !isdefined( self.killerlocation ) )
	{
		return;
	}
	
	loc = BotInvestigationPoint( BotUncertainPoint( self.killerlocation, 180 ) );
	
	wait( randomintrange( 1, 5 ) );

	if ( self HasScriptGoal() || self.bot_lock_goal || self BotPersonalityCriticalObjective() )
	{
		return;
	}

	revengeChance = 8 + int( self BotGetPersonalityValue( "aggression" ) * 0.16 ) + int( self BotGetPersonalityValue( "information" ) * 0.10 );

	if ( self BotGetArchetype() == "avenger" )
	{
		revengeChance += 40;
	}

	if ( randomint( 100 ) >= revengeChance )
	{
		return;
	}

	self BotNotifyBotEvent( "revenge", "start", loc, self.lastkiller );
	self SetScriptGoal( loc, 64 );
	self bot_wait_for_script_goal();
	self BotNotifyBotEvent( "revenge", "stop", loc, self.lastkiller );
}

/*
	Watches the target's health, calls 'bad_path'
*/
turret_death_monitor( turret )
{
	self endon ( "death" );
	self endon ( "disconnect" );
	self endon ( "bad_path" );
	self endon ( "goal" );
	self endon ( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( turret ) )
		{
			break;
		}
		
		if ( turret.health <= 20000 )
		{
			break;
		}
		
		if ( isdefined( turret.carriedby ) )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
}

/*
	Bots will target the turret for a time
*/
bot_turret_attack( enemy )
{
	wait_time = randomintrange( 7, 10 );
	
	for ( i = 0; i < wait_time; i++ )
	{
		wait( 1 );
		
		if ( !isdefined( enemy ) )
		{
			return;
		}
		
		if ( enemy.health <= 20000 )
		{
			return;
		}
		
		if ( isdefined( enemy.carriedby ) )
		{
			return;
		}
		
		// if ( !bullettracepassed( self geteye(), enemy.origin + ( 0, 0, 15 ), false, enemy ) )
		//	return;
	}
}

/*
	Bots will think when to target a turret
*/
bot_turret_think_loop()
{
	if ( isdefined( level.bw_strikes ) && self maps\mp\bots\_bw_field::botCounter() )
		return;

	myTeam = self.pers[ "team" ];
	turretsKeys = getarraykeys( level.turrets );
	
	if ( turretsKeys.size == 0 )
	{
		wait( randomintrange( 3, 5 ) );
		return;
	}
	
	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 )
	{
		return;
	}
	
	if ( self HasScriptEnemy() || self isusingremote() || self.bot_lock_goal || self HasPriorityObjective() || self.bot.air_escape_active || self.bot.air_attack_active )
	{
		return;
	}
	
	myEye = self geteye();
	turret = undefined;
	
	for ( i = turretsKeys.size - 1; i >= 0; i-- )
	{
		tempTurret = level.turrets[ turretsKeys[ i ] ];
		
		if ( !isdefined( tempTurret ) )
		{
			continue;
		}
		
		if ( tempTurret.health <= 20000 )
		{
			continue;
		}
		
		if ( isdefined( tempTurret.carriedby ) )
		{
			continue;
		}
		
		if ( isdefined( tempTurret.owner ) && tempTurret.owner == self )
		{
			continue;
		}
		
		if ( level.teambased && tempTurret.team == myTeam )
		{
			continue;
		}
		
		if ( !bullettracepassed( myEye, tempTurret.origin + ( 0, 0, 15 ), false, tempTurret ) )
		{
			continue;
		}
		
		turret = tempTurret;
	}
	
	turretsKeys = undefined;
	
	if ( !isdefined( turret ) )
	{
		return;
	}
	
	forward = anglestoforward( turret.angles );
	forward = vectornormalize( forward );
	
	delta = self.origin - turret.origin;
	delta = vectornormalize( delta );
	
	dot = vectordot( forward, delta );
	
	facing = true;
	
	if ( dot < 0.342 ) // cos 70 degrees
	{
		facing = false;
	}
	
	if ( turret isStunned() )
	{
		facing = false;
	}
	
	if ( self _hasperk( "specialty_coldblooded" ) )
	{
		facing = false;
	}
	
	if ( facing && !bullettracepassed( myEye, turret.origin + ( 0, 0, 15 ), false, turret ) )
	{
		return;
	}
	
	if ( !isdefined( turret.bots ) )
	{
		turret.bots = 0;
	}

	if ( level.teambased && turret.bots >= 2 )
	{
		return;
	}

	if ( !level.teambased )
	{
		chance = 20 + int( self BotGetDecisionFactor() * 40 );
		roll = int( abs( self.bot.route_seed + turret getentitynumber() * 29 + self.deaths * 7 ) ) % 100;

		if ( roll >= chance )
		{
			return;
		}
	}

	if ( !self BotTryClaimAction( "support", 12000, 1500, "enemy_sentry" ) )
	{
		return;
	}

	if ( !self HasScriptGoal() && !self.bot_lock_goal )
	{
		self BotNotifyBotEvent( "turret_attack", "go", turret );

		goal = turret.origin;
		goalDist = 32;

		if ( facing )
		{
			// Move around the weapon's rear arc instead of walking into its cone.
			flankCenter = turret.origin - forward * 256;
			goal = self bot_get_tactical_position( flankCenter, 64, 256 );
			goalDist = 72;
		}

		self SetScriptGoal( goal, goalDist );

		if ( level.teambased )
		{
			self thread bot_inc_bots( turret, true );
		}

		self thread turret_death_monitor( turret );
		self thread bots_watch_touch_obj( turret );

		pathResult = self bot_wait_for_script_goal();

		if ( facing && pathResult != "goal" )
		{
			self BotReleaseAction( "support", "sentry_flank_failed" );
			return;
		}
	}

	if ( !isdefined( turret ) )
	{
		self BotReleaseAction( "support", "sentry_gone" );
		return;
	}
	
	self BotNotifyBotEvent( "turret_attack", "start", turret );
	
	self SetScriptEnemy( turret, ( 0, 0, 25 ) );
	self bot_turret_attack( turret );
	self ClearScriptEnemy();

	self BotNotifyBotEvent( "turret_attack", "stop", turret );
	self BotReleaseAction( "support", "sentry_attack_complete" );
}

/*
	Bots will think when to target a turret
*/
bot_turret_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon ( "game_ended" );
	
	for ( ;; )
	{
		wait( 1 );
		
		self bot_turret_think_loop();
	}
}

/*
	Returns true only for the indestructible miniguns placed in the map. Sentry
	guns and killstreak aircraft are misc_turret entities too, but use different
	weaponinfo values and must never be treated as mountable positions.
*/
bot_is_stationary_turret( turret )
{
	if ( !isdefined( turret ) || !isdefined( turret.classname ) || turret.classname != "misc_turret" )
	{
		return false;
	}

	if ( isdefined( turret.weaponinfo ) && turret.weaponinfo != "turret_minigun_mp" )
	{
		return false;
	}

	// Some stock and ported maps omit weaponinfo on their indestructible mounted
	// gun. Killstreak sentries/aircraft expose a team and/or destructible health,
	// so an unlabelled entity is accepted only when those signatures are absent.
	if ( !isdefined( turret.weaponinfo ) && ( isdefined( turret.team ) || isdefined( turret.health ) ) )
	{
		return false;
	}

	if ( isdefined( turret.carriedby ) )
	{
		return false;
	}

	if ( isdefined( turret.health ) && turret.health <= 0 )
	{
		return false;
	}

	return true;
}

/*
	A separate watcher releases the map entity even when the behavior thread is
	ended immediately by death or disconnect.
*/
bot_stationary_turret_reservation_watch( turret )
{
	self waittill_any_return( "death", "disconnect", "stationary_turret_release" );

	if ( isdefined( turret ) && isdefined( turret.bot_user ) && turret.bot_user == self )
	{
		turret.bot_user = undefined;
		turret.bot_user_until = 0;
	}
}

bot_release_stationary_turret( turret, reason )
{
	self maps\mp\bots\_bot_internal::botSetStationaryTurretFire( false, -1 );
	used = 0;

	if ( self.bot.turret_mount_started )
	{
		used = gettime() - self.bot.turret_mount_started;
	}

	self BotAiWrite( "decision", "stationary_turret", "release", "reason=" + reason + ",used_ms=" + used +
		",planned_ms=" + self.bot.turret_planned_duration );

	if ( isdefined( turret ) && isdefined( turret.bot_user ) && turret.bot_user == self )
	{
		turret.bot_user = undefined;
		turret.bot_user_until = 0;
	}

	// Leave room for another teammate and avoid repeating a failed approach.
	self.bot.turret_retry_time = gettime() + randomintrange( 9800, 18500 );
	if ( used )
		self.bot.turret_retry_time += randomintrange( 15000, 30000 );
	self.bot.stationary_turret = undefined;
	self.bot.stationary_turret_forward = undefined;
	self.bot.turret_hold_until = 0;
	self.bot.turret_leave_time = 0;
	self.bot.turret_mount_started = 0;
	self.bot.turret_planned_duration = 0;
	self.bot.turret_last_threat_time = 0;
	self.bot.turret_rear_threat_until = 0;
	self.bot.turret_exit_requested = false;
	self.bot.turret_exit_reason = "turret_complete";
	self notify( "stationary_turret_release" );
	self BotReleaseAction( self.bot.stationary_turret_action, reason );
}

/*
	Finds a nearby unoccupied map minigun. One reservation per gun prevents a
	whole team from walking to the same interaction point.
*/
bot_find_stationary_turret()
{
	turrets = getentarray( "misc_turret", "classname" );
	best = undefined;
	bestScore = 999999999;
	now = gettime();

	for ( i = 0; i < turrets.size; i++ )
	{
		turret = turrets[ i ];

		if ( !self bot_is_stationary_turret( turret ) )
		{
			continue;
		}

		if ( isdefined( turret.owner ) && turret.owner != self )
		{
			continue;
		}

		if ( isdefined( turret.bot_user ) && ( !isdefined( turret.bot_user_until ) || turret.bot_user_until > now ) && turret.bot_user != self )
		{
			continue;
		}

		distSq = distancesquared( self.origin, turret.origin );

		maxDistance = 1150;

		if ( self hasThreat() )
		{
			maxDistance = 600;
		}

		if ( distSq > maxDistance * maxDistance )
		{
			continue;
		}

		chance = 55 + int( self BotGetDecisionFactor() * 40 );

		if ( distSq < 700 * 700 )
		{
			chance += 10;
		}

		if ( self bot_is_competitive() )
		{
			chance = 100;
		}

		if ( chance > 100 )
		{
			chance = 100;
		}

		roll = int( abs( self.bot.route_seed * 17 + turret getentitynumber() * 31 + self.deaths * 7 ) ) % 100;

		if ( roll >= chance )
		{
			continue;
		}

		// The deterministic tie-breaker keeps the choice stable without making
		// dense waypoint areas more attractive.
		score = distSq + ( ( self.bot.route_seed + turret getentitynumber() * 13 ) % 37 ) * 256;

		if ( score < bestScore )
		{
			bestScore = score;
			best = turret;
		}
	}

	return best;
}

bot_use_stationary_turret_loop()
{
	if ( self.bot.turret_retry_time > gettime() || isdefined( self.turret ) ||
		isdefined( self.bot.objective_run ) || self BotActionIs( "objective" ) || self.health < 55 )
		return;
	if ( level.gametype != "war" && level.gametype != "dm" && self bot_get_objective_urgency() > 0.76 )
		return;
	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 || self isusingremote() || self.bot_lock_goal || self bot_has_critical_objective_need() )
	{
		return;
	}

	if ( self.bot.air_escape_active || self.bot.air_attack_active || self.bot.vehicle_attack_active || self BotActionBlocksPriority( 71 ) )
	{
		return;
	}

	if ( self isBombCarrier() || self isFlagCarrier() || self inLastStand() || self isPlanting() || self isDefusing() )
	{
		return;
	}

	turret = self bot_find_stationary_turret();

	if ( !isdefined( turret ) )
	{
		return;
	}

	self.bot.stationary_turret_action = "combat";

	patience = self BotGetPersonalityValue( "camp" );
	plannedDuration = randomintrange( 14500, 33001 ) + int( patience * 110 );
	idleLimit = randomintrange( 5100, 9300 ) + int( patience * 46 );
	if ( level.gametype == "war" || level.gametype == "dm" )
		idleLimit += 2600;
	claimDuration = plannedDuration + 25000;

	if ( !self BotTryClaimAction( self.bot.stationary_turret_action, claimDuration, 2500, "stationary_turret" ) )
	{
		return;
	}

	// Claim before changing the goal; other bots see this in the same frame.
	turret.bot_user = self;
	turret.bot_user_until = gettime() + claimDuration + 5000;
	self thread bot_stationary_turret_reservation_watch( turret );

	turretAngles = ( 0, 0, 0 );

	if ( isdefined( turret.angles ) )
	{
		turretAngles = turret.angles;
	}

	// A mounted gun may currently be pitched almost vertically. Its pitch must
	// never move the interaction goal into the air; only the map-facing yaw
	// determines where a player stands behind the pivot.
	forward = anglestoforward( ( 0, turretAngles[ 1 ], 0 ) );
	// Stand close behind the barrel pivot. The previous wide arrival radius could
	// leave a bot just outside the engine's short activate range.
	mountBase = turret.origin - forward * 38;
	mountOrigin = physicstrace( mountBase + ( 0, 0, 48 ), mountBase - ( 0, 0, 96 ), false, turret );
	self BotNotifyBotEvent( "stationary_turret", "go", turret );
	self SetScriptGoal( mountOrigin, 16 );
	pathResult = self bot_wait_for_script_goal();

	if ( pathResult != "goal" || !self bot_is_stationary_turret( turret ) || ( isdefined( turret.owner ) && turret.owner != self ) || distancesquared( self.origin, turret.origin ) > 144 * 144 )
	{
		self bot_release_stationary_turret( turret, "turret_path_failed" );
		return;
	}

	self.bot.stationary_turret = turret;
	self.bot.stationary_turret_forward = forward;
	self.bot.turret_rear_threat_until = 0;
	self.bot.turret_exit_requested = false;
	self.bot.turret_exit_reason = "turret_complete";
	self.bot.turret_scan_phase = randomint( 4 );
	self.bot.nav_look_pos = undefined;
	self.bot.nav_look_until = 0;
	self.bot.turret_planned_duration = plannedDuration;
	self.bot.turret_hold_until = gettime() + 2500;
	self.bot.turret_leave_time = gettime() + plannedDuration + 5000;
	self.bot.turret_last_threat_time = gettime();
	aimPoint = turret.origin + ( 0, 0, 8 );
	self SetScriptAimPos( aimPoint );
	self BotStopMoving( true );
	self bot_wait_stop_move();
	self botWaitForAimPosition( aimPoint, 1.5 );

	for ( attempt = 0; attempt < 3 && !isdefined( self.turret ); attempt++ )
	{
		self thread BotPressUse( 0.6 );
		wait 0.7;
	}

	self BotStopMoving( false );

	for ( i = 0; i < 8 && !isdefined( self.turret ); i++ )
	{
		wait 0.25;
	}

	self ClearScriptAimPos();

	if ( !isdefined( self.turret ) || self.turret != turret )
	{
		self bot_release_stationary_turret( turret, "turret_mount_failed" );
		return;
	}

	self BotNotifyBotEvent( "stationary_turret", "start", turret );
	self.bot.turret_mount_started = gettime();
	self.bot.turret_last_threat_time = gettime();
	self.bot.turret_hold_until = self.bot.turret_mount_started + randomintrange( 1800, 3800 );
	self notify( "kill_goal" );
	self.bot.turret_leave_time = self.bot.turret_mount_started + plannedDuration;
	self BotDecisionLog( "stationary_turret", "mounted", "duration_ms=" + plannedDuration );
	self BotAiWrite( "decision", "stationary_turret", "mounted", "duration_ms=" + plannedDuration );

	while ( isdefined( self.turret ) && self.turret == turret )
	{
		wait 0.25;

		if ( !isdefined( self.turret ) || self.turret != turret || self.bot.turret_exit_requested )
			continue;

		now = gettime();
		// No rear position lookup. Only act on a registered impact or a
		// sound close enough to justify leaving the mounted weapon.
		if ( isdefined( self.bot.cue_pos ) && now >= self.bot.cue_ready && now <= self.bot.cue_until &&
			!isdefined( self.bot.blinded ) && !self isStunned() &&
			self maps\mp\bots\_bot_internal::botGetStationaryTurretArcDot( self.bot.cue_pos ) < -0.1 )
		{
			source = self.bot.cue_source;
			localNoise = source == "steps" || source == "reload" || source == "gunfire" || source == "case_open" || source == "defuse_tap";
			if ( source == "impact" || ( localNoise && distancesquared( self.origin, self.bot.cue_pos ) < 370 * 370 ) )
				self.bot.turret_rear_threat_until = now + 1400;
		}

		reason = "";
		if ( self.bot.turret_rear_threat_until > now )
			reason = "turret_rear_threat";
		else if ( self bot_has_critical_objective_need() || self.bot.air_escape_active || self.bot.air_attack_active ||
			isdefined( self.bot.objective_run ) || self.health < 38 )
			reason = "turret_priority_exit";
		else if ( now >= self.bot.turret_hold_until && self HasScriptGoal() && self.bot_lock_goal &&
			distancesquared( self.bot.script_goal, self.origin ) > 110 * 110 )
			reason = "turret_objective";
		else if ( now - self.bot.turret_last_threat_time > idleLimit && !self hasThreat() && !self.bot.turret_fire_down )
			reason = "turret_quiet_lane";
		else if ( now >= self.bot.turret_leave_time )
			reason = "turret_duration_complete";

		if ( reason == "" )
			continue;
		self.bot.turret_exit_requested = true;
		self.bot.turret_exit_reason = reason;
		self maps\mp\bots\_bot_internal::botSetStationaryTurretFire( false, -1 );
		if ( !self usebuttonpressed() )
			self thread BotPressUse( 0.5 );
	}

	self BotNotifyBotEvent( "stationary_turret", "stop", turret );
	self BotDecisionLog( "stationary_turret", "dismounted", "release" );
	exitReason = self.bot.turret_exit_reason;
	self bot_release_stationary_turret( turret, exitReason );
}

/*
	Bots occasionally take strong fixed positions, but objectives, combat and air
	streak survival always have higher priority.
*/
bot_use_stationary_turret()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );

	for ( ;; )
	{
		wait randomfloatrange( 2.0, 3.0 );
		self bot_use_stationary_turret_loop();
	}
}

// Remember a failed route per player and box. A teammate on a different
// approach can still try immediately. Never issue a reward from a failed path.
bot_defer_crate( crate )
{
	if ( !isdefined( crate ) )
		return;
	if ( !isdefined( crate.bot_retry_at ) )
		crate.bot_retry_at = [];
	crate.bot_retry_at[self getentitynumber()] = gettime() + randomintrange( 6500, 10500 );
}

bot_can_try_crate( crate )
{
	if ( !isdefined( crate ) || !isdefined( crate.doingphysics ) || crate.doingphysics ||
		( isdefined( crate.bot_looter ) && isalive( crate.bot_looter ) && crate.bot_looter != self ) ||
		( isdefined( crate.bw_type ) && !self maps\mp\bots\_bw_field::canTake( crate ) ) )
		return false;
	if ( isdefined( crate.bot_retry_at ) )
	{
		until = crate.bot_retry_at[self getentitynumber()];
		if ( isdefined( until ) && gettime() < until )
			return false;
	}
	if ( isdefined( crate.owner ) && crate.owner == self )
		return distancesquared( self.origin, crate.origin ) <= 2150 * 2150;

	// Give a living teammate the first chance at their own request.
	// Public vest racks and shared supply caches are intended for the team.
	allied = level.teambased && ( ( isdefined( crate.team ) && crate.team == self.team ) ||
		( isdefined( crate.owner ) && isdefined( crate.owner.team ) && crate.owner.team == self.team ) );
	if ( allied )
	{
		if ( !isdefined( crate.bw_type ) && isdefined( crate.owner ) && isreallyalive( crate.owner ) &&
			distancesquared( crate.owner.origin, crate.origin ) < 700 * 700 )
		{
			if ( !isdefined( crate.bot_reserved_until ) )
				crate.bot_reserved_until = gettime() + 4500;
			if ( gettime() < crate.bot_reserved_until )
				return false;
		}
		return distancesquared( self.origin, crate.origin ) <= 1050 * 1050;
	}

	// Do not react to an enemy package on the far side of the map.
	return distancesquared( self.origin, crate.origin ) < 900 * 900 &&
		bot_sees_crate( self geteye(), crate.origin + (0,0,20), crate );
}

// The native usable entity carries separate friendly and hostile shells.
// Seeing a shell of this box is sufficient. A different box still blocks it.
bot_sees_crate( start, destination, crate )
{
	hit = bullettrace( start, destination, false, crate );
	if ( hit["fraction"] >= 1 )
		return true;
	if ( !isdefined( hit["entity"] ) )
		return false;
	return ( isdefined( crate.friendlyModel ) && hit["entity"] == crate.friendlyModel ) ||
		( isdefined( crate.enemyModel ) && hit["entity"] == crate.enemyModel );
}

bot_in_crate_reach( crate )
{
	if ( !isdefined( crate ) || !self isonground() )
		return false;
	radius = clamp( getdvarfloat( "player_useRadius" ) - 4, 32, 70 );
	return distancesquared( self.origin, crate.origin ) <= radius * radius &&
		bot_sees_crate( self geteye(), crate.origin + (0,0,18), crate );
}

// A path to the model's origin can end in its collision hull or on the
// wrong side of a fence. Look for an adjacent standing position instead.
bot_crate_entry( crate, retry )
{
	center = crate.origin + (0,0,36);
	angle = vectortoangles( self.origin - crate.origin );
	direction = 1;
	if ( randomint( 2 ) )
		direction = -1;
	for ( i = 0; i < 8; i++ )
	{
		step = i;
		if ( retry )
			step = ( i + 1 ) % 8;
		side = int( ( step + 1 ) / 2 );
		if ( step % 2 )
			side *= -1;
		yaw = angle[1] + direction * side * 45;
		test = center + anglestoforward( (0,yaw,0) ) * 39;
		pos = maps\mp\bots\_bw_field::floorPoint( test, crate );
		if ( !isdefined( pos ) || abs( pos[2] - crate.origin[2] ) > 35 ||
			!bot_sees_crate( test, center, crate ) ||
			!bullettracepassed( pos, pos + (0,0,65), false, crate ) ||
			!maps\mp\bots\_bw_field::onRoute( pos, crate ) )
			continue;
		return pos;
	}
	return undefined;
}

// A moving bot can pass within reach before its route reaches the final
// node. Never accept proximity through a wall or during a jump.
bot_watch_crate( crate )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "bad_path" );
	self endon( "goal" );
	self endon( "new_goal" );
	for ( ;; )
	{
		wait 0.1;
		if ( !isdefined( crate ) || self bot_has_critical_objective_need() || self isusingremote() )
		{
			self notify( "bad_path" );
			return;
		}
		if ( self bot_in_crate_reach( crate ) )
		{
			self notify( "goal" );
			return;
		}
	}
}

/*
	Lower is better. Ownership dominates, then team ownership, reward value and
	distance. This makes emergency-airdrop crates useful without pulling several
	bots away from the match for the same box.
*/
bot_get_crate_score( crate )
{
	opportunism = self BotGetPersonalityValue( "opportunism" );
	distanceWeight = 1.30 - opportunism * 0.006;
	score = int( distance( self.origin, crate.origin ) * distanceWeight );

	if ( isdefined( crate.owner ) && crate.owner == self )
	{
		score -= 100000;
	}
	else if ( level.teambased && ( ( isdefined( crate.team ) && crate.team == self.team ) ||
		( isdefined( crate.owner ) && isdefined( crate.owner.team ) && crate.owner.team == self.team ) ) )
	{
		score -= 50000;
	}
	else
	{
		score += 15000 - opportunism * 100;
	}

	if ( isdefined( crate.cratetype ) )
	{
		cost = maps\mp\killstreaks\_killstreaks::getstreakcost( crate.cratetype );

		if ( isdefined( cost ) && cost > 0 )
		{
			score -= cost * 1200;
		}
	}

	return score;
}

/*
	Bots will capture carepackages
*/
bot_can_seek_crate()
{
	return !self.bot_lock_goal && !self HasPriorityObjective() && !self BotActionBlocksPriority( 60 ) &&
		!self isDefusing() && !self isPlanting() && !self isusingremote() && !self BotIsFrozen() && !self inLastStand();
}

bot_find_best_crate()
{
	crates = getentarray( "care_package", "targetname" );
	bestCrate = undefined;
	bestScore = 2147483647;

	for ( i = crates.size - 1; i >= 0; i-- )
	{
		crate = crates[ i ];

		if ( !self bot_can_try_crate( crate ) )
			continue;

		if ( !isdefined( crate.bots ) )
		{
			crate.bots = 0;
		}

		if ( crate.bots >= 1 )
		{
			continue;
		}

		score = self bot_get_crate_score( crate );
		if ( self bot_in_crate_reach( crate ) )
			score -= 120000;

		if ( score < bestScore )
		{
			bestScore = score;
			bestCrate = crate;
		}
	}

	return bestCrate;
}

bot_release_crate( crate, reason, replaced )
{
	if ( isdefined( crate ) && isdefined( crate.bot_looter ) && crate.bot_looter == self )
	{
		crate.bot_looter = undefined;
	}

	// A replacement route owns its own lock, even if it uses the same
	// objective priority as this one.
	if ( replaced && self HasScriptGoal() && self.bot_lock_goal )
	{
		if ( isdefined( self.bot.intent_reason ) && self.bot.intent_reason == "carepackage" )
			self.bot.intent_reason = "script_goal";
		return;
	}
	self.bot_lock_goal = false;
	if ( isdefined( self.bot.intent_reason ) && self.bot.intent_reason == "carepackage" )
		self BotReleaseAction( "objective", reason );
}

bot_approach_crate( crate )
{
	if ( !self bot_can_try_crate( crate ) || self bot_has_critical_objective_need() ||
		!self BotTryClaimAction( "objective", 18000, 950, "carepackage" ) )
		return false;

	self BotNotifyBotEvent( "crate_cap", "go", crate );
	crate.bot_looter = self;
	self.bot_lock_goal = true;
	path = "blocked";
	deadline = gettime() + 13500;
	for ( attempt = 0; attempt < 2; attempt++ )
	{
		if ( !isdefined( crate ) || self bot_has_critical_objective_need() || self isusingremote() )
			break;
		if ( self bot_in_crate_reach( crate ) )
		{
			if ( self HasScriptGoal() )
				self ClearScriptGoal();
			return true;
		}
		goal = self bot_crate_entry( crate, attempt );
		if ( !isdefined( goal ) )
			goal = crate.origin;
		radius = 19;
		budget = 7.5;
		job = "supply";
		if ( attempt )
		{
			if ( self hasThreat() )
			{
				path = "threat";
				break;
			}
			budget = ( deadline - gettime() ) / 1000.0;
			job = "supply_retry";
			self BotAiWrite( "utility", "crate_approach", "retry", "path=" + path );
		}
		self SetScriptGoal( goal, radius, job );
		self thread bot_inc_bots( crate );
		self thread bot_watch_crate( crate );
		path = self waittill_any_timeout( budget, "bad_path", "goal", "new_goal" );
		if ( path == "new_goal" )
			break;
		self ClearScriptGoal();
		// Finishing a step down may report arrival one frame before landing.
		if ( path == "goal" && isdefined( crate ) && distancesquared( self.origin, crate.origin ) < 86 * 86 && !self isonground() )
		{
			for ( step = 0; step < 5 && !self isonground(); step++ )
				wait 0.05;
		}
		if ( self bot_in_crate_reach( crate ) && !self bot_has_critical_objective_need() )
			return true;
	}

	if ( isdefined( crate ) && path != "new_goal" )
	{
		self bot_defer_crate( crate );
		self BotNotifyBotEvent( "crate_cap", "unreachable", crate );
		self BotAiWrite( "utility", "crate_unreachable", "deferred", "path=" + path );
	}
	self bot_release_crate( crate, "crate_path_failed", path == "new_goal" );
	return false;
}

bot_capture_crate( crate )
{
	// Turn toward the box with the same aim controller used in combat.
	// Keep the normal game trigger and the full owner or theft hold.
	if ( self bot_in_crate_reach( crate ) && !self HasScriptAimPos() && !self bot_has_critical_objective_need() )
	{
		self BotStopMoving( true );
		look = crate.origin + (0,0,17);
		self SetScriptAimPos( look );
		self bot_wait_stop_move();
		for ( i = 0; i < 12 && isdefined( crate ); i++ )
		{
			if ( vectordot( anglestoforward( self getplayerangles() ), vectornormalize( look - self geteye() ) ) > 0.9 )
				break;
			wait 0.05;
		}
		if ( self HasScriptAimPos() && self GetScriptAimPos() == look )
			self ClearScriptAimPos();
		self BotStopMoving( false );
		if ( self bot_in_crate_reach( crate ) && !self bot_has_critical_objective_need() && self bot_can_try_crate( crate ) )
		{
			self BotNotifyBotEvent( "crate_cap", "start", crate );
			self BotFreezeControls( true );
			hold = spawnstruct();
			hold.active = true;
			need = 3300;
			if ( isdefined( crate.bw_type ) )
				need = 1000;
			else if ( isdefined( crate.owner ) && crate.owner == self )
				need = 850;
			end = gettime() + need;
			self thread BotPressUse( need / 1000.0, hold );
			while ( gettime() < end && isdefined( crate ) && !self bot_has_critical_objective_need() )
				wait 0.05;
			hold.active = false;
			self BotFreezeControls( false );
			self BotNotifyBotEvent( "crate_cap", "stop", crate );
		}
	}
	self bot_defer_crate( crate );
	self bot_release_crate( crate, "crate_capture_complete", false );
}

bot_crate_think_loop( data )
{
	if ( data.first )
	{
		data.first = false;
	}
	else
	{
		self waittill_any_timeout( randomintrange( 1, 3 ), "crate_physics_done" );
	}

	if ( !self bot_can_seek_crate() || self bot_has_critical_objective_need() )
		return;
	crate = self bot_find_best_crate();
	if ( !isdefined( crate ) || !self bot_approach_crate( crate ) )
		return;
	self bot_capture_crate( crate );
}

/*
	Bots will capture carepackages
*/
bot_crate_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );

	data = spawnstruct();
	data.first = true;

	for ( ;; )
	{
		self bot_crate_think_loop( data );
	}
}

/*
	Returns a loaded firearm the bot can draw when an enemy appears during a
	reload. Projectiles and shields are deliberately excluded from panic swaps.
*/
bot_get_emergency_reload_weapon( currentWeapon, targetDist )
{
	weapons = self getweaponslistprimaries();
	bestWeapon = undefined;
	bestScore = -1;

	for ( i = 0; i < weapons.size; i++ )
	{
		weapon = weapons[ i ];

		if ( weapon == currentWeapon || weapon == "none" || weapon == "" || maps\mp\bots\_bw_secondary::shield( weapon ) || !maps\mp\gametypes\_weapons::isprimaryweapon( weapon ) || getweaponclass( weapon ) == "weapon_projectile" )
		{
			continue;
		}

		clipSize = weaponclipsize( weapon );
		clipAmmo = self getweaponammoclip( weapon );

		if ( clipSize <= 0 || clipAmmo <= 0 )
		{
			continue;
		}

		score = clipAmmo / clipSize;

		if ( weaponclass( weapon ) == "spread" && targetDist < 400 )
		{
			score += 0.35;
		}
		else if ( weaponclass( weapon ) == "sniper" && targetDist < 500 )
		{
			score -= 0.35;
		}

		if ( !isdefined( bestWeapon ) || score > bestScore )
		{
			bestWeapon = weapon;
			bestScore = score;
		}
	}

	return bestWeapon;
}

/*
	Skilled bots draw a loaded secondary/other firearm when a close visible enemy
	appears mid-reload. Lower skills retain the slower reload commitment.
*/
bot_reload_emergency_swap()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );

	for ( ;; )
	{
		self waittill( "reload_start" );

		skill = self.pers[ "bots" ][ "skill" ][ "base" ];

		if ( skill < 4 && !self.pers[ "bots" ][ "personality" ].panic_secondary )
		{
			continue;
		}

		wait 0.05;
		maxThreatDist = 450 + skill * 75;

		while ( self IsBotReloading() )
		{
			if ( self BotIsFrozen() || self isusingremote() || self isPlanting() || self isDefusing() )
			{
				break;
			}

			targetObj = self.bot.target;

			if ( !isdefined( targetObj ) || !isdefined( targetObj.entity ) || !isplayer( targetObj.entity ) || targetObj.trace_time <= 0 || targetObj.no_trace_time > 100 )
			{
				wait 0.05;
				continue;
			}

			targetDist = distance( self.origin, targetObj.entity.origin );

			if ( targetDist > maxThreatDist )
			{
				wait 0.05;
				continue;
			}

			currentWeapon = self getcurrentweapon();
			emergencyWeapon = self bot_get_emergency_reload_weapon( currentWeapon, targetDist );

			if ( isdefined( emergencyWeapon ) )
			{
				self.bot.reload_emergency_swap = true;
				self changeToWeapon( emergencyWeapon );
				wait 0.15;
				self.bot.reload_emergency_swap = false;
			}

			break;
		}
	}
}

/*
	Reload cancels
*/
doReloadCancel_loop()
{
	ret = self waittill_any_return( "reload", "weapon_change" );

	if ( self.bot.reload_emergency_swap )
	{
		return;
	}

	if ( self BotIsFrozen() )
	{
		return;
	}
	
	if ( self isDefusing() || self isPlanting() )
	{
		return;
	}
	
	if ( self isusingremote() )
	{
		return;
	}
	
	if ( self inLastStand() && !self inFinalStand() )
	{
		return;
	}
	
	curWeap = self getcurrentweapon();
	
	if ( !maps\mp\gametypes\_weapons::isprimaryweapon( curWeap ) )
	{
		return;
	}
	
	if ( ret == "reload" )
	{
		// check single reloads
		if ( self getweaponammoclip( curWeap ) < weaponclipsize( curWeap ) )
		{
			return;
		}
	}
	
	// check difficulty
	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 3 )
	{
		return;
	}
	
	// check if got another weapon
	weaponslist = self getweaponslistprimaries();
	weap = "";
	
	while ( weaponslist.size )
	{
		weapon = weaponslist[ randomint( weaponslist.size ) ];
		weaponslist = array_remove( weaponslist, weapon );
		
		if ( !maps\mp\gametypes\_weapons::isprimaryweapon( weapon ) )
		{
			continue;
		}
		
		if ( curWeap == weapon || weapon == "none" || weapon == "" )
		{
			continue;
		}
		
		weap = weapon;
		break;
	}
	
	if ( weap == "" )
	{
		return;
	}
	
	// do the cancel
	wait 0.1;
	self thread changeToWeapon( weap );
	wait 0.25;
	self thread changeToWeapon( curWeap );
	wait 2;
}

/*
	Reload cancels
*/
doReloadCancel()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self doReloadCancel_loop();
	}
}

/*
	Bots will think to switch weapons
*/
bot_get_combat_class_weapon( targetDist )
{
	combatClass = self BotGetCombatClass();

	if ( combatClass != "knife_runner" && combatClass != "shotgun_breacher" && combatClass != "akimbo_rusher" &&
		combatClass != "shield_breacher" && combatClass != "quickscoper" && combatClass != "overwatch_sniper" &&
		combatClass != "counter_sniper" && combatClass != "lmg_suppressor" )
	{
		return undefined;
	}

	weapons = self getweaponslistall();
	bestWeapon = undefined;
	bestScore = -1;

	for ( i = 0; i < weapons.size; i++ )
	{
		weapon = weapons[ i ];

		if ( weapon == "none" || weapon == "" || !self getammocount( weapon ) || getweaponclass( weapon ) == "weapon_projectile" || weaponclass( weapon ) == "grenade" )
		{
			continue;
		}

		score = 0;
		weapClass = weaponclass( weapon );

		if ( combatClass == "knife_runner" )
		{
			if ( issubstr( weapon, "_tactical_" ) ) score = 120;
			else if ( weapClass == "pistol" ) score = 85;
			else if ( weapClass == "smg" ) score = 45;
		}
		else if ( combatClass == "shotgun_breacher" )
		{
			if ( weapClass == "spread" && targetDist < 850 ) score = 120;
			else if ( weapClass != "spread" && targetDist >= 650 ) score = 70;
		}
		else if ( combatClass == "akimbo_rusher" )
		{
			if ( issubstr( weapon, "_akimbo_" ) && targetDist < 750 ) score = 120;
			else if ( weapClass == "smg" ) score = 65;
		}
		else if ( combatClass == "shield_breacher" )
		{
			threat = self getThreat();
			forcedGuard = isdefined( self.bot.shield_guard_until ) && self.bot.shield_guard_until > gettime();
			threatFacing = isdefined( threat ) && isplayer( threat ) && self BotShieldTargetFacesBot( threat, 0.45 );
			threatFiring = isdefined( threat ) && isplayer( threat ) && isdefined( threat.bots_firing ) && threat.bots_firing;
			weakTarget = isdefined( self.bot.target ) && self.bot.target.hit_confirmed_until > gettime();
			safeOpening = weakTarget || !threatFacing || !threatFiring;

			if ( maps\mp\bots\_bw_secondary::shield( weapon ) &&
				( forcedGuard || self.health <= 45 || targetDist >= 420 || targetDist <= 220 || ( threatFacing && threatFiring ) ) )
			{
				score = 140;
			}
			else if ( maps\mp\bots\_bw_secondary::shield( weapon ) )
			{
				score = 55;
			}
			else if ( targetDist > 220 && targetDist < 420 && safeOpening )
			{
				score = 125;
			}
		}
		else if ( combatClass == "lmg_suppressor" )
		{
			if ( weapClass == "mg" ) score = 120;
		}
		else
		{
			if ( weapClass == "sniper" && targetDist >= 500 ) score = 120;
			else if ( weapClass != "sniper" && targetDist < 500 ) score = 90;
		}

		if ( weapon == self getcurrentweapon() )
		{
			score += 3;
		}

		if ( score > bestScore )
		{
			bestScore = score;
			bestWeapon = weapon;
		}
	}

	if ( bestScore <= 0 )
	{
		return undefined;
	}

	return bestWeapon;
}

bot_weapon_think_loop( data )
{
	ret = self waittill_any_timeout( randomintrange( 2, 4 ), "bot_force_check_switch" );
	
	if ( self BotIsFrozen() )
	{
		return;
	}
	
	if ( self isDefusing() || self isPlanting() )
	{
		return;
	}
	
	if ( self isusingremote() )
	{
		return;
	}
	
	if ( self inLastStand() && !self inFinalStand() )
	{
		return;
	}
	
	curWeap = self getcurrentweapon();
	hasTarget = self hasThreat();
	if ( isdefined( self.bw_ordnance ) )
	{
		visible = undefined;
		if ( hasTarget && isdefined( self.bot.target ) && self.bot.target.trace_time )
			visible = self getThreat();
		favorite = self maps\mp\bots\_bw_ordnance::botPreference( visible );
		if ( isdefined( favorite ) && self hasweapon( favorite ) && self getammocount( favorite ) )
		{
			if ( curWeap != favorite )
				self thread changeToWeapon( favorite );
			return;
		}
	}
	
	if ( hasTarget )
	{
		threat = self getThreat();
		rocketAmmo = self getRocketAmmo();
		
		if ( entIsVehicle( threat ) && isdefined( rocketAmmo ) )
		{
			if ( curWeap != rocketAmmo )
			{
				self thread changeToWeapon( rocketAmmo );
			}
			
			return;
		}

		if ( isplayer( threat ) && isdefined( self.bot.target ) && self.bot.target.trace_time )
		{
			classWeapon = self bot_get_combat_class_weapon( distance( self.origin, threat.origin ) );

			if ( isdefined( classWeapon ) && classWeapon != curWeap )
			{
				self thread changeToWeapon( classWeapon );
				return;
			}
		}
	}
	
	if ( self HasBotJavelinLocation() && self getammocount( "javelin_mp" ) )
	{
		if ( curWeap != "javelin_mp" )
		{
			self thread changeToWeapon( "javelin_mp" );
		}
		
		return;
	}
	
	if ( isdefined( self.bot_oma_class ) )
	{
		if ( curWeap != "onemanarmy_mp" )
		{
			self thread changeToWeapon( "onemanarmy_mp" );
		}
		
		return;
	}
	
	force = ( ret == "bot_force_check_switch" );
	
	if ( data.first )
	{
		data.first = false;
		
		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "initswitch" ] )
		{
			return;
		}
	}
	else
	{
		if ( curWeap != "none" && self getammocount( curWeap ) && !maps\mp\bots\_bw_secondary::isLockOnly( curWeap ) && curWeap != "javelin_mp" && curWeap != "onemanarmy_mp" )
		{
			if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "switch" ] )
			{
				return;
			}
			
			if ( hasTarget )
			{
				return;
			}
		}
		else
		{
			force = true;
		}
	}
	
	weaponslist = self getweaponslistall();
	weap = "";
	
	while ( weaponslist.size )
	{
		weapon = weaponslist[ randomint( weaponslist.size ) ];
		weaponslist = array_remove( weaponslist, weapon );
		
		if ( !self getammocount( weapon ) && !force )
		{
			continue;
		}
		
		if ( !isWeaponPrimary( weapon ) )
		{
			continue;
		}
		
		if ( curWeap == weapon || weapon == "none" || weapon == "" || weapon == "javelin_mp" || maps\mp\bots\_bw_secondary::isLockOnly( weapon ) || weapon == "onemanarmy_mp" )
		{
			continue;
		}
		
		weap = weapon;
		break;
	}
	
	if ( weap == "" )
	{
		return;
	}
	
	self thread changeToWeapon( weap );
}

/*
	Bots will think to switch weapons
*/
bot_weapon_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.first = true;
	
	for ( ;; )
	{
		self bot_weapon_think_loop( data );
	}
}

/*
	Returns whether a target-list entity belongs to an opponent.
*/
bot_is_enemy_vehicle_target( target )
{
	if ( !isdefined( target ) )
	{
		return false;
	}

	if ( isdefined( target.owner ) && !self bot_is_enemy_air_owner( target.owner ) )
	{
		return false;
	}

	if ( level.teambased && isdefined( target.team ) && target.team == self.team )
	{
		return false;
	}

	return true;
}

/*
	Scores a bot for one target-list entity. Active assignments remain at the top
	of the ranking so teammates do not pile onto the same killstreak a moment later.
*/
bot_get_vehicle_attack_score( target )
{
	if ( self.bot.air_attack_active )
	{
		if ( isdefined( self.bot.air_attack_target ) && self.bot.air_attack_target == target )
		{
			return 100000;
		}

		return -1;
	}

	if ( self.bot.vehicle_attack_active )
	{
		if ( isdefined( self.bot.vehicle_attack_target ) && self.bot.vehicle_attack_target == target )
		{
			return 90000;
		}

		return -1;
	}

	if ( !isdefined( target ) || self.bot.air_escape_active || self bot_has_critical_objective_need() || self isusingremote() || self BotIsFrozen() || self inLastStand() || gettime() < self.bot.vehicle_attack_cooldown || !self bot_is_enemy_vehicle_target( target ) )
	{
		return -1;
	}

	if ( isdefined( target.health ) && target.health <= 0 )
	{
		return -1;
	}

	if ( !bullettracepassed( self geteye(), target.origin, false, target ) )
	{
		return -1;
	}

	threat = self bot_get_air_target_threat( target );

	if ( threat == 1 )
	{
		uavChance = 32 + self.pers[ "bots" ][ "skill" ][ "base" ] * 5;
		uavRoll = int( abs( self.bot.route_seed + target getentitynumber() * 43 + self.deaths * 5 ) ) % 100;

		if ( uavRoll >= uavChance )
		{
			return -1;
		}
	}

	rocketAmmo = self getRocketAmmo();
	lockOnAmmo = self getLockonAmmo();

	if ( isdefined( rocketAmmo ) && rocketAmmo == "javelin_mp" && self isemped() )
	{
		rocketAmmo = undefined;
		lockOnAmmo = undefined;
	}

	if ( ( !isdefined( target.classname ) || target.classname != "script_vehicle" ) && !isdefined( lockOnAmmo ) )
	{
		return -1;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	if ( isdefined( rocketAmmo ) )
	{
		score = 4000;

		if ( isdefined( lockOnAmmo ) )
		{
			score += 900;
		}

		if ( maps\mp\bots\_bw_secondary::isLockOnly( rocketAmmo ) )
		{
			score += 500;
		}

		score += self getammocount( rocketAmmo ) * 80;
	}
	else
	{
		engageChance = 25 + skill * 6;
		engageRoll = self BotGetRandom();

		if ( !level.teambased )
		{
			engageChance = 15 + skill * 4;
			engageRoll = int( abs( self.bot.route_seed + target getentitynumber() * 19 + self.deaths * 7 ) ) % 100;
		}

		if ( engageRoll >= engageChance )
		{
			return -1;
		}

		weapon = self getcurrentweapon();

		if ( weapon == "none" || !maps\mp\gametypes\_weapons::isprimaryweapon( weapon ) || getweaponclass( weapon ) == "weapon_projectile" || !self getweaponammoclip( weapon ) )
		{
			return -1;
		}

		weapClass = weaponclass( weapon );

		if ( weapClass == "spread" || weapClass == "pistol" || weapClass == "sniper" )
		{
			return -1;
		}

		score = 900;

		if ( weapClass == "mg" )
		{
			score += 350;
		}
		else if ( weapClass == "rifle" )
		{
			score += 220;
		}
	}

	score += skill * 30;
	score += self BotGetPersonalityValue( "anti_air" ) * 12;
	score -= int( distance( self.origin, target.origin ) / 32 );
	return score;
}

/*
	Elects one attacker per visible target. Other bots remain free to attack a
	different streak, keep playing the objective, or seek air cover.
*/
bot_should_attack_vehicle_target( target )
{
	myScore = self bot_get_vehicle_attack_score( target );

	if ( myScore < 0 )
	{
		return false;
	}

	if ( !level.teambased )
	{
		rocketAmmo = self getRocketAmmo();

		if ( !isdefined( rocketAmmo ) )
		{
			return true;
		}

		factor = self BotGetDecisionFactor();
		threat = self bot_get_air_target_threat( target );
		chance = 20 + int( factor * 35 ) + threat * 4;
		roll = int( abs( self.bot.route_seed + target getentitynumber() * 31 + self.deaths * 13 ) ) % 100;
		return roll < chance;
	}

	myNum = self getentitynumber();

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team )
		{
			continue;
		}

		playerScore = player bot_get_vehicle_attack_score( target );

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			return false;
		}
	}

	return true;
}

/*
	Bots think when to target vehicles and other destructible killstreak entities.
*/
bot_target_vehicle_loop()
{
	targets = maps\mp\_stinger::gettargetlist();

	if ( !targets.size )
	{
		return;
	}

	target = undefined;

	for ( i = targets.size - 1; i >= 0; i-- )
	{
		tempTarget = targets[ i ];

		if ( self bot_should_attack_vehicle_target( tempTarget ) )
		{
			target = tempTarget;
			break;
		}
	}

	if ( !isdefined( target ) )
	{
		return;
	}

	rocketAmmo = self getRocketAmmo();

	if ( isdefined( rocketAmmo ) && rocketAmmo == "javelin_mp" && self isemped() )
	{
		rocketAmmo = undefined;
	}

	if ( !self BotTryClaimAction( "air_attack", 10000, 1500, "killstreak_target" ) )
	{
		return;
	}

	self.bot.vehicle_attack_active = true;
	self.bot.vehicle_attack_target = target;
	self BotNotifyBotEvent( "attack_vehicle", "start", target, rocketAmmo );

	self SetScriptEnemy( target, ( 0, 0, 0 ) );

	if ( isdefined( rocketAmmo ) )
	{
		if ( !self changeToWeapon( rocketAmmo ) )
		{
			if ( isdefined( self.bot.script_target ) && self.bot.script_target == target )
			{
				self ClearScriptEnemy();
			}

			self.bot.vehicle_attack_active = false;
			self.bot.vehicle_attack_target = undefined;
			self.bot.vehicle_attack_cooldown = gettime() + 1500;
			self BotReleaseAction( "air_attack", "switch_failed" );
			self BotNotifyBotEvent( "attack_vehicle", "stop", target, "switch_failed" );
			return;
		}

		attackTime = randomintrange( 6, 9 );
	}
	else
	{
		attackTime = randomintrange( 4, 7 );
	}

	self bot_attack_vehicle( target, rocketAmmo, attackTime );

	if ( isdefined( self.bot.script_target ) && self.bot.script_target == target )
	{
		self ClearScriptEnemy();
	}

	self.bot.vehicle_attack_active = false;
	self.bot.vehicle_attack_target = undefined;
	cooldown = 3500 + int( ( 1.0 - self BotGetDecisionFactor() ) * 2500 );
	self.bot.vehicle_attack_cooldown = gettime() + cooldown;
	self notify( "bot_force_check_switch" );
	self BotReleaseAction( "air_attack", "vehicle_attack_complete" );

	self BotNotifyBotEvent( "attack_vehicle", "stop", target, rocketAmmo );
}

/*
	Bots think when to target vehicles
*/
bot_target_vehicle()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait randomintrange( 1, 4 );

		if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 )
		{
			continue;
		}
		
		if ( self HasScriptEnemy() || self.bot.air_escape_active || self.bot.air_attack_active || self.bot.vehicle_attack_active || self.bot_lock_goal || self HasPriorityObjective() )
		{
			continue;
		}
		
		if ( self isusingremote() )
		{
			continue;
		}
		
		self bot_target_vehicle_loop();
	}
}

/*
	Bots target the killstreak for a time and stops
*/
bot_attack_vehicle( target, attackWeapon, attackTime )
{
	if ( !isdefined( attackTime ) )
	{
		attackTime = randomintrange( 6, 9 );
	}

	endTime = gettime() + attackTime * 1000;
	noSightTime = 0;
	nextWeaponCheck = 0;

	while ( gettime() < endTime )
	{
		if ( !isdefined( target ) || ( isdefined( target.health ) && target.health <= 0 ) )
		{
			break;
		}

		if ( !bullettracepassed( self geteye(), target.origin, false, target ) )
		{
			noSightTime += 250;

			if ( noSightTime >= 1500 )
			{
				break;
			}
		}
		else
		{
			noSightTime = 0;
		}

		if ( isdefined( attackWeapon ) && !self getammocount( attackWeapon ) )
		{
			break;
		}

		if ( gettime() >= nextWeaponCheck )
		{
			self notify( "bot_force_check_switch" );
			nextWeaponCheck = gettime() + 1000;
		}

		wait 0.25;
	}
}

/*
	Returns an origin thats good to use for a kill streak
*/
getKillstreakTargetLocation()
{
	// Opening the targeting computer does not reveal the live roster.
	now = gettime();
	pos = undefined;
	if ( isdefined( self.bot.last_visual_at ) && now - self.bot.last_visual_at < 4200 )
		pos = self.bot.last_visual_pos;

	if ( isdefined( self.bot.cue_pos ) && now >= self.bot.cue_ready && now - self.bot.cue_until < 2600 &&
		( !isdefined( pos ) || self.bot.cue_source == "uav" ) )
		pos = self.bot.cue_pos;

	if ( isdefined( pos ) )
	{
		error = 65 + 32 * ( 7 - self.pers[ "bots" ][ "skill" ][ "base" ] );
		spot = BotInvestigationPoint( BotUncertainPoint( pos, error ) );
		if ( self bot_airstrike_lane_clear( spot ) )
			return spot;
	}

	// Predict traffic at exposed street junctions if the radar is quiet.
	if ( !isdefined( level.waypoints ) || !level.waypoints.size )
		return undefined;

	candidate = undefined;
	best = 2147483647;
	for ( i = 0; i < 16; i++ )
	{
		wp = level.waypoints[ randomint( level.waypoints.size ) ];
		if ( wp.children.size < 3 || !self bot_airstrike_lane_clear( wp.origin ) )
			continue;
		if ( !isdefined( pos ) )
			return wp.origin;

		score = distancesquared( pos, wp.origin ) / wp.children.size;
		if ( score < best )
		{
			best = score;
			candidate = wp.origin;
		}
	}

	return candidate;
}

bot_airstrike_lane_clear( pos )
{
	if ( distancesquared( pos, self.origin ) < 360 * 360 )
		return false;

	top = pos + ( 0, 0, 60 );
	if ( !bullettracepassed( top, top + ( 0, 0, 1450 ), false, undefined ) )
		return false;

	if ( level.teambased )
	{
		foreach ( mate in level.players )
		{
			if ( mate != self && isdefined( mate.team ) && mate.team == self.team && isalive( mate ) && distancesquared( pos, mate.origin ) < 210 * 210 )
				return false;
		}
	}
	return true;
}

/*
	Checks that a marker and its crates have an unobstructed vertical approach.
	Emergency airdrops need a wider footprint than a single care package.
*/
bot_airdrop_position_has_sky( position, streakName )
{
	offsets = [];
	offsets[ offsets.size ] = ( 0, 0, 0 );

	if ( streakName == "airdrop_mega" )
	{
		offsets[ offsets.size ] = ( 128, 0, 0 );
		offsets[ offsets.size ] = ( -128, 0, 0 );
		offsets[ offsets.size ] = ( 0, 128, 0 );
		offsets[ offsets.size ] = ( 0, -128, 0 );
	}

	for ( i = 0; i < offsets.size; i++ )
	{
		start = position + offsets[ i ] + ( 0, 0, 24 );

		if ( !maps\mp\bots\_bw_field::clearApproach( start, self ) )
		{
			return false;
		}
	}

	return true;
}

// The marker bounces before signaling. Aim at the ground short of the
// intended site, especially at close range. Leave the normal turn rate,
// release timing, projectile and crate physics entirely to the game.
bot_airdrop_marker_aim( position )
{
	eye = self geteye();
	delta = position - eye;
	range = length( ( delta[0], delta[1], 0 ) );
	angles = vectortoangles( delta );
	pitch = clamp( 16 + ( 300 - range ) * 0.06, 5, 28 );
	if ( position[2] > self.origin[2] + 35 )
		pitch *= 0.4;
	return eye + anglestoforward( ( angleclamp180( angles[0] ) + pitch, angles[1], 0 ) ) * range;
}

// Check the downward release separately. A high line of sight to the
// landing area can miss a nearby low wall, railing or teammate.
bot_marker_lane( position )
{
	eye = self geteye();
	dir = vectornormalize( self bot_airdrop_marker_aim( position ) - eye );
	end = eye + dir * clamp( distance( position, eye ) * 0.45, 70, 125 );
	hit = bullettrace( eye, end, true, self );
	if ( hit["fraction"] < 1 && ( isdefined( hit["entity"] ) || hit["normal"][2] < 0.78 ||
		hit["position"][2] > self.origin[2] + 15 ) )
		return false;
	// After the first bounce the marker must have a clear low corridor.
	start = self.origin + (0,0,20);
	mid = start + ( position - start ) * 0.58;
	if ( !bullettracepassed( start, mid, false, self ) )
		return false;
	// A marker may keep rolling well beyond the intended position.
	// Reject an open drop-off before it can bounce into an alley below.
	delta = position - start;
	ahead = vectornormalize( ( delta[0], delta[1], 0 ) );
	for ( i = 1; i <= 3; i++ )
	{
		probe = position + ahead * ( i * 48 );
		if ( !bullettracepassed( position, probe, false, self ) )
			break;
		if ( bullettracepassed( probe + (0,0,10), probe - (0,0,92), false, self ) )
			return false;
	}
	return true;
}

// A clear vertical ray down the middle can still put a tumbling crate
// under an awning or beside a ledge. Prefer a little room on every side.
bot_airdrop_clearance_cost( position )
{
	ground = maps\mp\bots\_bw_field::floorPoint( position + ( 0, 0, 19 ), self );
	if ( !isdefined( ground ) || !maps\mp\bots\_bw_field::clearance( ground, self ) )
		return undefined;

	cost = 0;
	center = ground + ( 0, 0, 37 );
	for ( j = 0; j < 4; j++ )
	{
		edge = center + anglestoforward( ( 0, j * 90, 0 ) ) * 72;
		if ( !bullettracepassed( center, edge, false, self ) || !maps\mp\bots\_bw_field::clearApproach( edge, self ) )
		{
			cost += 260;
			continue;
		}
		test = maps\mp\bots\_bw_field::floorPoint( edge, self );
		if ( !isdefined( test ) || abs( test[2] - ground[2] ) > 30 )
			cost += 230;
	}
	return cost;
}

// On a short bounce the first crate leaves the C-130 about 275 units
// from the throw. A longer roll can shift the entire strip almost one
// release interval (200 units). Check both ends, including the offset
// of tag_ground, and the space between them. The real throw, flight,
// impact and pickup all still belong to IW4.
bot_mega_strip( position, bearing )
{
	if ( !isdefined( bearing ) )
		bearing = position - self.origin;
	along = vectornormalize( ( bearing[0], bearing[1], 0 ) );
	side = ( 0 - along[1], along[0], 0 );
	start = ( self.origin[0], self.origin[1], position[2] ) + side * 32;
	cost = 0;
	last = undefined;
	for ( i = 0; i < 5; i++ )
	{
		probe = start + along * ( 275 + i * 200 );
		ground = maps\mp\bots\_bw_field::floorPoint( probe + (0,0,48), self );
		if ( !isdefined( ground ) || !maps\mp\bots\_bw_field::sky( ground ) ||
			!maps\mp\bots\_bw_field::onRoute( ground, self ) )
			return undefined;
		here = ground + (0,0,36);
		if ( i )
		{
			if ( !bullettracepassed( last, here, false, self ) ||
				!maps\mp\bots\_bw_field::clearApproach( ( last + here ) * 0.5, self ) )
				return undefined;
		}
		last = here;
		for ( sideIndex = -1; sideIndex <= 1; sideIndex += 2 )
		{
			edge = here + side * ( sideIndex * 56 );
			if ( !bullettracepassed( here, edge, false, self ) ||
				!maps\mp\bots\_bw_field::clearApproach( edge, self ) ||
				!isdefined( maps\mp\bots\_bw_field::floorPoint( edge, self ) ) )
				cost += 215;
		}
	}
	return cost;
}

// Prefer a drop near friendly cover. Estimate danger from observations,
// never by tracing a line from the eyes of an unobserved opponent.
bot_get_safe_airdrop_position( streakName )
{
	bestPosition = undefined;
	bestScore = 2147483647;
	myEye = self geteye();
	contact = self BotRecentContact( 3800, 1500 );
	mega = streakName == "airdrop_mega";
	limit = 520;
	if ( mega )
		limit = 965;

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		distSq = distancesquared( self.origin, wp.origin );

		if ( distSq < 128 * 128 || distSq > limit * limit || wp.type == "climb" || wp.type == "prone" ||
			wp.children.size < 2 || abs( wp.origin[2] - self.origin[2] ) > 100 )
		{
			continue;
		}

		position = wp.origin + ( 0, 0, 18 );
		// A point farther along the apron can supply the heading. Keep
		// the marker close enough to throw with the normal release.
		if ( mega && ( distSq > 375 * 375 || distSq < 235 * 235 ) )
		{
			flat = wp.origin - self.origin;
			spot = self.origin + vectornormalize( ( flat[0], flat[1], 0 ) ) * 285;
			landing = maps\mp\bots\_bw_field::floorPoint( spot + (0,0,62), self );
			if ( !isdefined( landing ) )
				continue;
			position = landing + (0,0,16);
			distSq = distancesquared( self.origin, landing );
		}

		if ( !bullettracepassed( myEye, position, false, self ) || !self bot_airdrop_position_has_sky( position, streakName ) )
		{
			continue;
		}

		dist = sqrt( distSq );
		score = int( abs( dist - 300 ) * 5 + abs( wp.origin[2] - self.origin[2] ) * 6 );

		if ( isdefined( contact ) )
		{
			range = distance( contact, position );
			score -= int( clamp( range, 0, 1450 ) * 0.74 );
			if ( range < 920 && bullettracepassed( position, contact + ( 0, 0, 42 ), false, self ) )
				score += 615;
		}
		if ( level.teambased )
		{
			foreach ( mate in level.players )
			{
				if ( !isdefined( mate ) || mate == self || !isdefined( mate.team ) || mate.team != self.team || !isreallyalive( mate ) )
					continue;
				gap = distance( position, mate.origin );
				if ( gap < 86 )
					score += 750;
				else if ( gap < 640 )
					score -= int( ( 640 - gap ) * 0.23 );
			}
		}

		if ( score >= bestScore || !self bot_marker_lane( position ) )
			continue;
		cost = self bot_airdrop_clearance_cost( position );
		if ( !isdefined( cost ) || score + cost >= bestScore )
			continue;
		if ( mega )
		{
			strip = self bot_mega_strip( position );
			if ( !isdefined( strip ) )
				continue;
			cost += strip;
		}
		if ( score + cost < bestScore )
		{
			bestScore = score + cost;
			bestPosition = position;
		}
	}

	return bestPosition;
}
// Killstreak target helpers.
/*
	Returns if any harriers exists that is an enemy
*/
isAnyEnemyPlanes()
{
	if ( !isdefined( level.harriers ) )
	{
		return false;
	}

	for ( i = 0; i < level.harriers.size; i++ )
	{
		plane = level.harriers[ i ];

		if ( !isdefined( plane ) )
		{
			continue;
		}

		if ( level.teambased && plane.team == self.team )
		{
			continue;
		}

		if ( isdefined( plane.owner ) && plane.owner == self )
		{
			continue;
		}

		return true;
	}

	return false;
}

/*
	Bots think to use killstreaks
*/
bot_move_to_killstreak_cover( streakName, lifeId, data )
{
	if ( data.cover_attempted || lifeId != self.deaths || self HasScriptGoal() || self.bot_lock_goal || streakName == "sentry" || self nearAnyOfWaypoints( 128, getWaypointsOfType( "camp" ) ) )
	{
		return false;
	}

	campSpot = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "camp" ), 1024 ) ) );

	if ( !isdefined( campSpot ) )
	{
		return false;
	}

	data.cover_attempted = true;
	self BotNotifyBotEvent( "killstreak", "camp", streakName, campSpot );
	self SetScriptGoal( campSpot.origin, 16 );
	self bot_wait_for_script_goal();
	data.dofastcontinue = true;
	return true;
}

bot_call_sentry_streak( streakName, ksWeap )
{
	if ( self HasScriptAimPos() )
	{
		return;
	}

	myEye = self geteye();
	angles = self getplayerangles();
	forwardTrace = bullettrace( myEye, myEye + anglestoforward( angles ) * 1024, false, self );

	if ( distancesquared( self.origin, forwardTrace[ "position" ] ) < 1000 * 1000 && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 )
	{
		return;
	}

	self BotNotifyBotEvent( "killstreak", "call", streakName );
	self BotStopMoving( true );
	self SetScriptAimPos( forwardTrace[ "position" ] );

	if ( !self changeToWeapon( ksWeap ) )
	{
		self BotStopMoving( false );
		self ClearScriptAimPos();
		return;
	}

	wait 1;
	self notify( "place_sentry" );
	wait 0.05;
	self notify( "cancel_sentry" );
	wait 0.5;
	self BotStopMoving( false );
	self ClearScriptAimPos();
}

bot_call_ride_streak( streakName, ksWeap )
{
	location = undefined;

	if ( streakName == "predator_missile" )
	{
		location = self getKillstreakTargetLocation();

		if ( !isdefined( location ) )
		{
			return;
		}

	}
	else if ( streakName == "ac130" )
	{
		if ( isdefined( level.ac130player ) || level.ac130inuse )
		{
			return;
		}
	}
	else if ( streakName == "helicopter_minigun" )
	{
		if ( isdefined( level.chopper ) )
		{
			return;
		}
	}
	else
	{
		return;
	}

	if ( isdefined( location ) )
	{
		self BotNotifyBotEvent( "killstreak", "call", streakName, location );
	}
	else
	{
		self BotNotifyBotEvent( "killstreak", "call", streakName );
	}

	self BotRandomStance();
	self BotStopMoving( true );

	if ( !self changeToWeapon( ksWeap ) )
	{
		self BotStopMoving( false );
		return;
	}

	wait 3;
	self BotStopMoving( false );
}

// If a roof blocks every throw, walk to a nearby firing point on the
// existing graph. Keep the bot on the approach side of the landing area.
// Recheck the real eye position and bounce corridor after walking.
// Compare the walk to the launch point, not just its straight-line
// distance. On Terminal the closest open ground may be a floor below.
bot_find_drop_approach( streakName, nearby, item )
{
	root = getNearestWaypoint( self.origin );
	if ( !isdefined( root ) || root < 0 )
		return undefined;
	contact = self BotRecentContact( 5400, 1700 );
	best = undefined;
	// Indoor spawns may be several halls away from the apron. Explore
	// more of the graph in quiet play, without taking longer detours
	// from an objective or spending a whole frame looking for a site.
	range = 2250;
	if ( !isdefined( contact ) && ( level.gametype == "war" || level.gametype == "dm" ) )
		range = 4200;
	cost = range + 480;
	deadline = gettime() + 550;
	queue = NewHeap( ::ReverseHeapAStar );
	seen = [];
	begin = spawnstruct();
	begin.index = root;
	begin.f = distance( self.origin, level.waypoints[root].origin );
	seen[root] = begin;
	queue HeapInsert( begin );
	for ( scan = 0; queue.data.size; scan++ )
	{
		if ( scan && !( scan % 28 ) )
		{
			wait 0.05;
			if ( !self bot_can_plan_drop( item, nearby ) )
				return undefined;
			if ( gettime() >= deadline )
				break;
		}
		step = queue.data[0];
		queue HeapRemove();
		step.closed = true;
		if ( step.f >= cost || step.f > range )
			break;
		node = level.waypoints[step.index];
		test = node.origin + (0,0,48);
		launch = node.children.size >= 2 && distancesquared( self.origin, node.origin ) >= 84 * 84;
		if ( launch && isdefined( contact ) && distancesquared( node.origin, contact ) < 620 * 620 )
			launch = false;
		// A kit lands a few steps in front of the operator. Unlike a
		// thrown marker, the operator must also be outside the building.
		if ( launch && isdefined( nearby ) && nearby &&
			maps\mp\bots\_bw_field::sky( node.origin ) &&
			maps\mp\bots\_bw_field::clearance( node.origin, self ) )
			return step;
		foreach ( index in node.children )
		{
			point = level.waypoints[index];
			if ( point.type == "climb" || point.type == "prone" || point.type == "ladder" )
				continue;
			reach = distance( point.origin, node.origin );
			rise = abs( point.origin[2] - node.origin[2] );
			walkCost = step.f + reach + rise * 0.6;
			if ( walkCost <= range && walkCost < cost )
			{
				if ( !isdefined( seen[index] ) )
				{
					entry = spawnstruct();
					entry.index = index;
					entry.f = walkCost;
					seen[index] = entry;
					queue HeapInsert( entry );
				}
				else if ( !isdefined( seen[index].closed ) && seen[index].f > walkCost )
				{
					seen[index].f = walkCost;
					queue HeapAStarRescore( seen[index] );
				}
			}
			if ( ( isdefined( nearby ) && nearby ) || !launch || reach < 164 || reach > 450 || rise > 38 || point.children.size < 2 )
				continue;
			value = step.f + abs( 280 - reach ) * 0.8;
			if ( value >= cost )
				continue;
			position = point.origin + (0,0,18);
			if ( isdefined( contact ) && distancesquared( position, contact ) < 555 * 555 )
				continue;
			if ( !bullettracepassed( test, position, false, self ) ||
				 !bullettracepassed( node.origin + (0,0,19), position, false, self ) ||
				 !self bot_airdrop_position_has_sky( position, streakName ) )
				continue;
			room = self bot_airdrop_clearance_cost( position );
			if ( !isdefined( room ) || value + room >= cost )
				continue;
			cost = value + room;
			best = step;
		}
	}
	return best;
}

bot_still_needs_drop( item, nearby )
{
	if ( !nearby )
		return isdefined( self.pers["killstreaks"][0] ) && self.pers["killstreaks"][0] == item;
	if ( isdefined( self.pers["bw_ready"] ) )
	{
		foreach ( pending in self.pers["bw_ready"] )
		{
			if ( pending == item )
				return true;
		}
	}
	return false;
}

// A search can span several ticks. The owner, order and area must
// still be available before committing a new movement goal.
bot_can_plan_drop( item, nearby )
{
	return !self HasScriptGoal() && !self HasScriptAimPos() && !self HasScriptEnemy() &&
		!self hasThreat() && self bot_can_seek_crate() && !self bot_has_critical_objective_need() &&
		!self isemped() && self bot_still_needs_drop( item, nearby ) &&
		( !isdefined( self.bot.last_hit_at ) || gettime() - self.bot.last_hit_at >= 950 );
}

bot_watch_drop_route( item, nearby, step, streakName )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "new_goal" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "bw_drop_finished" );
	level endon( "game_ended" );
	last = self.origin;
	moved = gettime();
	inspect = moved + 850;
	for ( ;; )
	{
		wait 0.15;
		if ( self bot_has_critical_objective_need() || self isusingremote() || self hasThreat() ||
			 self isemped() || self HasScriptEnemy() || !self bot_still_needs_drop( item, nearby ) ||
			 ( isdefined( self.bot.last_hit_at ) && gettime() - self.bot.last_hit_at < 950 ) )
		{
			self notify( "bw_drop_interrupted" );
			return;
		}

		// Stop at the first viable opening along the path. Do not spend
		// the full allowance pushing against a blocked exit.
		if ( distancesquared( self.origin, last ) > 80 * 80 )
		{
			last = self.origin;
			moved = gettime();
		}
		if ( gettime() - moved >= 2450 )
		{
			self notify( "bw_drop_interrupted" );
			return;
		}
		if ( gettime() < inspect || !self isonground() || self isonladder() || self ismantling() )
			continue;
		inspect = gettime() + 850;
		if ( nearby )
			place = self maps\mp\bots\_bw_field::site( true );
		else
			place = self bot_get_safe_airdrop_position( streakName );
		if ( isdefined( place ) )
		{
			step.opening = true;
			self notify( "bw_drop_interrupted" );
			return;
		}
	}
}

bot_seek_drop_site( streakName, data, receipt )
{
	if ( !isdefined( data ) || !isdefined( level.waypoints ) || !level.waypoints.size ||
		( !isdefined( receipt ) && gettime() - data.ready_since < 950 ) ||
		( isdefined( data.drop_retry ) && gettime() < data.drop_retry ) ||
		( isdefined( level.bw_drop_search ) && gettime() < level.bw_drop_search ) )
		return false;

	nearby = isdefined( receipt );
	if ( nearby )
		item = receipt;
	else
		item = self.pers["killstreaks"][0];
	if ( !self bot_can_plan_drop( item, nearby ) )
		return false;

	level.bw_drop_search = gettime() + 350;
	data.drop_retry = gettime() + randomintrange( 9400, 12800 );
	step = self bot_find_drop_approach( streakName, nearby, item );
	if ( !isdefined( step ) || !self bot_can_plan_drop( item, nearby ) )
		return true;
	goal = level.waypoints[step.index].origin;
	// Allow time to cross the building only while we keep advancing.
	budget = clamp( 2.8 + step.f / 145.0, 4.5, 26 );
	self BotAiWrite( "utility", "drop_approach", streakName, "distance=" + int( distance( goal, self.origin ) ) );
	self SetScriptGoal( goal, 36, "drop_approach" );
	self thread bot_watch_drop_route( item, nearby, step, streakName );
	path = self waittill_any_timeout( budget, "goal", "bad_path", "new_goal", "bw_drop_interrupted", "bw_order_changed" );
	self notify( "bw_drop_finished" );
	self BotAiWrite( "utility", "drop_result", streakName, "path=" + path );
	if ( path != "new_goal" && isdefined( self.bot.objective_run ) && self.bot.objective_run == "drop_approach" )
	{
		self ClearScriptGoal();
		if ( path == "goal" || isdefined( step.opening ) )
		{
			data.dofastcontinue = true;
			if ( nearby )
				item.bw_retry = gettime();
		}
	}
	return true;
}

// Check the actual release direction after the equip animation. Keep
// the ticket if a threat or a new order interrupts the preparation.
bot_line_up_marker( aim, item, ksWeap )
{
	deadline = gettime() + 1500;
	while ( gettime() < deadline )
	{
		if ( self getcurrentweapon() != ksWeap || !self HasScriptAimPos() ||
			self GetScriptAimPos() != aim || !self bot_still_needs_drop( item, false ) ||
			!self isonground() || self isonladder() || self ismantling() || self isemped() ||
			self HasScriptEnemy() || self bot_has_critical_objective_need() ||
			( self hasThreat() && ( !isdefined( self.bot.target.no_trace_time ) || self.bot.target.no_trace_time < 1300 ) ) ||
			( isdefined( self.bot.last_hit_at ) && gettime() - self.bot.last_hit_at < 950 ) )
			return false;
		forward = anglestoforward( self getplayerangles() );
		if ( lengthsquared( self getvelocity() ) < 100 && vectordot( forward, vectornormalize( aim - self geteye() ) ) >= 0.997 )
			return true;
		wait 0.05;
	}
	return false;
}

bot_call_airdrop_streak( streakName, ksWeap, data )
{
	if ( self HasScriptAimPos() || !self isonground() || self isonladder() || self ismantling() ||
		( streakName != "airdrop_mega" && level.littlebirds > 2 ) )
	{
		return;
	}

	dropPosition = self bot_get_safe_airdrop_position( streakName );
	if ( !isdefined( dropPosition ) )
	{
		self bot_seek_drop_site( streakName, data );
		return;
	}
	aim = self bot_airdrop_marker_aim( dropPosition );

	if ( self.pers[ "bots" ][ "skill" ][ "base" ] > 3 && ( distancesquared( self.origin, dropPosition ) < 96 * 96 || !self bot_airdrop_position_has_sky( dropPosition, streakName ) ) )
	{
		return;
	}

	previous = self getcurrentweapon();
	self BotStopMoving( true );
	self SetScriptAimPos( aim );

	if ( !self changeToWeapon( ksWeap ) || !self bot_line_up_marker( aim, data.last_reward, ksWeap ) ||
		( streakName == "airdrop_mega" && !isdefined( self bot_mega_strip( dropPosition, anglestoforward( self getplayerangles() ) ) ) ) )
	{
		self BotStopMoving( false );
		if ( self HasScriptAimPos() && self GetScriptAimPos() == aim )
			self ClearScriptAimPos();
		if ( self getcurrentweapon() == ksWeap && previous != ksWeap && previous != "none" && self hasweapon( previous ) )
			self switchtoweapon( previous );
		return;
	}

	self BotNotifyBotEvent( "killstreak", "call", streakName );
	self thread fire_current_weapon();
	ret = self waittill_any_timeout( 5, "grenade_fire" );
	self notify( "stop_firing_weapon" );

	if ( ret == "timeout" )
	{
		self BotStopMoving( false );
		self ClearScriptAimPos();
		return;
	}

	self ClearScriptAimPos();
	if ( streakName == "airdrop_mega" )
	{
		// The bearing uses the thrower's position when the marker
		// activates. Stepping sideways early can send the last crates
		// across a roof. Break off immediately if the situation changes.
		released = gettime();
		for ( i = 0; i < 23; i++ )
		{
			if ( self hasThreat() || self bot_has_critical_objective_need() ||
				self HasScriptEnemy() || self isusingremote() ||
				( isdefined( self.bot.last_hit_at ) && self.bot.last_hit_at >= released ) )
				break;
			wait 0.05;
		}
	}
	self BotStopMoving( false );
}

bot_killstreak_is_redundant( streakName )
{
	if ( streakName == "harrier_airstrike" && level.planes > 1 )
	{
		return true;
	}

	if ( streakName == "nuke" && isdefined( level.nukeincoming ) )
	{
		return true;
	}

	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 3 )
	{
		return false;
	}

	if ( streakName == "counter_uav" && ( ( level.teambased && level.activecounteruavs[ self.team ] ) || ( !level.teambased && level.activecounteruavs[ self.guid ] ) ) )
	{
		return true;
	}

	if ( streakName == "uav" && ( ( level.teambased && ( level.activeuavs[ self.team ] || level.activecounteruavs[ level.otherteam[ self.team ] ] ) ) || ( !level.teambased && ( level.activeuavs[ self.guid ] || self.isradarblocked ) ) ) )
	{
		return true;
	}

	return streakName == "emp" && ( ( level.teambased && level.teamemped[ level.otherteam[ self.team ] ] ) || ( !level.teambased && isdefined( level.empplayer ) ) );
}

bot_call_map_streak( streakName, ksWeap )
{
	if ( self bot_killstreak_is_redundant( streakName ) )
	{
		return;
	}

	location = undefined;
	directionYaw = undefined;

	switch ( streakName )
	{
		case "harrier_airstrike":
		case "stealth_airstrike":
		case "precision_airstrike":
			location = self getKillstreakTargetLocation();
			directionYaw = randomint( 360 );

			if ( !isdefined( location ) )
			{
				return;
			}

		case "helicopter":
		case "helicopter_flares":
		case "uav":
		case "nuke":
		case "counter_uav":
		case "emp":
			self BotStopMoving( true );
			self BotNotifyBotEvent( "killstreak", "call", streakName, location, directionYaw );

			if ( self changeToWeapon( ksWeap ) )
			{
				wait 1;

				if ( isdefined( location ) )
				{
					self BotFreezeControls( true );
					self notify( "confirm_location", location, directionYaw );
					wait 1;
					self BotFreezeControls( false );
				}
			}

			self BotStopMoving( false );
			break;
	}
}

// An unusable native marker must not hold every earned field item hostage.
// Share the human deployment checks. Keep cover state separate for each queue.
bot_try_extra_streak( data )
{
	if ( !isdefined( level.bw_strikes ) || !isdefined( self.pers["bw_ready"] ) || !self.pers["bw_ready"].size ||
		self BotIsFrozen() || self HasBotJavelinLocation() || self bot_has_critical_objective_need() ||
		self hasThreat() || self inLastStand() || self isusingremote() || self isemped() ||
		( isdefined( self.bot.last_hit_at ) && gettime() - self.bot.last_hit_at < 1000 ) ||
		( isdefined( self.iscarrying ) && self.iscarrying ) || isdefined( self.selectingLocation ) )
		return false;

	choices = self.pers["bw_ready"];
	for ( index = choices.size - 1; index >= 0; index-- )
	{
		retry = choices[index].bw_retry;
		if ( !isdefined( retry ) || gettime() >= retry )
			break;
	}
	if ( index < 0 )
		return false;
	entry = choices[index];
	if ( maps\mp\bots\_bw_remote::needsCover( entry.id ) )
	{
		if ( !isdefined( data.bw_choice ) || data.bw_choice != entry )
		{
			data.bw_choice = entry;
			data.bw_cover = spawnstruct();
			data.bw_cover.cover_attempted = false;
		}
		if ( self bot_move_to_killstreak_cover( entry.id, self.deaths, data.bw_cover ) )
		{
			data.dofastcontinue = true;
			return true;
		}
	}
	// The deployment code needs solid footing. A step off a ledge must
	// not consume the item's retry interval while we are still falling.
	if ( !self isonground() || self isonladder() || self ismantling() )
		return false;
	entry.blocked_outdoors = undefined;
	if ( self scripts\mp\bw_strikes::deploy( entry ) )
		return true;
	// A covered launch site can be unsuitable for the newest reward.
	// Keep its receipt and allow another choice on the next pass.
	entry.bw_retry = gettime() + randomintrange( 3400, 6200 );
	if ( isdefined( entry.blocked_outdoors ) )
		return self bot_seek_drop_site( entry.id, data, entry );
	return false;
}

bot_killstreak_think_loop( data )
{
	if ( data.dofastcontinue )
	{
		data.dofastcontinue = false;
	}
	else
	{
		wait randomintrange( 1, 3 );
	}

	if ( !isdefined( self.pers[ "killstreaks" ][ 0 ] ) )
	{
		data.last_reward = undefined;
		self bot_try_extra_streak( data );
		return;
	}

	if ( self BotIsFrozen() || self HasBotJavelinLocation() || self isDefusing() || self isPlanting() || self isemped() || self isusingremote() || ( self inLastStand() && !self inFinalStand() ) )
	{
		return;
	}

	streakName = self.pers[ "killstreaks" ][ 0 ].streakname;
	if ( !isdefined( streakName ) || self isBombCarrier() || self isFlagCarrier() || self HasPriorityObjective() )
		return;

	// Remembering a contact for several seconds should not prevent a call-in
	// once we have broken contact and taken cover.
	if ( self hasThreat() && ( !isdefined( self.bot.target.no_trace_time ) || self.bot.target.no_trace_time < 1300 ) )
		return;
	if ( isdefined( self.bot.last_hit_at ) && gettime() - self.bot.last_hit_at < 950 )
		return;

	if ( !isdefined( data.last_reward ) || data.last_reward != self.pers["killstreaks"][0] )
	{
		data.last_reward = self.pers["killstreaks"][0];
		data.ready_since = gettime();
		data.cover_attempted = false;
		self BotAiWrite( "combat", "reward_ready", streakName, "streak=" + self.pers[ "cur_kill_streak" ] );
	}

	if ( isdefined( self.iscarrying ) && self.iscarrying )
	{
		self notify( "place_sentry" );
	}

	curWeap = self getcurrentweapon();

	// Stow a marker left over from an interrupted attempt. The next
	// attempt has to recheck the lane before the bot throws.
	if ( issubstr( curWeap, "airdrop_" ) || iskillstreakweapon( curWeap ) )
	{
		self thread changeToWeapon( self getlastweapon() );
		return;
	}

	// Give the current ticket the first attempt. If the sky or the
	// airspace stays blocked, another earned item can still be useful.
	if ( gettime() - data.ready_since >= 8000 && streakName != "nuke" && isWeaponPrimary( curWeap ) &&
		!self HasScriptAimPos() && self bot_try_extra_streak( data ) )
		return;
	if ( !isdefined( self.pers["killstreaks"][0] ) || self.pers["killstreaks"][0] != data.last_reward )
		return;

	if ( level.ingraceperiod && maps\mp\killstreaks\_killstreaks::deadlykillstreak( streakName ) )
	{
		return;
	}

	ksWeap = maps\mp\killstreaks\_killstreaks::getkillstreakweapon( streakName );

	if ( curWeap == "none" || !isWeaponPrimary( curWeap ) )
	{
		curWeap = self getlastweapon();
	}

	lifeId = self.pers[ "killstreaks" ][ 0 ].lifeid;

	if ( !isdefined( lifeId ) )
	{
		lifeId = -1;
	}

	if ( isStrStart( streakName, "helicopter_" ) && self isAnyEnemyPlanes() && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 && gettime() - data.ready_since < 9500 )
	{
		return;
	}

	if ( maps\mp\killstreaks\_killstreaks::isridekillstreak( streakName ) || maps\mp\killstreaks\_killstreaks::iscarrykillstreak( streakName ) )
	{
		if ( self inLastStand() || self bot_move_to_killstreak_cover( streakName, lifeId, data ) )
		{
			return;
		}

		if ( streakName == "sentry" )
		{
			self bot_call_sentry_streak( streakName, ksWeap );
		}
		else
		{
			self bot_call_ride_streak( streakName, ksWeap );
		}

		return;
	}

	if ( streakName == "airdrop_mega" || streakName == "airdrop_sentry_minigun" || streakName == "airdrop" )
	{
		self bot_call_airdrop_streak( streakName, ksWeap, data );
		return;
	}

	self bot_call_map_streak( streakName, ksWeap );
}

/*
	Bots think to use killstreaks
*/
bot_killstreak_think()
{
	self endon( "disconnect" );
	self endon( "death" );
	level endon( "game_ended" );
	
	data = spawnstruct();
	data.dofastcontinue = false;
	
	for ( ;; )
	{
		self bot_killstreak_think_loop( data );
	}
}

/*
	Bots do random stance
*/
BotRandomStance()
{
	if ( randomint( 100 ) < 80 )
	{
		self BotSetStance( "prone" );
	}
	else if ( randomint( 100 ) < 60 )
	{
		self BotSetStance( "crouch" );
	}
	else
	{
		self BotSetStance( "stand" );
	}
}

/*
	Bots will use a random equipment
*/
BotUseRandomEquipment()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	nade = undefined;
	
	// in mw2, can only one of these...
	if ( self getammocount( "claymore_mp" ) )
	{
		nade = "claymore_mp";
	}
	
	if ( self getammocount( "flare_mp" ) )
	{
		nade = "flare_mp";
	}
	
	if ( self getammocount( "c4_mp" ) )
	{
		nade = "c4_mp";
	}
	
	if ( !isdefined( nade ) )
	{
		return;
	}
	
	self botThrowGrenade( nade, 0.05 );
}

/*
	Bots will look at a random thing
*/
BotLookAtRandomThing( obj_target )
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( self HasScriptAimPos() )
	{
		return;
	}
	
	if ( self hasThreat() || isdefined( self.bot.blinded ) )
		return;
	rand = randomint( 100 );
	contact = self BotRecentContact( 2300, 650 );
	height = ( 0, 0, self getplayerviewheight() * 0.8 );
	if ( isdefined( contact ) && distancesquared( contact, self.origin ) < 1200 * 1200 && rand < 60 )
		origin = BotUncertainPoint( contact, 52 ) + height;
	else if ( isdefined( obj_target ) && rand < 50 )
		origin = ( obj_target.origin[ 0 ], obj_target.origin[ 1 ], self.origin[ 2 ] ) + height;
	else
	{
		// Check another approach without first scanning for hidden players.
		angle = self.angles[ 1 ] + randomfloatrange( 55, 164 );
		if ( self.bot.route_seed % 2 )
			angle = self.angles[ 1 ] * 2 - angle;
		origin = self.origin + height + anglestoforward( ( 0, angle, 0 ) ) * 760;
	}

	self SetScriptAimPos( origin );
	stop = gettime() + randomintrange( 650, 1750 );
	while ( gettime() < stop && !self hasThreat() && !isdefined( self.bot.blinded ) )
	{
		if ( !self HasScriptAimPos() || self GetScriptAimPos() != origin )
			return;
		wait 0.1;
	}

	if ( self HasScriptAimPos() && self GetScriptAimPos() == origin )
		self ClearScriptAimPos();
}

/*
	Bots will do stuff while waiting for objective
*/
bot_do_random_action_for_objective( obj_target )
{
	self endon( "death" );
	self endon( "disconnect" );

	// Capture loops call this frequently. Let the active action finish instead of
	// killing it before its state can be released.
	if ( isdefined( self.bot.random_obj_action ) )
	{
		return;
	}

	self.bot.random_obj_action = true;
	factor = self BotGetDecisionFactor();
	equipmentChance = 80 - int( factor * 45 );
	lookChance = 75 + int( factor * 15 );

	if ( !self hasThreat() && randomint( 100 ) < equipmentChance )
	{
		self thread BotUseRandomEquipment();
	}

	if ( randomint( 100 ) < lookChance )
	{
		self thread BotLookAtRandomThing( obj_target );
	}

	wait 2;
	self.bot.random_obj_action = undefined;
}

/*
	Bots hang around the enemy's flag to spawn kill em
*/
bot_dom_spawnkill_limit()
{
	limit = 1;

	if ( self bot_is_competitive() && self bot_get_alive_team_bot_count() >= 6 )
	{
		limit = 2;
	}

	return limit;
}

bot_dom_spawnkill_active_count()
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !isalive( player ) || !player is_bot() || player.team != self.team || !isdefined( player.bot.dom_spawnkill_active ) || !player.bot.dom_spawnkill_active )
		{
			continue;
		}

		count++;
	}

	return count;
}

bot_dom_try_claim_spawnkill()
{
	if ( self.bot.dom_spawnkill_active )
	{
		return true;
	}

	if ( self bot_dom_spawnkill_active_count() >= self bot_dom_spawnkill_limit() )
	{
		return false;
	}

	if ( !self BotTryClaimAction( "objective", 22000, 1000, "dom_spawn_control" ) )
	{
		return false;
	}

	self.bot.dom_spawnkill_active = true;
	return true;
}

bot_dom_release_spawnkill( reason, releaseAction )
{
	self.bot.dom_spawnkill_active = false;

	if ( releaseAction )
	{
		self BotReleaseAction( "objective", reason );
	}
}

/*
	Spawn control is a luxury role: the team must still lead two flags to one, the
	target flag must remain hostile, and no owned flag may be flashing.
*/
bot_dom_spawnkill_state_valid( flag, myTeam, myFlagCount )
{
	if ( !isdefined( flag ) || !isdefined( level.flags ) || maps\mp\gametypes\dom::getteamflagcount( myTeam ) != myFlagCount )
	{
		return false;
	}

	otherTeam = getotherteam( myTeam );
	otherFlagCount = maps\mp\gametypes\dom::getteamflagcount( otherTeam );

	if ( myFlagCount <= otherFlagCount || otherFlagCount != 1 || flag maps\mp\gametypes\dom::getflagteam() == myTeam )
	{
		return false;
	}

	for ( i = 0; i < level.flags.size; i++ )
	{
		checkFlag = level.flags[ i ];

		if ( checkFlag maps\mp\gametypes\dom::getflagteam() == myTeam && checkFlag.useobj.objpoints[ myTeam ].isflashing )
		{
			return false;
		}
	}

	return true;
}

bot_dom_spawn_kill_think_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	myFlagCount = maps\mp\gametypes\dom::getteamflagcount( myTeam );
	
	if ( myFlagCount == level.flags.size )
	{
		return;
	}
	
	otherFlagCount = maps\mp\gametypes\dom::getteamflagcount( otherTeam );
	
	if ( myFlagCount <= otherFlagCount || otherFlagCount != 1 )
	{
		return;
	}
	
	flag = undefined;
	
	for ( i = 0; i < level.flags.size; i++ )
	{
		if ( level.flags[ i ] maps\mp\gametypes\dom::getflagteam() == myTeam )
		{
			continue;
		}
		
		flag = level.flags[ i ];
	}
	
	if ( !isdefined( flag ) )
	{
		return;
	}

	if ( !self bot_dom_try_claim_spawnkill() )
	{
		return;
	}

	hold = self bot_get_tactical_position( flag.origin, 384, 1024 );
	self BotNotifyBotEvent( "dom", "start", "spawnkill", flag );
	self SetScriptGoal( hold, 192 );
	self thread bot_dom_watch_flags( flag, myFlagCount, myTeam );
	result = self bot_wait_for_script_goal();

	if ( result == "goal" && self bot_dom_spawnkill_state_valid( flag, myTeam, myFlagCount ) )
	{
		self SetScriptGoal( hold, 224 );
		holdUntil = gettime() + randomintrange( 8, 15 ) * 1000;

		while ( gettime() < holdUntil && self bot_dom_spawnkill_state_valid( flag, myTeam, myFlagCount ) )
		{
			wait 0.25;
		}

		self ClearScriptGoal();
	}

	self BotNotifyBotEvent( "dom", "stop", "spawnkill", flag );
	self bot_dom_release_spawnkill( "dom_spawn_control_complete", result != "new_goal" );
}

/*
	Bots hang around the enemy's flag to spawn kill em
*/
bot_dom_spawn_kill_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( level.gametype != "dom" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait( randomintrange( 10, 20 ) );
		
		if ( self BotCombatClassIs( "spawn_controller" ) )
		{
			if ( randomint( 100 ) < 8 )
			{
				continue;
			}
		}
		else if ( randomint( 100 ) < 55 )
		{
			continue;
		}
		
		if ( self HasScriptGoal() || self.bot_lock_goal )
		{
			continue;
		}
		
		self bot_dom_spawn_kill_think_loop();
	}
}

/*
	Calls 'bad_path' when the flag count changes
*/
bot_dom_watch_flags( flag, count, myTeam )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !self bot_dom_spawnkill_state_valid( flag, myTeam, count ) )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
}

/*
	Bots watches their own flags and protects them when they are under capture
*/
bot_dom_def_think_loop()
{
	myTeam = self.pers[ "team" ];
	flag = undefined;
	rank = self bot_get_team_rank();
	actorLimit = self bot_objective_actor_limit( 2, 1, 35 );

	for ( i = 0; i < level.flags.size; i++ )
	{
		if ( level.flags[ i ] maps\mp\gametypes\dom::getflagteam() != myTeam )
		{
			continue;
		}
		
		if ( !level.flags[ i ].useobj.objpoints[ myTeam ].isflashing )
		{
			continue;
		}
		
		if ( !isdefined( flag ) || distancesquared( self.origin, level.flags[ i ].origin ) < distancesquared( self.origin, flag.origin ) )
		{
			flag = level.flags[ i ];
		}
	}
	
	if ( !isdefined( flag ) )
	{
		return;
	}

	if ( rank >= actorLimit )
	{
		self bot_move_to_tactical_position( flag.origin, 128, 512 );
		return;
	}
	
	self BotNotifyBotEvent( "dom", "start", "defend", flag );
	
	self SetScriptGoal( flag.origin, 128 );
	
	self thread bot_dom_watch_for_flashing( flag, myTeam );
	self thread bots_watch_touch_obj( flag );

	self bot_wait_for_script_goal();

	self BotNotifyBotEvent( "dom", "stop", "defend", flag );
}

/*
	Bots watches their own flags and protects them when they are under capture
*/
bot_dom_def_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( level.gametype != "dom" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait( randomintrange( 1, 3 ) );
		
		if ( randomint( 100 ) < 35 )
		{
			continue;
		}
		
		if ( self HasScriptGoal() || self.bot_lock_goal )
		{
			continue;
		}
		
		self bot_dom_def_think_loop();
	}
}

/*
	Watches while the flag is under capture
*/
bot_dom_watch_for_flashing( flag, myTeam )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( flag ) )
		{
			break;
		}
		
		if ( flag maps\mp\gametypes\dom::getflagteam() != myTeam || !flag.useobj.objpoints[ myTeam ].isflashing )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
}

/*
	Bots capture dom flags
*/
bot_dom_cap_think_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	actorLimit = self bot_objective_actor_limit( 3, 2, 45 );

	myFlagCount = maps\mp\gametypes\dom::getteamflagcount( myTeam );

	if ( myFlagCount == level.flags.size )
	{
		return;
	}

	touchingCapture = false;

	for ( i = 0; i < level.flags.size; i++ )
	{
		if ( level.flags[ i ] maps\mp\gametypes\dom::getflagteam() != myTeam && self istouching( level.flags[ i ] ) )
		{
			touchingCapture = true;
			break;
		}
	}

	otherFlagCount = maps\mp\gametypes\dom::getteamflagcount( otherTeam );

	if ( !touchingCapture && game[ "teamScores" ][ myTeam ] >= game[ "teamScores" ][ otherTeam ] )
	{
		if ( myFlagCount < otherFlagCount )
		{
			if ( randomint( 100 ) < 15 )
			{
				return;
			}
		}
		else if ( myFlagCount == otherFlagCount )
		{
			if ( randomint( 100 ) < 35 )
			{
				return;
			}
		}
		else if ( myFlagCount > otherFlagCount )
		{
			if ( randomint( 100 ) < 95 )
			{
				return;
			}
		}
	}

	flag = undefined;
	flags = [];

	for ( i = 0; i < level.flags.size; i++ )
	{
		if ( level.flags[ i ] maps\mp\gametypes\dom::getflagteam() == myTeam )
		{
			continue;
		}

		flags[ flags.size ] = level.flags[ i ];

		// Never abandon an active capture just because this bot was assigned a
		// support rank or the random flag selection picked another objective.
		if ( self istouching( level.flags[ i ] ) )
		{
			flag = level.flags[ i ];
		}
	}

	if ( !isdefined( flag ) && randomint( 100 ) > 30 )
	{
		for ( i = 0; i < flags.size; i++ )
		{
			if ( !isdefined( flag ) || distancesquared( self.origin, flags[ i ].origin ) < distancesquared( self.origin, flag.origin ) )
			{
				flag = flags[ i ];
			}
		}
	}
	else if ( !isdefined( flag ) && flags.size )
	{
		flag = random( flags );
	}

	if ( !isdefined( flag ) )
	{
		return;
	}

	if ( rank >= actorLimit && !self istouching( flag ) )
	{
		self BotNotifyBotEvent( "dom", "go", "support", flag );
		self bot_move_to_tactical_position( flag.origin, 192, 576 );
		return;
	}

	self BotNotifyBotEvent( "dom", "go", "cap", flag );

	self.bot_lock_goal = true;
	self SetScriptGoal( flag.origin, 32 );

	self thread bot_dom_go_cap_flag( flag, myTeam );

	event = self bot_wait_for_script_goal();

	if ( event != "goal" || !isdefined( flag ) || flag maps\mp\gametypes\dom::getflagteam() == myTeam || !self istouching( flag ) )
	{
		self.bot_lock_goal = false;
		return;
	}

	self BotNotifyBotEvent( "dom", "start", "cap", flag );

	// Keep combat active, but do not let normal target strafing or chasing pull
	// the bot off the flag before the capture completes.
	self SetPriorityObjective();
	self SetScriptGoal( self.origin, 24 );

	while ( isdefined( flag ) && flag maps\mp\gametypes\dom::getflagteam() != myTeam && self istouching( flag ) )
	{
		wait 0.5;

		if ( !self hasThreat() )
		{
			self thread bot_do_random_action_for_objective( flag );
		}
	}

	self BotNotifyBotEvent( "dom", "stop", "cap", flag );

	self ClearScriptGoal();
	self ClearPriorityObjective();

	self.bot_lock_goal = false;
}

/*
	Bots capture dom flags
*/
bot_dom_cap_think()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( level.gametype != "dom" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait( randomintrange( 1, 4 ) );
		
		if ( self.bot_lock_goal )
		{
			continue;
		}
		
		if ( !isdefined( level.flags ) || level.flags.size == 0 )
		{
			continue;
		}
		
		self bot_dom_cap_think_loop();
	}
}

/*
	Bot goes to the flag, watching while they don't have the flag
*/
bot_dom_go_cap_flag( flag, myTeam )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		if ( isdefined( flag ) && distancesquared( self.origin, flag.origin ) < 270 * 270 )
			wait 0.12;
		else
			wait 0.55;

		if ( !isdefined( flag ) )
		{
			break;
		}
		
		if ( flag maps\mp\gametypes\dom::getflagteam() == myTeam )
		{
			break;
		}
		
		if ( self istouching( flag ) )
		{
			break;
		}
	}
	
	if ( !isdefined( flag ) || flag maps\mp\gametypes\dom::getflagteam() == myTeam )
	{
		self notify( "bad_path" );
	}
	else
	{
		self notify( "goal" );
	}
}

/*
	Scores Headquarters roles by objective ability and current travel time. The
	closest capable bots enter the point first; a bot already touching the trigger
	keeps its slot so the role cannot oscillate while a capture is in progress.
*/
bot_hq_role_score( trigger, origin )
{
	score = self.pers[ "bots" ][ "skill" ][ "base" ] * 25;
	score += self BotGetPersonalityValue( "objective" ) * 3;
	score += self BotGetPersonalityValue( "teamwork" );
	score += self BotGetPersonalityValue( "mobility" ) * 0.5;
	score -= sqrt( distancesquared( self.origin, origin ) ) * 0.08;

	if ( self istouching( trigger ) )
	{
		score += 10000;
	}

	if ( self BotCombatClassIs( "retake_specialist" ) || self BotCombatClassIs( "objective_bodyguard" ) )
	{
		score += 75;
	}

	return score;
}

bot_hq_role_rank( trigger, origin )
{
	rank = 0;
	myNum = self getentitynumber();
	myScore = self bot_hq_role_score( trigger, origin );

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team )
		{
			continue;
		}

		playerScore = player bot_hq_role_score( trigger, origin );

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank;
}

/*
	Headquarters needs more direct actors than ordinary multi-point modes because
	the only active point is both the scoring source and the current spawn rule.
	Passive team tactics may shape the approach, but never reduce the minimum core.
*/
bot_hq_direct_limit( state )
{
	teamBots = self bot_get_alive_team_bot_count();
	minimum = 2;

	if ( state == "enemy" )
	{
		limit = self bot_objective_actor_limit( 4, 3, 70 );

		if ( teamBots >= 5 )
		{
			minimum = 3;
		}
	}
	else if ( state == "defend" )
	{
		limit = self bot_objective_actor_limit( 3, 2, 65 );
	}
	else
	{
		limit = self bot_objective_actor_limit( 3, 2, 55 );
	}

	if ( teamBots < minimum )
	{
		minimum = teamBots;
	}

	if ( limit < minimum )
	{
		limit = minimum;
	}

	if ( limit > teamBots )
	{
		limit = teamBots;
	}

	return limit;
}

bot_hq_is_under_attack( gameobj, team )
{
	return isdefined( gameobj ) && isdefined( gameobj.objpoints ) && isdefined( gameobj.objpoints[ team ] ) &&
		isdefined( gameobj.objpoints[ team ].isflashing ) && gameobj.objpoints[ team ].isflashing;
}

bot_hq_approach( radio )
{
	// On the scaffold at Quarry the closest floor to the laptop is
	// actually above the capture brush. Use the surveyed lower entrance.
	if ( getdvar( "mapname" ) == "mp_quarry" && distancesquared( radio.origin, ( -3355, 738, -138 ) ) < 4 )
		return ( -3277, 758, -278 );

	if ( getdvar( "mapname" ) == "mp_nightshift" && distancesquared( radio.origin, ( 956, -468, 30 ) ) < 4 )
		return ( 1210, -413, 2 );

	return radio.origin + ( 0, 0, 5 );
}

// Used by action arbitration and air avoidance before the HQ thread claims a goal.
// Attackers converge only after activation. Other defenders may still counter aircraft.
bot_hq_has_immediate_objective_role()
{
	if ( level.gametype != "koth" || !isdefined( level.radio ) || !isdefined( level.radio.gameobject ) )
	{
		return false;
	}

	radio = level.radio;
	gameobj = radio.gameobject;

	if ( !isdefined( gameobj.trigger ) || !isdefined( gameobj.interactteam ) || gameobj.interactteam == "none" )
	{
		return false;
	}

	origin = bot_hq_approach( radio );

	if ( gameobj.ownerteam == self.team )
	{
		if ( !self bot_hq_is_under_attack( gameobj, self.team ) )
		{
			return false;
		}

		return self istouching( gameobj.trigger ) || self bot_hq_role_rank( gameobj.trigger, origin ) < self bot_hq_direct_limit( "defend" );
	}

	return true;
}

bot_hq_capture( gameobj, radio, origin, myTeam )
{
	self BotNotifyBotEvent( "hq", "go", "cap" );
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 32 );
	self thread bot_hq_go_cap( gameobj, radio );
	event = self bot_wait_for_script_goal();

	if ( event != "goal" || !isdefined( gameobj ) || !isdefined( level.radio ) || level.radio != radio ||
		!isdefined( gameobj.trigger ) || !self istouching( gameobj.trigger ) || gameobj.ownerteam == myTeam )
	{
		self.bot_lock_goal = false;
		return;
	}

	self BotNotifyBotEvent( "hq", "start", "cap" );
	self SetPriorityObjective();
	self SetScriptGoal( self.origin, 48 );
	nextAction = 0;

	while ( isdefined( gameobj ) && isdefined( level.radio ) && level.radio == radio &&
		isdefined( gameobj.trigger ) && self istouching( gameobj.trigger ) && gameobj.ownerteam != myTeam )
	{
		if ( gettime() >= nextAction && !self hasThreat() )
		{
			self thread bot_do_random_action_for_objective( gameobj.trigger );
			nextAction = gettime() + 1500;
		}

		wait 0.25;
	}

	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "hq", "stop", "cap" );
}

bot_hq_defend_under_attack( gameobj, radio, origin, rank )
{
	self BotNotifyBotEvent( "hq", "start", "defend" );
	self.bot_lock_goal = true;

	if ( rank == 0 )
	{
		defendOrigin = origin;
	}
	else
	{
		defendOrigin = self bot_get_tactical_position( origin, 64, 256 );
	}

	self SetScriptGoal( defendOrigin, 80 );
	self thread bot_hq_watch_flashing( gameobj, radio );
	event = self bot_wait_for_script_goal();

	if ( event == "goal" && isdefined( level.radio ) && level.radio == radio && self bot_hq_is_under_attack( gameobj, self.team ) )
	{
		// Hold the reached angle while retaining normal combat targeting. Priority
		// objective would suppress fire here, which is correct for capping but not
		// for clearing enemies from an owned Headquarters.
		self SetScriptGoal( self.origin, 112 );

		while ( isdefined( level.radio ) && level.radio == radio && self bot_hq_is_under_attack( gameobj, self.team ) )
		{
			wait 0.25;
		}

		self ClearScriptGoal();
	}

	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "hq", "stop", "defend" );
}

/*
	Bots play Headquarters as a coordinated single-objective mode. Direct actors
	capture or retake; the remainder form a close support ring instead of roaming
	across the map. Owned points use separate inner and outer defensive layers.
*/
bot_hq_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	radio = level.radio;
	gameobj = radio.gameobject;

	if ( !isdefined( gameobj.trigger ) || !isdefined( gameobj.ownerteam ) || !isdefined( gameobj.interactteam ) )
	{
		return;
	}

	origin = bot_hq_approach( radio );
	rank = self bot_hq_role_rank( gameobj.trigger, origin );

	if ( gameobj.ownerteam != myTeam )
	{
		if ( gameobj.interactteam == "none" )
		{
			// Before activation, occupy useful surrounding lanes without revealing the
			// whole team in one tight cluster around the future Headquarters.
			stagingLimit = self bot_hq_direct_limit( "neutral" );

			if ( rank < stagingLimit )
			{
				self bot_move_to_tactical_position( origin, 128, 448 );
			}
			else
			{
				self bot_move_to_tactical_position( origin, 320, 768 );
			}

			return;
		}

		state = "neutral";

		if ( gameobj.ownerteam == otherTeam )
		{
			state = "enemy";
		}

		actorLimit = self bot_hq_direct_limit( state );

		// Never order a bot that is already capturing to vacate the trigger merely
		// because a newly arrived teammate changed the distance-based role order.
		if ( rank >= actorLimit && !self istouching( gameobj.trigger ) )
		{
			// Once interaction is enabled, every support player collapses into the
			// immediate trade radius. Direct actors enter the trigger; these players
			// remain only a few metres away and cover separate nearby approaches.
			if ( state == "enemy" )
			{
				self bot_move_to_tactical_position( origin, 48, 256 );
			}
			else
			{
				self bot_move_to_tactical_position( origin, 64, 320 );
			}

			return;
		}

		self bot_hq_capture( gameobj, radio, origin, myTeam );
		return;
	}

	if ( self bot_hq_is_under_attack( gameobj, myTeam ) )
	{
		actorLimit = self bot_hq_direct_limit( "defend" );

		if ( rank >= actorLimit )
		{
			self bot_move_to_tactical_position( origin, 96, 384 );
			return;
		}

		self bot_hq_defend_under_attack( gameobj, radio, origin, rank );
		return;
	}

	// When the HQ is safe, spread defenders over two close rings. This keeps the
	// team relevant to the objective without stacking every survivor on one spot.
	if ( rank < 3 )
	{
		self bot_move_to_tactical_position( origin, 96, 384 );
	}
	else
	{
		self bot_move_to_tactical_position( origin, 256, 640 );
	}
}

/*
	Bots play headquarters
*/
bot_hq()
{
	self endon( "death" );
	self endon( "disconnect" );
	
	if ( level.gametype != "koth" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait randomfloatrange( 0.45, 0.8 );

		if ( self.bot_lock_goal || self isusingremote() || self BotIsFrozen() || self inLastStand() )
		{
			continue;
		}
		
		if ( !isdefined( level.radio ) )
		{
			continue;
		}
		
		if ( !isdefined( level.radio.gameobject ) )
		{
			continue;
		}
		
		self bot_hq_loop();
	}
}

/*
	Waits until not touching the trigger and it is the current radio.
*/
bot_hq_go_cap( obj, radio )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		wait 0.25;
		
		if ( !isdefined( obj ) )
		{
			break;
		}
		
		if ( self istouching( obj.trigger ) )
		{
			break;
		}
		
		if ( level.radio != radio )
		{
			break;
		}
	}
	
	if ( !isdefined( obj ) || !isdefined( level.radio ) || level.radio != radio )
	{
		self notify( "bad_path" );
	}
	else
	{
		self notify( "goal" );
	}
}

/*
	Waits while the radio is under attack.
*/
bot_hq_watch_flashing( obj, radio )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	myTeam = self.team;
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( obj ) )
		{
			break;
		}
		
		if ( !self bot_hq_is_under_attack( obj, myTeam ) )
		{
			break;
		}
		
		if ( level.radio != radio )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
}

/*
	Bots play sab
*/
bot_sab_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	
	bomb = level.sabbomb;
	bombteam = bomb.ownerteam;
	carrier = bomb.carrier;
	timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;
	
	// the bomb is ours, we are on the offence
	if ( bombteam == myTeam )
	{
		site = level.bombzones[ otherTeam ];
		origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );
		
		// protect our planted bomb
		if ( level.bombplanted )
		{
			self bot_cover_planted_bomb( "sab", site, origin, rank, false );
			return;
		}
		
		// we are not the carrier
		if ( !self isBombCarrier() )
		{
			if ( !isdefined( carrier ) )
			{
				self bot_get_mode_bomb( "sab", bomb );
				return;
			}

			self bot_escort_bomb_carrier( bomb, carrier, rank );
			return;
		}
		
		// Early pressure is useful, but keep some setup time for escorts and picks.
		delayChance = self bot_bomb_plant_delay_chance();

		if ( timeleft >= 90 && distancesquared( self.origin, site.curorigin ) > 720 * 720 && randomint( 100 ) < delayChance )
		{
			return;
		}
		
		self bot_try_plant_bomb( "sab", site, false, false );
		return;
	}
	else if ( bombteam == otherTeam ) // the bomb is theirs, we are on the defense
	{
		site = level.bombzones[ myTeam ];
		
		if ( !isdefined( site.bots ) )
		{
			site.bots = 0;
		}
		
		// protect our site from planters
		if ( !level.bombplanted )
		{
			// kill bomb carrier
			if ( isdefined( carrier ) && ( site.bots > 2 || randomint( 100 ) < 45 ) )
			{
				if ( self HasScriptGoal() )
				{
					return;
				}
				
				origin = self bot_carrier_report( bomb, carrier );
				if ( !isdefined( origin ) )
				{
					self bot_move_to_tactical_position( site.curorigin, 185, 460 );
					return;
				}

				self SetScriptGoal( origin, 64 );
				self thread bot_escort_obj( bomb, carrier );

				self bot_wait_for_script_goal();

				return;
			}
			
			// protect bomb site
			origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );

			if ( self bot_suspects_use( site ) )
			{
				self bot_defend_mode_objective( "sab", "planter", site, origin, false );
				return;
			}
			
			// Else hold a separated lane around the site.
			origin = self bot_get_tactical_position( origin, 192, 640 );

			if ( distancesquared( origin, self.origin ) <= 192 * 192 )
			{
				wait randomfloatrange( 0.9, 2.1 );
				return;
			}
			
			self bot_run_locked_goal( origin, 256, site );
			return;
		}
		
		// bomb is planted we need to defuse
		// Once armed, use the actual interaction volume.
		self bot_answer_plant( "sab", site );
	}
	else // we need to go get the bomb!
	{
		self bot_get_mode_bomb( "sab", bomb );
		return;
	}
}

/*
	Bots play sab
*/
bot_sab()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "sab" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait ( self bot_order_delay( 0.8, 1.25 ) );

		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( !isdefined( level.sabbomb ) )
		{
			continue;
		}
		
		if ( !isdefined( level.bombzones ) || !level.bombzones.size )
		{
			continue;
		}
		
		if ( self isPlanting() || self isDefusing() )
		{
			continue;
		}
		
		self bot_sab_loop();
	}
}

/*
	Bots play sd defenders
*/
bot_sd_defenders_loop( data )
{
	if ( bot_sd_finished() )
		return;
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	
	// bomb not planted, lets protect our sites
	if ( !level.bombplanted )
	{
		// check for a bomb carrier, and camp the bomb
		if ( !level.multibomb && isdefined( level.sdbomb ) )
		{
			bomb = level.sdbomb;
			carrier = level.sdbomb.carrier;
			
			if ( isdefined( carrier ) )
			{
				bomb.bot_was_carried = true;
			}

			// A defender can cover a dropped case after seeing it. The
			// attacking team's pickup marker is not a defender's tracker.
			if ( !isdefined( carrier ) && isdefined( bomb.bot_was_carried ) && bomb.bot_was_carried &&
				!isdefined( self.bot.blinded ) && !self HasScriptGoal() && isdefined( bomb.curorigin ) )
			{
				origin = bomb.curorigin + ( 0, 0, 12 );
				eye = self geteye();
				cone = 0.66;
				if ( self playerads() > 0.5 )
					cone = 0.91;
				if ( distancesquared( self.origin, origin ) < 890 * 890 && getConeDot( origin, eye, self getplayerangles() ) > cone &&
					SmokeTrace( eye, origin, level.smokeradius ) && bullettracepassed( eye, origin, false, self ) )
				{
					self bot_move_to_tactical_position( origin, 160, 425 );
					return;
				}
			}
		}
		
		// pick a site to protect
		if ( !isdefined( level.bombzones ) || !level.bombzones.size )
		{
			return;
		}
		
		sites = level.bombzones;
		
		if ( !sites.size )
		{
			return;
		}
		
		tacticSite = self bot_get_tactic_bomb_site( sites, rank, true );
		foreach ( point in sites )
		{
			if ( self bot_suspects_use( point ) )
			{
				tacticSite = point;
				break;
			}
		}

		if ( isdefined( tacticSite ) )
		{
			site = tacticSite;
		}
		else if ( self bot_is_competitive() )
		{
			site = sites[ rank % sites.size ];
		}
		else if ( data.rand > 50 )
		{
			site = self bot_array_nearest_curorigin( sites );
		}
		else
		{
			site = random( sites );
		}
		
		if ( !isdefined( site ) )
		{
			return;
		}
		
		origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );
		
		if ( self bot_suspects_use( site ) )
		{
			self bot_defend_mode_objective( "sd", "planter", site, origin, true );
			return;
		}
		
		// else hang around the site
		origin = self bot_get_tactical_position( origin, 192, 640 );

		if ( distancesquared( origin, self.origin ) <= 192 * 192 )
		{
			return;
		}
		
		self bot_run_locked_goal( origin, 256 );
		return;
	}
	
	// bomb is planted, we need to defuse
	if ( !isdefined( level.defuseobject ) )
	{
		return;
	}
	
	self bot_answer_plant( "sd", level.defuseobject );
}

/*
	Bots play sd defenders
*/
bot_sd_defenders()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "sd" )
	{
		return;
	}
	
	if ( self.team == game[ "attackers" ] )
	{
		return;
	}
	
	data = spawnstruct();
	data.rand = self BotGetRandom();
	
	for ( ;; )
	{
		if ( isdefined( level.bombplanted ) && level.bombplanted )
		{
			wait randomfloatrange( 0.45, 0.8 );
		}
		else
		{
			wait randomfloatrange( 1.0, 1.6 );
		}
		
		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( self isPlanting() || self isDefusing() )
		{
			continue;
		}
		
		self bot_sd_defenders_loop( data );
	}
}

/*
	Bots play sd attackers
*/
bot_sd_attackers_loop( data )
{
	if ( data.first )
	{
		data.first = false;
	}
	else
	{
		if ( isdefined( level.bombplanted ) && level.bombplanted )
		{
			wait randomfloatrange( 0.45, 0.8 );
		}
		else
		{
			wait ( self bot_order_delay( 1.0, 1.6 ) );
		}
	}
	
	if ( self isusingremote() || self.bot_lock_goal || bot_sd_finished() )
	{
		return;
	}
	
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	
	// bomb planted
	if ( level.bombplanted )
	{
		if ( !isdefined( level.defuseobject ) )
		{
			return;
		}
		
		site = level.defuseobject;
		
		origin = ( site.curorigin[ 0 ], site.curorigin[ 1 ], site.curorigin[ 2 ] + 5 );
		self bot_cover_planted_bomb( "sd", site, origin, rank, false );
		return;
	}

	timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	// dont have a bomb
	if ( !self isBombCarrier() && !level.multibomb )
	{
		if ( !isdefined( level.sdbomb ) )
		{
			return;
		}

		bomb = level.sdbomb;
		carrier = level.sdbomb.carrier;

		// bomb is picked up
		if ( isdefined( carrier ) )
		{
			bomb.bot_was_carried = true;
			bomb.bot_pickup_owner = undefined;
			self bot_escort_bomb_carrier( bomb, carrier, rank );
			return;
		}

		picker = self bot_sd_get_bomb_picker( bomb );

		if ( !isdefined( picker ) )
		{
			return;
		}

		if ( picker != self )
		{
			self bot_sd_stage_for_bomb_pickup( bomb, rank );
			return;
		}

		pickupResult = self bot_get_mode_bomb( "sd", bomb );

		// A normal pickup sets carrier before bot_get_obj() reports completion. If
		// that did not happen, release the reservation so a teammate can recover.
		if ( !isdefined( bomb.carrier ) && isdefined( bomb.bot_pickup_owner ) && bomb.bot_pickup_owner == self )
		{
			bomb.bot_pickup_owner = undefined;

			if ( pickupResult == "bad_path" )
			{
				self.bot.sd_bomb_pickup_retry = gettime() + 2000;
			}
		}

		return;
	}
	
	// Early-round patience is skill dependent, but objective pressure remains real.
	delayChance = self bot_bomb_plant_delay_chance();

	if ( timeleft >= 90 && randomint( 100 ) < delayChance )
	{
		return;
	}
	
	if ( !isdefined( level.bombzones ) || !level.bombzones.size )
	{
		return;
	}
	
	sites = level.bombzones;
	
	if ( !sites.size )
	{
		return;
	}
	
	tacticPlant = self bot_get_tactic_bomb_site( sites, rank, false );

	if ( isdefined( tacticPlant ) )
	{
		plant = tacticPlant;
	}
	else if ( self bot_is_competitive() )
	{
		plant = sites[ ( self.bot.route_seed + rank ) % sites.size ];
	}
	else if ( data.rand > 50 )
	{
		plant = self bot_array_nearest_curorigin( sites );
	}
	else
	{
		plant = random( sites );
	}
	
	if ( !isdefined( plant ) )
	{
		return;
	}
	
	self bot_try_plant_bomb( "sd", plant, true, true );
}

/*
	Bots play sd attackers
*/
bot_sd_attackers()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "sd" )
	{
		return;
	}
	
	if ( self.team != game[ "attackers" ] )
	{
		return;
	}
	
	data = spawnstruct();
	data.rand = self BotGetRandom();
	data.first = true;
	
	for ( ;; )
	{
		self bot_sd_attackers_loop( data );
	}
}

/*
	Bots play capture the flag
*/
bot_follow_mode_carrier( objective, carrier, radius )
{
	if ( !isdefined( carrier ) || !isalive( carrier ) || self HasScriptGoal() )
	{
		return;
	}

	estimate = self bot_carrier_report( objective, carrier );
	if ( !isdefined( estimate ) )
	{
		// Guard the public scoring route when no marker is available.
		if ( isdefined( level.capzones[ carrier.team ] ) )
			self bot_move_to_tactical_position( level.capzones[ carrier.team ].curorigin, 256, 736 );
		return;
	}

	if ( distancesquared( estimate, self.origin ) <= radius * radius )
	{
		wait 0.75;
		return;
	}

	self SetScriptGoal( estimate, radius );
	self thread bot_escort_obj( objective, carrier );

	self bot_wait_for_script_goal();
}

bot_select_carrier_escort_role( mode, state, carrier, farRole )
{
	rank = self bot_escort_rank( carrier );
	closeLimit = self bot_close_escort_limit();
	proposedRole = farRole;

	if ( rank < closeLimit )
	{
		proposedRole = "close_escort";
	}
	else if ( rank < closeLimit + 2 )
	{
		proposedRole = "advance_screen";
	}

	return self bot_select_mode_role( mode, state, proposedRole, 5500 );
}

bot_select_flag_attack_role( mode, state, rank, attackLimit, firstSupport, secondSupport )
{
	proposedRole = "runner";

	if ( rank >= attackLimit )
	{
		proposedRole = secondSupport;

		if ( ( rank - attackLimit ) % 2 == 0 )
		{
			proposedRole = firstSupport;
		}
	}

	// Let the nearest available replacement take over before an old
	// perimeter assignment expires. Preserve other roles for several seconds.
	if ( !rank && self.bot.mode_role_name != "runner" )
	{
		flag = level.teamflags[ getotherteam( self.team ) ];
		if ( isdefined( flag ) && !isdefined( flag.carrier ) && !self bot_pickup_runners( flag ) )
			self.bot.mode_role_until = 0;
	}
	return self bot_select_mode_role( mode, state, proposedRole, 6000 );
}

bot_move_to_route_screen( carrier, destination, offset, minDist, maxDist )
{
	direction = vectornormalize( destination - carrier.origin );
	velocity = carrier getvelocity();
	actual = ( velocity[ 0 ], velocity[ 1 ], 0 );
	if ( lengthsquared( actual ) > 82 * 82 && vectordot( direction, actual ) > 0 )
		direction = vectornormalize( direction + vectornormalize( actual ) );
	screenCenter = carrier.origin + direction * offset;
	self bot_move_to_tactical_position( screenCenter, minDist, maxDist );
}

bot_take_mode_flag( mode, action, flag, includeTarget )
{
	self bot_mode_event( mode, "start", action, flag, includeTarget );
	self bot_cap_get_flag( flag );
	self bot_mode_event( mode, "stop", action, flag, includeTarget );
}

// Plan a waiting spot with a short, visible route to the scoring zone.
// Use geometry and the known approach from the opposing base. No live
// enemy positions are consulted when looking for cover.
bot_flag_wait_position( home, away )
{
	if ( isdefined( self.bot.flag_refuge ) && self.bot.flag_refuge_time > gettime() &&
		distancesquared( self.bot.flag_refuge, home ) < 400 * 400 )
		return self.bot.flag_refuge;

	toward = vectornormalize( away - home );
	best = 2147483647;
	point = home;
	foreach ( wp in level.waypoints )
	{
		gap = distancesquared( home, wp.origin );
		if ( gap > 365 * 365 || gap < 88 * 88 || abs( wp.origin[ 2 ] - home[ 2 ] ) > 62 )
			continue;
		if ( wp.type != "stand" && wp.type != "crouch" )
			continue;
		eye = wp.origin + ( 0, 0, 43 );
		if ( !bullettracepassed( eye, home + ( 0, 0, 40 ), false, self ) )
			continue;
		score = abs( sqrt( gap ) - 186 ) + 0.13 * distance( self.origin, wp.origin );
		if ( !bullettracepassed( eye, eye + toward * 395, false, self ) )
			score -= 105;
		if ( wp.type == "crouch" )
			score -= 32;
		if ( self.bot.nav_failed_until > gettime() && isdefined( self.bot.nav_failed_pos ) &&
			distancesquared( self.bot.nav_failed_pos, wp.origin ) < 90 * 90 )
			score += 350;
		score += randomint( 45 );
		if ( score < best )
		{
			best = score;
			point = wp.origin;
		}
	}
	self.bot.flag_refuge = point;
	self.bot.flag_refuge_time = gettime() + randomintrange( 8200, 13400 );
	return point;
}

bot_watch_flag_run( own, zone, waiting )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "goal" );
	self endon( "new_goal" );
	self endon( "bad_path" );

	for ( ;; )
	{
		wait randomfloatrange( 0.16, 0.31 );
		if ( !self isFlagCarrier() )
			break;
		if ( !isdefined( own ) )
			continue;
		// If both flags leave home, the route back is still useful.
		// Look for shelter on the last approach, then score when clear.
		ready = own maps\mp\gametypes\_gameobjects::ishome();
		if ( ( waiting && ready ) || ( !waiting && !ready && distancesquared( self.origin, zone ) < 635 * 635 ) )
			break;
	}
	self.bot.order_changed_at = gettime();
	self notify( "bw_order_changed" );
}

bot_flag_run( mode, zone, own, away )
{
	waiting = isdefined( own ) && ! ( own maps\mp\gametypes\_gameobjects::ishome() );
	origin = zone;
	radius = 24;
	event = "cap";
	if ( mode == "oneflag" )
		event = "oneflag";

	if ( waiting )
	{
		self bot_select_mode_role( mode, "both_out", "carrier_hold", 5200 );
		origin = self bot_flag_wait_position( zone, away );
		radius = 54;
		if ( distancesquared( self.origin, origin ) < 82 * 82 )
		{
			// Pause in cover, keeping combat available. The outer loop checks
			// the public flag state again in a fraction of a second.
			self BotTryClaimAction( "support", 800, 250, "flag_refuge" );
			if ( !self hasThreat() && self getstance() == "stand" && randomint( 100 ) < 53 )
				self maps\mp\bots\_bot_internal::crouch();
			return;
		}
	}
	else
	{
		self.bot.flag_refuge = undefined;
		self bot_select_mode_role( mode, "carrier_score", "runner", 8000 );
	}

	self BotNotifyBotEvent( event, "start", "cap" );
	self.bot_lock_goal = true;
	self SetPriorityObjective();
	self SetScriptGoal( origin, radius, "deliver" );
	self thread bot_watch_flag_run( own, zone, waiting );
	result = self bot_wait_for_script_goal();
	if ( result == "bad_path" )
		self.bot.flag_refuge = undefined;
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( event, "stop", "cap" );
}

bot_cap_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();

	myflag = level.teamflags[ myTeam ];
	myzone = level.capzones[ myTeam ];

	theirflag = level.teamflags[ otherTeam ];
	theirzone = level.capzones[ otherTeam ];

	if ( self isFlagCarrier() )
	{
		self bot_flag_run( "ctf", myzone.curorigin, myflag, theirzone.curorigin );
		return;
	}

	if ( !myflag maps\mp\gametypes\_gameobjects::ishome() )
	{
		carrier = myflag.carrier;
		roleRank = rank;

		if ( isdefined( theirflag.carrier ) )
		{
			roleRank = self bot_get_team_role_rank_excluding( theirflag.carrier );
			// With both flags out, spare one nearby teammate for the waiting
			// runner while the others intercept or recover our flag.
			if ( isdefined( carrier ) && self bot_get_alive_team_bot_count() >= 4 &&
				!self bot_escort_rank( theirflag.carrier ) &&
				distancesquared( self.origin, theirflag.carrier.origin ) < 825 * 825 )
			{
				self bot_select_mode_role( "ctf", "both_out", "close_escort", 3600 );
				self bot_cover_carrier( theirflag, theirflag.carrier );
				return;
			}
		}

		if ( !isdefined( carrier ) ) // someone doesnt has our flag
		{
			returnLimit = self bot_flag_return_limit();

			state = "own_dropped_" + myflag getCarrierEntNum();
			roleRank = self bot_flag_runner_rank( myflag, theirflag.carrier );

			if ( roleRank < returnLimit )
			{
				role = self bot_select_mode_role( "ctf", state, "returner", 5000 );
			}
			else if ( !isdefined( theirflag.carrier ) && roleRank == returnLimit )
			{
				role = self bot_select_mode_role( "ctf", state, "counter_runner", 5000 );
			}
			else
			{
				role = self bot_select_mode_role( "ctf", state, "return_screen", 5000 );
			}

			if ( role == "returner" )
			{
				self bot_take_mode_flag( "cap", "my_flag", myflag, true );
			}
			else if ( role == "counter_runner" )
			{
				self bot_take_mode_flag( "cap", "their_flag", theirflag, true );
			}
			else
			{
				self bot_move_to_tactical_position( myflag.curorigin, 128, 512 );
			}

			return;
		}

		hunterLimit = self bot_carrier_hunter_limit();

		state = "own_carried_" + carrier getentitynumber();

		if ( roleRank < hunterLimit )
		{
			role = self bot_select_mode_role( "ctf", state, "interceptor", 5000 );
		}
		else if ( theirflag maps\mp\gametypes\_gameobjects::ishome() && roleRank == hunterLimit )
		{
			role = self bot_select_mode_role( "ctf", state, "counter_runner", 5000 );
		}
		else
		{
			role = self bot_select_mode_role( "ctf", state, "capture_blocker", 5000 );
		}

		if ( role == "interceptor" )
		{
			self bot_follow_mode_carrier( myflag, carrier, 72 );
		}
		else if ( role == "counter_runner" )
		{
			self bot_take_mode_flag( "cap", "their_flag", theirflag, true );
		}
		else
		{
			self bot_move_to_tactical_position( theirzone.curorigin, 128, 512 );
		}

		return;
	}

	carrier = theirflag.carrier;

	if ( isdefined( carrier ) )
	{
		state = "enemy_carried_" + carrier getentitynumber();
		role = self bot_select_carrier_escort_role( "ctf", state, carrier, "home_guard" );

		if ( role == "close_escort" )
		{
			self bot_cover_carrier( theirflag, carrier );
		}
		else if ( role == "advance_screen" )
		{
			self bot_move_to_route_screen( carrier, myzone.curorigin, 256, 96, 384 );
		}
		else
		{
			self bot_move_to_tactical_position( myzone.curorigin, 160, 576 );
		}

		return;
	}

	attackLimit = self bot_flag_attack_limit();

	rank = self bot_flag_runner_rank( theirflag, undefined );
	state = "flags_home";
	if ( !theirflag maps\mp\gametypes\_gameobjects::ishome() )
		state = "enemy_flag_dropped";
	role = self bot_select_flag_attack_role( "ctf", state, rank, attackLimit, "home_guard", "attack_screen" );

	if ( role == "runner" )
	{
		self bot_take_mode_flag( "cap", "their_flag", theirflag, true );
	}
	else if ( role == "home_guard" )
	{
		self bot_move_to_tactical_position( myflag.curorigin, 160, 576 );
	}
	else
	{
		self bot_move_to_tactical_position( theirflag.curorigin, 192, 640 );
	}
}

/*
	Bots play capture the flag
*/
bot_cap()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "ctf" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait ( self bot_order_delay( 1.0, 1.6 ) );

		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( !isdefined( level.capzones ) )
		{
			continue;
		}
		
		if ( !isdefined( level.teamflags ) )
		{
			continue;
		}
		
		self bot_cap_loop();
	}
}

/*
	Gets the carriers ent num
*/
getCarrierEntNum()
{
	carrierNum = -1;
	
	if ( isdefined( self.carrier ) )
	{
		carrierNum = self.carrier getentitynumber();
	}
	
	return carrierNum;
}

/*
	Bots go and get the flag
*/
bot_cap_get_flag( flag )
{
	origin = flag.curorigin;
	
	actorLimit = self bot_objective_actor_limit( 2, 1, 0 );
	if ( actorLimit == 1 && ( self bot_get_alive_team_bot_count() >= 5 || distancesquared( self.origin, origin ) < 448 * 448 ) )
		actorLimit = 2;

	if ( flag == level.teamflags[ getotherteam( self.team ) ] )
	{
		attackLimit = self bot_flag_attack_limit();
		if ( attackLimit > actorLimit )
			actorLimit = attackLimit;
	}
	if ( self bot_pickup_runners( flag ) >= actorLimit )
	{
		self bot_move_to_tactical_position( origin, 192, 576 );
		return;
	}

	evt = self bot_run_to_pickup( flag, origin, 24 );
	if ( evt != "goal" )
	{
		self.bot_lock_goal = false;
		return;
	}
	
	if ( !isdefined( flag ) || isdefined( flag.carrier ) || !isdefined( flag.trigger ) )
	{
		self.bot_lock_goal = false;
		return;
	}

	self SetScriptGoal( self.origin, 64 );
	curCarrier = flag getCarrierEntNum();
	
	while ( isdefined( flag ) && curCarrier == flag getCarrierEntNum() && self istouching( flag.trigger ) )
	{
		cur = flag.curprogress;
		wait 0.5;
		
		if ( flag.curprogress == cur )
		{
			break; // some enemy is near us, kill him
		}
	}
	
	self ClearScriptGoal();
	
	self.bot_lock_goal = false;
}

/*
	Demolition mode helpers. Site state, movement and use interactions live here
	so attacker and defender decisions only describe strategy.
*/
bot_dem_site_is_planted( site )
{
	if ( site.label == "_a" )
	{
		return level.bombaplanted;
	}

	if ( site.label == "_b" )
	{
		return level.bombbplanted;
	}

	return site.label == "_c" && isdefined( level.bombcplanted ) && level.bombcplanted;
}

bot_dem_site_origin( site )
{
	return ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );
}

bot_dem_get_site_state()
{
	state = spawnstruct();
	state.planted = [];
	state.available = [];

	for ( i = 0; i < level.bombzones.size; i++ )
	{
		site = level.bombzones[ i ];

		if ( isdefined( site.bombexploded ) && site.bombexploded )
		{
			continue;
		}

		if ( site.label != "_a" && site.label != "_b" && site.label != "_c" )
		{
			continue;
		}

		if ( self bot_dem_site_is_planted( site ) )
		{
			state.planted[ state.planted.size ] = site;
		}
		else
		{
			state.available[ state.available.size ] = site;
		}
	}

	return state;
}

/*
	Wakes the navigation wait when the requested site state changes or the bot
	reaches the interaction trigger.
*/
bot_dem_watch_site_state( site, expectedPlanted )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );

	for ( ;; )
	{
		// Slow polling at range, then react while still inside the trigger.
		if ( distancesquared( self.origin, site.trigger.origin ) < 300 * 300 )
			wait 0.1;
		else
			wait 0.45;

		if ( self bot_dem_site_is_planted( site ) != expectedPlanted || self istouching( site.trigger ) )
		{
			break;
		}
	}

	if ( self bot_dem_site_is_planted( site ) != expectedPlanted )
	{
		self notify( "bad_path" );
	}
	else
	{
		self notify( "goal" );
	}
}

/*
	Moves to a position, briefly holds it and always releases the mode goal.
*/
bot_dem_move_and_camp( origin, radius, minWait, maxWait )
{
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, radius );
	self thread bot_watch_support_order();
	event = self bot_wait_for_script_goal();
	if ( event == "goal" && !self bot_dem_any_site_planted() )
	{
		self BotRandomStance();
		until = gettime() + randomintrange( minWait, maxWait ) * 1000;
		self SetScriptGoal( self.origin, 72 );
		while ( gettime() < until && !self bot_dem_any_site_planted() && !self hasThreat() && !self bot_heard_case() )
			wait 0.3;
		self ClearScriptGoal();
	}
	self.bot_lock_goal = false;
	return event;
}

bot_dem_roam( radius, minWait, maxWait )
{
	if ( !isdefined( level.bombzones ) || !level.bombzones.size )
	{
		return;
	}

	site = random( level.bombzones );
	origin = ( site.curorigin[ 0 ] + randomintrange( 0 - radius, radius ),
		site.curorigin[ 1 ] + randomintrange( 0 - radius, radius ),
		site.curorigin[ 2 ] + 5 );

	self bot_dem_move_and_camp( origin, 256, minWait, maxWait );
}

bot_dem_defend_planted_site( site, radius )
{
	self.bot_lock_goal = true;
	self SetScriptGoal( self bot_dem_site_origin( site ), radius );
	self thread bot_defend_site( site );
	self bot_wait_for_script_goal();
	self.bot_lock_goal = false;
}

/*
	React to a known attempt to disarm a planted charge. Otherwise split
	attackers across active sites using stable team ranks.
*/
bot_dem_choose_planted_site( sites, rank )
{
	active = [];

	for ( i = 0; i < sites.size; i++ )
	{
		if ( self bot_suspects_use( sites[ i ] ) )
		{
			active[ active.size ] = sites[ i ];
		}
	}

	if ( active.size )
	{
		return self bot_array_nearest_curorigin( active );
	}

	return sites[ rank % sites.size ];
}

/*
	Runs the complete attacker post-plant state. The primary defender stays close
	enough to deny a tap while teammates occupy separated approach lanes. Cover is
	held until the assignment expires, the bomb changes state, or an opponent
	is seen or heard attempting a defuse.
*/
bot_dem_protect_planted_site( site, rank )
{
	if ( !isdefined( site ) || !self bot_dem_site_is_planted( site ) )
	{
		return;
	}

	origin = self bot_dem_site_origin( site );
	directLimit = 2;

	if ( self bot_is_competitive() )
	{
		directLimit = 1;
	}

	if ( isdefined( site.waitTime ) && site.waitTime <= 10 )
	{
		directLimit++;
	}

	if ( self bot_suspects_use( site ) && rank < directLimit )
	{
		self bot_dem_defend_planted_site( site, 96 );
		return;
	}

	if ( rank == 0 )
	{
		minDist = 96;
		maxDist = 320;
	}
	else if ( rank <= 2 )
	{
		minDist = 192;
		maxDist = 512;
	}
	else
	{
		minDist = 288;
		maxDist = 720;
	}

	// During the final seconds everybody tightens the ring, but teammates still
	// keep distinct angles instead of stacking directly on the bomb model.
	if ( isdefined( site.waitTime ) && site.waitTime <= 12 )
	{
		minDist = 64;
		maxDist = 384;
	}

	cover = self bot_get_tactical_position( origin, minDist, maxDist );
	self BotNotifyBotEvent( "dem", "start", "post_plant_cover", site );
	self.bot_lock_goal = true;
	self SetScriptGoal( cover, 96 );
	self thread bot_watch_support_order();
	result = self bot_wait_for_script_goal();

	if ( result == "goal" && self bot_dem_site_is_planted( site ) )
	{
		self SetScriptGoal( cover, 128 );
		holdUntil = gettime() + randomintrange( 5, 10 ) * 1000;

		while ( gettime() < holdUntil && self bot_dem_site_is_planted( site ) && !self bot_suspects_use( site ) )
		{
			wait 0.25;
		}

		self ClearScriptGoal();
	}

	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "dem", "stop", "post_plant_cover", site );

	// Do not wait for the outer decision loop when a nearby defender has started
	// defusing. The assigned close players challenge the interaction immediately.
	if ( self bot_dem_site_is_planted( site ) && self bot_suspects_use( site ) && rank < directLimit )
	{
		self bot_dem_defend_planted_site( site, 96 );
	}
}
/*
	Performs the shared Demolition plant/defuse interaction. Defusers keep priority
	during the approach; planters claim it after safely reaching the trigger.
*/
bot_dem_use_site( site, action )
{
	isDefuse = action == "defuse";
	expectedPlanted = isDefuse;
	self BotNotifyBotEvent( "dem", "go", action, site );

	if ( isDefuse )
	{
		self SetPriorityObjective();
	}

	self.bot_lock_goal = true;
	self SetScriptGoal( self bot_bomb_approach( site ), 15 );
	self thread bot_inc_bots( site );
	self thread bot_dem_watch_site_state( site, expectedPlanted );
	event = self bot_wait_for_script_goal();
	invalidState = self bot_dem_site_is_planted( site ) != expectedPlanted;

	if ( event != "goal" || invalidState || site isInUse() || !self istouching( site.trigger ) || self inLastStand() )
	{
		if ( isDefuse )
		{
			self ClearPriorityObjective();
		}

		self.bot_lock_goal = false;
		return false;
	}

	self BotNotifyBotEvent( "dem", "start", action, site );
	self BotRandomStance();
	self SetScriptGoal( self.origin, 64 );
	self bot_wait_stop_move();

	if ( !isDefuse )
	{
		self SetPriorityObjective();
	}

	self bot_hold_bomb_key( site, action );

	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "dem", "stop", action, site );
	return true;
}

bot_dem_choose_plant_site( sites, forceNearest )
{
	if ( !sites.size )
	{
		return undefined;
	}

	if ( forceNearest )
	{
		return self bot_array_nearest_curorigin( sites );
	}

	tacticSite = self bot_get_tactic_bomb_site( sites, self bot_get_team_rank(), false );

	if ( isdefined( tacticSite ) )
	{
		return tacticSite;
	}

	if ( randomint( 100 ) < 50 )
	{
		return self bot_array_nearest_curorigin( sites );
	}

	return random( sites );
}

bot_dem_spawn_camp( spawnClass, minWait, maxWait )
{
	spawnPoints = maps\mp\gametypes\_spawnlogic::getspawnpointarray( spawnClass );

	if ( !spawnPoints.size )
	{
		return;
	}

	spawnpoint = maps\mp\gametypes\_spawnlogic::getspawnpoint_random( spawnPoints );

	if ( distancesquared( spawnpoint.origin, self.origin ) <= 1024 * 1024 )
	{
		return;
	}

	self bot_dem_move_and_camp( spawnpoint.origin, 256, minWait, maxWait );
}

bot_dem_any_site_planted()
{
	return ( isdefined( level.aplanted ) && level.aplanted ) ||
		( isdefined( level.bplanted ) && level.bplanted ) ||
		( isdefined( level.cplanted ) && level.cplanted );
}

/*
	A plant changes the attacker's job immediately. Cancel stale roam, spawn-push
	or hold goals so a bot does not finish crossing the map before noticing it.
	An actual second-site plant interaction and remote killstreak control remain
	uninterrupted.
*/
bot_dem_watch_attacker_plant()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	wasPlanted = self bot_dem_any_site_planted();

	for ( ;; )
	{
		wait 0.1;
		isPlanted = self bot_dem_any_site_planted();

		if ( isPlanted && !wasPlanted )
		{
			isPlanting = isdefined( self.isPlanting ) && self.isPlanting;

			if ( self.bot_lock_goal && !isPlanting && !self isusingremote() )
			{
				self notify( "bad_path" );
			}

			self notify( "dem_plant_priority" );
		}

		wasPlanted = isPlanted;
	}
}

/*
	Attackers favor active sites, protect planted bombs and only occasionally push
	the defender spawn. The final minute remains fully objective committed.
*/
bot_dem_attackers_loop()
{
	state = self bot_dem_get_site_state();
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;
	rank = self bot_get_team_rank();

	// A planted bomb is always the attacker's current objective. Handle this
	// before the match-clock policy because Demolition pauses/extends that clock
	// while its independent bomb timers keep running.
	if ( state.planted.size )
	{
		// If there are enough players to guard the first plant, send a
		// separate pair to the second device. Do not recall the entire
		// attacking team from a site it has already reached.
		if ( state.available.size && self bot_get_alive_team_bot_count() >= 4 )
		{
			second = self bot_array_nearest_curorigin( state.available );
			guard = self bot_response_rank( state.planted[ 0 ].trigger.origin );
			if ( isdefined( second ) && guard >= 2 && self bot_response_rank( second.trigger.origin ) < 2 )
			{
				if ( second isInUse() )
					self bot_cover_user( second, "cover_plant" );
				else
				{
					self BotAiWrite( "support", "dd", "split", "role=second_site" );
					self bot_dem_use_site( second, "plant" );
				}
				return;
			}
		}

		plant = self bot_dem_choose_planted_site( state.planted, rank );
		self bot_dem_protect_planted_site( plant, rank );
		return;
	}

	if ( timeLeft <= 60 )
	{
		plant = self bot_dem_choose_plant_site( state.available, true );

		if ( isdefined( plant ) )
		{
			self bot_dem_use_site( plant, "plant" );
		}

		return;
	}

	if ( !state.available.size )
	{
		self bot_dem_roam( 256, 3, 8 );
		return;
	}

	roll = randomint( 100 );

	if ( roll < 75 )
	{
		plant = self bot_dem_choose_plant_site( state.available, false );

		if ( isdefined( plant ) )
		{
			self bot_dem_use_site( plant, "plant" );
		}

		return;
	}

	if ( roll < 90 )
	{
		self bot_dem_spawn_camp( "mp_dd_spawn_defender_start", 5, 15 );
		return;
	}

	self bot_dem_roam( 256, 3, 8 );
}

bot_dem_attackers()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );

	if ( level.gametype != "dd" || self.team != game[ "attackers" ] )
	{
		return;
	}

	self thread bot_dem_watch_attacker_plant();

	for ( ;; )
	{
		if ( self bot_dem_any_site_planted() )
		{
			thinkTime = 1;
		}
		else
		{
			thinkTime = randomintrange( 3, 5 );
		}

		self waittill_any_timeout( thinkTime, "dem_plant_priority" );

		if ( self isusingremote() || self.bot_lock_goal || !isdefined( level.bombzones ) || !level.bombzones.size )
		{
			continue;
		}

		self bot_dem_attackers_loop();
	}
}

/*
	Defenders always prioritize a planted bomb. Otherwise they hold intact sites,
	occasionally push the attacker spawn, and roam for the remaining decisions.
*/
bot_dem_defenders_loop()
{
	state = self bot_dem_get_site_state();
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( state.planted.size )
	{
		defuse = self bot_array_nearest_curorigin( state.planted );
		if ( state.planted.size > 1 )
		{
			// Cover simultaneous timers. A free agent should help the other
			// site when its closer teammate is already disarming this one.
			other = state.planted[ 0 ];
			if ( other == defuse )
				other = state.planted[ 1 ];
			if ( !other isInUse() && ( defuse isInUse() ||
				( self bot_response_rank( defuse.trigger.origin ) >= 2 && self bot_response_rank( other.trigger.origin ) < 2 ) ) )
				defuse = other;
		}
		self bot_answer_plant( "dd", defuse );

		return;
	}

	if ( !state.available.size )
	{
		self bot_dem_roam( 320, 4, 10 );
		return;
	}

	foreach ( zone in state.available )
	{
		if ( self bot_suspects_use( zone ) )
		{
			self bot_defend_mode_objective( "dem", "planter", zone, self bot_dem_site_origin( zone ), false );
			return;
		}
	}

	roll = randomint( 100 );

	if ( roll < 60 || timeLeft <= 60 )
	{
		site = self bot_get_tactic_bomb_site( state.available, self bot_get_team_rank(), true );
		if ( !isdefined( site ) )
			site = self bot_array_nearest_curorigin( state.available );
		origin = self bot_dem_site_origin( site );

		if ( distancesquared( origin, self.origin ) <= 1024 * 1024 && timeLeft > 60 )
		{
			return;
		}

		cover = self bot_get_tactical_position( origin, 126, 520, site );
		self bot_dem_move_and_camp( cover, 105, 3, 7 );
		return;
	}

	if ( roll < 80 )
	{
		self bot_dem_spawn_camp( "mp_dd_spawn_attacker_start", 6, 14 );
		return;
	}

	self bot_dem_roam( 320, 4, 10 );
}

bot_dem_defenders()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );

	if ( level.gametype != "dd" || self.team == game[ "attackers" ] )
	{
		return;
	}

	for ( ;; )
	{
		if ( self bot_dem_any_site_planted() )
			wait randomfloatrange( 0.45, 0.9 );
		else
			wait randomfloatrange( 1.45, 2.45 );

		if ( self isusingremote() || self.bot_lock_goal || !isdefined( level.bombzones ) || !level.bombzones.size )
		{
			continue;
		}

		self bot_dem_defenders_loop();
	}
}

/*
	Bots think to revive
*/
bot_think_revive_loop()
{
	needsRevives = [];
	
	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];
		
		if ( player.team != self.team )
		{
			continue;
		}
		
		if ( distancesquared( self.origin, player.origin ) >= 2048 * 2048 )
		{
			continue;
		}
		
		if ( player inLastStand() )
		{
			needsRevives[ needsRevives.size ] = player;
		}
	}
	
	if ( !needsRevives.size )
	{
		return;
	}
	
	revive = random( needsRevives );
	
	self BotNotifyBotEvent( "revive", "go", revive );
	self.bot_lock_goal = true;
	
	self SetScriptGoal( revive.origin, 64 );
	self thread stop_go_target_on_death( revive );
	
	ret = self bot_wait_for_script_goal();
	
	self.bot_lock_goal = false;
	
	if ( ret != "goal" || !isdefined( revive ) || distancesquared( self.origin, revive.origin ) >= 100 * 100 || !revive inLastStand() || revive isBeingRevived() || !isalive( revive ) )
	{
		return;
	}
	
	self BotNotifyBotEvent( "revive", "start", revive );
	
	self BotFreezeControls( true );
	self bot_wait_stop_move();
	
	waitTime = 3.25;
	self thread BotPressUse( waitTime );
	wait waitTime;
	
	self BotFreezeControls( false );
	
	self BotNotifyBotEvent( "revive", "stop", revive );
}

/*
	Bots think to revive
*/
bot_think_revive()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( !level.diehardmode || !level.teambased )
	{
		return;
	}
	
	for ( ;; )
	{
		wait( randomintrange( 1, 3 ) );
		
		if ( self HasScriptGoal() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		if ( self isusingremote() || self BotIsFrozen() )
		{
			continue;
		}
		
		if ( self inLastStand() )
		{
			continue;
		}
		
		self bot_think_revive_loop();
	}
}

/*
	Returns the real number of players touching the permanent GTNW objective.
	GTNW uses associative touch lists, not the generic curprogress field used by
	other capture modes.
*/
bot_gtnw_touch_count( team )
{
	if ( !isdefined( level.nukesite ) || !isdefined( level.nukesite.touchlist ) || !isdefined( level.nukesite.touchlist[ team ] ) )
	{
		return 0;
	}

	return level.nukesite.touchlist[ team ].size;
}

bot_gtnw_bot_touch_count( team, trigger )
{
	count = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !isalive( player ) || !player is_bot() || player.team != team || !player istouching( trigger ) )
		{
			continue;
		}

		count++;
	}

	return count;
}

// The scoreboard and the same control indicator that players see are
// sufficient. Do not query the opposing team's trigger list for headcounts.
bot_gtnw_pressure( team, friends )
{
	if ( getdvar( "ui_danger_team" ) == "contested" )
		return friends;
	if ( isdefined( level.nukesite.ownerteam ) && level.nukesite.ownerteam == getotherteam( team ) )
		return friends + 1;
	return 0;
}

bot_gtnw_goal_score()
{
	// The engine starts the launch at 100. A shorter server score limit
	// can end the match first.
	limit = getdvarint( "scr_gtnw_scorelimit" );
	if ( limit <= 0 || limit > 100 )
		return 100;
	return limit;
}

bot_gtnw_overtime()
{
	return ( isdefined( level.inOvertime ) && level.inOvertime ) ||
		( isdefined( level.timeLimitOverride ) && level.timeLimitOverride );
}

bot_gtnw_entry_cost( trigger, touching )
{
	cost = distance( self.origin, trigger.origin );
	cost += abs( self.origin[ 2 ] - trigger.origin[ 2 ] ) * 1.5;
	cost -= self BotGetPersonalityValue( "objective" ) * 3.8;
	cost -= self BotGetPersonalityValue( "teamwork" ) * 1.2;
	if ( !touching )
	{
		cost -= self BotGetPersonalityValue( "mobility" ) * 2;
		if ( self.bot.isreloading )
			cost += 215;
		if ( self.bot.mode_role_name == "cap" && self.bot.mode_role_until > gettime() )
			cost -= 135;
	}
	if ( self.health < 42 )
		cost += 145;
	if ( isdefined( self.bot.nav_failed_pos ) && self.bot.nav_failed_until > gettime() &&
		distancesquared( self.bot.nav_failed_pos, trigger.origin ) < 245 * 245 )
		cost += 425;
	return cost;
}

bot_gtnw_role_rank( trigger, touching )
{
	score = self bot_gtnw_entry_cost( trigger, touching );
	rank = 0;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || other == self || !isdefined( other.team ) || other.team != self.team || !other is_bot() ||
			!isdefined( other.bot ) || !isreallyalive( other ) || other isusingremote() ||
			other inLastStand() || ( other istouching( trigger ) ) != touching )
			continue;
		theirs = other bot_gtnw_entry_cost( trigger, touching );
		if ( theirs < score || ( theirs == score && other getentitynumber() < self getentitynumber() ) )
			rank++;
	}
	return rank;
}

bot_gtnw_score( team )
{
	if ( !isdefined( game[ "teamScores" ] ) || !isdefined( game[ "teamScores" ][ team ] ) )
	{
		return 0;
	}

	return game[ "teamScores" ][ team ];
}

/*
	One player scores at the same speed as several players, but a lone occupant is
	too easy to remove and earns almost all of the team's objective credit. Scale a
	reliable core with team size, then add bodies for contests and comebacks.
*/
bot_gtnw_required_occupants( ourTouch, theirTouch, teamPlayers, ourScore, theirScore )
{
	required = 1;

	if ( teamPlayers >= 4 )
	{
		required = 2;
	}

	if ( teamPlayers >= 7 )
	{
		required = 3;
	}

	if ( ourScore + 0.12 * bot_gtnw_goal_score() < theirScore )
	{
		required++;
	}

	if ( theirTouch >= required )
	{
		required = theirTouch + 1;
	}

	urgent = bot_gtnw_overtime() || theirScore >= 0.85 * bot_gtnw_goal_score();
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( timeLeft > 0 && timeLeft <= 60 && ourScore < theirScore )
	{
		urgent = true;
	}

	if ( urgent && theirTouch > 0 )
	{
		required++;
	}

	if ( !urgent && teamPlayers >= 5 && required >= teamPlayers )
		required = teamPlayers - 1;
	else if ( required > teamPlayers )
		required = teamPlayers;

	if ( required < 1 )
	{
		required = 1;
	}

	return required;
}

/*
	Builds the complete snapshot used by all GTNW decisions. Keeping the derived
	counts together prevents capture, anti-air and role selection from drifting
	into subtly different interpretations of the same permanent objective.
*/
bot_gtnw_state( trigger )
{
	state = spawnstruct();
	state.myTeam = self.team;
	state.theirTeam = getotherteam( state.myTeam );
	state.ourScore = self bot_gtnw_score( state.myTeam );
	state.theirScore = self bot_gtnw_score( state.theirTeam );
	state.ourTouch = self bot_gtnw_touch_count( state.myTeam );
	state.theirTouch = bot_gtnw_pressure( state.myTeam, state.ourTouch );
	state.botTouch = self bot_gtnw_bot_touch_count( state.myTeam, trigger );
	state.humanTouch = state.ourTouch - state.botTouch;

	if ( state.humanTouch < 0 )
	{
		state.humanTouch = 0;
	}

	state.required = self bot_gtnw_required_occupants( state.ourTouch, state.theirTouch, self bot_get_alive_team_count(), state.ourScore, state.theirScore );
	state.neededBots = state.required - state.humanTouch;

	if ( state.neededBots < 0 )
	{
		state.neededBots = 0;
	}

	return state;
}

bot_gtnw_majority_state( state )
{
	if ( !state.ourTouch && !state.theirTouch )
	{
		return "neutral";
	}

	if ( state.ourTouch > state.theirTouch )
	{
		return "ours";
	}

	if ( state.ourTouch < state.theirTouch )
	{
		return "theirs";
	}

	return "contested";
}

bot_gtnw_match_phase( state )
{
	if ( bot_gtnw_overtime() )
	{
		return "overtime";
	}

	finish = 0.85 * bot_gtnw_goal_score();
	if ( state.ourScore >= finish || state.theirScore >= finish )
	{
		return "finish";
	}

	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( timeLeft > 0 && timeLeft <= 60 && state.ourScore < state.theirScore )
	{
		return "comeback";
	}

	return "normal";
}

/*
	Returns true only for the bots currently needed to establish or preserve the
	GTNW majority. Those bots may ignore aircraft; surplus site and lane defenders
	remain free to seek cover or take the anti-air role.
*/
bot_gtnw_is_required_occupant()
{
	if ( !isdefined( level.nukesite ) || !isdefined( level.nukesite.trigger ) )
	{
		return false;
	}

	trigger = level.nukesite.trigger;
	state = self bot_gtnw_state( trigger );

	if ( self istouching( trigger ) )
	{
		return self bot_gtnw_role_rank( trigger, true ) < state.neededBots;
	}

	missingBots = state.neededBots - state.botTouch;
	return missingBots > 0 && self bot_gtnw_role_rank( trigger, false ) < missingBots;
}

// Choose a supported point inside the ring on the runner's side. The
// native trigger, not distance to the marker, still confirms entry.
bot_gtnw_entry( trigger )
{
	center = trigger.origin;
	radius = 34;
	if ( isdefined( trigger.radius ) )
		radius = clamp( trigger.radius * 0.53, 12, 72 );
	delta = self.origin - center;
	if ( abs( delta[ 0 ] ) + abs( delta[ 1 ] ) < 2 )
		return center;
	dir = vectornormalize( ( delta[ 0 ], delta[ 1 ], 0 ) );
	anchor = center + dir * radius;
	floor = playerphysicstrace( anchor + ( 0, 0, 34 ), anchor - ( 0, 0, 65 ), false, self );
	if ( abs( floor[ 2 ] - center[ 2 ] ) < 30 &&
		bullettracepassed( floor + ( 0, 0, 42 ), center + ( 0, 0, 42 ), false, self ) )
		return floor + ( 0, 0, 2 );
	return center;
}

bot_gtnw_approach( trigger, job )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "new_goal" );
	self endon( "goal" );
	self endon( "bad_path" );
	start = gettime();
	nextCheck = start + 2100;
	while ( isdefined( trigger ) )
	{
		wait 0.15;
		if ( !isdefined( trigger ) )
			break;
		if ( self istouching( trigger ) )
		{
			self notify( "goal" );
			return;
		}

		now = gettime();
		gap = distancesquared( self.origin, trigger.origin );
		if ( gap > 420 * 420 && now >= nextCheck )
		{
			nextCheck = now + 1300;
			if ( !self bot_gtnw_is_required_occupant() )
			{
				self.bot.mode_role_until = 0;
				self notify( "bw_order_changed" );
				return;
			}
		}

		// In the last few strides, continue moving while returning fire.
		// Avoid getting drawn out of the ring by an unconfirmed sighting.
		if ( !job.committed && now >= job.until && gap < 294 * 294 && !self.bot.isreloading && self.health > 24 &&
			!self HasPriorityObjective() && abs( self.origin[ 2 ] - trigger.origin[ 2 ] ) < 84 )
		{
			job.committed = true;
			job.until = now + 2200;
			self SetPriorityObjective();
		}
		else if ( job.committed && now > job.until )
		{
			job.committed = false;
			self ClearPriorityObjective();
			job.until = now + 1700;
		}
		if ( now - start > 9500 && gap < 355 * 355 && !job.committed )
			break;
	}
	self notify( "bad_path" );
}

// Face a real incoming lane while the point is quiet. Nearby sentries
// distribute their headings, then relinquish the view when a threat appears.
bot_gtnw_watch_lane( trigger )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( self HasScriptAimPos() || self hasThreat() || isdefined( self.bot.blinded ) )
		return;
	angle = self.bot.route_seed * 17 + self getentitynumber() * 137 + int( gettime() / 3600 ) * 63;
	eye = self geteye();
	best = 0;
	look = undefined;
	for ( i = 0; i < 6; i++ )
	{
		dir = anglestoforward( ( 0, angle + i * 59, 0 ) );
		trace = bullettrace( eye, eye + dir * 960, false, self );
		range = trace[ "fraction" ] * 960;
		if ( range < 145 )
			continue;
		score = range + randomint( 325 );
		if ( score <= best )
			continue;
		best = score;
		look = eye + dir * range;
	}
	if ( !isdefined( look ) )
		return;

	self SetScriptAimPos( look );
	stop = gettime() + randomintrange( 720, 1550 );
	while ( gettime() < stop && !self hasThreat() && !isdefined( self.bot.blinded ) &&
		isdefined( trigger ) && self istouching( trigger ) )
	{
		if ( !self HasScriptAimPos() || self GetScriptAimPos() != look )
			return;
		wait 0.1;
	}
	if ( self HasScriptAimPos() && self GetScriptAimPos() == look )
		self ClearScriptAimPos();
}

bot_gtnw_capture( trigger )
{
	self BotNotifyBotEvent( "gtnw", "go", "cap" );
	self.bot_lock_goal = true;

	if ( !self istouching( trigger ) )
	{
		job = spawnstruct();
		job.committed = false;
		job.until = 0;
		self SetScriptGoal( self bot_gtnw_entry( trigger ), 18 );
		self thread bot_gtnw_approach( trigger, job );
		ret = self bot_wait_for_script_goal();
		if ( job.committed )
			self ClearPriorityObjective();

		if ( ret != "goal" || !self istouching( trigger ) )
		{
			self.bot_lock_goal = false;
			return;
		}
	}

	self BotNotifyBotEvent( "gtnw", "start", "cap" );
	self SetPriorityObjective();
	self SetScriptGoal( self.origin, 48 );
	hardUntil = gettime() + 6000;
	nextAction = 0;

	while ( isdefined( level.nukesite ) && self istouching( trigger ) )
	{
		state = self bot_gtnw_state( trigger );

		if ( state.ourScore >= 100 || ( isdefined( level.nukeIncoming ) && level.nukeIncoming ) || ( isdefined( level.nukeDetonated ) && level.nukeDetonated ) )
		{
			break;
		}

		if ( gettime() >= hardUntil && self bot_gtnw_role_rank( trigger, true ) >= state.neededBots )
		{
			self.bot.mode_role_until = 0;
			break;
		}

		if ( gettime() >= nextAction && !self hasThreat() )
		{
			if ( randomint( 100 ) < 65 )
				self thread bot_gtnw_watch_lane( trigger );
			else
				self thread bot_do_random_action_for_objective( trigger );
			nextAction = gettime() + randomintrange( 1900, 3100 );
		}

		wait 0.25;
	}

	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "gtnw", "stop", "cap" );
}

/*
	Bots play GTNW as permanent area control: a team-size-scaled core stays on the
	site, most surplus players hold a close ring, and only a few cover outer routes
	around the one objective that remains fixed for the whole match.
*/
bot_gtnw_loop()
{
	trigger = level.nukesite.trigger;
	origin = trigger.origin;
	data = self bot_gtnw_state( trigger );

	if ( data.ourScore >= 100 || data.theirScore >= 100 || ( isdefined( level.nukeIncoming ) && level.nukeIncoming ) )
	{
		return;
	}

	state = self bot_gtnw_majority_state( data ) + "_" + self bot_gtnw_match_phase( data ) + "_" + data.required;
	proposedRole = "outer";

	if ( self istouching( trigger ) )
	{
		if ( self bot_gtnw_role_rank( trigger, true ) < data.neededBots )
		{
			proposedRole = "cap";
		}
		else
		{
			proposedRole = "inner";
		}
	}
	else
	{
		missingBots = data.neededBots - data.botTouch;

		if ( missingBots > 0 && self bot_gtnw_role_rank( trigger, false ) < missingBots )
		{
			proposedRole = "cap";
		}
		else if ( data.theirTouch > 0 || ( self.bot.route_seed + self bot_get_team_rank() ) % 4 != 0 )
		{
			proposedRole = "inner";
		}
	}

	if ( proposedRole == "cap" && self.bot.mode_role_name != "cap" )
		self.bot.mode_role_until = 0;
	role = self bot_select_mode_role( "gtnw", state, proposedRole, 4000 );

	if ( role == "cap" )
	{
		self bot_gtnw_capture( trigger );
	}
	else if ( role == "inner" )
	{
		self BotNotifyBotEvent( "gtnw", "go", "inner" );
		self bot_move_to_tactical_position( origin, 96, 320 );
	}
	else
	{
		self BotNotifyBotEvent( "gtnw", "go", "outer" );
		self bot_move_to_tactical_position( origin, 320, 640 );
	}
}

/*
	Bots play the Global thermonuclear warfare
*/
bot_gtnw()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "gtnw" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait ( self bot_order_delay( 0.65, 1.05 ) );

		if ( self isusingremote() || self.bot_lock_goal || self inLastStand() || self BotIsFrozen() )
		{
			continue;
		}

		if ( !isdefined( level.nukesite ) || !isdefined( level.nukesite.trigger ) )
		{
			continue;
		}
		
		self bot_gtnw_loop();
	}
}

/*
	Bots play oneflag
*/
bot_oneflag_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();

	if ( myTeam == game[ "attackers" ] )
	{
		myzone = level.capzones[ myTeam ];
		theirflag = level.teamflags[ otherTeam ];

		if ( self isFlagCarrier() )
		{
			self bot_flag_run( "oneflag", myzone.curorigin, undefined, undefined );
			return;
		}

		carrier = theirflag.carrier;

		if ( isdefined( carrier ) )
		{
			state = "attack_carried_" + carrier getentitynumber();
			role = self bot_select_carrier_escort_role( "oneflag", state, carrier, "capture_guard" );

			if ( role == "close_escort" )
			{
				self bot_cover_carrier( theirflag, carrier );
			}
			else if ( role == "advance_screen" )
			{
				self bot_move_to_route_screen( carrier, myzone.curorigin, 256, 96, 384 );
			}
			else
			{
				self bot_move_to_tactical_position( myzone.curorigin, 128, 512 );
			}

			return;
		}

		attackLimit = self bot_flag_attack_limit();

		rank = self bot_flag_runner_rank( theirflag, undefined );
		state = "attack_flag_" + theirflag getCarrierEntNum();
		role = self bot_select_flag_attack_role( "oneflag", state, rank, attackLimit, "flag_screen", "route_screen" );

		if ( role == "runner" )
		{
			self bot_take_mode_flag( "oneflag", "their_flag", theirflag, false );
		}
		else if ( role == "flag_screen" )
		{
			self bot_move_to_tactical_position( theirflag.curorigin, 128, 512 );
		}
		else
		{
			midpoint = ( theirflag.curorigin + myzone.curorigin ) * 0.5;
			self bot_move_to_tactical_position( midpoint, 192, 640 );
		}
	}
	else
	{
		myflag = level.teamflags[ myTeam ];
		theirzone = level.capzones[ otherTeam ];

		if ( !myflag maps\mp\gametypes\_gameobjects::ishome() )
		{
			carrier = myflag.carrier;

			if ( !isdefined( carrier ) )
			{
				returnLimit = self bot_flag_return_limit();
				rank = self bot_flag_runner_rank( myflag, undefined );

				if ( rank < returnLimit )
				{
					role = self bot_select_mode_role( "oneflag", "defend_dropped", "returner", 5000 );
				}
				else
				{
					role = self bot_select_mode_role( "oneflag", "defend_dropped", "return_screen", 5000 );
				}

				if ( role == "returner" )
				{
					self bot_take_mode_flag( "oneflag", "my_flag", myflag, false );
				}
				else
				{
					self bot_move_to_tactical_position( myflag.curorigin, 128, 512 );
				}

				return;
			}

			hunterLimit = self bot_carrier_hunter_limit();

			state = "defend_carried_" + carrier getentitynumber();

			if ( rank < hunterLimit )
			{
				role = self bot_select_mode_role( "oneflag", state, "interceptor", 5000 );
			}
			else
			{
				role = self bot_select_mode_role( "oneflag", state, "capture_blocker", 5000 );
			}

			if ( role == "interceptor" )
			{
				// Cold-Blooded must not make an objective carrier invisible to mode logic.
				self bot_follow_mode_carrier( myflag, carrier, 72 );
			}
			else
			{
				self bot_move_to_tactical_position( theirzone.curorigin, 128, 512 );
			}
		}
		else
		{
			innerLimit = 1;

			if ( self bot_get_alive_team_bot_count() >= 5 )
			{
				innerLimit = 2;
			}

			if ( rank < innerLimit )
			{
				role = self bot_select_mode_role( "oneflag", "defend_home", "inner_guard", 6500 );
			}
			else
			{
				role = self bot_select_mode_role( "oneflag", "defend_home", "outer_guard", 6500 );
			}

			if ( role == "inner_guard" )
			{
				self bot_move_to_tactical_position( myflag.curorigin, 96, 384 );
			}
			else
			{
				self bot_move_to_tactical_position( myflag.curorigin, 320, 768 );
			}
		}
	}
}

/*
	Bots play oneflag
*/
bot_oneflag()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "oneflag" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait ( self bot_order_delay( 1.0, 1.6 ) );

		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( !isdefined( level.capzones ) || !isdefined( level.teamflags ) )
		{
			continue;
		}
		
		self bot_oneflag_loop();
	}
}

/*
	Returns the bot that currently owns this team's single Arena capture slot.
	Invalid leases are discarded here so a living teammate can take over quickly.
*/
bot_arena_get_capturer( flag, team )
{
	if ( !isdefined( flag.bot_arena_capturer ) || !isdefined( flag.bot_arena_capturer[ team ] ) )
	{
		return undefined;
	}

	capturer = flag.bot_arena_capturer[ team ];

	if ( !isdefined( capturer ) || !isalive( capturer ) || !capturer is_bot() || capturer.team != team || capturer isusingremote() )
	{
		flag.bot_arena_capturer[ team ] = undefined;
		return undefined;
	}

	return capturer;
}

/*
	Prefer a bot that has already reached the flag, otherwise give the slot to the
	best available objective player. Locked/remote bots are ignored so they cannot
	block the whole team from capturing.
*/
bot_arena_capture_candidate_rank( flag )
{
	preferTouching = false;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || !isalive( player ) || !player is_bot() || player.team != self.team || player isusingremote() || ( isdefined( player.bot_lock_goal ) && player.bot_lock_goal ) )
		{
			continue;
		}

		if ( player istouching( flag.trigger ) )
		{
			preferTouching = true;
			break;
		}
	}

	if ( preferTouching && !self istouching( flag.trigger ) )
	{
		return 999;
	}

	rank = 0;
	myNum = self getentitynumber();
	myScore = self.pers[ "bots" ][ "skill" ][ "base" ] * 20 + self BotGetPersonalityValue( "objective" ) * 0.70 + self BotGetPersonalityValue( "teamwork" ) * 0.20;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team || player isusingremote() || ( isdefined( player.bot_lock_goal ) && player.bot_lock_goal ) )
		{
			continue;
		}

		if ( preferTouching && !player istouching( flag.trigger ) )
		{
			continue;
		}

		playerScore = player.pers[ "bots" ][ "skill" ][ "base" ] * 20 + player BotGetPersonalityValue( "objective" ) * 0.70 + player BotGetPersonalityValue( "teamwork" ) * 0.20;

		if ( playerScore > myScore || ( playerScore == myScore && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank;
}

bot_arena_try_claim_capture( flag )
{
	capturer = self bot_arena_get_capturer( flag, self.team );

	if ( isdefined( capturer ) )
	{
		return capturer == self;
	}

	if ( self bot_arena_capture_candidate_rank( flag ) > 0 )
	{
		return false;
	}

	if ( !isdefined( flag.bot_arena_capturer ) )
	{
		flag.bot_arena_capturer = [];
	}

	flag.bot_arena_capturer[ self.team ] = self;
	self BotNotifyBotEvent( "arena", "claim", "capper", "team=" + self.team );
	return true;
}

bot_arena_release_capture( flag, reason )
{
	if ( !isdefined( flag ) || !isdefined( flag.bot_arena_capturer ) || !isdefined( flag.bot_arena_capturer[ self.team ] ) || flag.bot_arena_capturer[ self.team ] != self )
	{
		return;
	}

	flag.bot_arena_capturer[ self.team ] = undefined;
	self BotNotifyBotEvent( "arena", "release", "capper", "reason=" + reason );
}

/*
	Wake a support player as soon as the capture slot becomes vacant. Standard
	goal notifications end this watcher automatically when its path is complete.
*/
bot_arena_watch_capture_slot( flag, myTeam )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	level endon( "game_ended" );

	for ( ;; )
	{
		wait 0.25;

		if ( !isdefined( flag ) )
		{
			break;
		}

		if ( flag.ownerteam == myTeam )
		{
			continue;
		}

		if ( !isdefined( self bot_arena_get_capturer( flag, myTeam ) ) )
		{
			break;
		}
	}

	self notify( "bad_path" );
}

/*
	Arena support remains close enough to trade the capper, but spreads across
	different real waypoint lanes. A bot accidentally touching the trigger always
	vacates it even when its generic support-action cooldown is active.
*/
bot_arena_support( flag, tactic )
{
	supportMin = 160;
	supportMax = 544;

	if ( tactic == "coordinated_rush" )
	{
		supportMin = 128;
		supportMax = 416;
	}
	else if ( tactic == "deep_flank" || tactic == "split_push" )
	{
		supportMin = 224;
		supportMax = 640;
	}

	mustVacate = self istouching( flag.trigger );

	if ( !mustVacate && !self BotTryClaimAction( "objective", 12000, 2500, "arena_perimeter" ) )
	{
		return;
	}

	origin = self bot_get_tactical_position( flag.trigger.origin, supportMin, supportMax );

	if ( distancesquared( origin, flag.trigger.origin ) < 64 * 64 )
	{
		origin = self bot_get_tactical_position( flag.trigger.origin, 128, 768 );
	}

	if ( !mustVacate && distancesquared( self.origin, origin ) <= 144 * 144 )
	{
		return;
	}

	self BotNotifyBotEvent( "arena", "go", "support", "tactic=" + tactic );
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 80 );
	self thread bot_arena_watch_capture_slot( flag, self.team );
	result = self bot_wait_for_script_goal();
	self.bot_lock_goal = false;

	if ( result != "goal" )
	{
		self BotReleaseAction( "objective", "arena_role_changed" );
	}
}

/*
	Bots play Arena with one stable capper per team. Everyone else holds the nearby
	perimeter and immediately replaces a dead, disconnected or blocked capper.
*/
bot_arena_loop()
{
	flag = level.arenaflag;
	myTeam = self.team;
	tactic = self BotGetTeamTactic();
	capturer = self bot_arena_get_capturer( flag, myTeam );

	if ( flag.ownerteam == myTeam )
	{
		if ( capturer == self )
		{
			self bot_arena_release_capture( flag, "owned" );
		}

		self bot_arena_support( flag, tactic );
		return;
	}

	if ( !self bot_arena_try_claim_capture( flag ) )
	{
		self bot_arena_support( flag, tactic );
		return;
	}

	self BotNotifyBotEvent( "arena", "go", "cap", "tactic=" + tactic );
	self.bot_lock_goal = true;
	self SetScriptGoal( flag.trigger.origin, 48 );
	event = self bot_wait_for_script_goal();

	if ( event != "goal" || !isdefined( flag ) || !self istouching( flag.trigger ) )
	{
		self.bot_lock_goal = false;
		self bot_arena_release_capture( flag, "path_failed" );
		return;
	}

	self BotNotifyBotEvent( "arena", "start", "cap" );
	self SetPriorityObjective();
	self SetScriptGoal( self.origin, 48 );

	while ( isdefined( flag ) && self istouching( flag.trigger ) && flag.ownerteam != myTeam )
	{
		wait 0.5;

		// No progress means the flag is contested. Stay inside and clear the
		// opponent instead of interpreting the contest as a reason to leave.
		self thread bot_do_random_action_for_objective( flag.trigger );
	}

	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "arena", "stop", "cap" );
	self bot_arena_release_capture( flag, "capture_finished" );
}

/*
	Bots play arena
*/
bot_arena()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "arena" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait randomfloatrange( 0.7, 1.1 );

		if ( !isdefined( level.arenaflag ) )
		{
			continue;
		}

		if ( self isusingremote() )
		{
			continue;
		}

		// The late flag activation cancels a stale crate/cover/navigation path.
		// The owning behavior performs its own cleanup after receiving bad_path.
		if ( self.bot_lock_goal && !self HasPriorityObjective() )
		{
			self notify( "bad_path" );
			wait 0.05;
		}

		if ( self.bot_lock_goal )
		{
			continue;
		}

		self bot_arena_loop();
	}
}

/*
	Follows a moving VIP while leaving a small combat radius around the player.
*/
bot_follow_mode_player( player, radius )
{
	if ( !isdefined( player ) || !isalive( player ) || self HasScriptGoal() )
	{
		return;
	}

	if ( distancesquared( player.origin, self.origin ) <= radius * radius )
	{
		wait 0.75;
		return;
	}

	self SetScriptGoal( player.origin, radius );
	self thread bot_follow_player( player );

	self bot_wait_for_script_goal();
}

/*
	bot_vip_loop

	For those wondering why i call a function for these loops like this
	its because, the variables created in this function will be free'd once the function exits,
	if it was in the infinite loop, the function never exits, thus the variables are never free'd

	This isnt leaking variables, but freeing variables that will no longer be used, an optimization of sorts
*/
bot_vip_loop()
{
	vip = undefined;
	rank = self bot_get_team_rank();

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];
		
		if ( !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( isdefined( player.isvip ) && player.isvip )
		{
			vip = player;
		}
	}
	
	if ( self.team == game[ "defenders" ] )
	{
		if ( isdefined( self.isvip ) && self.isvip )
		{
			if ( isdefined( level.extractionzone ) )
			{
				if ( isdefined( level.extractiontime ) )
				{
					self bot_select_mode_role( "vip", "vip_extracting", "hold_extract", 8000 );
				}
				else
				{
					self bot_select_mode_role( "vip", "vip_extraction_open", "runner", 8000 );
				}

				self BotNotifyBotEvent( "vip", "start", "cap" );
				self.bot_lock_goal = true;
				self SetPriorityObjective();
				self SetScriptGoal( level.extractionzone.trigger.origin, 24 );
				evt = self bot_wait_for_script_goal();

				if ( evt == "goal" && isdefined( level.extractionzone ) && self istouching( level.extractionzone.trigger ) )
				{
					// Give the zone script one frame to begin its countdown, then hold
					// position for as long as this VIP is actively extracting.
					self SetScriptGoal( self.origin, 48 );
					wait 0.25;

					while ( isdefined( level.extractiontime ) && isdefined( level.extractionzone ) && self istouching( level.extractionzone.trigger ) )
					{
						wait 0.25;
					}

					self ClearScriptGoal();
				}

				self ClearPriorityObjective();
				self.bot_lock_goal = false;
				self BotNotifyBotEvent( "vip", "stop", "cap" );
			}

			return;
		}
		else if ( isdefined( vip ) )
		{
			state = "defend_vip_" + vip getentitynumber();

			if ( isdefined( level.extractiontime ) )
			{
				state = state + "_extracting";
			}

			role = self bot_select_carrier_escort_role( "vip", state, vip, "rear_guard" );

			if ( role == "close_escort" )
			{
				self bot_follow_mode_player( vip, 256 );
			}
			else if ( role == "advance_screen" && isdefined( level.extractionzone ) )
			{
				self bot_move_to_route_screen( vip, level.extractionzone.trigger.origin, 256, 96, 384 );
			}
			else if ( isdefined( level.extractionzone ) )
			{
				self bot_move_to_route_screen( vip, level.extractionzone.trigger.origin, -192, 96, 416 );
			}
			else
			{
				self bot_move_to_tactical_position( vip.origin, 192, 576 );
			}
		}
	}
	else
	{
		hunterLimit = self bot_carrier_hunter_limit();

		state = "attack_vip_missing";

		if ( isdefined( vip ) )
		{
			state = "attack_vip_" + vip getentitynumber();
		}

		if ( rank < hunterLimit && isdefined( vip ) )
		{
			role = self bot_select_mode_role( "vip", state, "interceptor", 5000 );
		}
		else if ( rank < hunterLimit + 2 && isdefined( level.extractionzone ) )
		{
			role = self bot_select_mode_role( "vip", state, "extraction_blocker", 5000 );
		}
		else
		{
			role = self bot_select_mode_role( "vip", state, "route_flank", 5000 );
		}

		if ( role == "interceptor" )
		{
			self bot_follow_mode_player( vip, 72 );
		}
		else if ( role == "extraction_blocker" )
		{
			self bot_move_to_tactical_position( level.extractionzone.trigger.origin, 128, 512 );
		}
		else if ( isdefined( vip ) && isdefined( level.extractionzone ) )
		{
			midpoint = ( vip.origin + level.extractionzone.trigger.origin ) * 0.5;
			self bot_move_to_tactical_position( midpoint, 192, 640 );
		}
		else if ( isdefined( vip ) )
		{
			self bot_follow_mode_player( vip, 192 );
		}
		else if ( isdefined( level.extractionzone ) )
		{
			self bot_move_to_tactical_position( level.extractionzone.trigger.origin, 192, 640 );
		}
		else
		{
			wait 1;
		}
	}
}

/*
	Bots play arena
*/
bot_vip()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	if ( level.gametype != "vip" )
	{
		return;
	}
	
	for ( ;; )
	{
		wait randomfloatrange( 1.0, 1.6 );
		
		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		self bot_vip_loop();
	}
}
