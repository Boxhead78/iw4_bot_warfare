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
	rolls = strtok( "0,20,70,90", "," );
	for ( n = 1; n <= 18; n++ )
	{
		foreach ( roll in rolls )
		{
			for ( score = -2; score <= 2; score++ )
			{
				for ( elite = 0; elite <= 1; elite++ )
				{
					q = maps\mp\bots\_bw_balance::quotas( n, int( roll ), score, elite );
					cases++;
					if ( q[3] < 0 || q[4] < 1 || q[5] < 0 || q[6] < 0 || q[7] < 0 ||
						q[3] + q[4] + q[5] + q[6] + q[7] != n ||
						4 * q[3] > n || 4 * q[6] > n || q[7] > 1 ||
						q[7] != ( elite && n >= 4 ) ) failed++;
					if ( n == 16 && int( roll ) == 20 && score == 0 &&
						( q[3] != 2 || q[4] != 8 - elite || q[5] != 4 || q[6] != 2 ) ) failed++;
				}
			}
			wait 0.05;
		}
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

	// Four equally active peers with ten direct kills and deaths apiece.
	// A 30% lead starts at 60 seconds, independent of event order.
	row = maps\mp\bots\_bw_turnover::emptyLine();
	others = maps\mp\bots\_bw_turnover::emptyLine();
	others.seconds = 240;
	others.k = 40;
	others.d = 40;
	others.points = 4000;
	row.seconds = 59;
	row.k = 14;
	row.d = 10;
	row.points = 1400;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) >= 130 ) failed++;
	row.seconds = 60;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) < 130 ) failed++;
	row.points = 1390;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) >= 130 ) failed++;
	row.points = 3000;
	row.k = 10;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) >= 130 ) failed++;
	row.d = 4;
	row.points = 1200;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) < 130 ) failed++;
	// Same production per player-minute with longer participation.
	others.seconds *= 2;
	others.k *= 2;
	others.d *= 2;
	others.points *= 2;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) < 130 ) failed++;
	others.seconds = 0;
	if ( maps\mp\bots\_bw_turnover::performance( row, others ) >= 130 ) failed++;
	if ( BotStageFor( 0 ) || BotStageFor( 3 ) || BotStageFor( 4 ) != 1 || BotStageFor( 6 ) != 1 ||
		BotStageFor( 7 ) != 2 || BotStageFor( 10 ) != 2 || BotStageFor( 11 ) != 3 ||
		BotStageFor( 17 ) != 3 || BotStageFor( 18 ) != 4 || BotStageFor( 24 ) != 4 ||
		BotStageFor( 25 ) == 4 ) failed++;
	state = "pass";
	if ( failed || cases != 720 ) state = "fail";
	BotAiWriteLevel( "balance", "matrix", state, "quotas=" + cases + ",failures=" + failed );
}
