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

/*
	When the bot gets added into the game.
*/
added()
{
	self endon( "disconnect" );
	
	if ( !getdvarint( "developer_script" ) )
	{
		self setplayerdata( "experience", self bot_get_rank() );
		self setplayerdata( "prestige", self bot_get_prestige() );
		
		self setplayerdata( "cardTitle", random( getCardTitles() ) );
		self setplayerdata( "cardIcon", random( getCardIcons() ) );
	}
	
	self setClasses();
	self setKillstreaks();
	
	self set_diff();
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
			human_ranks[ human_ranks.size ] = Round( random_normal_distribution( 45, 20, 0, level.maxrank ) );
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
		rank = Round( random_normal_distribution( 45, 20, 0, level.maxrank ) );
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
chooseRandomPrimary()
{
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
chooseRandomSecondary( perk1 )
{
	if ( perk1 == "specialty_onemanarmy" )
	{
		return "onemanarmy";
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
	
	for ( i = 0; i < n; i++ )
	{
		equipment = chooseRandomPerk( "equipment" );
		perk3 = chooseRandomPerk( "perk3" );
		deathstreak = chooseRandomPerk( "perk4" );
		tactical = chooseRandomTactical();
		primary = chooseRandomPrimary();
		primaryAtts = chooseRandomAttachmentComboForGun( primary );
		perk1 = chooseRandomPerk( "perk1", primary, primaryAtts );
		
		if ( perk1 != "specialty_bling" )
		{
			primaryAtts[ 1 ] = "none";
		}
		
		perk2 = chooseRandomPerk( "perk2", primary, primaryAtts );
		primaryCamo = chooseRandomCamo();
		secondary = chooseRandomSecondary( perk1 );
		secondaryAtts = chooseRandomAttachmentComboForGun( secondary );
		
		if ( perk1 != "specialty_bling" || !isdefined( self.pers[ "bots" ][ "unlocks" ][ "upgraded_specialty_bling" ] ) )
		{
			secondaryAtts[ 1 ] = "none";
		}
		
		if ( !getdvarint( "developer_script" ) )
		{
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "weapon", primary );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "attachment", 0, primaryAtts[ 0 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "attachment", 1, primaryAtts[ 1 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 0, "camo", primaryCamo );
			
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "weapon", secondary );
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "attachment", 0, secondaryAtts[ 0 ] );
			self setplayerdata( "customClasses", i, "weaponSetups", 1, "attachment", 1, secondaryAtts[ 1 ] );
			
			self setplayerdata( "customClasses", i, "perks", 0, equipment );
			self setplayerdata( "customClasses", i, "perks", 1, perk1 );
			self setplayerdata( "customClasses", i, "perks", 2, perk2 );
			self setplayerdata( "customClasses", i, "perks", 3, perk3 );
			self setplayerdata( "customClasses", i, "perks", 4, deathstreak );
			self setplayerdata( "customClasses", i, "specialGrenade", tactical );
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
setKillstreaks()
{
	rankId = self maps\mp\gametypes\_rank::getrankforxp( self getplayerdata( "experience" ) ) + 1;
	
	allStreaks = getKillstreaks();
	
	killstreaks = [];
	killstreaks[ 0 ] = "";
	killstreaks[ 1 ] = "";
	killstreaks[ 2 ] = "";
	
	chooseableStreaks = 0;
	
	if ( rankId >= 10 )
	{
		chooseableStreaks++;
	}
	
	if ( rankId >= 15 )
	{
		chooseableStreaks++;
	}
	
	if ( rankId >= 22 )
	{
		chooseableStreaks++;
	}
	
	reasonable = getdvarint( "bots_loadout_reasonable" );
	op = getdvarint( "bots_loadout_allow_op" );
	
	i = 0;
	
	while ( i < chooseableStreaks )
	{
		slot = randomint( 3 );
		
		if ( killstreaks[ slot ] != "" )
		{
			continue;
		}
		
		streak = random( allStreaks );
		
		if ( isColidingKillstreak( killstreaks, streak ) )
		{
			continue;
		}
		
		if ( reasonable )
		{
			if ( streak == "stealth_airstrike" )
			{
				continue;
			}
			
			if ( streak == "airdrop_mega" )
			{
				continue;
			}
			
			if ( streak == "emp" )
			{
				continue;
			}
			
			if ( streak == "airdrop_sentry_minigun" )
			{
				continue;
			}
			
			if ( streak == "airdrop" )
			{
				continue;
			}
			
			if ( streak == "precision_airstrike" )
			{
				continue;
			}
			
			if ( streak == "helicopter" )
			{
				continue;
			}
		}
		
		if ( op )
		{
			if ( streak == "nuke" )
			{
				continue;
			}
		}
		
		killstreaks[ slot ] = streak;
		i++;
	}
	
	if ( killstreaks[ 0 ] == "" )
	{
		killstreaks[ 0 ] = "uav";
	}
	
	if ( killstreaks[ 1 ] == "" )
	{
		killstreaks[ 1 ] = "airdrop";
	}
	
	if ( killstreaks[ 2 ] == "" )
	{
		killstreaks[ 2 ] = "predator_missile";
	}
	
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
	
	if ( !isdefined( eInflictor ) || eInflictor.classname != "player" )
	{
		return;
	}
	
	if ( !isalive( eAttacker ) )
	{
		return;
	}
	
	self.killerlocation = eAttacker.origin;
	self.lastkiller = eAttacker;
	self.pers[ "bots" ][ "route_epoch" ]++;
	MarkWaypointDanger( self.team, self.origin, 30000, eAttacker.origin );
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
	
	if ( !issubstr( sWeapon, "_silencer_" ) )
	{
		self bot_cry_for_help( eAttacker );
	}

	if ( !isdefined( self.bot_danger_update_time ) || gettime() - self.bot_danger_update_time > 2000 )
	{
		self.bot_danger_update_time = gettime();
		MarkWaypointDanger( self.team, self.origin, 12000, eAttacker.origin );
	}

	self.bot.peek_force_switch = true;
	
	self setAttacker( eAttacker );
}

/*
	When the bot gets attacked, have the bot ask for help from teammates.
*/
bot_cry_for_help( attacker )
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
		
		helpChance = 45 + int( player BotGetDecisionFactor() * 35 );

		if ( randomint( 100 ) < helpChance )
		{
			player setAttacker( attacker );
			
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
	
	if ( randomint( 100 ) > 25 )
	{
		self notify( "use_copycat" );
	}
	
	wait 0.1;
	
	self notify( "abort_killcam" );
	
	self BotNotifyBotEvent( "killcam", "stop" );
}

/*
	Selects a class for the bot.
*/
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

/*
	Finds one of this bot's existing classes with a real anti-air secondary. Class
	contents are never rewritten.
*/
chooseAntiAirClass()
{
	classes = [];
	classes[ classes.size ] = "class0";
	classes[ classes.size ] = "class1";
	classes[ classes.size ] = "class2";
	classes[ classes.size ] = "class3";
	classes[ classes.size ] = "class4";
	classes[ classes.size ] = "custom1";
	classes[ classes.size ] = "custom2";
	classes[ classes.size ] = "custom3";
	classes[ classes.size ] = "custom4";
	classes[ classes.size ] = "custom5";
	choices = [];

	for ( i = 0; i < classes.size; i++ )
	{
		secondary = self bot_get_class_secondary( classes[ i ] );

		if ( issubstr( secondary, "stinger" ) || issubstr( secondary, "at4" ) || issubstr( secondary, "javelin" ) )
		{
			choices[ choices.size ] = classes[ i ];
		}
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
			self notify( "menuresponse", game[ "menu_team" ], getdvar( "bots_team" ) );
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
difficulty()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		if ( getdvarint( "bots_skill" ) != 9 )
		{
			switch ( self.pers[ "bots" ][ "skill" ][ "base" ] )
			{
				case 1:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.6;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 600;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.7;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.9;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 4;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_ankle_le,j_ankle_ri";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 0;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 30;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 0;
					break;
					
				case 2:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.55;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 800;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 1250;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 3;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_ankle_le,j_ankle_ri,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 15;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 15;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 10;
					break;
					
				case 3:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.6;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 2250;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 2.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 25;
					break;
					
				case 4:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.3;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 600;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 400;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.55;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 3350;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 30;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 25;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 55;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 35;
					break;
					
				case 5:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 300;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 40;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 35;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 60;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 50;
					break;
					
				case 6:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;
					
				case 7:
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 100;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 50;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 15000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;
					
					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 70;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 90;
					break;
			}
		}
		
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
			switch ( randomInt( 17 ) )
			{
				case 0:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.6;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 600;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.7;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.9;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 4;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_ankle_le,j_ankle_ri";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 0;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 30;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 0;
					break;

				case 1:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.55;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 800;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 1250;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 3;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_ankle_le,j_ankle_ri,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 15;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 15;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 10;
					break;

				case 2:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 3;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.6;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 2250;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 750;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.65;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 2.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 20;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 25;
					break;

				case 3:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 4;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.3;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 600;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 400;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.55;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 3350;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 30;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 25;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 55;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 35;
					break;

				case 4:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 4;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.3;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 600;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 400;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.55;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 3350;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 2;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.75;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_spineupper,j_ankle_le,j_ankle_ri,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 30;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 25;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 55;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 35;
					break;

				case 5:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 5;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 300;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 40;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 35;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 60;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 50;
					break;

				case 6:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 5;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 300;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 40;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 35;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 60;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 50;
					break;

				case 7:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 5;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 500;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 300;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 1500;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.35;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1.5;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 40;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 35;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 60;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 50;
					break;

				case 8:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 9:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 10:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 11:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 12:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 13:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 6;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 250;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 150;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 5000;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.45;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.2;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 2000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.25;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_spineupper,j_head,j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 45;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 75;
					break;

				case 14:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 7;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 100;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 50;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 15000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 70;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 90;
					break;

				case 15:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 7;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 50;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 25;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 15000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 70;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 90;
					break;

				case 16:
					self.pers[ "bots" ][ "skill" ][ "base" ] = 7;
					self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 50;
					self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 25;
					self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500;
					self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 4000;
					self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 7500;
					self.pers[ "bots" ][ "skill" ][ "fov" ] = 0.4;
					self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 15000;
					self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 10000;
					self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 3000;
					self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.1;
					self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 0;
					self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05;
					self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head";
					self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5;
					self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5;

					self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "nade" ] = 65;
					self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 70;
					self.pers[ "bots" ][ "behavior" ][ "camp" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "follow" ] = randomintrange( 0, 20 );
					self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 5;
					self.pers[ "bots" ][ "behavior" ][ "switch" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "class" ] = 2;
					self.pers[ "bots" ][ "behavior" ][ "jump" ] = 90;
					break;

			}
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
	
	if ( isdefined( self.bot_oma_class ) )
	{
		class = self.bot_oma_class;
	}
	
	if ( allowClassChoiceUtil() )
	{
		self botGiveLoadout( self.team, class, !isdefined( self.bot_oma_class ) );
	}
	
	self.bot_oma_class = undefined;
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
		
		if ( randomint( 100 ) <= self.pers[ "bots" ][ "behavior" ][ "class" ] )
		{
			self.bot_change_class = undefined;
		}
		
		self.bot_lock_goal = false;
		self.bot_oma_class = undefined;
		self.help_time = undefined;
		self.bot_was_follow_script_update = undefined;
		self.bot_stuck_on_carepackage = undefined;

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
		self thread bot_watch_stuck_on_crate();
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
	self endon( "bot_inc_bots" );
	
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

/*
	Watches while the obj is being carried, calls 'goal' when complete
*/
bot_escort_obj( obj, carrier )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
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
		if ( isdefined( self.bot.script_goal ) && distancesquared( self.bot.script_goal, carrier.origin ) > 384 * 384 )
		{
			self.bot.script_goal = carrier.origin;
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
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( !isdefined( obj ) )
		{
			break;
		}
		
		if ( isdefined( obj.carrier ) )
		{
			break;
		}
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
		
		if ( !site isInUse() )
		{
			break;
		}
	}
	
	self notify( "bad_path" );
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
		wait 1;
		
		if ( level.bombplanted )
		{
			break;
		}
		
		if ( self istouching( plant.trigger ) )
		{
			break;
		}
	}
	
	if ( level.bombplanted )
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
		wait 1;
		
		if ( !level.bombplanted )
		{
			break;
		}
		
		if ( self istouching( plant.trigger ) )
		{
			break;
		}
	}
	
	if ( !level.bombplanted )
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
	while ( !self isonground() || lengthsquared( self getvelocity() ) > 1 )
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
	mySkill = self.pers[ "bots" ][ "skill" ][ "base" ];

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

		playerSkill = player.pers[ "bots" ][ "skill" ][ "base" ];

		if ( playerSkill > mySkill || ( playerSkill == mySkill && player getentitynumber() < myNum ) )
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
	mySkill = self.pers[ "bots" ][ "skill" ][ "base" ];

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || player == excluded || !isalive( player ) || !player is_bot() || player.team != self.team )
		{
			continue;
		}

		playerSkill = player.pers[ "bots" ][ "skill" ][ "base" ];

		if ( playerSkill > mySkill || ( playerSkill == mySkill && player getentitynumber() < myNum ) )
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
	Bomb carriers should create pressure without turning every round into an
	immediate blind plant. Better decision makers and coordinated teams are less
	likely to waste the opening and more willing to finish a plant under fire.
*/
bot_bomb_plant_delay_chance()
{
	chance = 45 - int( self BotGetDecisionFactor() * 20 );
	chance -= int( self bot_get_objective_urgency() * 15 );

	if ( self bot_is_competitive() )
	{
		chance -= 10;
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

	if ( self bot_is_competitive() )
	{
		chance -= 20;
	}

	chance -= int( self bot_get_objective_urgency() * 15 );

	return randomint( 100 ) < chance;
}

/*
	Finds a real waypoint around an objective for an escort/defender role.
	This deliberately consumes the waypoint graph without changing waypoint data.
*/
bot_get_tactical_position( center, minDist, maxDist )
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

		if ( bullettracepassed( wp.origin + ( 0, 0, 42 ), center + ( 0, 0, 42 ), false, undefined ) )
		{
			score -= 140;
		}
		else
		{
			score += 60;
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
bot_move_to_tactical_position( center, minDist, maxDist )
{
	origin = self bot_get_tactical_position( center, minDist, maxDist );

	if ( !self BotTryClaimAction( "support", 12000, 2500, "tactical_position" ) )
	{
		return;
	}

	if ( distancesquared( self.origin, origin ) <= 160 * 160 )
	{
		return;
	}

	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 96 );

	result = self waittill_any_return( "goal", "bad_path", "new_goal" );

	if ( result != "new_goal" )
	{
		self ClearScriptGoal();
	}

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
	answer = undefined;
	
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
	
	self SetScriptGoal( threat.origin, 64 );
	self thread stop_go_target_on_death( threat );
	
	if ( self waittill_any_return( "new_goal", "goal", "bad_path" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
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
		if ( isdefined( level.ac130 ) && isdefined( level.ac130.planemodel ) )
		{
			return level.ac130.planemodel;
		}

		return level.ac130player;
	}

	if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && self bot_is_enemy_air_owner( level.chopper.gunner ) )
	{
		return level.chopper;
	}

	if ( isdefined( level.harriers ) )
	{
		for ( i = 0; i < level.harriers.size; i++ )
		{
			plane = level.harriers[ i ];

			if ( !isdefined( plane ) )
			{
				continue;
			}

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

	if ( level.gametype == "sd" && isdefined( level.bombplanted ) && level.bombplanted && self.team == game[ "defenders" ] )
	{
		return true;
	}

	if ( level.gametype == "sab" && isdefined( level.bombplanted ) && level.bombplanted && isdefined( level.sabbomb ) && isdefined( level.sabbomb.ownerteam ) && level.sabbomb.ownerteam != self.team )
	{
		return true;
	}

	if ( level.gametype == "dd" && self.team == game[ "defenders" ] &&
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

	if ( level.gametype == "vip" && isdefined( self.isvip ) && self.isvip && isdefined( level.extractionzone ) )
	{
		return true;
	}

	return false;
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

	if ( !isdefined( streak ) || !entIsVehicle( streak ) || self.bot.air_escape_active || self.bot.vehicle_attack_active || self bot_has_critical_objective_need() || self isusingremote() || self BotIsFrozen() || self inLastStand() || gettime() < self.bot.air_attack_cooldown )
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

	if ( launcher == "stinger_mp" )
	{
		score += 900;
	}
	else if ( launcher == "at4_mp" )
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

		if ( !bullettracepassed( start, start + ( 0, 0, 2048 ), false, undefined ) )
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

		protection = self bot_get_air_cover_protection( campSpot, streak );
		score = distance( self.origin, campSpot.origin );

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
		self.bot.air_escape_retry_time = gettime() + 2000;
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

	for ( ;; )
	{
		if ( self bot_has_critical_objective_need() )
		{
			self bot_yield_air_escape_to_objective();
			return;
		}

		self.bot_lock_goal = true;
		self SetScriptGoal( campSpot.origin, 32 );
		result = self waittill_any_return( "goal", "bad_path", "new_goal" );

		if ( result != "new_goal" )
		{
			break;
		}

		if ( self bot_has_critical_objective_need() )
		{
			self bot_yield_air_escape_to_objective();
			return;
		}

		if ( !isdefined( self bot_get_enemy_air_streak() ) )
		{
			self bot_finish_air_streak_escape();
			return;
		}

	}

	if ( result != "goal" )
	{
		if ( result == "bad_path" )
		{
			self.bot.air_cover_failed_wp = coverIndex;
			self.bot.air_cover_failed_until = gettime() + 5000;
		}

		self bot_finish_air_streak_escape();
		return;
	}

	self BotNotifyBotEvent( "air_cover", "start", campSpot, streak );
	self BotSetStance( "crouch" );

	if ( isdefined( campSpot.angles ) )
	{
		self SetScriptAimPos( campSpot.origin + anglestoforward( campSpot.angles ) * 2048 );
	}

	while ( isdefined( self bot_get_enemy_air_streak() ) )
	{
		wait 0.25;

		if ( self bot_has_critical_objective_need() )
		{
			self BotNotifyBotEvent( "air_cover", "stop", campSpot, streak );
			self bot_yield_air_escape_to_objective();
			return;
		}
	}

	self BotNotifyBotEvent( "air_cover", "stop", campSpot, streak );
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
		wait 0.25;

		if ( self.bot.air_escape_active || self.bot.air_attack_active || self.bot.vehicle_attack_active || gettime() < self.bot.air_escape_retry_time || self isusingremote() || self BotIsFrozen() || self inLastStand() || self bot_has_critical_objective_need() || !getdvarint( "bots_play_move" ) )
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

		if ( self BotTryClaimAction( "survive", 30000, 3500, "enemy_air" ) )
		{
			self.bot.air_escape_active = true;
			self thread bot_escape_enemy_air_streak( streak );
		}
	}
}

/*
	Bot logic for bot determining to camp.
*/
bot_think_camp_loop()
{
	campSpot = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "camp" ), 1024 ) ) );
	
	if ( !isdefined( campSpot ) )
	{
		return;
	}

	if ( !self BotTryClaimAction( "utility", 20000, 2000, "camp" ) )
	{
		return;
	}
	
	time = randomintrange( 30, 90 );
	
	self BotNotifyBotEvent( "camp", "go", campSpot, time );
	
	self SetScriptGoal( campSpot.origin, 16 );
	
	ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
	
	if ( ret != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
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
		
		if ( self HasScriptGoal() || self.bot_lock_goal || self HasScriptAimPos() )
		{
			continue;
		}
		
		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "camp" ] )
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
	
	toFollow = random( follows );
	
	if ( !isdefined( toFollow ) )
	{
		return;
	}
	
	time = randomintrange( 10, 20 );

	if ( !self BotTryClaimAction( "utility", time * 1000, 1500, "follow_teammate" ) )
	{
		return;
	}

	self BotNotifyBotEvent( "follow", "start", toFollow, time );
	
	self thread killFollowAfterTime( time );
	self followPlayer( toFollow );
	
	self BotNotifyBotEvent( "follow", "stop", toFollow, time );
	self BotReleaseAction( "utility", "follow_finished" );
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
		
		if ( self HasScriptGoal() || self.bot_lock_goal || self HasScriptAimPos() )
		{
			continue;
		}
		
		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "follow" ] )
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
	
	for ( ;; )
	{
		wait 0.05;
		
		if ( !isdefined( who ) || !isreallyalive( who ) )
		{
			break;
		}
		
		self SetScriptAimPos( who.origin + ( 0, 0, 42 ) );
		myGoal = self GetScriptGoal();
		
		if ( isdefined( myGoal ) && distancesquared( myGoal, who.origin ) < 64 * 64 )
		{
			continue;
		}
		
		self.bot_was_follow_script_update = true;
		self SetScriptGoal( who.origin, 32 );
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
		
		if ( ( !anyWeapout && randomint( 100 ) < 90 ) || randomint( 100 ) < 10 )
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

/*
	Bots thinking of using a noobtube
*/
bot_use_tube_think_loop( data )
{
	if ( data.dofastcontinue )
	{
		data.dofastcontinue = false;
	}
	else
	{
		wait randomintrange( 3, 7 );
		
		chance = self.pers[ "bots" ][ "behavior" ][ "nade" ] / 2;
		
		if ( chance > 20 )
		{
			chance = 20;
		}
		
		if ( randomint( 100 ) > chance )
		{
			return;
		}
	}
	
	tube = self getValidTube();
	
	if ( !isdefined( tube ) )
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
	
	if ( self IsBotFragging() || self IsBotSmoking() )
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
	
	loc = undefined;
	
	if ( !self nearAnyOfWaypoints( 128, getWaypointsOfType( "tube" ) ) )
	{
		tubeWp = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "tube" ), 1024 ) ) );
		
		myEye = self geteye();
		
		if ( !isdefined( tubeWp ) || self HasScriptGoal() || self.bot_lock_goal )
		{
			traceForward = bullettrace( myEye, myEye + anglestoforward( self getplayerangles() ) * 900 * 5, false, self );
			
			loc = traceForward[ "position" ];
			dist = distancesquared( self.origin, loc );
			
			if ( dist < level.bots_mingrenadedistance || dist > level.bots_maxgrenadedistance * 5 )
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
			
			loc += ( 0, 0, dist / 16000 );
		}
		else
		{
			self BotNotifyBotEvent( "tube", "go", tubeWp, tube );
			
			self SetScriptGoal( tubeWp.origin, 16 );
			
			ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
			
			if ( ret != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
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
		
		if ( randomint( 100 ) > chance )
		{
			return;
		}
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
	
	if ( self hasThreat() || self HasBotJavelinLocation() || self HasScriptAimPos() )
	{
		return;
	}
	
	if ( self BotIsFrozen() )
	{
		return;
	}
	
	if ( self IsBotFragging() || self IsBotSmoking() )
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
	
	if ( self inLastStand() && !self _hasperk( "specialty_laststandoffhand" ) && !self inFinalStand() )
	{
		return;
	}
	
	loc = undefined;
	
	if ( !self nearAnyOfWaypoints( 128, getWaypointsOfType( "claymore" ) ) )
	{
		clayWp = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "claymore" ), 1024 ) ) );
		
		if ( !isdefined( clayWp ) || self HasScriptGoal() || self.bot_lock_goal )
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
			self BotNotifyBotEvent( "equ", "go", clayWp, nade );
			
			self SetScriptGoal( clayWp.origin, 16 );
			
			ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
			
			if ( ret != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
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
	if ( data.dofastcontinue )
	{
		data.dofastcontinue = false;
	}
	else
	{
		wait randomintrange( 4, 7 );
		
		chance = self.pers[ "bots" ][ "behavior" ][ "nade" ] / 2;
		
		if ( chance > 20 )
		{
			chance = 20;
		}
		
		if ( randomint( 100 ) > chance )
		{
			return;
		}
	}
	
	nade = self getValidGrenade();
	
	if ( !isdefined( nade ) )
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
	
	if ( self IsBotFragging() || self IsBotSmoking() )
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
	
	if ( self inLastStand() && !self _hasperk( "specialty_laststandoffhand" ) && !self inFinalStand() )
	{
		return;
	}
	
	loc = undefined;
	
	if ( !self nearAnyOfWaypoints( 128, getWaypointsOfType( "grenade" ) ) )
	{
		nadeWp = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "grenade" ), 1024 ) ) );
		
		myEye = self geteye();
		
		if ( !isdefined( nadeWp ) || self HasScriptGoal() || self.bot_lock_goal )
		{
			traceForward = bullettrace( myEye, myEye + anglestoforward( self getplayerangles() ) * 900, false, self );
			
			loc = traceForward[ "position" ];
			dist = distancesquared( self.origin, loc );
			
			if ( dist < level.bots_mingrenadedistance || dist > level.bots_maxgrenadedistance )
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
			
			loc += ( 0, 0, dist / 3000 );
		}
		else
		{
			self BotNotifyBotEvent( "nade", "go", nadeWp, nade );
			
			self SetScriptGoal( nadeWp.origin, 16 );
			
			ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
			
			if ( ret != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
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
	threat = self getThreat();
	dist = distancesquared( threat.origin, self.origin );
	curWeap = self getcurrentweapon();
	
	if ( randomint( 2 ) )
	{
		targetPos = threat.origin;
		velocity = threat getvelocity();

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
			
			if ( curWeap == weapon || weapon == "none" || weapon == "" || weapon == "javelin_mp" || weapon == "stinger_mp" || weapon == "onemanarmy_mp" )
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
			
			ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
			
			if ( ret != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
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
		
		path = self waittill_any_return( "bad_path", "goal", "new_goal" );
		
		if ( path != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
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

/*
	Bots will listen to foot steps and target nearby targets
*/
bot_listen_to_steps_loop()
{
	dist = level.bots_listendist;
	
	if ( self _hasperk( "specialty_selectivehearing" ) )
	{
		dist *= 1.4;
	}
	
	dist *= dist;
	
	heard = undefined;
	
	for ( i = level.players.size - 1 ; i >= 0; i-- )
	{
		player = level.players[ i ];
		
		if ( player == self )
		{
			continue;
		}
		
		if ( level.teambased && self.team == player.team )
		{
			continue;
		}
		
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		
		if ( !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( lengthsquared( player getvelocity() ) < 20000 )
		{
			continue;
		}
		
		if ( distancesquared( player.origin, self.origin ) > dist )
		{
			continue;
		}
		
		if ( player _hasperk( "specialty_quieter" ) )
		{
			continue;
		}
		
		heard = player;
		break;
	}
	
	hasHeartbeat = ( issubstr( self getcurrentweapon(), "_heartbeat_" ) && !self isemped() );
	heartbeatDist = 350 * 350;
	
	if ( !isdefined( heard ) && hasHeartbeat )
	{
		for ( i = level.players.size - 1 ; i >= 0; i-- )
		{
			player = level.players[ i ];
			
			if ( player == self )
			{
				continue;
			}
			
			if ( level.teambased && self.team == player.team )
			{
				continue;
			}
			
			if ( player.sessionstate != "playing" )
			{
				continue;
			}
			
			if ( !isreallyalive( player ) )
			{
				continue;
			}
			
			if ( player _hasperk( "specialty_heartbreaker" ) )
			{
				continue;
			}
			
			if ( distancesquared( player.origin, self.origin ) > heartbeatDist )
			{
				continue;
			}
			
			if ( getConeDot( player.origin, self.origin, self getplayerangles() ) < 0.6 )
			{
				continue;
			}
			
			heard = player;
			break;
		}
	}
	
	if ( !isdefined( heard ) )
	{
		return;
	}
	
	self BotNotifyBotEvent( "heard_target", "start", heard );
	
	if ( bullettracepassed( self geteye(), heard gettagorigin( "j_spineupper" ), false, heard ) )
	{
		self setAttacker( heard );
		return;
	}
	
	if ( self HasScriptGoal() || self.bot_lock_goal )
	{
		return;
	}
	
	self SetScriptGoal( heard.origin, 64 );
	
	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	self BotNotifyBotEvent( "heard_target", "stop", heard );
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
		wait 1;
		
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
	hasRadar = ( ( level.teambased && level.activeuavs[ self.team ] ) || ( !level.teambased && level.activeuavs[ self.guid ] ) );
	
	if ( level.hardcoremode && !hasRadar )
	{
		return;
	}
	
	dist = self.pers[ "bots" ][ "skill" ][ "help_dist" ];
	dist *= dist * 8;
	
	for ( i = level.players.size - 1; i >= 0; i-- )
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
		
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		
		if ( level.teambased && player.team == self.team )
		{
			continue;
		}
		
		if ( !isreallyalive( player ) )
		{
			continue;
		}
		
		distFromPlayer = distancesquared( self.origin, player.origin );
		
		if ( distFromPlayer > dist )
		{
			continue;
		}
		
		if ( ( !issubstr( player getcurrentweapon(), "_silencer_" ) && player.bots_firing ) || ( hasRadar && !player _hasperk( "specialty_coldblooded" ) ) )
		{
			self BotNotifyBotEvent( "uav_target", "start", player );
			
			distSq = self.pers[ "bots" ][ "skill" ][ "help_dist" ] * self.pers[ "bots" ][ "skill" ][ "help_dist" ];
			
			if ( distFromPlayer < distSq && bullettracepassed( self geteye(), player gettagorigin( "j_spineupper" ), false, player ) )
			{
				self setAttacker( player );
			}
			
			if ( !self HasScriptGoal() && !self.bot_lock_goal )
			{
				self SetScriptGoal( player.origin, 128 );
				self thread stop_go_target_on_death( player );
				
				if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				self BotNotifyBotEvent( "uav_target", "stop", player );
			}
			
			break;
		}
	}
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
		
		if ( self isemped() || self.bot_isscrambled )
		{
			continue;
		}
		
		if ( self _hasperk( "_specialty_blastshield" ) )
		{
			continue;
		}
		
		if ( ( level.teambased && level.activecounteruavs[ level.otherteam[ self.team ] ] ) || ( !level.teambased && self.isradarblocked ) )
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
	
	if ( isdefined( self.lastkiller ) && isreallyalive( self.lastkiller ) )
	{
		if ( bullettracepassed( self geteye(), self.lastkiller gettagorigin( "j_spineupper" ), false, self.lastkiller ) )
		{
			self setAttacker( self.lastkiller );
		}
	}
	
	if ( !isdefined( self.killerlocation ) )
	{
		return;
	}
	
	loc = self.killerlocation;
	
	for ( ;; )
	{
		wait( randomintrange( 1, 5 ) );
		
		if ( self HasScriptGoal() || self.bot_lock_goal )
		{
			return;
		}
		
		if ( randomint( 100 ) < 75 )
		{
			return;
		}
		
		self BotNotifyBotEvent( "revenge", "start", loc, self.lastkiller );
		
		self SetScriptGoal( loc, 64 );
		
		if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		self BotNotifyBotEvent( "revenge", "stop", loc, self.lastkiller );
	}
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

		pathResult = self waittill_any_return( "bad_path", "goal", "new_goal" );

		if ( pathResult != "new_goal" )
		{
			self ClearScriptGoal();
		}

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
	if ( isdefined( turret ) && isdefined( turret.bot_user ) && turret.bot_user == self )
	{
		turret.bot_user = undefined;
		turret.bot_user_until = 0;
	}

	self.bot.stationary_turret = undefined;
	self.bot.turret_hold_until = 0;
	self.bot.turret_leave_time = 0;
	self.bot.turret_last_threat_time = 0;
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

		maxDistance = 1800;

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
	if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 1 || self isusingremote() || self.bot_lock_goal || self HasPriorityObjective() )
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

	if ( !self BotTryClaimAction( self.bot.stationary_turret_action, 26000, 2500, "stationary_turret" ) )
	{
		return;
	}

	// Claim before changing the goal; other bots see this in the same frame.
	turret.bot_user = self;
	turret.bot_user_until = gettime() + 28000;
	self thread bot_stationary_turret_reservation_watch( turret );

	turretAngles = ( 0, 0, 0 );

	if ( isdefined( turret.angles ) )
	{
		turretAngles = turret.angles;
	}

	forward = anglestoforward( turretAngles );
	// Stand close behind the barrel pivot. The previous wide arrival radius could
	// leave a bot just outside the engine's short activate range.
	mountOrigin = turret.origin - forward * 32;
	self BotNotifyBotEvent( "stationary_turret", "go", turret );
	self SetScriptGoal( mountOrigin, 16 );
	pathResult = self waittill_any_return( "bad_path", "goal", "new_goal" );

	if ( pathResult != "new_goal" )
	{
		self ClearScriptGoal();
	}

	if ( pathResult != "goal" || !self bot_is_stationary_turret( turret ) || ( isdefined( turret.owner ) && turret.owner != self ) || distancesquared( self.origin, turret.origin ) > 144 * 144 )
	{
		self bot_release_stationary_turret( turret, "turret_path_failed" );
		return;
	}

	factor = self BotGetDecisionFactor();
	self.bot.stationary_turret = turret;
	self.bot.turret_hold_until = gettime() + 5000 + int( factor * 4000 );
	self.bot.turret_leave_time = gettime() + 14000 + int( factor * 9000 );
	self.bot.turret_last_threat_time = gettime();
	aimPoint = turret.origin + ( 0, 0, 24 );
	self SetScriptAimPos( aimPoint );
	self BotStopMoving( true );
	self bot_wait_stop_move();
	self botWaitForAimPosition( aimPoint, 1.5 );

	for ( attempt = 0; attempt < 2 && !isdefined( self.turret ); attempt++ )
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
	self BotDecisionLog( "stationary_turret", "mounted", "hold" );

	while ( isdefined( self.turret ) && self.turret == turret )
	{
		wait 0.25;

		if ( self HasPriorityObjective() || self.bot.air_escape_active || self.bot.air_attack_active )
		{
			self thread BotPressUse( 0.5 );
		}
	}

	self BotNotifyBotEvent( "stationary_turret", "stop", turret );
	self BotDecisionLog( "stationary_turret", "dismounted", "release" );
	self bot_release_stationary_turret( turret, "turret_complete" );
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

/*
	Checks if the bot is stuck on a carepackage
*/
bot_watch_stuck_on_crate_loop()
{
	crates = getentarray( "care_package", "targetname" );
	
	if ( crates.size == 0 )
	{
		return;
	}
	
	crate = undefined;
	
	for ( i = crates.size - 1; i >= 0; i-- )
	{
		tempCrate = crates[ i ];
		
		if ( !isdefined( tempCrate ) )
		{
			continue;
		}
		
		if ( !isdefined( tempCrate.doingphysics ) || tempCrate.doingphysics )
		{
			continue;
		}
		
		if ( isdefined( crate ) && distancesquared( crate.origin, self.origin ) < distancesquared( tempCrate.origin, self.origin ) )
		{
			continue;
		}
		
		crate = tempCrate;
	}
	
	if ( !isdefined( crate ) )
	{
		return;
	}
	
	radius = getdvarfloat( "player_useRadius" );
	
	if ( distancesquared( crate.origin, self.origin ) > radius * radius )
	{
		return;
	}
	
	self.bot_stuck_on_carepackage = crate;
	self notify( "crate_physics_done" );
}

/*
	Checks if the bot is stuck on a carepackage
*/
bot_watch_stuck_on_crate()
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	
	for ( ;; )
	{
		wait 3;
		
		if ( self hasThreat() )
		{
			continue;
		}
		
		self bot_watch_stuck_on_crate_loop();
	}
}

/*
	Only an own or allied package may use the unreachable-package fallback. Enemy
	packages still have to be stolen through normal movement and the full use time.
*/
bot_can_hack_capture_crate( crate )
{
	if ( !isdefined( crate ) || !isdefined( crate.doingphysics ) || crate.doingphysics )
	{
		return false;
	}

	if ( isdefined( crate.owner ) && crate.owner == self )
	{
		return true;
	}

	if ( !level.teambased )
	{
		return false;
	}

	if ( isdefined( crate.team ) )
	{
		return crate.team == self.team;
	}

	return isdefined( crate.owner ) && isdefined( crate.owner.team ) && crate.owner.team == self.team;
}

/*
	The stock airdrop script grants the reward from its "captured" notification.
	Using that same path keeps ammo, sentry and normal streak crates consistent.
*/
bot_hack_capture_unreachable_crate( crate )
{
	if ( !self bot_can_hack_capture_crate( crate ) )
	{
		return false;
	}

	if ( isdefined( crate.bot_hack_claimed ) && crate.bot_hack_claimed )
	{
		return false;
	}

	crate.bot_hack_claimed = true;
	self BotNotifyBotEvent( "crate_cap", "recover", crate );
	crate notify( "captured", self );
	return true;
}

/*
	Lower is better. Ownership dominates, then team ownership, reward value and
	distance. This makes emergency-airdrop crates useful without pulling several
	bots away from the match for the same box.
*/
bot_get_crate_score( crate )
{
	score = int( distance( self.origin, crate.origin ) );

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
		score += 15000;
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
bot_crate_think_loop( data )
{
	ret = "crate_physics_done";
	
	if ( data.first )
	{
		data.first = false;
	}
	else
	{
		ret = self waittill_any_timeout( randomintrange( 1, 3 ), "crate_physics_done" );
	}
	
	myTeam = self.pers[ "team" ];
	crate = self.bot_stuck_on_carepackage;
	self.bot_stuck_on_carepackage = undefined;
	
	if ( !isdefined( crate ) )
	{
		if ( self.bot_lock_goal || self HasPriorityObjective() || self BotActionBlocksPriority( 60 ) )
		{
			return;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			return;
		}
		
		if ( self isusingremote() || self BotIsFrozen() )
		{
			return;
		}
		
		if ( self inLastStand() )
		{
			return;
		}
		
		crates = getentarray( "care_package", "targetname" );
		
		if ( crates.size == 0 )
		{
			return;
		}

		crate = undefined;
		bestScore = 2147483647;

		for ( i = crates.size - 1; i >= 0; i-- )
		{
			tempCrate = crates[ i ];
			
			if ( !isdefined( tempCrate ) )
			{
				continue;
			}
			
			if ( !isdefined( tempCrate.doingphysics ) || tempCrate.doingphysics )
			{
				continue;
			}
			
			if ( isdefined( tempCrate.bot_looter ) && isalive( tempCrate.bot_looter ) && tempCrate.bot_looter != self )
			{
				continue;
			}

			if ( !isdefined( tempCrate.bots ) )
			{
				tempCrate.bots = 0;
			}

			if ( tempCrate.bots >= 1 )
			{
				continue;
			}

			tempScore = self bot_get_crate_score( tempCrate );

			if ( tempScore >= bestScore )
			{
				continue;
			}

			bestScore = tempScore;
			crate = tempCrate;
		}
		
		crates = undefined;
		
		if ( !isdefined( crate ) )
		{
			return;
		}
		
		self BotNotifyBotEvent( "crate_cap", "go", crate );

		if ( !self BotTryClaimAction( "objective", 22000, 1500, "carepackage" ) )
		{
			return;
		}

		crate.bot_looter = self;
		self.bot_lock_goal = true;
		
		radius = getdvarfloat( "player_useRadius" ) - 16;
		self SetScriptGoal( crate.origin, radius );
		self thread bot_inc_bots( crate );
		self thread bots_watch_touch_obj( crate );

		path = self waittill_any_timeout( 14, "bad_path", "goal", "new_goal" );

		if ( path != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		if ( path != "goal" || !isdefined( crate ) || distancesquared( self.origin, crate.origin ) > radius * radius )
		{
			self.bot_lock_goal = false;

			if ( isdefined( crate ) && path != "new_goal" &&
				( path == "bad_path" || path == "timeout" || distancesquared( self.origin, crate.origin ) > radius * radius ) )
			{
				self BotNotifyBotEvent( "crate_cap", "unreachable", crate );
				self bot_hack_capture_unreachable_crate( crate );
			}

			if ( isdefined( crate ) && isdefined( crate.bot_looter ) && crate.bot_looter == self )
			{
				crate.bot_looter = undefined;
			}

			self BotReleaseAction( "objective", "crate_path_failed" );
			return;
		}
	}
	else if ( !self BotTryClaimAction( "objective", 6000, 500, "carepackage_nearby" ) )
	{
		return;
	}
	else
	{
		self.bot_lock_goal = true;
	}
	
	self BotNotifyBotEvent( "crate_cap", "start", crate );
	
	self BotRandomStance();
	
	self BotFreezeControls( true );
	self bot_wait_stop_move();
	
	waitTime = 3.25;
	
	if ( !isdefined( crate.owner ) || crate.owner == self )
	{
		waitTime = 0.75;
	}
	
	self thread BotPressUse( waitTime );
	wait waitTime;
	
	self BotFreezeControls( false );
	self.bot_lock_goal = false;

	if ( isdefined( crate ) && isdefined( crate.bot_looter ) && crate.bot_looter == self )
	{
		crate.bot_looter = undefined;
	}

	self BotReleaseAction( "objective", "crate_capture_complete" );

	// check if actually captured it?
	self BotNotifyBotEvent( "crate_cap", "stop", crate );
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

		if ( weapon == currentWeapon || weapon == "none" || weapon == "" || weapon == "riotshield_mp" || !maps\mp\gametypes\_weapons::isprimaryweapon( weapon ) || getweaponclass( weapon ) == "weapon_projectile" )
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

		if ( skill < 4 )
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
		if ( curWeap != "none" && self getammocount( curWeap ) && curWeap != "stinger_mp" && curWeap != "javelin_mp" && curWeap != "onemanarmy_mp" )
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
		
		if ( curWeap == weapon || weapon == "none" || weapon == "" || weapon == "javelin_mp" || weapon == "stinger_mp" || weapon == "onemanarmy_mp" )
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

		if ( rocketAmmo == "stinger_mp" )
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
	location = undefined;
	players = [];
	
	for ( i = level.players.size - 1; i >= 0; i-- )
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
		
		if ( level.teambased && self.team == player.team )
		{
			continue;
		}
		
		if ( player.sessionstate != "playing" )
		{
			continue;
		}
		
		if ( !isreallyalive( player ) )
		{
			continue;
		}
		
		if ( player _hasperk( "specialty_coldblooded" ) )
		{
			continue;
		}
		
		if ( !bullettracepassed( player.origin, player.origin + ( 0, 0, 2048 ), false, player ) && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 )
		{
			continue;
		}
		
		players[ players.size ] = player;
	}
	
	target = random( players );
	
	if ( isdefined( target ) )
	{
		location = target.origin + ( randomintrange( ( 8 - self.pers[ "bots" ][ "skill" ][ "base" ] ) * -75, ( 8 - self.pers[ "bots" ][ "skill" ][ "base" ] ) * 75 ), randomintrange( ( 8 - self.pers[ "bots" ][ "skill" ][ "base" ] ) * -75, ( 8 - self.pers[ "bots" ][ "skill" ][ "base" ] ) * 75 ), 0 );
	}
	else if ( self.pers[ "bots" ][ "skill" ][ "base" ] <= 3 )
	{
		location = self.origin + ( randomintrange( -512, 512 ), randomintrange( -512, 512 ), 0 );
	}
	
	return location;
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

		if ( !bullettracepassed( start, start + ( 0, 0, 2048 ), false, self ) )
		{
			return false;
		}
	}

	return true;
}

/*
	Selects a nearby reachable waypoint with open sky, biased away from living
	enemies and mildly toward teammates. No waypoint data is changed.
*/
bot_get_safe_airdrop_position( streakName )
{
	bestPosition = undefined;
	bestScore = 2147483647;
	myEye = self geteye();

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		distSq = distancesquared( self.origin, wp.origin );

		if ( distSq < 128 * 128 || distSq > 520 * 520 || wp.type == "climb" || wp.type == "prone" )
		{
			continue;
		}

		position = wp.origin + ( 0, 0, 18 );

		if ( !bullettracepassed( myEye, position, false, self ) || !self bot_airdrop_position_has_sky( position, streakName ) )
		{
			continue;
		}

		dist = sqrt( distSq );
		score = int( abs( dist - 300 ) * 5 );

		for ( j = 0; j < level.players.size; j++ )
		{
			player = level.players[ j ];

			if ( !isdefined( player ) || player == self || !isreallyalive( player ) || !isdefined( player.team ) )
			{
				continue;
			}

			playerDist = distance( position, player.origin );

			if ( level.teambased && player.team == self.team )
			{
				if ( playerDist < 640 )
				{
					score -= int( ( 640 - playerDist ) * 0.2 );
				}

				continue;
			}

			if ( playerDist > 1800 )
			{
				playerDist = 1800;
			}

			score -= int( playerDist * 1.5 );

			if ( bullettracepassed( player geteye(), position, false, player ) )
			{
				score += 650;
			}
		}

		if ( score < bestScore )
		{
			bestScore = score;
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
		return;
	}
	
	if ( self BotIsFrozen() )
	{
		return;
	}
	
	if ( self hasThreat() || self HasBotJavelinLocation() )
	{
		return;
	}
	
	if ( self isDefusing() || self isPlanting() )
	{
		return;
	}
	
	if ( self isemped() )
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
	
	
	if ( isdefined( self.iscarrying ) && self.iscarrying )
	{
		self notify( "place_sentry" );
	}
	
	curWeap = self getcurrentweapon();
	
	if ( issubstr( curWeap, "airdrop_" ) )
	{
		self thread BotPressAttack( 0.05 );
	}
	
	if ( iskillstreakweapon( curWeap ) )
	{
		self thread changeToWeapon( self getlastweapon() );
		return;
	}
	
	streakName = self.pers[ "killstreaks" ][ 0 ].streakname;
	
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
	
	if ( isStrStart( streakName, "helicopter_" ) && self isAnyEnemyPlanes() && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 )
	{
		return;
	}
	
	if ( maps\mp\killstreaks\_killstreaks::isridekillstreak( streakName ) || maps\mp\killstreaks\_killstreaks::iscarrykillstreak( streakName ) )
	{
		if ( self inLastStand() )
		{
			return;
		}
		
		if ( lifeId == self.deaths && !self HasScriptGoal() && !self.bot_lock_goal && streakName != "sentry" && !self nearAnyOfWaypoints( 128, getWaypointsOfType( "camp" ) ) )
		{
			campSpot = getWaypointForIndex( random( self waypointsNear( getWaypointsOfType( "camp" ), 1024 ) ) );
			
			if ( isdefined( campSpot ) )
			{
				self BotNotifyBotEvent( "killstreak", "camp", streakName, campSpot );
				
				self SetScriptGoal( campSpot.origin, 16 );
				
				if ( self waittill_any_return( "new_goal", "goal", "bad_path" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				data.dofastcontinue = true;
				return;
			}
		}
		
		if ( streakName == "sentry" )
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
		else if ( streakName == "predator_missile" )
		{
			location = self getKillstreakTargetLocation();
			
			if ( !isdefined( location ) )
			{
				return;
			}
			
			self BotNotifyBotEvent( "killstreak", "call", streakName, location );
			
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
		else if ( streakName == "ac130" )
		{
			if ( isdefined( level.ac130player ) || level.ac130inuse )
			{
				return;
			}
			
			self BotNotifyBotEvent( "killstreak", "call", streakName );
			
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
		else if ( streakName == "helicopter_minigun" )
		{
			if ( isdefined( level.chopper ) )
			{
				return;
			}
			
			self BotNotifyBotEvent( "killstreak", "call", streakName );
			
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
	}
	else
	{
		if ( streakName == "airdrop_mega" || streakName == "airdrop_sentry_minigun" || streakName == "airdrop" )
		{
			if ( self HasScriptAimPos() )
			{
				return;
			}
			
			if ( streakName != "airdrop_mega" && level.littlebirds > 2 )
			{
				return;
			}
			
			myEye = self geteye();
			angles = self getplayerangles();
			dropPosition = self bot_get_safe_airdrop_position( streakName );

			if ( !isdefined( dropPosition ) )
			{
				forwardTrace = bullettrace( myEye, myEye + anglestoforward( angles ) * 256, false, self );
				dropPosition = forwardTrace[ "position" ];
			}

			if ( distancesquared( self.origin, dropPosition ) < 96 * 96 && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 )
			{
				return;
			}

			if ( !self bot_airdrop_position_has_sky( dropPosition, streakName ) && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 )
			{
				return;
			}

			self BotNotifyBotEvent( "killstreak", "call", streakName );

			self BotStopMoving( true );
			self SetScriptAimPos( dropPosition );
			
			if ( !self changeToWeapon( ksWeap ) )
			{
				self BotStopMoving( false );
				self ClearScriptAimPos();
				return;
			}
			
			self thread fire_current_weapon();
			
			ret = self waittill_any_timeout( 5, "grenade_fire" );
			
			self notify( "stop_firing_weapon" );
			
			if ( ret == "timeout" )
			{
				self BotStopMoving( false );
				self ClearScriptAimPos();
				return;
			}
			
			self BotStopMoving( false );
			self ClearScriptAimPos();
		}
		else
		{
			if ( streakName == "harrier_airstrike" && level.planes > 1 )
			{
				return;
			}
			
			if ( streakName == "nuke" && isdefined( level.nukeincoming ) )
			{
				return;
			}
			
			if ( streakName == "counter_uav" && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 && ( ( level.teambased && level.activecounteruavs[ self.team ] ) || ( !level.teambased && level.activecounteruavs[ self.guid ] ) ) )
			{
				return;
			}
			
			if ( streakName == "uav" && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 && ( ( level.teambased && ( level.activeuavs[ self.team ] || level.activecounteruavs[ level.otherteam[ self.team ] ] ) ) || ( !level.teambased && ( level.activeuavs[ self.guid ] || self.isradarblocked ) ) ) )
			{
				return;
			}
			
			if ( streakName == "emp" && self.pers[ "bots" ][ "skill" ][ "base" ] > 3 && ( ( level.teambased && level.teamemped[ level.otherteam[ self.team ] ] ) || ( !level.teambased && isdefined( level.empplayer ) ) ) )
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
	}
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
	
	rand = randomint( 100 );
	
	nearestEnemy = undefined;
	ignoreSmoke = issubstr( self getcurrentweapon(), "_thermal_" );
	myEye = self geteye();
	
	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];
		
		if ( !isdefined( player ) || !isdefined( player.team ) )
		{
			continue;
		}
		
		if ( !isalive( player ) )
		{
			continue;
		}
		
		if ( level.teambased && self.team == player.team )
		{
			continue;
		}
		
		if ( ( !ignoreSmoke && !SmokeTrace( myEye, player.origin, level.smokeradius ) ) || !bullettracepassed( myEye, player gettagorigin( "j_spineupper" ), false, player ) )
		{
			continue;
		}

		if ( !isdefined( nearestEnemy ) || distancesquared( self.origin, player.origin ) < distancesquared( self.origin, nearestEnemy.origin ) )
		{
			nearestEnemy = player;
		}
	}
	
	origin = ( 0, 0, self getplayerviewheight() );
	
	if ( isdefined( nearestEnemy ) && distancesquared( self.origin, nearestEnemy.origin ) < 1024 * 1024 && rand < 40 )
	{
		origin += ( nearestEnemy.origin[ 0 ], nearestEnemy.origin[ 1 ], self.origin[ 2 ] );
	}
	else if ( isdefined( obj_target ) && rand < 50 )
	{
		origin += ( obj_target.origin[ 0 ], obj_target.origin[ 1 ], self.origin[ 2 ] );
	}
	else if ( rand < 85 )
	{
		origin += self.origin + anglestoforward( ( 0, self.angles[ 1 ] - 180, 0 ) ) * 1024;
	}
	else
	{
		origin += self.origin + anglestoforward( ( 0, randomint( 360 ), 0 ) ) * 1024;
	}

	self SetScriptAimPos( origin );
	wait 2;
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
	
	if ( distancesquared( self.origin, flag.origin ) < 2048 * 2048 )
	{
		return;
	}
	
	self BotNotifyBotEvent( "dom", "start", "spawnkill", flag );
	
	self SetScriptGoal( flag.origin, 1024 );
	
	self thread bot_dom_watch_flags( myFlagCount, myTeam );
	
	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	self BotNotifyBotEvent( "dom", "stop", "spawnkill", flag );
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
		
		if ( randomint( 100 ) < 20 )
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
bot_dom_watch_flags( count, myTeam )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "goal" );
	self endon( "bad_path" );
	self endon( "new_goal" );
	
	for ( ;; )
	{
		wait 0.5;
		
		if ( maps\mp\gametypes\dom::getteamflagcount( myTeam ) != count )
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
	actorLimit = 2;

	if ( self bot_is_competitive() )
	{
		actorLimit = 1;
	}

	if ( self bot_should_escalate_objective( 35 ) )
	{
		actorLimit++;
	}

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
	
	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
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
	actorLimit = 3;

	if ( self bot_is_competitive() )
	{
		actorLimit = 2;
	}

	if ( self bot_should_escalate_objective( 45 ) )
	{
		actorLimit++;
	}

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

	event = self waittill_any_return( "goal", "bad_path", "new_goal" );

	if ( event != "new_goal" )
	{
		self ClearScriptGoal();
	}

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
		wait randomintrange( 2, 4 );
		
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
	Bots play headquarters
*/
bot_hq_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	actorLimit = 2;

	if ( self bot_is_competitive() )
	{
		actorLimit = 1;
	}

	if ( self bot_should_escalate_objective( 40 ) )
	{
		actorLimit++;
	}

	radio = level.radio;
	gameobj = radio.gameobject;
	origin = ( radio.origin[ 0 ], radio.origin[ 1 ], radio.origin[ 2 ] + 5 );
	
	// if neut or enemy
	if ( gameobj.ownerteam != myTeam )
	{
		if ( gameobj.interactteam == "none" ) // wait for it to become active
		{
			if ( self HasScriptGoal() )
			{
				return;
			}
			
			self bot_move_to_tactical_position( origin, 256, 768 );
			return;
		}

		if ( rank >= actorLimit )
		{
			self bot_move_to_tactical_position( origin, 192, 640 );
			return;
		}
		
		// capture it
		
		self BotNotifyBotEvent( "hq", "go", "cap" );
		
		self.bot_lock_goal = true;
		self SetScriptGoal( origin, 64 );
		self thread bot_hq_go_cap( gameobj, radio );
		
		event = self waittill_any_return( "goal", "bad_path", "new_goal" );
		
		if ( event != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		if ( event != "goal" )
		{
			self.bot_lock_goal = false;
			return;
		}
		
		if ( !isdefined( gameobj ) || !isdefined( level.radio ) || !self istouching( gameobj.trigger ) || level.radio != radio )
		{
			self.bot_lock_goal = false;
			return;
		}
		
		self BotNotifyBotEvent( "hq", "start", "cap" );

		self SetPriorityObjective();
		self SetScriptGoal( self.origin, 64 );
		
		while ( isdefined( gameobj ) && isdefined( level.radio ) && level.radio == radio && self istouching( gameobj.trigger ) && gameobj.ownerteam != myTeam )
		{
			wait 0.5;

			self thread bot_do_random_action_for_objective( gameobj.trigger );
		}

		self ClearScriptGoal();
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		
		self BotNotifyBotEvent( "hq", "stop", "cap" );
	}
	else // we own it
	{
		if ( gameobj.objpoints[ myTeam ].isflashing ) // underattack
		{
			if ( self bot_is_competitive() && rank > 0 )
			{
				self bot_move_to_tactical_position( origin, 128, 512 );
				return;
			}

			self BotNotifyBotEvent( "hq", "start", "defend" );
			
			self.bot_lock_goal = true;
			self SetScriptGoal( origin, 64 );
			self thread bot_hq_watch_flashing( gameobj, radio );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			self.bot_lock_goal = false;
			
			self BotNotifyBotEvent( "hq", "stop", "defend" );
			return;
		}
		
		if ( self HasScriptGoal() )
		{
			return;
		}
		
		self bot_move_to_tactical_position( origin, 192, 640 );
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
		wait( randomintrange( 3, 5 ) );
		
		if ( self.bot_lock_goal )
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
		wait randomintrange( 2, 4 );
		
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
		
		if ( !obj.objpoints[ myTeam ].isflashing )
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
	Sends only a small number of players to a dropped/neutral Sabotage bomb.
*/
bot_sab_get_bomb( bomb )
{
	origin = ( bomb.curorigin[ 0 ], bomb.curorigin[ 1 ], bomb.curorigin[ 2 ] + 5 );

	if ( !isdefined( bomb.bots ) )
	{
		bomb.bots = 0;
	}

	actorLimit = 2;

	if ( self bot_is_competitive() )
	{
		actorLimit = 1;
	}

	if ( self bot_should_escalate_objective( 35 ) )
	{
		actorLimit++;
	}

	if ( bomb.bots >= actorLimit )
	{
		self bot_move_to_tactical_position( origin, 192, 576 );
		return;
	}

	self BotNotifyBotEvent( "sab", "start", "bomb" );

	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 64 );
	self thread bot_inc_bots( bomb );
	self thread bot_get_obj( bomb );

	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}

	self.bot_lock_goal = false;
	self BotNotifyBotEvent( "sab", "stop", "bomb" );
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
			// kill defuser
			if ( site isInUse() && ( !self bot_is_competitive() || rank == 0 ) ) // somebody is defusing our bomb we planted
			{
				self BotNotifyBotEvent( "sab", "start", "defuser" );
				
				self.bot_lock_goal = true;
				self SetScriptGoal( origin, 64 );
				
				self thread bot_defend_site( site );
				
				if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				self.bot_lock_goal = false;
				
				self BotNotifyBotEvent( "sab", "stop", "defuser" );
				return;
			}
			
			// Else cover a distinct route into the planted site.
			origin = self bot_get_tactical_position( origin, 192, 640 );

			if ( distancesquared( origin, self.origin ) <= 192 * 192 )
			{
				return;
			}
			
			self.bot_lock_goal = true;
			self SetScriptGoal( origin, 256 );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			self.bot_lock_goal = false;
			return;
		}
		
		// we are not the carrier
		if ( !self isBombCarrier() )
		{
			if ( !isdefined( carrier ) )
			{
				self bot_sab_get_bomb( bomb );
				return;
			}

			if ( self bot_is_competitive() && rank > 1 )
			{
				self bot_move_to_tactical_position( carrier.origin, 192, 576 );
				return;
			}

			// lets escort the bomb carrier
			if ( self HasScriptGoal() )
			{
				return;
			}
			
			origin = carrier.origin;
			
			if ( distancesquared( origin, self.origin ) <= 512 * 512 )
			{
				return;
			}
			
			self SetScriptGoal( origin, 256 );
			self thread bot_escort_obj( bomb, carrier );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			return;
		}
		
		// Early pressure is useful, but keep some setup time for escorts and picks.
		delayChance = self bot_bomb_plant_delay_chance();

		if ( timeleft >= 90 && randomint( 100 ) < delayChance )
		{
			return;
		}
		
		self BotNotifyBotEvent( "sab", "go", "plant" );
		
		self.bot_lock_goal = true;
		self SetScriptGoal( origin, 1 );
		
		self thread bot_go_plant( site );
		event = self waittill_any_return( "goal", "bad_path", "new_goal" );
		
		if ( event != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

		if ( event != "goal" || level.bombplanted || !self istouching( site.trigger ) || site isInUse() || self inLastStand() || self bot_bomb_plant_blocked_by_threat( timeleft ) )
		{
			self.bot_lock_goal = false;
			return;
		}
		
		self BotNotifyBotEvent( "sab", "start", "plant" );
		
		self BotRandomStance();
		self SetScriptGoal( self.origin, 64 );
		self bot_wait_stop_move();
		
		self SetPriorityObjective();

		waitTime = ( site.usetime / 1000 ) + 2.5;
		self thread BotPressUse( waitTime );
		wait waitTime;
		
		self ClearScriptGoal();
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		
		self BotNotifyBotEvent( "sab", "stop", "plant" );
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
				
				if ( carrier _hasperk( "specialty_coldblooded" ) )
				{
					return;
				}
				
				origin = carrier.origin;
				
				self SetScriptGoal( origin, 64 );
				self thread bot_escort_obj( bomb, carrier );
				
				if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				return;
			}
			
			// protect bomb site
			origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );
			
			self thread bot_inc_bots( site );
			
			if ( site isInUse() ) // somebody is planting
			{
				self BotNotifyBotEvent( "sab", "start", "planter" );
				
				self.bot_lock_goal = true;
				self SetScriptGoal( origin, 64 );
				
				self thread bot_defend_site( site );
				
				if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				self.bot_lock_goal = false;
				
				self BotNotifyBotEvent( "sab", "stop", "planter" );
				return;
			}
			
			// Else hold a separated lane around the site.
			origin = self bot_get_tactical_position( origin, 192, 640 );

			if ( distancesquared( origin, self.origin ) <= 192 * 192 )
			{
				wait 4;
				self notify( "bot_inc_bots" );
				return;
			}
			
			self.bot_lock_goal = true;
			self SetScriptGoal( origin, 256 );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			self.bot_lock_goal = false;
			return;
		}
		
		// bomb is planted we need to defuse
		origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );

		if ( !isdefined( site.bots ) )
		{
			site.bots = 0;
		}

		// Someone else is defusing; clear separate nearby routes.
		if ( site isInUse() || site.bots >= 2 )
		{
			if ( self HasScriptGoal() )
			{
				return;
			}
			
			self bot_move_to_tactical_position( origin, 192, 640 );
			return;
		}
		
		// lets go defuse
		self BotNotifyBotEvent( "sab", "go", "defuse" );

		self SetPriorityObjective();
		self.bot_lock_goal = true;
		
		self SetScriptGoal( origin, 1 );
		self thread bot_inc_bots( site );
		self thread bot_go_defuse( site );
		
		event = self waittill_any_return( "goal", "bad_path", "new_goal" );
		
		if ( event != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

		if ( event != "goal" || !level.bombplanted || site isInUse() || !self istouching( site.trigger ) || self inLastStand() || ( self hasThreat() && timeleft > 28 && !self bot_is_competitive() ) )
		{
			self ClearPriorityObjective();
			self.bot_lock_goal = false;
			return;
		}
		
		self BotNotifyBotEvent( "sab", "start", "defuse" );
		
		self BotRandomStance();
		self SetScriptGoal( self.origin, 64 );
		self bot_wait_stop_move();
		
		waitTime = ( site.usetime / 1000 ) + 2.5;
		self thread BotPressUse( waitTime );
		wait waitTime;
		
		self ClearScriptGoal();
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		
		self BotNotifyBotEvent( "sab", "stop", "defuse" );
	}
	else // we need to go get the bomb!
	{
		self bot_sab_get_bomb( bomb );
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
		wait( randomintrange( 3, 5 ) );
		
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

			// Do not magically know the untouched attacker's spawn bomb.
			if ( !isdefined( carrier ) && isdefined( bomb.bot_was_carried ) && bomb.bot_was_carried )
			{
				origin = ( bomb.curorigin[ 0 ], bomb.curorigin[ 1 ], bomb.curorigin[ 2 ] + 5 );
				
				// hang around the bomb
				if ( self HasScriptGoal() )
				{
					return;
				}
				
				if ( distancesquared( origin, self.origin ) <= 1024 * 1024 )
				{
					return;
				}
				
				self SetScriptGoal( origin, 256 );
				
				self thread bot_get_obj( bomb );
				
				if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
				{
					self ClearScriptGoal();
				}
				
				return;
			}
		}
		
		// pick a site to protect
		if ( !isdefined( level.bombzones ) || !level.bombzones.size )
		{
			return;
		}
		
		sites = [];
		
		for ( i = 0; i < level.bombzones.size; i++ )
		{
			sites[ sites.size ] = level.bombzones[ i ];
		}
		
		if ( !sites.size )
		{
			return;
		}
		
		if ( self bot_is_competitive() )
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
		
		if ( site isInUse() ) // somebody is planting
		{
			self BotNotifyBotEvent( "sd", "start", "planter", site );
			
			self.bot_lock_goal = true;
			self SetScriptGoal( origin, 64 );
			
			self thread bot_defend_site( site );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			self.bot_lock_goal = false;
			
			self BotNotifyBotEvent( "sd", "stop", "planter", site );
			return;
		}
		
		// else hang around the site
		origin = self bot_get_tactical_position( origin, 192, 640 );

		if ( distancesquared( origin, self.origin ) <= 192 * 192 )
		{
			return;
		}
		
		self.bot_lock_goal = true;
		self SetScriptGoal( origin, 256 );
		
		if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		self.bot_lock_goal = false;
		return;
	}
	
	// bomb is planted, we need to defuse
	if ( !isdefined( level.defuseobject ) )
	{
		return;
	}
	
	defuse = level.defuseobject;
	
	if ( !isdefined( defuse.bots ) )
	{
		defuse.bots = 0;
	}
	
	origin = ( defuse.curorigin[ 0 ], defuse.curorigin[ 1 ], defuse.curorigin[ 2 ] + 5 );
	
	actorLimit = 2;

	// One committed defuser is enough; the others clear nearby lanes.
	if ( defuse isInUse() || defuse.bots >= actorLimit )
	{
		if ( self HasScriptGoal() )
		{
			return;
		}
		
		self bot_move_to_tactical_position( origin, 192, 640 );
		return;
	}
	
	// lets defuse
	self BotNotifyBotEvent( "sd", "go", "defuse" );

	self SetPriorityObjective();
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 1 );
	self thread bot_inc_bots( defuse );
	self thread bot_go_defuse( defuse );
	
	event = self waittill_any_return( "goal", "bad_path", "new_goal" );
	
	if ( event != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( event != "goal" || !level.bombplanted || defuse isInUse() || !self istouching( defuse.trigger ) || self inLastStand() || ( self hasThreat() && timeleft > 28 && !self bot_is_competitive() ) )
	{
		self ClearPriorityObjective();
		self.bot_lock_goal = false;
		return;
	}
	
	self BotNotifyBotEvent( "sd", "start", "defuse" );
	
	self BotRandomStance();
	self SetScriptGoal( self.origin, 64 );
	self bot_wait_stop_move();
	
	waitTime = ( defuse.usetime / 1000 ) + 2.5;
	self thread BotPressUse( waitTime );
	wait waitTime;
	
	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	
	self BotNotifyBotEvent( "sd", "stop", "defuse" );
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
		wait( randomintrange( 3, 5 ) );
		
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
		wait( randomintrange( 3, 5 ) );
	}
	
	if ( self isusingremote() || self.bot_lock_goal )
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
		
		if ( site isInUse() && ( !self bot_is_competitive() || rank == 0 ) ) // somebody is defusing
		{
			self BotNotifyBotEvent( "sd", "start", "defuser" );
			
			self.bot_lock_goal = true;
			
			self SetScriptGoal( origin, 64 );
			
			self thread bot_defend_site( site );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			self.bot_lock_goal = false;
			
			self BotNotifyBotEvent( "sd", "stop", "defuser" );
			return;
		}
		
		// Cover different approaches instead of stacking directly on the bomb.
		origin = self bot_get_tactical_position( origin, 192, 640 );

		if ( distancesquared( origin, self.origin ) <= 192 * 192 )
		{
			return;
		}
		
		self.bot_lock_goal = true;
		self SetScriptGoal( origin, 256 );
		
		if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		self.bot_lock_goal = false;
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
			if ( self bot_is_competitive() && rank > 1 )
			{
				self bot_move_to_tactical_position( carrier.origin, 192, 576 );
				return;
			}

			// escort the bomb carrier
			if ( self HasScriptGoal() )
			{
				return;
			}
			
			origin = carrier.origin;
			
			if ( distancesquared( origin, self.origin ) <= 512 * 512 )
			{
				return;
			}
			
			self SetScriptGoal( origin, 256 );
			self thread bot_escort_obj( bomb, carrier );
			
			if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
			{
				self ClearScriptGoal();
			}
			
			return;
		}
		
		if ( !isdefined( bomb.bots ) )
		{
			bomb.bots = 0;
		}
		
		origin = ( bomb.curorigin[ 0 ], bomb.curorigin[ 1 ], bomb.curorigin[ 2 ] + 5 );
		
		actorLimit = 2;

		if ( self bot_is_competitive() )
		{
			actorLimit = 1;
		}

		if ( self bot_should_escalate_objective( 35 ) )
		{
			actorLimit++;
		}

		// Hang around separate pickup lanes when another bot has committed.
		if ( bomb.bots >= actorLimit )
		{
			if ( self HasScriptGoal() )
			{
				return;
			}
			
			self bot_move_to_tactical_position( origin, 192, 576 );
			return;
		}
		
		// go get the bomb
		self BotNotifyBotEvent( "sd", "start", "bomb" );
		
		self.bot_lock_goal = true;
		self SetScriptGoal( origin, 64 );
		self thread bot_inc_bots( bomb );
		self thread bot_get_obj( bomb );
		
		if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
		{
			self ClearScriptGoal();
		}
		
		self.bot_lock_goal = false;
		
		self BotNotifyBotEvent( "sd", "stop", "bomb" );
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
	
	sites = [];
	
	for ( i = 0; i < level.bombzones.size; i++ )
	{
		sites[ sites.size ] = level.bombzones[ i ];
	}
	
	if ( !sites.size )
	{
		return;
	}
	
	if ( self bot_is_competitive() )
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
	
	origin = ( plant.curorigin[ 0 ] + 50, plant.curorigin[ 1 ] + 50, plant.curorigin[ 2 ] + 5 );
	
	self BotNotifyBotEvent( "sd", "go", "plant", plant );
	
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 1 );
	self thread bot_go_plant( plant );
	
	event = self waittill_any_return( "goal", "bad_path", "new_goal" );
	
	if ( event != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( event != "goal" || level.bombplanted || plant.visibleteam == "none" || !self istouching( plant.trigger ) || self inLastStand() || self bot_bomb_plant_blocked_by_threat( timeleft ) || plant isInUse() )
	{
		self.bot_lock_goal = false;
		return;
	}
	
	self BotNotifyBotEvent( "sd", "start", "plant", plant );
	
	self BotRandomStance();
	self SetScriptGoal( self.origin, 64 );
	self bot_wait_stop_move();
	
	self SetPriorityObjective();

	waitTime = ( plant.usetime / 1000 ) + 2.5;
	self thread BotPressUse( waitTime );
	wait waitTime;
	
	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
	
	self BotNotifyBotEvent( "sd", "stop", "plant", plant );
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

	if ( distancesquared( carrier.origin, self.origin ) <= radius * radius )
	{
		wait 0.75;
		return;
	}

	self SetScriptGoal( carrier.origin, radius );
	self thread bot_escort_obj( objective, carrier );

	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
}

bot_cap_loop()
{
	myTeam = self.pers[ "team" ];
	otherTeam = getotherteam( myTeam );
	rank = self bot_get_team_rank();
	teamBots = self bot_get_alive_team_bot_count();

	myflag = level.teamflags[ myTeam ];
	myzone = level.capzones[ myTeam ];

	theirflag = level.teamflags[ otherTeam ];
	theirzone = level.capzones[ otherTeam ];

	/*
		A carrier cannot score while their own flag is missing. Keep the carrier
		alive near the capture zone instead of letting a generic recovery branch
		pull them across the map.
	*/
	if ( self isFlagCarrier() )
	{
		if ( myflag maps\mp\gametypes\_gameobjects::ishome() )
		{
			self bot_select_mode_role( "ctf", "carrier_score", "runner", 8000 );
			self BotNotifyBotEvent( "cap", "start", "cap" );
			self.bot_lock_goal = true;
			self SetPriorityObjective();
			self SetScriptGoal( myzone.curorigin, 32 );
			self thread bot_get_obj( myflag );
			evt = self waittill_any_return( "goal", "bad_path", "new_goal" );
			wait 1;

			if ( evt != "new_goal" )
			{
				self ClearScriptGoal();
			}

			self ClearPriorityObjective();
			self.bot_lock_goal = false;
			self BotNotifyBotEvent( "cap", "stop", "cap" );
		}
		else
		{
			self bot_select_mode_role( "ctf", "carrier_wait_" + myflag getCarrierEntNum(), "carrier_hold", 6000 );
			self bot_move_to_tactical_position( myzone.curorigin, 96, 384 );
		}

		return;
	}

	if ( !myflag maps\mp\gametypes\_gameobjects::ishome() )
	{
		carrier = myflag.carrier;
		roleRank = rank;

		if ( isdefined( theirflag.carrier ) )
		{
			roleRank = self bot_get_team_role_rank_excluding( theirflag.carrier );
		}

		if ( !isdefined( carrier ) ) // someone doesnt has our flag
		{
			returnLimit = 2;

			if ( teamBots <= 3 )
			{
				returnLimit = 1;
			}

			if ( self bot_should_escalate_objective( 40 ) )
			{
				returnLimit++;
			}

			state = "own_dropped_" + myflag getCarrierEntNum();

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
				self BotNotifyBotEvent( "cap", "start", "my_flag", myflag );
				self bot_cap_get_flag( myflag );
				self BotNotifyBotEvent( "cap", "stop", "my_flag", myflag );
			}
			else if ( role == "counter_runner" )
			{
				self BotNotifyBotEvent( "cap", "start", "their_flag", theirflag );
				self bot_cap_get_flag( theirflag );
				self BotNotifyBotEvent( "cap", "stop", "their_flag", theirflag );
			}
			else
			{
				self bot_move_to_tactical_position( myflag.curorigin, 128, 512 );
			}

			return;
		}

		hunterLimit = 2;

		if ( teamBots <= 3 )
		{
			hunterLimit = 1;
		}
		else if ( teamBots >= 6 )
		{
			hunterLimit = 3;
		}

		if ( self bot_should_escalate_objective( 40 ) )
		{
			hunterLimit++;
		}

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
			self BotNotifyBotEvent( "cap", "start", "their_flag", theirflag );
			self bot_cap_get_flag( theirflag );
			self BotNotifyBotEvent( "cap", "stop", "their_flag", theirflag );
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
		escortRank = self bot_get_team_role_rank_excluding( carrier );
		closeLimit = 1;

		if ( teamBots >= 5 )
		{
			closeLimit = 2;
		}

		if ( self bot_should_escalate_objective( 35 ) )
		{
			closeLimit++;
		}

		state = "enemy_carried_" + carrier getentitynumber();

		if ( escortRank < closeLimit )
		{
			role = self bot_select_mode_role( "ctf", state, "close_escort", 5500 );
		}
		else if ( escortRank < closeLimit + 2 )
		{
			role = self bot_select_mode_role( "ctf", state, "advance_screen", 5500 );
		}
		else
		{
			role = self bot_select_mode_role( "ctf", state, "home_guard", 5500 );
		}

		if ( role == "close_escort" )
		{
			self bot_follow_mode_carrier( theirflag, carrier, 256 );
		}
		else if ( role == "advance_screen" )
		{
			direction = vectornormalize( myzone.curorigin - carrier.origin );
			screenCenter = carrier.origin + direction * 256;
			self bot_move_to_tactical_position( screenCenter, 96, 384 );
		}
		else
		{
			self bot_move_to_tactical_position( myzone.curorigin, 160, 576 );
		}

		return;
	}

	attackLimit = 1;

	if ( !self bot_is_competitive() && teamBots >= 4 )
	{
		attackLimit = 2;
	}

	if ( self bot_should_escalate_objective( 45 ) )
	{
		attackLimit++;
	}

	state = "flags_home";

	if ( rank < attackLimit )
	{
		role = self bot_select_mode_role( "ctf", state, "runner", 6000 );
	}
	else if ( ( rank - attackLimit ) % 2 == 0 )
	{
		role = self bot_select_mode_role( "ctf", state, "home_guard", 6000 );
	}
	else
	{
		role = self bot_select_mode_role( "ctf", state, "attack_screen", 6000 );
	}

	if ( role == "runner" )
	{
		self BotNotifyBotEvent( "cap", "start", "their_flag", theirflag );
		self bot_cap_get_flag( theirflag );
		self BotNotifyBotEvent( "cap", "stop", "their_flag", theirflag );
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
		wait randomfloatrange( 1.0, 1.6 );
		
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
	
	if ( !isdefined( flag.bots ) )
	{
		flag.bots = 0;
	}

	actorLimit = 2;

	if ( self bot_is_competitive() )
	{
		actorLimit = 1;
	}

	if ( flag.bots >= actorLimit )
	{
		self bot_move_to_tactical_position( origin, 192, 576 );
		return;
	}

	// go get it
	
	self.bot_lock_goal = true;
	self SetScriptGoal( origin, 32 );
	
	self thread bot_inc_bots( flag );
	self thread bot_get_obj( flag );
	
	evt = self waittill_any_return( "goal", "bad_path", "new_goal" );
	
	if ( evt != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	if ( evt != "goal" )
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
    DEMOLITION BOT LOGIC – objective-fokussiert
    - Angreifer: aggressiv auf Sites, nahe Site IMMER planten, Gegner ignorieren
    - Verteidiger: Bombe IMMER priorisiert defusen, auch wenn keine Gegner da sind
    - Beide Seiten: roamen/campen etwas, selten Spawnpush
*/

/*
    Bots go plant the demo bomb
    - bricht ab, wenn an der Site schon eine Bombe liegt
*/
bot_dem_go_plant( plant )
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

        // Site bereits planted? -> abbrechen
        if ( ( plant.label == "_a" && level.bombaplanted )
            || ( plant.label == "_b" && level.bombbplanted )
            || ( plant.label == "_c" && isdefined( level.bombcplanted ) && level.bombcplanted ) )
        {
            break;
        }

        // am Trigger angekommen
        if ( self istouching( plant.trigger ) )
        {
            break;
        }
    }

    if ( ( plant.label == "_a" && level.bombaplanted )
        || ( plant.label == "_b" && level.bombbplanted )
        || ( plant.label == "_c" && isdefined( level.bombcplanted ) && level.bombcplanted ) )
    {
        self notify( "bad_path" );
    }
    else
    {
        self notify( "goal" );
    }
}

/*
    Bots go defuse the demo bomb
*/
bot_dem_go_defuse( defuse )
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

        // Bombe weg? -> abbrechen
        if ( ( defuse.label == "_a" && !level.bombaplanted )
            || ( defuse.label == "_b" && !level.bombbplanted )
            || ( defuse.label == "_c" && isdefined( level.bombcplanted ) && !level.bombcplanted ) )
        {
            break;
        }

        // am Trigger angekommen
        if ( self istouching( defuse.trigger ) )
        {
            break;
        }
    }

    if ( ( defuse.label == "_a" && !level.bombaplanted )
        || ( defuse.label == "_b" && !level.bombbplanted )
        || ( defuse.label == "_c" && isdefined( level.bombcplanted ) && !level.bombcplanted ) )
    {
        self notify( "bad_path" );
    }
    else
    {
        self notify( "goal" );
    }
}

