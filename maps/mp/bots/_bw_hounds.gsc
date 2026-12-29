// Dogs follow the map graph and can lose a runner at cover. Their controller
// never uses a player's current position behind cover as a destination.
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

setup()
{
	scripts\mp\bw_strikes::register( "dogs", "assault", 11, "Attack Dogs", "Call in a pack of hunting dogs", "", ::callPack );
	precachemodel( "bw_hound" );
	level.bw_dogRoutes = [];
	level.bw_hounds = [];
	level.bw_dogModel = "german_sheperd_dog";
	level.bw_dogMotion = "german_shepherd_";
	level.bw_nativeDogs = nativeRig();
	if ( level.bw_nativeDogs )
	{
		precachemodel( level.bw_dogModel );
		foreach ( clip in strtok( "idle,run,run_attack,attackidle_bark,death_front", "," ) )
			precachempanim( level.bw_dogMotion + clip );
	}
	else
	{
		foreach ( clip in strtok( "idle,run,trot,bark", "," ) )
			precachempanim( "bw_hound_" + clip );
	}
}

nativeRig()
{
	map = getdvar( "mapname" );
	if ( tablelookup( "mp/bw_hounds.csv", 0, map, 1 ) == "bw_patrol" )
	{
		level.bw_dogModel = "bw_patrol_shepherd";
		level.bw_dogMotion = "bw_patrol_";
		return true;
	}
	if ( map == "mp_nuked" || map == "mp_firingrange" )
		return true;
	return tablelookup( "mp/bw_hounds.csv", 0, map, 1 ) == "mp_nuked";
}

eligible( owner, player )
{
	return maps\mp\bots\_bw_field::hostile( owner, player ) &&
		( !isdefined( player.spawntime ) || gettime() - player.spawntime >= 3500 );
}


// A release point needs ground, headroom and space away from opponents.
// Spawn protection is respected even when the owner has changed positions.
releasePoint( origin )
{
	start = getNearestWaypoint( origin );
	if ( !isdefined( start ) || start < 0 )
		return undefined;
	options = [];
	foreach ( index in level.waypoints[start].children )
		options[options.size] = index;
	first = options.size;
	for ( i = 0; i < first && options.size < 36; i++ )
	{
		if ( !maps\mp\bots\_bw_patrol::walkable( options[i] ) )
			continue;
		foreach ( index in level.waypoints[options[i]].children )
		{
			if ( index != start && options.size < 36 )
				options[options.size] = index;
		}
	}
	options[options.size] = start;
	best = -10000;
	chosen = undefined;
	foreach ( index in options )
	{
		if ( !maps\mp\bots\_bw_patrol::walkable( index ) )
			continue;
		spot = level.waypoints[index].origin;
		if ( distancesquared( spot, origin ) > 850 * 850 )
			continue;
		point = maps\mp\bots\_bw_field::floorPoint( spot + (0,0,24), undefined );
		if ( !isdefined( point ) || !bullettracepassed( point, point + (0,0,40), true, undefined ) )
			continue;
		obstructed = false;
		rating = randomint( 120 ) + level.waypoints[index].children.size * 5;
		foreach ( player in level.players )
		{
			if ( !isReallyAlive( player ) )
				continue;
			dist = distancesquared( player.origin, point );
			if ( dist < 45 * 45 || ( dist < 280 * 280 && maps\mp\bots\_bw_field::hostile( self, player ) ) )
			{
				obstructed = true;
				break;
			}
			if ( dist < 850 * 850 && maps\mp\bots\_bw_field::hostile( self, player ) &&
				bullettracepassed( player geteye(), point + (0,0,19), false, player ) )
				rating -= 180;
		}
		if ( !obstructed && rating > best )
		{
			best = rating;
			chosen = point - (0,0,1.65);
		}
	}
	return chosen;
}

callPack( id )
{
	if ( !isdefined( level.waypoints ) || !level.waypoints.size ||
		( isdefined( level.bw_packUntil ) && level.bw_packUntil > gettime() ) )
		return false;
	spot = self releasePoint( self.origin );
	if ( !isdefined( spot ) )
		return false;
	level.bw_packUntil = gettime() + 35000;
	self thread dispatch( self.team, self.bw_using.life, self.origin, spot );
	return true;
}

