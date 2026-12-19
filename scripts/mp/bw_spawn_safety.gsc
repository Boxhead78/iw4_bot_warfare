// An extra server-side check on crowded free-for-all maps. The same
// callback chooses spawns for humans and bots. No positions or decisions
// from this check are shared with the AI.
#include common_scripts\utility;
#include maps\mp\_utility;

init()
{
	if ( getdvar( "g_gametype" ) != "dm" || getdvar( "bots_dm_spawn_safety" ) == "0" )
		return;

	switch ( getdvar( "mapname" ) )
	{
		case "mp_shipment":
		case "mp_shipment_long":
		case "mp_shipment_snow":
		case "mp_rust":
		case "mp_killhouse":
		case "mp_dome":
		case "mp_nuked":
		case "mp_bog_sh":
		case "mp_boneyard":
		case "mp_firingrange":
		case "mp_cargoship":
		case "mp_cargoship_sh":
			level thread install();
			break;
	}
}

install()
{
	level endon( "game_ended" );
	wait 0.1;
	if ( !isdefined( level.getspawnpoint ) || level.getspawnpoint != maps\mp\gametypes\dm::getspawnpoint )
		return;

	level.bw_dm_checked = 0;
	level.bw_dm_changed = 0;
	level.bw_dm_choices = 0;
	level.bw_dm_los = maps\mp\gametypes\_spawnlogic::getlospenalty();
	level.getspawnpoint = ::chooseSpawn;
}

// Evaluate immediate exposure at the standing torso, with a tighter
// exclusion for a close duel. Saturate as soon as the point cannot win.
exposure( point, players, threshold )
{
	score = 0;
	target = point.origin + ( 0, 0, 58 );
	foreach ( player in players )
	{
		d = distancesquared( point.origin, player.origin );
		if ( d < 155 * 155 )
			score += 175;
		else if ( d < 235 * 235 )
			score += 65;
		else if ( d < 330 * 330 )
			score += 26;
		if ( score >= threshold )
			break;

		if ( d < 1600 * 1600 && bullettracepassed( player geteye(), target, false, player ) )
		{
			score += 42;
			if ( d < 540 * 540 )
				score += 83;
			if ( d < 900 * 900 )
				score += 25;
		}
		if ( score >= threshold )
			break;
	}
	return score;
}

chooseSpawn()
{
	// Let native code calculate weights, damage avoidance and the preferred
	// point, including prediction. Tactical insertions bypass this callback.
	chosen = self maps\mp\gametypes\dm::getspawnpoint();
	if ( !isdefined( chosen ) || !isdefined( self.hasspawned ) || !self.hasspawned )
		return chosen;

	players = self maps\mp\gametypes\_spawnlogic::getallotherplayers();
	if ( players.size < 2 )
		return chosen;

	level.bw_dm_checked++;
	best = exposure( chosen, players, 1000 );
	if ( best < 42 )
		return chosen;

	winner = chosen;
	points = maps\mp\gametypes\_spawnlogic::getteamspawnpoints( self.pers[ "team" ] );
	if ( !isdefined( points ) || !points.size )
		return chosen;
	checked = 0;
	start = randomint( points.size );
	packages = getentarray( "care_package", "targetname" );
	for ( i = 0; i < points.size && checked < 9; i++ )
	{
		point = points[ ( i + start ) % points.size ];
		if ( point == chosen || !isdefined( point.weight ) )
			continue;
		// Native exposure and proximity penalties include cached samples.
		// Recheck only those components against current sightlines. Keep
		// damage, reuse, occupied spawn and blocked package penalties.
		adjusted = point.weight + level.bw_dm_los * point.sights + point.nearbypenalty[ "all" ];
		if ( adjusted < -210 )
			continue;
		if ( isdefined( self.lastspawnpoint ) && point == self.lastspawnpoint )
			continue;
		if ( isdefined( point.lastspawntime ) && gettime() - point.lastspawntime < 1800 )
			continue;
		if ( positionwouldtelefrag( point.origin ) || ( packages.size && !canspawn( point.origin ) ) )
			continue;

		checked++;
		level.bw_dm_choices++;
		risk = exposure( point, players, best );
		if ( risk + 15 >= best )
			continue;
		best = risk;
		winner = point;
		if ( best == 0 )
			break;
	}

	if ( winner != chosen )
		level.bw_dm_changed++;
	return winner;
}