/*
    Angreifer roamen / campen etwas auf der Map
*/
bot_dem_roam_attacker()
{
    if ( !isdefined( level.bombzones ) || !level.bombzones.size )
        return;

    site = level.bombzones[ randomint( level.bombzones.size ) ];
    origin = ( site.curorigin[ 0 ] + randomintrange( -256, 256 ),
               site.curorigin[ 1 ] + randomintrange( -256, 256 ),
               site.curorigin[ 2 ] + 5 );

    self.bot_lock_goal = true;
    self SetScriptGoal( origin, 256 );

    event = self waittill_any_return( "goal", "bad_path", "new_goal" );

    if ( event != "new_goal" )
        self ClearScriptGoal();

    if ( event != "goal" )
    {
        self.bot_lock_goal = false;
        return;
    }

    // ganz kurze Camp-Phase, damit sie nicht nur rennen
    self BotRandomStance();
    wait( randomintrange( 3, 8 ) );

    self.bot_lock_goal = false;
}

/*
    Defender roamen / campen etwas auf der Map
*/
bot_dem_roam_defender()
{
    if ( !isdefined( level.bombzones ) || !level.bombzones.size )
        return;

    site = level.bombzones[ randomint( level.bombzones.size ) ];
    origin = ( site.curorigin[ 0 ] + randomintrange( -320, 320 ),
               site.curorigin[ 1 ] + randomintrange( -320, 320 ),
               site.curorigin[ 2 ] + 5 );

    self.bot_lock_goal = true;
    self SetScriptGoal( origin, 256 );

    event = self waittill_any_return( "goal", "bad_path", "new_goal" );

    if ( event != "new_goal" )
        self ClearScriptGoal();

    if ( event != "goal" )
    {
        self.bot_lock_goal = false;
        return;
    }

    self BotRandomStance();
    wait( randomintrange( 4, 10 ) );

    self.bot_lock_goal = false;
}

