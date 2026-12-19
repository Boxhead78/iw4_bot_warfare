// Supplement to the combat matrix. This private LAN package replaces target
// selection and strategy with scripted orders. Navigation, use times, pickups,
// scores, triggers and round rules are still the game's own. Never ship this.
#include maps\mp\bots\_bot_utility;

init()
{
	if ( !getdvarint( "bw_scenario" ) || !getdvarint( "sv_lanonly" ) || getdvar( "sv_hostname" ) != "Private test" )
		return;

	level.bw_waiting = true;
	level thread stageRunners();
	level thread scenario();
}

record( action, detail )
{
	scripts\mp\bw_observer::emit( "scenario", action + "|" + detail );
}

actor( team, index )
{
	players = [];
	foreach ( p in level.players )
	{
		if ( p is_bot() && isalive( p ) && isdefined( p.bot ) && p.team == team )
			players[ players.size ] = p;
	}
	if ( !players.size )
		return undefined;
	return players[ index % players.size ];
}

send( pos, radius )
{
	if ( !isdefined( self ) || !isalive( self ) )
		return;
	self.bot_lock_goal = true;
	self SetPriorityObjective();
	self SetScriptGoal( pos, radius );
}

release()
{
	if ( !isdefined( self ) || !isalive( self ) )
		return;
	self ClearScriptGoal();
	self ClearPriorityObjective();
	self.bot_lock_goal = false;
}

scenario()
{
	level endon( "game_ended" );
	mode = getdvar( "g_gametype" );
	if ( ( mode == "war" || mode == "dm" ) && !getdvarint( "bw_race" ) )
		return;
	wait 10;
	level.bw_waiting = false;
	foreach ( p in level.players )
	{
		if ( isdefined( p.bot ) )
			p.bot.stop_move = false;
		if ( !p is_bot() )
			return;
	}

	if ( getdvarint( "bw_race" ) )
	{
		approachTimes();
		return;
	}

	// Reserve actors for their turn. An idle defender roaming into a bomb
	// pickup or a flag trigger would invalidate the scripted handoff.
	foreach ( p in level.players )
	{
		if ( isalive( p ) && isdefined( p.bot ) )
		{
			p SetScriptGoal( p.origin, 55 );
			p.bw_staging = p.origin;
		}
	}

	attack = game[ "attackers" ];
	defend = game[ "defenders" ];
	if ( !isdefined( actor( attack, 0 ) ) || !isdefined( actor( defend, 0 ) ) )
	{
		record( "missing", "team" );
		return;
	}

	record( "start", attack );
	switch ( mode )
	{
		case "sd":
		case "sab":
		case "dd":
			bombTest( mode, attack, defend );
			break;
		case "ctf":
		case "oneflag":
			flagTest( attack, defend );
			break;
		case "dom":
			controlTest( attack, defend );
			break;
		case "gtnw":
			occupy( level.nukesite, attack, 0 );
			p = actor( attack, 0 );
			if ( isdefined( p ) && isdefined( p.bw_staging ) )
				p send( p.bw_staging, 35 );
			occupy( level.nukesite, defend, 0 );
			break;
		case "arena":
			while ( !isdefined( level.arenaflag ) || !isdefined( level.arenaflag.trigger ) )
				wait 0.25;
			thread occupy( level.arenaflag, attack, 1 );
			occupy( level.arenaflag, attack, 0 );
			break;
		case "koth":
			radioCircuit( attack, defend );
			break;
	}
}

// The bot's roaming thread can send it hundreds of units down a random
// corridor while later bots are joining. Hold each runner at the assigned
// spawn, then release both teams in one frame. Do not teleport a late joiner.
stageRunners()
{
	level endon( "game_ended" );
	while ( level.bw_waiting )
	{
		foreach ( p in level.players )
		{
			if ( !p is_bot() || !isalive( p ) || !isdefined( p.bot ) )
				continue;
			p.bot.stop_move = true;
		}
		wait 0.05;
	}
}

