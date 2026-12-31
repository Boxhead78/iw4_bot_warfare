// Classic only. One chance per equipped reward in the earning life;
// never edit the scoreboard, actual streak, loadout or ownership.
#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\bots\_bot_utility;

odds( slot )
{
	if ( slot < 4 || slot > 8 ) return 0;
	return ( slot - 3 ) * 4;
}

minimum( id )
{
	if ( id == "predator" || id == "precision" ) return 4;
	if ( id == "harrier" || id == "heli" ) return 5;
	if ( id == "pave" || id == "bomber" ) return 6;
	if ( id == "chopper" || id == "ac130" ) return 8;
	if ( id == "emp" ) return 12;
	return 0;
}

ready( f )
{
	return f.gifts < 2 && f.played >= f.nextGift;
}

attempt( state, value )
{
	if ( !self istestclient() || !isdefined( self.pers["isBotWarfare"] ) || !self.pers["isBotWarfare"] ||
		!getdvarint( "bots_streak_bonus" ) || !getdvarint( "bots_play_killstreak" ) ||
		!maps\mp\bots\_bw_form::active() || !ready( game["bw_form"] ) || isdefined( state.early ) ||
		isdefined( self.pers["killstreaks"][0] ) || self isusingremote() ||
		( isdefined( level.nukeincoming ) && level.nukeincoming ) ) return;
	chance = odds( self maps\mp\bots\_bw_balance::band() );
	if ( !chance ) return;
	if ( !isdefined( state.tried ) ) state.tried = [];
	foreach ( id in self.bw_live.ids )
	{
		first = minimum( id );
		if ( !first || state.points < first || isdefined( state.tried[id] ) ) continue;
		def = level.bw_defs[id];
		if ( !isdefined( def ) || def.cost <= value || !scripts\mp\bw_strikes::available( id ) ||
			!self scripts\mp\bw_strikes::unlocked( id ) ) continue;
		state.tried[id] = true;
		if ( randomint( 100 ) >= chance ) continue;

		// Native controller, with an empty slot. A denied grant cannot
		// suppress a later earned reward or consume a match allowance.
		self maps\mp\killstreaks\_killstreaks::tryGiveKillstreak( def.native, def.cost );
		item = self.pers["killstreaks"][0];
		if ( !isdefined( item ) || item.streakName != def.native ) return;
		state.early = id;
		f = game["bw_form"];
		f.gifts++;
		f.nextGift = f.played + 90;
		self notify( "bw_reward", id, value );
		self BotAiWrite( "balance", "early", id, "chance=" + chance + ",kills=" + state.points +
			",normal=" + def.cost + ",count=" + f.gifts + ",time=" + f.played );
		return;
	}
}
