// An anonymous, local rolling history. A match with no human participation
// has no influence. No player names, identifiers, XP or classes are stored.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

begin()
{
	f = spawnstruct();
	f.closed = false;
	f.rating = 0;
	f.history = [];
	f.file = "scriptdata/bw_form.txt";
	f.writable = true;
	f.k = 0;
	f.d = 0;
	f.wins = 0;
	f.losses = 0;
	f.seconds = 0;
	f.played = 0;
	f.departures = 0;
	f.nextDeparture = 0;
	f.challenged = false;
	f.otherSeconds = 0;
	f.points = 0;
	f.otherPoints = 0;
	f.objectives = 0;
	f.otherObjectives = 0;
	if ( !fileexists( f.file ) ) return f;
	f.writable = false;
	data = fileread( f.file );
	if ( !isdefined( data ) || data.size > 80 ) return f;
	rows = strtok( data, "," );
	if ( rows.size < 3 || rows.size > 12 || rows[0] != "v1" ) return f;
	rating = int( rows[1] );
	if ( rating < -2 || rating > 2 || rows[1] != "" + rating ) return f;
	history = [];
	for ( i = 2; i < rows.size; i++ )
	{
		n = int( rows[i] );
		if ( n < -100 || n > 100 || rows[i] != "" + n ) return f;
		history[history.size] = n;
	}
	f.rating = rating;
	f.history = history;
	f.previous = data;
	f.writable = true;
	return f;
}

active()
{
	return isdefined( level.bw_roster ) && !level.gameEnded && !level.intermission &&
		!game["bw_form"].closed && maps\mp\bots\_bw_balance::enabled();
}

// Score per participating minute relative to this match, so the scale of
// an S&D score is never compared directly with a TDM or Domination score.
sample()
{
	level endon( "spawning_intermission" );
	for ( ;; )
	{
		wait 1;
		if ( !active() ) continue;
		f = game["bw_form"];
		f.played++;
		foreach ( player in level.players )
		{
			if ( !isdefined( player ) || !isdefined( player.pers["score"] ) ) continue;
			value = player.pers["score"];
			gain = 0;
			if ( isdefined( player.bw_form_score ) )
				gain = max( 0, value - player.bw_form_score );
			player.bw_form_score = value;
			if ( !isdefined( player.pers["team"] ) || player.pers["team"] == "spectator" ||
				!isdefined( player.sessionstate ) ) continue;
			if ( player.sessionstate == "playing" )
				player.bw_participating = true;
			if ( !isdefined( player.bw_participating ) ) continue;
			if ( getdvarint( "bots_midmatch_turnover" ) )
			{
				line = player maps\mp\bots\_bw_turnover::lineForMatch();
				line.seconds++;
				line.points = max( 0, value );
			}
			if ( player istestclient() )
			{
				f.otherSeconds++;
				f.otherPoints += gain;
			}
			else
			{
				f.seconds++;
				f.points += gain;
			}
		}
	}
}

watch( event )
{
	self endon( "disconnect" );
	level endon( "spawning_intermission" );
	for ( ;; )
	{
		self waittill( event, kind );
		if ( !active() || ( event == "objective" && kind != "captured" ) ) continue;
		if ( isdefined( self.bw_scored_at ) && gettime() - self.bw_scored_at < 500 ) continue;
		self.bw_scored_at = gettime();
		f = game["bw_form"];
		if ( self istestclient() ) f.otherObjectives++;
		else f.objectives++;
	}
}

gun( cause )
{
	return cause == "MOD_RIFLE_BULLET" || cause == "MOD_PISTOL_BULLET" || cause == "MOD_HEAD_SHOT";
}

// A duel requires return damage in this life from the eventual victim.
// Only opposing bot/player encounters are used, never a duel between bots.
contact( attacker, cause, weapon )
{
	// The stock damage callback can finish a kill before returning here.
	// Never carry the lethal contact into the victim's next life.
	if ( !active() || !isalive( self ) || !gun( cause ) || !isdefined( attacker ) || !isplayer( attacker ) ||
		attacker == self || self istestclient() == attacker istestclient() ||
		( level.teambased && self.team == attacker.team ) || !isdefined( weapon ) || isKillstreakWeapon( weapon ) )
		return;
	self.bw_hit_by = attacker;
	self.bw_hit_time = gettime();
	self.bw_hit_life = attacker.pers["deaths"];
}