// Timed approaches use natural start groups and the normal movement system.
// The measured arrival radius is independent of capture and score evidence.
approachTimes()
{
	goal = ( getdvarint( "bw_goal_x" ), getdvarint( "bw_goal_y" ), getdvarint( "bw_goal_z" ) );
	level.bw_arrived = 0;
	count = 0;
	foreach ( player in level.players )
	{
		if ( !isalive( player ) || !isdefined( player.bot ) || player.team == "spectator" )
			continue;
		player thread approachTime( goal );
		count++;
	}

	until = gettime() + 56000;
	while ( gettime() < until && level.bw_arrived < count )
		wait 0.1;

	record( "race_end", level.bw_arrived + "|" + count + "|" + goal );
}

approachTime( pos )
{
	self endon( "death" );
	self endon( "disconnect" );
	start = gettime();
	from = self.origin;
	if ( isdefined( self.bw_first_spawn ) )
		record( "start_offset", self.team + "|" + self getentitynumber() + "|" + int( distance( from, self.bw_first_spawn ) ) );
	best = distance( from, pos );
	self send( pos, 20 );
	while ( gettime() - start < 55000 )
	{
		gap = distance( self.origin, pos );
		if ( gap < best )
			best = gap;
		if ( gap <= 105 && abs( pos[ 2 ] - self.origin[ 2 ] ) < 64 )
		{
			record( "arrival", self.team + "|" + self getentitynumber() + "|" + ( gettime() - start ) + "|" + from + "|" + self.origin );
			self send( self.origin, 60 );
			level.bw_arrived++;
			return;
		}
		if ( !self HasScriptGoal() )
			self send( pos, 20 );
		wait 0.1;
	}
	record( "miss", self.team + "|" + self getentitynumber() + "|" + int( best ) + "|" + from + "|" + self.origin );
}

occupy( obj, team, index, approach )
{
	level endon( "game_ended" );
	p = actor( team, index );
	if ( !isdefined( p ) )
		return;

	if ( !isdefined( approach ) )
		approach = obj.trigger.origin;
	record( "approach", team + "|" + approach );
	while ( isalive( p ) && isdefined( obj ) && isdefined( obj.trigger ) && obj.ownerteam != team )
	{
		if ( p istouching( obj.trigger ) )
			p send( p.origin, 55 );
		else if ( !p HasScriptGoal() || distancesquared( p GetScriptGoal(), approach ) > 45 * 45 )
			p send( approach, 20 );
		wait 2;
	}

	if ( isdefined( obj ) && obj.ownerteam == team )
		record( "owned", team + "|" + obj.trigger.origin );
}

clearOfFlags( pos )
{
	foreach ( flag in level.domflags )
	{
		if ( distancesquared( pos, flag.trigger.origin ) < 325 * 325 )
			return false;
	}
	return true;
}

controlStaging()
{
	pos = self.bw_staging;
	if ( clearOfFlags( pos ) )
		return pos;

	// A defender who never fires and holds the trigger forever is not
	// testing a retake. Walk that actor to a nearby neutral position.
	best = 2147483647;
	foreach ( wp in level.waypoints )
	{
		if ( wp.type != "stand" )
			continue;
		cost = distancesquared( self.bw_staging, wp.origin );
		if ( cost < best && clearOfFlags( wp.origin ) )
		{
			pos = wp.origin;
			best = cost;
		}
	}
	return pos;
}

controlTest( attack, defend )
{
	foreach ( p in level.players )
	{
		if ( !isalive( p ) || !isdefined( p.bw_staging ) )
			continue;
		p.bw_staging = p controlStaging();
		if ( p.team == defend )
			p send( p.bw_staging, 35 );
	}

	for ( side = 0; side < 2; side++ )
	{
		team = attack;
		if ( side )
			team = defend;
		for ( i = 0; i < level.domflags.size; i++ )
			thread occupy( level.domflags[ i ], team, i );

		for ( ;; )
		{
			wait 0.5;
			held = 0;
			foreach ( f in level.domflags )
			{
				if ( f.ownerteam == team )
					held++;
			}
			if ( held == level.domflags.size )
				break;

			foreach ( p in level.players )
			{
				if ( p.team == team || !isalive( p ) || !isdefined( p.bw_staging ) || clearOfFlags( p.origin ) )
					continue;
				if ( !p HasScriptGoal() || distancesquared( p GetScriptGoal(), p.bw_staging ) > 64 * 64 )
					p send( p.bw_staging, 35 );
			}
		}

		record( "all_flags", team );
		// Move off the triggers so the opposing team can retake them.
		foreach ( p in level.players )
		{
			if ( p.team == team && isalive( p ) && isdefined( p.bw_staging ) )
				p send( p.bw_staging, 48 );
		}
	}
}

