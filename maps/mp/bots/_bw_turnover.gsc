// A match owns the elapsed time and five confirmed changes. A level owns
// the open seat: a restart, a missing replacement or a human taking it
// cannot spend a match change or leave an instruction on another map.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

enabled()
{
	return isdefined( level.bw_roster ) && getdvarint( "bots_midmatch_turnover" ) &&
		maps\mp\bots\_bw_balance::enabled();
}

participating( player )
{
	return isdefined( player ) && isdefined( player.team ) && player.team != "spectator" &&
		isdefined( player.pers["bw_seconds"] ) && player.pers["bw_seconds"] > 0;
}

// Integer comparisons include the exact 7/5 and 1/2 boundaries. Don't
// mistake no activity for a poor game or one opening kill for a rout.
direction( seconds, kills, deaths )
{
	if ( seconds < 60 || kills < 0 || deaths < 0 ) return 0;
	if ( deaths && kills * 2 <= deaths ) return -1;
	if ( kills * 5 >= 7 * max( 1, deaths ) ) return 1;
	return 0;
}

requestFor( player )
{
	if ( !participating( player ) || player istestclient() ) return 0;
	return direction( player.pers["bw_seconds"], player maps\mp\bots\_bw_roster::number( "kills" ),
		player maps\mp\bots\_bw_roster::number( "deaths" ) );
}

// With several humans, consider only opponents of the open seat. Rotate
// priority among eligible players. K/D decides direction, never magnitude.
opponent()
{
	eligible = [];
	foreach ( p in level.players )
	{
		if ( !requestFor( p ) || ( level.teambased && p.team == self.team ) ) continue;
		eligible[eligible.size] = p;
	}
	if ( !eligible.size ) return undefined;
	return eligible[game["bw_form"].changes % eligible.size];
}

relative( sum, count, sign, roll )
{
	if ( count < 1 || !sign ) return 0;
	avg = int( sum / ( count + 0.0 ) + 0.5 );
	step = 1;
	if ( roll >= 65 ) step = 2;
	return int( clamp( avg + sign * step, 1, 7 ) );
}

// Take this snapshot before kick(), including the outgoing player.
strength( sign )
{
	total = 0;
	count = 0;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || !other istestclient() || !isdefined( other.team ) ||
			other.team == "spectator" ) continue;
		slot = other maps\mp\bots\_bw_balance::band();
		if ( !slot ) continue;
		total += slot;
		count++;
	}
	return relative( total, count, sign, randomint( 100 ) );
}

roundsOnly()
{
	return getGametypeNumLives() || level.gametype == "sd" || level.gametype == "arena";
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
		( isdefined( level.nukeincoming ) && level.nukeincoming ) ||
		( isdefined( level.nukedetonated ) && level.nukedetonated ) ||
		( isdefined( level.bw_room ) && level.bw_room.active ) ) return false;

	// Round clocks can be restarted or extended (e.g. Demolition). Never
	// compare a single round's limits to accumulated match time or wins.
	prefix = "scr_" + level.gametype + "_";
	if ( roundsOnly() || level.gametype == "dd" || level.gametype == "ctf" ||
		getdvarint( prefix + "roundlimit" ) > 1 || getdvarint( prefix + "roundswitch" ) > 0 ) return true;
	limit = getdvarfloat( prefix + "timelimit" );
	if ( limit > 0 && game["bw_form"].played >= limit * 60 - 25 ) return false;
	return !closingScore( getdvarint( prefix + "scorelimit" ) );
}

waiting()
{
	if ( !isdefined( level.bw_opening ) ) return false;
	if ( gettime() < level.bw_opening.expires ) return true;
	level.bw_opening = undefined;
	return false;
}