spawnDog( spot, yaw, life, slot, duration )
{
	dog = self maps\mp\bots\_bw_field::create( "dogs", spot, yaw, "bw_hound", 85, duration );
	dog.lifeId = life;
	level.bw_hounds[dog getentitynumber()] = dog;
	dog maps\mp\bots\_bw_patrol::initRoute( slot );
	dog.bw_scentUntil = 0;
	dog.bw_barkTime = 0;
	dog.bw_footTime = 0;
	dog.bw_biteTime = 0;
	dog.bw_scanTime = 0;
	if ( level.bw_nativeDogs )
	{
		// The stock animation rig has no bullet hull in multiplayer.
		// The server keeps our solid hit body at the torso center.
		dog hide();
		dog.bw_rig = dog maps\mp\bots\_bw_field::part( level.bw_dogModel, (14,0,0), (0,0,0) );
	}
	if ( isdefined( dog.bw_rig ) )
		dog scripts\mp\final_killcam::watch( dog.bw_rig );
	else
		dog scripts\mp\final_killcam::watch( dog );
	dog motion( "idle" );
	return dog;
}

dispatch( team, life, origin, spot )
{
	level endon( "game_ended" );
	self endon( "disconnect" );
	start = gettime();
	launched = 0;
	last = 0;
	while ( self.team == team && launched < 7 && gettime() - start < 27000 )
	{
		count = 0;
		foreach ( unit in getentarray( "bw_emplacement", "targetname" ) )
		{
			if ( isdefined( unit.bw_type ) && unit.bw_type == "dogs" )
				count++;
		}
		if ( count < 4 && gettime() >= last )
		{
			if ( launched )
				spot = self releasePoint( origin );
			if ( isdefined( spot ) )
			{
				yaw = randomint( 360 );
				duration = 34 - ( gettime() - start ) * 0.001;
				dog = self spawnDog( spot, yaw, life, launched, duration );
				if ( launched == 0 )
					dog alert( gettime() );
				dog thread pursue();
				self notify( "bw_pack", launched, dog getentitynumber() );
				launched++;
				last = gettime() + 1050;
				if ( launched >= 4 )
					last += 3500;
			}
		}
		wait 0.35;
	}
}

// The three multiplayer dog calls are ambient by default. Use local
// stream references with a short positional falloff. Only one long call
// plays at once, even when several dogs pick up the same trail.
cue( name )
{
	if ( isdefined( self.bw_rig ) )
		self.bw_rig playsound( name );
	else
		self playsound( name );
}

alert( now )
{
	if ( now < self.bw_barkTime )
		return;
	if ( level.bw_localAudio )
	{
		if ( !isdefined( level.bw_callUntil ) || now >= level.bw_callUntil )
		{
			self maps\mp\bots\_bw_sound::voice( "bark", 4 );
			level.bw_callUntil = now + 1200;
		}
		else
			self maps\mp\bots\_bw_sound::voice( "growl", 4 );
	}
	else if ( !isdefined( level.bw_callUntil ) || now >= level.bw_callUntil )
	{
		index = randomint( 3 );
		if ( isdefined( level.bw_callIndex ) && index == level.bw_callIndex )
			index = ( index + 1 ) % 3;
		calls = strtok( "bw_call_a,bw_call_b,bw_call_c", "," );
		self cue( calls[index] );
		level.bw_callIndex = index;
		level.bw_callUntil = now + 2400;
	}
	else if ( randomint( 100 ) < 49 )
	{
		near = strtok( "bw_k9_warn,bw_k9_yip,bw_bark", "," );
		self cue( near[randomint( near.size )] );
	}
	self.bw_barkTime = now + randomintrange( 3400, 6200 );
}

motion( mode )
{
	if ( isdefined( self.bw_motion ) && self.bw_motion == mode )
		return;
	self.bw_motion = mode;
	if ( isdefined( self.bw_rig ) )
	{
		if ( mode == "bark" )
			mode = "attackidle_bark";
		if ( mode == "trot" )
			mode = "run";
		self.bw_rig scriptmodelplayanim( level.bw_dogMotion + mode );
		return;
	}
	if ( mode == "run_attack" )
		mode = "run";
	self scriptmodelplayanim( "bw_hound_" + mode );
}

