// Lobby state belongs to this match. The only cross-map state is a
// single-use assignment for the exact winner of this server's ballot.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

begin()
{
	if ( !isdefined( self.pers["bwl_start"] ) )
		self.pers["bwl_start"] = self getplayerdata( "experience" );
	if ( !isdefined( self.pers["bwl_crew"] ) ) self.pers["bwl_crew"] = 0;
}

// Keep the original fill policy outside a confirmed map transition.
// The reservation ends as soon as the seats are occupied or the normal
// pre-match wait expires. A later disconnect is a real vacancy.
pendingSeats()
{
	if ( !isdefined( level.bw_travelers ) || !isdefined( level.bw_holdUntil ) ) return 0;
	if ( gettime() < level.bw_holdUntil )
	{
		ready = 0;
		foreach ( p in level.players )
			if ( isdefined( p ) && !p istestclient() && isdefined( p.team ) &&
				( p.team == "axis" || p.team == "allies" ) ) ready++;
		if ( ready < level.bw_travelers ) return level.bw_travelers - ready;
	}
	level.bw_holdUntil = undefined;
	return 0;
}

// Team management runs every 1.5 s, including while addBots_loop is
// admitting the original lineup in 250 ms steps. An unfinished lineup
// is not an imbalance. Resume normal balancing once everyone has a side.
formingTeams()
{
	if ( pendingSeats() ) return true;
	if ( !isdefined( level.bw_room ) ) return false;
	room = level.bw_room;
	if ( !isdefined( room.assignUntil ) || gettime() >= room.assignUntil ) return false;
	if ( room.head < room.members.size ) return true;
	foreach ( p in level.players )
	{
		if ( !isdefined( p ) || !isdefined( p.bwl_nextTeam ) || !p istestclient() ) continue;
		if ( !isdefined( p.team ) || ( p.team != "allies" && p.team != "axis" ) ) return true;
	}
	room.assignUntil = undefined;
	room.newSeats = 0;
	return false;
}

preferSingle()
{
	// Keep the original side. Move the extra players from a larger map
	// first, followed by solo travelers, before separating a party.
	if ( !isdefined( self.pers["bwl_assigned"] ) || !isdefined( self.team ) ) return self;
	solo = self;
	foreach ( p in level.players )
	{
		if ( !isdefined( p ) || !p maps\mp\bots\_bw_match::isMember() || !isdefined( p.team ) ||
			p.team != self.team || !isdefined( p.pers["bwl_crew"] ) || p.pers["bwl_crew"] ) continue;
		if ( !isdefined( p.pers["bwl_assigned"] ) ) return p;
		if ( self.pers["bwl_crew"] ) solo = p;
	}
	return solo;
}

number( key )
{
	if ( !isdefined( self.pers[key] ) ) return 0;
	return int( clamp( self.pers[key], -999999, 999999 ) );
}

// Picking a new callsign is cosmetic. Only an actual bot promotion can
// trigger it, and only the mounted rank-only unlocks crossed in this
// match qualify. Challenge, prestige and human selections are untouched.
promotion( oldRank, rank )
{
	if ( !self maps\mp\bots\_bw_match::isMember() || rank <= oldRank ) return;
	icons = "mp/cardIconTable.csv";
	unlocks = "mp/unlockTable.csv";
	for ( i = 22; i > 0; i-- )
	{
		item = tablelookupbyrow( icons, i, 0 );
		if ( item == "" || tablelookup( unlocks, 0, item, 1 ) != "icon" ||
			tablelookup( unlocks, 0, item, 3 ) != "" ) continue;
		target = int( tablelookup( unlocks, 0, item, 2 ) );
		if ( target <= oldRank || target > rank ) continue;
		self setplayerdata( "cardIcon", item );
		break;
	}
	foreach ( suffix in strtok( "70,60,50,40,30,20,fng,ssdd", "," ) )
	{
		item = "cardtitle_" + suffix;
		if ( tablelookup( unlocks, 0, item, 1 ) != "title" || tablelookup( unlocks, 0, item, 3 ) != "" ||
			tablelookup( "mp/cardTitleTable.csv", 0, item, 0 ) != item ) continue;
		target = int( tablelookup( unlocks, 0, item, 2 ) );
		if ( target <= oldRank || target > rank ) continue;
		self setplayerdata( "cardTitle", item );
		break;
	}
}