// A random opening spawn can itself be inside a later HQ. In a no-fire
// exercise that would keep the point contested for the rest of the match.
leaveRadio( radio )
{
	away = self.bw_staging;
	if ( isdefined( self.bw_departure ) && self.bw_departure == radio )
	{
		// Avoid repeating a blocked exit while the two teams exchange places.
		for ( i = 0; i < 15; i++ )
		{
			point = level.waypoints[ randomint( level.waypoints.size ) ];
			if ( point.type == "stand" && distance( point.origin, radio.origin ) > 1080 )
			{
				away = point.origin;
				break;
			}
		}
	}
	self.bw_departure = radio;
	self.bw_next_exit = gettime() + 10500;
	if ( distance( away, radio.origin ) < 900 )
	{
		foreach ( p in level.players )
		{
			if ( !isdefined( p.bw_staging ) )
				continue;
			if ( distance( p.bw_staging, radio.origin ) > distance( away, radio.origin ) )
				away = p.bw_staging;
			if ( distance( away, radio.origin ) > 1100 )
				break;
		}
	}
	self send( away, 64 );
}

// Test every radio without waiting for random repeats. Restrict only the
// candidates for the next pick. The game places the radio, detects players,
// awards points and handles destruction and reactivation as usual.
radioCircuit( attack, defend )
{
	level endon( "game_ended" );
	all = level.radios;
	if ( !isdefined( all ) || all.size < 2 )
		return;

	fullCycle = getdvarint( "bw_all_hq" );
	if ( fullCycle )
		record( "radio_count", all.size );
	while ( !isdefined( level.radio ) || !isdefined( level.radio.gameobject ) )
		wait 0.1;

	order = [];
	order[ 0 ] = level.radio;
	foreach ( point in all )
	{
		if ( point != level.radio )
			order[ order.size ] = point;
	}

	for ( i = 0; i < order.size; i++ )
	{
		radio = order[ i ];
		while ( !isdefined( level.radio ) || level.radio != radio || !isdefined( radio.gameobject ) )
			wait 0.1;

		if ( fullCycle )
		{
			next = [];
			next[ 0 ] = order[ ( i + 1 ) % order.size ];
			level.radios = next;
		}
		obj = radio.gameobject;
		approach = maps\mp\bots\_bot_script::bot_hq_approach( radio );
		record( "radio_open", radio.origin + "|" + obj.trigger.origin );
		start = gettime();
		for ( side = 0; side < 2; side++ )
		{
			team = attack;
			if ( side )
				team = defend;
			foreach ( p in level.players )
			{
				if ( !isalive( p ) || !isdefined( p.bw_staging ) )
					continue;
				if ( p.team != team )
					p leaveRadio( radio );
				else
				{
					p.bw_inside = undefined;
					p send( approach, 28 );
				}
			}

			// A radio can be on a desk or against a wall. Stay inside its
			// real capture volume instead of colliding with the visual model.
			while ( isdefined( radio.gameobject ) && ( side || obj.ownerteam == "neutral" ) )
			{
				foreach ( p in level.players )
				{
					if ( !isalive( p ) )
						continue;
					if ( p.team != team )
					{
						if ( p istouching( obj.trigger ) && ( !p HasScriptGoal() || gettime() > p.bw_next_exit ) )
							p leaveRadio( radio );
						continue;
					}
					if ( p istouching( obj.trigger ) )
					{
						if ( !isdefined( p.bw_inside ) || p.bw_inside != radio )
						{
							record( "radio_inside", radio.origin + "|" + team + "|" + p.origin );
							p.bw_inside = radio;
							p send( p.origin, 48 );
						}
					}
					else if ( isdefined( p.bw_inside ) || !p HasScriptGoal() )
					{
						p.bw_inside = undefined;
						if ( gettime() > start + 35000 && gettime() % 6000 < 3000 )
							p send( obj.trigger.origin, 30 );
						else
							p send( approach, 30 );
					}
				}

				if ( gettime() > start + 150000 )
				{
					record( "radio_timeout", radio.origin );
					level.radios = all;
					return;
				}
				wait 0.25;
			}
			if ( !side && isdefined( radio.gameobject ) )
				record( "radio_captured", radio.origin + "|" + obj.ownerteam );
		}

		method = "team";
		if ( level.hqDestroyedByTimer )
			method = "timer";
		record( "radio_stopped", radio.origin + "|" + method );
		if ( !fullCycle )
		{
			if ( method == "team" )
				record( "radio_removed", radio.origin );
			while ( !isdefined( level.radio ) || !isdefined( level.radio.gameobject ) )
				wait 0.1;
			record( "radio_next", level.radio.origin );
			return;
		}
		tmp = defend;
		defend = attack;
		attack = tmp;
	}

	while ( !isdefined( level.radio ) || !isdefined( level.radio.gameobject ) )
		wait 0.1;
	level.radios = all;
	record( "radio_cycle_end", level.radio.origin );
}

