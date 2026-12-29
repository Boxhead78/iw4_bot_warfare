// Field cues are part of the private character build. Avoid looking up
// unmounted names in a public release or on an unreviewed map.
setup()
{
	map = getdvar( "mapname" );
	level.bw_localAudio = tablelookup( "mp/bw_hounds.csv", 0, map, 1 ) == "bw_patrol" &&
		tablelookup( "mp/bw_hounds.csv", 0, map, 3 ) == "bw_sound";
	level.bw_barrelReplay = level.bw_localAudio && soundexists( "bw_roll_replay" );
	level.bw_cannonReport = soundexists( "weap_cobra_20mm_fire_npc" ) && soundexists( "weap_cobra_20mm_fire_plr" );
	level.bw_hindReport = soundexists( "weap_hind_rocket_fire" ) && soundexists( "weap_hind_rocket_loop_close" );
}

motor( name )
{
	if ( isdefined( self.bw_loop ) )
	{
		if ( self.bw_loop == name )
			return;
		self stoploopsound( self.bw_loop );
	}
	self.bw_loop = name;
	self playloopsound( name );
}

// Change pitch family when the unit actually moves, including bot pilots.
// A short coast keeps individual movement ticks from restarting the loop.
travel( source, idle, moving )
{
	self endon( "death" );
	self endon( "bw_removed" );
	level endon( "game_ended" );
	start = self.origin;
	coast = 0;
	source motor( idle );
	while ( !isdefined( self.bw_disposed ) )
	{
		wait .2;
		if ( isdefined( self.bw_disposed ) || !isdefined( source ) )
			return;
		if ( distancesquared( self.origin, start ) > 36 )
			coast = gettime() + 390;
		start = self.origin;
		if ( coast > gettime() )
			source motor( moving );
		else
			source motor( idle );
	}
}

// A remote camera suppresses its own vehicle model. IW4 also omits
// loops on that entity for the pilot. Use one moving source for all
// listeners so nearby players do not hear the same motor twice.
remote( s )
{
	rotor = s.id == "dragonfire" || s.id == "recon";
	if ( !rotor && ( s.id != "assaultdrone" || !level.bw_localAudio ) )
	{
		if ( level.bw_localAudio && s.id == "remote" )
			self playsound( "bw_f_sentry" );
		return;
	}

	source = self;
	if ( isdefined( s.internal ) )
	{
		s.engine = spawn( "script_origin", self.origin );
		source = s.engine;
	}
	if ( !level.bw_localAudio )
		source motor( "bw_rotors" );
	else if ( rotor )
		self thread travel( source, "bw_m_dragon", "bw_m_flight" );
	else
	{
		self playsound( "bw_f_tank" );
		self thread travel( source, "bw_m_treads", "bw_m_moving" );
	}
}

shutdown( s )
{
	if ( !isdefined( s.engine ) )
		return;
	if ( isdefined( s.engine.bw_loop ) )
		s.engine stoploopsound( s.engine.bw_loop );
	s.engine delete();
	s.engine = undefined;
}

// Play one continuous, spatial report per burst. The vehicle itself
// already carries its motor and can be hidden from the operator.
report( eye, weapon )
{
	if ( isdefined( self.bw_report ) )
	{
		self.bw_report.last = gettime();
		self.bw_report.offset = eye - self.origin;
		return;
	}

	state = spawnstruct();
	state.last = gettime();
	state.offset = eye - self.origin;
	state.world = "sentry_minigun_fire";
	if ( weapon == "cobra_20mm_mp" && level.bw_cannonReport )
		state.world = "weap_cobra_20mm_fire_npc";
	self.bw_report = state;
	level thread burst( self, state );
}

