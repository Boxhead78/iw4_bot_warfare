// Optional loopback-only server check. Include as scripts/mp/bw_check_balance.gsc
// in a disposable test archive only. Never change live players or form data.
#include maps\mp\bots\_bot_utility;

init()
{
	if ( !getdvarint( "bots_test_mode" ) || getdvar( "net_ip" ) != "127.0.0.1" ) return;
	level thread matrix();
}

matrix()
{
	wait 2;
	failed = 0;
	cases = 0;
	expected = strtok( "0,4,7,7,25,29,21,7", "," );
	totals = [];
	for ( i = 1; i <= 7; i++ ) totals[i] = 0;
	for ( i = 0; i < 100; i++ )
	{
		slot = maps\mp\bots\_bw_balance::ordinary( i );
		totals[slot]++;
		cases++;
	}
	for ( i = 1; i <= 7; i++ )
		if ( totals[i] != int( expected[i] ) ) failed++;

	mins = strtok( "0,1500,1050,598,425,325,245,160,80", "," );
	maxs = strtok( "0,1500,1050,768,570,435,330,240,140", "," );
	for ( slot = 1; slot <= 8; slot++ )
	{
		for ( rating = -2; rating <= 2; rating++ )
		{
			for ( repeat = 0; repeat < 10; repeat++ )
			{
				delay = maps\mp\bots\_bw_balance::delayFor( slot, rating );
				packet = maps\mp\bots\_bw_balance::packSkill( slot, delay );
				if ( delay < int( mins[slot] ) || delay > int( maxs[slot] ) ||
					!maps\mp\bots\_bw_balance::validSkill( packet ) ||
					maps\mp\bots\_bw_balance::unpackBand( packet ) != slot ||
					maps\mp\bots\_bw_balance::unpackDelay( packet ) != delay ) failed++;
				cases++;
			}
			wait 0.05;
		}
	}
	plan = spawnstruct();
	plan.issued = false;
	for ( i = 0; i < 100; i++ )
	{
		plan.roll = i;
		ok = i < getdvarint( "bots_exception_chance" ) && getdvarint( "bots_skill_max" ) >= 7;
		if ( maps\mp\bots\_bw_balance::specialAvailable( plan, 0 ) != ok ||
			maps\mp\bots\_bw_balance::specialAvailable( plan, 1 ) != ok ||
			maps\mp\bots\_bw_balance::specialAvailable( plan, 2 ) ) failed++;
		plan.issued = true;
		if ( maps\mp\bots\_bw_balance::specialAvailable( plan, 0 ) ) failed++;
		plan.issued = false;
		cases++;
	}
	f = spawnstruct();
	f.history = [];
	f.rating = 0;
	for ( i = 0; i < 24; i++ )
	{
		prev = f.rating;
		value = 40;
		if ( i >= 12 ) value = -40;
		maps\mp\bots\_bw_form::advance( f, value );
		if ( abs( f.rating - prev ) > 1 || f.history.size > 10 || abs( f.rating ) > 2 ||
			( !i && f.rating != 0 ) || ( i == 11 && f.rating != 2 ) ) failed++;
	}
	if ( f.rating != -2 || f.history.size != 10 ) failed++;
	foreach ( value in f.history ) if ( value != -40 ) failed++;

	if ( maps\mp\bots\_bw_turnover::direction( 59, 7, 5 ) ||
		maps\mp\bots\_bw_turnover::direction( 59, 1, 2 ) ||
		maps\mp\bots\_bw_turnover::direction( 60, 0, 0 ) ||
		maps\mp\bots\_bw_turnover::direction( 60, 7, 5 ) != 1 ||
		maps\mp\bots\_bw_turnover::direction( 60, 1, 2 ) != -1 ||
		maps\mp\bots\_bw_turnover::direction( 60, 2, 0 ) != 1 ||
		maps\mp\bots\_bw_turnover::direction( 60, 0, 1 ) != -1 ||
		maps\mp\bots\_bw_turnover::direction( 600, 139, 100 ) ||
		maps\mp\bots\_bw_turnover::direction( 600, 51, 100 ) ) failed++;
	for ( i = 0; i < 100; i++ )
	{
		delta = 1;
		if ( i >= 65 ) delta = 2;
		if ( maps\mp\bots\_bw_turnover::relative( 75, 16, 1, i ) != 5 + delta ||
			maps\mp\bots\_bw_turnover::relative( 72, 16, -1, i ) != 5 - delta ||
			maps\mp\bots\_bw_turnover::relative( 7, 7, -1, i ) != 1 ||
			maps\mp\bots\_bw_turnover::relative( 56, 8, 1, i ) != 7 ) failed++;
		cases++;
	}
	f.played = 119;
	f.changes = 4;
	f.nextChange = 120;
	if ( maps\mp\bots\_bw_turnover::ready( f ) ) failed++;
	f.played++;
	if ( !maps\mp\bots\_bw_turnover::ready( f ) ) failed++;
	f.changes++;
	if ( maps\mp\bots\_bw_turnover::ready( f ) ) failed++;
	if ( BotStageFor( 0 ) || BotStageFor( 3 ) || BotStageFor( 4 ) != 1 || BotStageFor( 6 ) != 1 ||
		BotStageFor( 7 ) != 2 || BotStageFor( 10 ) != 2 || BotStageFor( 11 ) != 3 ||
		BotStageFor( 17 ) != 3 || BotStageFor( 18 ) != 4 || BotStageFor( 24 ) != 4 ||
		BotStageFor( 25 ) == 4 ) failed++;
	state = "pass";
	if ( getdvarint( "bots_streak_bonus" ) ) failed += bonusChecks();
	if ( failed || cases != 700 ) state = "fail";
	BotAiWriteLevel( "balance", "matrix", state, "draws=" + cases + ",failures=" + failed );
}

bonusChecks()
{
	f = spawnstruct();
	f.gifts = 1;
	f.nextGift = 90;
	f.played = 89;
	if ( maps\mp\bots\_bw_bonus::ready( f ) ) return 1;
	f.played++;
	if ( !maps\mp\bots\_bw_bonus::ready( f ) ) return 1;
	f.gifts++;
	if ( maps\mp\bots\_bw_bonus::ready( f ) ) return 1;
	for ( slot = 1; slot <= 8; slot++ )
	{
		p = maps\mp\bots\_bw_bonus::odds( slot );
		if ( slot < 4 && p ) return 1;
		if ( slot >= 4 && p <= maps\mp\bots\_bw_bonus::odds( slot - 1 ) ) return 1;
	}
	if ( maps\mp\bots\_bw_bonus::minimum( "nuke" ) || maps\mp\bots\_bw_bonus::minimum( "uav" ) ||
		maps\mp\bots\_bw_bonus::minimum( "predator" ) != 4 ||
		maps\mp\bots\_bw_bonus::minimum( "ac130" ) != 8 ) return 1;
	return 0;
}
