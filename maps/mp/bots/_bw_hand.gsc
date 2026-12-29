// The third-person rig has an independent left socket. Only local packs
// with both matching bodies opt into these two additional held models.
#include common_scripts\utility;

setup()
{
	if ( tablelookup( "mp/bw_bling.csv", 0, "left_blades", 1 ) != "ballistic|knife2" )
		return;

	foreach ( id in strtok( "ballistic|knife2", "|" ) )
	{
		if ( !maps\mp\bots\_bw_secondary::known( id ) || !level.bw_side[id].active )
			continue;
		if ( !isdefined( level.bw_blades ) )
			level.bw_blades = [];
		model = "weapon_bw_left_" + id;
		precachemodel( model );
		level.bw_blades[level.bw_side[id].weapon] = model;
	}
	if ( isdefined( level.bw_blades ) )
		level thread standChanges();
}

// MW2 notifies the level before writing the last-stand flag on the victim.
// Resolve all simultaneous victims once that frame is complete.
standChanges()
{
	level endon( "game_ended" );
	for ( ;; )
	{
		level waittill( "player_last_stand" );
		waittillframeend;
		foreach ( player in level.players )
		{
			if ( isdefined( player.bw_handBlade ) && downed( player ) )
			{
				player notify( "bw_hand_changed" );
				player clearBlade();
			}
		}
	}
}

downed( player )
{
	return ( isdefined( player.laststand ) && player.laststand ) ||
		( isdefined( player.infinalstand ) && player.infinalstand );
}

// A life or model change can have detached the prop already. Keep other
// attachments, especially the equipped shield and the player's head.
clearBlade()
{
	if ( !isdefined( self.bw_handBlade ) )
		return;
	model = self.bw_handBlade;
	self.bw_handBlade = undefined;
	for ( i = self getattachsize() - 1; i >= 0; i-- )
	{
		if ( self getattachmodelname( i ) == model && self getattachtagname( i ) == "tag_weapon_left" )
			self detach( model, "tag_weapon_left" );
	}
}

untilSwitch()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "bw_hand_changed" );
	// Reversing a switch during the drop keeps the current weapon and never
	// sends a change event. Keep both hands together until the actual swap.
	self waittill_any( "weapon_change", "grenade_pullback", "death", "joined_spectators" );
	self clearBlade();
}

refresh()
{
	self notify( "bw_hand_changed" );
	self clearBlade();
	if ( !isalive( self ) || downed( self ) )
		return;
	gun = self getcurrentweapon();
	if ( !isdefined( gun ) || !isdefined( level.bw_blades[gun] ) )
		return;
	// Leave room for equipment that the game attaches independently.
	count = self getattachsize();
	if ( count >= 18 )
		return;
	for ( i = 0; i < count; i++ )
	{
		if ( self getattachtagname( i ) == "tag_weapon_left" )
			return;
	}
	model = level.bw_blades[gun];
	self attach( model, "tag_weapon_left", true );
	self.bw_handBlade = model;
	self thread untilSwitch();
}

watch()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill_any( "spawned_player", "weapon_change", "offhand_end", "revive" );
		// Let the stock stow and shield handlers finish first.
		waittillframeend;
		self refresh();
	}
}