canLeave( interval )
{
	if ( !live() || waiting() || !self istestclient() || !isdefined( self.pers["isBotWarfare"] ) ||
		!self.pers["isBotWarfare"] || isdefined( self.switching_teams ) ||
		!isdefined( self.team ) || self.team == "spectator" || isdefined( self.pers["killstreaks"][0] ) ||
		( isdefined( self.pers["bwl_crew"] ) && self.pers["bwl_crew"] ) ) return false;
	// Every Demolition attacker has a bomb for the entire life, including
	// the death callback. There is no unique package to drop in that mode.
	if ( !interval && ( !isdefined( self.bot ) || self isusingremote() || self isPlanting() ||
		self isDefusing() || ( level.gametype != "dd" && self isBombCarrier() ) || self isFlagCarrier() ) ) return false;
	mode = getdvarint( "bots_manage_fill_mode" );
	if ( mode >= 4 || mode < 0 || getdvarint( "bots_manage_add" ) > 0 ||
		( mode < 2 && getdvarint( "bots_manage_fill" ) < 1 ) ) return false;
	n = getBotArray().size;
	return n > 1 && n == maps\mp\bots\_bw_balance::sizeForMap();
}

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
	// Equal sides after the exit also permit the original seat to return.
	// teamWatch explicitly requests its former side when auto-assign is on.
	return balance >= 0;
}

ready( f )
{
	return f.changes < 5 && f.played >= f.nextChange;
}

openSeat( interval )
{
	f = game["bw_form"];
	if ( !ready( f ) || !self canLeave( interval ) ) return false;
	human = self opponent();
	if ( !isdefined( human ) || !self oppositeOpening( human ) ) return false;
	sign = requestFor( human );
	current = self maps\mp\bots\_bw_balance::band();
	target = strength( sign );
	if ( !current || !target || ( target - current ) * sign <= 0 ||
		target < getdvarint( "bots_skill_min" ) || target > getdvarint( "bots_skill_max" ) ) return false;
	seat = spawnstruct();
	seat.human = human;
	seat.side = human.team;
	seat.sign = sign;
	seat.band = target;
	seat.team = self.team;
	seat.expires = gettime() + 15000;
	seat.interval = interval;
	level.bw_opening = seat;
	self BotAiWrite( "balance", "turnover", "opening", "from=" + current + ",target=" + target +
		",direction=" + sign + ",interval=" + interval + ",time=" + f.played );
	kick( self getentitynumber(), "EXE_PLAYERKICKED" );
	return true;
}

// On PC only the first round normally runs a countdown. Ask IW4 to run
// its native timer on a restart only if a real change is being made.
// A new match receives neither the pending request nor the previous loss.
prepareRound()
{
	// Called in main(), before the new level waits for bot built-ins.
	if ( !isdefined( game["bw_form"] ) || getdvar( "bots_main" ) == "0" ||
		!getdvarint( "bots_midmatch_turnover" ) || !maps\mp\bots\_bw_balance::enabled() ) return;
	f = game["bw_form"];
	if ( isdefined( f.review ) && f.review == f.round && ready( f ) )
		replacefunc( maps\mp\gametypes\_gamelogic::matchStartTimerSkip, ::betweenRounds );
}

reviewLosses()
{
	level waittill( "game_ended" );
	f = game["bw_form"];
	if ( !enabled() || !roundsOnly() || !ready( f ) || f.played < 60 ) return;
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || !isdefined( player.pers["bw_outRound"] ) ||
			player.pers["bw_outRound"] != f.round || !isdefined( player opponent() ) ) continue;
		f.review = f.round;
		return;
	}
}

betweenRounds()
{
	level endon( "game_ended" );
	// Wait for the round's own reconnects before inspecting the teams.
	// No bot, timer or player input changes once MW2 releases the freeze.
	for ( i = 0; i < 10; i++ )
	{
		wait 0.05;
		if ( gameflag( "prematch_done" ) ) return;
		if ( getBotArray().size != maps\mp\bots\_bw_balance::sizeForMap() ) continue;
		foreach ( player in level.players )
		{
			if ( !isdefined( player ) || !isdefined( player.pers["bw_outRound"] ) ||
				player.pers["bw_outRound"] != game["bw_form"].round - 1 ) continue;
			if ( !player openSeat( true ) ) continue;
			level thread fillDuringCountdown();
			maps\mp\gametypes\_gamelogic::matchStartTimer( "match_starting_in", 4 );
			return;
		}
	}
	visionsetnaked( getdvar( "mapname" ), 0 );
}