// The aircraft fires at 100 or 150 ms intervals. Keep both voices alive
// across that gap. This thread must survive the deletion of its source.
burst( unit, state )
{
	start = unit.origin + state.offset;
	world = spawn( "script_origin", start );
	if ( !isdefined( world ) )
	{
		unit.bw_report = undefined;
		return;
	}
	pilot = undefined;
	if ( state.world == "weap_cobra_20mm_fire_npc" && isdefined( unit.bw_session ) &&
		!unit.bw_session.bot && isdefined( unit.owner ) && !unit.owner istestclient() )
	{
		pilot = spawn( "script_origin", start );
		if ( isdefined( pilot ) )
		{
			pilot hide();
			pilot showtoplayer( unit.owner );
			pilot playloopsound( "weap_cobra_20mm_fire_plr" );
			world hide();
		}
	}
	world playloopsound( state.world );
	refresh = 0;
	while ( isdefined( unit ) && !level.gameEnded && !isdefined( unit.bw_disposed ) &&
		!isdefined( unit.bw_gone ) && !isdefined( unit.bw_leaving ) &&
		( !isdefined( unit.bw_session ) || !isdefined( unit.bw_session.closed ) ) &&
		isdefined( unit.owner ) && gettime() - state.last < 175 )
	{
		world.origin = unit.origin + state.offset;
		if ( isdefined( pilot ) )
		{
			pilot.origin = world.origin;
			if ( gettime() >= refresh )
			{
				foreach ( viewer in level.players )
				{
					if ( viewer != unit.owner && !viewer istestclient() )
						world showtoplayer( viewer );
				}
				refresh = gettime() + 250;
			}
		}
		wait 0.05;
	}
	if ( isdefined( pilot ) )
	{
		pilot stoploopsound( "weap_cobra_20mm_fire_plr" );
		pilot delete();
	}
	world stoploopsound( state.world );
	world delete();
	if ( isdefined( unit ) )
		unit.bw_report = undefined;
}

// IW4 plays the individual trigger reports on this hand-held weapon.
// Its turret motor events never fire here. Begin the sustained layer
// only after consecutive rounds, so a tap remains a single report.
watchBarrel( issued )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "bw_returnRotary" );
	level endon( "game_ended" );
	for ( ;; )
	{
		self waittill( "weapon_fired" );
		if ( !isdefined( self.bw_ordnance ) || self.bw_ordnance != issued )
			return;
		if ( self getcurrentweapon() != issued.weapon )
		{
			issued.lastShot = undefined;
			continue;
		}

		now = gettime();
		continuing = isdefined( issued.lastShot ) && now - issued.lastShot < 140;
		issued.lastShot = now;
		if ( continuing && !isdefined( issued.engine ) )
			level thread rotary( self, issued );
	}
}

// A local stereo loop and an attenuated world loop must never reach
// the same listener. Keep cleanup alive across owner death or removal.
rotary( owner, issued )
{
	world = spawn( "script_origin", owner geteye() );
	issued.engine = world;
	run = undefined;
	if ( level.bw_barrelReplay )
		run = owner rememberRun();
	world hide();
	local = undefined;
	if ( !owner istestclient() )
	{
		local = spawn( "script_origin", owner geteye() );
		local hide();
		local showtoplayer( owner );
		local playloopsound( "bw_roll_owner" );
	}
	world playloopsound( "bw_roll_world" );
	refresh = 0;
	while ( !level.gameEnded && isdefined( owner ) && isalive( owner ) &&
		isdefined( owner.bw_ordnance ) && owner.bw_ordnance == issued &&
		isdefined( issued.lastShot ) && gettime() - issued.lastShot < 140 &&
		owner getcurrentweapon() == issued.weapon )
	{
		if ( gettime() >= refresh )
		{
			foreach ( viewer in level.players )
			{
				if ( viewer != owner && !viewer istestclient() )
					world showtoplayer( viewer );
			}
			refresh = gettime() + 250;
		}
		world.origin = owner geteye();
		if ( isdefined( local ) )
			local.origin = world.origin;
		wait 0.05;
	}
	if ( isdefined( local ) )
	{
		local stoploopsound( "bw_roll_owner" );
		local delete();
	}
	world stoploopsound( "bw_roll_world" );
	world delete();
	issued.engine = undefined;
	// A score limit can stop the live device at impact. The archived gun
	// can continue firing into the slow-motion tail. Its pose owns the cut.
	if ( isdefined( run ) && !level.gameEnded )
	{
		run.stop = gettime();
		run.release = isdefined( owner ) && isalive( owner );
	}
	if ( level.gameEnded || !isdefined( owner ) )
		return;
	if ( !owner istestclient() && isalive( owner ) )
		owner playlocalsound( "bw_tail_owner" );
	foreach ( viewer in level.players )
	{
		if ( viewer != owner && !viewer istestclient() )
			owner playsoundtoplayer( "bw_tail_world", viewer );
	}
}