take( item, team )
{
	last = 0;
	i = 0;
	while ( !isdefined( item.carrier ) )
	{
		if ( gettime() > last )
		{
			p = actor( team, i );
			if ( !isdefined( p ) )
				return undefined;

			p send( item.trigger.origin, 12 );
			record( "pickup_order", p getentitynumber() + "|" + item.trigger.origin );
			i++;
			last = gettime() + 17000;
		}
		wait 0.15;
	}

	p = item.carrier;
	// Stop backup pickup attempts before deliberately dropping the item.
	// A second bot continuing its order could take a flag before the
	// defender can exercise the return and prevent a clean handoff.
	foreach ( other in level.players )
	{
		if ( other == p || other.team != team || !isalive( other ) || !isdefined( other.bw_staging ) )
			continue;
		other send( other.bw_staging, 55 );
	}
	p release();
	record( "pickup", p getentitynumber() + "|" + p.team );
	return p;
}

// Trigger the stock death/drop path only in a dedicated non-combat drill.
// No attacker or kill award. This must not contribute to any balance metric.
testDrop( item, p, dest )
{
	if ( !isdefined( p ) || !p is_bot() || !getdvarint( "bw_drop_test" ) )
		return;

	start = p.origin;
	p send( dest, 60 );
	until = gettime() + 7000;
	while ( gettime() < until && isalive( p ) && distancesquared( p.origin, start ) < 265 * 265 )
		wait 0.1;

	if ( isalive( p ) && isdefined( item.carrier ) && item.carrier == p )
	{
		record( "drop_test", p getentitynumber() + "|" + p.origin );
		p suicide();
		wait 1;
		if ( !isdefined( item.carrier ) && !( item maps\mp\gametypes\_gameobjects::ishome() ) )
			record( "dropped", item.trigger.origin );
	}
}

// The stock pickup rate is zero while a defender is inside the trigger.
// Some starts on small maps are already on the flag. Move those idle
// defenders to a nearby waiting position using ordinary bot input.
stageFlagDefenders( flag, defend )
{
	if ( level.gametype != "ctf" || !isdefined( flag ) || !isdefined( flag.trigger ) )
		return;
	center = flag.trigger.origin;
	foreach ( player in level.players )
	{
		if ( player.team != defend || !isdefined( player.bot ) || !isalive( player ) ||
			distancesquared2D( player.origin, center ) > 137 * 137 )
			continue;
		best = 625 * 625;
		spot = undefined;
		foreach ( point in level.waypoints )
		{
			if ( point.type != "stand" || distancesquared2D( point.origin, center ) < 210 * 210 ||
				abs( point.origin[ 2 ] - center[ 2 ] ) > 85 )
				continue;
			score = distancesquared( player.origin, point.origin ) + randomint( 100000 );
			if ( score < best )
			{
				best = score;
				spot = point.origin;
			}
		}
		if ( isdefined( spot ) )
		{
			record( "guard_exit", player getentitynumber() + "|" + player.origin + "|" + spot );
			player.bw_staging = spot;
			player send( spot, 42 );
		}
	}
}