elimination( attacker, source, cause, weapon )
{
	self.bw_hit_by = undefined;
	if ( !active() || !isdefined( attacker ) || !isplayer( attacker ) || attacker == self ||
		isdefined( self.switching_teams ) ||
		( level.teambased && self.team == attacker.team ) || ( isdefined( source ) && isdefined( source.bw_type ) ) ||
		!isdefined( weapon ) || weapon == "" || weapon == "none" || weapon == "nuke_mp" ||
		cause == "MOD_SUICIDE" || cause == "MOD_FALLING" || cause == "MOD_CRUSH" ||
		isKillstreakWeapon( weapon ) || maps\mp\bots\_bw_ordnance::isReward( weapon ) )
		return;

	// The current lobby includes human vs human and bot vs bot results.
	// The anonymous history below only compares human vs bot encounters.
	if ( getdvarint( "bots_midmatch_turnover" ) )
	{
		winner = attacker maps\mp\bots\_bw_turnover::lineForMatch();
		victim = self maps\mp\bots\_bw_turnover::lineForMatch();
		winner.k++;
		victim.d++;
	}
	if ( self istestclient() == attacker istestclient() ) return;
	f = game["bw_form"];
	if ( self istestclient() ) f.k++;
	else f.d++;
	if ( !gun( cause ) || !isdefined( attacker.bw_hit_by ) || attacker.bw_hit_by != self ||
		!isdefined( attacker.bw_hit_life ) || attacker.bw_hit_life != self.pers["deaths"] ||
		gettime() - attacker.bw_hit_time > 3500 ) return;
	if ( self istestclient() ) f.wins++;
	else f.losses++;
}

// Shrink small samples toward neutral. Only a completed match can move
// the reference, by at most one step. All weights are on a +/-100 scale.
result( f, mode )
{
	duel = ( f.wins - f.losses ) / ( f.wins + f.losses + 3.0 );
	kd = ( f.k - f.d ) / ( f.k + f.d + 4.0 );
	rate = f.seconds / ( f.otherSeconds + 0.0 );
	expected = f.otherPoints * rate;
	spm = ( f.points - expected ) / ( f.points + expected + 100.0 );
	goals = f.otherObjectives * rate;
	objective = ( f.objectives - goals ) / ( f.objectives + goals + 2.0 );
	if ( mode == "war" || mode == "dm" )
		return int( 52 * kd + 30 * duel + 18 * spm );
	return int( 44 * kd + 25 * duel + 16 * spm + 15 * objective );
}

advance( f, value )
{
	history = [];
	total = value;
	for ( i = int( max( 0, f.history.size - 9 ) ); i < f.history.size; i++ )
	{
		total += f.history[i];
		history[history.size] = f.history[i];
	}
	history[history.size] = value;
	f.history = history;
	if ( history.size < 2 ) return;
	mean = total / ( history.size + 0.0 );
	target = 0;
	if ( mean >= 10 ) target = 1;
	if ( mean >= 24 ) target = 2;
	if ( mean <= -10 ) target = -1;
	if ( mean <= -24 ) target = -2;
	if ( target > f.rating ) f.rating++;
	else if ( target < f.rating ) f.rating--;
}

finish()
{
	f = game["bw_form"];
	if ( f.closed ) return;
	f.closed = true;
	if ( f.seconds < 45 || f.otherSeconds < 45 || ( f.k + f.d < 3 && !f.objectives ) ) return;
	value = result( f, level.gametype );
	advance( f, value );
	BotAiWriteLevel( "balance", "history", "sample", "count=" + f.history.size + ",rating=" + f.rating + ",value=" + value );
	if ( !f.writable || fileexists( f.file ) != isdefined( f.previous ) ) return;
	if ( isdefined( f.previous ) && fileread( f.file ) != f.previous ) return;
	data = "v1," + f.rating;
	foreach ( n in f.history ) data += "," + n;
	filewrite( f.file, data, "write" );
}
