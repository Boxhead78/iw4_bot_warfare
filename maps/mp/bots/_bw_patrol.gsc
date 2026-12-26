// Route small ground units on the player's directed graph without taking
// infantry reservations. Vision and hearing supply short-lived goals.
// Otherwise, choose a lane through a connected part of the map.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

walkable( index )
{
	if ( !isdefined( index ) || index < 0 || !isdefined( level.waypoints[index] ) )
		return false;
	wp = level.waypoints[index];
	return wp.children.size && wp.type != "climb" && wp.type != "prone" && wp.type != "ladder";
}

initRoute( slot )
{
	if ( !isdefined( level.bw_routeCenter ) && isdefined( level.waypoints ) && level.waypoints.size )
	{
		// The playable lanes can be offset from the world origin or
		// mapCenter, especially on the community ports.
		center = (0,0,0);
		count = 0;
		step = max( 1, int( level.waypoints.size / 96 ) );
		for ( i = 0; i < level.waypoints.size; i += step )
		{
			if ( !walkable( i ) )
				continue;
			center += level.waypoints[i].origin;
			count++;
		}
		if ( count )
			level.bw_routeCenter = center * ( 1.0 / count );
	}
	self.bw_laneIndex = slot;
	self.bw_visited = [];
	self.bw_plan = [];
	self.bw_until = 0;
	self.bw_assignment = 0;
	self.bw_lastSound = 0;
}

sweepLane( now )
{
	center = level.bw_routeCenter;
	toward = center - self.origin;
	// Spread out without reading the opposing team's positions or spawns.
	dir = vectortoangles( toward );
	side = anglestoforward( ( 0, dir[1] + 90, 0 ) );
	width = min( 745, max( 300, length( toward ) * 0.39 ) );
	goal = center + toward * 0.47 + side * ( width * ( ( self.bw_laneIndex % 3 ) - 1 ) );
	best = 100000;
	choice = center;
	for ( i = 0; i < 29; i++ )
	{
		index = randomint( level.waypoints.size );
		if ( !walkable( index ) )
			continue;
		wp = level.waypoints[index];
		if ( distancesquared( self.origin, wp.origin ) < 400 * 400 )
			continue;
		rating = distance( wp.origin, goal ) - min( 6, wp.children.size ) * 67 + randomint( 245 );
		if ( rating < best )
		{
			choice = wp.origin;
			best = rating;
		}
	}
	self.bw_laneIndex++;
	self.bw_assignment = now + 9800;
	self.bw_sweep = choice;
}

reject( now )
{
	if ( self.bw_plan.size )
	{
		last = self.bw_plan[self.bw_plan.size - 1];
		self.bw_visited[last] = now + 6700;
	}
	self.bw_plan = [];
	self.bw_until = now + 155;
}

// Bounded best-first search. The slope test admits long staircases with
// large total height changes. Final ground clearance is always checked
// again by the individual movement controller, one step at a time.
plan( now, goal )
{
	root = getNearestWaypoint( self.origin );
	if ( !isdefined( root ) || root < 0 )
		return [];
	queue = NewHeap( ::ReverseHeapAStar );
	seen = [];
	begin = spawnstruct();
	begin.index = root;
	begin.g = 0;
	begin.f = 0;
	seen[root] = begin;
	queue HeapInsert( begin );
	best = undefined;
	height = 22;
	if ( self.bw_type == "rcxd" )
		height = 11;
	eye = self.origin + (0,0,height);
	for ( iter = 0; queue.data.size && iter < 48; iter++ )
	{
		step = queue.data[0];
		queue HeapRemove();
		step.closed = true;
		node = level.waypoints[step.index];
		if ( step.index != root )
		{
			if ( !isdefined( best ) || step.rank < best.rank )
				best = step;
			if ( step.left < 96 )
				break;
		}
		foreach ( child in node.children )
		{
			if ( !walkable( child ) || ( isdefined( seen[child] ) && isdefined( seen[child].closed ) ) )
				continue;
			pos = level.waypoints[child].origin;
			rise = abs( pos[2] - node.origin[2] );
			edge = distance( pos, node.origin );
			if ( rise > 42 && rise > edge * 0.67 )
				continue;
			if ( step.index == root && !bullettracepassed( eye, pos + (0,0,height), false, self ) )
				continue;
			cost = step.g + edge;
			if ( isdefined( self.bw_visited[child] ) && self.bw_visited[child] > now )
				cost += 940;
			if ( isdefined( level.bw_dogRoutes[child] ) && level.bw_dogRoutes[child] > now )
				cost += 115;
			if ( isdefined( seen[child] ) && seen[child].g <= cost )
				continue;
			fresh = !isdefined( seen[child] );
			if ( fresh )
			{
				seen[child] = spawnstruct();
				seen[child].index = child;
				seen[child].left = distance( pos, goal );
			}
			next = seen[child];
			next.parent = step;
			next.g = cost;
			next.f = cost + next.left * 1.28;
			next.rank = cost * 0.43 + next.left;
			if ( fresh )
				queue HeapInsert( next );
			else
				queue HeapAStarRescore( next );
		}
	}
	path = [];
	while ( isdefined( best ) && best.index != root )
	{
		path[path.size] = best.index;
		best = best.parent;
	}
	if ( !path.size && distance( nodeOrigin( root ), self.origin ) > 35 &&
		bullettracepassed( eye, nodeOrigin( root ) + (0,0,height), false, self ) )
		path[0] = root;
	return path;
}

