// Preserve the authoritative hit and the native
// match-data weapon, including for a kill credited after Last Stand.
identify( victim, attacker, source, weapon )
{
	if ( !isdefined( level.bw_feed ) || !isdefined( attacker ) || !isplayer( attacker ) || attacker == victim )
		return undefined;
	if ( isdefined( source ) && isdefined( source.bw_type ) && isdefined( source.owner ) && source.owner == attacker )
		return source.bw_type;
	if ( isdefined( victim.bw_fatal ) && weapon == victim.bw_fatal.stat && victim.bw_fatal.actor == attacker &&
		victim.bw_fatal.at == gettime() )
		return victim.bw_fatal.id;
	if ( weapon == "nuke_mp" && isdefined( victim.bw_blastAt ) && victim.bw_blastAt == gettime() )
		return "moab";
	if ( ( weapon == "cobra_player_minigun_mp" || weapon == "weapon_cobra_mk19_mp" ) &&
		isdefined( level.chopper ) && isdefined( level.chopper.bw_osprey ) && isdefined( level.chopper.gunner ) &&
		level.chopper.gunner == attacker )
		return "osprey";
	return undefined;
}

announce( victim, attacker, source, weapon, cause )
{
	id = identify( victim, attacker, source, weapon );
	fatal = victim.bw_fatal;
	victim.bw_fatal = undefined;
	victim.bw_blastAt = undefined;
	if ( isdefined( fatal ) && isdefined( id ) &&
		id == fatal.id && fatal.actor == attacker && fatal.at == gettime() && fatal.stat == weapon )
	{
		victim.bw_mastery = fatal;
		if ( cause == "MOD_HEAD_SHOT" )
			attacker maps\mp\bots\_bw_paint::headshot( victim, id );
	}
	if ( isdefined( id ) && isdefined( level.bw_feed[id] ) )
	{
		// A dog bite uses melee damage. The native melee feed always
		// replaces its weapon material with a knife.
		if ( id == "dogs" && cause == "MOD_MELEE" )
			cause = "MOD_EXPLOSIVE";
		// MW2 replaces the visible weapon with a ricochet on direct hits.
		// Keep the actual damage cause for scoring and the match log.
		if ( cause == "MOD_IMPACT" && ( id == "ballistic" || id == "knife2" || id == "chinalake" ||
			id == "m320" || id == "xm25" || id == "crossbow" || id == "crossbow3" ) )
			cause = "MOD_PROJECTILE";
		weapon = level.bw_feed[id];
		victim notify( "bw_feed", id, weapon );
	}
	obituary( victim, attacker, weapon, cause );
}