// Only a detached visual remains after the round. The hit body,
// owner, target list and pursuit are released on the original tick.
finishPose()
{
	if ( !isdefined( self.bw_rig ) )
		return;
	actor = self.bw_rig;
	actor unlink();
	self.bw_parts = [];
	actor thread removeBody();
}

down()
{
	if ( !isdefined( self.bw_rig ) )
		return;
	actor = self.bw_rig;
	actor unlink();
	self.bw_parts = [];
	if ( level.bw_localAudio )
		self maps\mp\bots\_bw_sound::voice( "down", 3 );
	actor scriptmodelplayanim( level.bw_dogMotion + "death_front" );
	actor thread removeBody();
}

removeBody()
{
	self thread maps\mp\bots\_bw_field::onEnd();
	wait 1.65;
	self delete();
}

canSee( other )
{
	eye = self.origin + (0,0,23);
	chest = other.origin + (0,0,26);
	return SmokeTrace( eye, chest, level.smokeradius ) && bullettracepassed( eye, chest, false, self );
}

// Like a player, a dog may pursue a noise through a doorway. Only a
// visible enemy can be tracked continuously and attacked.
scan( now )
{
	front = anglestoforward( (0,self.angles[1],0) );
	best = 1680;
	close = 395;
	seen = undefined;
	heard = undefined;
	foreach ( other in level.players )
	{
		if ( !eligible( self.owner, other ) )
			continue;
		dir = other.origin - self.origin;
		dist = length( dir );
		if ( dist > 1320 )
			continue;
		if ( ( dist < 255 || vectordot( vectornormalize( dir ), front ) > -0.08 ) && self canSee( other ) )
		{
			priority = dist;
			if ( isdefined( other.bw_dogMark ) && other.bw_dogMark > now &&
				( !isdefined( self.bw_quarry ) || self.bw_quarry != other ) )
				priority += 330;
			if ( priority < best )
			{
				best = priority;
				seen = other;
			}
			continue;
		}
		if ( dist >= close || abs( dir[2] ) > 82 || other _hasperk( "specialty_quieter" ) ||
			other getstance() != "stand" || !other isonground() || lengthsquared( other getvelocity() ) < 120 * 120 )
			continue;
		if ( dist > 235 && !bullettracepassed( self.origin + (0,0,32), other geteye(), false, self ) )
			continue;
		close = dist;
		heard = other;
	}
	self.bw_quarry = seen;
	if ( isdefined( seen ) )
	{
		seen.bw_dogMark = now + 730;
		self.bw_scent = seen.origin;
		self.bw_scentUntil = now + 3250;
		if ( distance( self.origin, seen.origin ) > 160 )
			self alert( now );
	}
	else if ( isdefined( heard ) && now >= self.bw_scentUntil - 900 )
	{
		self.bw_scent = BotInvestigationPoint( BotUncertainPoint( heard.origin, 72 ) );
		self.bw_scentUntil = now + 1950;
	}
	else if ( now >= self.bw_scentUntil )
	{
		noise = self maps\mp\bots\_bw_patrol::report( now );
		if ( isdefined( noise ) )
		{
			self.bw_scent = noise;
			self.bw_scentUntil = now + 3600;
		}
	}
}

block( now )
{
	self maps\mp\bots\_bw_patrol::reject( now );
	self.bw_scentUntil = 0;
	self.bw_quarry = undefined;
	self.bw_scanTime = now + 430;
}

route( now )
{
	goal = undefined;
	if ( now < self.bw_scentUntil )
		goal = self.bw_scent;
	return self maps\mp\bots\_bw_patrol::destination( now, goal );
}