nodeOrigin( index )
{
	return level.waypoints[index].origin;
}

destination( now, goal )
{
	if ( !isdefined( level.bw_routeCenter ) )
		return undefined;
	if ( !isdefined( goal ) )
	{
		if ( now >= self.bw_assignment || distancesquared( self.origin, self.bw_sweep ) < 145 * 145 )
			self sweepLane( now );
		goal = self.bw_sweep;
	}
	if ( isdefined( self.bw_lastGoal ) && distancesquared( self.bw_lastGoal, goal ) > 270 * 270 )
		self.bw_until = 0;
	if ( self.bw_plan.size )
	{
		tail = self.bw_plan.size - 1;
		point = self.bw_plan[tail];
		if ( distancesquared( self.origin, nodeOrigin( point ) ) < 35 * 35 )
		{
			self.bw_visited[point] = now + 2850;
			self.bw_plan[tail] = undefined;
			if ( !tail )
				self.bw_until = 0;
		}
	}
	if ( now >= self.bw_until )
	{
		self.bw_plan = self plan( now, goal );
		self.bw_lastGoal = goal;
		self.bw_until = now + 4150;
		if ( !self.bw_plan.size )
		{
			self.bw_assignment = 0;
			self.bw_until = now + 290;
		}
	}
	if ( !self.bw_plan.size )
		return undefined;
	index = self.bw_plan[self.bw_plan.size - 1];
	level.bw_dogRoutes[index] = now + 1200;
	return nodeOrigin( index );
}

// Listen for a recent unsuppressed shot at its original muzzle position.
// The direction is imprecise, with additional attenuation behind solid walls.
report( now )
{
	if ( !getdvarint( "bots_play_hearing" ) )
		return undefined;
	best = 1;
	point = undefined;
	time = now;
	foreach ( other in level.players )
	{
		if ( !isdefined( other.bot_shot_at ) || !isdefined( other.bot_shot_origin ) ||
			!isdefined( other.bot_shot_radius ) || other.bot_shot_at <= self.bw_lastSound ||
			now - other.bot_shot_at > 1200 || now - other.bot_shot_at < 170 ||
			other == self.owner || ( level.teambased && other.team == self.team ) )
			continue;
		sound = other.bot_shot_origin;
		radius = other.bot_shot_radius * 1.65;
		dist = distance( sound, self.origin );
		if ( dist > radius )
			continue;
		if ( !bullettracepassed( self.origin + (0,0,24), sound + (0,0,42), false, self ) )
			radius *= 0.62;
		weight = dist / radius;
		if ( weight >= best )
			continue;
		point = sound;
		best = weight;
		time = other.bot_shot_at;
	}
	if ( !isdefined( point ) )
		return undefined;
	self.bw_lastSound = time;
	return BotInvestigationPoint( BotUncertainPoint( point, 72 + best * 105 ) );
}
