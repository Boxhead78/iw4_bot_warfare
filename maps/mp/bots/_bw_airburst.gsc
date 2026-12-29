// Optional 25 mm launcher. Keep the range and fuse on the server. An
// unprogrammed shell, a blocked arc or a direct hit stays with IW4.
#include maps\mp\_utility;

setup()
{
	if ( !maps\mp\bots\_bw_secondary::known( "xm25" ) || !level.bw_side["xm25"].active )
		return;
	level.bw_airburstGun = level.bw_side["xm25"].weapon;
	level.bw_airburstFx = loadfx( "explosions/grenadeexp_default" );
	foreach ( key in strtok( "25mm,dist,targ,0,1,2,3,4,5,6,7,8,9", "," ) )
		precacheshader( "bw_q8_xm25_" + key );
}

watch()
{
	self endon( "disconnect" );
	level endon( "game_ended" );
	if ( !self istestclient() )
		level thread instruments( self );
	for ( ;; )
	{
		self waittill( "missile_fire", shell, gun );
		if ( !isdefined( shell ) || !isdefined( gun ) || gun != level.bw_airburstGun )
			continue;
		if ( self istestclient() )
		{
			// A bot may program a round only for an opponent that the
			// actual line of fire currently intersects.
			eye = self geteye();
			end = eye + anglestoforward( self getplayerangles() ) * 8192;
			trace = bullettrace( eye, end, true, self );
			if ( !isdefined( trace["entity"] ) || !isplayer( trace["entity"] ) ||
				!isalive( trace["entity"] ) || ( level.teambased && trace["entity"].team == self.team ) )
				continue;
			fuse = distance( eye, trace["position"] ) - 35;
		}
		else
		{
			if ( !isdefined( self.bw_airburstRange ) || self playerads() < .90 )
				continue;
			fuse = self.bw_airburstRange;
		}
		if ( fuse >= 150 && fuse <= 8192 )
			shell thread programmed( self, gun, fuse );
	}
}

programmed( owner, gun, fuse )
{
	self endon( "death" );
	level endon( "game_ended" );
	origin = self.origin;
	previous = origin;
	for ( i = 0; i < 80; i++ )
	{
		wait .05;
		if ( !isdefined( self ) || !isdefined( owner ) )
			return;
		current = self.origin;
		step = distance( previous, current );
		previous = current;
		remaining = fuse - distance( origin, current );
		if ( remaining > step )
			continue;
		if ( step <= 0 )
			return;
		// The engine moves about three metres per server frame. Interpolate
		// the point and let any earlier impact take priority over the fuse.
		point = origin + vectornormalize( current - origin ) * fuse;
		if ( remaining > 0 && !bullettracepassed( current, point, true, self ) )
			return;
		playfx( level.bw_airburstFx, point, (0,0,1) );
		thread playsoundinspace( "grenade_explode_default", point );
		self radiusdamage( point, 150, 55, 35, owner, "MOD_PROJECTILE_SPLASH", gun );
		self delete();
		return;
	}
}

panel( x, y, w, h, key )
{
	hud = newclienthudelem( self );
	hud.alignx = "center";
	hud.aligny = "middle";
	hud.horzalign = "center";
	hud.vertalign = "middle";
	hud.x = x;
	hud.y = y;
	hud.sort = 5;
	hud.hidewheninmenu = true;
	hud.archived = false;
	hud setshader( "bw_q8_xm25_" + key, w, h );
	return hud;
}

readout()
{
	parts = [];
	parts[0] = self panel( -110, -92, 56, 14, "dist" );
	parts[1] = self panel( -110, -75, 56, 14, "targ" );
	parts[2] = self panel( 110, 97, 64, 16, "25mm" );
	for ( n = 0; n < 6; n++ )
	{
		x = -73 + (n % 3) * 10;
		y = -92 + int( n / 3 ) * 17;
		parts[parts.size] = self panel( x, y, 14, 14, "0" );
	}
	return parts;
}

number( parts, index, range )
{
	first = 3 + index * 3;
	available = isdefined( range );
	if ( index )
		parts[1].alpha = int( available );
	val = 0;
	if ( available )
		val = int( range * 0.0254 + 0.5 );
	for ( n = 2; n >= 0; n-- )
	{
		hud = parts[first+n];
		hud.alpha = int( available );
		if ( !available )
			continue;
		hud setshader( "bw_q8_xm25_" + (val % 10), 14, 14 );
		val = int( val / 10 );
	}
}

instruments( player )
{
	view = undefined;
	last = undefined;
	pressed = false;
	for ( ;; )
	{
		playing = isdefined( player ) && !level.gameEnded;
		if ( !playing || !isalive( player ) || player getcurrentweapon() != level.bw_airburstGun ||
			player playerads() < .90 )
		{
			if ( isdefined( view ) )
			{
				foreach ( item in view )
				{
					if ( isdefined( item ) )
						item destroy();
				}
				view = undefined;
				last = undefined;
				if ( isdefined( player ) )
					player.bw_airburstRange = undefined;
			}
			if ( !playing )
				return;
			pressed = false;
			wait .1;
			continue;
		}
		if ( !isdefined( view ) )
		{
			view = player readout();
			number( view, 1, undefined );
		}
		eye = player geteye();
		end = eye + anglestoforward( player getplayerangles() ) * 8192;
		trace = bullettrace( eye, end, false, player );
		range = int( distance( eye, trace["position"] ) );
		if ( !isdefined( last ) || range != last )
		{
			number( view, 0, range );
			last = range;
		}
		if ( !pressed && player usebuttonpressed() )
		{
			// A second press clears the mark. Lock one metre past cover.
			if ( isdefined( player.bw_airburstRange ) )
				player.bw_airburstRange = undefined;
			else if ( trace["fraction"] < 1 && range >= 111 && range < 8153 )
				player.bw_airburstRange = range + 39;
			number( view, 1, player.bw_airburstRange );
		}
		pressed = player usebuttonpressed();
		wait .05;
	}
}