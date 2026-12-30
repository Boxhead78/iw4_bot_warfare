// Skill 9 can either use the legacy independent rolls or a limited roster.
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
	if ( !isdefined( game["bw_form"] ) )
		game["bw_form"] = maps\mp\bots\_bw_form::begin();
	if ( !isdefined( game["bw_roster"] ) )
	{
		plan = drawPlan();
		if ( isdefined( level.bw_room ) && isdefined( level.bw_room.balancePlan ) )
			plan = level.bw_room.balancePlan;
		game["bw_roster"] = plan;
	}
	level.bw_roster = game["bw_roster"];
	level thread maps\mp\bots\_bw_form::sample();
	level thread finish();
}

finish()
{
	level waittill( "spawning_intermission" );
	if ( !level.gameEnded || !level.intermission || !enabled() ) return;
	maps\mp\bots\_bw_form::finish();
}

drawPlan()
{
	plan = spawnstruct();
	plan.roll = randomint( 100 );
	plan.aceRoll = randomint( 100 );
	plan.reserved = false;
	return plan;
}

wantsAce( plan )
{
	return plan.aceRoll < getdvarint( "bots_streak_chance" ) && getdvarint( "bots_skill_max" ) >= 7;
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

// Roster bands 3..7: slightly below, regular, advanced, strong and ace.
// Count the ace separately so the non-ace fallback is always a regular.
quotas( count, roll, form, ace )
{
	low = 2;
	good = 4;
	strong = 2;
	if ( roll < 20 )
	{
		low++;
		good--;
		strong--;
	}
	else if ( roll >= 70 )
	{
		low--;
		good++;
		strong++;
		if ( roll >= 90 ) good++;
	}
	if ( form > 0 ) low = max( 0, low - 1 );
	if ( form < 0 ) low = min( 3, low + 1 );
	good = int( clamp( good + form, 2, 7 ) );
	if ( form <= -2 ) strong = max( 1, strong - 1 );
	if ( form >= 2 ) strong++;
	q = [];
	q[7] = 0;
	if ( ace && count >= 4 ) q[7] = 1;
	left = count - q[7];
	q[3] = int( min( int( count / 4 ), int( ( count * low + 8 ) / 16 ) ) );
	q[6] = int( min( int( count / 4 ), int( ( count * strong + 8 ) / 16 ) ) );
	q[5] = int( min( left - q[3] - q[6] - 1, int( ( count * good + 8 ) / 16 ) ) );
	q[4] = left - q[3] - q[5] - q[6];
	return q;
}

band()
{
	if ( !isdefined( self.pers["bots"] ) || !isdefined( self.pers["bots"]["skill"] ) ||
		!isdefined( self.pers["bots"]["skill"]["band"] ) )
		return 0;
	return self.pers["bots"]["skill"]["band"];
}

vacancies( count, plan, joining )
{
	want = quotas( count, plan.roll, game["bw_form"].rating, wantsAce( plan ) );
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || ( isdefined( joining ) && player == joining ) || !player istestclient() ) continue;
		slot = player band();
		if ( slot && slot < 3 ) slot = 3;
		if ( slot ) want[slot]--;
	}
	return want;
}

// Give an overrepresented veteran the first normal departure slot. Do not
// add kicks, bypass the existing admission queue, or change a returning bot.
prepare( room )
{
	if ( !isdefined( level.bw_roster ) || !enabled() ) return;
	room.nextPlan = drawPlan();
	if ( room.present < 4 || room.budget < 1 || room.lastFill < 4 ) return;
	want = vacancies( room.present, room.nextPlan, undefined );
	best = 0;
	candidate = undefined;
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || !player maps\mp\bots\_bw_match::isMember() ) continue;
		slot = player band();
		if ( slot < 3 || want[slot] >= 0 ) continue;
		age = player.bwl_age;
		if ( slot != 7 && age < 1 ) continue;
		priority = 10 * abs( want[slot] ) + min( 5, age ) + randomint( 4 );
		if ( slot == 7 ) priority += 100;
		if ( priority > best )
		{
			best = priority;
			candidate = player;
		}
	}
	if ( isdefined( candidate ) )
		candidate.bwl_exit = 2;
}

