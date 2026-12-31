// Skill 9 can either use the legacy rolls or independent weighted profiles.
// game survives a round restart. Only the lobby passes seats to a new map.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

enabled()
{
	return getdvarint( "bots_skill" ) == 9 && getdvarint( "bots_skill_balance" ) == 1;
}

init()
{
	if ( !enabled() ) return;
	restart = isdefined( game["bw_form"] );
	if ( !restart ) game["bw_form"] = maps\mp\bots\_bw_form::begin();
	if ( !isdefined( game["bw_roster"] ) )
	{
		if ( isdefined( level.bw_room ) && isdefined( level.bw_room.balancePlan ) )
			game["bw_roster"] = level.bw_room.balancePlan;
		else
			game["bw_roster"] = drawPlan();
	}
	level.bw_roster = game["bw_roster"];
	game["bw_form"].round++;
	level thread maps\mp\bots\_bw_form::sample();
	level thread maps\mp\bots\_bw_turnover::reviewLosses();
	level thread finish();
}

finish()
{
	level waittill( "spawning_intermission" );
	if ( !level.gameEnded || !level.intermission || !enabled() ) return;
	maps\mp\bots\_bw_form::finish();
}

// Draw exactly once per destination match. A retained exceptional player
// is a person, not a new ticket. Side switches reuse game["bw_roster"].
drawPlan()
{
	plan = spawnstruct();
	plan.roll = randomint( 100 );
	plan.issued = false;
	return plan;
}

specialAvailable( plan, present )
{
	return !plan.issued && present < 2 && plan.roll < getdvarint( "bots_exception_chance" ) &&
		getdvarint( "bots_skill_max" ) >= 7;
}

sizeForMap()
{
	mode = getdvarint( "bots_manage_fill_mode" );
	total = getdvarint( "bots_manage_fill" );
	if ( mode == 2 || mode == 3 || mode == 5 )
		total = getGoodMapAmount();
	if ( mode == 0 || mode == 2 )
	{
		foreach ( player in level.players )
			if ( isdefined( player ) && !player istestclient() &&
				( getdvarint( "bots_manage_fill_spec" ) || ( isdefined( player.pers["team"] ) &&
				( player.pers["team"] == "allies" || player.pers["team"] == "axis" ) ) ) )
				total--;
	}
	if ( total < 1 ) total = getdvarint( "sv_maxclients" );
	return int( clamp( total, 1, 18 ) );
}

// Independent 4, 7, 7, 25, 29, 21 and 7 percent. The array of players
// never participates in an ordinary draw, regardless of occupancy.
ordinary( roll )
{
	if ( roll < 4 ) return 1;
	if ( roll < 11 ) return 2;
	if ( roll < 18 ) return 3;
	if ( roll < 43 ) return 4;
	if ( roll < 72 ) return 5;
	if ( roll < 93 ) return 6;
	return 7;
}

band()
{
	if ( !isdefined( self.pers["bots"] ) || !isdefined( self.pers["bots"]["skill"] ) ||
		!isdefined( self.pers["bots"]["skill"]["band"] ) )
		return 0;
	return self.pers["bots"]["skill"]["band"];
}

// Count arrivals not yet attached to level.players as well as returning
// identities still waiting for their turn on the destination map.
exceptionCount()
{
	n = 0;
	foreach ( other in getBotArray() )
		if ( other band() == 8 ) n++;
	if ( isdefined( level.bw_room ) && !level.bw_room.active )
	{
		room = level.bw_room;
		for ( i = room.head; i < room.members.size; i++ )
		{
			claim = room.members[i];
			if ( claim.size == 14 && unpackBand( int( claim[12] ) ) == 8 ) n++;
		}
	}
	return n;
}

prepare( room )
{
	if ( !isdefined( level.bw_roster ) || !enabled() ) return;
	room.nextPlan = drawPlan();
	// If a new exceptional player is due, use the normal lobby budget,
	// departure timing and fill queue. Don't split a party to make room.
	if ( room.budget < 1 || room.lastFill < 4 || !specialAvailable( room.nextPlan, exceptionCount() ) ) return;
	singles = [];
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || !player maps\mp\bots\_bw_match::isMember() ||
			player band() == 8 || isdefined( player maps\mp\bots\_bw_roster::partner() ) ) continue;
		singles[singles.size] = player;
	}
	if ( singles.size )
	{
		player = random( singles );
		player.bwl_exit = 2;
	}
}

// A full four digits for the first contact delay. Decode the old three
// digit packets as well, so 1500 ms and 1050 ms cannot change the band.
packSkill( slot, delay )
{
	return slot * 10000 + delay;
}

unpackBand( packet )
{
	if ( packet < 10000 ) return int( packet / 1000 );
	return int( packet / 10000 );
}

unpackDelay( packet )
{
	if ( packet < 10000 ) return packet % 1000;
	return packet % 10000;
}

validSkill( packet )
{
	slot = unpackBand( packet );
	delay = unpackDelay( packet );
	if ( slot == 1 ) return delay == 1500;
	if ( slot == 2 ) return delay == 1050;
	if ( slot == 8 ) return packet >= 80000 && delay >= 80 && delay <= 140;
	return slot >= 3 && slot <= 7 && delay >= 160 && delay <= 900;
}