snapshot( room )
{
	if ( isdefined( self.bwl_result ) ) return;
	room.serial++;
	row = spawnstruct();
	row.serial = room.serial;
	row.score = self number( "score" );
	row.kills = self number( "kills" );
	row.deaths = self number( "deaths" );
	row.assists = self number( "assists" );
	row.crew = 0;
	row.gain = 0;
	row.promotions = 0;
	row.side = "-";
	if ( isdefined( self.pers["bwl_start"] ) )
	{
		before = self.pers["bwl_start"];
		now = self getplayerdata( "experience" );
		row.gain = int( clamp( now - before, 0, 5652500 ) );
		if ( row.gain > 0 )
		{
			oldRank = self maps\mp\gametypes\_rank::getrankforxp( before );
			rank = self maps\mp\gametypes\_rank::getrankforxp( now );
			row.promotions = int( clamp( rank - oldRank, 0, 99 ) );
			if ( row.promotions ) self promotion( oldRank, rank );
		}
	}
	// Nobody acquires kills, ranks or unlocks simply by entering the lobby.
	if ( self maps\mp\bots\_bw_match::isMember() )
		row.crew = self number( "bwl_crew" );
	self.bwl_result = row;
}

partner()
{
	if ( !isdefined( self.bwl_result ) || !self.bwl_result.crew ) return undefined;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || self == other || !isdefined( other.bwl_result ) ) continue;
		if ( other.bwl_result.crew == self.bwl_result.crew ) return other;
	}
	return undefined;
}

linkPair( room, a, b )
{
	if ( !isdefined( a ) || !isdefined( b ) || a == b || !a maps\mp\bots\_bw_match::isMember() ||
		!b maps\mp\bots\_bw_match::isMember() || !isdefined( a.bwl_result ) || !isdefined( b.bwl_result ) ) return;
	room.lastCrew++;
	a.bwl_result.crew = room.lastCrew;
	b.bwl_result.crew = room.lastCrew;
}

prepare( room )
{
	room.serial = 0;
	room.lastCrew = 0;
	room.teamBased = false;
	room.vacancies = 0;
	room.pairOffers = [];
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) ) continue;
		player snapshot( room );
		room.lastCrew = int( max( room.lastCrew, player.bwl_result.crew ) );
	}

	// Carry real pairs. A missing friend frees the other seat. In the first
	// lobby some of the bots that played together arrive as a small party.
	pairs = 0;
	together = [];
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) || !player maps\mp\bots\_bw_match::isMember() ) continue;
		if ( isdefined( player partner() ) )
		{
			pairs++;
			continue;
		}
		player.bwl_result.crew = 0;
		if ( !player.bwl_age && isdefined( player.bwl_style ) )
			together[together.size] = player;
	}
	if ( pairs < 2 && together.size >= 2 && room.present >= 5 )
	{
		first = together[randomint( together.size )];
		best = undefined;
		bestWeight = -1;
		foreach ( other in together )
		{
			if ( other == first ) continue;
			value = randomint( 18 );
			if ( isdefined( first.team ) && isdefined( other.team ) && first.team == other.team ) value += 18;
			if ( first.bwl_style.combat_class != other.bwl_style.combat_class ) value += 6;
			if ( value > bestWeight )
			{
				best = other;
				bestWeight = value;
			}
		}
		linkPair( room, first, best );
	}
}

chance()
{
	row = self.bwl_result;
	stay = int( min( 6, self.bwl_age ) );
	// The match result affects the decision to stay, never the player's aim.
	diff = int( clamp( row.deaths - row.kills, -8, 8 ) );
	change = 13 + 4 * stay + 2 * diff;
	if ( row.promotions ) change -= 6;
	if ( row.score <= 0 && row.deaths >= 4 ) change += 6;
	if ( row.crew ) change -= 5;
	return int( clamp( change, 5, 48 ) );
}

scheduleExit( room )
{
	other = self partner();
	odds = self chance();
	if ( isdefined( other ) )
	{
		if ( other.bwl_result.serial < self.bwl_result.serial ) return;
		if ( room.budget < 2 ) return;
		odds = int( ( odds + other chance() ) / 2 );
		if ( isdefined( other.bwl_exit ) ) self.bwl_exit = other.bwl_exit;
		other.bwl_exit = undefined;
	}
	if ( !isdefined( self.bwl_exit ) && randomint( 100 ) < odds )
		self.bwl_exit = 2 + randomint( int( max( 1, room.ballotEnd * 0.66 ) ) );
}

