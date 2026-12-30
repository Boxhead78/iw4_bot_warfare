// Mid-match turnover. This never edits a live player's skill, their team,
// the fill target, or the score needed for any reward.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

enabled()
{
	return isdefined( level.bw_roster ) && getdvarint( "bots_midmatch_turnover" ) &&
		maps\mp\bots\_bw_balance::enabled();
}

// Only per-match counters in the ordinary round-persistent player state.
// No timestamps, current kill chains, rank or previous matches are inputs.
emptyLine()
{
	row = spawnstruct();
	row.seconds = 0;
	row.k = 0;
	row.d = 0;
	row.points = 0;
	return row;
}

lineForMatch()
{
	if ( !isdefined( self.pers["bw_match_line"] ) )
		self.pers["bw_match_line"] = emptyLine();
	return self.pers["bw_match_line"];
}

participating( player )
{
	return isdefined( player ) && isdefined( player.team ) && player.team != "spectator" &&
		isdefined( player.pers["bw_match_line"] ) && player.pers["bw_match_line"].seconds > 0;
}

// Compare the player's match totals with the rest of the lobby at the same
// exposure. Pool seconds as well as events so a late arrival has little weight.
// Limit each ratio to twice par. Only the score can include earned air support.
performance( row, others )
{
	if ( row.seconds < 60 || others.seconds < 60 || others.k < 1 || others.points < 1 ) return 0;
	scale = row.seconds / ( others.seconds + 0.0 );
	kills = min( 2.0, row.k / max( 1.0, others.k * scale ) );
	survival = min( 2.0, ( 1.0 + others.d * scale ) / ( 1.0 + row.d ) );
	points = min( 2.0, row.points / max( 1.0, others.points * scale ) );
	direct = 45 * kills + 25 * survival;
	if ( direct <= 70 ) return 0;
	return direct + 30 * points;
}

leader( team )
{
	best = undefined;
	highest = 0;
	foreach ( player in level.players )
	{
		if ( !participating( player ) || player istestclient() ||
			( level.teambased && team == player.team ) ) continue;
		row = player.pers["bw_match_line"];
		if ( row.seconds < 60 ) continue;
		others = emptyLine();
		foreach ( peer in level.players )
		{
			if ( !participating( peer ) || peer == player ) continue;
			part = peer.pers["bw_match_line"];
			others.seconds += part.seconds;
			others.k += part.k;
			others.d += part.d;
			others.points += part.points;
		}
		value = performance( row, others );
		if ( value >= 130 && value > highest )
		{
			best = player;
			highest = value;
		}
	}
	return best;
}

closingScore( limit )
{
	if ( limit <= 0 ) return false;
	if ( level.teambased )
		return max( getteamscore( "axis" ), getteamscore( "allies" ) ) >= limit * 0.9;
	foreach ( player in level.players )
		if ( isdefined( player ) && isdefined( player.pers["score"] ) &&
			player.pers["score"] >= limit * 0.9 ) return true;
	return false;
}

live()
{
	if ( !enabled() || !maps\mp\bots\_bw_form::active() || game["bw_form"].played < 60 ||
		getGametypeNumLives() || level.gametype == "sd" || level.gametype == "arena" ||
		( isdefined( level.nukeincoming ) && level.nukeincoming ) ||
		( isdefined( level.nukedetonated ) && level.nukedetonated ) ||
		( isdefined( level.bw_room ) && level.bw_room.active ) ) return false;
	limit = getdvarfloat( "scr_" + level.gametype + "_timelimit" );
	if ( limit > 0 && game["bw_form"].played >= limit * 60 - 25 ) return false;
	return !closingScore( getdvarint( "scr_" + level.gametype + "_scorelimit" ) );
}

canLeave()
{
	if ( !live() || !self istestclient() || !isdefined( self.pers["isBotWarfare"] ) ||
		!self.pers["isBotWarfare"] || !isdefined( self.bot ) || isdefined( self.switching_teams ) ||
		!isdefined( self.team ) || self.team == "spectator" || self BotStreakSpecialist() ||
		self maps\mp\bots\_bw_balance::band() >= 6 || self BotPersonalityCriticalObjective() ||
		isdefined( self.pers["killstreaks"][0] ) || self isusingremote() ) return false;

	// Only the existing automatic fill loop may replace the departing bot.
	mode = getdvarint( "bots_manage_fill_mode" );
	if ( mode >= 4 || mode < 0 || getdvarint( "bots_manage_add" ) > 0 ) return false;
	target = maps\mp\bots\_bw_balance::sizeForMap();
	count = getBotArray().size;
	if ( count < 6 || count != target || getdvarint( "bots_manage_fill" ) < 1 ) return false;
	return true;
}