// Form only tilts the delay within the selected band's range.
delayFor( slot, form )
{
	if ( slot == 8 ) return randomintrange( 80, 141 );
	if ( slot == 7 ) return randomintrange( 160, 241 );
	if ( slot == 6 ) return int( clamp( randomintrange( 245, 331 ) - form * 10, 245, 330 ) );
	if ( slot == 5 ) return int( clamp( randomintrange( 325, 436 ) - form * 15, 325, 435 ) );
	if ( slot == 4 ) return int( clamp( randomintrange( 425, 571 ) - form * 20, 425, 570 ) );
	if ( slot == 3 ) return int( clamp( randomintrange( 598, 769 ) - form * 22, 598, 768 ) );
	if ( slot == 2 ) return 1050;
	return 1500;
}

// Hardline has a real opportunity cost. Use the normal perk slot on
// one, two or three of the five classes and keep role-critical perks.
choosePerk( index, loadout )
{
	slot = self band();
	if ( slot < 5 || !enabled() || !self istestclient() || !getdvarint( "bots_play_killstreak" ) ||
		!getdvarint( "bots_play_combat_classes" ) || !getdvarint( "scr_game_hardpoints" ) ||
		getdvarint( "scr_classic" ) || loadout.perk2 == "specialty_explosivedamage" ||
		!self isitemunlocked( "specialty_hardline" ) ) return;
	role = self BotGetCombatClass();
	if ( role == "shield_breacher" || role == "knife_runner" || role == "quickscoper" ||
		role == "akimbo_rusher" ) return;
	seed = self.pers["bots"]["personality"].class_loadout_roll;
	if ( ( seed + index * 2 ) % 5 < slot - 4 )
		loadout.perk2 = "specialty_hardline";
}

assign()
{
	plan = level.bw_roster;
	if ( isdefined( level.bw_room ) && level.bw_room.active && isdefined( level.bw_room.nextPlan ) )
		plan = level.bw_room.nextPlan;
	slot = 0;
	delay = 0;
	if ( isdefined( self.bwl_identity ) && self.bwl_identity.size == 14 )
	{
		packet = int( self.bwl_identity[12] );
		if ( validSkill( packet ) )
		{
			slot = unpackBand( packet );
			delay = unpackDelay( packet );
		}
	}
	retained = slot != 0;
	if ( !retained )
	{
		slot = self maps\mp\bots\_bw_turnover::reinforce();
		if ( !slot && !plan.issued && plan.roll < getdvarint( "bots_exception_chance" ) &&
			specialAvailable( plan, exceptionCount() ) )
		{
			plan.issued = true;
			slot = 8;
		}
		if ( !slot ) slot = ordinary( randomint( 100 ) );
	}

	lo = int( clamp( getdvarint( "bots_skill_min" ), 1, 7 ) );
	hi = int( clamp( getdvarint( "bots_skill_max" ), lo, 7 ) );
	if ( slot != 8 || hi < 7 )
	{
		if ( slot < lo || slot > hi ) delay = 0;
		slot = int( clamp( slot, lo, hi ) );
	}

	if ( !delay ) delay = delayFor( slot, game["bw_form"].rating );
	// Movement, equipment and stock skill tables use indexes 1..7.
	self maps\mp\bots\_bot_script::bot_apply_skill_profile( int( min( slot, 7 ) ), true );
	self tune( slot, delay );
	self BotAiWrite( "balance", "seat", "assigned", "band=" + slot + ",ms=" + delay + ",return=" + retained +
		",roll=" + plan.roll + ",form=" + game["bw_form"].rating + ",issued=" + plan.issued );
}

tune( slot, delay )
{
	// An upper torso preference, a small opening error and follow-through
	// are independent of weapon spread, damage, health and experience.
	bones = "j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_head";
	if ( slot >= 5 ) bones = "j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_head";
	if ( slot == 6 ) bones = "j_spineupper,j_spineupper,j_spineupper,j_spineupper,j_head";
	if ( slot == 7 ) bones = "j_spineupper,j_spineupper,j_spineupper,j_head";
	skill = self.pers["bots"]["skill"];
	skill["band"] = slot;
	skill["skill9_roll"] = -1;
	skill["skill9_profile"] = slot;
	if ( slot >= 7 ) skill["skill9_profile"] = 8;
	if ( slot <= 2 )
	{
		self.pers["bots"]["skill"] = skill;
		self.pers["bots"]["behavior"]["slow_reaction"] = true;
		return;
	}
	skill["init_react_time"] = delay;
	skill["reaction_time"] = int( max( 145, delay * 0.68 ) );
	skill["aim_time"] = 0.57 - 0.055 * slot;
	skill["aim_offset_amount"] = 4.25 - slot * 0.5;
	skill["aim_offset_time"] = 0.73 - slot * 0.06;
	skill["bone_update_interval"] = 1.30 - slot * 0.095;
	skill["bones"] = bones;
	self.pers["bots"]["skill"] = skill;
	self.pers["bots"]["behavior"]["slow_reaction"] = true;
	hand = self.pers["bots"]["human_aim"];
	hand.head_bias = int( min( 2, hand.head_bias ) );
	if ( slot == 8 )
	{
		// Still requires a real sightline and a visible target bone.
		skill["reaction_time"] = 75;
		skill["aim_time"] = 0.095;
		skill["aim_offset_amount"] = 0.12;
		skill["bones"] = "j_spineupper,j_head";
		hand.head_bias = 20;
		hand.preaim_chance = 95;
		hand.reaction_scale = 1;
		hand.turn_scale = 1.35;
		hand.tracking_filter = 0.94;
		hand.acquisition_scale = 0.24;
		hand.settle_scale = 0.42;
		hand.lead_scale = 1;
		hand.flick_tail = 0.05;
		self.pers["bots"]["skill"] = skill;
	}
	else if ( slot >= 6 ) hand.preaim_chance = int( max( hand.preaim_chance, 52 + ( slot - 6 ) * 16 ) );
}