/*
    Bots play demo attackers – aggressiv auf Sites, wenig Camping
*/
bot_dem_attackers_loop()
{
    myTeam    = self.pers[ "team" ];
    otherTeam = getotherteam( myTeam );

    bombs  = []; // Sites mit gelegter Bombe
    sites  = []; // Sites zum Pflanzen
    bombed = 0;  // explodierte Sites

    for ( i = 0; i < level.bombzones.size; i++ )
    {
        bomb = level.bombzones[ i ];

        if ( isdefined( bomb.bombexploded ) && bomb.bombexploded )
        {
            bombed++;
            continue;
        }

        // A
        if ( bomb.label == "_a" )
        {
            if ( level.bombaplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }

        // B
        if ( bomb.label == "_b" )
        {
            if ( level.bombbplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }

        // C (optional)
        if ( bomb.label == "_c" )
        {
            if ( isdefined( level.bombcplanted ) && level.bombcplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }
    }

    timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

    // In den letzten 60 Sekunden: Voll auf Objective
    if ( timeleft <= 60 )
    {
        // Liegt schon eine Bombe? -> Verteidigen
        if ( bombs.size )
        {
            site   = self bot_array_nearest_curorigin( bombs );
            origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );

            self.bot_lock_goal = true;
            self SetScriptGoal( origin, 128 );
            self thread bot_defend_site( site );

            if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
                self ClearScriptGoal();

            self.bot_lock_goal = false;
            return;
        }

        // sonst: Pflanzen gehen
        if ( !sites.size )
            return;

        plant = self bot_array_nearest_curorigin( sites );

        if ( !isdefined( plant ) )
            return;

        origin = ( plant.curorigin[ 0 ] + 50, plant.curorigin[ 1 ] + 50, plant.curorigin[ 2 ] + 5 );

        self BotNotifyBotEvent( "dem", "go", "plant", plant );

        self.bot_lock_goal = true;

        self SetScriptGoal( origin, 1 );
        self thread bot_inc_bots( plant );
        self thread bot_dem_go_plant( plant );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        // nah dran? -> immer planten, Gegner ignorieren
        if ( event != "goal"
            || ( plant.label == "_b" && level.bombbplanted )
            || ( plant.label == "_a" && level.bombaplanted )
            || ( plant.label == "_c" && isdefined( level.bombcplanted ) && level.bombcplanted )
            || plant isInUse()
            || !self istouching( plant.trigger )
            || self inLastStand() )
        {
            self.bot_lock_goal = false;
            return;
        }

        self BotNotifyBotEvent( "dem", "start", "plant", plant );

        self BotRandomStance();
        self SetScriptGoal( self.origin, 64 );
        self bot_wait_stop_move();

        self SetPriorityObjective();

        waitTime = ( plant.usetime / 1000 ) + 2.5;
        self thread BotPressUse( waitTime );
        wait waitTime;

        self ClearScriptGoal();
        self ClearPriorityObjective();
        self.bot_lock_goal = false;

        self BotNotifyBotEvent( "dem", "stop", "plant", plant );
        return;
    }

    // Normale Phase (zeitlich noch entspannt)

    // 1) Wenn eine Bombe liegt: meist verteidigen, etwas roam
    if ( bombs.size )
    {
        if ( randomint( 100 ) < 80 ) // 80% verteidigen
        {
            site   = self bot_array_nearest_curorigin( bombs );
            origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );

            self.bot_lock_goal = true;
            self SetScriptGoal( origin, 192 );
            self thread bot_defend_site( site );

            if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
                self ClearScriptGoal();

            self.bot_lock_goal = false;
            return;
        }
        else // 20% etwas roam um die Map
        {
            self bot_dem_roam_attacker();
            return;
        }
    }

    // 2) Keine Bombe gelegt: aggressiv auf Sites, selten Spawncamping
    if ( !sites.size )
    {
        // nichts zu planten -> roam
        self bot_dem_roam_attacker();
        return;
    }

    r = randomint( 100 );

    // 0–74: zum Bombenplatz gehen
    if ( r < 75 )
    {
        // manchmal nächstgelegene, manchmal zufällig
        if ( randomint( 100 ) < 50 )
            plant = self bot_array_nearest_curorigin( sites );
        else
            plant = sites[ randomint( sites.size ) ];

        if ( !isdefined( plant ) )
            return;

        origin = ( plant.curorigin[ 0 ] + 50, plant.curorigin[ 1 ] + 50, plant.curorigin[ 2 ] + 5 );
        dist2  = distancesquared( origin, self.origin );

        self BotNotifyBotEvent( "dem", "go", "plant", plant );

        self.bot_lock_goal = true;

        self SetScriptGoal( origin, 1 );
        self thread bot_inc_bots( plant );
        self thread bot_dem_go_plant( plant );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        // Wenn wir nah dran waren, IMMER versuchen zu planten, auch mit Gegnern
        if ( event != "goal"
            || ( plant.label == "_b" && level.bombbplanted )
            || ( plant.label == "_a" && level.bombaplanted )
            || ( plant.label == "_c" && isdefined( level.bombcplanted ) && level.bombcplanted )
            || plant isInUse()
            || !self istouching( plant.trigger )
            || self inLastStand() )
        {
            self.bot_lock_goal = false;
            return;
        }

        self BotNotifyBotEvent( "dem", "start", "plant", plant );

        self BotRandomStance();
        self SetScriptGoal( self.origin, 64 );
        self bot_wait_stop_move();

        self SetPriorityObjective();

        waitTime = ( plant.usetime / 1000 ) + 2.5;
        self thread BotPressUse( waitTime );
        wait waitTime;

        self ClearScriptGoal();
        self ClearPriorityObjective();
        self.bot_lock_goal = false;

        self BotNotifyBotEvent( "dem", "stop", "plant", plant );
        return;
    }

    // 75–89: selten Spawncamping beim Defender-Spawn
    if ( r < 90 )
    {
        spawnPoints = maps\mp\gametypes\_spawnlogic::getspawnpointarray( "mp_dd_spawn_defender_start" );

        if ( !spawnPoints.size )
            return;

        spawnpoint = maps\mp\gametypes\_spawnlogic::getspawnpoint_random( spawnPoints );

        if ( distancesquared( spawnpoint.origin, self.origin ) <= 1024 * 1024 )
            return;

        self.bot_lock_goal = true;
        self SetScriptGoal( spawnpoint.origin, 256 );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        if ( event != "goal" )
        {
            self.bot_lock_goal = false;
            return;
        }

        // kurz campen
        self BotRandomStance();
        wait( randomintrange( 5, 15 ) );

        self.bot_lock_goal = false;
        return;
    }

    // 90–99: roam / leichte Camp-Position in der Nähe einer Site
    self bot_dem_roam_attacker();
}

/*
    Bots play demo attackers – Thread
*/
bot_dem_attackers()
{
    self endon( "death" );
    self endon( "disconnect" );
    level endon( "game_ended" );

    if ( level.gametype != "dd" )
        return;

    if ( self.team != game[ "attackers" ] )
        return;

    for ( ;; )
    {
        wait( randomintrange( 3, 5 ) );

        if ( self isusingremote() || self.bot_lock_goal )
            continue;

        if ( !isdefined( level.bombzones ) || !level.bombzones.size )
            continue;

        self bot_dem_attackers_loop();
    }
}

/*
    Bots play demo defenders – Bombe immer priorisieren
*/
bot_dem_defenders_loop()
{
    myTeam    = self.pers[ "team" ];
    otherTeam = getotherteam( myTeam );

    bombs  = []; // Sites mit gelegter Bombe
    sites  = []; // noch intakte Sites ohne Bombe
    bombed = 0;  // explodierte Sites

    for ( i = 0; i < level.bombzones.size; i++ )
    {
        bomb = level.bombzones[ i ];

        if ( isdefined( bomb.bombexploded ) && bomb.bombexploded )
        {
            bombed++;
            continue;
        }

        if ( bomb.label == "_a" )
        {
            if ( level.bombaplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }

        if ( bomb.label == "_b" )
        {
            if ( level.bombbplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }

        if ( bomb.label == "_c" )
        {
            if ( isdefined( level.bombcplanted ) && level.bombcplanted )
                bombs[ bombs.size ] = bomb;
            else
                sites[ sites.size ] = bomb;

            continue;
        }
    }

    timeleft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

    // Wenn eine Bombe liegt: IMMER defusen priorisieren
    if ( bombs.size )
    {
        defuse = self bot_array_nearest_curorigin( bombs );

        if ( !isdefined( defuse ) )
            return;

        origin = ( defuse.curorigin[ 0 ] + 50, defuse.curorigin[ 1 ] + 50, defuse.curorigin[ 2 ] + 5 );

        self BotNotifyBotEvent( "dem", "go", "defuse", defuse );

		self SetPriorityObjective();
        self.bot_lock_goal = true;

        self SetScriptGoal( origin, 1 );
        self thread bot_inc_bots( defuse );
        self thread bot_dem_go_defuse( defuse );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        // Wenn wir da sind und die Bombe liegt noch: defusen, auch wenn keine Gegner da sind
        if ( event != "goal"
            || ( defuse.label == "_b" && !level.bombbplanted )
            || ( defuse.label == "_a" && !level.bombaplanted )
            || ( defuse.label == "_c" && isdefined( level.bombcplanted ) && !level.bombcplanted )
            || defuse isInUse()
            || !self istouching( defuse.trigger )
            || self inLastStand() )
        {
			self ClearPriorityObjective();
            self.bot_lock_goal = false;
            return;
        }

        self BotNotifyBotEvent( "dem", "start", "defuse", defuse );

        self BotRandomStance();
        self SetScriptGoal( self.origin, 64 );
        self bot_wait_stop_move();

        waitTime = ( defuse.usetime / 1000 ) + 2.5;
        self thread BotPressUse( waitTime );
        wait waitTime;

        self ClearScriptGoal();
		self ClearPriorityObjective();
        self.bot_lock_goal = false;

        self BotNotifyBotEvent( "dem", "stop", "defuse", defuse );
        return;
    }

    // Keine Bombe liegt → verteidigen / roamen / selten Spawnpush
    if ( !sites.size )
    {
        self bot_dem_roam_defender();
        return;
    }

    r = randomint( 100 );

    // 0–59: Bombenplätze anlaufen / halten
    if ( r < 60 || timeleft <= 60 )
    {
        site   = self bot_array_nearest_curorigin( sites );
        origin = ( site.curorigin[ 0 ] + 50, site.curorigin[ 1 ] + 50, site.curorigin[ 2 ] + 5 );

        if ( distancesquared( origin, self.origin ) <= 1024 * 1024 && timeleft > 60 )
        {
            // schon in der Nähe, nichts machen
            return;
        }

        self.bot_lock_goal = true;
        self SetScriptGoal( origin, 256 );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        if ( event != "goal" )
        {
            self.bot_lock_goal = false;
            return;
        }

        // leichte Camp-Phase als "Site-Hold"
        self BotRandomStance();
        wait( randomintrange( 4, 10 ) );

        self.bot_lock_goal = false;
        return;
    }

    // 60–79: selten zum Attacker-Spawn pushen
    if ( r < 80 )
    {
        spawnPoints = maps\mp\gametypes\_spawnlogic::getspawnpointarray( "mp_dd_spawn_attacker_start" );

        if ( !spawnPoints.size )
            return;

        spawnpoint = maps\mp\gametypes\_spawnlogic::getspawnpoint_random( spawnPoints );

        if ( distancesquared( spawnpoint.origin, self.origin ) <= 1024 * 1024 )
            return;

        self.bot_lock_goal = true;
        self SetScriptGoal( spawnpoint.origin, 256 );

        event = self waittill_any_return( "goal", "bad_path", "new_goal" );

        if ( event != "new_goal" )
            self ClearScriptGoal();

        if ( event != "goal" )
        {
            self.bot_lock_goal = false;
            return;
        }

        // hier ruhig etwas länger bleiben, wenn sie schon mal da sind
        self BotRandomStance();
        wait( randomintrange( 6, 14 ) );

        self.bot_lock_goal = false;
        return;
    }

    // 80–99: allgemeines Roamen / kleine Campposition
    self bot_dem_roam_defender();
}

/*
    Bots play demo defenders – Thread
*/
bot_dem_defenders()
{
    self endon( "death" );
    self endon( "disconnect" );
    level endon( "game_ended" );

    if ( level.gametype != "dd" )
        return;

    if ( self.team == game[ "attackers" ] )
        return;

    for ( ;; )
    {
        wait( randomintrange( 3, 5 ) );

        if ( self isusingremote() || self.bot_lock_goal )
            continue;

        if ( !isdefined( level.bombzones ) || !level.bombzones.size )
            continue;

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
	
	ret = self waittill_any_return( "new_goal", "goal", "bad_path" );
	
	if ( ret != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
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

bot_gtnw_touch_rank( trigger )
{
	rank = 0;
	myNum = self getentitynumber();
	mySkill = self.pers[ "bots" ][ "skill" ][ "base" ];

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team || !player istouching( trigger ) )
		{
			continue;
		}

		playerSkill = player.pers[ "bots" ][ "skill" ][ "base" ];

		if ( playerSkill > mySkill || ( playerSkill == mySkill && player getentitynumber() < myNum ) )
		{
			rank++;
		}
	}

	return rank;
}

bot_gtnw_approach_rank( trigger )
{
	rank = 0;
	myNum = self getentitynumber();
	mySkill = self.pers[ "bots" ][ "skill" ][ "base" ];

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || !player is_bot() || player.team != self.team || player istouching( trigger ) )
		{
			continue;
		}

		playerSkill = player.pers[ "bots" ][ "skill" ][ "base" ];

		if ( playerSkill > mySkill || ( playerSkill == mySkill && player getentitynumber() < myNum ) )
		{
			rank++;
		}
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

	if ( ourScore + 12 < theirScore )
	{
		required++;
	}

	if ( theirTouch >= required )
	{
		required = theirTouch + 1;
	}

	urgent = ( isdefined( level.inOvertime ) && level.inOvertime ) || theirScore >= 85;
	timeLeft = maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000;

	if ( timeLeft > 0 && timeLeft <= 60 && ourScore < theirScore )
	{
		urgent = true;
	}

	if ( urgent && theirTouch > 0 )
	{
		required++;
	}

	if ( required > teamPlayers )
	{
		required = teamPlayers;
	}

	if ( required < 1 )
	{
		required = 1;
	}

	return required;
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
	myTeam = self.team;
	theirTeam = getotherteam( myTeam );
	ourTouch = self bot_gtnw_touch_count( myTeam );
	theirTouch = self bot_gtnw_touch_count( theirTeam );
	botTouch = self bot_gtnw_bot_touch_count( myTeam, trigger );
	humanTouch = ourTouch - botTouch;

	if ( humanTouch < 0 )
	{
		humanTouch = 0;
	}

	required = self bot_gtnw_required_occupants( ourTouch, theirTouch, self bot_get_alive_team_count(), self bot_gtnw_score( myTeam ), self bot_gtnw_score( theirTeam ) );
	neededBots = required - humanTouch;

	if ( neededBots < 0 )
	{
		neededBots = 0;
	}

	if ( self istouching( trigger ) )
	{
		return self bot_gtnw_touch_rank( trigger ) < neededBots;
	}

	missingBots = neededBots - botTouch;
	return missingBots > 0 && self bot_gtnw_approach_rank( trigger ) < missingBots;
}

bot_gtnw_capture( trigger, origin )
{
	myTeam = self.team;
	theirTeam = getotherteam( myTeam );
	self BotNotifyBotEvent( "gtnw", "go", "cap" );
	self.bot_lock_goal = true;

	if ( !self istouching( trigger ) )
	{
		self SetScriptGoal( origin, 48 );
		self thread bots_watch_touch_obj( trigger );
		ret = self waittill_any_return( "goal", "bad_path", "new_goal" );

		if ( ret != "new_goal" )
		{
			self ClearScriptGoal();
		}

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
		ourScore = self bot_gtnw_score( myTeam );

		if ( ourScore >= 100 || ( isdefined( level.nukeIncoming ) && level.nukeIncoming ) || ( isdefined( level.nukeDetonated ) && level.nukeDetonated ) )
		{
			break;
		}

		ourTouch = self bot_gtnw_touch_count( myTeam );
		theirTouch = self bot_gtnw_touch_count( theirTeam );
		botTouch = self bot_gtnw_bot_touch_count( myTeam, trigger );
		humanTouch = ourTouch - botTouch;

		if ( humanTouch < 0 )
		{
			humanTouch = 0;
		}

		required = self bot_gtnw_required_occupants( ourTouch, theirTouch, self bot_get_alive_team_count(), ourScore, self bot_gtnw_score( theirTeam ) );
		neededBots = required - humanTouch;

		if ( neededBots < 0 )
		{
			neededBots = 0;
		}

		if ( gettime() >= hardUntil && self bot_gtnw_touch_rank( trigger ) >= neededBots )
		{
			self.bot.mode_role_until = 0;
			break;
		}

		if ( gettime() >= nextAction )
		{
			self thread bot_do_random_action_for_objective( trigger );
			nextAction = gettime() + 1500;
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
	myTeam = self.team;
	theirTeam = getotherteam( myTeam );
	trigger = level.nukesite.trigger;
	origin = trigger.origin;
	ourScore = self bot_gtnw_score( myTeam );
	theirScore = self bot_gtnw_score( theirTeam );

	if ( ourScore >= 100 || theirScore >= 100 || ( isdefined( level.nukeIncoming ) && level.nukeIncoming ) )
	{
		return;
	}

	ourTouch = self bot_gtnw_touch_count( myTeam );
	theirTouch = self bot_gtnw_touch_count( theirTeam );
	botTouch = self bot_gtnw_bot_touch_count( myTeam, trigger );
	humanTouch = ourTouch - botTouch;

	if ( humanTouch < 0 )
	{
		humanTouch = 0;
	}

	required = self bot_gtnw_required_occupants( ourTouch, theirTouch, self bot_get_alive_team_count(), ourScore, theirScore );
	neededBots = required - humanTouch;

	if ( neededBots < 0 )
	{
		neededBots = 0;
	}

	if ( !ourTouch && !theirTouch )
	{
		majorityState = "neutral";
	}
	else if ( ourTouch > theirTouch )
	{
		majorityState = "ours";
	}
	else if ( ourTouch < theirTouch )
	{
		majorityState = "theirs";
	}
	else
	{
		majorityState = "contested";
	}

	phase = "normal";

	if ( isdefined( level.inOvertime ) && level.inOvertime )
	{
		phase = "overtime";
	}
	else if ( ourScore >= 85 || theirScore >= 85 )
	{
		phase = "finish";
	}
	else if ( maps\mp\gametypes\_gamelogic::gettimeremaining() > 0 && maps\mp\gametypes\_gamelogic::gettimeremaining() / 1000 <= 60 && ourScore < theirScore )
	{
		phase = "comeback";
	}

	state = majorityState + "_" + phase + "_" + required;
	proposedRole = "outer";

	if ( self istouching( trigger ) )
	{
		if ( self bot_gtnw_touch_rank( trigger ) < neededBots )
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
		missingBots = neededBots - botTouch;

		if ( missingBots > 0 && self bot_gtnw_approach_rank( trigger ) < missingBots )
		{
			proposedRole = "cap";
		}
		else if ( theirTouch > 0 || ( self.bot.route_seed + self bot_get_team_rank() ) % 4 != 0 )
		{
			proposedRole = "inner";
		}
	}

	role = self bot_select_mode_role( "gtnw", state, proposedRole, 4000 );

	if ( role == "cap" )
	{
		self bot_gtnw_capture( trigger, origin );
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
		wait randomfloatrange( 0.65, 1.05 );
		
		if ( self isusingremote() || self.bot_lock_goal )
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
	teamBots = self bot_get_alive_team_bot_count();

	if ( myTeam == game[ "attackers" ] )
	{
		myzone = level.capzones[ myTeam ];
		theirflag = level.teamflags[ otherTeam ];

		if ( self isFlagCarrier() )
		{
			self bot_select_mode_role( "oneflag", "attacker_carrier", "runner", 8000 );
			self BotNotifyBotEvent( "oneflag", "start", "cap" );
			self.bot_lock_goal = true;
			self SetPriorityObjective();
			self SetScriptGoal( myzone.curorigin, 32 );
			evt = self waittill_any_return( "goal", "bad_path", "new_goal" );
			wait 1;

			if ( evt != "new_goal" )
			{
				self ClearScriptGoal();
			}
			self ClearPriorityObjective();
			self.bot_lock_goal = false;
			self BotNotifyBotEvent( "oneflag", "stop", "cap" );
			return;
		}

		carrier = theirflag.carrier;

		if ( isdefined( carrier ) )
		{
			escortRank = self bot_get_team_role_rank_excluding( carrier );
			closeLimit = 1;

			if ( teamBots >= 5 )
			{
				closeLimit = 2;
			}

			if ( self bot_should_escalate_objective( 35 ) )
			{
				closeLimit++;
			}

			state = "attack_carried_" + carrier getentitynumber();

			if ( escortRank < closeLimit )
			{
				role = self bot_select_mode_role( "oneflag", state, "close_escort", 5500 );
			}
			else if ( escortRank < closeLimit + 2 )
			{
				role = self bot_select_mode_role( "oneflag", state, "advance_screen", 5500 );
			}
			else
			{
				role = self bot_select_mode_role( "oneflag", state, "capture_guard", 5500 );
			}

			if ( role == "close_escort" )
			{
				self bot_follow_mode_carrier( theirflag, carrier, 256 );
			}
			else if ( role == "advance_screen" )
			{
				direction = vectornormalize( myzone.curorigin - carrier.origin );
				screenCenter = carrier.origin + direction * 256;
				self bot_move_to_tactical_position( screenCenter, 96, 384 );
			}
			else
			{
				self bot_move_to_tactical_position( myzone.curorigin, 128, 512 );
			}

			return;
		}

		attackLimit = 1;

		if ( !self bot_is_competitive() && teamBots >= 4 )
		{
			attackLimit = 2;
		}

		if ( self bot_should_escalate_objective( 45 ) )
		{
			attackLimit++;
		}

		state = "attack_flag_" + theirflag getCarrierEntNum();

		if ( rank < attackLimit )
		{
			role = self bot_select_mode_role( "oneflag", state, "runner", 6000 );
		}
		else if ( ( rank - attackLimit ) % 2 == 0 )
		{
			role = self bot_select_mode_role( "oneflag", state, "flag_screen", 6000 );
		}
		else
		{
			role = self bot_select_mode_role( "oneflag", state, "route_screen", 6000 );
		}

		if ( role == "runner" )
		{
			self BotNotifyBotEvent( "oneflag", "start", "their_flag" );
			self bot_cap_get_flag( theirflag );
			self BotNotifyBotEvent( "oneflag", "stop", "their_flag" );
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
				returnLimit = 2;

				if ( teamBots <= 3 )
				{
					returnLimit = 1;
				}

				if ( self bot_should_escalate_objective( 40 ) )
				{
					returnLimit++;
				}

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
					self BotNotifyBotEvent( "oneflag", "start", "my_flag" );
					self bot_cap_get_flag( myflag );
					self BotNotifyBotEvent( "oneflag", "stop", "my_flag" );
				}
				else
				{
					self bot_move_to_tactical_position( myflag.curorigin, 128, 512 );
				}

				return;
			}

			hunterLimit = 2;

			if ( teamBots <= 3 )
			{
				hunterLimit = 1;
			}
			else if ( teamBots >= 6 )
			{
				hunterLimit = 3;
			}

			if ( self bot_should_escalate_objective( 40 ) )
			{
				hunterLimit++;
			}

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

			if ( teamBots >= 5 )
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
		wait randomfloatrange( 1.0, 1.6 );
		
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
	Bots play arena
*/
bot_arena_loop()
{
	flag = level.arenaflag;
	myTeam = self.team;
	rank = self bot_get_team_rank();
	actorLimit = 2;

	if ( self bot_is_competitive() )
	{
		actorLimit = 1;
	}

	if ( self bot_should_escalate_objective( 40 ) )
	{
		actorLimit++;
	}

	// Once owned, or when enough teammates are committing, hold separate lanes.
	if ( flag.ownerteam == myTeam || rank >= actorLimit )
	{
		self BotNotifyBotEvent( "arena", "go", "support" );
		self bot_move_to_tactical_position( flag.trigger.origin, 256, 768 );
		return;
	}
	
	self BotNotifyBotEvent( "arena", "go", "cap" );
	
	self.bot_lock_goal = true;
	self SetScriptGoal( flag.trigger.origin, 64 );
	
	event = self waittill_any_return( "goal", "bad_path", "new_goal" );
	
	if ( event != "new_goal" )
	{
		self ClearScriptGoal();
	}
	
	if ( event != "goal" || !isdefined( flag ) || !self istouching( flag.trigger ) )
	{
		self.bot_lock_goal = false;
		return;
	}
	
	self BotNotifyBotEvent( "arena", "start", "cap" );

	self SetPriorityObjective();
	self SetScriptGoal( self.origin, 64 );
	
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
		wait( randomintrange( 3, 5 ) );
		
		if ( self isusingremote() || self.bot_lock_goal )
		{
			continue;
		}
		
		if ( !isdefined( level.arenaflag ) )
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

	if ( self waittill_any_return( "goal", "bad_path", "new_goal" ) != "new_goal" )
	{
		self ClearScriptGoal();
	}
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
	teamBots = self bot_get_alive_team_bot_count();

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
				evt = self waittill_any_return( "goal", "bad_path", "new_goal" );

				if ( evt != "new_goal" )
				{
					self ClearScriptGoal();
				}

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
			escortRank = self bot_get_team_role_rank_excluding( vip );
			closeLimit = 1;

			if ( teamBots >= 5 )
			{
				closeLimit = 2;
			}

			if ( self bot_should_escalate_objective( 35 ) )
			{
				closeLimit++;
			}

			state = "defend_vip_" + vip getentitynumber();

			if ( isdefined( level.extractiontime ) )
			{
				state = state + "_extracting";
			}

			if ( escortRank < closeLimit )
			{
				role = self bot_select_mode_role( "vip", state, "close_escort", 5500 );
			}
			else if ( escortRank < closeLimit + 2 )
			{
				role = self bot_select_mode_role( "vip", state, "advance_screen", 5500 );
			}
			else
			{
				role = self bot_select_mode_role( "vip", state, "rear_guard", 5500 );
			}

			if ( role == "close_escort" )
			{
				self bot_follow_mode_player( vip, 256 );
			}
			else if ( role == "advance_screen" && isdefined( level.extractionzone ) )
			{
				direction = vectornormalize( level.extractionzone.trigger.origin - vip.origin );
				screenCenter = vip.origin + direction * 256;
				self bot_move_to_tactical_position( screenCenter, 96, 384 );
			}
			else if ( isdefined( level.extractionzone ) )
			{
				direction = vectornormalize( level.extractionzone.trigger.origin - vip.origin );
				screenCenter = vip.origin - direction * 192;
				self bot_move_to_tactical_position( screenCenter, 96, 416 );
			}
			else
			{
				self bot_move_to_tactical_position( vip.origin, 192, 576 );
			}
		}
	}
	else
	{
		hunterLimit = 2;

		if ( teamBots <= 3 )
		{
			hunterLimit = 1;
		}
		else if ( teamBots >= 6 )
		{
			hunterLimit = 3;
		}

		if ( self bot_should_escalate_objective( 40 ) )
		{
			hunterLimit++;
		}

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
