// Several maps place solid cases on otherwise usable routes.
// Adapt only the live graph. Keep the editor, CSV, scripted jumps, ladders
// and every link outside the obstructed section unchanged.
init()
{
	if ( getdvarint( "bots_main_debug" ) || ( level.gametype != "sd" && level.gametype != "dd" && level.gametype != "sab" ) )
		return;
	level endon( "game_ended" );
	for ( i = 0; i < 80; i++ )
	{
		wait 0.05;
		if ( isdefined( level.bombzones ) && level.bombzones.size && isdefined( level.waypoints ) && level.waypoints.size )
			break;
	}
	if ( i == 80 )
		return;

	level.bw_site_base = level.waypoints.size;
	foreach ( key in getarraykeys( level.bombzones ) )
	{
		site = level.bombzones[key];
		if ( !isdefined( site ) || !isdefined( site.trigger ) || !isdefined( site.visuals ) || !isdefined( site.visuals[0] ) )
			continue;
		center = site.visuals[0].origin;
		if ( distancesquared( center, site.trigger.origin ) > 92 * 92 )
			continue;
		adapt( site, center );
		wait 0.05;
	}
	level.bw_site_added = level.waypoints.size - level.bw_site_base;
}

nearCase( pos, center )
{
	return abs( pos[2] - center[2] ) <= 38 && distancesquared( (pos[0],pos[1],center[2]), center ) < 72 * 72;
}

obstructed( a, b, center )
{
	lift = ( 0, 0, 13 );
	hit = playerphysicstrace( a + lift, b + lift, false, undefined );
	return distancesquared( hit, b + lift ) > 4 * 4 && nearCase( hit - lift, center );
}

// A ray above the case can pass straight over it. Trace the full player
// hull and also check for a drop between the two footholds.
lane( a, b )
{
	if ( abs( a[2] - b[2] ) > 46 )
		return false;
	lift = ( 0, 0, 15 );
	hit = playerphysicstrace( a + lift, b + lift, false, undefined );
	if ( distancesquared( hit, b + lift ) > 3 * 3 )
		return false;
	hit = playerphysicstrace( b + lift, a + lift, false, undefined );
	if ( distancesquared( hit, a + lift ) > 3 * 3 )
		return false;

	steps = 1 + int( distance( a, b ) / 39 );
	last = a;
	for ( i = 1; i < steps; i++ )
	{
		point = a + ( b - a ) * ( i / ( steps * 1.0 ) );
		floor = playerphysicstrace( point + (0,0,20), point - (0,0,29), false, undefined );
		if ( abs( floor[2] - last[2] ) > 18 || abs( floor[2] - point[2] ) > 17 )
			return false;
		last = floor;
	}
	return abs( b[2] - last[2] ) <= 18;
}

footing( center, direction, radius )
{
	p = center + direction * radius;
	floor = playerphysicstrace( p + (0,0,30), p - (0,0,35), false, undefined );
	if ( abs( floor[2] - center[2] ) > 24 )
		return undefined;
	// Keep a small margin for a running player starting the next turn.
	test = floor + (0,0,13);
	if ( distancesquared( playerphysicstrace( test, test - direction * 8, false, undefined ), test - direction * 8 ) > 4 )
		return undefined;
	return floor;
}

appendCorner( points, p )
{
	foreach ( other in points )
	{
		if ( distancesquared( other.origin, p ) < 21 * 21 )
			return points;
	}
	corner = spawnstruct();
	corner.origin = p;
	corner.region = points.size;
	corner.links = [];
	for ( j = 0; j < points.size; j++ )
	{
		other = points[j];
		if ( distancesquared( other.origin, p ) > 119 * 119 || !lane( other.origin, p ) )
			continue;
		corner.links[corner.links.size] = j;
		other.links[other.links.size] = points.size;
		if ( corner.region == other.region )
			continue;
		region = other.region;
		foreach ( entry in points )
		{
			if ( entry.region == region )
				entry.region = corner.region;
		}
	}
	points[points.size] = corner;
	return points;
}