leave( room, elapsed )
{
	other = self partner();
	seats = 1;
	if ( isdefined( other ) ) seats++;
	// A full IW4 server can keep a departed client's transport slot
	// for several frames. Keep two retry ticks after the last scheduled
	// admission. The last allowed request stays at 00:08.
	last = room.lastFill - 2;
	if ( room.departed + seats > room.budget || room.nextFill + seats - 1 > last ||
		elapsed + 2 + seats > last || gettime() > room.cutoff - ( 7000 + 1000 * seats ) ) return false;
	room.departed += seats;
	room.canLeave = elapsed + seats + 1;
	first = max( room.nextFill, elapsed + 3 + randomint( 6 ) );
	first = int( min( last - seats + 1, first ) );
	party = seats == 2 && randomint( 100 ) < 60;
	for ( i = 0; i < seats; i++ )
	{
		entry = room.openings.size;
		room.openings[entry] = first + i;
		if ( party ) room.pairOffers[entry] = first;
	}
	room.nextFill = first + seats;
	room.vacancies += seats;
	// Both slots and both replacements are reserved before either disconnect.
	if ( isdefined( other ) )
	{
		other.bwl_exit = undefined;
		other.bwl_vote = undefined;
		kick( other getentitynumber(), "EXE_PLAYERKICKED" );
	}
	self.bwl_vote = undefined;
	kick( self getentitynumber(), "EXE_PLAYERKICKED" );
	return true;
}

arrival( room )
{
	if ( !room.active || room.remaining <= 5 || !self maps\mp\bots\_bw_match::isMember() ) return;
	self snapshot( room );
	if ( room.vacancies > 0 ) room.vacancies--;
	if ( !isdefined( self.bwl_offer ) ) return;
	foreach ( other in level.players )
	{
		if ( !isdefined( other ) || !isdefined( other.bwl_offer ) || self == other ) continue;
		if ( self.bwl_offer == other.bwl_offer )
		{
			linkPair( room, self, other );
			break;
		}
	}
}

phase( room )
{
	if ( room.vacancies > 0 && room.remaining > 7 && level.players.size < getdvarint( "sv_maxclients" ) )
		return "fill";
	if ( room.voting )
	{
		if ( level.players.size < 2 ) return "wait";
		return "vote";
	}
	if ( room.teamBased && room.remaining == 5 ) return "teams";
	return "start";
}

packet( room )
{
	// Key by transport slot and monotonically increasing lobby admission.
	// Keep names, platform IDs, and any previous player's stats out of this packet.
	text = "";
	foreach ( p in level.players )
	{
		if ( !isdefined( p ) || !isdefined( room.admitted[p getentitynumber()] ) ) continue;
		p snapshot( room );
		s = p.bwl_result;
		if ( s.crew && !isdefined( p partner() ) ) s.crew = 0;
		text += p getentitynumber() + " " + s.serial + " " + s.score + " " + s.kills + " " +
			s.deaths + " " + s.assists + " " + s.crew + " " + s.gain + " " + s.promotions + " " + s.side + " ";
	}
	return text;
}

// Keep the target from the server's own fill settings. A small destination
// must not inherit the previous map's population, even if everyone voted.
target( map, humans )
{
	mode = getdvarint( "bots_manage_fill_mode" );
	amount = getdvarint( "bots_manage_fill" );
	if ( mode == 2 || mode == 3 || mode == 5 )
		amount = getGoodMapAmount( map.name, map.mode != "dm" );
	if ( mode == 0 || mode == 2 || mode == 4 || mode == 5 ) amount -= humans;
	return int( clamp( amount, 0, max( 0, getdvarint( "sv_maxclients" ) - humans ) ) );
}

capacity( map, humans )
{
	// A no-kick host keeps excess travelers but does not request a full
	// transport's worth of new bots to fill a smaller destination.
	if ( !getdvarint( "bots_manage_fill_kick" ) )
		return int( max( 0, getdvarint( "sv_maxclients" ) - humans ) );
	return target( map, humans );
}

