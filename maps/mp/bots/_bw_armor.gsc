// An MP player needs the arm hierarchy and attachment slots of the local
// multiplayer animations. The visible suit uses the mounted Spec Ops model.
// Never remove a carried flag, a stowed shield or a new character's head.
setup()
{
	level.bw_hasSuit = tablelookup( "mp/bw_hounds.csv", 0, getdvar( "mapname" ), 2 ) == "so_takeover_estate";
	if ( !level.bw_hasSuit )
		return;
	precachemodel( "bw_plate_carrier" );
	precachemodel( "bw_recon_carrier" );
	precachemodel( "body_complete_sp_juggernaut" );
}

wear( kind )
{
	if ( !level.bw_hasSuit || !isdefined( self.model ) || self.model == "" || !isalive( self ) )
		return;
	self removeSuit();
	// The renderer indexes hidden weapon parts in the combined player
	// skeleton. Release old stow masks before changing its bone layout.
	self maps\mp\gametypes\_weapons::detach_all_weapons();
	outfit = spawnstruct();
	outfit.body = self.model;
	outfit.rig = "bw_plate_carrier";
	if ( kind == "reconarmor" )
		outfit.rig = "bw_recon_carrier";
	outfit.pieces = [];
	for ( i = self getattachsize() - 1; i >= 0; i-- )
	{
		name = self getattachmodelname( i );
		tag = self getattachtagname( i );
		if ( tag != "" || !isdefined( name ) || name.size < 5 || getsubstr( name, 0, 5 ) != "head_" )
			continue;
		saved = spawnstruct();
		saved.name = name;
		saved.tag = tag;
		saved.decorative = self getattachignorecollision( i );
		outfit.pieces[outfit.pieces.size] = saved;
		self detach( name, tag );
	}
	self.bw_outfit = outfit;
	self setmodel( outfit.rig );
	self attach( "body_complete_sp_juggernaut", "", false );
}

removeSuit()
{
	saved = self.bw_outfit;
	self.bw_outfit = undefined;
	if ( !isdefined( saved ) || !isdefined( self.model ) || self.model != saved.rig )
		return;
	self maps\mp\gametypes\_weapons::detach_all_weapons();
	self detach( "body_complete_sp_juggernaut", "" );
	self setmodel( saved.body );
	foreach ( item in saved.pieces )
		self attach( item.name, item.tag, item.decorative );
	if ( isalive( self ) && self getcurrentweapon() != "none" )
		self thread maps\mp\gametypes\_weapons::stowedWeaponsRefresh();
}