// IW4 archives the reports and poses, but personal loop emitters are
// absent from the death camera. Save only confirmed running intervals,
// on the shooter rather than on a slot that another client could take.
rememberRun()
{
	now = gettime();
	runs = [];
	if ( isdefined( self.bw_barrelRuns ) )
	{
		foreach ( old in self.bw_barrelRuns )
		{
			if ( isdefined( old.stop ) && old.stop >= now - 65000 )
				runs[runs.size] = old;
		}
	}
	run = spawnstruct();
	run.start = now;
	runs[runs.size] = run;
	self.bw_barrelRuns = runs;
	return run;
}

recordedRun( at )
{
	for ( i = self.bw_barrelRuns.size - 1; i >= 0; i-- )
	{
		run = self.bw_barrelRuns[i];
		if ( at < run.start )
			continue;
		if ( !isdefined( run.stop ) || at < run.stop )
			return run;
		break;
	}
	return undefined;
}

// Use the current archived instant, including any buffer trim. No fixed
// sleep can follow both an ordinary skip and the final slow-motion cut.
followBarrel( playback )
{
	self endon( "disconnect" );
	self endon( "killcam_ended" );
	wait 0.1;
	actor = undefined;
	foreach ( player in level.players )
	{
		if ( player getentitynumber() == self.forcespectatorclient )
			actor = player;
	}
	if ( !isdefined( actor ) || !isdefined( actor.bw_barrelRuns ) )
		return;
	while ( isdefined( actor ) && isdefined( self.killcam ) && self.killcam &&
		self.sessionstate == "spectator" && self.forcespectatorclient == actor getentitynumber() && self.archivetime > 0 )
	{
		at = gettime() - int( self.archivetime * 1000 + 0.5 );
		run = actor recordedRun( at );
		if ( isdefined( playback.run ) && ( !isdefined( run ) || playback.run != run ) )
		{
			self stoplocalsound( "bw_roll_replay" );
			last = playback.run;
			playback.run = undefined;
			if ( !isdefined( run ) && isdefined( last.stop ) && last.release &&
				at >= last.stop && at < last.stop + 100 )
			{
				self playlocalsound( "bw_tail_owner" );
				playback.tail = true;
			}
		}
		if ( isdefined( run ) && !isdefined( playback.run ) )
		{
			self playlocalsound( "bw_roll_replay" );
			playback.run = run;
		}
		wait 0.05;
	}
	self endMotorReplay( playback );
}

endMotorReplay( playback )
{
	if ( isdefined( playback.run ) )
		self stoplocalsound( "bw_roll_replay" );
	if ( isdefined( playback.tail ) )
		self stoplocalsound( "bw_tail_owner" );
	playback.run = undefined;
	playback.tail = undefined;
}

watchReplay()
{
	self endon( "disconnect" );
	if ( !level.bw_barrelReplay )
		return;
	for ( ;; )
	{
		self waittill( "begin_killcam" );
		playback = spawnstruct();
		self thread followBarrel( playback );
		self waittill( "killcam_ended" );
		self endMotorReplay( playback );
	}
}

// Death, melee contact and alert calls have distinct recording banks.
// Pick a different take when the same dog repeats a movement.
voice( event, count )
{
	next = randomint( count );
	if ( isdefined( self.bw_lastTake ) && isdefined( self.bw_lastTake[event] ) && self.bw_lastTake[event] == next )
		next = ( next + 1 ) % count;
	if ( !isdefined( self.bw_lastTake ) )
		self.bw_lastTake = [];
	self.bw_lastTake[event] = next;
	name = "bw_pack_" + event + next;
	if ( isdefined( self.bw_rig ) )
		self.bw_rig playsound( name );
	else
		self playsound( name );
}