power()
{
	// Matchmaking uses skill rather than cosmetic rank, plus a bounded
	// contribution from the complete game. Never modify a live skill.
	score = self.bwl_result;
	band = self maps\mp\bots\_bw_balance::band();
	if ( !band || !self istestclient() ) band = 4;
	return 60 + ( band - 4 ) * 14 + int( clamp( score.kills - score.deaths, -12, 12 ) ) +
		int( clamp( score.score / 400, 0, 8 ) );
}

unit( player, other )
{
	group = spawnstruct();
	group.first = player;
	group.strength = player power();
	group.seats = 1;
	group.chosen = false;
	if ( isdefined( other ) )
	{
		group.second = other;
		group.strength += other power();
		group.seats++;
	}
	return group;
}

// Assign pairs first, then stronger singles to the lighter side. Never split
// a pair if there is another way to fill both halves. Free-for-all has no
// sides, and servers with a forced team retain their configured behaviour.
plan( room )
{
	room.teamBased = room.winner.mode != "dm" && getdvar( "bots_team" ) == "autoassign";
	room.travelling = [];
	humans = [];
	players = [];
	groups = [];
	foreach ( player in level.players )
	{
		if ( !isdefined( player ) ) continue;
		player snapshot( room );
		player.bwl_result.side = "-";
		if ( player maps\mp\bots\_bw_match::isMember() )
			players[players.size] = player;
		else if ( !player istestclient() && isdefined( player.team ) &&
			( player.team == "allies" || player.team == "axis" ) )
		{
			humans[humans.size] = player;
			groups[groups.size] = unit( player, undefined );
		}
		else player.bwl_result.side = "r";
	}
	spots = capacity( room.winner, humans.size );
	// Prefer a complete group over two unrelated seats. Keep the next
	// map's transport order in the same list that the player sees.
	for ( pass = 0; pass < 2; pass++ )
	{
		foreach ( player in players )
		{
			other = player partner();
			if ( pass == 0 && !isdefined( other ) ) continue;
			if ( pass == 1 && isdefined( other ) ) continue;
			if ( isdefined( other ) && other.bwl_result.serial < player.bwl_result.serial ) continue;
			part = unit( player, other );
			if ( part.seats > spots )
			{
				player.bwl_result.side = "r";
				if ( isdefined( other ) ) other.bwl_result.side = "r";
				continue;
			}
			spots -= part.seats;
			room.travelling[room.travelling.size] = player;
			if ( isdefined( other ) ) room.travelling[room.travelling.size] = other;
			groups[groups.size] = part;
		}
	}
	if ( !room.teamBased ) return;
	n = room.travelling.size + humans.size;
	left = int( n / 2 );
	if ( n % 2 ) left += randomint( 2 );
	right = n - left;
	difference = 0;
	for ( i = 0; i < groups.size; i++ )
	{
		pick = undefined;
		foreach ( part in groups )
		{
			if ( part.chosen ) continue;
			if ( !isdefined( pick ) || part.seats > pick.seats ||
				( part.seats == pick.seats && part.strength > pick.strength ) ) pick = part;
		}
		pick.chosen = true;
		if ( pick.seats > left && pick.seats > right )
		{
			// Two odd sides with only pairs: prefer a playable balance.
			pick.first.bwl_result.side = "a";
			pick.second.bwl_result.side = "b";
			left--;
			right--;
			continue;
		}
		a = right < pick.seats || ( left >= pick.seats &&
			( difference < 0 || ( !difference && randomint( 2 ) ) ) );
		side = "b";
		if ( a )
		{
			side = "a";
			left -= pick.seats;
			difference += pick.strength;
		}
		else
		{
			right -= pick.seats;
			difference -= pick.strength;
		}
		pick.first.bwl_result.side = side;
		if ( isdefined( pick.second ) ) pick.second.bwl_result.side = side;
	}
	orderSeats( room );
}

// A party can place two players on one side at once. Connect returning
// bots in alternating order so even native team checks see a balanced
// prefix. Their announced faction, identity and party do not change.
orderSeats( room )
{
	a = [];
	b = [];
	foreach ( p in room.travelling )
	{
		if ( p.bwl_result.side == "a" ) a[a.size] = p;
		else b[b.size] = p;
	}
	i = 0;
	j = 0;
	for ( seat = 0; seat < room.travelling.size; seat++ )
	{
		if ( j >= b.size || ( i < a.size && ( i < j || ( i == j && a.size >= b.size ) ) ) )
		{
			room.travelling[seat] = a[i];
			i++;
		}
		else
		{
			room.travelling[seat] = b[j];
			j++;
		}
	}
}