bite( other, now )
{
	if ( self.bw_biteTime > now || !eligible( self.owner, other ) || !self canSee( other ) )
		return false;
	dir = other.origin - self.origin;
	if ( abs( dir[2] ) > 40 || length( dir ) > 52 ||
		vectordot( vectornormalize( dir ), anglestoforward( (0,self.angles[1],0) ) ) < 0.36 )
		return false;
	self.bw_biteTime = now + 870;
	self motion( "bark" );
	if ( level.bw_localAudio )
		self maps\mp\bots\_bw_sound::voice( "attack", 6 );
	else
		self cue( "bw_k9_snap" );
	self.bw_barkTime = now + 2600;
	// Give the victim a short dodge or melee window. The trace is checked
	// again at contact so a dog cannot bite through cover or a closed gate.
	wait 0.17;
	if ( !maps\mp\bots\_bw_field::hasOwner( self ) || !eligible( self.owner, other ) ||
		distancesquared( self.origin, other.origin ) > 57 * 57 || !self canSee( other ) )
		return true;
	point = other.origin + (0,0,23);
	hit = bullettrace( self.origin + (0,0,21), point, true, self );
	if ( !isdefined( hit["entity"] ) || hit["entity"] != other )
		return true;
	self.owner notify( "bw_bite", other getentitynumber() );
	other thread [[ level.callbackplayerdamage ]]( self, self.owner, 115, 0, "MOD_MELEE", "sentry_minigun_mp",
		point, vectornormalize( dir ), "none", 0 );
	wait 0.26;
	return true;
}

// A trace on a step edge may hit the bevel below the walkable surface.
// Try a shorter stride on the same heading before abandoning the route.
// Each candidate still has to pass the floor, chest and clearance traces.
stride( origin, forward, right, speed )
{
	for ( attempt = 0; attempt < 3; attempt++ )
	{
		goal = self maps\mp\bots\_bw_patrol::footing( origin + forward * speed, 19, 38 );
		if ( isdefined( goal ) && bullettracepassed( goal, goal + (0,0,30), false, self ) &&
			self maps\mp\bots\_bw_patrol::passage( origin, goal, right, forward, 19, 10, true ) )
			return goal;
		speed *= 0.77;
	}
	return undefined;
}

// Start passing before the other dog occupies the next step. Opposing
// runners both favour their own right. Following runners keep the side
// that is already clear instead of crossing behind the leader.
passing( forward )
{
	right = ( forward[1], 0 - forward[0], 0 );
	nearest = 108;
	shift = 0;
	foreach ( other in level.bw_hounds )
	{
		if ( !isdefined( other ) || self == other )
			continue;
		dir = other.origin - self.origin;
		if ( abs( dir[2] ) > 72 )
			continue;
		ahead = vectordot( dir, forward );
		if ( ahead < 0 || ahead >= nearest )
			continue;
		offset = vectordot( dir, right );
		if ( abs( offset ) >= 30 )
			continue;
		nearest = ahead;
		shift = ( 31 - abs( offset ) ) / max( 17, ahead * 0.79 );
		if ( offset > 4 )
			shift = 0 - shift;
	}
	if ( !shift )
		return forward;
	return vectornormalize( forward + right * shift );
}

// Yield to a player early enough to pass on a real footpath. Two
// teammates standing shoulder to shoulder form one obstacle. Steering
// towards the seam between them leaves no space for the dog to turn.
aroundPlayers( forward )
{
	right = ( forward[1], 0 - forward[0], 0 );
	near = 112;
	leftEdge = 0;
	rightEdge = 0;
	eye = self.origin + (0,0,19);
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || distancesquared( self.origin, player.origin ) > 124 * 124 ||
			( isdefined( self.bw_quarry ) && player == self.bw_quarry ) || !isReallyAlive( player ) )
			continue;
		dir = player.origin - self.origin;
		ahead = vectordot( dir, forward );
		if ( ahead < 0 || ahead >= 112 || abs( dir[2] ) > 48 )
			continue;
		offset = vectordot( dir, right );
		if ( abs( offset ) >= 60 || !bullettracepassed( eye, player.origin + (0,0,22), false, self ) )
			continue;
		leftEdge = min( leftEdge, offset - 32 );
		rightEdge = max( rightEdge, offset + 32 );
		if ( abs( offset ) < 28 )
			near = min( near, ahead );
	}
	if ( near == 112 )
		return forward;
	if ( abs( leftEdge ) <= rightEdge )
		shift = leftEdge;
	else
		shift = rightEdge;
	bypass = vectornormalize( forward + right * ( shift / max( 12, near * 0.67 ) ) );
	if ( bullettracepassed( eye, eye + bypass * min( 43, near + 18 ), false, self ) )
		return bypass;
	if ( shift == leftEdge )
		shift = rightEdge;
	else
		shift = leftEdge;
	return vectornormalize( forward + right * ( shift / max( 12, near * 0.67 ) ) );
}