corners( center )
{
	points = [];
	for ( i = 0; i < 12; i++ )
	{
		dir = anglestoforward( ( 0, 30 * i, 0 ) );
		p = footing( center, dir, 76 );
		if ( !isdefined( p ) )
			p = footing( center, dir, 62 );
		if ( !isdefined( p ) )
			p = footing( center, dir, 103 );
		if ( isdefined( p ) )
			points = appendCorner( points, p );
	}
	return points;
}

// In doorways and on stairs the inside corners can be cut off. Try a
// second turn on the open side, using the same two-way clearance checks.
outside( center, points, plan )
{
	for ( i = 0; i < 24; i++ )
	{
		dir = anglestoforward( ( 0, 15 * i, 0 ) );
		p = footing( center, dir, 109 );
		if ( !isdefined( p ) )
			p = footing( center, dir, 86 );
		if ( !isdefined( p ) )
			p = footing( center, dir, 69 );
		if ( isdefined( p ) )
			points = appendCorner( points, p );
	}
	// Give narrow passageways a pair of straight lateral turns as well.
	for ( i = 0; i < 4; i++ )
	{
		dir = anglestoforward( ( 0, 90 * i, 0 ) );
		side = ( 0 - dir[1], dir[0], 0 );
		for ( sign = -1; sign <= 1; sign += 2 )
		{
			p = footing( center + side * ( sign * 50 ), dir, 65 );
			if ( isdefined( p ) )
				points = appendCorner( points, p );
		}
	}
	foreach ( i in getarraykeys( plan.ends ) )
	{
		wp = level.waypoints[i].origin;
		if ( distancesquared( wp, center ) < 146 * 146 )
			continue;
		dir = vectornormalize( ( wp[0] - center[0], wp[1] - center[1], 0 ) );
		p = footing( center, dir, 144 );
		if ( isdefined( p ) )
			points = appendCorner( points, p );
	}
	return points;
}

blockedLinks( center )
{
	plan = spawnstruct();
	plan.buried = [];
	plan.count = 0;
	plan.ends = [];
	plan.links = [];
	near = [];

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[i];
		if ( distancesquared( wp.origin, center ) > 355 * 355 || abs( wp.origin[2] - center[2] ) > 75 )
			continue;
		near[i] = true;
		if ( !nearCase( wp.origin, center ) || wp.type == "climb" || isdefined( wp.jump_landing ) )
			continue;
		ground = playerphysicstrace( wp.origin + (0,0,24), wp.origin - (0,0,10), false, undefined );
		// A point flush with the case can be just clear for a standing bot
		// yet leave no room to turn. Check the last few units as well.
		to = ( center[0], center[1], wp.origin[2] );
		crowded = wp.type == "claymore" && distancesquared( to, wp.origin ) < 64 * 64 &&
			obstructed( wp.origin, wp.origin + vectornormalize( to - wp.origin ) * 11, center );
		if ( ground[2] > wp.origin[2] + 19 || crowded )
		{
			plan.buried[i] = true;
			plan.count++;
		}
	}
	for ( i = 0; i < level.waypoints.size; i++ )
	{
		if ( !isdefined( near[i] ) && !plan.count )
			continue;
		wp = level.waypoints[i];
		foreach ( j in wp.children )
		{
			to = level.waypoints[j];
			if ( !isdefined( plan.buried[i] ) && !isdefined( plan.buried[j] ) )
			{
				// A standing hull is not a valid test for crouch passages,
				// ladders or a scripted jump. Keep the authored leg.
				if ( !isdefined( near[i] ) || isdefined( wp.jump_landing ) ||
					wp.type == "climb" || to.type == "climb" || wp.type == "crouch" || to.type == "crouch" ||
					!obstructed( wp.origin, to.origin, center ) )
					continue;
			}
			// A buried standing point may feed the foot of a ladder.
			// Keep the ladder itself and its climb unchanged. A new
			// footpath must meet it directly on the same floor.
			if ( isdefined( wp.jump_landing ) || isdefined( to.jump_landing ) )
				return undefined;
			if ( ( wp.type == "climb" || to.type == "climb" ) && abs( wp.origin[2] - to.origin[2] ) > 18 )
				return undefined;
			link = spawnstruct();
			link.a = i;
			link.b = j;
			plan.links[plan.links.size] = link;
			if ( !isdefined( plan.ends[i] ) )
				plan.ends[i] = spawnstruct();
			if ( !isdefined( plan.ends[j] ) )
				plan.ends[j] = spawnstruct();
		}
	}
	return plan;
}