identity()
{
	if ( self maps\mp\bots\_bw_match::isMember() ) return "b" + self.bwl_id;
	if ( self istestclient() ) return "";
	return "h" + self getguid();
}

save( room )
{
	// Server-local, in memory, cleared when consumed. Never send these
	// identity keys to clients or persist them in a profile.
	text = "";
	foreach ( p in level.players )
	{
		if ( !isdefined( p ) || !isdefined( p.bwl_result ) ) continue;
		row = p.bwl_result;
		key = p identity();
		if ( key == "" || row.side == "r" ) continue;
		text += key + "," + row.side + "," + row.crew + " ";
	}
	setdvar( "bwl_lineup", text );
}

load( room, valid )
{
	room.assignments = [];
	room.newSeats = 0;
	room.spread = 0;
	text = getdvar( "bwl_lineup" );
	setdvar( "bwl_lineup", "" );
	if ( !valid || text == "" ) return;
	people = 0;
	bots = 0;
	foreach ( item in strtok( text, " " ) )
	{
		parts = strtok( item, "," );
		if ( parts.size != 3 || ( parts[1] != "a" && parts[1] != "b" && parts[1] != "-" ) ) continue;
		room.assignments[parts[0]] = parts;
		if ( parts[1] == "-" ) continue;
		if ( parts[1] == "a" ) room.spread++;
		else room.spread--;
		if ( getsubstr( parts[0], 0, 1 ) == "h" ) people++;
		else bots++;
	}
	if ( bots + people == 0 ) return;
	room.assignUntil = gettime() + 90000;
	if ( !getdvarint( "bots_manage_fill_kick" ) ) return;
	map = spawnstruct();
	map.name = getdvar( "mapname" );
	map.mode = getdvar( "g_gametype" );
	room.newSeats = int( max( 0, capacity( map, people ) - bots ) );
}

extraSeat( room )
{
	// Autoassign can only see players who are already on the destination
	// map. Count announced teams, including humans still loading, when
	// placing the first extra bots. All later admissions use normal IW4.
	if ( room.newSeats <= 0 || gettime() >= room.assignUntil || !level.teambased ||
		getdvar( "bots_team" ) != "autoassign" || !self maps\mp\bots\_bw_match::isMember() ) return;
	room.newSeats--;
	if ( room.spread < 0 || ( !room.spread && randomint( 2 ) ) )
	{
		self.bwl_nextTeam = "allies";
		room.spread++;
	}
	else
	{
		self.bwl_nextTeam = "axis";
		room.spread--;
	}
}

claim( room )
{
	if ( room.active || isdefined( self.pers["bwl_assigned"] ) ) return;
	key = self identity();
	if ( key == "" || !isdefined( room.assignments[key] ) ) return;
	parts = room.assignments[key];
	room.assignments[key] = undefined;
	self.pers["bwl_assigned"] = true;
	if ( self istestclient() )
		self.pers["bwl_crew"] = int( max( 0, int( parts[2] ) ) );
	if ( getdvar( "bots_team" ) != "autoassign" ) return;
	if ( parts[1] == "-" )
	{
		// IW4 still asks for a faction on some free-for-all maps.
		// Reuse its Auto-Assign response only for an active traveler.
		if ( !self istestclient() && getdvar( "g_gametype" ) == "dm" )
			self.bwl_nextTeam = "autoassign";
		return;
	}
	if ( !level.teambased ) return;
	self.bwl_nextTeam = "allies";
	if ( parts[1] == "b" ) self.bwl_nextTeam = "axis";
}

selectSide( room )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self claim( room );
	if ( !isdefined( self.bwl_nextTeam ) || !allowTeamChoiceUtil() ) return;
	// One ordinary team response for returning participants only.
	// Spectators and new arrivals keep the normal team selection.
	for ( attempt = 0; attempt < 80; attempt++ )
	{
		wait 0.05;
		if ( !isdefined( self.pers["team"] ) || !isdefined( game["menu_team"] ) ) continue;
		if ( self.team == "axis" || self.team == "allies" ) return;
		if ( isdefined( self.pers["class"] ) ) return;
		self notify( "menuresponse", game["menu_team"], self.bwl_nextTeam );
		return;
	}
}