advance( dest, sprint )
{
	dir = dest - self.origin;
	desired = vectornormalize( ( dir[0], dir[1], 0 ) );
	heading = vectortoangles( self aroundPlayers( self passing( desired ) ) );
	yaw = angleclamp180( heading[1] - self.angles[1] );
	current = angleclamp180( self.angles[1] + max( -23, min( 23, yaw ) ) );
	if ( abs( yaw ) > 56 )
	{
		self rotateto( (0,current,0), 0.05 );
		self motion( "idle" );
		return true;
	}
	speed = 11.6;
	if ( sprint )
		speed = 15.6;
	if ( abs( yaw ) > 21 )
		speed *= 0.65;
	forward = anglestoforward( (0,current,0) );
	right = anglestoforward( (0,current + 90,0) ) * 4.25;
	origin = self.origin;
	goal = self stride( origin, forward, right, min( length( dir ), speed ) );
	if ( !isdefined( goal ) )
	{
		// A corner, railing or stationary teammate can obstruct the
		// centre of a valid leg. Feel for a clear shorter step on
		// either side before requesting a new route.
		side = 1;
		if ( self.bw_laneIndex % 2 )
			side = -1;
		for ( i = 0; i < 2; i++ )
		{
			turn = angleclamp180( current + side * 41 );
			side = 0 - side;
			ahead = anglestoforward( (0,turn,0) );
			clearance = anglestoforward( (0,turn + 90,0) ) * 4.25;
			goal = self stride( origin, ahead, clearance, 8.5 );
			if ( !isdefined( goal ) )
				continue;
			current = turn;
			break;
		}
		if ( !isdefined( goal ) )
			return false;
	}
	incline = vectortoangles( goal - origin );
	grade = max( -29, min( 29, angleclamp180( incline[0] ) ) );
	pitch = angleclamp180( self.angles[0] ) * 0.63 + grade * 0.37;
	self rotateto( (pitch,current,0), 0.05 );
	if ( sprint && length( dir ) < 150 )
		self motion( "run_attack" );
	else
		self motion( "run" );
	if ( gettime() >= self.bw_footTime )
	{
		if ( level.bw_localAudio )
		{
			if ( randomint( 3 ) )
				self maps\mp\bots\_bw_sound::voice( "run", 7 );
			else
				self maps\mp\bots\_bw_sound::voice( "collar", 5 );
		}
		else
			self cue( "bw_k9_paws" );
		self.bw_footTime = gettime() + randomintrange( 1110, 1350 );
	}
	self moveto( goal, 0.05 );
	return true;
}

pursue()
{
	self endon( "bw_removed" );
	last = self.origin;
	check = gettime() + 2000;
	stalls = 0;
	while ( !level.gameEnded && maps\mp\bots\_bw_field::hasOwner( self ) )
	{
		now = gettime();
		if ( now >= check )
		{
			if ( distancesquared( last, self.origin ) < 45 * 45 )
			{
				stalls++;
				self block( now );
			}
			else
				stalls = 0;
			check = now + 1800;
			last = self.origin;
			if ( stalls >= 3 )
				break;
		}
		if ( now >= self.bw_scanTime )
		{
			self scan( now );
			self.bw_scanTime = now + 230;
		}
		enemy = self.bw_quarry;
		sprint = isdefined( enemy ) && eligible( self.owner, enemy ) && self canSee( enemy );
		if ( sprint && self bite( enemy, now ) )
			continue;
		if ( sprint )
			dest = enemy.origin;
		else if ( self.bw_scentUntil > now && distancesquared( self.origin, self.bw_scent ) > 42 * 42 &&
			bullettracepassed( self.origin + (0,0,20), self.bw_scent + (0,0,20), false, self ) )
			dest = self.bw_scent;
		else
			dest = self route( now );
		if ( !isdefined( dest ) || !self advance( dest, sprint ) )
		{
			self block( now );
			self motion( "idle" );
			wait 0.15;
		}
		wait 0.05;
	}
	self maps\mp\bots\_bw_field::dispose( false );
}