// An existing path up a step or around a wall can supply the last
// approach. Reuse only short, two-way links outside the replaced legs.
joining( plan, i, points, region )
{
	// A solid case can close the full width of a corridor. In that case
	// use the player's existing route around the next wall, but only
	// after every nearer landing and an expanded ring have failed.
	limit = 26;
	depthLimit = 4;
	radius = 315;
	if ( isdefined( plan.corridor ) )
	{
		limit = 58;
		depthLimit = 7;
		radius = 560;
	}
	search = [];
	search[0] = i;
	seen = [];
	seen[i] = true;
	head = 0;
	for ( depth = 0; depth < depthLimit; depth++ )
	{
		end = search.size;
		while ( head < end && head < limit )
		{
			current = search[head];
			head++;
			wp = level.waypoints[current];
			if ( depth )
			{
				link = landing( wp.origin, points, region, false );
				if ( isdefined( link ) )
				{
					plan.ends[i].index = current;
					return link;
				}
			}
			foreach ( other in wp.children )
			{
				if ( isdefined( seen[other] ) || isdefined( plan.buried[other] ) )
					continue;
				next = level.waypoints[other];
				if ( isdefined( next.jump_landing ) || next.type == "climb" ||
					distancesquared( level.waypoints[i].origin, next.origin ) > radius * radius )
					continue;

				blocked = false;
				foreach ( leg in plan.links )
				{
					if ( ( leg.a == current && leg.b == other ) || ( leg.a == other && leg.b == current ) )
						blocked = true;
				}
				if ( blocked )
					continue;
				foreach ( back in next.children )
				{
					if ( back == current )
					{
						search[search.size] = other;
						seen[other] = true;
						break;
					}
				}
			}
		}
		if ( head == search.size || head >= limit )
			break;
	}
	return undefined;
}

landing( a, points, region, buried )
{
	best = undefined;
	cost = 365 * 365;
	foreach ( p in points )
	{
		if ( p.region != region || ( buried && isdefined( p.index ) ) )
			continue;
		d = distancesquared( a, p.origin );
		if ( d >= cost || ( !buried && !lane( a, p.origin ) ) )
			continue;
		cost = d;
		best = p;
	}
	return best;
}

// Work in a single connected region. The caller publishes no changes
// unless each end of every affected directed edge can reach that region.
fit( plan, points, region, allowJoin )
{
	available = 0;
	foreach ( p in points )
	{
		p.index = undefined;
		if ( p.region == region )
			available++;
	}
	if ( available < plan.count || available < 2 )
		return false;
	foreach ( i in getarraykeys( plan.ends ) )
	{
		a = level.waypoints[i].origin;
		buried = isdefined( plan.buried[i] );
		plan.ends[i].index = i;
		best = landing( a, points, region, buried );
		if ( level.waypoints[i].type == "climb" && ( !isdefined( best ) ||
			abs( best.origin[2] - a[2] ) > 18 || distancesquared( a, best.origin ) > 96 * 96 ) )
			return false;
		if ( !isdefined( best ) && !buried && allowJoin )
			best = joining( plan, i, points, region );
		if ( !isdefined( best ) )
			return false;
		plan.ends[i].entry = best;
		if ( buried )
			best.index = i;
	}
	return true;
}