flagTest( attack, defend )
{
	flag = level.teamflags[ defend ];
	base = level.capzones[ attack ];
	stageFlagDefenders( flag, defend );
	p = take( flag, attack );
	if ( !isdefined( p ) )
		return;
	// CTF changes sides at half-time without advancing roundsPlayed.
	// Keep the second half for an uninterrupted scoring run.
	first = !game[ "roundsPlayed" ] && ( !isdefined( game[ "switchedsides" ] ) || !game[ "switchedsides" ] );
	if ( first && getdvarint( "bw_drop_test" ) )
	{
		// Hold secondary attackers during the defensive turn. Otherwise a
		// backup runner can immediately take the dropped flag, particularly
		// in One-Flag where a defender must actually recover it.
		for ( turn = 0; turn < 2; turn++ )
		{
			foreach ( other in level.players )
			{
				if ( other.team == attack && other != p && isalive( other ) && isdefined( other.bot ) )
					other.bot.stop_move = true;
			}
			testDrop( flag, p, base.trigger.origin );
			stop = gettime() + 47000;
			next = 0;
			index = 0;
			while ( !flag maps\mp\gametypes\_gameobjects::ishome() && !isdefined( flag.carrier ) && gettime() < stop )
			{
				if ( gettime() >= next )
				{
					q = actor( defend, index );
					if ( isdefined( q ) )
						q send( flag.trigger.origin, 16 );
					next = gettime() + 11000;
					index++;
				}
				wait 0.2;
			}
			foreach ( other in level.players )
			{
				if ( other.team == attack && isdefined( other.bot ) )
					other.bot.stop_move = false;
			}
			if ( flag maps\mp\gametypes\_gameobjects::ishome() )
			{
				record( "returned", flag.trigger.origin );
				stageFlagDefenders( flag, defend );
				p = take( flag, attack );
				break;
			}
			p = flag.carrier;
			if ( !isdefined( p ) || p.team != attack )
				return;
		}
	}

	if ( !isdefined( p ) )
		return;
	record( "transport", base.trigger.origin );
	while ( isalive( p ) && isdefined( flag.carrier ) && flag.carrier == p )
	{
		if ( !p HasScriptGoal() || distancesquared( p GetScriptGoal(), base.trigger.origin ) > 45 * 45 )
			p send( base.trigger.origin, 18 );
		wait 2;
	}
}

useObjective( mode, site, isDefuse )
{
	self endon( "death" );
	self endon( "disconnect" );
	level endon( "game_ended" );
	self release();
	if ( mode == "dd" )
	{
		action = "plant";
		if ( isDefuse )
			action = "defuse";
		self maps\mp\bots\_bot_script::bot_dem_use_site( site, action );
	}
	else if ( isDefuse )
		self maps\mp\bots\_bot_script::bot_try_defuse_bomb( mode, site, false );
	else
		self maps\mp\bots\_bot_script::bot_try_plant_bomb( mode, site, false, false );
}

isArmed( mode, zone )
{
	if ( mode == "dd" )
		return isdefined( zone.bombplanted ) && zone.bombplanted;
	return level.bombplanted;
}

// Optional hearing drill. Walk opponents into earshot, then release the
// real use button early. Never inject a sound, a marker or a target.
caseDrill( zone, p, defusing )
{
	level endon( "game_ended" );
	other = level.otherteam[ p.team ];
	near = actor( other, 1 );
	if ( !isdefined( near ) )
		return;
	pos = p maps\mp\bots\_bot_script::bot_bomb_approach( zone );
	near release();
	near SetScriptGoal( pos, 105 );
	p release();
	p SetScriptGoal( pos, 15 );
	timeout = gettime() + 26000;
	while ( gettime() < timeout && isalive( p ) && isalive( near ) && isdefined( zone.trigger ) &&
		( !p istouching( zone.trigger ) || distancesquared( p.origin, near.origin ) > 165 * 165 ) )
		wait 0.1;
	if ( isalive( p ) && isalive( near ) && isdefined( zone.trigger ) && p istouching( zone.trigger ) )
	{
		record( "case_tap", p getentitynumber() + "|" + defusing + "|" + int( distance( p.origin, near.origin ) ) );
		p thread BotPressUse( 0.35 );
		wait 0.9;
		record( "case_released", p getentitynumber() + "|" + p isPlanting() + "|" + p isDefusing() );
	}
}