fillDuringCountdown()
{
	level endon( "game_ended" );
	for ( i = 0; i < 10; i++ )
	{
		wait 0.1;
		if ( !waiting() || isdefined( level.bw_opening.bot ) || gameflag( "prematch_done" ) ||
			getdvarint( "bots_manage_add" ) ) return;
		if ( getBotArray().size < maps\mp\bots\_bw_balance::sizeForMap() &&
			level maps\mp\bots\_bot::add_bot() ) return;
	}
}

// The native scoreboard updates after the death callback. On life-limited
// maps only remember the loss. The actual change belongs to the next freeze.
afterDeath()
{
	if ( !enabled() ) return;
	if ( roundsOnly() )
	{
		self.pers["bw_outRound"] = game["bw_form"].round;
		return;
	}
	if ( !live() ) return;
	self thread leaveAfterDeath();
}

leaveAfterDeath()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	level endon( "game_ended" );
	level endon( "spawning_intermission" );
	wait 0.25;
	if ( isalive( self ) || self.sessionstate == "playing" || !self canLeave( false ) ) return;
	if ( self openSeat( false ) ) return;
	// Unrelated spontaneous exits still require a frustrated player.
	f = game["bw_form"];
	count = getBotArray().size;
	if ( count < 6 || self BotStreakSpecialist() || self maps\mp\bots\_bw_balance::band() >= 6 ||
		self BotPersonalityCriticalObjective() || f.departures >= min( 2, max( 1, int( count / 6 ) ) ) ||
		f.played < f.nextDeparture || !isdefined( self.pers["bots"]["dry_lives"] ) ) return;
	losses = self.pers["bots"]["dry_lives"];
	if ( losses < 4 ) return;
	chance = 10 + 7 * ( losses - 4 ) +
		( self BotGetPersonalityValue( "risk" ) - self BotGetPersonalityValue( "patience" ) ) * 0.14;
	if ( randomint( 100 ) >= clamp( chance, 5, 48 ) ) return;
	wait randomfloatrange( 0.1, 0.9 );
	if ( !self canLeave( false ) || f.played < f.nextDeparture || isalive( self ) ||
		self.sessionstate == "playing" || self.pers["bots"]["dry_lives"] != losses ) return;
	f.departures++;
	f.nextDeparture = f.played + 90;
	self BotAiWrite( "balance", "turnover", "quit", "dry=" + losses + ",count=" + f.departures );
	kick( self getentitynumber(), "EXE_PLAYERKICKED" );
}

reinforce()
{
	if ( !waiting() || isdefined( level.bw_opening.bot ) ) return 0;
	seat = level.bw_opening;
	if ( !live() || !participating( seat.human ) || seat.side != seat.human.team ||
		requestFor( seat.human ) != seat.sign || !self oppositeOpening( seat.human ) ||
		( seat.interval && gameflag( "prematch_done" ) ) )
	{
		level.bw_opening = undefined;
		return 0;
	}
	seat.bot = self;
	if ( level.teambased ) self.bwl_nextTeam = seat.team;
	self thread confirm( seat );
	return seat.band;
}

confirm( seat )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		wait 0.05;
		if ( !waiting() || level.bw_opening != seat ) return;
		if ( !isdefined( self.team ) || self.team == "spectator" ||
			!isdefined( self.sessionstate ) || self.sessionstate != "playing" ) continue;
		level.bw_opening = undefined;
		if ( !participating( seat.human ) || seat.side != seat.human.team ||
			( level.teambased && self.team != seat.team ) || self maps\mp\bots\_bw_balance::band() != seat.band ) return;
		f = game["bw_form"];
		f.changes++;
		f.nextChange = f.played + randomintrange( 30, 61 );
		f.nextDeparture = f.played + 90;
		self BotAiWrite( "balance", "turnover", "confirmed", "band=" + seat.band + ",direction=" + seat.sign +
			",count=" + f.changes + ",time=" + f.played + ",next=" + f.nextChange + ",interval=" + seat.interval );
		return;
	}
}