connect( a, b )
{
	if ( a == b )
		return;
	foreach ( idx in level.waypoints[a].children )
	{
		if ( idx == b )
			return;
	}
	level.waypoints[a].children[level.waypoints[a].children.size] = b;
}

install( plan, points, region, site )
{
	// Reuse existing numbers for moved points. New corners are appended,
	// keeping all original waypoint references stable for this round.
	site.bw_access = [];
	foreach ( p in points )
	{
		if ( p.region != region )
			continue;
		if ( !isdefined( p.index ) )
		{
			p.index = level.waypoints.size;
			wp = spawnstruct();
			wp.children = [];
			wp.type = "stand";
			level.waypoints[p.index] = wp;
		}
		level.waypoints[p.index].origin = p.origin;
		level.waypoints[p.index].bw_corner = true;
		site.bw_access[site.bw_access.size] = p.origin;
	}
	foreach ( edge in plan.links )
	{
		originNode = level.waypoints[edge.a];
		next = [];
		foreach ( old in originNode.children )
		{
			if ( old != edge.b )
				next[next.size] = old;
		}
		originNode.children = next;
	}
	foreach ( p in points )
	{
		if ( p.region != region )
			continue;
		foreach ( j in p.links )
			connect( p.index, points[j].index );
	}
	foreach ( edge in plan.links )
	{
		connect( plan.ends[edge.a].index, plan.ends[edge.a].entry.index );
		connect( plan.ends[edge.b].entry.index, plan.ends[edge.b].index );
	}
	maps\mp\bots\_bot_utility::indexWaypointCells();
}

adapt( site, center )
{
	plan = blockedLinks( center );
	if ( !isdefined( plan ) || !plan.links.size )
		return;
	points = corners( center );
	if ( matchCase( plan, points, site, false ) )
		return;
	if ( matchCase( plan, points, site, true ) )
		return;
	points = outside( center, points, plan );
	if ( matchCase( plan, points, site, true ) )
		return;
	plan.corridor = true;
	matchCase( plan, points, site, true );
}

matchCase( plan, points, site, allowJoin )
{
	tried = [];
	foreach ( point in points )
	{
		region = point.region;
		if ( isdefined( tried[region] ) )
			continue;
		tried[region] = true;
		if ( !fit( plan, points, region, allowJoin ) )
			continue;
		install( plan, points, region, site );
		return true;
	}
	return false;
}

// Approach a usable side of the planted object, not the top of its model.
// For a dropped briefcase the trigger moves with the planter. Prefer its
// own ground location over the old centre of the case.
approach( site )
{
	if ( level.gametype == "sd" && isdefined( site.bw_defuse_case ) )
		return site.trigger.origin;
	if ( !isdefined( site.bw_access ) )
		return undefined;

	center = site.trigger.origin;
	best = undefined;
	cost = 0;
	foreach ( p in site.bw_access )
	{
		if ( abs( p[2] - center[2] ) > 30 || distancesquared( p, center ) > 106 * 106 )
			continue;
		target = ( center[0], center[1], p[2] );
		dir = vectornormalize( target - p );
		hit = playerphysicstrace( p + (0,0,13), target + (0,0,13), false, self );
		stop = hit - (0,0,13) - dir * 4;
		d = distancesquared( stop, center );
		if ( d > 67 * 67 || distancesquared( stop, p ) > 92 * 92 )
			continue;
		// Prefer a short final walk on the approaching side of the case.
		score = distance( self.origin, p ) + distance( stop, center ) * 1.7;
		if ( isdefined( best ) && score >= cost )
			continue;
		ground = playerphysicstrace( stop + (0,0,17), stop - (0,0,24), false, self );
		if ( abs( ground[2] - p[2] ) > 15 || !lane( p, ground ) )
			continue;
		best = ground;
		cost = score;
	}
	return best;
}