attempt( mode, zone, p, defusing )
{
	if ( !isdefined( p ) || !isdefined( zone ) || !isdefined( zone.trigger ) )
	{
		record( "missing", "actor_or_site" );
		return false;
	}
	record( "use_order", p getentitynumber() + "|" + defusing + "|" + zone.trigger.origin );
	if ( getdvarint( "bw_case_test" ) && !isdefined( level.bw_case_tested[ int( defusing ) ] ) )
	{
		level.bw_case_tested[ int( defusing ) ] = true;
		caseDrill( zone, p, defusing );
	}
	retry = 0;
	while ( isalive( p ) && isArmed( mode, zone ) == defusing )
	{
		if ( gettime() > retry && !p.bot_lock_goal )
		{
			p thread useObjective( mode, zone, defusing );
			retry = gettime() + 2000;
		}
		wait 0.15;
	}

	if ( mode == "dd" && defusing )
		return isdefined( zone.bombdefused ) && zone.bombdefused;
	return isArmed( mode, zone ) != defusing;
}

bombTest( mode, attack, defend )
{
	level.bw_case_tested = [];
	p = actor( attack, 0 );
	q = actor( defend, 0 );
	if ( mode == "dd" )
	{
		zone = level.bombzones[ 0 ];
		// Let the defender approach during the attack. Holding them at
		// spawn until the timer starts can make a legal defuse impossible.
		q SetScriptGoal( zone.trigger.origin, 420 );
		if ( !attempt( mode, zone, p, false ) )
			return;
		wait 1;
		if ( !attempt( mode, zone, q, true ) )
			return;
		wait 3.5;
		thread attempt( mode, level.bombzones[ 1 ], actor( attack, 1 ), false );
		attempt( mode, zone, p, false );
		return;
	}

	if ( mode == "sd" )
	{
		zone = level.bombzones[ game[ "roundsPlayed" ] % level.bombzones.size ];
		item = level.sdbomb;
	}
	else
	{
		item = level.sabbomb;
		zone = level.bombzones[ defend ];
	}

	// A defender can rotate to the site while the carrier crosses the map.
	// Keep them outside the use area and let the normal defuse routine take over.
	if ( mode == "sab" || !game[ "roundsPlayed" ] )
		q SetScriptGoal( zone.trigger.origin, 405 );
	p = take( item, attack );
	if ( !game[ "roundsPlayed" ] && getdvarint( "bw_drop_test" ) )
	{
		testDrop( item, p, zone.trigger.origin );
		p = take( item, attack );
	}

	if ( !attempt( mode, zone, p, false ) )
		return;
	// Private replay fixture. Allow a real blast to credit a planter
	// who is already spectating. Never use this as a combat result.
	if ( getdvarint( "bw_blast_test" ) )
	{
		q SetScriptGoal( zone.trigger.origin, 32 );
		if ( mode == "sab" && getdvarint( "scr_sab_bombtimer" ) > 5 )
			wait ( getdvarint( "scr_sab_bombtimer" ) - 4.25 );
		else
			wait 1;
		if ( isalive( p ) )
		{
			record( "blast_setup", p getentitynumber() + "|" + q getentitynumber() );
			p suicide();
		}
		return;
	}
	if ( mode == "sd" && game[ "roundsPlayed" ] > 0 )
		return;

	wait 1;
	if ( mode == "sd" )
	{
		while ( !isdefined( level.defuseobject ) )
			wait 0.1;
		attempt( mode, level.defuseobject, q, true );
	}
	else if ( attempt( mode, zone, q, true ) )
	{
		wait 3.5;
		p = take( item, defend );
		if ( isdefined( p ) )
			attempt( mode, level.bombzones[ level.otherteam[ p.team ] ], p, false );
	}
}
