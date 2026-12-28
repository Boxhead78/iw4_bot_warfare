// Field aircraft keep the native compass and vehicle damage paths. The
// visual shell is a non-solid child and never an extra target or contact.
setup()
{
	foreach ( kind in strtok( "osprey,escort,overwatch,strafe,gunship,stealthhelo", "," ) )
		precachevehicle( "bw_" + kind + "_mp" );
	precachemodel( "bw_osprey" );
	precachempanim( "bw_osprey_spin" );
	replacefunc( maps\mp\killstreaks\_helicopter::spawn_helicopter, ::launch );
	replacefunc( maps\mp\_utility::teamPlayerCardSplash, ::announce );
}

// Select the airframe before the entity first appears on the compass.
// Both carry the stock gunner controls. Only the marked queue item selects
// a tiltrotor, even when both rewards have been earned in the same life.
launch( owner, pos, attitude, chassis, shape )
{
	tilt = false;
	if ( chassis == "cobra_minigun_mp" && isdefined( owner ) )
	{
		item = owner.pers["killstreaks"][0];
		tilt = isdefined( item ) && isdefined( item.bw_osprey );
		if ( tilt )
			chassis = "bw_osprey_mp";
	}
	aircraft = spawnhelicopter( owner, pos, attitude, chassis, shape );
	if ( !isdefined( aircraft ) )
		return undefined;

	// Continue the game's light, lock, list and damage services for all
	// native aircraft. Retain the same floor offset on both factions.
	aircraft.heli_type = level.heli_types[shape];
	aircraft.damageCallback = maps\mp\killstreaks\_helicopter::Callback_VehicleDamage;
	aircraft maps\mp\killstreaks\_helicopter::addToHeliList();
	height = aircraft gettagorigin( "tag_origin" ) - aircraft gettagorigin( "tag_ground" );
	aircraft.zOffset = (0,0,height[2]);
	aircraft.attractor = missile_createattractorent( aircraft, level.heli_attract_strength, level.heli_attract_range );
	if ( tilt )
	{
		aircraft.bw_osprey = true;
		aircraft.bw_pilot = owner;
		aircraft mount();
	}
	else
		aircraft thread [[ level.lightFxFunc[aircraft.heli_type] ]]();
	return aircraft;
}

// The stock seat announces its pilot before assigning chopper.gunner.
// Bind the card to this flight, never to the user's next queued reward.
announce( card, player, team )
{
	if ( level.hardCoreMode )
		return;

	replacement = "";
	if ( card == "used_helicopter_minigun" && isdefined( level.chopper ) &&
		isdefined( level.chopper.bw_pilot ) && level.chopper.bw_pilot == player )
		replacement = "bw_used_osprey";
	if ( card == "callout_destroyed_helicopter_minigun" && isdefined( self.bw_osprey ) )
		replacement = "bw_destroyed_osprey";
	if ( replacement != "" )
	{
		if ( tablelookup( "mp/splashtable.csv", 0, replacement, 0 ) != replacement )
			return;
		card = replacement;
	}
	foreach ( viewer in level.players )
	{
		if ( !isdefined( team ) || team == viewer.team )
			viewer thread maps\mp\gametypes\_hud_message::playerCardSplashNotify( card, player );
	}
}

mount()
{
	frame = spawn( "script_model", self.origin );
	frame setmodel( "bw_osprey" );
	frame.angles = self.angles;
	frame notsolid();
	frame linkto( self, "tag_origin", (0,0,-66), (0,0,0) );
	frame scriptmodelplayanim( "bw_osprey_spin" );
	foreach ( part in strtok( "tag_origin,origin_animate_jnt,tag_body,body_animate_jnt,main_rotor_jnt,tail_rotor_jnt", "," ) )
		self hidepart( part );
	self.bw_frame = frame;
	if ( level.bw_localAudio )
	{
		frame playsound( "bw_lift_fly" );
		frame maps\mp\bots\_bw_sound::motor( "bw_m_lift" );
	}
	else
		frame maps\mp\bots\_bw_sound::motor( "bw_rotors" );
	frame thread follow( self );
	self thread retireFrame( frame );
	self thread down();
}

// Keep the tiltrotor in view during fly-out and while a damaged vehicle
// spins down. The parenting entity can be removed without a death notify.
// A departing stock helicopter is hidden 30 seconds before deletion.
// Its visible body and engine must stop with the death event.
retireFrame( frame )
{
	level endon( "game_ended" );
	self waittill( "death" );
	if ( isdefined( frame ) )
		frame.bw_retired = true;
}

follow( carrier )
{
	self endon( "death" );
	while ( isdefined( carrier ) && !isdefined( self.bw_retired ) && !level.gameEnded )
		wait .05;
	if ( isdefined( self.bw_loop ) )
		self stoploopsound( self.bw_loop );
	self delete();
}

down()
{
	self endon( "death" );
	self endon( "leaving" );
	level endon( "game_ended" );
	self waittill( "crashing" );
	self impact();
}

impact()
{
	if ( !isdefined( self.bw_frame ) || isdefined( self.bw_falling ) )
		return;
	self.bw_falling = true;
	frame = self.bw_frame;
	if ( isdefined( frame.bw_loop ) )
	{
		frame stoploopsound( frame.bw_loop );
		frame.bw_loop = undefined;
	}
	if ( level.bw_localAudio )
		thread wreck( frame.origin );
	else
		frame playsound( "cobra_helicopter_crash" );
}

// Play the transient on a dedicated, unlinked emitter. The vehicle itself
// can be removed in the same tick as a fatal hit.
wreck( point )
{
	audio = spawn( "script_origin", point );
	audio playsound( "bw_lift_down" );
	until = gettime() + 10000;
	while ( gettime() < until && !level.gameEnded )
		wait .25;
	audio delete();
}