// Count the vacancy once, both before the death is cleared and when the
// replacement connects. Leave assignment to MW2 on the smaller side.
oppositeOpening( human )
{
	if ( !level.teambased ) return true;
	if ( getdvar( "bots_team" ) != "autoassign" ) return false;
	balance = 0;
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || player == self || !isdefined( player.team ) ||
			player.team == "spectator" ) continue;
		if ( player.team == human.team ) balance++;
		else balance--;
	}
	return balance > 0;
}

canChallenge()
{
	return !game["bw_form"].challenged && getdvarint( "bots_skill_max" ) >= 6 &&
		getdvarint( "bots_skill_min" ) <= 5;
}

// Only real enemy deaths reach here. One planned exit has priority over
// spontaneous frustration and does not require the bot to have a losing run.
afterDeath()
{
	if ( !self canLeave() ) return;
	f = game["bw_form"];
	if ( canChallenge() )
	{
		human = leader( "" );
		if ( isdefined( human ) )
		{
			if ( ( !level.teambased || human.team != self.team ) && self oppositeOpening( human ) )
				self thread leaveAfterDeath( 0, human );
			return;
		}
	}
	count = getBotArray().size;
	if ( f.departures >= min( 2, max( 1, int( count / 6 ) ) ) || f.played < f.nextDeparture ||
		!isdefined( self.pers["bots"]["dry_lives"] ) ) return;
	losses = self.pers["bots"]["dry_lives"];
	if ( losses < 4 ) return;
	chance = 10 + 7 * ( losses - 4 ) +
		( self BotGetPersonalityValue( "risk" ) - self BotGetPersonalityValue( "patience" ) ) * 0.14;
	if ( randomint( 100 ) >= clamp( chance, 5, 48 ) ) return;
	self thread leaveAfterDeath( losses, undefined );
}

leaveAfterDeath( losses, human )
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	level endon( "game_ended" );
	level endon( "spawning_intermission" );
	// Let MW2 finish scoring the death. Simultaneous deaths recheck the
	// same latch before removing anyone, without yielding between checks.
	if ( !losses ) wait 0.25;
	else wait randomfloatrange( 0.35, 1.15 );
	if ( !self canLeave() || isalive( self ) || self.sessionstate == "playing" ) return;
	f = game["bw_form"];
	if ( !losses )
	{
		if ( !canChallenge() || !participating( human ) ||
			( level.teambased && human.team == self.team ) || !self oppositeOpening( human ) ) return;
		f.challenged = true;
		level.bw_challenger = human;
		level.bw_challengeTeam = human.team;
		level.bw_challengeUntil = gettime() + 20000;
		self BotAiWrite( "balance", "turnover", "opening", "once=1" );
	}
	else
	{
		if ( f.played < f.nextDeparture || self.pers["bots"]["dry_lives"] != losses ) return;
		f.departures++;
		self BotAiWrite( "balance", "turnover", "quit", "dry=" + losses + ",count=" + f.departures );
	}
	f.nextDeparture = f.played + 90;
	kick( self getentitynumber(), "EXE_PLAYERKICKED" );
}

// Give the next auto-filled seat one strong gunner, never a second ace.
// A human joining first, a switch of sides or a round change cancels it.
reinforce( count )
{
	if ( !isdefined( level.bw_challenger ) ) return false;
	human = level.bw_challenger;
	level.bw_challenger = undefined;
	if ( !live() || count < 6 || gettime() > level.bw_challengeUntil ||
		!participating( human ) || human.team != level.bw_challengeTeam ||
		getdvarint( "bots_skill_max" ) < 6 || !self oppositeOpening( human ) ) return false;
	self BotAiWrite( "balance", "turnover", "challenger", "band=6" );
	return true;
}
