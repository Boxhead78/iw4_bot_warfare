// The third-person rig has an independent left socket. Only local packs
// with both matching bodies opt into these two additional held models.
#include common_scripts\utility;

setup()
{
	if ( tablelookup( "mp/bw_bling.csv", 0, "left_blades", 1 ) != "ballistic|knife2" )
		return;

	// With no separate tip models the previous complete weapons stay intact.
	separate = tablelookup( "mp/bw_bling.csv", 0, "loaded_blades", 1 ) == "ballistic|knife2";
	foreach ( id in strtok( "ballistic|knife2", "|" ) )
	{
		if ( !maps\mp\bots\_bw_secondary::known( id ) || !level.bw_side[id].active )
			continue;
		if ( !isdefined( level.bw_blades ) )
			level.bw_blades = [];
		model = "weapon_bw_left_" + id;
		precachemodel( model );
		gun = level.bw_side[id].weapon;
		level.bw_blades[gun] = model;
		if ( !separate )
			continue;
		if ( !isdefined( level.bw_tips ) )
			level.bw_tips = [];
		tip = "weapon_bw_tip_" + id;
		precachemodel( tip );
		level.bw_tips[gun] = tip;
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
	self clearTip();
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

clearTip()
{
	if ( !isdefined( self.bw_loadedTip ) )
		return;
	tip = self.bw_loadedTip;
	self.bw_loadedTip = undefined;
	for ( i = self getattachsize() - 1; i >= 0; i-- )
	{
		if ( self getattachmodelname( i ) == tip && self getattachtagname( i ) == "tag_weapon_right" )
			self detach( tip, "tag_weapon_right" );
	}
}

seatTip( tip )
{
	count = self getattachsize();
	if ( count >= 18 )
		return;
	for ( i = 0; i < count; i++ )
	{
		if ( self getattachtagname( i ) == "tag_weapon_right" )
			return;
	}
	self attach( tip, "tag_weapon_right", true );
	self.bw_loadedTip = tip;
}

// Only the ballistic knife needs this check. A reload can be interrupted
// or accelerated. Follow the actual magazine through each transition.
followClip( gun, tip )
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	self endon( "bw_hand_changed" );
	while ( isdefined( self.bw_handBlade ) && isalive( self ) && !downed( self ) )
	{
		// During a cancelled switch the current weapon may briefly be absent.
		if ( self getcurrentweapon() == gun && self hasweapon( gun ) )
		{
			if ( self getweaponammoclip( gun ) <= 0 )
				self clearTip();
			else if ( !isdefined( self.bw_loadedTip ) )
				self seatTip( tip );
		}
		wait .05;
	}
	self clearTip();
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
	if ( isdefined( level.bw_tips ) && isdefined( level.bw_tips[gun] ) )
		self thread followClip( gun, level.bw_tips[gun] );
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