// Rank and role are checked again by the real reward selection. Never
// change either to make a player qualify.
suitable()
{
	role = self BotGetCombatClass();
	return self BotGetLoadoutLevel() >= 22 && role != "shield_breacher" && role != "knife_runner" &&
		role != "quickscoper" && role != "akimbo_rusher";
}

drawBand( plan, count )
{
	if ( self maps\mp\bots\_bw_turnover::reinforce( count ) )
		return 6;
	want = vacancies( count, plan, self );
	if ( want[7] > 0 && !plan.reserved && self suitable() )
	{
		// Avoid always handing the best seat to the first client/team.
		// A single replacement in the lobby must still have a chance.
		if ( !isdefined( plan.skip ) )
			plan.skip = randomint( int( max( 1, count / 2 ) ) );
		if ( !plan.skip || level.players.size >= count - 2 ||
			( isdefined( level.bw_room ) && level.bw_room.active ) )
			return 7;
		plan.skip--;
	}
	// Correct a retained surplus of weaker or stronger players first.
	if ( want[3] < 0 || want[4] < -1 )
	{
		if ( want[6] > 0 ) return 6;
		if ( want[5] > 0 ) return 5;
	}
	if ( ( want[6] < 0 || want[5] < 0 ) && want[4] > 0 ) return 4;
	total = 0;
	for ( i = 3; i <= 6; i++ )
		total += max( 0, want[i] );
	if ( total < 1 ) return 4;
	ticket = randomint( int( total ) );
	for ( i = 3; i <= 6; i++ )
	{
		ticket -= max( 0, want[i] );
		if ( ticket < 0 ) return i;
	}
	return 4;
}

delayFor( slot, form )
{
	if ( slot == 7 ) return randomintrange( 160, 241 );
	if ( slot == 6 ) return randomintrange( 255, 341 ) - form * 10;
	if ( slot == 5 ) return randomintrange( 340, 451 ) - form * 15;
	if ( slot == 4 ) return randomintrange( 445, 591 ) - form * 20;
	return randomintrange( 620, 791 ) - form * 22;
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
	count = sizeForMap();
	if ( isdefined( level.bw_room ) && level.bw_room.active && isdefined( level.bw_room.nextPlan ) )
	{
		plan = level.bw_room.nextPlan;
		count = level.bw_room.present;
	}
	retained = false;
	if ( isdefined( self.bwl_identity ) && self.bwl_identity.size == 14 )
	{
		number = int( self.bwl_identity[12] );
		slot = int( number / 1000 );
		delay = number % 1000;
		retained = slot >= 3 && slot <= 7 && delay >= 160 && delay <= 900 && ( slot != 7 || !plan.reserved );
	}
	else
	{
		slot = 0;
		delay = 0;
	}
	if ( !retained )
		slot = self drawBand( plan, count );
	lo = int( clamp( getdvarint( "bots_skill_min" ), 1, 6 ) );
	hi = int( clamp( getdvarint( "bots_skill_max" ), lo, 7 ) );
	bounded = int( clamp( slot, lo, hi ) );
	if ( !retained || bounded != slot ) delay = delayFor( bounded, game["bw_form"].rating );
	slot = bounded;
	if ( slot == 7 ) plan.reserved = true;
	self maps\mp\bots\_bot_script::bot_apply_skill_profile( slot, true );
	self tune( slot, delay );
	self BotAiWrite( "balance", "seat", "assigned", "band=" + slot + ",ms=" + delay + ",return=" + retained +
		",roll=" + plan.roll + ",form=" + game["bw_form"].rating + ",ace=" + wantsAce( plan ) );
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
	if ( slot == 7 ) skill["skill9_profile"] = 8;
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
	if ( slot >= 6 ) hand.preaim_chance = int( max( hand.preaim_chance, 52 + ( slot - 6 ) * 16 ) );
}
