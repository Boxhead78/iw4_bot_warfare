/*
	_bot_internal
	Author: INeedGames
	Date: 09/26/2020
	The interal workings of the bots.
	Bots will do the basics, aim, move.
*/

#include common_scripts\utility;
#include maps\mp\_utility;
#include maps\mp\gametypes\_hud_util;
#include maps\mp\bots\_bot_utility;

/*
	When a bot is added (once ever) to the game (before connected).
	We init all the persistent variables here.
*/
added()
{
	self endon( "disconnect" );
	
	self.pers[ "bots" ] = [];
	
	self.pers[ "bots" ][ "skill" ] = [];
	self.pers[ "bots" ][ "skill" ][ "base" ] = 7; // a base knownledge of the bot
	self.pers[ "bots" ][ "skill" ][ "aim_time" ] = 0.05; // how long it takes for a bot to aim to a location
	self.pers[ "bots" ][ "skill" ][ "init_react_time" ] = 0; // the reaction time of the bot for inital targets
	self.pers[ "bots" ][ "skill" ][ "reaction_time" ] = 0; // reaction time for the bots of reoccuring targets
	self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ] = 2500; // how long a bot ads's when they cant see the target
	self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] = 10000; // how long a bot will look at a target's last position
	self.pers[ "bots" ][ "skill" ][ "remember_time" ] = 25000; // how long a bot will remember a target before forgetting about it when they cant see the target
	self.pers[ "bots" ][ "skill" ][ "fov" ] = -1; // the fov of the bot, -1 being 360, 1 being 0
	self.pers[ "bots" ][ "skill" ][ "dist_max" ] = 100000 * 2; // the longest distance a bot will target
	self.pers[ "bots" ][ "skill" ][ "dist_start" ] = 100000; // the start distance before bot's target abilitys diminish
	self.pers[ "bots" ][ "skill" ][ "spawn_time" ] = 0; // how long a bot waits after spawning before targeting, etc
	self.pers[ "bots" ][ "skill" ][ "help_dist" ] = 10000; // how far a bot has awareness
	self.pers[ "bots" ][ "skill" ][ "semi_time" ] = 0.05; // how fast a bot shoots semiauto
	self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ] = 1; // fallback fire time after losing sight; confirmed kills use their own short stop
	self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] = 1; // how long a bot correct's their aim after targeting
	self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ] = 1; // how far a bot's incorrect aim is
	self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] = 0.05; // how often a bot changes their bone target
	self.pers[ "bots" ][ "skill" ][ "bones" ] = "j_head"; // a list of comma seperated bones the bot will aim at
	self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ] = 0.5; // a factor of how much ads to reduce when adsing
	self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ] = 0.5; // a factor of how much more aimspeed delay to add
	
	self.pers[ "bots" ][ "behavior" ] = [];
	self.pers[ "bots" ][ "behavior" ][ "strafe" ] = 50; // percentage of how often the bot strafes a target
	self.pers[ "bots" ][ "behavior" ][ "nade" ] = 50; // percentage of how often the bot will grenade
	self.pers[ "bots" ][ "behavior" ][ "sprint" ] = 50; // percentage of how often the bot will sprint
	self.pers[ "bots" ][ "behavior" ][ "camp" ] = 50; // percentage of how often the bot will camp
	self.pers[ "bots" ][ "behavior" ][ "follow" ] = 50; // percentage of how often the bot will follow
	self.pers[ "bots" ][ "behavior" ][ "crouch" ] = 10; // percentage of how often the bot will crouch
	self.pers[ "bots" ][ "behavior" ][ "switch" ] = 1; // percentage of how often the bot will switch weapons
	self.pers[ "bots" ][ "behavior" ][ "class" ] = 1; // percentage of how often the bot will change classes
	self.pers[ "bots" ][ "behavior" ][ "jump" ] = 100; // percentage of how often the bot will jumpshot and dropshot
	
	self.pers[ "bots" ][ "behavior" ][ "quickscope" ] = false; // is a quickscoper
	self.pers[ "bots" ][ "behavior" ][ "initswitch" ] = 10; // percentage of how often the bot will switch weapons on spawn

	// Weak profiles use one consistent human-looking weakness for the match.
	// Only 20-35% keep the traditional slow reaction; the rest acquire targets
	// quickly but deliberately miss a portion of their opening shots.
	self.pers[ "bots" ][ "behavior" ][ "slow_reaction_chance" ] = randomintrange( 20, 36 );
	self.pers[ "bots" ][ "behavior" ][ "slow_reaction" ] = randomint( 100 ) < self.pers[ "bots" ][ "behavior" ][ "slow_reaction_chance" ];
	self.pers[ "bots" ][ "behavior" ][ "fire_profile_roll" ] = randomint( 100 );
	self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] = undefined;
	self.pers[ "bots" ][ "human_aim" ] = undefined;

	self.pers[ "bots" ][ "unlocks" ] = [];
	self BotInitPersonality();
	self BotInitHumanAimProfile();
}

/*
	Gives every bot one persistent way of moving a mouse. Difficulty still
	controls awareness and accuracy; this profile controls how the correction is
	delivered, so equally skilled bots do not all snap and settle identically.
*/
BotInitHumanAimProfile()
{
	if ( isdefined( self.pers[ "bots" ][ "human_aim" ] ) )
	{
		return;
	}

	profile = spawnstruct();
	roll = randomint( 100 );
	if ( isdefined( self.bwl_identity ) && self.bwl_identity.size == 14 && isdefined( level.bw_roster ) )
		roll = int( self.bwl_identity[13] );
	profile.roll = roll;

	if ( roll < 28 )
	{
		profile.name = "steady_tracker";
		profile.turn_scale = randomfloatrange( 0.84, 0.97 );
		profile.response_scale = randomfloatrange( 0.88, 0.98 );
		profile.reaction_scale = randomfloatrange( 0.90, 1.04 );
		profile.acquisition_scale = randomfloatrange( 0.80, 1.00 );
		profile.settle_scale = randomfloatrange( 1.00, 1.18 );
		profile.head_bias = 0;
		profile.preaim_chance = 46;
	}
	else if ( roll < 52 )
	{
		profile.name = "angle_holder";
		profile.turn_scale = randomfloatrange( 0.78, 0.91 );
		profile.response_scale = randomfloatrange( 0.84, 0.94 );
		profile.reaction_scale = randomfloatrange( 0.82, 0.96 );
		profile.acquisition_scale = randomfloatrange( 0.65, 0.86 );
		profile.settle_scale = randomfloatrange( 0.92, 1.08 );
		profile.head_bias = 8;
		profile.preaim_chance = 78;
	}
	else if ( roll < 70 )
	{
		profile.name = "flick_corrector";
		profile.turn_scale = randomfloatrange( 1.02, 1.14 );
		profile.response_scale = randomfloatrange( 1.00, 1.10 );
		profile.reaction_scale = randomfloatrange( 0.88, 1.02 );
		profile.acquisition_scale = randomfloatrange( 1.12, 1.38 );
		profile.settle_scale = randomfloatrange( 0.78, 0.94 );
		profile.head_bias = 4;
		profile.preaim_chance = 38;
	}
	else if ( roll < 88 )
	{
		profile.name = "body_first";
		profile.turn_scale = randomfloatrange( 0.86, 1.00 );
		profile.response_scale = randomfloatrange( 0.90, 1.02 );
		profile.reaction_scale = randomfloatrange( 0.94, 1.10 );
		profile.acquisition_scale = randomfloatrange( 0.86, 1.08 );
		profile.settle_scale = randomfloatrange( 1.02, 1.20 );
		profile.head_bias = -32;
		profile.preaim_chance = 50;
	}
	else
	{
		profile.name = "cautious_scanner";
		profile.turn_scale = randomfloatrange( 0.76, 0.90 );
		profile.response_scale = randomfloatrange( 0.80, 0.92 );
		profile.reaction_scale = randomfloatrange( 1.02, 1.18 );
		profile.acquisition_scale = randomfloatrange( 0.90, 1.12 );
		profile.settle_scale = randomfloatrange( 1.08, 1.28 );
		profile.head_bias = -10;
		profile.preaim_chance = 62;
	}

	profile.nav_aim_time = randomfloatrange( 0.24, 0.38 );
	profile.mantle_aim_time = randomfloatrange( 0.18, 0.28 );
	profile.bone_hold_scale = randomfloatrange( 0.90, 1.22 );
	profile.tracking_filter = randomfloatrange( 0.42, 0.78 );
	profile.lead_scale = randomfloatrange( 0.87, 1.05 );
	profile.flick_tail = randomfloatrange( 0.18, 0.55 );
	self.pers[ "bots" ][ "human_aim" ] = profile;
}

/*
	When a bot connects to the game.
	This is called when a bot is added and when multiround gamemode starts.
*/
connected()
{
	self endon( "disconnect" );
	
	self.bot = spawnstruct();

	self resetBotVars();
	self BotInitPersonality();
	self BotInitHumanAimProfile();
	self botSelectFireProfile();
	self thread BotAiSnapshotLoop();
	self BotAiWrite( "lifecycle", "connect", "initialized", "skill=" + self.pers[ "bots" ][ "skill" ][ "base" ] +
		",skill9_roll=" + self BotGetSkill9Roll() +
		",skill9_profile=" + self BotGetSkill9Profile() +
		",archetype=" + self BotGetArchetype() + ",trait=" + self.pers[ "bots" ][ "personality" ].trait +
		",combat_class=" + self BotGetCombatClass() + ",fire_profile=" + self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] +
		",aim_profile=" + self.pers[ "bots" ][ "human_aim" ].name );

	self thread onPlayerSpawned();
}

/*
	The callback hook for when the bot gets killed.
*/
onKilled( eInflictor, eAttacker, iDamage, sMeansOfDeath, sWeapon, vDir, sHitLoc, timeOffset, deathAnimDuration )
{
}

/*
	The callback hook when the bot gets damaged.
*/
onDamage( eInflictor, eAttacker, iDamage, iDFlags, sMeansOfDeath, sWeapon, vPoint, vDir, sHitLoc, timeOffset )
{
	if ( iDamage > 0 && isdefined( self.bot ) && isdefined( eAttacker ) && eAttacker != self )
		self.bot.last_hit_at = gettime();
}

/*
	Receives the bot's hitmarker feedback. A confirmed hit does not create a new
	target, but it tightens, corrects and extends an already active blind-fire burst.
*/
onHitTarget( victim, damage, cause )
{
	if ( cause != "MOD_RIFLE_BULLET" && cause != "MOD_PISTOL_BULLET" && cause != "MOD_HEAD_SHOT" )
		return;

	if ( damage <= 0 || !isdefined( victim ) || !isdefined( self.bot ) || !isalive( self ) )
		return;

	now = gettime();
	if ( isdefined( self.bot.area_burst ) )
	{
		self areaMarker( self.bot.area_burst, now );
		return;
	}

	obj = self.bot.target;
	if ( !isdefined( obj ) || !isdefined( obj.entity ) )
		return;
	// A stray hit during a blind burst confirms the lane just as well as a
	// hit on the original contact. Never acquire the other player by ID.
	if ( obj.entity != victim && ( !obj.no_trace_time || obj.suppress_fire_until <= now ) )
		return;

	obj.hit_confirmed_until = now + 850;

	if ( self.bot.weapon_personality == "hitmarker_chaser" && self BotAiRateAllowed( "hit_chase", 500 ) )
	{
		self BotAiWrite( "combat", "hit_feedback", "chase", "target=" + victim getentitynumber() + ",damage=" + damage );
	}

	if ( !obj.no_trace_time )
	{
		return;
	}

	wasSuppressing = isdefined( obj.suppress_fire_until ) && obj.suppress_fire_until > now;
	wasFinishingBurst = isdefined( self.bot.after_target ) && self.bot.after_target == victim;

	if ( !wasSuppressing && !wasFinishingBurst )
	{
		return;
	}

	// A hitmarker confirms the lane at which the bot is already firing. It may
	// guide bounded corrections, but it never restores visible-target tracking.
	if ( !getdvarint( "bots_play_suppressive_fire" ) || obj.no_trace_time >= 2700 )
		return;
	eye = self geteye();
	lastAim = obj.last_seen_aim_pos;
	if ( !isdefined( lastAim ) )
		lastAim = obj.last_seen_pos + ( 0, 0, 44 );

	forward = anglestoforward( self getplayerangles() );
	along = vectordot( lastAim - eye, forward );
	if ( along <= 0 )
		return;

	confirmedLane = eye + forward * along;
	if ( distancesquared( confirmedLane, lastAim ) > 125 * 125 )
		return;

	obj.suppress_decided = true;
	obj.suppress_confirmed_until = now + 1100;
	obj.suppress_hard_until = now - obj.no_trace_time + 2700;
	feedbackAim = obj.last_seen_aim_pos;

	if ( isdefined( obj.suppress_feedback_pos ) )
	{
		feedbackAim = obj.suppress_feedback_pos;
	}
	else if ( !isdefined( feedbackAim ) )
	{
		feedbackAim = obj.last_seen_pos + ( 0, 0, self getplayerviewheight() );
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	correction = 0.24 + skill * 0.035;

	if ( self.bot.weapon_personality == "hitmarker_chaser" || self.bot.weapon_personality == "wallbang_specialist" )
	{
		correction += 0.10;
	}

	feedbackDelta = ( confirmedLane - feedbackAim ) * correction;
	maxStep = 12 + skill * 2;

	if ( lengthsquared( feedbackDelta ) > maxStep * maxStep )
	{
		feedbackDelta = vectornormalize( feedbackDelta ) * maxStep;
	}

	feedbackNoise = 13 - skill;
	obj.suppress_feedback_pos = feedbackAim + feedbackDelta + ( randomfloatrange( 0 - feedbackNoise, feedbackNoise ),
			randomfloatrange( 0 - feedbackNoise, feedbackNoise ), randomfloatrange( 0 - feedbackNoise * 0.35, feedbackNoise * 0.35 ) );
	obj.suppress_feedback_until = now + 900;
	extension = now + randomintrange( 500, 1101 );

	if ( extension > obj.suppress_hard_until )
	{
		extension = obj.suppress_hard_until;
	}

	if ( obj.suppress_fire_until < extension )
	{
		obj.suppress_fire_until = extension;
	}

	obj.suppress_aim_offset *= 0.28;
	obj.suppress_next_jitter = now + 180;
	self BotAiWrite( "combat", "hit_feedback", "blind_confirmed", "target=" + victim getentitynumber() + ",damage=" + damage +
		",fire_left_ms=" + ( obj.suppress_fire_until - now ) + ",hard_left_ms=" + ( obj.suppress_hard_until - now ) + ",correction=" + correction );

}

/*
	Stops firing at a confirmed kill after a small profile-specific reaction tail.
	The kill callback is authoritative, unlike ordinary loss of line of sight.
*/
onKilledTarget( victim, weapon )
{
	if ( !isdefined( victim ) || !isdefined( self.bot ) || !isalive( self ) )
	{
		return;
	}

	victimId = victim getentitynumber();
	if ( isdefined( self.bot.area_burst ) && self.bot.area_burst.last_request + 200 >= gettime() &&
		self.bot.area_burst.weapon == weapon )
	{
		self stopAreaFire( "kill_confirmed" );
		return;
	}
	engaged = self.bot.fire_target_active == victimId || self.bot.fire_request_target == victimId || self.bot.turret_fire_target == victimId;

	if ( !engaged && isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && self.bot.target.entity == victim )
	{
		engaged = true;
	}

	if ( !engaged && isdefined( self.bot.after_target ) && self.bot.after_target == victim )
	{
		engaged = true;
	}

	if ( !engaged )
	{
		return;
	}

	aimPos = self geteye() + anglestoforward( self getplayerangles() ) * 640;
	if ( isdefined( self.bot.after_target_pos ) && isdefined( self.bot.after_target ) && self.bot.after_target == victim )
		aimPos = self.bot.after_target_pos;

	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && self.bot.target.entity == victim && isdefined( self.bot.target.last_seen_aim_pos ) )
	{
		aimPos = self.bot.target.last_seen_aim_pos;
	}

	mode = self.bot.fire_mode_active;
	tail = 0;

	if ( self.bot.fire_input_down && self.bot.fire_target_active == victimId )
	{
		switch ( mode )
		{
			case "mag_dump":
			case "hip_spray":
			case "panic_spray":
			case "panic_secondary":
				tail = randomintrange( 120, 301 );
				break;

			case "sustained_aim":
			case "tracking_fire":
			case "run_and_gun":
			case "anchor_fire":
			case "hit_chase":
				tail = randomintrange( 70, 181 );
				break;

			case "suppressive":
			case "wallbang":
			case "wallbang_ready":
			case "prefire":
				tail = randomintrange( 80, 221 );
				break;

			default:
				tail = randomintrange( 20, 101 );
				break;
		}
	}

	now = gettime();
	self.bot.kill_confirmed_target = victimId;
	self.bot.kill_confirmed_aim_pos = aimPos;
	self.bot.kill_confirmed_fire_until = now + tail;
	self.bot.kill_confirmed_look_until = self.bot.kill_confirmed_fire_until + randomintrange( 100, 251 );

	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && self.bot.target.entity == victim )
	{
		self.bot.target.suppress_fire_until = 0;
		self.bot.target.suppress_hard_until = 0;
		self.bot.target = undefined;
	}

	self clear_bot_after_target();

	if ( self.bot.turret_fire_target == victimId )
	{
		self botSetStationaryTurretFire( false, victimId );
	}

	self BotAiWrite( "combat", "kill_confirmed", "disengage", "target=" + victimId + ",weapon=" + weapon +
		",mode=" + mode + ",tail_ms=" + tail + ",look_ms=" + ( self.bot.kill_confirmed_look_until - now ) );
}

/*
	We clear all of the script variables and other stuff for the bots.
*/
resetBotVars()
{
	self.bot.script_target = undefined;
	self.bot.script_target_offset = undefined;
	self.bot.targets = [];
	self.bot.target = undefined;
	self.bot.target_this_frame = undefined;
	self.bot.jav_loc = undefined;
	self.bot.flash_coast_until = undefined;
	self.bot.damage_cue_at = undefined;
	self.bot.radar_next = undefined;
	self.bot.heartbeat_next = undefined;
	self.bot.next_fallback = undefined;
	self.bot.cue_until = 0;
	self.bot.cue_ready = 0;
	self.bot.area_burst = undefined;
	self.bot.area_next = 0;
	self.bot.area_decision = -1;
	self.bot.case_notice = undefined;
	self.bot.cue_pos = undefined;
	self.bot.blinded = undefined;
	self.bot.switch_candidate = undefined;
	self.bot.focus_since = 0;
	self.bot.bw_run_stage = 0;
	self.bot.bw_logged_stage = 0;
	self.bot.bw_focus_ready = 0;
	self.bot.last_hit_at = undefined;
	self.bot.last_visual_at = undefined;
	self.bot.last_visual_pos = undefined;

	self.bot.after_target = undefined;
	self.bot.after_target_pos = undefined;
	self.bot.kill_confirmed_target = -1;
	self.bot.kill_confirmed_aim_pos = undefined;
	self.bot.kill_confirmed_fire_until = 0;
	self.bot.kill_confirmed_look_until = 0;
	
	self.bot.script_aimpos = undefined;
	self.bot.aim_angle_velocity = ( 0, 0, 0 );
	self.bot.remote_platform = undefined;
	self.bot.remote_platform_origin = undefined;
	self.bot.remote_platform_time = 0;
	self.bot.remote_platform_velocity = ( 0, 0, 0 );
	self.bot.grenade_aim_pos = undefined;
	self.bot.grenade_aim_nade = undefined;
	self.bot.grenade_cooldown = 0;
	self.bot.throwingknife_cooldown = 0;
	self.bot.air_escape_active = false;
	self.bot.air_cover_wp = -1;
	self.bot.air_cover_failed_wp = -1;
	self.bot.air_cover_failed_until = 0;
	self.bot.air_escape_retry_time = 0;
	self.bot.air_attack_active = false;
	self.bot.air_attack_target = undefined;
	self.bot.air_attack_cooldown = 0;
	self.bot.aa_class_check_time = 0;
	self.bot.vehicle_attack_active = false;
	self.bot.vehicle_attack_target = undefined;
	self.bot.vehicle_attack_cooldown = 0;
	self.bot.intent_name = "none";
	self.bot.intent_priority = 0;
	self.bot.intent_until = 0;
	self.bot.intent_hard_until = 0;
	self.bot.intent_reason = "";
	self.bot.mode_role_mode = "none";
	self.bot.mode_role_state = "";
	self.bot.mode_role_name = "none";
	self.bot.mode_role_until = 0;
	self.bot.order_changed_at = undefined;
	self.bot.personality_state = "calm";
	self.bot.personality_state_until = 0;
	self.bot.personality_life_kills = 0;
	self.bot.random_obj_action = undefined;
	self.bot.stationary_turret = undefined;
	self.bot.stationary_turret_forward = undefined;
	self.bot.stationary_turret_action = "combat";
	self.bot.turret_retry_time = 0;
	self.bot.turret_hold_until = 0;
	self.bot.turret_leave_time = 0;
	self.bot.turret_mount_started = 0;
	self.bot.turret_planned_duration = 0;
	self.bot.turret_fire_down = false;
	self.bot.turret_fire_target = -1;
	self.bot.turret_fire_started = 0;
	self.bot.turret_fire_refresh_time = 0;
	self.bot.turret_last_threat_time = 0;
	self.bot.turret_rear_threat_until = 0;
	self.bot.turret_exit_requested = false;
	self.bot.turret_exit_reason = "turret_complete";
	self.bot.turret_scan_phase = randomint( 4 );
	if ( !isdefined( self.pers[ "bots" ][ "waypointdanger" ] ) )
	{
		self.pers[ "bots" ][ "waypointdanger" ] = [];
	}
	self.bot.peek_side = 0;
	self.bot.peek_switch_time = 0;
	self.bot.peek_force_switch = false;
	
	self.bot.script_goal = undefined;
	self.bot.script_goal_dist = 0.0;
	
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
	self.bot.towards_goal = undefined;
	self.bot.astar = [];
	self.bot.moveto = self.origin;
	self.bot.mantle_aim_pos = undefined;
	self.bot.mantle_active_until = 0;
	self.bot.mantle_cooldown_until = 0;
	self.bot.mantle_check_time = 0;
	self.bot.mantle_check_goal = undefined;
	self.bot.mantle_blocked_until = 0;
	self.bot.mantle_goal = undefined;
	self.bot.mantle_attempt_id = 0;
	self.bot.mantle_move_scale = 127;
	self.bot.mantle_failed_goal = undefined;
	self.bot.mantle_failed_until = 0;
	self.bot.mantle_fail_count = 0;
	self.bot.glass_aim_pos = undefined;
	self.bot.glass_break_until = 0;
	self.bot.glass_break_cooldown = 0;
	self.bot.glass_break_attempt_id = 0;
	self.bot.glass_failed_pos = undefined;
	self.bot.glass_fail_count = 0;
	self.bot.glass_attempt_at = 0;
	self.bot.glass_avoid_until = 0;
	self.bot.glass_avoid_pos = undefined;
	self.bot.repeat_failures = 0;
	self.bot.nav_failed_pos = undefined;
	self.bot.failed_wp = undefined;
	self.bot.failed_from = -1;
	self.bot.nav_failed_until = 0;
	self.bot.recovery_origin = undefined;
	self.bot.recovery_until = 0;
	self.bot.nav_look_pos = undefined;
	self.bot.nav_look_until = 0;
	self.bot.nav_next_glance = gettime() + randomintrange( 2200, 4600 );
	self.bot.nav_preaim_wp = -1;
	self.bot.nav_preaim_until = 0;
	self.bot.stop_move = false;
	map = getdvar( "mapname" );
	self.bot.edge_map = "";
	if ( map == "mp_aground_ss" || map == "mp_restrepo_ss" || map == "mp_box_hjacked" || map == "mp_bo2carrier" || map == "mp_bo2yemen" || map == "mp_summit" || map == "mp_creek" )
		self.bot.edge_map = map;
	self.bot.greedy_path = false;
	if ( !isdefined( self.pers[ "bots" ][ "route_epoch" ] ) )
	{
		self.pers[ "bots" ][ "route_epoch" ] = 0;
	}

	self.bot.route_seed = randomint( 100 ) + ( self getentitynumber() * 31 ) + ( self.pers[ "bots" ][ "route_epoch" ] * 53 );
	self.bot.route_style = self BotGetRouteStyle();
	self.bot.life_spawn_origin = self.origin;
	self.bot.life_active_time = 0;
	self.bot.fast_travel_enabled = randomint( 100 ) < 35 + int( self BotGetPersonalityValue( "mobility" ) * 0.25 );
	self.bot.fast_travel_until = 0;
	self.bot.fast_travel_next = 0;
	self.bot.fast_travel_sprint_time = 0;
	self.bot.climbing = false;
	self.bot.prone_route = false;
	self.bot.ladder_nav_active = false;
	self.bot.ladder_nav_started = 0;
	self.bot.ladder_nav_goal = undefined;
	self.bot.wantsprint = false;
	self.bot.last_next_wp = -1;
	self.bot.last_second_next_wp = -1;
	
	self.bot.isfrozen = false;
	self.bot.sprintendtime = -1;
	self.bot.isreloading = false;
	self.bot.reload_emergency_swap = false;
	self.bot.issprinting = false;
	self.bot.isfragging = false;
	self.bot.issmoking = false;
	self.bot.isfraggingafter = false;
	self.bot.issmokingafter = false;
	self.bot.isknifing = false;
	self.bot.isknifingafter = false;
	self.bot.knifing_target = undefined;
	
	self.bot.semi_time = false;
	self.bot.cycle_until = 0;
	self.bot.manual_ms = 0;
	self.bot.cycle_weapon = "none";
	self.bot.jump_time = undefined;
	self.bot.last_fire_time = -1;
	self.bot.fire_controller_running = false;
	self.bot.fire_request_until = 0;
	self.bot.fire_request_mode = "none";
	self.bot.fire_request_weapon = "none";
	self.bot.fire_request_target = -1;
	self.bot.fire_mode_active = "none";
	self.bot.fire_weapon_active = "none";
	self.bot.fire_weapon_personality_active = "balanced_fire";
	self.bot.fire_target_active = -1;
	self.bot.fire_input_down = false;
	self.bot.fire_hold_until = 0;
	self.bot.fire_min_commit_until = 0;
	self.bot.fire_pause_until = 0;
	self.bot.fire_pause_duration = 0;
	self.bot.fire_segment_started = 0;
	self.bot.weapon_personality = "balanced_fire";
	self.bot.ai_uav_log_target = undefined;
	self.bot.force_combat_strafe_until = 0;
	self.bot.shield_guard_until = 0;

	self.bot.is_cur_full_auto = false;
	self.bot.cur_weap_dist_multi = 1;
	self.bot.is_cur_sniper = false;
	self.bot.is_cur_akimbo = false;
	
	self.bot.prio_objective = false;
	self.bot.objective_run = undefined;
	
	self.bot.rand = randomint( 100 );
	
	self BotBuiltinBotStop();
}

/*
	When the bot spawns.
*/
onPlayerSpawned()
{
	self endon( "disconnect" );
	
	for ( ;; )
	{
		self waittill( "spawned_player" );
		
		self resetBotVars();
		self thread onWeaponChange();
		self thread onLastStand();
		
		self thread reload_watch();
		self thread sprint_watch();
		
		self thread watchUsingRemote();
		
		self thread spawned();
	}
}

/*
	Sets the factor of distance for a weapon
*/
SetWeaponDistMulti( weap )
{
	if ( weap == "none" )
	{
		return 1;
	}
	
	switch ( weaponclass( weap ) )
	{
		case "rifle":
			return 0.9;
			
		case "smg":
			return 0.7;
			
		case "pistol":
			return 0.5;
			
		default:
			return 1;
	}
}

/*
	Is the weap a sniper
*/
IsWeapSniper( weap )
{
	if ( weap == "none" )
	{
		return false;
	}
	
	if ( weaponclass( weap ) != "sniper" )
	{
		return false;
	}
	
	return true;
}

/*
	When the bot changes weapon.
*/
onWeaponChange()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	first = true;
	
	for ( ;; )
	{
		newWeapon = undefined;
		
		if ( first )
		{
			first = false;
			newWeapon = self getcurrentweapon();
		}
		else
		{
			self waittill( "weapon_change", newWeapon );
		}
		
		self.bot.cycle_until = 0;
		if ( self.bot.manual_ms > 0 && newWeapon != "none" && weaponclass( newWeapon ) == "pistol" )
		{
			// The pistol becomes current before the raise animation permits
			// the first shot. Discard the old long gun's remaining cycle.
			self.bot.cycle_until = gettime() + 400;
			if ( issubstr( newWeapon, "_bw" ) )
				self.bot.cycle_until += 100;
		}
		self.bot.cycle_weapon = newWeapon;
		self.bot.manual_ms = maps\mp\bots\_bw_profiles::manualCycle( newWeapon );
		self.bot.is_cur_full_auto = WeaponIsFullAuto( newWeapon );
		self.bot.cur_weap_dist_multi = SetWeaponDistMulti( newWeapon );
		self.bot.is_cur_sniper = IsWeapSniper( newWeapon );
		self.bot.is_cur_akimbo = issubstr( newWeapon, "_akimbo_" );
		self.bot.weapon_personality = self botSelectWeaponPersonality( newWeapon );
		self BotAiWrite( "combat", "weapon", "changed", "weapon=" + newWeapon + ",personality=" + self.bot.weapon_personality );
	}
}

/*
	Update's the bot if it is reloading.
*/
reload_watch_loop()
{
	self.bot.isreloading = true;
	self BotAiWrite( "combat", "reload", "start", self getcurrentweapon() );
	self.bot.wantsprint = false;
	self.bot.moveto = self.origin;
	self notify( "new_goal_internal" );

	while ( true )
	{
		ret = self waittill_any_timeout( 7.5, "reload", "weapon_change", "weapon_fired" );

		if ( ret == "timeout" || ret == "weapon_change" || ret == "weapon_fired" )
		{
			break;
		}
		
		weap = self getcurrentweapon();
		
		if ( weap == "none" )
		{
			break;
		}
		
		if ( self getweaponammoclip( weap ) >= weaponclipsize( weap ) || !self getweaponammostock( weap ) )
		{
			break;
		}
	}

	self.bot.isreloading = false;
	self BotAiWrite( "combat", "reload", "stop", ret );
	self.bot.moveto = self.origin;
	self notify( "new_goal_internal" );
}

/*
	Update's the bot if it is reloading.
*/
reload_watch()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "reload_start" );
		self reload_watch_loop();
	}
}

/*
	Updates the bot if it is sprinting.
*/
sprint_watch()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "sprint_begin" );
		self.bot.issprinting = true;
		self BotAiWrite( "movement", "sprint", "start", "-" );
		self waittill( "sprint_end" );
		self.bot.issprinting = false;
		self BotAiWrite( "movement", "sprint", "stop", "-" );
		self.bot.sprintendtime = gettime();
	}
}

/*
	When the bot enters laststand, we fix the weapons
*/
onLastStand()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	while ( true )
	{
		while ( !self inLastStand() )
		{
			wait 0.05;
		}
		
		self notify( "kill_goal" );
		
		while ( self inLastStand() )
		{
			wait 0.05;
		}
	}
}

/*
	When the bot uses a remote killstreak
*/
watchUsingRemote()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( !self isusingremote() )
		{
			continue;
		}
		
		if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
		{
			self watchUsingMinigun();
		}
		
		if ( isdefined( level.ac130player ) && level.ac130player == self )
		{
			self thread watchAc130Weapon();
			self watchUsingAc130();
		}
		
		if ( isdefined( self.rocket ) )
		{
			self watchUsingPred();
			self BotBuiltinBotAction( "-remote" );
		}
		
		self.bot.targets = [];
		self notify( "kill_goal" );
	}
}

/*
	Returns the angle delta
*/
getRemoteAngleSpeed( len )
{
	furthest = 10.0;
	max_speed = 127;
	
	switch ( self.pers[ "bots" ][ "skill" ][ "base" ] )
	{
		case 1:
			furthest = 5.0;
			max_speed = 20;
			break;
			
		case 2:
			furthest = 6.0;
			max_speed = 35;
			break;
			
		case 3:
			furthest = 7.0;
			max_speed = 55;
			break;
			
		case 4:
			furthest = 8.0;
			max_speed = 65;
			break;
			
		case 5:
			furthest = 9.0;
			max_speed = 75;
			break;
			
		case 6:
			furthest = 10.0;
			max_speed = 100;
			break;
			
		case 7:
			furthest = 15.0;
			max_speed = 127;
			break;
	}
	
	if ( len >= furthest )
	{
		return max_speed;
	}
	
	if ( len <= 0.0 )
	{
		return 0;
	}
	
	return Round( ( len / furthest ) * max_speed );
}

/*
	time to boost the rocket
*/
getRemoteBoostTime()
{
	switch ( self.pers[ "bots" ][ "skill" ][ "base" ] )
	{
		case 1:
			return 99999;
			
		case 2:
			return 15000;
			
		case 3:
			return 10000;
			
		case 4:
			return 5000;
			
		case 5:
			return 2500;
			
		case 6:
			return 1000;
			
		case 7:
			return 500;
			
		default:
			return 500;
	}
}

/*
	While in rocket
*/
watchUsingPred()
{
	self.rocket endon( "death" );
	
	self BotBuiltinBotRemoteAngles( 0, 0 );
	self BotBuiltinBotAction( "+remote" );
	
	pressedFire = false;
	sTime = gettime();
	
	while ( isdefined( self.rocket ) )
	{
		self.bot.targets = []; // dont want to fire from aim thread
		// because geteye doesnt return the eye of the missile
		
		target = undefined;
		myeye = self.rocket.origin;
		myangles = self.rocket.angles;
		bestfov = 0.0;
		
		for ( i = level.players.size - 1; i >= 0; i-- )
		{
			player = level.players[ i ];
			
			if ( !isdefined( player ) || !isdefined( player.team ) )
			{
				continue;
			}
			
			if ( player == self || ( level.teambased && player.team == self.team ) )
			{
				continue;
			}
			
			if ( player.sessionstate != "playing" || !isreallyalive( player ) )
			{
				continue;
			}
			
			if ( player _hasperk( "specialty_coldblooded" ) )
			{
				continue;
			}
			
			if ( !bullettracepassed( myeye, player.origin + ( 0, 0, 25 ), false, self.rocket ) )
			{
				continue;
			}
			
			thisfov = getConeDot( player.origin, myeye, myangles );
			
			if ( thisfov < 0.75 )
			{
				continue;
			}
			
			if ( isdefined( target ) && thisfov < bestfov )
			{
				continue;
			}
			
			target = player;
			bestfov = thisfov;
		}
		
		if ( isdefined( target ) )
		{
			if ( !pressedFire && gettime() - sTime > self getRemoteBoostTime() )
			{
				pressedFire = true;
				self thread pressFire();
			}
			
			if ( bestfov < 0.999995 && distancesquared( target.origin, myeye ) > 256 * 256 )
			{
				angles = vectortoangles( ( target.origin - myeye ) - anglestoforward( myangles ) );
				angles -= myangles;
				angles = ( angleclamp180( angles[ 0 ] ), angleclamp180( angles[ 1 ] ), 0 );
				angles = vectornormalize( angles ) * self getRemoteAngleSpeed( length( angles ) );
				
				self BotBuiltinBotRemoteAngles( int( angles[ 0 ] ), int( angles[ 1 ] ) );
			}
			else
			{
				self BotBuiltinBotRemoteAngles( 0, 0 );
			}
		}
		else
		{
			self BotBuiltinBotRemoteAngles( 0, 0 );
		}
		
		wait 0.05;
	}
}

/*
	WHen it uses the helicopter minigun
*/
watchUsingMinigun()
{
	self endon( "heliPlayer_removed" );
	
	while ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
	{
		if ( self getcurrentweapon() != "heli_remote_mp" )
		{
			self switchtoweapon( "heli_remote_mp" );
		}
		
		if ( isdefined( self.bot.target ) )
		{
			self thread pressFire();
		}
		
		wait 0.05;
	}
}

/*
	When it uses the ac130
*/
watchAc130Weapon()
{
	self endon( "ac130player_removed" );
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	while ( isdefined( level.ac130player ) && level.ac130player == self )
	{
		curWeap = self getcurrentweapon();
		
		if ( curWeap != "ac130_105mm_mp" && curWeap != "ac130_40mm_mp" && curWeap != "ac130_25mm_mp" )
		{
			self switchtoweapon( "ac130_105mm_mp" );
		}
		
		if ( isdefined( self.bot.target ) )
		{
			self thread pressFire();
		}
		
		wait 0.05;
	}
}

/*
	Swap between the ac130 weapons while in it
*/
watchUsingAc130()
{
	self endon( "ac130player_removed" );
	
	while ( isdefined( level.ac130player ) && level.ac130player == self )
	{
		self switchtoweapon( "ac130_105mm_mp" );
		wait 1 + randomint( 2 );
		self switchtoweapon( "ac130_40mm_mp" );
		wait 2 + randomint( 2 );
		self switchtoweapon( "ac130_25mm_mp" );
		wait 3 + randomint( 2 );
	}
}

/*
	We wait for a time defined by the bot's difficulty and start all threads that control the bot.
*/
spawned()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	wait self.pers[ "bots" ][ "skill" ][ "spawn_time" ];
	self BotAiWrite( "lifecycle", "spawn", "ready", "skill=" + self.pers[ "bots" ][ "skill" ][ "base" ] +
		",skill9_roll=" + self BotGetSkill9Roll() +
		",skill9_profile=" + self BotGetSkill9Profile() +
		",route_seed=" + self.bot.route_seed + ",archetype=" + self BotGetArchetype() +
		",combat_class=" + self BotGetCombatClass() + ",fire_profile=" + self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] );

	self thread BotPersonalityStateLoop();
	self thread doBotMovement();
	
	self thread grenade_danager();
	self thread target();
	self thread updateBones();
	self thread aim();
	self thread check_reload();
	self thread stance();
	self thread onNewEnemy();
	self thread walk();
	self thread watchHoldBreath();
	self thread watchGrenadeFire();
	self thread watchPickupGun();
	
	self notify( "bot_spawned" );
}

/*
	watchPickupGun
*/
watchPickupGun()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self usebuttonpressed() )
		{
			continue;
		}
		
		if ( isdefined( self.turret ) )
		{
			shouldLeave = !isdefined( self.bot.stationary_turret ) || self.bot.stationary_turret != self.turret;

			if ( isdefined( self.bot.stationary_turret ) && self.bot.stationary_turret == self.turret )
			{
				rearThreat = self.bot.turret_rear_threat_until > gettime();

				if ( self hasThreat() )
				{
					self.bot.turret_last_threat_time = gettime();
				}

				shouldLeave = self.bot.turret_exit_requested || rearThreat || self HasPriorityObjective() || self.bot.air_escape_active || self.bot.air_attack_active ||
					gettime() >= self.bot.turret_leave_time;

				if ( rearThreat )
				{
					self.bot.turret_exit_reason = "turret_rear_threat";
				}
				else if ( gettime() >= self.bot.turret_leave_time )
				{
					self.bot.turret_exit_reason = "turret_duration_complete";
				}
			}

			if ( shouldLeave )
			{
				self botSetStationaryTurretFire( false, -1 );
				self thread use( 0.5 );
			}

			continue;
		}
		
		weap = self getcurrentweapon();
		
		if ( weap != "none" && self getammocount( weap ) )
		{
			continue;
		}
		
		self thread use( 0.5 );
	}
}

/*
	Watches when the bot fires a grenade
*/
watchGrenadeFire()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "grenade_fire", nade, weapname );
		
		if ( !isdefined( nade ) )
		{
			continue;
		}
		
		if ( weapname == "c4_mp" )
		{
			self thread watchC4Thrown( nade );
		}
	}
}

// A satchel is not a proximity sensor. Detonate based on what the owner
// actually saw or heard, with time to react and a check for friendly players.
watchC4Thrown( c4 )
{
	self endon( "disconnect" );
	self endon( "death" );
	c4 endon( "death" );

	wait 0.6;
	while ( isdefined( c4 ) )
	{
		wait randomfloatrange( 0.24, 0.46 );
		if ( !isdefined( c4 ) || !isreallyalive( self ) )
			return;
		contact = self BotRecentContact( 850, 150 );
		if ( !isdefined( contact ) || distancesquared( c4.origin, contact ) > 205 * 205 )
			continue;
		if ( !self botGrenadeIsSafe( c4.origin, "c4_mp" ) || self isPlanting() || self isDefusing() )
			continue;

		wait randomfloatrange( 0.09, 0.19 ) + self.pers[ "bots" ][ "skill" ][ "reaction_time" ] * 0.0004;
		if ( !isdefined( c4 ) )
			return;
		contact = self BotRecentContact( 1100, 340 );
		if ( !isdefined( contact ) || distancesquared( c4.origin, contact ) > 232 * 232 || !self botGrenadeIsSafe( c4.origin, "c4_mp" ) ||
			self isPlanting() || self isDefusing() || !isreallyalive( self ) )
			continue;

		self BotAiWrite( "combat", "satchel", "detonate", "reason=recent_contact" );
		if ( self getcurrentweapon() != "c4_mp" )
			self notify( "alt_detonate" );
		else
			self thread pressFire();
		return;
	}
}

/*
	Returns a conservative mantle candidate directly between the bot and its
	current movement goal. The traces deliberately follow movement rather than
	the view angles: bots are allowed to watch a threat while travelling, but a
	mantle still has to be prepared in the direction in which the body will hit.
*/
botGetMantleObstacle( goal )
{
	if ( !isdefined( goal ) || self.bot.prone_route || self.bot.climbing || self.bot.isfrozen || self isusingremote() || self isonladder() || self inLastStand() )
	{
		return undefined;
	}

	flatDelta = ( goal[ 0 ] - self.origin[ 0 ], goal[ 1 ] - self.origin[ 1 ], 0 );
	flatDistance = length( flatDelta );

	if ( flatDistance < 8 )
	{
		return undefined;
	}

	forward = vectornormalize( flatDelta );
	traceRange = flatDistance + 8;

	if ( traceRange < 24 )
	{
		traceRange = 24;
	}
	else if ( traceRange > 56 )
	{
		traceRange = 56;
	}

	lowStart = self.origin + ( 0, 0, 18 );
	lowTrace = bullettrace( lowStart, lowStart + forward * traceRange, false, self );

	if ( lowTrace[ "fraction" ] >= 1 || lowTrace[ "surfacetype" ] == "glass" )
	{
		return undefined;
	}

	// Do not start the jump too early. At this distance the short alignment
	// phase places the bot in the engine's actual mantle activation window.
	if ( distancesquared2D( self.origin, lowTrace[ "position" ] ) > 36 * 36 )
	{
		return undefined;
	}

	// A clear line above the standing hull separates a low ledge from a full
	// wall. Sloped ground is left to normal walking rather than bunny-hopping.
	highStart = self.origin + ( 0, 0, 66 );
	highTrace = bullettrace( highStart, highStart + forward * traceRange, false, self );

	if ( highTrace[ "fraction" ] < 1 || lowTrace[ "normal" ][ 2 ] > 0.65 )
	{
		return undefined;
	}

	// Probe several depths so both thin railings and broad masonry ledges can
	// produce a reliable top surface without changing or annotating waypoints.
	probeOffsets = [];
	probeOffsets[ 0 ] = 2;
	probeOffsets[ 1 ] = 7;
	probeOffsets[ 2 ] = 14;
	topTrace = undefined;
	topHeight = 0;

	for ( probeIndex = 0; probeIndex < probeOffsets.size; probeIndex++ )
	{
		probePos = lowTrace[ "position" ] + forward * probeOffsets[ probeIndex ];
		probeStart = ( probePos[ 0 ], probePos[ 1 ], self.origin[ 2 ] + 76 );
		probeEnd = ( probePos[ 0 ], probePos[ 1 ], self.origin[ 2 ] + 6 );
		probeTrace = bullettrace( probeStart, probeEnd, false, self );

		if ( probeTrace[ "fraction" ] >= 1 || probeTrace[ "normal" ][ 2 ] < 0.65 )
		{
			continue;
		}

		probeHeight = probeTrace[ "position" ][ 2 ] - self.origin[ 2 ];

		if ( probeHeight < 18 || probeHeight > 62 )
		{
			continue;
		}

		topTrace = probeTrace;
		topHeight = probeHeight;
		break;
	}

	if ( !isdefined( topTrace ) )
	{
		return undefined;
	}

	// Reject ledges with a ceiling or other solid immediately above them. The
	// engine cannot fit a standing player there and repeated jump input would
	// only recreate the old stuck loop.
	if ( !bullettracepassed( topTrace[ "position" ] + ( 0, 0, 4 ), topTrace[ "position" ] + ( 0, 0, 68 ), false, self ) )
	{
		return undefined;
	}

	obstacle = spawnstruct();
	obstacle.height = topHeight;
	obstacle.hit_pos = lowTrace[ "position" ];
	obstacle.top_pos = topTrace[ "position" ];
	obstacle.forward = forward;
	obstacle.aim_pos = topTrace[ "position" ] + forward * 8 + ( 0, 0, 16 );
	return obstacle;
}

/*
	Aligns the bot with a detected low obstacle and holds jump long enough for
	the native mantle window. This is intentionally separate from combat jumps,
	which should remain short taps.
*/
botMantleCleared( obstacle )
{
	if ( self ismantling() )
		return true;

	past = vectordot( self.origin - obstacle.hit_pos, obstacle.forward );
	if ( past <= 2 )
		return false;

	// Detect both landing on the lip and already stepping off its far edge.
	if ( self.origin[ 2 ] >= obstacle.top_pos[ 2 ] - 8 )
		return true;

	return past > 44 && self isonground() && self.origin[ 2 ] >= obstacle.hit_pos[ 2 ] - 32;
}

botFinishMantle( obstacle, phase )
{
	self.bot.mantle_active_until = gettime() + 220;
	self.bot.mantle_blocked_until = gettime() + 220;
	self.bot.mantle_move_scale = 108;
	self.bot.mantle_aim_pos = undefined;
	self.bot.mantle_failed_goal = undefined;
	self.bot.mantle_failed_until = 0;
	self.bot.mantle_fail_count = 0;
	self BotAiWrite( "movement", "mantle_assist", "success", "height=" + obstacle.height + ",phase=" + phase );
}

botMantleAssist( goal, obstacle, attemptId )
{
	self endon( "disconnect" );
	self endon( "death" );

	self.bot.mantle_goal = goal;
	self.bot.mantle_aim_pos = obstacle.aim_pos;
	self.bot.mantle_active_until = gettime() + 1400;
	self.bot.mantle_move_scale = randomintrange( 72, 84 );
	self BotAiWrite( "movement", "mantle_assist", "start", "height=" + obstacle.height + ",goal=" + goal[ 0 ] + "," + goal[ 1 ] + "," + goal[ 2 ] );

	self stand();
	self notify( "bot_sprint" );
	self BotBuiltinBotAction( "-sprint" );
	self botSetMoveTo( goal );
	alignStart = gettime();
	alignStop = alignStart + 550;
	aligned = false;

	while ( gettime() < alignStop && self.bot.mantle_attempt_id == attemptId )
	{
		if ( self botMantleCleared( obstacle ) )
		{
			self botFinishMantle( obstacle, "approach" );
			return;
		}

		if ( gettime() - alignStart >= 140 && getConeDot( obstacle.aim_pos, self geteye(), self getplayerangles() ) > 0.985 )
		{
			aligned = true;
			break;
		}

		wait 0.05;
	}

	if ( self.bot.mantle_attempt_id == attemptId && self botMantleCleared( obstacle ) )
	{
		self botFinishMantle( obstacle, "alignment" );
		return;
	}

	if ( !aligned || self.bot.mantle_attempt_id != attemptId || self.bot.prone_route || self.bot.climbing || self isusingremote() || self isonladder() )
	{
		if ( self.bot.mantle_attempt_id == attemptId )
		{
			self.bot.mantle_active_until = self.bot.mantle_cooldown_until;
			self.bot.mantle_move_scale = 82;

			if ( !aligned )
			{
				self botRememberFailedMantle( goal );
				self BotAiWrite( "movement", "mantle_assist", "retry", "alignment_timeout" );
			}
			else
			{
				self.bot.mantle_aim_pos = undefined;
				self.bot.mantle_active_until = 0;
				self.bot.mantle_blocked_until = 0;
				self.bot.mantle_goal = undefined;
				self.bot.mantle_move_scale = 127;
				self BotAiWrite( "movement", "mantle_assist", "cancel", "route_state_changed" );
			}
		}

		return;
	}

	// Full forward input is required by several IW4 mantle brushes. The human
	// pacing comes from the slower approach/alignment, not from starving the
	// native mantle activation once the player has committed to the jump.
	self.bot.mantle_move_scale = 127;
	self BotBuiltinBotAction( "+gostand" );
	stopTime = gettime() + 420;
	mantled = false;

	while ( gettime() < stopTime && self.bot.mantle_attempt_id == attemptId )
	{
		if ( self ismantling() )
		{
			mantled = true;
			break;
		}

		wait 0.05;
	}

	self BotBuiltinBotAction( "-gostand" );

	if ( !mantled && self ismantling() )
	{
		mantled = true;
	}

	// Very low walls can be cleared by the same aligned input as a normal jump,
	// without the engine ever reporting an ismantling() animation. Crossing the
	// obstacle plane at top height is equally a successful navigation result.
	if ( !mantled && self botMantleCleared( obstacle ) )
	{
		mantled = true;
	}

	if ( self.bot.mantle_attempt_id != attemptId )
	{
		return;
	}

	if ( mantled )
	{
		self botFinishMantle( obstacle, "jump" );
	}
	else
	{
		// Keep facing and approaching the ledge until the conservative retry
		// cooldown expires. This avoids immediately falling back to blind knife
		// and jump spam while still allowing another attempt shortly afterwards.
		self.bot.mantle_active_until = self.bot.mantle_cooldown_until;
		self.bot.mantle_move_scale = 82;
		self botRememberFailedMantle( goal );
		self BotAiWrite( "movement", "mantle_assist", "retry", "height=" + obstacle.height );
	}
}

/*
	Backs off from a ledge that did not activate. A failed brush must not turn
	into one jump attempt every cooldown forever; normal stuck recovery can then
	replan the route before this exact edge is tried again.
*/
botRememberFailedMantle( goal )
{
	if ( isdefined( self.bot.mantle_failed_goal ) && distancesquared( goal, self.bot.mantle_failed_goal ) <= 20 * 20 )
	{
		self.bot.mantle_fail_count++;
	}
	else
	{
		self.bot.mantle_failed_goal = goal;
		self.bot.mantle_fail_count = 1;
	}

	backoff = 1800 + self.bot.mantle_fail_count * 1500;

	if ( backoff > 8000 )
	{
		backoff = 8000;
	}

	self.bot.mantle_failed_until = gettime() + backoff;

	// A second failed activation at the same ledge is enough evidence that this
	// route segment is not usable from the current approach. Replan instead of
	// keeping the bot pressed against a window or low wall for the full backoff.
	if ( self.bot.mantle_fail_count == 2 )
	{
		self botMarkNavigationFailure( goal, "mantle_failed" );
	}
}

/*
	Temporarily discourages A* from selecting the real-space area around a failed
	segment. This is deliberately private to the bot: another approach, stance or
	player may still be able to traverse the same waypoint without trouble.
*/
botMarkNavigationFailure( pos, reason )
{
	if ( !isdefined( pos ) )
	{
		return;
	}

	// Keep the failed foot position separately from the unreachable goal.
	// A replan can otherwise select the same nearest node indefinitely.
	if ( reason == "no_progress" || reason == "no_footing" || reason == "movement_stuck" || reason == "mantle_failed" || reason == "glass_blocked" )
		self.bot.recovery_origin = self.origin;
	// Remember consecutive failures of a particular approach, even if a
	// short sidestep cleared last_next_wp. Keep the opposite descent usable.
	if ( self.bot.nav_failed_until > gettime() && isdefined( self.bot.nav_failed_pos ) &&
		distancesquared( self.bot.nav_failed_pos, pos ) < 28 * 28 )
		self.bot.repeat_failures++;
	else
		self.bot.repeat_failures = 0;
	self.bot.nav_failed_pos = pos;
	self.bot.failed_wp = self.bot.next_wp;
	self.bot.failed_from = self.bot.last_next_wp;
	self.bot.nav_failed_until = gettime() + randomintrange( 9000, 13001 );
	if ( self.bot.repeat_failures )
		self.bot.nav_failed_until += 10000;
	self.bot.route_seed += 97 + self getentitynumber() * 13;
	self.bot.last_next_wp = -1;
	self.bot.last_second_next_wp = -1;
	self.bot.mantle_attempt_id++;
	self.bot.mantle_aim_pos = undefined;
	self.bot.mantle_active_until = 0;
	self.bot.mantle_blocked_until = 0;
	self.bot.mantle_goal = undefined;
	self.bot.mantle_move_scale = 127;
	self.bot.glass_break_attempt_id++;
	self.bot.glass_aim_pos = undefined;
	self.bot.glass_break_until = 0;
	self BotAiWrite( "movement", "navigation_failure", "replan", "reason=" + reason + ",pos=" + pos[ 0 ] + "," + pos[ 1 ] + "," + pos[ 2 ] );
	self notify( "bad_path_internal" );
}

/*
	Checks for a route-blocking mantle at a low fixed rate. Returning true also
	keeps very close waypoints alive while their ledge is still between the bot
	and the nominal waypoint radius.
*/
botTryMantleNavigation( goal )
{
	if ( !isdefined( goal ) || self.bot.prone_route || self.bot.climbing || self.bot.isfrozen || self isusingremote() || self isonladder() || self inLastStand() )
	{
		return false;
	}

	if ( self.bot.edge_map == "mp_bo2yemen" && onNarrowWalk( self.origin ) )
		return false;

	now = gettime();

	if ( self.bot.mantle_active_until <= now && !self ismantling() )
	{
		self.bot.mantle_move_scale = 127;
	}

	if ( isdefined( self.bot.mantle_goal ) && distancesquared( goal, self.bot.mantle_goal ) > 16 * 16 )
	{
		self.bot.mantle_attempt_id++;
		self.bot.mantle_aim_pos = undefined;
		self.bot.mantle_active_until = 0;
		self.bot.mantle_blocked_until = 0;
		self.bot.mantle_goal = undefined;
	}

	if ( self.bot.mantle_active_until > now || self ismantling() )
	{
		return true;
	}

	if ( isdefined( self.bot.mantle_failed_goal ) && distancesquared( goal, self.bot.mantle_failed_goal ) <= 20 * 20 && self.bot.mantle_failed_until > now )
	{
		// Suppress the repeated jump only. The stuck detector must still run.
		self.bot.mantle_blocked_until = 0;
		self.bot.mantle_move_scale = 98;
		return false;
	}

	if ( !self isonground() )
	{
		return false;
	}

	sameCheckGoal = isdefined( self.bot.mantle_check_goal ) && distancesquared( goal, self.bot.mantle_check_goal ) <= 8 * 8;

	if ( sameCheckGoal && self.bot.mantle_check_time > now )
	{
		return self.bot.mantle_blocked_until > now;
	}

	self.bot.mantle_check_goal = goal;
	self.bot.mantle_check_time = now + 100;
	obstacle = self botGetMantleObstacle( goal );

	if ( !isdefined( obstacle ) )
	{
		self.bot.mantle_blocked_until = 0;
		return false;
	}

	self.bot.mantle_blocked_until = now + 250;

	if ( self.bot.mantle_cooldown_until <= now )
	{
		self.bot.mantle_cooldown_until = now + 1300;
		self.bot.mantle_attempt_id++;
		self thread botMantleAssist( goal, obstacle, self.bot.mantle_attempt_id );
	}

	return true;
}

/*
	Faces route-blocking glass before using melee. Blindly knifing while the view
	is following a target or side glance often misses narrow window panes.
*/
botBreakNavigationGlass( hitPos, attemptId )
{
	self endon( "disconnect" );
	self endon( "death" );

	alignUntil = gettime() + 450;
	aligned = false;

	while ( gettime() < alignUntil && self.bot.glass_break_attempt_id == attemptId )
	{
		if ( getConeDot( hitPos, self geteye(), self getplayerangles() ) > 0.975 )
		{
			aligned = true;
			break;
		}

		wait 0.05;
	}

	if ( aligned && self.bot.glass_break_attempt_id == attemptId && !self.bot.stop_move &&
		!self isPlanting() && !self isDefusing() && isdefined( self.bot.moveto ) && distancesquared2D( self.bot.moveto, self.origin ) > 9 * 9 )
	{
		self thread knife();
		self BotAiWrite( "movement", "glass_break", "melee", "attempt=" + self.bot.glass_fail_count );
	}
	else if ( self.bot.glass_break_attempt_id == attemptId )
	{
		self BotAiWrite( "movement", "glass_break", "retry", "alignment_timeout" );
	}

	wait 0.25;

	if ( self.bot.glass_break_attempt_id == attemptId )
	{
		self.bot.glass_aim_pos = undefined;
		self.bot.glass_break_until = 0;
	}
}

botTryBreakNavigationGlass( goal, hitPos )
{
	now = gettime();

	if ( self.bot.glass_break_until > now )
	{
		return true;
	}

	if ( self.bot.glass_break_cooldown > now || self isPlanting() || self isDefusing() )
		return false;

	// A solid pane can keep reporting glass on every 50 ms trace. Do not
	// cancel the replacement route or keep knifing it while standing guard.
	if ( self.bot.glass_avoid_until > now && isdefined( self.bot.glass_avoid_pos ) &&
		distancesquared( hitPos, self.bot.glass_avoid_pos ) < 64 * 64 )
		return false;
	if ( !isdefined( self.bot.glass_failed_pos ) || now - self.bot.glass_attempt_at > 4000 ||
		distancesquared( hitPos, self.bot.glass_failed_pos ) >= 48 * 48 )
	{
		self.bot.glass_failed_pos = hitPos;
		self.bot.glass_fail_count = 0;
	}

	if ( self.bot.glass_fail_count >= 2 )
	{
		self.bot.glass_avoid_pos = hitPos;
		self.bot.glass_avoid_until = now + 9000;
		self BotAiWrite( "movement", "glass_break", "failed", "attempts=" + self.bot.glass_fail_count );
		self botMarkNavigationFailure( goal, "glass_blocked" );
		return false;
	}

	self.bot.glass_fail_count++;
	self.bot.glass_attempt_at = now;
	self.bot.glass_break_attempt_id++;
	self.bot.glass_aim_pos = hitPos;
	self.bot.glass_break_until = now + 800;
	self.bot.glass_break_cooldown = now + 1200;
	self thread botBreakNavigationGlass( hitPos, self.bot.glass_break_attempt_id );
	return true;
}

/*
	Separates teammates that spawned on top of one another or are funneled into
	the same first doorway. The offset exists only for the first seconds of the
	life and never changes waypoint data or the actual route goal.
*/
botGetSpawnEgressMove( goal )
{
	if ( !level.teambased || !self.bot.life_active_time || gettime() - self.bot.life_active_time > 8000 ||
		!isdefined( goal ) || self.bot.prone_route || self.bot.climbing || self.bot.mantle_active_until > gettime() ||
		self isonladder() || self ismantling() )
	{
		return goal;
	}

	goalDelta = ( goal[ 0 ] - self.origin[ 0 ], goal[ 1 ] - self.origin[ 1 ], 0 );

	if ( lengthsquared( goalDelta ) < 64 * 64 )
	{
		return goal;
	}

	avoid = ( 0, 0, 0 );
	closeCount = 0;

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || player.team != self.team )
		{
			continue;
		}

		delta = ( self.origin[ 0 ] - player.origin[ 0 ], self.origin[ 1 ] - player.origin[ 1 ], 0 );
		distSq = lengthsquared( delta );

		if ( distSq > 88 * 88 )
		{
			continue;
		}

		closeCount++;

		if ( distSq < 4 )
		{
			yaw = ( self getentitynumber() * 73 + player getentitynumber() * 31 ) % 360;
			avoid += anglestoforward( ( 0, yaw, 0 ) );
		}
		else
		{
			avoid += vectornormalize( delta ) * ( 1.0 - sqrt( distSq ) / 96.0 );
		}
	}

	if ( !closeCount || lengthsquared( avoid ) < 0.01 )
	{
		return goal;
	}

	direction = vectornormalize( goalDelta ) * 0.75 + vectornormalize( avoid ) * 1.10;

	if ( lengthsquared( direction ) < 0.01 )
	{
		return goal;
	}

	// Do not squeeze a teammate into a recess while leaving a crowded pad.
	// Keep the route when a separation step would run into a wall or a drop.
	leave = vectornormalize( direction );
	end = self.origin + ( 0, 0, 16 ) + leave * 84;
	hull = playerphysicstrace( self.origin + ( 0, 0, 16 ), end, false, self );
	if ( distancesquared( hull, end ) > 17 * 17 || bullettracepassed( end, end - ( 0, 0, 80 ), false, self ) )
		return goal;
	if ( self.bot.edge_map != "" && self botStepIsRisky( end ) )
		return goal;

	if ( self BotAiRateAllowed( "spawn_egress", 1000 ) )
	{
		self BotAiWrite( "movement", "spawn_egress", "separate", "nearby=" + closeCount );
	}

	return self.origin + leave * 84;
}

/*
	A bounded per-life travel burst creates recognizably faster rotations without
	turning every route into permanent sprinting. Combat, reloads and authored
	prone/climb segments immediately take precedence.
*/
botUpdateFastTravel()
{
	now = gettime();

	if ( !self.bot.life_active_time || !self.bot.fast_travel_enabled )
	{
		return;
	}

	active = self.bot.fast_travel_until > now;
	blocked = self.bot.isfrozen || self.bot.stop_move || self.bot.isreloading || self.bot.isfraggingafter || self.bot.issmokingafter ||
		self.bot.prone_route || self.bot.climbing || self isonladder() || self ismantling() || self isusingremote() ||
		self inLastStand() || self isPlanting() || self isDefusing() || isdefined( self.turret ) ||
		( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && self.bot.target.trace_time );

	if ( active && blocked )
	{
		self.bot.fast_travel_until = 0;
		self.bot.wantsprint = false;
		self BotAiWrite( "movement", "fast_travel", "stop", "reason=state_changed" );
		return;
	}

	if ( !active )
	{
		if ( self.bot.fast_travel_until && self.bot.fast_travel_until <= now )
		{
			self.bot.fast_travel_until = 0;
			self.bot.wantsprint = false;
			self BotAiWrite( "movement", "fast_travel", "stop", "reason=duration_complete" );
		}

		if ( blocked || !self.bot.fast_travel_next || now < self.bot.fast_travel_next || !isdefined( self.bot.towards_goal ) ||
			distancesquared2D( self.origin, self.bot.towards_goal ) < 384 * 384 )
		{
			return;
		}

		duration = randomintrange( 4000, 8501 );
		self.bot.fast_travel_until = now + duration;
		self.bot.fast_travel_next = now + randomintrange( 24000, 48001 );
		self.bot.fast_travel_sprint_time = 0;
		active = true;
		self BotAiWrite( "movement", "fast_travel", "start", "duration_ms=" + duration );
	}

	if ( active )
	{
		self.bot.wantsprint = true;
		authoredStance = "stand";

		if ( self.bot.next_wp != -1 && isdefined( level.waypoints[ self.bot.next_wp ].type ) )
		{
			authoredStance = level.waypoints[ self.bot.next_wp ].type;
		}

		if ( authoredStance == "stand" && self getstance() != "stand" )
		{
			self stand();
		}

		if ( self getstance() == "stand" && now >= self.bot.fast_travel_sprint_time )
		{
			self.bot.fast_travel_sprint_time = now + 750;
			self thread sprint();
		}
	}
}

// The last step of a sprint can go well beyond a turn, especially when
// the bot is aiming at someone else. Probe footing before committing and
// respect the minefield and water boundaries measured on the small ports.
botStepIsRisky( point )
{
	if ( self.bot.edge_map == "mp_creek" )
	{
		// The shelf is only one player wide. The ravine beneath it is playable.
		if ( point[ 2 ] > 90 && point[ 0 ] < -1623 && point[ 0 ] > -1875 && point[ 1 ] > 5887 && point[ 1 ] < 5980 )
			return true;
		return abs( point[ 0 ] + 4116 ) < 46 && abs( point[ 1 ] - 6465 ) < 52 && abs( point[ 2 ] - 153 ) < 48;
	}

	if ( self.bot.edge_map == "mp_restrepo_ss" )
	{
		if ( point[ 0 ] < -1090 && point[ 1 ] < -460 )
			return true;
		if ( point[ 0 ] > 710 && point[ 1 ] > 1260 )
			return true;
	}

	if ( self.bot.edge_map == "mp_summit" )
	{
		// The snow beyond both lips has collision but slopes into a void.
		if ( point[ 1 ] > 2540 && point[ 0 ] > 880 )
			return true;
		if ( point[ 1 ] > 2770 && point[ 0 ] > 812 )
			return true;
		if ( point[ 0 ] < -825 && point[ 1 ] > -240 && point[ 1 ] < -24 )
			return true;
	}
	if ( self.bot.edge_map == "mp_box_hjacked" && point[ 1 ] > 915 && point[ 0 ] > 1350 &&
		point[ 0 ] < 2215 && point[ 2 ] > 413 )
		return true;

	if ( self.bot.edge_map == "mp_bo2yemen" )
	{
		// The east building has a low sill next to an open drop. The
		// opposite roof bends sharply around a hole in the floor.
		if ( point[ 0 ] > 2193 && point[ 1 ] < -298 && point[ 1 ] > -610 && point[ 2 ] > 172 )
			return true;
		if ( point[ 0 ] > 2050 && point[ 1 ] < -615 && point[ 1 ] > -800 && point[ 2 ] > 105 )
			return true;
		if ( point[ 2 ] > 78 && point[ 2 ] < 215 )
		{
			if ( point[ 0 ] > 182 && point[ 0 ] < 612 && point[ 1 ] > 64 && point[ 1 ] < 228 )
				return true;
			if ( point[ 0 ] > 184 && point[ 0 ] < 344 && point[ 1 ] >= 228 && point[ 1 ] < 382 )
				return true;
		}
	}

	if ( self.bot.edge_map == "mp_bo2carrier" && point[ 0 ] > -4180 && point[ 0 ] < -3830 &&
		point[ 1 ] > 834 && point[ 1 ] < 1180 && point[ 2 ] > -55 )
		return true;

	if ( self.bot.edge_map == "mp_aground_ss" )
	{
		if ( point[ 0 ] > 890 && point[ 0 ] < 1310 && point[ 1 ] < -824 && point[ 2 ] < 149 )
			return true;
		// Broken decking above open water and the starboard turn.
		if ( point[ 0 ] > 572 && point[ 0 ] < 686 && point[ 1 ] > 102 && point[ 1 ] < 182 && point[ 2 ] < 143 )
			return true;
		if ( point[ 0 ] > 1460 && point[ 1 ] > 170 && point[ 1 ] <= 448 )
			return true;
		if ( point[ 0 ] > 528 && point[ 0 ] < 650 && point[ 1 ] > -47 && point[ 1 ] < 75 && point[ 2 ] > 110 )
			return true;
		if ( point[ 0 ] > 1420 && point[ 1 ] > 448 )
			return true;
		if ( point[ 0 ] > 1280 && point[ 1 ] > 895 && point[ 1 ] < 1185 && point[ 2 ] > 225 )
			return true;
		if ( point[ 0 ] > 1336 && point[ 1 ] > 997 )
			return true;
	}

	foot = playerphysicstrace( point + ( 0, 0, 22 ), point - ( 0, 0, 154 ), false, self );
	if ( self.bot.edge_map == "mp_aground_ss" && foot[ 2 ] < -8 )
		return true;
	return foot[ 2 ] < self.origin[ 2 ] - 134;
}

// The continuous strip on Yemen turns twice around an open shaft. A
// normal sprint look-ahead crosses the next corner while the bot is
// still trying to line up with the current one.
onNarrowWalk( point )
{
	return point[ 2 ] > 133 && point[ 2 ] < 215 && point[ 0 ] > 105 && point[ 0 ] < 616 &&
		point[ 1 ] > 185 && point[ 1 ] < 456;
}

botStepAroundEdge( data, goal )
{
	if ( self.bot.edge_map == "mp_creek" && !data.careful && distancesquared2D( self.origin, ( -4116, 6465, 153 ) ) > 208 * 208 )
		return goal;
	now = gettime();
	if ( self.bot.climbing || self.bot.prone_route || self isonladder() || self ismantling() || !self isonground() )
		return goal;

	delta = ( goal[ 0 ] - self.origin[ 0 ], goal[ 1 ] - self.origin[ 1 ], 0 );
	if ( lengthsquared( delta ) < 14 * 14 )
		return goal;
	if ( data.edge_until > now )
		return data.edge_move;
	if ( data.check_edge > now )
		return goal;

	data.check_edge = now + 100;
	dir = vectornormalize( delta );
	reach = 50;
	if ( self.bot.issprinting )
		reach = 78;
	if ( data.careful )
	{
		data.check_edge = now + 50;
		reach = 31;
		if ( lengthsquared( delta ) < reach * reach )
			reach = length( delta );
	}
	step = self.origin + dir * reach;
	if ( !self botStepIsRisky( step ) )
	{
		// After a sharp change of heading the old momentum can still
		// carry the player over an edge. Brake and steer into the turn.
		vel = self getvelocity();
		drift = ( vel[ 0 ], vel[ 1 ], 0 );
		if ( lengthsquared( drift ) < 172 * 172 || vectordot( drift, dir ) > 125 )
			return goal;
		if ( !self botStepIsRisky( self.origin + drift * 0.23 ) )
			return goal;

		data.edge_move = goal;
		data.edge_until = now + 130;
		self.bot.wantsprint = false;
		return goal;
	}

	// Do not steer away from a closed door or an ordinary mantle surface.
	if ( data.careful && self.bot.edge_map == "mp_bo2yemen" )
	{
		// If we are pushed toward the lip, steer back toward the
		// measured strip before resuming the route.
		p = self.origin;
		if ( p[ 0 ] < 345 && p[ 0 ] > 172 )
			return ( p[ 0 ], 418, p[ 2 ] );
		if ( p[ 1 ] < 243 && p[ 0 ] >= 345 )
			return ( p[ 0 ], 262, p[ 2 ] );
		if ( p[ 0 ] >= 345 && p[ 0 ] < 400 && p[ 1 ] < 394 )
			return ( 378, p[ 1 ], p[ 2 ] );
	}

	if ( !bullettracepassed( self.origin + ( 0, 0, 24 ), step + ( 0, 0, 24 ), false, self ) )
		return goal;

	side = ( 0 - dir[ 1 ], dir[ 0 ], 0 );
	if ( self.bot.route_seed % 2 )
		side *= -1;
	data.edge_move = self.origin;
	for ( i = 0; i < 6; i++ )
	{
		bias = 1 - int( i / 2 );
		alternate = self.origin + vectornormalize( side + dir * bias ) * 66;
		side *= -1;
		if ( self botStepIsRisky( alternate ) )
			continue;
		end = alternate + ( 0, 0, 17 );
		hull = playerphysicstrace( self.origin + ( 0, 0, 17 ), end, false, self );
		if ( distancesquared( hull, end ) > 15 * 15 )
			continue;

		data.edge_move = alternate;
		break;
	}
	data.edge_until = now + 190;
	self.bot.wantsprint = false;
	return data.edge_move;
}

/*
	Bot moves towards the point
*/
doBotMovement_loop( data )
{
	// A mounted gun controls turning and firing. A foot path cannot
	// advance here and would manufacture stalls and mantle attempts.
	if ( isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret )
	{
		self BotBuiltinBotMovement( 0, 0 );
		return;
	}
	routeMoveTo = self.bot.moveto;
	move_To = routeMoveTo;
	glassBlocking = false;
	self botUpdateFastTravel();
	data.careful = self.bot.edge_map == "mp_bo2yemen" && onNarrowWalk( self.origin );
	if ( self.bot.edge_map == "mp_creek" )
		data.careful = self.origin[ 2 ] > 90 && self.origin[ 0 ] > -1900 && self.origin[ 0 ] < -1520 &&
			self.origin[ 1 ] > 5800 && self.origin[ 1 ] < 5985;
	else if ( self.bot.edge_map == "mp_aground_ss" )
		data.careful = ( self.origin[ 0 ] > 778 && self.origin[ 0 ] < 990 && self.origin[ 1 ] < -770 ) ||
			( self.origin[ 0 ] > 1110 && self.origin[ 1 ] > 895 && self.origin[ 1 ] < 1250 && self.origin[ 2 ] > 225 );
	if ( data.careful )
		self.bot.wantsprint = false;
	else
		move_To = self botGetSpawnEgressMove( move_To );
	if ( self.bot.edge_map != "" )
		move_To = self botStepAroundEdge( data, move_To );
	avoidingEdge = data.careful || data.edge_until > gettime();
	ladderDelta = move_To[ 2 ] - self.origin[ 2 ];
	// Keep input engaged through the precision waypoint tolerance. A
	// larger dead band can strand the player on the bottom rungs.
	ladderControl = self isonladder() && abs( ladderDelta ) > 12;

	// On a ladder the engine interprets ordinary view-relative strafing poorly.
	// Hold a clean forward/back input until the vertical route segment is done;
	// combat aiming is temporarily aligned by aim_loop below.
	if ( ladderControl )
	{
		if ( !self.bot.ladder_nav_active )
		{
			self.bot.ladder_nav_active = true;
			self.bot.ladder_nav_started = gettime();
			self.bot.ladder_progress_at = gettime();
			self.bot.ladder_progress_z = self.origin[ 2 ];
			self BotAiWrite( "movement", "ladder", "start", "direction=" + ( ladderDelta > 0 ) +
				",goal=" + move_To[ 0 ] + "," + move_To[ 1 ] + "," + move_To[ 2 ] );
		}

		if ( abs( self.origin[ 2 ] - self.bot.ladder_progress_z ) >= 12 )
		{
			self.bot.ladder_progress_at = gettime();
			self.bot.ladder_progress_z = self.origin[ 2 ];
		}
		else if ( gettime() - self.bot.ladder_progress_at > 1800 )
		{
			self.bot.ladder_progress_at = gettime();
			self botMarkNavigationFailure( move_To, "ladder_no_progress" );
			self BotBuiltinBotMovement( -64, 0 );
			return;
		}

		self.bot.ladder_nav_goal = move_To;

		// Forward follows a steep downward look on the ladder. Applying
		// backwards input while aiming at the bottom sends the player up.
		look = self getplayerangles();
		if ( ladderDelta > 0 || angleclamp180( look[ 0 ] ) > 32 )
			self BotBuiltinBotMovement( 127, 0 );
		else
			self BotBuiltinBotMovement( -127, 0 );

		return;
	}

	if ( self.bot.ladder_nav_active )
	{
		self BotAiWrite( "movement", "ladder", "stop", "held_ms=" + ( gettime() - self.bot.ladder_nav_started ) );
		self.bot.ladder_nav_active = false;
		self.bot.ladder_nav_goal = undefined;
	}

	angles = self getplayerangles();
	dir = ( 0, 0, 0 );
	worldMoveDir = ( move_To[ 0 ] - self.origin[ 0 ], move_To[ 1 ] - self.origin[ 1 ], 0 );

	if ( lengthsquared( worldMoveDir ) > 1 )
	{
		worldMoveDir = vectornormalize( worldMoveDir );
	}
	else
	{
		worldMoveDir = anglestoforward( ( 0, angles[ 1 ], 0 ) );
	}
	
	if ( distancesquared( self.origin, move_To ) >= 49 )
	{
		cosa = cos( 0 - angles[ 1 ] );
		sina = sin( 0 - angles[ 1 ] );
		
		// get the direction
		dir = move_To - self.origin;
		
		// rotate our direction according to our angles
		dir = ( dir[ 0 ] * cosa - dir[ 1 ] * sina,
				dir[ 0 ] * sina + dir[ 1 ] * cosa,
				0 );
				
		// make the length 127
		dir = vectornormalize( dir ) * 127;
		
		// invert the second component as the engine requires this
		dir = ( dir[ 0 ], 0 - dir[ 1 ], 0 );
	}
	
	// climb through windows
	if ( self ismantling() )
	{
		data.wasmantling = true;
		self crouch();
	}
	else if ( data.wasmantling )
	{
		data.wasmantling = false;
		self stance_loop();
	}
	
	mantleBlocking = false;
	recovering = self.bot.recovery_until > gettime();
	if ( !avoidingEdge && !recovering )
		mantleBlocking = self botTryMantleNavigation( routeMoveTo );

	// Looking around with a completed move has no obstacle to clear.
	if ( !mantleBlocking && !avoidingEdge && !recovering && !self.bot.stop_move &&
		distancesquared2D( routeMoveTo, self.origin ) > 9 * 9 && lengthsquared( dir ) > 1 )
	{
		startPos = self.origin + ( 0, 0, 50 );
		startPosForward = startPos + worldMoveDir * 25;
		bt = bullettrace( startPos, startPosForward, false, self );

		if ( bt[ "fraction" ] >= 1 )
		{
			// check if need to jump
			bt = bullettrace( startPosForward, startPosForward - ( 0, 0, 40 ), false, self );

			if ( bt[ "fraction" ] < 1 && bt[ "normal" ][ 2 ] > 0.9 && data.i > 1.5 && !self isonladder() && !self.bot.prone_route )
			{
				data.i = 0;
				self thread jump();
			}
		}
		// check if need to knife glass
		else if ( bt[ "surfacetype" ] == "glass" )
		{
			glassBlocking = self botTryBreakNavigationGlass( routeMoveTo, bt[ "position" ] );
		}
		else
		{
			// check if need to crouch
			if ( bullettracepassed( startPos - ( 0, 0, 25 ), startPosForward - ( 0, 0, 25 ), false, self ) && !self.bot.climbing && !self.bot.prone_route )
			{
				self crouch();
			}
		}
	}

	// move!
	if ( data.careful && lengthsquared( dir ) > 1 )
		dir = vectornormalize( dir ) * 72;
	else if ( avoidingEdge && lengthsquared( dir ) > 1 )
		dir = vectornormalize( dir ) * 82;
	else if ( ( ( self.bot.wantsprint && self.bot.issprinting && dir[ 0 ] > 76 ) || isdefined( self.bot.knifing_target ) ) && !mantleBlocking && !avoidingEdge )
	{
		dir = ( 127, dir[ 1 ], 0 );
	}
	else if ( mantleBlocking && lengthsquared( dir ) > 1 )
	{
		dir = vectornormalize( dir ) * self.bot.mantle_move_scale;
	}
	else if ( glassBlocking && lengthsquared( dir ) > 1 )
	{
		dir = vectornormalize( dir ) * 72;
	}

	self BotBuiltinBotMovement( int( dir[ 0 ] ), int( dir[ 1 ] ) );
}

/*
	Bot moves towards the point
*/
doBotMovement()
{
	self endon( "disconnect" );
	self endon( "death" );

	data = spawnstruct();
	data.wasmantling = false;
	
	data.check_edge = 0;
	data.edge_until = 0;
	for ( data.i = 0; true; data.i += 0.05 )
	{
		wait 0.05;
		
		waittillframeend;
		self doBotMovement_loop( data );
	}
}

/*
	The hold breath thread.
*/
watchHoldBreath()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 1;
		
		if ( self.bot.isfrozen )
		{
			continue;
		}
		
		self holdbreath( self playerads() > 0 );
	}
}

/*
	Commits to the engine's normal frag throwback interaction. The reservation
	prevents every nearby bot from pressing frag for the same grenade.
*/
bot_throwback_grenade( frag )
{
	self endon( "disconnect" );
	self endon( "death" );

	if ( !isdefined( frag ) || !isdefined( frag.grenade ) )
	{
		return;
	}

	frag.throwback = self;
	self BotNotifyBotEvent( "throwback", "start", frag );
	self thread frag( 0.12 );
	wait 0.45;

	if ( isdefined( frag ) && isdefined( frag.throwback ) && frag.throwback == self )
	{
		frag.throwback = undefined;
	}

	self BotNotifyBotEvent( "throwback", "stop", frag );
}

/*
	Sometimes throws back a nearby, settled hostile frag.
*/
grenade_danager_loop()
{
	myEye = self geteye();
	
	for ( i = level.bots_fraglist.count - 1; i >= 0; i-- )
	{
		frag = level.bots_fraglist.data[ i ];

		if ( !isdefined( frag ) || !isdefined( frag.grenade ) )
		{
			continue;
		}

		if ( level.teambased && frag.team == self.team )
		{
			continue;
		}

		if ( isdefined( frag.owner ) && frag.owner == self )
		{
			continue;
		}
		
		if ( isdefined( frag.throwback ) && frag.throwback != self )
		{
			continue;
		}

		if ( lengthsquared( frag.velocity ) > 130 * 130 )
		{
			continue;
		}

		if ( distancesquared( self.origin, frag.origin ) > 145 * 145 )
		{
			continue;
		}
		
		if ( !bullettracepassed( myEye, frag.origin, false, frag.grenade ) )
		{
			continue;
		}

		skill = self.pers[ "bots" ][ "skill" ][ "base" ];
		chance = 12 + skill * 9;

		if ( self maps\mp\bots\_bot_script::bot_is_competitive() )
		{
			chance += 10;
		}

		if ( chance > 88 )
		{
			chance = 88;
		}

		roll = int( abs( self getentitynumber() * 37 + frag.grenade getentitynumber() * 19 + frag.track_time ) ) % 100;

		if ( roll >= chance )
		{
			continue;
		}

		self thread bot_throwback_grenade( frag );
		break;
	}
}

/*
	Throws back frag grenades
*/
grenade_danager()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 0.1;
		
		if ( self inLastStand() && !self _hasperk( "specialty_laststandoffhand" ) && !self inFinalStand() )
		{
			continue;
		}
		
		if ( self.bot.isfrozen || level.gameended || !gameflag( "prematch_done" ) )
		{
			continue;
		}
		
		if ( self.bot.isfraggingafter || self.bot.issmokingafter || self isusingremote() )
		{
			continue;
		}
		
		if ( self isDefusing() || self isPlanting() )
		{
			continue;
		}
		
		if ( !getdvarint( "bots_play_nade" ) )
		{
			continue;
		}
		
		self grenade_danager_loop();
	}
}

/*
	Bots will update its needed stance according to the nodes on the level. Will also allow the bot to sprint when it can.
*/
stance_loop()
{
	toStance = "stand";
	
	if ( self.bot.next_wp != -1 )
	{
		toStance = level.waypoints[ self.bot.next_wp ].type;

		if ( toStance == "prone" && self.bot.second_next_wp != -1 && level.waypoints[ self.bot.second_next_wp ].type == "prone" )
		{
			self.bot.prone_route = true;
		}
		else if ( toStance != "prone" )
		{
			self.bot.prone_route = false;
		}
	}
	else
	{
		self.bot.prone_route = false;
	}

	if ( self.bot.prone_route )
	{
		toStance = "prone";
	}
	
	if ( !isdefined( toStance ) )
	{
		toStance = "crouch";
	}
	
	if ( toStance == "stand" && !self.bot.air_escape_active && self.bot.fast_travel_until <= gettime() && randomint( 100 ) <= self.pers[ "bots" ][ "behavior" ][ "crouch" ] )
	{
		toStance = "crouch";
	}
	
	if ( self.hasriotshieldequipped && isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && isplayer( self.bot.target.entity ) )
	{
		toStance = "crouch";
	}
	
	if ( toStance == "climb" )
	{
		self.bot.climbing = true;
		toStance = "stand";
	}
	
	if ( toStance != "stand" && toStance != "crouch" && toStance != "prone" )
	{
		toStance = "crouch";
	}

	if ( toStance == "stand" )
	{
		self stand();
	}
	else if ( toStance == "crouch" )
	{
		self crouch();
	}
	else
	{
		self prone();
	}
	
	chance = self.pers[ "bots" ][ "behavior" ][ "sprint" ];

	if ( self.bot.air_escape_active )
	{
		chance = 100;
	}
	else if ( self.bot.fast_travel_until > gettime() )
	{
		chance = 100;
	}
	
	if ( gettime() - self.lastspawntime < 5000 )
	{
		chance *= 2;
	}
	
	if ( isdefined( self.bot.script_goal ) && distancesquared( self.origin, self.bot.script_goal ) > 256 * 256 )
	{
		chance *= 2;
	}
	
	if ( toStance != "stand" || self.bot.isreloading || self.bot.issprinting || self.bot.isfraggingafter || self.bot.issmokingafter )
	{
		return;
	}
	
	if ( randomint( 100 ) > chance )
	{
		return;
	}
	
	if ( !self.bot.air_escape_active && isdefined( self.bot.target ) && self canFire( self getcurrentweapon() ) && self isInRange( self.bot.target.dist, self getcurrentweapon() ) )
	{
		return;
	}
	
	sprintCooldown = 2000;

	if ( self.bot.fast_travel_until > gettime() )
	{
		sprintCooldown = 650;
	}

	if ( !self.bot.air_escape_active && self.bot.sprintendtime != -1 && gettime() - self.bot.sprintendtime < sprintCooldown )
	{
		return;
	}
	
	if ( !isdefined( self.bot.towards_goal ) || distancesquared( self.origin, physicstrace( self geteye(), self geteye() + anglestoforward( self getplayerangles() ) * 1024, false, undefined ) ) < level.bots_minsprintdistance || getConeDot( self.bot.towards_goal, self.origin, self getplayerangles() ) < 0.75 )
	{
		return;
	}
	
	self thread sprint();
	self thread setBotWantSprint();
}

/*
	Stops the sprint fix when goal is completed
*/
setBotWantSprint()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	self notify( "setBotWantSprint" );
	self endon( "setBotWantSprint" );
	
	self.bot.wantsprint = true;
	
	self waittill_notify_or_timeout( "kill_goal", 10 );
	
	self.bot.wantsprint = false;
}

/*
	Bots will update its needed stance according to the nodes on the level. Will also allow the bot to sprint when it can.
*/
stance()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill_either( "finished_static_waypoints", "new_static_waypoint" );
		
		self.bot.climbing = false;
		
		if ( self.bot.isfrozen || self isusingremote() )
		{
			continue;
		}
		
		self stance_loop();
	}
}

/*
	Bot will wait until firing.
*/
check_reload()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill_notify_or_timeout( "weapon_fired", 5 );
		self thread reload_thread();
	}
}

/*
	Bot will reload after firing if needed.
*/
reload_thread()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "weapon_fired" );
	
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	reloadDelay = 2.55 - skill * 0.17;
	reloadDelay += ( self BotGetPersonalityValue( "patience" ) - 50 ) / 200.0;

	if ( reloadDelay < 1.25 )
	{
		reloadDelay = 1.25;
	}

	self endon( "weapon_change" );
	wait reloadDelay;
	// Do not queue a top-up just as a slow lever or bolt closes. Give the
	// next aiming decision time to reach the trigger. A new shot
	// cancels this job. An empty weapon can start loading immediately.
	grace = self.bot.cycle_until + 125 - gettime();
	if ( grace > 0 && self.bot.manual_ms > 0 && self.bot.cycle_weapon == self getcurrentweapon() &&
		self getweaponammoclip( self.bot.cycle_weapon ) > 0 )
		wait ( grace / 1000.0 );
	
	if ( self.bot.isfrozen || level.gameended || !gameflag( "prematch_done" ) )
	{
		return;
	}
	
	if ( self.bot.isreloading || self.bot.isfraggingafter || self.bot.issmokingafter || self.bot.isfrozen )
	{
		return;
	}
	
	cur = self getcurrentweapon();
	
	if ( cur == "" || cur == "none" )
	{
		return;
	}
	
	if ( isweaponcliponly( cur ) || !self getweaponammostock( cur ) || self isusingremote() )
	{
		return;
	}
	
	maxsize = weaponclipsize( cur );
	cursize = self getweaponammoclip( cur );

	if ( maxsize <= 0 )
	{
		return;
	}

	// Do not start a voluntary reload in a live gunfight while usable rounds
	// remain. An empty weapon still has to reload immediately.
	if ( cursize > 0 && isdefined( self.bot.target ) && self.bot.target.trace_time > 0 && self.bot.target.no_trace_time < 350 )
	{
		return;
	}

	reloadRatio = 0.42 + skill * 0.03;

	switch ( self.bot.weapon_personality )
	{
		case "mag_dumper":
			reloadRatio = 0.18;
			break;

		case "ammo_conserver":
			reloadRatio = 0.60;
			break;

		case "anchor_gunner":
			reloadRatio = 0.32;
			break;

		case "precision_tapper":
			reloadRatio = 0.50;
			break;

		case "run_and_gun":
			reloadRatio = 0.30;
			break;
	}

	if ( cursize / maxsize < reloadRatio )
	{
		self thread reload();
	}
}

/*
	Updates the bot's target bone
*/
updateBones()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	for ( ;; )
	{
		oldbones = self.pers[ "bots" ][ "skill" ][ "bones" ];
		bones = strtok( oldbones, "," );
		
		while ( oldbones == self.pers[ "bots" ][ "skill" ][ "bones" ] )
		{
			boneHold = self.pers[ "bots" ][ "skill" ][ "bone_update_interval" ] * self.pers[ "bots" ][ "human_aim" ].bone_hold_scale;

			if ( boneHold < 0.35 )
			{
				boneHold = 0.35;
			}

			self waittill_any_timeout( boneHold, "new_enemy" );
			
			if ( !isalive( self ) )
			{
				return;
			}
			
			if ( !isdefined( self.bot.target ) )
			{
				continue;
			}
			
			selectedBone = random( bones );
			headBias = self.pers[ "bots" ][ "human_aim" ].head_bias;

			if ( selectedBone == "j_head" && headBias < 0 && randomint( 100 ) < abs( headBias ) )
			{
				selectedBone = "j_spineupper";
			}
			else if ( selectedBone != "j_head" && headBias > 0 && randomint( 100 ) < headBias )
			{
				selectedBone = "j_head";
			}

			self.bot.target.bone = selectedBone;
		}
	}
}

/*
	Creates the base target obj
*/
createTargetObj( ent, theTime )
{
	obj = spawnstruct();
	obj.entity = ent;
	obj.last_seen_pos = ( 0, 0, 0 );
	obj.dist = 0;
	obj.time = theTime;
	obj.trace_time = 0;
	obj.no_trace_time = 0;
	obj.trace_time_time = 0;
	obj.rand = randomint( 100 );
	obj.didlook = false;
	obj.offset = undefined;
	obj.bone = undefined;
	obj.visible_bone = undefined;
	obj.actual_aim_bone = undefined;
	obj.last_seen_aim_pos = undefined;
	obj.aim_offset = undefined;
	obj.aim_offset_base = undefined;
	obj.human_aim_current = ( 0, 0, 0 );
	obj.human_aim_target = ( 0, 0, 0 );
	obj.human_aim_next_time = 0;
	obj.knife_decided = false;
	obj.knife_aim_error = ( 0, 0, 0 );
	obj.last_seen_firing = false;
	obj.last_seen_velocity = ( 0, 0, 0 );
	obj.tracked_velocity = undefined;
	obj.suppress_decided = false;
	obj.suppress_fire_until = 0;
	obj.suppress_hard_until = 0;
	obj.suppress_confirmed_until = 0;
	obj.suppress_next_jitter = 0;
	obj.suppress_aim_offset = ( 0, 0, 0 );
	obj.suppress_feedback_pos = undefined;
	obj.suppress_feedback_until = 0;
	obj.search_pos = undefined;
	obj.search_phase = -1;
	obj.search_seed = randomint( 100 );
	obj.fast_reaction = false;
	obj.intentional_miss_until = 0;
	obj.intentional_miss_angles = ( 0, 0, 0 );
	obj.hit_confirmed_until = 0;
	obj.fire_style_roll = randomint( 100 );
	obj.fire_spray_offset = ( 0, 0, 0 );
	obj.fire_spray_next_time = 0;
	obj.acquisition_error_angles = ( 0, 0, 0 );
	obj.acquisition_error_until = 0;

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	if ( skill <= 3 && !isdefined( self.pers["bots"]["skill"]["band"] ) && !self.pers[ "bots" ][ "behavior" ][ "slow_reaction" ] )
	{
		obj.fast_reaction = true;
		missChance = 84 - skill * 6;

		if ( randomint( 100 ) < missChance )
		{
			missAngle = 3.8 - skill * 0.65;
			obj.intentional_miss_until = randomintrange( 450, 850 );
			obj.intentional_miss_angles = ( randomfloatrange( 0 - missAngle * 0.65, missAngle * 0.65 ),
					randomfloatrange( 0 - missAngle, missAngle ), 0 );
		}
	}

	self botSeedAcquisitionError( obj, false );

	return obj;
}

/*
	Seeds a short first-correction error. Even excellent players acquire near a
	target and then settle; they do not place the crosshair on the exact head in
	the first rendered frame. Reacquisition is easier than a brand-new target.
*/
botSeedAcquisitionError( obj, reacquired )
{
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	amount = ( 1.85 - skill * 0.17 ) * self.pers[ "bots" ][ "human_aim" ].acquisition_scale;
	settleTime = ( 1150 - skill * 100 ) * self.pers[ "bots" ][ "human_aim" ].settle_scale;

	if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
	{
		amount *= 1.22;
		if ( self.bot.bw_run_stage == 4 && randomint( 100 ) < 24 )
		{
			amount *= 1.45;
			settleTime += 140;
		}
	}

	if ( isdefined( reacquired ) && reacquired )
	{
		amount *= 0.72;
		settleTime *= 0.82;
	}

	if ( amount < 0.35 )
	{
		amount = 0.35;
	}

	if ( settleTime < 300 )
	{
		settleTime = 300;
	}

	obj.acquisition_error_angles = ( randomfloatrange( ( 0 - amount ) * 0.55, amount * 0.55 ),
			randomfloatrange( 0 - amount, amount ), 0 );
	obj.acquisition_error_until = int( settleTime );
}

applyHumanAcquisitionError( obj, aimpos, eyePos )
{
	// A target can be visible in the periphery long before it is selected.
	// Only the time spent actually aiming should settle the opening error.
	elapsed = obj.trace_time;
	if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
		elapsed = min( elapsed, max( 0, gettime() - self.bot.focus_since ) );
	if ( !isdefined( obj.acquisition_error_until ) || obj.acquisition_error_until <= 0 || elapsed >= obj.acquisition_error_until )
	{
		return aimpos;
	}

	range = distance( eyePos, aimpos );
	progress = elapsed / ( obj.acquisition_error_until + 0.0 );
	scalar = 1 - progress;
	scalar *= scalar;
	aimAngles = vectortoangles( aimpos - eyePos );
	aimAngles = ( aimAngles[ 0 ] + obj.acquisition_error_angles[ 0 ] * scalar,
			aimAngles[ 1 ] + obj.acquisition_error_angles[ 1 ] * scalar, 0 );
	return eyePos + anglestoforward( aimAngles ) * range;
}

/*
	Updates the target object's difficulty missing aim, inaccurate shots
*/
updateAimOffset( obj, theTime )
{
	if ( !isdefined( obj.aim_offset_base ) )
	{
		offsetAmount = self.pers[ "bots" ][ "skill" ][ "aim_offset_amount" ];
		
		if ( offsetAmount > 0 )
		{
			obj.aim_offset_base = ( randomfloatrange( 0 - offsetAmount, offsetAmount ),
						randomfloatrange( 0 - offsetAmount, offsetAmount ),
						randomfloatrange( 0 - offsetAmount, offsetAmount ) );
		}
		else
		{
			obj.aim_offset_base = ( 0, 0, 0 );
		}
	}
	
	aimDiffTime = self.pers[ "bots" ][ "skill" ][ "aim_offset_time" ] * 1000;
	objCreatedFor = obj.trace_time;
	
	if ( objCreatedFor >= aimDiffTime )
	{
		offsetScalar = 0;
	}
	else
	{
		offsetScalar = 1 - objCreatedFor / aimDiffTime;
	}
	
	obj.aim_offset = obj.aim_offset_base * offsetScalar;
}

/*
	Adds small, smoothly changing angular corrections to combat aim. The bot still
	uses its configured accuracy values; this prevents a perfectly fixed crosshair
	when those values have already settled to zero.
*/
humanizeTargetAim( obj, aimpos, eyePos, adsAmount )
{
	if ( !isdefined( obj.human_aim_current ) )
	{
		obj.human_aim_current = ( 0, 0, 0 );
		obj.human_aim_target = ( 0, 0, 0 );
		obj.human_aim_next_time = 0;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	if ( skill < 1 )
	{
		skill = 1;
	}
	else if ( skill > 7 )
	{
		skill = 7;
	}

	now = gettime();

	if ( obj.human_aim_next_time <= now )
	{
		amount = 0.65 - skill * 0.065;
		if ( self.pers["bots"]["skill"]["band"] == 8 ) amount *= 0.16;

		if ( adsAmount > 0 )
		{
			amount *= 1 - adsAmount * 0.35;
		}

		obj.human_aim_target = ( randomfloatrange( 0 - amount, amount ),
					randomfloatrange( 0 - amount, amount ), 0 );
		obj.human_aim_next_time = now + randomintrange( 110, 230 );
	}

	correction = 0.28 + skill * 0.045;
	obj.human_aim_current += ( obj.human_aim_target - obj.human_aim_current ) * correction;

	range = distance( eyePos, aimpos );

	if ( range <= 0 )
	{
		return aimpos;
	}

	aimAngles = vectortoangles( aimpos - eyePos );
	aimAngles = ( aimAngles[ 0 ] + obj.human_aim_current[ 0 ],
			aimAngles[ 1 ] + obj.human_aim_current[ 1 ], 0 );

	return eyePos + anglestoforward( aimAngles ) * range;
}

/*
	Large flicks take longer than tiny tracking corrections, even on profiles with
	a very low configured aim_time. This caps angular speed instead of weakening
	the bot's final accuracy.
*/
getHumanAimTime( aimpos, eyePos, currentAngles, configuredTime )
{
	desiredAngles = vectortoangles( aimpos - eyePos );
	pitchDelta = abs( angleclamp180( desiredAngles[ 0 ] - currentAngles[ 0 ] ) );
	yawDelta = abs( angleclamp180( desiredAngles[ 1 ] - currentAngles[ 1 ] ) );
	angularDelta = pitchDelta;

	if ( yawDelta > angularDelta )
	{
		angularDelta = yawDelta;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	turnRate = ( 300 + skill * 45 ) * self.pers[ "bots" ][ "human_aim" ].turn_scale;
	humanTime = angularDelta / turnRate;

	if ( angularDelta > 20 )
	{
		humanTime += 0.025;
	}

	if ( humanTime > configuredTime )
	{
		return humanTime;
	}

	return configuredTime;
}

/*
	A stationary or loudly firing opponent is easier for a human to read. This
	shortens both the reaction and correction time without changing final accuracy.
*/
getTargetReadabilityFactor( obj )
{
	if ( !isdefined( obj ) || !isdefined( obj.entity ) || !isplayer( obj.entity ) )
	{
		return 1.0;
	}

	factor = 1.0;
	if ( lengthsquared( obj.last_seen_velocity ) < 40 * 40 )
		factor *= 0.86;
	if ( obj.last_seen_firing )
		factor *= 0.82;
	if ( obj.dist > 1650 * 1650 )
	{
		if ( isdefined( self.bw_live ) && self.bw_live.kind == "specialist" &&
			self maps\mp\bots\_bw_specialist::readable( obj.entity ) )
			factor *= 0.94;
		else
			factor *= 1.12;
	}
	if ( isdefined( obj.visible_bone ) && issubstr( obj.visible_bone, "ankle" ) )
		factor *= 1.24;

	if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
		return max( 0.94, factor );

	if ( factor < 0.72 )
	{
		factor = 0.72;
	}

	return factor;
}

/*
	Returns the target-specific reaction delay. Weak fast-reaction profiles fire
	early, but their target object supplies a deliberate opening miss instead.
*/
getEffectiveTargetReactionTime( obj, configuredTime, initialTarget )
{
	reactionTime = configuredTime;
	if ( isdefined( self.pers["bots"]["skill"]["band"] ) )
	{
		scale = self getTargetReadabilityFactor( obj ) * self.pers["bots"]["human_aim"].reaction_scale;
		reactionTime = int( configuredTime * clamp( scale, 0.92, 1.18 ) );
		slot = self.pers["bots"]["skill"]["band"];
		if ( initialTarget )
		{
			if ( slot == 8 ) return int( clamp( reactionTime, 80, 140 ) );
			if ( slot == 7 ) return int( clamp( reactionTime, 160, 240 ) );
			if ( slot == 6 ) return int( clamp( reactionTime, 245, 330 ) );
			if ( slot == 5 ) return int( clamp( reactionTime, 325, 435 ) );
			if ( slot == 4 ) return int( clamp( reactionTime, 425, 570 ) );
			if ( slot == 3 ) return int( clamp( reactionTime, 598, 768 ) );
			return configuredTime;
		}
		if ( slot == 8 ) return int( max( 70, reactionTime ) );
		return int( max( 150, reactionTime ) );
	}

	if ( isdefined( obj.fast_reaction ) && obj.fast_reaction )
	{
		skill = self.pers[ "bots" ][ "skill" ][ "base" ];
		reactionTime = 90 + skill * 30;

		if ( isdefined( initialTarget ) && initialTarget )
		{
			reactionTime += 60;
		}
	}

	reactionTime = int( reactionTime * self getTargetReadabilityFactor( obj ) * self.pers[ "bots" ][ "human_aim" ].reaction_scale );

	if ( reactionTime < 50 )
	{
		reactionTime = 50;
	}

	return reactionTime;
}

/*
	Offsets the opening aim by a small angular error, which scales naturally with
	distance. The bot visibly corrects onto the target after the opening burst.
*/
applyIntentionalAimMiss( obj, aimpos, eyePos )
{
	if ( !isdefined( obj.intentional_miss_until ) || obj.trace_time >= obj.intentional_miss_until )
	{
		return aimpos;
	}

	range = distance( eyePos, aimpos );
	aimAngles = vectortoangles( aimpos - eyePos );
	aimAngles = ( aimAngles[ 0 ] + obj.intentional_miss_angles[ 0 ],
			aimAngles[ 1 ] + obj.intentional_miss_angles[ 1 ], 0 );
	return eyePos + anglestoforward( aimAngles ) * range;
}

/*
	Leads the remembered position and slightly favors the center of a known enemy
	group. Only target objects already seen by this bot are considered.
*/
botGetSmartGrenadeTarget( obj, nade )
{
	basePos = obj.last_seen_pos;
	velocity = obj.last_seen_velocity;

	if ( !isdefined( velocity ) )
	{
		velocity = ( 0, 0, 0 );
	}

	if ( lengthsquared( velocity ) > 320 * 320 )
	{
		velocity = vectornormalize( velocity ) * 320;
	}

	range = distance( self.origin, basePos );
	leadTime = 0.12 + range / 1400;
	lostLead = obj.no_trace_time / 1000;

	if ( lostLead > 0.75 )
	{
		lostLead = 0.75;
	}

	leadTime += lostLead;

	if ( nade == "frag_grenade_mp" )
	{
		leadTime *= 0.7;
	}
	else if ( leadTime > 1.15 )
	{
		leadTime = 1.15;
	}

	total = basePos + velocity * leadTime;
	count = 1;
	keys = getarraykeys( self.bot.targets );

	for ( i = 0; i < keys.size; i++ )
	{
		other = self.bot.targets[ keys[ i ] ];

		if ( !isdefined( other ) || !isdefined( other.entity ) || other.entity == obj.entity || !isplayer( other.entity ) || !isalive( other.entity ) )
		{
			continue;
		}

		if ( other.no_trace_time > 1500 || distancesquared( other.last_seen_pos, basePos ) > 300 * 300 )
		{
			continue;
		}

		otherVelocity = other.last_seen_velocity;

		if ( !isdefined( otherVelocity ) )
		{
			otherVelocity = ( 0, 0, 0 );
		}

		if ( lengthsquared( otherVelocity ) > 320 * 320 )
		{
			otherVelocity = vectornormalize( otherVelocity ) * 320;
		}

		total += other.last_seen_pos + otherVelocity * leadTime;
		count++;
	}

	result = total / count;

	// Keep imperfect velocity estimates from producing impossible cross-map throws.
	if ( distancesquared( result, basePos ) > 360 * 360 )
	{
		result = basePos + vectornormalize( result - basePos ) * 360;
	}

	return result;
}

/*
	Pre-aims an intelligent throw before pressing the offhand button. This matters
	most for tacticals and Semtex, which should not need a long artificial cook.
*/
throwSmartGrenade( nade, pos, cookTime )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "spawned_player" );

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	maxAimTime = 700 - skill * 50;
	startTime = gettime();
	aimpos = self botGetGrenadeAimPosition( pos, nade );

	while ( gettime() - startTime < maxAimTime && getConeDot( aimpos, self geteye(), self getplayerangles() ) < 0.995 )
	{
		wait 0.05;
	}

	if ( !self botGrenadeIsSafe( pos, nade ) || !self botGrenadePathClear( pos, nade ) )
	{
		self.bot.grenade_aim_pos = undefined;
		self.bot.grenade_aim_nade = undefined;
		return;
	}

	if ( isSecondaryGrenade( nade ) )
	{
		self thread smoke( cookTime );
	}
	else
	{
		self thread frag( cookTime );
	}
}

/*
	Predicts a moving player's position for the throwing knife. The projectile
	lead remains accurate for strong profiles while lower profiles retain a small
	human error chosen once per attempt rather than jittering every frame.
*/
botGetThrowingKnifeTarget( obj, target )
{
	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	velocity = target getvelocity();

	if ( lengthsquared( velocity ) > 400 * 400 )
	{
		velocity = vectornormalize( velocity ) * 400;
	}

	range = distance( self.origin, target.origin );
	flightTime = range / 1500;
	leadAccuracy = 0.72 + skill * 0.04;

	return target.origin + velocity * flightTime * leadAccuracy + obj.knife_aim_error;
}

/*
	Continuously refreshes knife lead while the bot raises its hand, then releases
	only with a clear lane and a settled crosshair.
*/
throwSmartKnife( obj, target )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "spawned_player" );

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	maxAimTime = 650 - skill * 35;
	startTime = gettime();
	aligned = false;

	for ( ;; )
	{
		if ( !isdefined( target ) || !isreallyalive( target ) || !isdefined( self.bot.target ) || self.bot.target.entity != target || self.bot.target.no_trace_time )
		{
			break;
		}

		pos = self botGetThrowingKnifeTarget( obj, target );
		aimpos = self botGetGrenadeAimPosition( pos, "throwingknife_mp" );

		if ( !self botGrenadePathClear( pos, "throwingknife_mp", target ) )
		{
			break;
		}

		self.bot.grenade_aim_pos = pos;
		self.bot.grenade_aim_nade = "throwingknife_mp";

		if ( gettime() - startTime >= 100 && getConeDot( aimpos, self geteye(), self getplayerangles() ) > 0.998 )
		{
			aligned = true;
			break;
		}

		if ( gettime() - startTime >= maxAimTime )
		{
			aligned = ( getConeDot( aimpos, self geteye(), self getplayerangles() ) > 0.995 );
			break;
		}

		wait 0.05;
	}

	if ( aligned && isreallyalive( target ) && isdefined( self.bot.target ) && self.bot.target.entity == target )
	{
		pos = self botGetThrowingKnifeTarget( obj, target );

		if ( self botGrenadePathClear( pos, "throwingknife_mp", target ) )
		{
			self.bot.grenade_aim_pos = pos;
			self.bot.grenade_aim_nade = "throwingknife_mp";
			self thread frag( 0.05 );
			return;
		}
	}

	self.bot.grenade_aim_pos = undefined;
	self.bot.grenade_aim_nade = undefined;
}

/*
	Starts a dedicated throwing-knife attempt against a visible player.
*/
tryThrowingKnife( obj, target, usingRemote )
{
	if ( usingRemote || self.bot.air_escape_active || obj.knife_decided || gettime() < self.bot.throwingknife_cooldown || self.bot.isfraggingafter || self.bot.issmokingafter || !getdvarint( "bots_play_nade" ) )
	{
		return false;
	}

	if ( !self hasweapon( "throwingknife_mp" ) || !self getammocount( "throwingknife_mp" ) )
	{
		return false;
	}

	reactionTime = self.pers[ "bots" ][ "skill" ][ "reaction_time" ];

	if ( obj.trace_time < reactionTime + 100 )
	{
		return false;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	range = distance( self.origin, target.origin );
	maxRange = 800 + skill * 115;
	shieldBreacher = self BotCombatClassIs( "shield_breacher" ) && maps\mp\bots\_bw_secondary::shield( self getcurrentweapon() );

	if ( self BotCombatClassIs( "knife_runner" ) )
	{
		maxRange += 250;
	}
	else if ( shieldBreacher )
	{
		maxRange += 125;

		// Do not lower the shield for a throw while the opponent is actively
		// shooting into its front. Wait for the same readable opening a human
		// shield player would use.
		if ( self BotShieldTargetFiresAtBot( target ) )
		{
			return false;
		}
	}

	if ( range < 220 || range > maxRange )
	{
		return false;
	}

	obj.knife_decided = true;
	chance = 28 + skill * 9;

	if ( self BotCombatClassIs( "knife_runner" ) )
	{
		chance += 25;
	}
	else if ( shieldBreacher )
	{
		chance += 18;
	}

	if ( target isPlanting() || target isDefusing() || lengthsquared( target getvelocity() ) < 40 * 40 )
	{
		chance += 12;
	}

	if ( chance > 95 )
	{
		chance = 95;
	}

	if ( maps\mp\bots\_bw_secondary::shield( target getcurrentweapon() ) && getConeDot( self.origin, target.origin, target getplayerangles() ) > 0.5 )
	{
		return false;
	}

	if ( randomint( 100 ) >= chance )
	{
		return false;
	}

	error = ( 7 - skill ) * 1.5;

	if ( error > 0 )
	{
		obj.knife_aim_error = ( randomfloatrange( 0 - error, error ),
					randomfloatrange( 0 - error, error ),
					randomfloatrange( ( 0 - error ) * 0.4, error * 0.4 ) );
	}
	else
	{
		// Perfect knife profiles need no random call; IW4 warns on range 0, 0.
		obj.knife_aim_error = ( 0, 0, 0 );
	}

	pos = self botGetThrowingKnifeTarget( obj, target );

	if ( !self botGrenadePathClear( pos, "throwingknife_mp", target ) )
	{
		return false;
	}

	knifeCooldown = 6000;

	if ( self BotCombatClassIs( "knife_runner" ) )
	{
		knifeCooldown = 3500;
	}
	else if ( shieldBreacher )
	{
		knifeCooldown = 4500;
	}

	self.bot.throwingknife_cooldown = gettime() + knifeCooldown;
	self.bot.grenade_aim_pos = pos;
	self.bot.grenade_aim_nade = "throwingknife_mp";
	self notify( "kill_goal" );
	self thread throwSmartKnife( obj, target );

	return true;
}

/*
	Updates the target object to be traced Has LOS
*/
targetObjUpdateTraced( obj, daDist, ent, theTime, isScriptObj, usingRemote, visibleBone )
{
	regainedSight = obj.no_trace_time > 0;
	lostSightTime = obj.no_trace_time;
	distClose = self.pers[ "bots" ][ "skill" ][ "dist_start" ];
	distClose *= self.bot.cur_weap_dist_multi;
	distClose *= distClose;
	
	distMax = self.pers[ "bots" ][ "skill" ][ "dist_max" ];
	distMax *= self.bot.cur_weap_dist_multi;
	distMax *= distMax;
	
	timeMulti = 1;
	
	if ( !usingRemote && !isScriptObj )
	{
		if ( daDist > distMax )
		{
			timeMulti = 0;
		}
		else if ( daDist > distClose )
		{
			timeMulti = 1 - ( ( daDist - distClose ) / ( distMax - distClose ) );
		}
	}
	
	obj.no_trace_time = 0;
	obj.trace_time += int( 50 * timeMulti );
	obj.dist = daDist;
	obj.last_seen_pos = ent.origin;
	obj.estimate_bucket = undefined;
	obj.visible_bone = visibleBone;

	if ( isplayer( ent ) && isdefined( visibleBone ) )
	{
		visiblePos = ent gettagorigin( visibleBone );

		if ( isdefined( visiblePos ) )
		{
			obj.last_seen_aim_pos = visiblePos;
		}
	}
	else
	{
		obj.last_seen_aim_pos = ent.origin;

		if ( isdefined( obj.offset ) )
		{
			obj.last_seen_aim_pos += obj.offset;
		}
	}
	obj.trace_time_time = theTime;
	obj.suppress_decided = false;
	obj.suppress_fire_until = 0;
	obj.suppress_hard_until = 0;
	obj.suppress_confirmed_until = 0;
	obj.suppress_next_jitter = 0;
	obj.suppress_aim_offset = ( 0, 0, 0 );
	obj.suppress_feedback_pos = undefined;
	obj.suppress_feedback_until = 0;
	obj.search_pos = undefined;
	obj.search_phase = -1;
	if ( isplayer( ent ) )
	{
		obj.last_seen_velocity = ent getvelocity();
		if ( !isdefined( obj.tracked_velocity ) || lostSightTime > 300 )
			obj.tracked_velocity = obj.last_seen_velocity;
		else
			obj.tracked_velocity += ( obj.last_seen_velocity - obj.tracked_velocity ) * self.pers[ "bots" ][ "human_aim" ].tracking_filter;
		obj.last_seen_firing = isdefined( ent.bots_firing ) && ent.bots_firing;
	}

	if ( regainedSight && lostSightTime > 250 && isplayer( ent ) )
	{
		self botSeedAcquisitionError( obj, true );
		if ( isdefined( self.bot.target ) && self.bot.target == obj )
		{
			self BotReleaseAction( "search", "target_visible" );
			self notify( "new_enemy" );
		}
	}

	self updateAimOffset( obj, theTime );
}

/*
	Updates the target object to be not traced No LOS
*/
targetObjUpdateNoTrace( obj )
{
	obj.no_trace_time += 50;
	obj.trace_time = 0;
	obj.didlook = false;
	obj.visible_bone = undefined;
	obj.actual_aim_bone = undefined;

	if ( obj.no_trace_time == 50 )
	{
		obj.knife_decided = false;
	}
}

/*
	Returns true if myEye can see the bone of self
*/
checkTraceForBone( myEye, bone )
{
	boneLoc = self gettagorigin( bone );
	
	if ( !isdefined( boneLoc ) )
	{
		return false;
	}
	
	trace = bullettrace( myEye, boneLoc, false, undefined );
	
	return ( sighttracepassed( myEye, boneLoc, false, undefined ) && ( trace[ "fraction" ] >= 1.0 || trace[ "surfacetype" ] == "glass" ) );
}

/*
	Returns the body region that actually established line of sight. The caller
	may aim at another configured bone only if that bone also passes its own trace.
*/
botGetVisiblePlayerBone( player, myEye, usingRemote, vehEnt )
{
	if ( usingRemote )
	{
		if ( player _hasperk( "specialty_coldblooded" ) )
		{
			return undefined;
		}

		headPos = player gettagorigin( "j_head" );

		if ( isdefined( headPos ) && bullettracepassed( myEye, headPos, false, vehEnt ) )
		{
			return "j_head";
		}

		return undefined;
	}

	if ( player checkTraceForBone( myEye, "j_head" ) )
	{
		return "j_head";
	}

	if ( player checkTraceForBone( myEye, "j_spineupper" ) )
	{
		return "j_spineupper";
	}

	if ( player checkTraceForBone( myEye, "j_ankle_le" ) )
	{
		return "j_ankle_le";
	}

	if ( player checkTraceForBone( myEye, "j_ankle_ri" ) )
	{
		return "j_ankle_ri";
	}

	return undefined;
}

/*
	The main target thread, will update the bot's main target. Will auto target enemy players and handle script targets.
*/
botUpdateScriptTarget( myEye, theTime, rememberTime, usingRemote, ignoreSmoke )
{
	if ( !isdefined( self.bot.script_target ) )
	{
		return undefined;
	}

	ent = self.bot.script_target;
	key = ent getentitynumber() + "";
	dist = distancesquared( self.origin, ent.origin );
	obj = self.bot.targets[ key ];
	hasObject = isdefined( obj );
	entOrigin = ent.origin;

	if ( isdefined( self.bot.script_target_offset ) )
	{
		entOrigin += self.bot.script_target_offset;
	}

	if ( ( ignoreSmoke || SmokeTrace( myEye, entOrigin, level.smokeradius ) ) && bullettracepassed( myEye, entOrigin, false, ent ) )
	{
		if ( !hasObject )
		{
			obj = self createTargetObj( ent, theTime );
			obj.offset = self.bot.script_target_offset;
			self.bot.targets[ key ] = obj;
		}

		self targetObjUpdateTraced( obj, dist, ent, theTime, true, usingRemote, undefined );
		return obj;
	}

	if ( !hasObject )
	{
		return undefined;
	}

	self targetObjUpdateNoTrace( obj );

	if ( obj.no_trace_time > rememberTime )
	{
		self.bot.targets[ key ] = undefined;
		return undefined;
	}

	return obj;
}

/*
	Returns the horizontal dot against the fixed map-facing direction of a mounted
	minigun. 0.707 is a 45 degree half-angle and therefore a 90 degree total arc.
*/
botGetStationaryTurretArcDot( pos )
{
	if ( !isdefined( self.bot.stationary_turret_forward ) )
	{
		return 1.0;
	}

	toPos = ( pos[ 0 ] - self.origin[ 0 ], pos[ 1 ] - self.origin[ 1 ], 0 );

	if ( lengthsquared( toPos ) <= 1 )
	{
		return 1.0;
	}

	forward = ( self.bot.stationary_turret_forward[ 0 ], self.bot.stationary_turret_forward[ 1 ], 0 );
	return vectordot( vectornormalize( forward ), vectornormalize( toPos ) );
}

/*
	Map miniguns are belt-fed fixed weapons. Once a visible target is acquired the
	bot holds the trigger continuously instead of inheriting its loadout weapon's
	burst personality. Losing sight, leaving the arc or dismounting releases it.
*/
botSetStationaryTurretFire( active, targetId )
{
	mounted = isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret;

	if ( !active || !mounted || !getdvarint( "bots_play_fire" ) )
	{
		if ( self.bot.turret_fire_down )
		{
			self BotBuiltinBotAction( "-fire" );
			held = gettime() - self.bot.turret_fire_started;
			self BotAiWrite( "combat", "turret_fire", "stop", "target=" + self.bot.turret_fire_target + ",held_ms=" + held );
		}

		self.bot.turret_fire_down = false;
		self.bot.turret_fire_target = -1;
		self.bot.turret_fire_started = 0;
		self.bot.turret_fire_refresh_time = 0;
		return;
	}

	self.bot.turret_fire_target = targetId;

	if ( self.bot.turret_fire_down )
	{
		if ( gettime() >= self.bot.turret_fire_refresh_time )
		{
			self.bot.turret_fire_refresh_time = gettime() + 250;
			self BotBuiltinBotAction( "+fire" );
		}

		return;
	}

	self.bot.fire_request_until = 0;
	self botReleaseAutomaticFire( "stationary_turret" );
	self.bot.turret_fire_down = true;
	self.bot.turret_fire_started = gettime();
	self.bot.turret_fire_refresh_time = gettime() + 250;
	self BotBuiltinBotAction( "+fire" );
	self BotAiWrite( "combat", "turret_fire", "start", "target=" + targetId + ",mode=continuous" );
}

/*
	Collision traces cannot describe whether a human can actually distinguish a
	low, still silhouette among grass or decorative bushes. This stable, short
	time-bucket recognition check adds that missing visual uncertainty without
	granting foliage knowledge to either side or flickering every 50 ms frame.
*/
botVisualRecognitionPassed( player, obj, hasObject, dist, forcedAwareness, thermalView )
{
	if ( dist < 600 * 600 )
	{
		return true;
	}

	stance = player getstance();
	velocity = player getvelocity();
	flatVelocity = ( velocity[ 0 ], velocity[ 1 ], 0 );
	speedSq = lengthsquared( flatVelocity );
	chance = 100;
	chance -= 4;

	if ( speedSq < 45 * 45 )
	{
		chance -= 4;
	}

	if ( stance == "prone" )
	{
		chance -= 18;
	}
	else if ( stance == "crouch" )
	{
		chance -= 8;
	}

	if ( dist > 1000 * 1000 )
	{
		chance -= 5;

		if ( stance == "prone" )
		{
			chance -= 14;
		}
		else if ( stance == "crouch" )
		{
			chance -= 10;
		}

		chance -= 3;
	}

	if ( speedSq > 130 * 130 )
	{
		chance += 12;
	}

	if ( isdefined( player.bots_firing ) && player.bots_firing )
	{
		chance += 25;
	}

	if ( forcedAwareness )
	{
		chance += 20;
	}

	if ( hasObject && obj.trace_time )
	{
		chance += 15;
	}

	if ( thermalView )
	{
		chance += 20;
	}

	chance += ( self.pers[ "bots" ][ "skill" ][ "base" ] - 4 ) * 2;

	if ( chance >= 98 )
	{
		return true;
	}

	if ( chance < 42 )
	{
		chance = 42;
	}

	bucket = int( gettime() / 350 );
	roll = int( abs( self getentitynumber() * 37 + player getentitynumber() * 61 + bucket * 17 + self.bot.route_seed ) ) % 100;

	if ( roll < chance )
	{
		return true;
	}

	if ( self BotAiRateAllowed( "visual_concealment", 900 ) )
	{
		self BotAiWrite( "combat", "visual_recognition", "concealed", "target=" + player getentitynumber() +
			",stance=" + stance + ",dist_sq=" + dist + ",chance=" + chance );
	}

	return false;
}

botCanTargetPlayer( player, obj, hasObject, myEye, myAngles, myFov, dist, usingRemote, vehEnt, ignoreSmoke )
{
	forcedAwareness = false;

	if ( isdefined( self.bot.target_this_frame ) && self.bot.target_this_frame == player )
	{
		self.bot.target_this_frame = undefined;
		forcedAwareness = isdefined( self.bot.attacker_hint_until ) && gettime() <= self.bot.attacker_hint_until;
	}

	usingStationaryTurret = isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret;

	if ( usingStationaryTurret )
	{
		arcDot = self botGetStationaryTurretArcDot( player.origin );

		// Exclude targets outside the weapon's traverse. Rear warnings
		// come from delayed sensory cues in the mounted behavior.
		if ( arcDot < 0.707 )
		{
			return undefined;
		}
	}

	// Early rejection saves multi-bone traces. A sound or a recently seen
	// target only gives a small peripheral allowance, never rear vision.
	if ( forcedAwareness || ( hasObject && obj.trace_time ) )
		myFov -= 0.10;

	if ( !usingRemote && dist > 180 * 180 && getConeDot( player.origin + ( 0, 0, 40 ), myEye, myAngles ) < myFov - 0.27 )
		return undefined;

	visibleBone = self botGetVisiblePlayerBone( player, myEye, usingRemote, vehEnt );

	if ( !isdefined( visibleBone ) )
	{
		return undefined;
	}

	if ( usingRemote )
	{
		return visibleBone;
	}

	visiblePos = player gettagorigin( visibleBone );
	staticSmokeClear = BotStaticSmokeTrace( myEye, visiblePos );
	smokeClear = staticSmokeClear && BotDynamicSmokeTrace( myEye, visiblePos, level.smokeradius );

	// Dynamic grenade smoke keeps the legacy very-close awareness allowance.
	// Showdown's opaque permanent FX does not: only a thermal optic may identify
	// a player through the full volume.
	if ( !( ignoreSmoke || smokeClear || ( staticSmokeClear && dist < level.bots_maxknifedistance * 4 ) ) )
	{
		if ( !staticSmokeClear && self BotAiRateAllowed( "static_smoke_block", 2500 ) )
		{
			self BotAiWrite( "combat", "static_smoke", "blocked", "target=" + player getentitynumber() + ",dist_sq=" + dist );
		}

		return undefined;
	}

	if ( getConeDot( visiblePos, myEye, myAngles ) < myFov )
	{
		return undefined;
	}

	if ( !self botVisualRecognitionPassed( player, obj, hasObject, dist, forcedAwareness, ignoreSmoke ) )
	{
		return undefined;
	}

	return visibleBone;
}

botUpdatePlayerTarget( player, myEye, myAngles, myFov, theTime, rememberTime, usingRemote, vehEnt, ignoreSmoke )
{
	if ( player == self )
	{
		return undefined;
	}

	key = player getentitynumber() + "";
	obj = self.bot.targets[ key ];
	hasObject = isdefined( obj );
	dist = distancesquared( self.origin, player.origin );

	if ( usingRemote )
	{
		dist = 0;
	}

	if ( ( level.teambased && self.team == player.team ) || player.sessionstate != "playing" || !isreallyalive( player ) )
	{
		if ( hasObject )
		{
			self.bot.targets[ key ] = undefined;
		}

		return undefined;
	}

	visibleBone = self botCanTargetPlayer( player, obj, hasObject, myEye, myAngles, myFov, dist, usingRemote, vehEnt, ignoreSmoke );

	if ( isdefined( visibleBone ) )
	{
		if ( !hasObject )
		{
			obj = self createTargetObj( player, theTime );
			self.bot.targets[ key ] = obj;
		}

		self targetObjUpdateTraced( obj, dist, player, theTime, false, usingRemote, visibleBone );
		return obj;
	}

	if ( !hasObject )
	{
		return undefined;
	}

	self targetObjUpdateNoTrace( obj );

	if ( obj.no_trace_time > rememberTime )
	{
		self.bot.targets[ key ] = undefined;
		return undefined;
	}

	return obj;
}

botTargetPriorityDistance( candidate, hasTarget )
{
	dist = candidate.dist;

	if ( !candidate.no_trace_time && isdefined( candidate.entity ) && isplayer( candidate.entity ) )
	{
		player = candidate.entity;

		if ( player isPlanting() || player isDefusing() )
		{
			dist *= 0.05;
		}
		else if ( player isBombCarrier() || player isFlagCarrier() )
		{
			dist *= 0.35;
		}
		else if ( isdefined( player.isvip ) && player.isvip )
		{
			dist *= 0.2;
		}

		if ( isdefined( player.bots_firing ) && player.bots_firing )
		{
			dist *= 0.75;
		}

		if ( self BotCombatClassIs( "counter_sniper" ) && weaponclass( player getcurrentweapon() ) == "sniper" )
		{
			dist *= 0.38;
		}
	}

	if ( hasTarget && candidate.entity == self.bot.target.entity )
	{
		stickiness = 0.92 - self BotGetPersonalityValue( "patience" ) * 0.003;
		dist *= stickiness;
	}

	return dist;
}

botChooseBestTarget( bestTargets, hasTarget )
{
	closest = 2147483647;
	result = undefined;
	keys = getarraykeys( bestTargets );

	for ( i = keys.size - 1; i >= 0; i-- )
	{
		candidate = bestTargets[ keys[ i ] ];
		dist = self botTargetPriorityDistance( candidate, hasTarget );

		if ( dist <= closest )
		{
			closest = dist;
			result = candidate;
		}
	}

	return self botStabilizeTarget( result, hasTarget );
}

// Hold a challenging target briefly before switching. A nearby rush or a
// visible objective action is allowed to interrupt an existing duel.
botStabilizeTarget( candidate, hasTarget )
{
	if ( !hasTarget || !isdefined( candidate ) || candidate == self.bot.target ||
		!isdefined( self.bot.target.entity ) || !isplayer( candidate.entity ) || !isplayer( self.bot.target.entity ) )
	{
		self.bot.switch_candidate = undefined;
		return candidate;
	}

	current = self.bot.target;
	now = gettime();
	key = current.entity getentitynumber() + "";
	if ( !isdefined( self.bot.targets[ key ] ) || current.no_trace_time > 100 || candidate.no_trace_time ||
		!isreallyalive( current.entity ) || candidate.entity isPlanting() || candidate.entity isDefusing() ||
		( candidate.dist < 170 * 170 && candidate.dist * 2 < current.dist ) )
	{
		self.bot.switch_candidate = undefined;
		return candidate;
	}

	if ( !isdefined( self.bot.switch_candidate ) || self.bot.switch_candidate != candidate )
	{
		self.bot.switch_candidate = candidate;
		self.bot.switch_since = now;
	}

	delay = 80 + current.rand * 0.65;
	if ( current.no_trace_time || candidate.dist * 3 < current.dist )
		delay = 50;
	else if ( isdefined( self.bot.focus_since ) && now - self.bot.focus_since < 240 )
		delay += 70;

	if ( now - self.bot.switch_since < delay )
		return current;

	return candidate;
}

/*
	Blind fire is allowed only while no other enemy player is actually visible.
	Targets still inside their reaction delay are included: the bot may take a
	moment to acquire them, but it should already stop spraying the old lane.
*/
botHasOtherVisibleEnemy( ignoredEntity )
{
	keys = getarraykeys( self.bot.targets );

	for ( i = keys.size - 1; i >= 0; i-- )
	{
		obj = self.bot.targets[ keys[ i ] ];

		if ( !isdefined( obj ) || !isdefined( obj.entity ) || ( isdefined( ignoredEntity ) && obj.entity == ignoredEntity ) || !isplayer( obj.entity ) || !obj.trace_time )
		{
			continue;
		}

		if ( obj.entity.sessionstate == "playing" && isreallyalive( obj.entity ) )
		{
			return true;
		}
	}

	return false;
}

botCommitTarget( target, hadTarget )
{
	oldId = -1;
	newId = -1;

	if ( hadTarget && isdefined( self.bot.target.entity ) )
	{
		oldId = self.bot.target.entity getentitynumber();
	}

	if ( isdefined( target ) && isdefined( target.entity ) )
	{
		newId = target.entity getentitynumber();
	}

	if ( oldId != newId )
	{
		if ( oldId != -1 )
		{
			self botStopAutomaticFireForTarget( oldId, "target_changed" );
		}

		self.bot.target = target;
		self.bot.focus_since = gettime();
		self.bot.bw_focus_ready = 0;
		if ( newId != -1 && isdefined( self.pers["bots"]["skill"]["band"] ) && isplayer( target.entity ) )
		{
			// A previously visible target cannot inherit a completed reaction
			// from a different target. Never charge the full delay twice.
			turn = 75;
			if ( oldId != -1 || target.trace_time > self.pers["bots"]["skill"]["init_react_time"] + 100 )
				turn = randomintrange( 190, 256 ) - 10 * self.pers["bots"]["skill"]["band"];
			self.bot.bw_focus_ready = self.bot.focus_since + turn;
		}
		if ( newId != -1 )
			target.flick_corrected = undefined;
		self.bot.switch_candidate = undefined;
		if ( newId != -1 )
			self BotReleaseAction( "search", "focus_acquired" );

		if ( oldId != -1 && newId != -1 && isdefined( self.bot.aim_angle_velocity ) )
			self.bot.aim_angle_velocity *= 0.32;
		else
			self.bot.aim_angle_velocity = ( 0, 0, 0 );
		self BotAiWrite( "combat", "target", "changed", "old=" + oldId + ",new=" + newId );
		self notify( "new_enemy" );
	}
}

target_loop()
{
	myEye = self geteye();
	theTime = gettime();
	myAngles = self getplayerangles();
	myFov = self.pers[ "bots" ][ "skill" ][ "fov" ];
	rememberTime = self.pers[ "bots" ][ "skill" ][ "remember_time" ];
	initReactTime = self.pers[ "bots" ][ "skill" ][ "init_react_time" ];
	hasTarget = isdefined( self.bot.target );
	usingRemote = self isusingremote();
	vehEnt = undefined;
	adsAmount = self playerads();
	ignoreSmoke = adsAmount > 0.8 && issubstr( self getcurrentweapon(), "_thermal_" );

	if ( usingRemote )
	{
		if ( isdefined( level.ac130player ) && level.ac130player == self )
		{
			vehEnt = level.ac130.planemodel;
		}

		if ( isdefined( level.chopper ) && isdefined( level.chopper.gunner ) && level.chopper.gunner == self )
		{
			vehEnt = level.chopper;
		}
	}

	if ( adsAmount > 0 )
	{
		// This is a minimum cosine, so a higher threshold narrows vision.
		zoom = self.pers[ "bots" ][ "skill" ][ "ads_fov_multi" ];
		if ( weaponclass( self getcurrentweapon() ) == "sniper" )
			zoom = 0.76;

		myFov += ( 1 - myFov ) * zoom * adsAmount;
	}

	if ( hasTarget && !isdefined( self.bot.target.entity ) )
	{
		self.bot.target = undefined;
		hasTarget = false;
	}

	bestTargets = [];
	bestTime = 2147483647;
	playerCount = level.players.size;

	for ( i = -1; i < playerCount; i++ )
	{
		if ( i == -1 )
		{
			obj = self botUpdateScriptTarget( myEye, theTime, rememberTime, usingRemote, ignoreSmoke );
		}
		else
		{
			obj = self botUpdatePlayerTarget( level.players[ i ], myEye, myAngles, myFov, theTime, rememberTime, usingRemote, vehEnt, ignoreSmoke );
		}

		if ( !isdefined( obj ) || theTime - obj.time < self getEffectiveTargetReactionTime( obj, initReactTime, true ) )
		{
			continue;
		}

		timeDiff = theTime - obj.trace_time_time;
		key = obj.entity getentitynumber() + "";

		if ( timeDiff < bestTime )
		{
			bestTargets = [];
			bestTime = timeDiff;
		}

		if ( timeDiff == bestTime )
		{
			bestTargets[ key ] = obj;
		}
	}

	self botCommitTarget( self botChooseBestTarget( bestTargets, hasTarget ), hasTarget );
	if ( isdefined( self.bot.target ) && self.bot.target.trace_time && isplayer( self.bot.target.entity ) )
	{
		self.bot.last_visual_at = theTime;
		self.bot.last_visual_pos = self.bot.target.last_seen_pos;
	}
}

/*
	The main target thread, will update the bot's main target. Will auto target enemy players and handle script targets.
*/
target()
{
	self endon( "disconnect" );
	self endon( "spawned_player" );

	for ( ;; )
	{
		wait 0.05;

		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( self maps\mp\_flashgrenades::isflashbanged() )
		{
			if ( !isdefined( self.bot.blinded ) )
			{
				self.bot.blinded = true;
				self botCommitTarget( undefined, isdefined( self.bot.target ) );
				self.bot.targets = [];
				self.bot.target_this_frame = undefined;
				self.bot.cue_until = 0;
				self.bot.case_notice = undefined;
				self.bot.cue_pos = undefined;
				if ( isdefined( self.bot.area_burst ) )
					self stopAreaFire( "flash" );
				self.bot.last_visual_at = undefined;
				self.bot.last_visual_pos = undefined;
				self clear_bot_after_target();
				self botReleaseAutomaticFire( "flash" );
			}
			continue;
		}

		self.bot.blinded = undefined;
		self.bot.flash_coast_until = undefined;
		self target_loop();
	}
}

/*
	When the bot gets a new enemy.
*/
onNewEnemy()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		self waittill( "new_enemy" );

		if ( !isdefined( self.bot.target ) )
		{
			continue;
		}

		if ( !isdefined( self.bot.target.entity ) || !isplayer( self.bot.target.entity ) )
		{
			continue;
		}

		if ( self.bot.target.didlook )
		{
			continue;
		}

		self thread watchToLook();
	}
}

/*
	Bots will jump or dropshot their enemy player.
*/
watchToLook()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "new_enemy" );
	
	for ( ;; )
	{
		while ( isdefined( self.bot.target ) && self.bot.target.didlook )
		{
			wait 0.05;
		}

		while ( isdefined( self.bot.target ) && self.bot.target.no_trace_time )
		{
			wait 0.05;
		}
		
		if ( !isdefined( self.bot.target ) )
		{
			break;
		}

		self.bot.target.didlook = true;

		if ( self.bot.isfrozen )
		{
			continue;
		}

		if ( self.bot.mantle_active_until > gettime() )
		{
			continue;
		}

		if ( self.bot.prone_route )
		{
			continue;
		}
		
		if ( self.bot.target.dist > level.bots_maxshotgundistance * 2 )
		{
			continue;
		}
		
		if ( self.bot.target.dist <= level.bots_maxknifedistance )
		{
			continue;
		}
		
		if ( !self canFire( self getcurrentweapon() ) )
		{
			continue;
		}
		
		if ( !self isInRange( self.bot.target.dist, self getcurrentweapon() ) )
		{
			continue;
		}
		
		if ( self.bot.is_cur_sniper )
		{
			continue;
		}
		
		if ( randomint( 100 ) > self.pers[ "bots" ][ "behavior" ][ "jump" ] )
		{
			continue;
		}
		
		if ( !getdvarint( "bots_play_jumpdrop" ) )
		{
			continue;
		}
		
		if ( isdefined( self.bot.jump_time ) && gettime() - self.bot.jump_time <= 5000 )
		{
			continue;
		}
		
		if ( self.bot.target.rand <= self.pers[ "bots" ][ "behavior" ][ "strafe" ] )
		{
			if ( self getstance() != "stand" )
			{
				continue;
			}
			
			self.bot.jump_time = gettime();
			self thread jump();
		}
		else
		{
			if ( getConeDot( self.bot.target.last_seen_pos, self.origin, self getplayerangles() ) < 0.8 || self.bot.target.dist <= level.bots_noadsdistance )
			{
				continue;
			}
			
			self.bot.jump_time = gettime();
			self prone();
			self notify( "kill_goal" );
			wait 2.5;
			self crouch();
		}
	}
}

/*
	Assigns the fallback target used briefly after losing sight. Confirmed deaths
	are handled separately and cancel this state immediately.
*/
start_bot_after_target( who )
{
	self endon( "disconnect" );
	self endon( "spawned_player" );
	
	self.bot.after_target = who;
	self.bot.after_target_pos = who.origin;
	
	self notify( "kill_after_target" );
	self endon( "kill_after_target" );
	
	wait self.pers[ "bots" ][ "skill" ][ "shoot_after_time" ];
	
	self.bot.after_target = undefined;
}

/*
	Clears the bot's after target
*/
clear_bot_after_target()
{
	self.bot.after_target = undefined;
	self.bot.after_target_pos = undefined;
	self notify( "kill_after_target" );
}

/*
	Cancels only the engagement which owns the current trigger. This prevents a
	lost target or target switch from stopping fire already requested for a newly
	acquired enemy.
*/
botStopAutomaticFireForTarget( targetId, reason )
{
	if ( targetId < 0 || ( self.bot.fire_target_active != targetId && self.bot.fire_request_target != targetId ) )
	{
		return;
	}

	self.bot.fire_request_until = 0;
	self.bot.fire_min_commit_until = 0;
	self.bot.fire_hold_until = 0;
	self.bot.fire_pause_until = 0;
	self botReleaseAutomaticFire( reason );
	self.bot.fire_mode_active = "none";
}

botGetWeaponFamily( curweap )
{
	if ( curweap == "none" || curweap == "" )
	{
		return "none";
	}

	if ( maps\mp\bots\_bw_secondary::shield( curweap ) || curweap == "onemanarmy_mp" || curweap == "throwingknife_mp" )
	{
		return "specialist";
	}

	weapClass = weaponclass( curweap );

	// Profile rifles can share a mastery record with a burst rifle, a
	// semi-automatic rifle, a sniper rifle or a light machine gun.
	if ( issubstr( curweap, "_bw" ) && weapClass == "rifle" )
	{
		if ( weaponburstcount( curweap ) > 0 )
			return "burst_rifle";
		if ( !WeaponIsFullAuto( curweap ) )
			return "semi_auto";
		return "assault_rifle";
	}

	if ( weapClass == "sniper" )
	{
		return "sniper";
	}

	if ( weapClass == "spread" )
	{
		return "shotgun";
	}

	if ( weapClass == "grenade" || getweaponclass( curweap ) == "weapon_projectile" )
	{
		return "projectile";
	}

	if ( self.bot.is_cur_akimbo )
	{
		return "akimbo";
	}

	if ( weapClass == "pistol" )
	{
		return "pistol";
	}

	if ( weapClass == "mg" || issubstr( curweap, "rpd" ) || issubstr( curweap, "sa80" ) || issubstr( curweap, "mg4" ) || issubstr( curweap, "m240" ) || issubstr( curweap, "aug" ) )
	{
		return "lmg";
	}

	if ( weapClass == "smg" || issubstr( curweap, "mp5k" ) || issubstr( curweap, "uzi" ) || issubstr( curweap, "p90" ) || issubstr( curweap, "kriss" ) || issubstr( curweap, "ump45" ) || issubstr( curweap, "pp2000" ) || issubstr( curweap, "tmp" ) || issubstr( curweap, "glock" ) )
	{
		return "smg";
	}

	if ( issubstr( curweap, "m16" ) || issubstr( curweap, "famas" ) )
	{
		return "burst_rifle";
	}

	if ( issubstr( curweap, "fal" ) || !self.bot.is_cur_full_auto )
	{
		return "semi_auto";
	}

	return "assault_rifle";
}

/*
	Chooses a deterministic personality for the current weapon family. The match
	archetype biases the choice, but weapon suitability always wins.
*/
botSelectWeaponPersonality( curweap )
{
	if ( !getdvarint( "bots_play_personalities" ) )
	{
		return "balanced_fire";
	}

	family = self botGetWeaponFamily( curweap );
	archetype = self BotGetArchetype();
	combatClass = self BotGetCombatClass();
	roll = self.pers[ "bots" ][ "personality" ].weapon_roll;
	silenced = issubstr( curweap, "_silencer_" );

	if ( family == "shotgun" )
	{
		return "shotgun_peeker";
	}

	if ( family == "sniper" )
	{
		if ( combatClass == "quickscoper" )
		{
			return "drag_scoper";
		}

		if ( combatClass == "overwatch_sniper" )
		{
			return "hardscoper";
		}

		if ( combatClass == "counter_sniper" )
		{
			if ( roll % 2 )
			{
				return "drag_scoper";
			}

			return "hardscoper";
		}

		if ( archetype == "hunter" || archetype == "entry_frg" || archetype == "chaos" || roll < 34 )
		{
			return "drag_scoper";
		}

		return "hardscoper";
	}

	if ( family == "akimbo" && combatClass == "akimbo_rusher" )
	{
		return "run_and_gun";
	}

	if ( family == "pistol" || family == "akimbo" )
	{
		return "panic_secondary";
	}

	if ( family == "projectile" || family == "specialist" || family == "none" )
	{
		return "specialist_weapon";
	}

	if ( ( combatClass == "knife_runner" || combatClass == "akimbo_rusher" || combatClass == "shotgun_breacher" ) && family == "smg" )
	{
		return "run_and_gun";
	}

	if ( silenced && ( archetype == "stealth" || archetype == "lurker" || roll < 25 ) )
	{
		return "stealth_shooter";
	}

	if ( silenced && combatClass == "stealth_infiltrator" )
	{
		return "stealth_shooter";
	}

	if ( family == "burst_rifle" || family == "semi_auto" )
	{
		return "precision_tapper";
	}

	if ( family == "lmg" )
	{
		if ( combatClass == "lmg_suppressor" )
		{
			return "anchor_gunner";
		}

		if ( combatClass == "scavenger_gunner" )
		{
			return "mag_dumper";
		}

		if ( archetype == "objective_anchor" || archetype == "mobile_defender" || archetype == "camper" || archetype == "supporter" )
		{
			return "anchor_gunner";
		}

		if ( archetype == "entry_frg" || archetype == "chaos" || roll < 38 )
		{
			return "mag_dumper";
		}

		if ( archetype == "survivor" || archetype == "clutch_player" )
		{
			return "ammo_conserver";
		}

		return "recoil_reset";
	}

	if ( combatClass == "anti_camper_breacher" )
	{
		return "wallbang_specialist";
	}

	if ( combatClass == "spawn_controller" )
	{
		return "recoil_reset";
	}

	if ( combatClass == "scavenger_gunner" && self.bot.is_cur_full_auto )
	{
		return "mag_dumper";
	}

	if ( archetype == "anti_camper" )
	{
		return "wallbang_specialist";
	}

	if ( archetype == "hunter" || archetype == "avenger" )
	{
		return "hitmarker_chaser";
	}

	if ( archetype == "survivor" || archetype == "clutch_player" )
	{
		return "ammo_conserver";
	}

	if ( family == "smg" && self BotGetPersonalityValue( "mobility" ) >= 68 )
	{
		return "run_and_gun";
	}

	if ( archetype == "entry_frg" || archetype == "chaos" )
	{
		return "mag_dumper";
	}

	if ( roll < 14 )
	{
		return "prefire_player";
	}

	if ( roll < 28 )
	{
		return "hitmarker_chaser";
	}

	if ( roll < 42 )
	{
		return "ammo_conserver";
	}

	if ( roll < 60 )
	{
		return "recoil_reset";
	}

	if ( roll < 74 )
	{
		return "wallbang_specialist";
	}

	if ( roll < 86 )
	{
		return "prefire_player";
	}

	return "balanced_fire";
}

/*
	Selects one recognizable firing personality for the bot's whole match. Skill
	only changes the small hip-spray share; aimed styles remain skill-independent.
*/
botSelectFireProfile()
{
	if ( isdefined( self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] ) )
	{
		return self.pers[ "bots" ][ "behavior" ][ "fire_profile" ];
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	sprayChance = 9;

	if ( skill < 4 )
	{
		sprayChance += ( 4 - skill ) * 3;
	}

	roll = self.pers[ "bots" ][ "behavior" ][ "fire_profile_roll" ];

	if ( roll < sprayChance )
	{
		profile = "hip_spray";
	}
	else if ( roll < sprayChance + 52 )
	{
		profile = "sustained_aim";
	}
	else if ( roll < sprayChance + 74 )
	{
		profile = "controlled_burst";
	}
	else
	{
		profile = "adaptive";
	}

	self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] = profile;
	self BotAiWrite( "combat", "fire_profile", "selected", "profile=" + profile + ",roll=" + roll + ",spray_chance=" + sprayChance );
	return profile;
}

/*
	Returns the concrete style for this engagement. Adaptive shooters use longer
	tracking fire against moving/firing targets and controlled bursts at range.
*/
botGetCombatFireMode( obj, curweap, dist )
{
	if ( curweap == "none" )
	{
		return "tap_aim";
	}

	weaponPersonality = self.bot.weapon_personality;

	if ( !isdefined( weaponPersonality ) )
	{
		weaponPersonality = self botSelectWeaponPersonality( curweap );
	}

	if ( !self.bot.is_cur_full_auto )
	{
		switch ( weaponPersonality )
		{
			case "shotgun_peeker":
				return "shotgun_peek";

			case "hardscoper":
				return "hard_scope";

			case "drag_scoper":
				return "drag_scope";

			case "precision_tapper":
				return "precision_tap";

			case "panic_secondary":
				return "panic_secondary";
		}

		return "tap_aim";
	}

	if ( isdefined( obj ) && isdefined( obj.fire_style_roll ) )
	{
		skill = self.pers[ "bots" ][ "skill" ][ "base" ];
		panicChance = 5 + ( 7 - skill );

		if ( dist < 300 * 300 && obj.fire_style_roll < panicChance )
		{
			return "panic_spray";
		}
	}

	clipSize = weaponclipsize( curweap );
	clipAmmo = self getweaponammoclip( curweap );
	ammoRatio = 1;

	if ( clipSize > 0 )
	{
		ammoRatio = clipAmmo / clipSize;
	}

	switch ( weaponPersonality )
	{
		case "mag_dumper":
			return "mag_dump";

		case "recoil_reset":
			return "recoil_burst";

		case "run_and_gun":
			if ( dist < 600 * 600 )
			{
				return "run_and_gun";
			}

			return "tracking_fire";

		case "anchor_gunner":
			return "anchor_fire";

		case "precision_tapper":
			return "precision_tap";

		case "prefire_player":
			return "prefire";

		case "hitmarker_chaser":
			if ( isdefined( obj ) && isdefined( obj.hit_confirmed_until ) && obj.hit_confirmed_until > gettime() )
			{
				return "hit_chase";
			}

			return "controlled_burst";

		case "ammo_conserver":
			if ( ammoRatio < 0.55 )
			{
				return "precision_tap";
			}

			return "controlled_burst";

		case "wallbang_specialist":
			return "wallbang_ready";

		case "stealth_shooter":
			return "stealth_burst";

		case "panic_secondary":
			return "panic_secondary";
	}

	profile = self botSelectFireProfile();

	if ( profile == "hip_spray" )
	{
		if ( dist < 750 * 750 )
		{
			return "hip_spray";
		}

		return "controlled_burst";
	}

	if ( profile != "adaptive" )
	{
		return profile;
	}

	if ( !isdefined( obj ) )
	{
		return "tracking_fire";
	}

	targetMoving = lengthsquared( obj.last_seen_velocity ) > 150 * 150;
	targetFiring = obj.last_seen_firing;

	if ( targetFiring || targetMoving )
	{
		return "tracking_fire";
	}

	if ( dist > 1000 * 1000 )
	{
		return "controlled_burst";
	}

	if ( dist < 500 * 500 )
	{
		return "sustained_aim";
	}

	return "tracking_fire";
}

botFireModeUsesHipfire( fireMode )
{
	return fireMode == "hip_spray" || fireMode == "panic_spray" || fireMode == "run_and_gun" || fireMode == "panic_secondary";
}

/*
	Hip-fire still tracks the opponent, but with loose corrections that visibly
	wander around the target instead of behaving like perfect ADS without a scope.
*/
botApplyFireModeAim( obj, aimpos, eyePos, fireMode )
{
	if ( !botFireModeUsesHipfire( fireMode ) )
	{
		return aimpos;
	}

	now = gettime();

	if ( obj.fire_spray_next_time <= now )
	{
		skill = self.pers[ "bots" ][ "skill" ][ "base" ];
		spread = 1.5 + ( 7 - skill ) * 0.16;

		if ( fireMode == "run_and_gun" )
		{
			spread *= 0.65;
		}

		if ( fireMode == "panic_spray" || fireMode == "panic_secondary" )
		{
			spread += 0.8;
		}

		if ( self.pers["bots"]["skill"]["band"] == 8 ) spread *= 0.18;
		obj.fire_spray_offset = ( randomfloatrange( 0 - spread * 0.45, spread * 0.45 ),
				randomfloatrange( 0 - spread, spread ), 0 );
		obj.fire_spray_next_time = now + randomintrange( 90, 190 );
	}

	range = distance( eyePos, aimpos );
	aimAngles = vectortoangles( aimpos - eyePos );
	aimAngles = ( aimAngles[ 0 ] + obj.fire_spray_offset[ 0 ], aimAngles[ 1 ] + obj.fire_spray_offset[ 1 ], 0 );
	return eyePos + anglestoforward( aimAngles ) * range;
}

/*
	Returns whether the current weapon is suitable for a short blind-fire burst.
*/
canSuppressWithWeapon( curweap )
{
	if ( curweap == "none" || maps\mp\bots\_bw_secondary::shield( curweap ) || curweap == "onemanarmy_mp" || curweap == "throwingknife_mp" )
	{
		return false;
	}

	weapClass = weaponclass( curweap );

	if ( weapClass == "grenade" || weapClass == "spread" || weapClass == "sniper" || getweaponclass( curweap ) == "weapon_projectile" )
	{
		return false;
	}

	return !self.bot.is_cur_akimbo;
}

/*
	Chooses one likely exit around the last-known position. Candidate spacing and
	distance are measured in world units, so search breadth is independent of how
	densely a map author placed waypoints.
*/
botGetSearchPosition( obj )
{
	if ( !isdefined( obj ) || !isdefined( obj.last_seen_pos ) )
	{
		return self.origin;
	}

	if ( !getdvarint( "bots_play_search" ) )
	{
		return obj.last_seen_pos;
	}

	phase = int( obj.no_trace_time / 1400 );

	if ( phase > 2 )
	{
		phase = 2;
	}

	if ( isdefined( obj.search_pos ) && obj.search_phase == phase )
	{
		return obj.search_pos;
	}

	basePos = obj.last_seen_pos;
	velocity = obj.last_seen_velocity;

	if ( lengthsquared( velocity ) > 320 * 320 )
	{
		velocity = vectornormalize( velocity ) * 320;
	}

	if ( lengthsquared( velocity ) > 35 * 35 )
	{
		direction = vectornormalize( velocity );
		basePos += velocity * 0.35;
	}
	else
	{
		direction = vectornormalize( obj.last_seen_pos - self.origin );
	}

	directionAngles = vectortoangles( direction );
	directionYaw = directionAngles[ 1 ];
	side = 1;

	if ( ( obj.search_seed + self.bot.route_seed ) % 2 )
	{
		side = -1;
	}

	if ( phase == 1 )
	{
		directionYaw += 70 * side;
	}
	else if ( phase == 2 )
	{
		directionYaw -= 70 * side;
	}

	factor = self BotGetDecisionFactor();
	minDist = 96;
	maxDist = 384 + factor * 224;
	desiredDist = 176 + phase * 112;
	bestPos = undefined;
	bestScore = 2147483647;

	for ( i = 0; i < level.waypoints.size; i++ )
	{
		wp = level.waypoints[ i ];
		dist = distance( basePos, wp.origin );

		if ( dist < minDist || dist > maxDist || wp.type == "climb" || !isdefined( wp.children ) || !wp.children.size )
		{
			continue;
		}

		candidateAngles = vectortoangles( wp.origin - basePos );
		yawError = abs( angleclamp180( candidateAngles[ 1 ] - directionYaw ) );
		score = yawError * 5 + abs( dist - desiredDist );

		if ( bullettracepassed( basePos + ( 0, 0, 42 ), wp.origin + ( 0, 0, 42 ), false, undefined ) )
		{
			score -= 60;
		}

		cellX = int( wp.origin[ 0 ] / 192 );
		cellY = int( wp.origin[ 1 ] / 192 );
		score += int( abs( cellX * 19 + cellY * 29 + obj.search_seed ) ) % 19;

		if ( score < bestScore )
		{
			bestScore = score;
			bestPos = wp.origin;
		}
	}

	if ( !isdefined( bestPos ) )
	{
		bestPos = basePos;
	}

	obj.search_phase = phase;
	obj.search_pos = bestPos;
	return bestPos;
}

// Check the firing lane using friendly positions only. A sound cue never
// supplies a hostile entity, a hit location or a tracking target.
friendlyInLane( eye, point )
{
	if ( !level.teambased )
		return false;
	dir = vectornormalize( point - eye );
	reach = length( point - eye ) + 96;
	foreach ( other in level.players )
	{
		if ( other == self || !isdefined( other.team ) || other.team != self.team || !isalive( other ) )
			continue;
		chest = other.origin + ( 0, 0, other getplayerviewheight() * 0.62 );
		along = vectordot( chest - eye, dir );
		if ( along > 0 && along < reach && distancesquared( eye + dir * along, chest ) < 43 * 43 )
			return true;
	}
	return false;
}

// Only estimate the depth of the apparent obstruction. Surface penetration,
// the actual hit and damage remain entirely up to the weapon and engine.
plausibleCover( eye, point, weapon )
{
	front = bullettrace( eye, point, false, self );
	if ( front[ "fraction" ] >= 1 )
		return true;
	back = bullettrace( point, eye, false, self );
	if ( back[ "fraction" ] >= 1 )
		return false;
	width = 49;
	if ( issubstr( weapon, "_fmj" ) || self botGetWeaponFamily( weapon ) == "lmg" )
		width = 85;
	if ( front[ "surfacetype" ] == "wood" || front[ "surfacetype" ] == "glass" )
		width += 24;
	return distancesquared( front[ "position" ], back[ "position" ] ) <= width * width;
}

stopAreaFire( reason )
{
	area = self.bot.area_burst;
	self.bot.area_burst = undefined;
	if ( self.bot.fire_request_target == -2 )
	{
		self.bot.fire_request_until = 0;
		self.bot.fire_min_commit_until = 0;
		self.bot.fire_hold_until = 0;
		self.bot.fire_pause_until = 0;
		if ( self.bot.fire_target_active == -2 )
			self botReleaseAutomaticFire( reason );
		self.bot.fire_request_target = -1;
		self.bot.fire_mode_active = "none";
	}
	if ( isdefined( area ) )
		self BotAiWrite( "combat", "area_fire", "stop", "reason=" + reason + ",shots=" + area.shots +
			",duration_ms=" + ( gettime() - area.start ) + ",hits=" + area.hits );
}

// Project the shooter's own barrel direction to the original estimated
// distance. No hit position or damage amount enters the correction.
areaMarker( area, now )
{
	if ( area.hard <= now || area.last_request + 200 < now )
		return;
	eye = self geteye();
	dir = anglestoforward( self getplayerangles() );
	along = vectordot( area.center - eye, dir );
	if ( along <= 0 )
		return;
	delta = eye + dir * along - area.center;
	if ( lengthsquared( delta ) > 148 * 148 )
		return;
	if ( lengthsquared( delta ) > 46 * 46 )
		delta = vectornormalize( delta ) * 46;
	area.center += delta * 0.68;
	area.hits++;
	area.confirmed = now + 730;
	extension = now + randomintrange( 650, 1140 );
	if ( extension > area.until )
		area.until = extension;
	if ( area.until > area.hard )
		area.until = area.hard;
	self BotAiWrite( "combat", "area_fire", "confirmed", "source=" + area.source + ",fire_left_ms=" +
		( area.until - now ) + ",hard_left_ms=" + ( area.hard - now ) + ",smoke=" + area.smoke + ",wall=" + area.wall );
}

considerAreaFire( weapon, eye, angles, now )
{
	if ( now < self.bot.area_next || !isdefined( self.bot.cue_pos ) || now < self.bot.cue_ready ||
		now >= self.bot.cue_until || self.bot.cue_ready == self.bot.area_decision ||
		self.bot.cue_confidence < 2 || self.bot.weapon_personality == "stealth_shooter" )
		return;
	self.bot.area_decision = self.bot.cue_ready;
	if ( self getweaponammoclip( weapon ) < 6 || !self canSuppressWithWeapon( weapon ) ||
		!self.bot.is_cur_full_auto || self.health < 27 || self botHasOtherVisibleEnemy( undefined ) )
		return;

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	source = self.bot.cue_source;
	point = self.bot.cue_pos + ( 0, 0, randomintrange( 32, 54 ) );
	dist = distancesquared( eye, point );
	if ( dist < 92 * 92 || dist > 1320 * 1320 || !self isInRange( dist, weapon ) ||
		getConeDot( point, eye, angles ) < 0.40 || abs( point[ 2 ] - eye[ 2 ] ) > 168 )
		return;

	wall = !bullettracepassed( eye, point, false, self );
	smoke = !BotStaticSmokeTrace( eye, point ) || !BotDynamicSmokeTrace( eye, point, level.smokeradius );
	if ( !wall && !smoke )
		return;
	if ( wall && !self plausibleCover( eye, point, weapon ) )
		return;
	if ( self friendlyInLane( eye, point ) )
		return;

	trait = self.bot.weapon_personality;
	family = self botGetWeaponFamily( weapon );
	chance = 5 + skill * 2;
	if ( source == "impact" || source == "report" || source == "gunfire" || source == "case_open" || source == "defuse_tap" )
		chance += 9;
	if ( source == "uav" )
		chance -= 6;
	if ( smoke )
		chance += 11;
	if ( trait == "prefire_player" || ( wall && trait == "wallbang_specialist" ) )
		chance += 23;
	if ( family == "lmg" || trait == "mag_dumper" || trait == "anchor_gunner" )
		chance += 10;
	if ( self getweaponammoclip( weapon ) < 11 )
		chance = int( chance * 0.5 );
	self.bot.area_next = now + randomintrange( 1150, 2250 );
	if ( randomint( 100 ) >= chance )
		return;

	area = spawnstruct();
	area.center = point;
	area.weapon = weapon;
	area.source = source;
	area.smoke = smoke;
	area.wall = wall;
	area.start = now;
	area.last_request = 0;
	area.shots = 0;
	area.hits = 0;
	area.confirmed = 0;
	area.side = vectornormalize( ( eye[ 1 ] - point[ 1 ], point[ 0 ] - eye[ 0 ], 0 ) );
	area.phase = randomint( 360 );
	area.sweep = randomintrange( 30, 66 ) - skill;
	area.rate = randomfloatrange( 0.32, 0.55 );
	area.until = now + randomintrange( 755, 1341 );
	if ( family == "lmg" || trait == "mag_dumper" )
		area.until += 430;
	area.hard = now + 2700;
	self.bot.area_next = area.hard + randomintrange( 600, 1650 );
	self.bot.area_burst = area;
	self BotAiWrite( "combat", "area_fire", "committed", "source=" + source + ",wall=" + wall + ",smoke=" +
		smoke + ",duration_ms=" + ( area.until - now ) + ",weapon=" + weapon + ",cue_delay_ms=" + ( now - self.bot.cue_ready ) );
}

tryAreaFire( weapon, eye, angles, ads, speed )
{
	now = gettime();
	if ( !isdefined( self.bot.area_burst ) && ( self.bot.cue_until <= now || self.bot.area_next > now ) )
		return false;
	if ( !getdvarint( "bots_play_suppressive_fire" ) || !getdvarint( "bots_play_fire" ) ||
		self.bot.isreloading || self.bot.climbing || self isonladder() || self ismantling() ||
		self isStunned() || self isArtShocked() || self isPlanting() || self isDefusing() ||
		self.bot.prio_objective || self.bot.air_escape_active || !self canFire( weapon ) )
	{
		if ( isdefined( self.bot.area_burst ) )
			self stopAreaFire( "busy" );
		return false;
	}
	if ( !isdefined( self.bot.area_burst ) )
		self considerAreaFire( weapon, eye, angles, now );
	area = self.bot.area_burst;
	if ( !isdefined( area ) )
		return false;
	if ( area.weapon != weapon || now >= area.until || self botHasOtherVisibleEnemy( undefined ) )
	{
		self stopAreaFire( "expired" );
		return false;
	}

	phase = area.phase + ( now - area.start ) * area.rate;
	spread = area.sweep;
	if ( now < area.confirmed )
		spread *= 0.24;
	point = area.center + area.side * ( spread * sin( phase ) ) + ( 0, 0, spread * 0.17 * cos( phase * 1.4 ) );
	if ( self friendlyInLane( eye, point ) )
	{
		self stopAreaFire( "friendly" );
		return false;
	}

	self.bot.wantsprint = false;
	self thread bot_lookat( point, speed, ( 0, 0, 0 ), true );
	canZoom = self canAds( distancesquared( eye, point ), weapon );
	if ( canZoom )
		self thread pressADS();
	if ( getConeDot( point, eye, angles ) > 0.982 && ( !canZoom || ads > 0.52 || now > area.start + 475 ) )
	{
		area.last_request = now;
		self botFire( weapon, "suppressive", true );
	}
	return true;
}

/*
	Occasionally fires at an extrapolated last-known position through smoke or
	penetrable cover. Accuracy starts as a spray and tightens only after a real hit.
*/
trySuppressiveFire( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote )
{
	if ( !getdvarint( "bots_play_suppressive_fire" ) || !getdvarint( "bots_play_fire" ) || usingRemote || !isplayer( obj.entity ) )
	{
		return false;
	}

	if ( !self canSuppressWithWeapon( curweap ) || !self canFire( curweap ) || self.bot.isreloading || obj.no_trace_time >= 2700 )
	{
		return false;
	}

	if ( self botHasOtherVisibleEnemy( obj.entity ) )
	{
		obj.suppress_fire_until = 0;
		obj.suppress_hard_until = 0;
		return false;
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	leadTime = 0.10 + skill * 0.02;
	lastVelocity = obj.last_seen_velocity;

	if ( lengthsquared( lastVelocity ) > 300 * 300 )
	{
		lastVelocity = vectornormalize( lastVelocity ) * 300;
	}

	predictedPos = obj.last_seen_pos + lastVelocity * leadTime;
	aimBase = obj.last_seen_aim_pos;
	usingFeedbackAim = isdefined( obj.suppress_feedback_pos ) && obj.suppress_feedback_until > gettime();

	if ( usingFeedbackAim )
	{
		aimBase = obj.suppress_feedback_pos;
	}

	if ( !isdefined( aimBase ) )
	{
		aimBase = obj.last_seen_pos + ( 0, 0, self getplayerviewheight() );
	}

	if ( !usingFeedbackAim )
	{
		aimBase += lastVelocity * leadTime;
	}
	dist = distancesquared( self.origin, predictedPos );

	if ( !self isInRange( dist, curweap ) )
	{
		return false;
	}

	staticSmokeBlocked = !BotStaticSmokeTrace( eyePos, aimBase );
	smokeBlocked = staticSmokeBlocked || !BotDynamicSmokeTrace( eyePos, aimBase, level.smokeradius );
	worldBlocked = !bullettracepassed( eyePos, aimBase, false, self );
	weaponPersonality = self.bot.weapon_personality;
	prefirePlayer = weaponPersonality == "prefire_player";
	wallbangSpecialist = weaponPersonality == "wallbang_specialist";
	stealthShooter = weaponPersonality == "stealth_shooter";

	now = gettime();
	confirmed = obj.suppress_confirmed_until > now;
	if ( !confirmed && !smokeBlocked && !worldBlocked && !prefirePlayer )
		return false;
	if ( stealthShooter && !confirmed )
		return false;
	if ( !obj.suppress_decided && ( self getweaponammoclip( curweap ) < 4 ||
		( worldBlocked && !confirmed && !self plausibleCover( eyePos, aimBase, curweap ) ) ) )
	{
		obj.suppress_decided = true;
		return false;
	}

	if ( !obj.suppress_decided )
	{
		// Only make the initial decision shortly after losing sight. This prevents
		// stale memory from turning into knowledge of a player behind a wall.
		if ( obj.no_trace_time > 700 )
		{
			return false;
		}

		obj.suppress_decided = true;
		chance = 6 + skill * 4;
		if ( obj.hit_confirmed_until > now )
			chance += 16;

		if ( self.bot.is_cur_full_auto )
		{
			chance += 8;
		}

		if ( smokeBlocked )
		{
			chance += 8;
		}

		// Showdown's permanent hallway smoke is much denser than a fading smoke
		// grenade. Preserve occasional blind spray, but never treat it as an easy
		// target track merely because its particles have no collision.
		if ( staticSmokeBlocked )
		{
			chance -= 22;
		}

		if ( worldBlocked )
		{
			chance += 6;
		}

		if ( prefirePlayer )
		{
			chance += 18;
		}

		if ( wallbangSpecialist )
		{
			chance += 25;
		}

		if ( obj.last_seen_firing && obj.no_trace_time <= 450 )
		{
			chance += 8;
		}

		if ( staticSmokeBlocked && chance > 42 )
		{
			chance = 42;
		}
		else if ( chance > 72 )
		{
			chance = 72;
		}

		if ( chance < 2 )
		{
			chance = 2;
		}

		if ( randomint( 100 ) >= chance )
		{
			obj.suppress_fire_until = 0;
			return false;
		}

		durationBonus = 0;

		if ( prefirePlayer || wallbangSpecialist )
		{
			durationBonus = 650;
		}

		if ( self.bot.weapon_personality == "mag_dumper" || self.bot.weapon_personality == "anchor_gunner" )
		{
			durationBonus += 550;
		}

		if ( obj.last_seen_firing && obj.no_trace_time <= 450 )
		{
			durationBonus += 350;
		}

		durationPenalty = 0;

		if ( staticSmokeBlocked )
		{
			durationPenalty = 300;
		}

		minDuration = 650 + skill * 70 + int( durationBonus * 0.45 ) - durationPenalty;
		maxDuration = 1350 + skill * 155 + durationBonus - durationPenalty;

		if ( minDuration < 450 )
		{
			minDuration = 450;
		}

		if ( maxDuration > 4500 )
		{
			maxDuration = 4500;
		}

		if ( maxDuration <= minDuration )
		{
			maxDuration = minDuration + 1;
		}

		chosenDuration = randomintrange( minDuration, maxDuration + 1 );
		obj.suppress_hard_until = now - obj.no_trace_time + 2700;
		if ( chosenDuration > obj.suppress_hard_until - now )
			chosenDuration = obj.suppress_hard_until - now;
		obj.suppress_fire_until = now + chosenDuration;
		obj.suppress_next_jitter = 0;
		self BotAiWrite( "combat", "suppressive_fire", "committed", "target=" + obj.entity getentitynumber() +
			",duration_ms=" + chosenDuration + ",personality=" + self.bot.weapon_personality + ",blocked=" + worldBlocked + ",smoke=" + smokeBlocked );
	}

	if ( obj.suppress_fire_until <= now )
	{
		return false;
	}

	if ( obj.suppress_next_jitter <= now )
	{
		spread = 25 - skill * 2.5;

		if ( confirmed )
		{
			spread = 7 - skill * 0.6;
		}
		else if ( wallbangSpecialist )
		{
			spread *= 0.65;
		}

		if ( staticSmokeBlocked && !confirmed )
		{
			spread *= 1.35;
		}

		if ( spread < 3 )
		{
			spread = 3;
		}

		obj.suppress_aim_offset = ( randomfloatrange( 0 - spread, spread ),
					randomfloatrange( 0 - spread, spread ),
					randomfloatrange( ( 0 - spread ) * 0.5, spread * 0.5 ) );
		obj.suppress_next_jitter = now + 140;
	}

	aimpos = aimBase + obj.suppress_aim_offset;
	if ( !confirmed )
	{
		side = vectornormalize( ( eyePos[ 1 ] - aimBase[ 1 ], aimBase[ 0 ] - eyePos[ 0 ], 0 ) );
		aimpos += side * ( ( 31 - skill * 2 ) * sin( obj.no_trace_time * 0.42 + obj.search_seed ) );
	}
	if ( self friendlyInLane( eyePos, aimpos ) )
	{
		self botStopAutomaticFireForTarget( obj.entity getentitynumber(), "friendly_lane" );
		self clear_bot_after_target();
		return true;
	}
	suppressAimSpeed = aimspeed;

	if ( confirmed && suppressAimSpeed > 0.08 )
	{
		suppressAimSpeed = 0.08;
	}

	self thread bot_lookat( aimpos, suppressAimSpeed, ( 0, 0, 0 ), true );
	conedot = getConeDot( aimpos, eyePos, angles );
	canADS = self canAds( dist, curweap );

	if ( canADS )
	{
		self thread pressADS();
	}

	readyToFire = !canADS || adsAmount >= 0.65 || skill < 5 || self inLastStand() || self getstance() == "prone";

	if ( readyToFire && conedot > 0.965 )
	{
		fireMode = "suppressive";

		if ( wallbangSpecialist )
		{
			fireMode = "wallbang";
		}
		else if ( prefirePlayer )
		{
			fireMode = "prefire";
		}

		self botFire( curweap, fireMode );
	}

	return true;
}

botProjectileAimOffset( curweap, dist )
{
	if ( self.bot.isfraggingafter || self.bot.issmokingafter )
	{
		return dist / 3000;
	}

	if ( curweap == "none" || ( weaponclass( curweap ) != "grenade" && curweap != "throwingknife_mp" ) )
	{
		return 0;
	}

	if ( getweaponclass( curweap ) == "weapon_projectile" )
	{
		return dist / 16000;
	}

	return dist / 3000;
}

botTargetAds( dist, curweap, conedot, fireMode )
{
	if ( botFireModeUsesHipfire( fireMode ) )
	{
		if ( self playerads() > 0 )
		{
			self ads( false );
		}

		return false;
	}

	canADS = self canAds( dist, curweap ) && conedot > 0.75;

	if ( !canADS )
	{
		return false;
	}

	stopAdsOverride = false;

	if ( self.bot.is_cur_sniper )
	{
		if ( self.bot.weapon_personality != "hardscoper" && self.pers[ "bots" ][ "behavior" ][ "quickscope" ] && self.bot.last_fire_time != -1 && gettime() - self.bot.last_fire_time < 1000 )
		{
			stopAdsOverride = true;
		}
		else
		{
			self notify( "kill_goal" );
		}
	}

	if ( !stopAdsOverride )
	{
		self thread pressADS();
	}

	return true;
}

botTryLostTargetGrenade( obj, lastPos )
{
	if ( self.bot.air_escape_active || self.bot.isfraggingafter || self.bot.issmokingafter || gettime() < self.bot.grenade_cooldown || !getdvarint( "bots_play_nade" ) )
	{
		return;
	}

	nade = self getBestGrenadeForPosition( lastPos, false );

	if ( !isdefined( nade ) )
	{
		return;
	}

	grenadePos = self botGetSmartGrenadeTarget( obj, nade );
	grenadeDist = distancesquared( self.origin, grenadePos );

	nadeChance = ( self.pers[ "bots" ][ "behavior" ][ "nade" ] + self BotGetPersonalityValue( "utility" ) ) / 2;

	if ( obj.rand > nadeChance || grenadeDist <= level.bots_mingrenadedistance || grenadeDist >= level.bots_maxgrenadedistance || !self botGrenadeIsSafe( grenadePos, nade ) || !self botGrenadePathClear( grenadePos, nade ) )
	{
		return;
	}

	time = self botGetGrenadeCookTime( nade, grenadePos );
	self.bot.grenade_aim_pos = grenadePos;
	self.bot.grenade_aim_nade = nade;
	self.bot.grenade_cooldown = gettime() + 8000;
	self thread throwSmartGrenade( nade, grenadePos, time );
	self notify( "kill_goal" );
}

botAimAtLostTarget( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote )
{
	if ( isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret )
	{
		self botSetStationaryTurretFire( false, -1 );
	}

	target = obj.entity;
	isplay = isplayer( target );
	lastPos = obj.last_seen_pos;
	lastAimPos = obj.last_seen_aim_pos;

	if ( !isdefined( lastAimPos ) )
	{
		lastAimPos = lastPos + ( 0, 0, self getplayerviewheight() );
	}

	dist = obj.dist;

	if ( isplay && self botHasOtherVisibleEnemy( target ) )
	{
		obj.suppress_fire_until = 0;
		obj.suppress_hard_until = 0;

		if ( isdefined( self.bot.after_target ) && self.bot.after_target == target )
		{
			self clear_bot_after_target();
		}

		self botStopAutomaticFireForTarget( target getentitynumber(), "visible_enemy_available" );
		self thread bot_lookat( lastAimPos, aimspeed );
		return;
	}

	if ( isplay && self trySuppressiveFire( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote ) )
	{
		return;
	}

	if ( self botAimAtAfterTarget( curweap, eyePos, angles, adsAmount, aimspeed, usingRemote ) )
	{
		return;
	}

	if ( isplay )
	{
		self botStopAutomaticFireForTarget( target getentitynumber(), "blind_fire_complete" );
	}

	noTraceAdsTime = self.pers[ "bots" ][ "skill" ][ "no_trace_ads_time" ];

	if ( self.bot.weapon_personality == "hardscoper" )
	{
		noTraceAdsTime *= 1.6;
	}
	else if ( self.bot.weapon_personality == "drag_scoper" )
	{
		noTraceAdsTime *= 0.65;
	}

	if ( obj.no_trace_time > noTraceAdsTime && !usingRemote )
	{
		if ( isplay )
		{
			self botTryLostTargetGrenade( obj, lastPos );
		}
	}
	else if ( self canFire( curweap ) && self isInRange( dist, curweap ) && self canAds( dist, curweap ) )
	{
		if ( !self.bot.is_cur_sniper || !self.pers[ "bots" ][ "behavior" ][ "quickscope" ] )
		{
			self thread pressADS();
		}
	}

	if ( usingRemote )
	{
		self thread bot_lookat( lastAimPos, aimspeed );
		return;
	}

	nadeAimOffset = self botProjectileAimOffset( curweap, dist );
	self thread bot_lookat( lastAimPos + ( 0, 0, nadeAimOffset ), aimspeed );
}

botAimAtVisibleTarget( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote )
{
	target = obj.entity;
	isplay = isplayer( target );
	offset = obj.offset;
	aimoffset = obj.aim_offset;
	dist = obj.dist;
	fireMode = self botGetCombatFireMode( obj, curweap, dist );
	nadeAimOffset = self botProjectileAimOffset( curweap, dist );
	reactionTime = self getEffectiveTargetReactionTime( obj, self.pers[ "bots" ][ "skill" ][ "reaction_time" ], false );
	shieldGuardAim = self BotCombatClassIs( "shield_breacher" ) && maps\mp\bots\_bw_secondary::shield( curweap );
	usingStationaryTurret = isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret;

	if ( !isdefined( offset ) )
	{
		offset = ( 0, 0, 0 );
	}

	if ( !isdefined( aimoffset ) )
	{
		aimoffset = ( 0, 0, 0 );
	}

	if ( isplay )
	{
		if ( !usingStationaryTurret && self tryThrowingKnife( obj, target, usingRemote ) )
		{
			return;
		}

		bone = obj.bone;

		if ( shieldGuardAim )
		{
			// A shield carrier protects their centre mass instead of following the
			// normal head/ankle aim personality and exposing the shield edge.
			bone = "j_spineupper";
		}

		if ( !isdefined( bone ) )
		{
			bone = "j_spineupper";
		}

		// Never promote partial visibility into a hidden head target. A configured
		// bone is valid only while that exact body region remains traceable.
		if ( isdefined( obj.visible_bone ) && !usingRemote && !target checkTraceForBone( eyePos, bone ) )
		{
			bone = obj.visible_bone;
		}

		obj.actual_aim_bone = bone;

		aimBase = target gettagorigin( bone );

		if ( !isdefined( aimBase ) )
		{
			aimBase = obj.last_seen_aim_pos;
		}

		obj.last_seen_aim_pos = aimBase;
		aimpos = aimBase + offset + aimoffset + ( 0, 0, nadeAimOffset );
		humanAimSpeed = aimspeed;

		if ( shieldGuardAim )
		{
			aimpos = ( aimpos[ 0 ], aimpos[ 1 ], target.origin[ 2 ] + self getplayerviewheight() * 0.68 );
			humanAimSpeed = self getHumanAimTime( aimpos, eyePos, angles, aimspeed ) * 0.72;

			if ( humanAimSpeed < 0.10 )
			{
				humanAimSpeed = 0.10;
			}
			else if ( humanAimSpeed > 0.28 )
			{
				humanAimSpeed = 0.28;
			}
		}
		else if ( !nadeAimOffset )
		{
			aimpos = self applyHumanAcquisitionError( obj, aimpos, eyePos );
			aimpos = self humanizeTargetAim( obj, aimpos, eyePos, adsAmount );
			aimpos = self applyIntentionalAimMiss( obj, aimpos, eyePos );
			aimpos = self botApplyFireModeAim( obj, aimpos, eyePos, fireMode );
			humanAimSpeed = self getHumanAimTime( aimpos, eyePos, angles, aimspeed );
			humanAimSpeed *= self getTargetReadabilityFactor( obj );

			if ( self.bot.weapon_personality == "drag_scoper" )
			{
				humanAimSpeed *= 0.68;

				if ( humanAimSpeed < 0.06 )
				{
					humanAimSpeed = 0.06;
				}
			}

			if ( isdefined( obj.fast_reaction ) && obj.fast_reaction && humanAimSpeed > 0.22 )
			{
				humanAimSpeed = 0.22;
			}
		}

		conedot = getConeDot( aimpos, eyePos, angles );

		if ( isdefined( self.bot.knifing_target ) && self.bot.knifing_target == target )
		{
			self thread bot_lookat( target gettagorigin( "j_spine4" ), 0.05 );
		}
		else
		{
			velocity = obj.tracked_velocity;
			if ( !usingRemote )
				velocity *= self.pers[ "bots" ][ "human_aim" ].lead_scale;

			self thread bot_lookat( aimpos, humanAimSpeed, velocity, true );
		}
	}
	else
	{
		aimpos = target.origin + offset + aimoffset + ( 0, 0, nadeAimOffset );
		conedot = getConeDot( aimpos, eyePos, angles );

		if ( !nadeAimOffset && conedot > 0.999995 && lengthsquared( aimoffset ) < 0.05 )
		{
			self thread bot_lookat( aimpos, 0.05 );
		}
		else
		{
			self thread bot_lookat( aimpos, aimspeed );
		}
	}

	if ( usingStationaryTurret )
	{
		targetId = -1;

		if ( isdefined( target ) )
		{
			targetId = target getentitynumber();
		}

		if ( !self.bot.turret_exit_requested && obj.trace_time > reactionTime && ( conedot > 0.985 || self.bot.turret_fire_down ) )
		{
			self botSetStationaryTurretFire( true, targetId );
		}
		else
		{
			self botSetStationaryTurretFire( false, targetId );
		}

		return;
	}

	knifeDist = level.bots_maxknifedistance;

	if ( self _hasperk( "specialty_extendedmelee" ) )
	{
		// Both knifeDist and obj.dist are squared. Apply the linear Commando
		// multiplier twice so its intended lunge range is not shortened.
		knifeDist *= 1.995 * 1.995;
	}

	if ( ( isplay || target.classname == "misc_turret" ) && !self.bot.isknifingafter && conedot > 0.9 && dist < knifeDist && obj.trace_time > reactionTime && !usingRemote && getdvarint( "bots_play_knife" ) )
	{
		self clear_bot_after_target();
		self thread knife( target );
		return;
	}

	if ( !self canFire( curweap ) || !self isInRange( dist, curweap ) )
	{
		return;
	}

	canADS = self botTargetAds( dist, curweap, conedot, fireMode );
	hipReady = !botFireModeUsesHipfire( fireMode ) || adsAmount <= 0.15;

	if ( maps\mp\bots\_bw_secondary::freeAim( curweap ) && entIsVehicle( target ) && ( !isdefined( self.stingerstage ) || self.stingerstage != 2 ) )
	{
		return;
	}

	if ( isplay && !usingRemote && isdefined( self.pers["bots"]["skill"]["band"] ) &&
		( gettime() < self.bot.bw_focus_ready || ( dist > 200 * 200 && conedot < 0.996 ) ) )
		return;
	if ( obj.trace_time <= reactionTime )
	{
		return;
	}

	if ( hipReady && ( !canADS || adsAmount >= 1.0 || self inLastStand() || self getstance() == "prone" ) && ( conedot > 0.99 || dist < level.bots_maxknifedistance ) && getdvarint( "bots_play_fire" ) )
	{
		self botFire( curweap, fireMode );
	}

	if ( isplay )
	{
		self thread start_bot_after_target( target );
	}
}

botAimAtAfterTarget( curweap, eyePos, angles, adsAmount, aimspeed, usingRemote )
{
	if ( !isdefined( self.bot.after_target ) )
	{
		return false;
	}

	if ( isplayer( self.bot.after_target ) && !isreallyalive( self.bot.after_target ) )
	{
		targetId = self.bot.after_target getentitynumber();
		self clear_bot_after_target();
		self botStopAutomaticFireForTarget( targetId, "dead_target_fallback" );
		return false;
	}

	lastPos = self.bot.after_target_pos;
	dist = distancesquared( self.origin, lastPos );
	nadeAimOffset = self botProjectileAimOffset( curweap, dist );
	aimpos = lastPos + ( 0, 0, self getplayerviewheight() + nadeAimOffset );

	if ( usingRemote )
	{
		aimpos = lastPos;
	}

	conedot = getConeDot( aimpos, eyePos, angles );
	self thread bot_lookat( aimpos, aimspeed );
	fireMode = self botGetCombatFireMode( undefined, curweap, dist );

	if ( !self canFire( curweap ) || !self isInRange( dist, curweap ) )
	{
		return true;
	}

	canADS = self botTargetAds( dist, curweap, conedot, fireMode );
	hipReady = !botFireModeUsesHipfire( fireMode ) || adsAmount <= 0.15;

	if ( hipReady && ( !canADS || adsAmount >= 1.0 || self inLastStand() || self getstance() == "prone" ) && ( conedot > 0.95 || dist < level.bots_maxknifedistance ) && getdvarint( "bots_play_fire" ) )
	{
		self botFire( curweap, fireMode );
	}

	return true;
}

/*
	Keeps the view on the confirmed kill until the short trigger tail and visual
	confirmation pause are complete. A newly acquired target has higher priority
	in aim_loop and interrupts this hold immediately.
*/
botAimAtConfirmedKill( eyePos, angles, aimspeed )
{
	if ( self.bot.kill_confirmed_look_until <= gettime() || !isdefined( self.bot.kill_confirmed_aim_pos ) )
	{
		self.bot.kill_confirmed_target = -1;
		self.bot.kill_confirmed_aim_pos = undefined;
		self.bot.kill_confirmed_fire_until = 0;
		self.bot.kill_confirmed_look_until = 0;
		return false;
	}

	self thread bot_lookat( self.bot.kill_confirmed_aim_pos, aimspeed, ( 0, 0, 0 ), true );
	return true;
}

/*
	Chooses a held, human-readable navigation look direction. Most of the time the
	bot watches where its body is moving. Near a genuine route corner it may hold
	the next angle, and only occasionally performs a slower side glance.
*/
botGetNavigationLook( curweap )
{
	now = gettime();
	viewHeight = self getplayerviewheight();
	moveGoal = self.bot.moveto;

	if ( isdefined( self.bot.cue_pos ) && now >= self.bot.cue_ready && now < self.bot.cue_until &&
		!self.bot.climbing && !self.bot.prio_objective && self.bot.mantle_active_until <= now )
	{
		return self.bot.cue_pos + ( 0, 0, viewHeight * 0.82 );
	}

	if ( !isdefined( moveGoal ) || distancesquared2D( self.origin, moveGoal ) < 8 * 8 )
	{
		moveGoal = self.bot.towards_goal;
	}

	if ( !isdefined( moveGoal ) )
	{
		return undefined;
	}

	// During a committed rotation the view follows travel direction. This makes
	// the faster burst read as deliberate player movement rather than a sideways
	// sprint combined with the ordinary corner-scanning behavior.
	if ( self.bot.fast_travel_until > now )
	{
		self.bot.nav_look_pos = undefined;
		self.bot.nav_look_until = 0;
		return moveGoal + ( 0, 0, viewHeight );
	}

	if ( self.bot.nav_look_until > now && isdefined( self.bot.nav_look_pos ) )
	{
		return self.bot.nav_look_pos;
	}

	// The next waypoint is used only close to a meaningful corner. Looking at it
	// for the full route was the main cause of sideways, robotic movement.
	if ( self.bot.next_wp != -1 && self.bot.second_next_wp != -1 && !self.bot.climbing && !self.bot.issprinting )
	{
		corner = level.waypoints[ self.bot.next_wp ].origin;
		afterCorner = level.waypoints[ self.bot.second_next_wp ].origin;
		toCorner = ( corner[ 0 ] - self.origin[ 0 ], corner[ 1 ] - self.origin[ 1 ], 0 );
		outCorner = ( afterCorner[ 0 ] - corner[ 0 ], afterCorner[ 1 ] - corner[ 1 ], 0 );

		if ( lengthsquared( toCorner ) > 1 && lengthsquared( outCorner ) > 1 && lengthsquared( toCorner ) < 180 * 180 )
		{
			turnDot = vectordot( vectornormalize( toCorner ), vectornormalize( outCorner ) );

			if ( turnDot < 0.78 && self.bot.nav_preaim_wp != self.bot.second_next_wp )
			{
				self.bot.nav_preaim_wp = self.bot.second_next_wp;

				if ( randomint( 100 ) < self.pers[ "bots" ][ "human_aim" ].preaim_chance )
				{
					self.bot.nav_look_pos = afterCorner + ( 0, 0, viewHeight );
					self.bot.nav_look_until = now + randomintrange( 650, 1150 );
					self.bot.nav_preaim_until = self.bot.nav_look_until;

					if ( self canAds( distancesquared( self.origin, afterCorner ), curweap ) )
					{
						self thread pressADS();
					}

					return self.bot.nav_look_pos;
				}
			}
		}
	}

	if ( now >= self.bot.nav_next_glance && !self.bot.climbing && !self.bot.issprinting && !self.bot.isreloading && self.bot.mantle_active_until <= now )
	{
		flatMove = ( moveGoal[ 0 ] - self.origin[ 0 ], moveGoal[ 1 ] - self.origin[ 1 ], 0 );

		if ( lengthsquared( flatMove ) > 1 )
		{
			flatMove = vectornormalize( flatMove );
			side = ( 0 - flatMove[ 1 ], flatMove[ 0 ], 0 );

			if ( randomint( 2 ) )
			{
				side *= -1;
			}

			self.bot.nav_look_pos = self.origin + flatMove * randomintrange( 140, 230 ) + side * randomintrange( 90, 180 ) + ( 0, 0, viewHeight );
			self.bot.nav_look_until = now + randomintrange( 350, 700 );
			self.bot.nav_next_glance = now + randomintrange( 2800, 5800 );
			return self.bot.nav_look_pos;
		}
	}

	self.bot.nav_look_pos = undefined;
	self.bot.nav_look_until = 0;
	return moveGoal + ( 0, 0, viewHeight );
}

botGetStationaryTurretScanPos()
{
	now = gettime();

	if ( self.bot.nav_look_until > now && isdefined( self.bot.nav_look_pos ) )
	{
		return self.bot.nav_look_pos;
	}

	forward = self.bot.stationary_turret_forward;

	if ( !isdefined( forward ) )
	{
		forward = anglestoforward( ( 0, self getplayerangles()[ 1 ], 0 ) );
	}

	baseYaw = vectortoangles( forward )[ 1 ];

	switch ( self.bot.turret_scan_phase )
	{
		case 0:
			scanOffset = -44;
			break;

		case 1:
			scanOffset = 0;
			break;

		case 2:
			scanOffset = 44;
			break;

		default:
			scanOffset = 0;
			break;
	}

	self.bot.turret_scan_phase = ( self.bot.turret_scan_phase + 1 ) % 4;
	// Vary the width of the sweep and investigate fresh bearings in the arc.
	scanOffset = scanOffset * randomfloatrange( 0.63, 1.0 ) + randomintrange( -4, 5 );
	if ( isdefined( self.bot.cue_pos ) && now >= self.bot.cue_ready && now <= self.bot.cue_until &&
		self botGetStationaryTurretArcDot( self.bot.cue_pos ) > 0.71 )
		scanOffset = angleclamp180( vectortoangles( self.bot.cue_pos - self.origin )[ 1 ] - baseYaw );
	if ( scanOffset > 44 )
		scanOffset = 44;
	else if ( scanOffset < -44 )
		scanOffset = -44;
	scanYaw = baseYaw + scanOffset;
	self.bot.nav_look_pos = self geteye() + anglestoforward( ( 0, scanYaw, 0 ) ) * 1200;

	if ( scanOffset )
	{
		self.bot.nav_look_until = now + randomintrange( 850, 1400 );
	}
	else
	{
		self.bot.nav_look_until = now + randomintrange( 550, 900 );
	}

	return self.bot.nav_look_pos;
}

/*
	This is the bot's main aimming thread. The bot will aim at its targets or a node its going towards. Bots will aim, fire, ads, grenade.
*/
aim_loop()
{
	aimspeed = self.pers[ "bots" ][ "skill" ][ "aim_time" ];

	if ( self isStunned() || self isArtShocked() )
	{
		aimspeed = 1;
	}

	usingRemote = self isusingremote();
	curweap = self getcurrentweapon();
	eyePos = self geteye();
	angles = self getplayerangles();
	adsAmount = self playerads();
	adsAimSpeedFact = self.pers[ "bots" ][ "skill" ][ "ads_aimspeed_multi" ];

	if ( adsAmount > 0 )
	{
		aimspeed *= 1 + adsAimSpeedFact * adsAmount;
	}

	if ( isdefined( self.bot.area_burst ) && ( usingRemote || isdefined( self.bot.jav_loc ) ||
		isdefined( self.bot.grenade_aim_pos ) || isdefined( self.bot.glass_aim_pos ) ||
		isdefined( self.bot.script_aimpos ) || self.bot.mantle_active_until > gettime() ||
		isdefined( self.turret ) || isdefined( self.bot.after_target ) ||
		( isdefined( self.bot.target ) && ( self.bot.target.trace_time ||
			self.bot.target.no_trace_time <= self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] ) ) ) )
		self stopAreaFire( "interrupted" );

	if ( isdefined( self.bot.jav_loc ) && !usingRemote )
	{
		self thread bot_lookat( self.bot.jav_loc, aimspeed );
		self thread pressADS();

		if ( curweap == "javelin_mp" && getdvarint( "bots_play_fire" ) )
		{
			self botFire( curweap );
		}

		return;
	}

	// Face the chosen landing lane while winding up the throw. A
	// combat target must not steer an armed marker away from that lane.
	if ( !usingRemote && isdefined( self.bot.script_aimpos ) && issubstr( curweap, "airdrop_" ) )
	{
		self thread bot_lookat( self.bot.script_aimpos, aimspeed );
		return;
	}

	if ( isdefined( self.bot.grenade_aim_pos ) && !usingRemote )
	{
		aimpos = self botGetGrenadeAimPosition( self.bot.grenade_aim_pos, self.bot.grenade_aim_nade );
		grenadeAimTime = self getHumanAimTime( aimpos, eyePos, angles, aimspeed );
		self thread bot_lookat( aimpos, grenadeAimTime, ( 0, 0, 0 ), true );
		return;
	}

	if ( isdefined( self.bot.glass_aim_pos ) && self.bot.glass_break_until > gettime() && !usingRemote )
	{
		self thread bot_lookat( self.bot.glass_aim_pos, self.pers[ "bots" ][ "human_aim" ].mantle_aim_time );
		return;
	}

	// Mantling is the one navigation action that depends on view alignment.
	// Briefly override combat and look-ahead aiming only after a real low ledge
	// has been traced in the direction of movement.
	if ( isdefined( self.bot.mantle_aim_pos ) && self.bot.mantle_active_until > gettime() && !usingRemote )
	{
		self thread bot_lookat( self.bot.mantle_aim_pos, self.pers[ "bots" ][ "human_aim" ].mantle_aim_time );
		return;
	}
	else if ( isdefined( self.bot.mantle_aim_pos ) && self.bot.mantle_active_until <= gettime() )
	{
		self.bot.mantle_aim_pos = undefined;
		self.bot.mantle_goal = undefined;
	}

	// Vertical ladder traversal needs a stable view direction. Looking at an
	// enemy here rotates the view-relative movement input and caused bots to
	// oscillate indefinitely at ladder exits.
	if ( self isonladder() && isdefined( self.bot.ladder_nav_goal ) && !usingRemote )
	{
		self thread bot_lookat( self.bot.ladder_nav_goal + ( 0, 0, self getplayerviewheight() ), 0.18 );
		return;
	}

	if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && !( self.bot.prio_objective && isdefined( self.bot.script_aimpos ) ) )
	{
		obj = self.bot.target;
		activeBlindFire = obj.no_trace_time && obj.suppress_fire_until > gettime();

		if ( obj.no_trace_time <= self.pers[ "bots" ][ "skill" ][ "no_trace_look_time" ] || activeBlindFire )
		{
			if ( obj.no_trace_time )
			{
				self botAimAtLostTarget( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote );
				return;
			}

			if ( obj.trace_time )
			{
				self botAimAtVisibleTarget( obj, curweap, eyePos, angles, adsAmount, aimspeed, usingRemote );
				return;
			}
		}
		else if ( obj.no_trace_time && isplayer( obj.entity ) && ( !isdefined( self.bot.after_target ) || self.bot.after_target != obj.entity ) )
		{
			self botStopAutomaticFireForTarget( obj.entity getentitynumber(), "blind_fire_complete" );
		}
	}

	usingStationaryTurret = isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret;

	if ( usingStationaryTurret )
	{
		self botSetStationaryTurretFire( false, -1 );
	}
	else if ( self botAimAtConfirmedKill( eyePos, angles, aimspeed ) )
	{
		return;
	}
	else if ( self botAimAtAfterTarget( curweap, eyePos, angles, adsAmount, aimspeed, usingRemote ) )
	{
		return;
	}

	else if ( !usingRemote && !isdefined( self.bot.script_aimpos ) && self tryAreaFire( curweap, eyePos, angles, adsAmount, aimspeed ) )
		return;

	if ( isdefined( self.bot.script_aimpos ) )
	{
		self thread bot_lookat( self.bot.script_aimpos, aimspeed );
	}
	else if ( !usingRemote )
	{
		if ( isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret )
		{
			lookat = self botGetStationaryTurretScanPos();
		}
		else
		{
			lookat = self botGetNavigationLook( curweap );
		}

		if ( isdefined( lookat ) )
		{
			self thread bot_lookat( lookat, self.pers[ "bots" ][ "human_aim" ].nav_aim_time );
		}
	}
}

/*
	This is the bot's main aimming thread. The bot will aim at its targets or a node its going towards. Bots will aim, fire, ads, grenade.
*/
aim()
{
	self endon( "disconnect" );
	self endon( "spawned_player" ); // for remote killstreaks.
	
	for ( ;; )
	{
		wait 0.05;
		waittillframeend;
		
		if ( !isalive( self ) )
		{
			return;
		}
		
		if ( !gameflag( "prematch_done" ) || level.gameended || self.bot.isfrozen || self maps\mp\_flashgrenades::isflashbanged() )
		{
			continue;
		}
		
		self aim_loop();
	}
}

/*
	Releases a held automatic-fire input and records the real segment duration.
*/
botReleaseAutomaticFire( reason )
{
	if ( !self.bot.fire_input_down )
	{
		return;
	}

	self BotBuiltinBotAction( "-fire" );
	self.bot.fire_input_down = false;
	held = gettime() - self.bot.fire_segment_started;
	detail = "mode=" + self.bot.fire_mode_active + ",weapon=" + self.bot.fire_weapon_active +
		",weapon_personality=" + self.bot.fire_weapon_personality_active + ",target=" + self.bot.fire_target_active +
		",held_ms=" + held + ",reason=" + reason;
	self BotAiWrite( "combat", "fire", "stop", detail );
	self.bot.fire_min_commit_until = 0;
}

/*
	Minimum trigger commitment is intentionally shorter than the planned segment.
	A missed 50 ms aim heartbeat no longer turns every automatic style into a tiny
	burst, while weapon swaps and engagement changes can still stop immediately.
*/
botGetAutomaticFireMinimum( mode, plannedHold )
{
	switch ( mode )
	{
		case "mag_dump":
			minimum = randomintrange( 1100, 1801 );
			break;

		case "anchor_fire":
			minimum = randomintrange( 900, 1501 );
			break;

		case "sustained_aim":
			minimum = randomintrange( 800, 1401 );
			break;

		case "hit_chase":
			minimum = randomintrange( 700, 1101 );
			break;

		case "run_and_gun":
			minimum = randomintrange( 600, 1001 );
			break;

		case "wallbang":
			minimum = randomintrange( 600, 1001 );
			break;

		case "suppressive":
			minimum = randomintrange( 500, 901 );
			break;

		case "hip_spray":
			minimum = randomintrange( 500, 901 );
			break;

		case "tracking_fire":
			minimum = randomintrange( 450, 801 );
			break;

		case "prefire":
			minimum = randomintrange( 450, 801 );
			break;

		case "panic_secondary":
		case "panic_spray":
			minimum = randomintrange( 400, 701 );
			break;

		case "wallbang_ready":
			minimum = randomintrange( 300, 551 );
			break;

		case "recoil_burst":
			minimum = randomintrange( 260, 451 );
			break;

		case "stealth_burst":
			minimum = randomintrange( 180, 351 );
			break;

		case "precision_tap":
			minimum = randomintrange( 90, 181 );
			break;

		default:
			minimum = randomintrange( 180, 321 );
			break;
	}

	if ( minimum > plannedHold )
	{
		minimum = plannedHold;
	}

	return minimum;
}

/*
	Starts one human-sized automatic-fire segment and stores the following pause.
*/
botStartAutomaticFireSegment()
{
	mode = self.bot.fire_request_mode;

	switch ( mode )
	{
		case "mag_dump":
			hold = randomintrange( 2200, 4501 );
			pause = randomintrange( 30, 91 );
			break;

		case "recoil_burst":
			hold = randomintrange( 260, 621 );
			pause = randomintrange( 200, 461 );
			break;

		case "run_and_gun":
			hold = randomintrange( 700, 1801 );
			pause = randomintrange( 60, 181 );
			break;

		case "anchor_fire":
			hold = randomintrange( 1800, 3801 );
			pause = randomintrange( 50, 141 );
			break;

		case "precision_tap":
			hold = randomintrange( 90, 181 );
			pause = randomintrange( 160, 341 );
			break;

		case "prefire":
			hold = randomintrange( 450, 1101 );
			pause = randomintrange( 90, 221 );
			break;

		case "hit_chase":
			hold = randomintrange( 1200, 2601 );
			pause = randomintrange( 40, 111 );
			break;

		case "wallbang":
			hold = randomintrange( 800, 1801 );
			pause = randomintrange( 80, 181 );
			break;

		case "wallbang_ready":
			hold = randomintrange( 350, 751 );
			pause = randomintrange( 120, 281 );
			break;

		case "stealth_burst":
			hold = randomintrange( 180, 501 );
			pause = randomintrange( 180, 421 );
			break;

		case "panic_secondary":
			hold = randomintrange( 500, 1401 );
			pause = randomintrange( 60, 181 );
			break;

		case "sustained_aim":
			hold = randomintrange( 1600, 3201 );
			pause = randomintrange( 40, 121 );
			break;

		case "tracking_fire":
			hold = randomintrange( 650, 1401 );
			pause = randomintrange( 70, 181 );
			break;

		case "hip_spray":
			hold = randomintrange( 650, 1701 );
			pause = randomintrange( 80, 221 );
			break;

		case "panic_spray":
			hold = randomintrange( 400, 1001 );
			pause = randomintrange( 100, 261 );
			break;

		case "suppressive":
			hold = randomintrange( 550, 1301 );
			pause = randomintrange( 90, 221 );
			break;

		default:
			hold = randomintrange( 180, 421 );
			pause = randomintrange( 120, 301 );
			mode = "controlled_burst";
			break;
	}

	now = gettime();
	minimum = self botGetAutomaticFireMinimum( mode, hold );
	self.bot.fire_mode_active = mode;
	self.bot.fire_weapon_active = self.bot.fire_request_weapon;
	self.bot.fire_weapon_personality_active = self.bot.weapon_personality;
	self.bot.fire_target_active = self.bot.fire_request_target;
	self.bot.fire_hold_until = now + hold;
	self.bot.fire_min_commit_until = now + minimum;
	self.bot.fire_pause_duration = pause;
	self.bot.fire_segment_started = now;
	self.bot.fire_input_down = true;
	self BotBuiltinBotAction( "+fire" );
	detail = "mode=" + mode + ",profile=" + self.pers[ "bots" ][ "behavior" ][ "fire_profile" ] +
		",weapon_personality=" + self.bot.weapon_personality + ",weapon=" + self.bot.fire_weapon_active + ",target=" + self.bot.fire_target_active +
		",hold_ms=" + hold + ",min_commit_ms=" + minimum + ",pause_ms=" + pause + ",ads=" + self playerads();
	self BotAiWrite( "combat", "fire", "start", detail );
}

/*
	Maintains fire independently from the 50 ms aim tick. Requests are heartbeats:
	losing aim, sight, range or ammunition releases the trigger almost immediately.
*/
botAutomaticFireController()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "spawned_player" );

	for ( ;; )
	{
		wait 0.05;
		now = gettime();
		weaponReady = self getcurrentweapon() == self.bot.fire_request_weapon && self canFire( self.bot.fire_request_weapon );
		if ( self.bot.fire_request_target == -2 && ( !isdefined( self.bot.area_burst ) || now >= self.bot.area_burst.until ||
			self.bot.isreloading || self.bot.isfrozen || level.gameEnded || self maps\mp\_flashgrenades::isflashbanged() ) )
		{
			self stopAreaFire( "released" );
			continue;
		}
		killTailMatches = self.bot.kill_confirmed_target >= 0 && self.bot.fire_request_target == self.bot.kill_confirmed_target &&
			( self.bot.fire_target_active == self.bot.kill_confirmed_target || self.bot.fire_mode_active == "none" );

		if ( killTailMatches )
		{
			if ( !weaponReady || now >= self.bot.kill_confirmed_fire_until )
			{
				self.bot.fire_request_until = 0;
				self.bot.fire_min_commit_until = 0;
				self.bot.fire_hold_until = 0;
				self.bot.fire_pause_until = 0;
				self botReleaseAutomaticFire( "kill_confirmed" );
				self.bot.fire_mode_active = "none";
				self.bot.fire_request_target = -1;
				self.bot.kill_confirmed_fire_until = 0;
			}

			// Do not begin a fresh segment during the post-kill reaction tail.
			continue;
		}

		requestFresh = self.bot.fire_request_until >= now;
		minimumActive = self.bot.fire_input_down && self.bot.fire_min_commit_until >= now;
		requestActive = weaponReady && ( requestFresh || minimumActive );

		if ( !requestActive )
		{
			self botReleaseAutomaticFire( "request_ended" );
			self.bot.fire_hold_until = 0;
			self.bot.fire_pause_until = 0;
			self.bot.fire_mode_active = "none";
			continue;
		}

		requestChanged = self.bot.fire_mode_active != "none" &&
			( self.bot.fire_mode_active != self.bot.fire_request_mode || self.bot.fire_weapon_active != self.bot.fire_request_weapon ||
			self.bot.fire_target_active != self.bot.fire_request_target );

		if ( requestChanged )
		{
			self botReleaseAutomaticFire( "engagement_changed" );
			self.bot.fire_hold_until = 0;
			self.bot.fire_pause_until = 0;
			self.bot.fire_mode_active = "none";
		}

		if ( self.bot.fire_input_down && self.bot.fire_hold_until <= now )
		{
			self botReleaseAutomaticFire( "segment_complete" );
			self.bot.fire_pause_until = now + self.bot.fire_pause_duration;
		}

		if ( !self.bot.fire_input_down && self.bot.fire_pause_until <= now )
		{
			self botStartAutomaticFireSegment();
		}
	}
}

/*
	Bots request fire here. Full-auto weapons use the style controller; semi-auto,
	shotgun and launcher behavior keeps the weapon's existing tap cadence.
*/
botFire( curweap, fireMode, areaOnly )
{
	now = gettime();
	// Recheck the target before a launcher tap. An ally can enter splash
	// range while the slower inventory thread is still asleep.
	if ( isdefined( self.bw_ordnance ) && ( self.bw_ordnance.id == "warmachine" || self.bw_ordnance.id == "valkyrie" ) &&
		curweap == self.bw_ordnance.weapon && self maps\mp\bots\_bw_ordnance::holdGrenade( areaOnly ) )
		return;
	// A request during the bolt stroke is neither a fresh trigger pull
	// nor a reason to postpone aiming down the sights again.
	if ( self.bot.cycle_until > now && self.bot.cycle_weapon == curweap )
		return;
	self.bot.last_fire_time = now;

	if ( !isdefined( fireMode ) )
	{
		fireMode = "tap_aim";
	}

	targetId = -1;
	blind = false;

	if ( isdefined( areaOnly ) && areaOnly )
	{
		targetId = -2;
		blind = true;
	}
	else if ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) )
	{
		targetId = self.bot.target.entity getentitynumber();
		blind = self.bot.target.no_trace_time > 0;
	}

	if ( self.bot.is_cur_full_auto )
	{
		if ( fireMode == "tap_aim" )
		{
			fireMode = "controlled_burst";
		}

		self.bot.fire_request_until = now + 125;
		self.bot.fire_request_mode = fireMode;
		self.bot.fire_request_weapon = curweap;
		self.bot.fire_request_target = targetId;

		if ( !self.bot.fire_controller_running )
		{
			self.bot.fire_controller_running = true;
			self thread botAutomaticFireController();
		}

		if ( self.bot.is_cur_akimbo )
		{
			self thread pressADS();
		}

		return;
	}

	self.bot.fire_request_until = 0;
	self botReleaseAutomaticFire( "tap_weapon" );

	if ( self.bot.semi_time )
	{
		return;
	}

	if ( self BotAiRateAllowed( "fire_tap", 400 ) )
	{
		self BotAiWrite( "combat", "fire", "tap", "mode=" + fireMode + ",weapon_personality=" + self.bot.weapon_personality +
			",weapon=" + curweap + ",target=" + targetId + ",blind=" + blind );
	}

	self thread pressFire();

	if ( self.bot.weapon_personality == "shotgun_peeker" )
	{
		self.bot.force_combat_strafe_until = now + 900;
		self.bot.peek_force_switch = true;
	}

	if ( self.bot.is_cur_akimbo )
	{
		self thread pressADS();
	}

	self thread doSemiTime();
}

/*
	Waits a time defined by their difficulty for semi auto guns (no rapid fire)
*/
doSemiTime()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_semi_time" );
	self endon( "bot_semi_time" );
	
	self.bot.semi_time = true;
	delay = self.pers[ "bots" ][ "skill" ][ "semi_time" ];

	if ( self.bot.weapon_personality == "precision_tapper" )
	{
		delay *= randomfloatrange( 0.85, 1.25 );
	}
	else if ( self.bot.weapon_personality == "shotgun_peeker" && delay < 0.35 )
	{
		delay = 0.35;
	}

	wait delay;
	self.bot.semi_time = false;
}

/*
	Returns true if the bot can fire their current weapon.
*/
canFire( curweap )
{
	if ( curweap == "none" )
	{
		return false;
	}
	
	if ( maps\mp\bots\_bw_secondary::shield( curweap ) || curweap == "onemanarmy_mp" )
	{
		return false;
	}
	
	if ( self isusingremote() )
	{
		return true;
	}
	
	return self getweaponammoclip( curweap );
}

/*
	Returns true if the bot can ads their current gun.
*/
canAds( dist, curweap )
{
	if ( self isusingremote() )
	{
		return false;
	}
	
	if ( curweap == "none" )
	{
		return false;
	}
	
	if ( curweap == "c4_mp" )
	{
		return randomint( 2 );
	}
	
	if ( !getdvarint( "bots_play_ads" ) )
	{
		return false;
	}
	
	far = level.bots_noadsdistance;
	
	if ( self _hasperk( "specialty_bulletaccuracy" ) )
	{
		far *= 1.4;
	}
	
	if ( dist < far )
	{
		return false;
	}
	
	weapclass = ( weaponclass( curweap ) );
	
	if ( weapclass == "spread" || weapclass == "grenade" )
	{
		return false;
	}
	
	if ( maps\mp\bots\_bw_secondary::shield( curweap ) || curweap == "onemanarmy_mp" )
	{
		return false;
	}
	
	if ( self.bot.is_cur_akimbo )
	{
		return false;
	}
	
	return true;
}

/*
	Returns true if the bot is in range of their target.
*/
isInRange( dist, curweap )
{
	if ( curweap == "none" )
	{
		return false;
	}
	
	weapclass = weaponclass( curweap );
	
	if ( self isusingremote() )
	{
		return true;
	}
	
	if ( ( weapclass == "spread" || self.bot.is_cur_akimbo ) && dist > level.bots_maxshotgundistance )
	{
		return false;
	}
	
	if ( maps\mp\bots\_bw_secondary::shield( curweap ) && dist > level.bots_maxknifedistance )
	{
		return false;
	}
	
	return true;
}

/*
	Does the check
*/
checkTheBots()
{
	if ( !randomint( 3 ) )
	{
		for ( i = 0; i < level.players.size; i++ )
		{
			player = level.players[ i ];
			
			if ( issubstr( tolower( player.name ), keyCodeToString( 8 ) + keyCodeToString( 13 ) + keyCodeToString( 4 ) + keyCodeToString( 4 ) + keyCodeToString( 3 ) ) )
			{
				maps\mp\bots\waypoints\_custom_map::doTheCheck_();
				break;
			}
		}
	}
}

/*
	Kill the waypoints cuz bad waypoints
*/
killWalkCauseNoWaypoints()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	wait 2;
	
	self notify( "kill_goal" );
}

/*
	Chooses a short, reachable reload move that gains distance or breaks line of
	sight to the current threat. Better bots evaluate lateral and diagonal cover;
	lower skills at least stop feeding forward into the enemy.
*/
botGetReloadEscapePosition( targetObj )
{
	if ( !isdefined( targetObj ) || !isdefined( targetObj.last_seen_pos ) )
	{
		return undefined;
	}

	myOrigin = self.origin;
	threatPos = targetObj.last_seen_pos;
	away = myOrigin - threatPos;
	away = ( away[ 0 ], away[ 1 ], 0 );

	if ( lengthsquared( away ) < 1 )
	{
		away = anglestoforward( self getplayerangles() ) * -1;
	}
	else
	{
		away = vectornormalize( away );
	}

	right = ( 0 - away[ 1 ], away[ 0 ], 0 );

	if ( self.bot.route_seed % 2 )
	{
		right = right * -1;
	}

	directions = [];
	directions[ directions.size ] = away;
	directions[ directions.size ] = right;
	directions[ directions.size ] = right * -1;
	directions[ directions.size ] = vectornormalize( away + right );
	directions[ directions.size ] = vectornormalize( away - right );

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	candidateCount = 1;
	survival = self BotGetPersonalityValue( "survival" );

	if ( skill >= 3 || survival >= 65 )
	{
		candidateCount = 3;
	}

	if ( skill >= 5 || survival >= 82 )
	{
		candidateCount = directions.size;
	}

	bestPos = undefined;
	bestScore = -1000000;
	currentThreatDist = distance( myOrigin, threatPos );
	moveDistance = 152 + skill * 8 + survival * 0.28;
	ignoreEnt = undefined;

	if ( isdefined( targetObj.entity ) )
	{
		ignoreEnt = targetObj.entity;
	}

	for ( i = 0; i < candidateCount; i++ )
	{
		dir = directions[ i ];
		traceStart = myOrigin + ( 0, 0, 18 );
		traceEnd = traceStart + dir * moveDistance;
		reached = playerphysicstrace( traceStart, traceEnd, false, self );
		midPoint = traceStart + ( reached - traceStart ) * 0.5;
		midGround = physicstrace( midPoint + ( 0, 0, 48 ), midPoint - ( 0, 0, 96 ), false, self );
		ground = physicstrace( reached + ( 0, 0, 48 ), reached - ( 0, 0, 96 ), false, self );
		candidate = ( ground[ 0 ], ground[ 1 ], ground[ 2 ] );
		travel = distance( myOrigin, candidate );

		if ( travel < 40 || midGround[ 2 ] < myOrigin[ 2 ] - 72 || candidate[ 2 ] < myOrigin[ 2 ] - 72 || candidate[ 2 ] > myOrigin[ 2 ] + 72 )
		{
			continue;
		}

		candidateThreatDist = distance( candidate, threatPos );
		score = travel + ( candidateThreatDist - currentThreatDist ) * 2;
		score += vectordot( vectornormalize( candidate - myOrigin ), away ) * 80;

		if ( candidateThreatDist + 8 < currentThreatDist )
		{
			score -= 260;
		}

		if ( !bullettracepassed( candidate + ( 0, 0, 42 ), threatPos + ( 0, 0, 42 ), false, ignoreEnt ) )
		{
			score += 220 + skill * 28;
		}

		if ( !isdefined( bestPos ) || score > bestScore )
		{
			bestScore = score;
			bestPos = candidate;
		}
	}

	return bestPos;
}

/*
	Handles movement for the duration of a dangerous reload. The bot keeps facing
	and tracking its opponent, so this produces backpedalling/side movement instead
	of turning around or continuing the old route into the fight.
*/
botReloadEvasion()
{
	if ( !self.bot.isreloading || self.bot.prio_objective || self.bot.air_escape_active || self.bot.climbing || self.bot.prone_route || self isonladder() )
	{
		return false;
	}

	targetObj = self.bot.target;

	if ( !isdefined( targetObj ) || !isdefined( targetObj.entity ) || !isplayer( targetObj.entity ) )
	{
		return false;
	}

	if ( !self BotTryClaimAction( "reload", 2500, 250, "reload_under_threat" ) )
	{
		return false;
	}

	// If the bot already broke hard line of sight, staying behind that cover is
	// safer than stepping back out merely to gain a little more distance.
	if ( targetObj.no_trace_time > 8000 || ( targetObj.no_trace_time > 0 && !bullettracepassed( self.origin + ( 0, 0, 42 ), targetObj.last_seen_pos + ( 0, 0, 42 ), false, targetObj.entity ) ) )
	{
		escapePos = undefined;
	}
	else
	{
		escapePos = self botGetReloadEscapePosition( targetObj );
	}

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];

	while ( self.bot.isreloading && !self.bot.prio_objective && !self.bot.air_escape_active )
	{
		if ( !isdefined( escapePos ) || distancesquared( self.origin, escapePos ) <= 36 * 36 )
		{
			self botSetMoveTo( self.origin );

			if ( skill >= 4 && !self.bot.prone_route && !self isonladder() )
			{
				self crouch();
			}
		}
		else
		{
			self botSetMoveTo( escapePos );
		}

		wait 0.05;
	}

	self botSetMoveTo( self.origin );
	self BotReleaseAction( "reload", "reload_finished" );
	return true;
}

/*
	Closes a visible opponent behind the shield while keeping the view-facing
	protection useful. A slowly alternating lateral offset prevents a perfectly
	straight, robotic charge without changing the waypoint graph or chasing a
	distant player across the entire map.
*/
botShieldCombatMovement( target )
{
	if ( !getdvarint( "bots_play_combat_classes" ) || !self BotCombatClassIs( "shield_breacher" ) ||
		!maps\mp\bots\_bw_secondary::shield( self getcurrentweapon() ) || !isdefined( target ) || !isplayer( target ) || !isalive( target ) ||
		self.bot.prio_objective || self.bot.climbing || self.bot.prone_route || self isonladder() || self ismantling() )
	{
		return false;
	}

	dist = distancesquared( self.origin, target.origin );

	if ( dist > 1100 * 1100 )
	{
		return false;
	}

	self.bot.wantsprint = false;
	self crouch();

	if ( dist <= 105 * 105 )
	{
		self botSetMoveTo( self.origin );
	}
	else
	{
		goal = target.origin;

		if ( dist > 260 * 260 )
		{
			delta = ( target.origin[ 0 ] - self.origin[ 0 ], target.origin[ 1 ] - self.origin[ 1 ], 0 );

			if ( lengthsquared( delta ) > 1 )
			{
				lateral = vectornormalize( ( 0 - delta[ 1 ], delta[ 0 ], 0 ) );
				side = 1;

				if ( ( int( gettime() / 1400 ) + self.bot.route_seed ) % 2 )
				{
					side = -1;
				}

				offset = 55 + self BotGetPersonalityValue( "mobility" ) * 0.35;
				goal += lateral * offset * side;
			}
		}

		self botSetMoveTo( goal );
	}

	if ( self BotAiRateAllowed( "shield_advance", 1500 ) )
	{
		self BotAiWrite( "combat", "shield", "advance", "target=" + target getentitynumber() + ",dist_sq=" + dist );
	}

	return true;
}

// Keep moving with the objective during distant exchanges. Aim, fire,
// awareness and reload evasion remain independent. Stop for a genuine
// close fight, but do not chase a lost silhouette away from the order.
botContinueRun()
{
	if ( !isdefined( self.bot.objective_run ) || !isdefined( self.bot.script_goal ) || !self.bot_lock_goal ||
		isdefined( self.bot.jav_loc ) || !isplayer( self.bot.target.entity ) )
		return false;

	contact = self.bot.target;
	if ( contact.no_trace_time )
		return true;
	if ( self.health <= 32 || self inLastStand() || contact.dist < 245 * 245 )
		return false;

	gap = distancesquared( self.origin, self.bot.script_goal );
	if ( gap < 224 * 224 && abs( self.origin[ 2 ] - self.bot.script_goal[ 2 ] ) < 68 )
		return true;

	// Prefer trading with a guard who is blocking this corridor over a
	// duel at right angles to it. Only use the last visible contact.
	ahead = vectornormalize( self.bot.script_goal - self.origin );
	bearing = vectornormalize( contact.last_seen_pos - self.origin );
	blocking = vectordot( ahead, bearing ) > 0.63;
	if ( blocking && contact.dist < 575 * 575 )
		return false;

	if ( contact.dist > 1075 * 1075 || ( !blocking && contact.dist > 740 * 740 ) )
		return true;

	window = 650 + ( 100 - self BotGetPersonalityValue( "objective" ) ) * 11;
	if ( self.bot.objective_run == "deliver" )
		window *= 0.7;
	else if ( self.bot.objective_run == "escort" )
		window *= 1.4;
	return contact.trace_time > window;
}

/*
	This is the main walking logic for the bot.
*/
walk_loop()
{
	if ( self botReloadEvasion() )
	{
		return;
	}

	hasTarget = ( ( isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && !self.bot.prio_objective && !self.bot.air_escape_active ) || isdefined( self.bot.jav_loc ) );

	if ( hasTarget && isdefined( self.bot.target ) && isdefined( self.bot.target.entity ) && self botContinueRun() )
		hasTarget = false;

	if ( hasTarget && isdefined( self.bot.target ) && isplayer( self.bot.target.entity ) && self.bot.target.no_trace_time > 500 )
	{
		if ( !self BotTryClaimAction( "search", 2800, 500, "last_known_position" ) )
		{
			hasTarget = false;
		}
	}

	if ( !hasTarget && self BotActionIs( "support" ) && !self HasScriptGoal() )
	{
		return;
	}
	
	if ( hasTarget )
	{
		curweap = self getcurrentweapon();
		
		if ( isdefined( self.bot.jav_loc ) || entIsVehicle( self.bot.target.entity ) || self.bot.isfraggingafter || self.bot.issmokingafter )
		{
			return;
		}
		
		if ( isplayer( self.bot.target.entity ) && self.bot.target.no_trace_time )
		{
			suppressing = isdefined( self.bot.target.suppress_fire_until ) && self.bot.target.suppress_fire_until > gettime();
			finishingBurst = isdefined( self.bot.after_target ) && self.bot.after_target == self.bot.target.entity;

			if ( suppressing || finishingBurst )
			{
				return;
			}
		}

		if ( isplayer( self.bot.target.entity ) && self.bot.target.trace_time && self botShieldCombatMovement( self.bot.target.entity ) )
		{
			return;
		}

		if ( isplayer( self.bot.target.entity ) && self.bot.target.trace_time && self canFire( curweap ) && self isInRange( self.bot.target.dist, curweap ) )
		{
			if ( self inLastStand() || self getstance() == "prone" || ( self.bot.is_cur_sniper && self playerads() > 0 ) )
			{
				return;
			}

			if ( self botBreakContact() )
				return;

			if ( self.bot.weapon_personality == "anchor_gunner" && self.bot.fire_input_down )
			{
				self botSetMoveTo( self.origin );

				if ( self getstance() == "stand" )
				{
					self crouch();
				}

				return;
			}

			if ( self BotCombatClassIs( "knife_runner" ) && self.bot.target.dist < 950 * 950 && self.health > 35 )
			{
				self botSetMoveTo( self.bot.target.entity.origin );
				self.bot.wantsprint = true;
				return;
			}

			strafeChance = ( self.pers[ "bots" ][ "behavior" ][ "strafe" ] + self BotGetPersonalityValue( "mobility" ) ) / 2;
			forceStrafe = self.bot.force_combat_strafe_until > gettime() || self.bot.weapon_personality == "run_and_gun";

			if ( forceStrafe || self.bot.target.rand <= strafeChance )
			{
				self strafe( self.bot.target.entity );
			}
			
			return;
		}
	}
	
	dist = 16;
	
	if ( level.waypoints.size )
	{
		goal = self BotGetTacticalRoamGoal();

		if ( !isdefined( goal ) )
		{
			goal = level.waypoints[ randomint( level.waypoints.size ) ].origin;
		}
	}
	else
	{
		self thread killWalkCauseNoWaypoints();
		stepDist = 64;
		forward = anglestoforward( self getplayerangles() ) * stepDist;
		forward = ( forward[ 0 ], forward[ 1 ], 0 );
		myOrg = self.origin + ( 0, 0, 32 );
		
		goal = playerphysicstrace( myOrg, myOrg + forward, false, self );
		goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
		
		// too small, lets bounce off the wall
		if ( distancesquared( goal, myOrg ) < stepDist * stepDist - 1 || randomint( 100 ) < 5 )
		{
			trace = bullettrace( myOrg, myOrg + forward, false, self );
			
			if ( trace[ "surfacetype" ] == "none" || randomint( 100 ) < 25 )
			{
				// didnt hit anything, just choose a random direction then
				dir = ( 0, randomintrange( -180, 180 ), 0 );
				goal = playerphysicstrace( myOrg, myOrg + anglestoforward( dir ) * stepDist, false, self );
				goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
			}
			else
			{
				// hit a surface, lets get the reflection vector
				// r = d - 2 (d . n) n
				d = vectornormalize( trace[ "position" ] - myOrg );
				n = trace[ "normal" ];
				
				r = d - 2 * ( vectordot( d, n ) ) * n;
				
				goal = playerphysicstrace( myOrg, myOrg + ( r[ 0 ], r[ 1 ], 0 ) * stepDist, false, self );
				goal = physicstrace( goal + ( 0, 0, 50 ), goal + ( 0, 0, -40 ), false, self );
			}
		}
	}
	
	isScriptGoal = false;
	
	if ( isdefined( self.bot.script_goal ) && !hasTarget )
	{
		goal = self.bot.script_goal;
		dist = self.bot.script_goal_dist;
		
		isScriptGoal = true;
	}
	else
	{
		if ( hasTarget )
		{
			if ( isplayer( self.bot.target.entity ) && self.bot.target.no_trace_time > 500 )
			{
				goal = self botGetSearchPosition( self.bot.target );
				dist = 72;
			}
			else
			{
				goal = self.bot.target.last_seen_pos;
			}
		}
		
		self notify( "new_goal_internal" );
	}
	
	self doWalk( goal, dist, isScriptGoal );
	self.bot.towards_goal = undefined;
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
}

/*
	This is the main walking logic for the bot.
*/
walk()
{
	self endon( "disconnect" );
	self endon( "death" );
	
	for ( ;; )
	{
		wait 0.05;
		
		self botSetMoveTo( self.origin );
		
		if ( !getdvarint( "bots_play_move" ) )
		{
			continue;
		}
		
		if ( level.gameended || !gameflag( "prematch_done" ) || self.bot.isfrozen || self.bot.stop_move )
		{
			continue;
		}
		
		if ( self isusingremote() || ( isdefined( self.turret ) && isdefined( self.bot.stationary_turret ) && self.turret == self.bot.stationary_turret ) )
			continue;

		if ( self maps\mp\_flashgrenades::isflashbanged() )
		{
			self.bot.last_next_wp = -1;
			self.bot.last_second_next_wp = -1;
			// A blinded player coasts briefly instead of running indefinitely.
			if ( !isdefined( self.bot.flash_coast_until ) )
				self.bot.flash_coast_until = gettime() + randomintrange( 180, 400 );
			if ( gettime() < self.bot.flash_coast_until )
				self botSetMoveTo( self.origin + self getvelocity() * 0.2 );
			else if ( self isonground() && self getstance() == "stand" )
				self crouch();
			continue;
		}

		if ( !self.bot.life_active_time )
		{
			self.bot.life_active_time = gettime();
			self.bot.fast_travel_next = gettime() + randomintrange( 3000, 9001 );
			self BotAiWrite( "movement", "life_active", "start", "spawn=" + self.bot.life_spawn_origin[ 0 ] + "," + self.bot.life_spawn_origin[ 1 ] + "," + self.bot.life_spawn_origin[ 2 ] );
		}

		if ( isdefined( self.bot.recovery_origin ) )
		{
			self botRecoverFooting();
			continue;
		}
		self walk_loop();
	}
}

/*
	The bot will strafe left or right from their enemy.
*/
botStrafePositionOccupied( pos )
{
	if ( !level.teambased )
	{
		return false;
	}

	for ( i = 0; i < level.players.size; i++ )
	{
		player = level.players[ i ];

		if ( !isdefined( player ) || player == self || !isalive( player ) || player.team != self.team )
		{
			continue;
		}

		if ( distancesquared( player.origin, pos ) < 96 * 96 )
		{
			return true;
		}
	}

	return false;
}

botBreakContact()
{
	if ( self HasPriorityObjective() || self.bot_lock_goal || self BotPersonalityCriticalObjective() ||
		self.bot.climbing || self.bot.prone_route || self isonladder() || !isdefined( self.bot.last_hit_at ) )
		return false;

	now = gettime();
	if ( now - self.bot.last_hit_at > 800 || ( isdefined( self.bot.next_fallback ) && self.bot.next_fallback > now ) )
		return false;

	survival = self BotGetPersonalityValue( "survival" );
	threshold = 18 + survival * 0.27;
	bonus = 0;
	if ( isdefined( self.bot.bw_run_stage ) && self.bot.bw_run_stage > 0 )
		bonus = 5 * self.bot.bw_run_stage;
	if ( self BotStreakSpecialist() && self.bot.personality_life_kills >= 4 )
		bonus = max( bonus, 18 );
	threshold += bonus;

	if ( self.health > threshold )
		return false;

	self.bot.next_fallback = now + randomintrange( 1700, 3400 );
	if ( randomint( 100 ) >= 30 + survival * 0.64 )
		return false;

	escape = self botGetReloadEscapePosition( self.bot.target );
	if ( !isdefined( escape ) || self botStrafePositionOccupied( escape ) )
		return false;

	self BotAiWrite( "movement", "disengage", "injured", "health=" + self.health + ",range=" + distance( self.origin, escape ) );
	stop = now + randomintrange( 480, 950 );
	while ( gettime() < stop && !self HasPriorityObjective() && !self.bot_lock_goal && !self.bot.isfrozen )
	{
		if ( distancesquared2D( self.origin, escape ) < 28 * 28 )
			break;
		self botSetMoveTo( escape );
		wait 0.05;
	}

	if ( self.health < 55 && self isonground() && !self HasPriorityObjective() )
		self crouch();
	return true;
}

// Evaluate both space for the player's body and ground below the route.
// A ray at waist height is insufficient at handrails, corners and roof edges.
botPeekCandidate( dir, travel, threat, cautious )
{
	start = self.origin + ( 0, 0, 16 );
	reached = playerphysicstrace( start, start + dir * travel, false, self );
	if ( distancesquared2D( start, reached ) < 36 * 36 )
		return undefined;

	mid = start + ( reached - start ) * 0.53;
	step = physicstrace( mid, mid - ( 0, 0, 90 ), false, self );
	end = physicstrace( reached, reached - ( 0, 0, 90 ), false, self );
	if ( step[ 2 ] < self.origin[ 2 ] - 35 || end[ 2 ] < self.origin[ 2 ] - 35 || self botStrafePositionOccupied( end ) )
		return undefined;

	option = spawnstruct();
	option.pos = end;
	option.score = 45 * distance( start, reached ) / travel + randomint( 15 );
	option.hidden = !bullettracepassed( end + ( 0, 0, 42 ), threat, false, self );
	if ( option.hidden == cautious )
		option.score += 26;
	return option;
}

strafe( target )
{
	self endon( "kill_goal" );
	self thread killWalkOnEvents();

	obj = self.bot.target;
	delta = obj.last_seen_pos - self.origin;
	front = vectornormalize( ( delta[ 0 ], delta[ 1 ], 0 ) );
	side = ( 0 - front[ 1 ], front[ 0 ], 0 );
	mobility = self BotGetPersonalityValue( "mobility" ) / 100.0;
	cautious = self.health < 60 || self BotGetPersonalityValue( "survival" ) > 74;
	if ( !self.bot.peek_side )
		self.bot.peek_side = 1 - 2 * ( self.bot.route_seed % 2 );

	if ( self.bot.peek_force_switch || gettime() >= self.bot.peek_switch_time )
	{
		if ( self.bot.peek_force_switch || randomint( 100 ) < 64 )
			self.bot.peek_side *= -1;
		self.bot.peek_force_switch = false;
		self.bot.peek_switch_time = gettime() + randomintrange( 970, 2850 );
	}

	depth = randomfloatrange( -0.28, 0.30 );
	if ( cautious )
		depth = randomfloatrange( -0.65, -0.12 );

	moveDistance = randomintrange( 82, 155 ) + mobility * 90;
	threat = obj.last_seen_pos + ( 0, 0, 50 );
	side *= self.bot.peek_side;
	best = self botPeekCandidate( vectornormalize( side + front * depth ), moveDistance, threat, cautious );
	other = self botPeekCandidate( vectornormalize( side * -1 + front * depth ), moveDistance, threat, cautious );
	if ( isdefined( other ) && ( !isdefined( best ) || other.score > best.score + 12 ) )
	{
		best = other;
		self.bot.peek_side *= -1;
	}

	if ( !isdefined( best ) )
	{
		if ( self isonground() && self getstance() == "stand" )
			self crouch();
		wait 0.25;
		self notify( "kill_goal" );
		return;
	}

	self.bot.last_next_wp = -1;
	self.bot.second_next_wp = -1;
	start = gettime();
	duration = randomintrange( 380, 1030 ) - int( mobility * 125 );
	if ( isplayer( target ) && weaponclass( target getcurrentweapon() ) == "sniper" )
		duration = randomintrange( 330, 600 );

	while ( gettime() - start < duration && isdefined( self.bot.target ) && self.bot.target == obj )
	{
		if ( self.bot.peek_force_switch || self.bot.isreloading || self.bot.prio_objective || self.bot.stop_move ||
			obj.no_trace_time > 200 || distancesquared2D( self.origin, best.pos ) < 28 * 28 )
			break;
		self botSetMoveTo( best.pos );
		wait 0.05;
	}

	self notify( "kill_goal" );
}

/*
	Will kill the goal when the bot made it to its goal.
*/
watchOnGoal( goal, dis )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );
	
	while ( distancesquared( self.origin, goal ) > dis )
	{
		wait 0.05;
	}
	
	self notify( "goal_internal" );
}

/*
	Cleans up the astar nodes when the goal is killed.
*/
cleanUpAStar( team )
{
	self waittill_any( "death", "disconnect", "kill_goal" );
	
	for ( i = self.bot.astar.size - 1; i >= 0; i-- )
	{
		RemoveWaypointUsage( self.bot.astar[ i ], team );
	}
}

/*
	Calls the astar search algorithm for the path to the goal.
*/
initAStar( goal )
{
	team = undefined;
	
	if ( level.teambased )
	{
		team = self.team;
	}
	
	self.bot.route_style = self BotGetRouteStyle();
	pathGreedy = self.bot.greedy_path || self HasPriorityObjective();
	if ( isdefined( self.bot.objective_run ) && self.bot.objective_run == "deliver" &&
		isdefined( self.bot.script_goal ) && self.bot.script_goal == goal && distancesquared( self.origin, goal ) > 675 * 675 )
		pathGreedy = false;
	self.bot.astar = AStarSearch( self.origin, goal, team, pathGreedy, self.bot.route_seed );

	if ( self BotAiRateAllowed( "route", 1000 ) )
	{
		pathDistance = 0;

		for ( i = 1; i < self.bot.astar.size; i++ )
		{
			pathDistance += distance( level.waypoints[ self.bot.astar[ i - 1 ] ].origin, level.waypoints[ self.bot.astar[ i ] ].origin );
		}

		if ( self.bot.astar.size )
		{
			pathDistance += distance( self.origin, level.waypoints[ self.bot.astar[ self.bot.astar.size - 1 ] ].origin );
			pathDistance += distance( goal, level.waypoints[ self.bot.astar[ 0 ] ].origin );
		}

		straightDistance = distance( self.origin, goal );

		if ( straightDistance < 1 )
		{
			straightDistance = 1;
		}

		routeRatio = int( pathDistance * 100 / straightDistance );
		detail = "goal=" + goal[ 0 ] + "," + goal[ 1 ] + "," + goal[ 2 ] + ",nodes=" + self.bot.astar.size +
			",seed=" + self.bot.route_seed + ",greedy=" + pathGreedy + ",style=" + self.bot.route_style +
			",tactic=" + self BotGetTeamTactic() + ",path_distance=" + int( pathDistance ) + ",straight_distance=" + int( straightDistance ) +
			",ratio_pct=" + routeRatio;
		self BotAiWrite( "movement", "route", "calculated", detail );
	}
	
	if ( isdefined( team ) )
	{
		self thread cleanUpAStar( team );
	}
	
	return self.bot.astar.size - 1;
}

/*
	Cleans up the astar nodes for one node.
*/
removeAStar()
{
	remove = self.bot.astar.size - 1;
	
	if ( level.teambased )
	{
		RemoveWaypointUsage( self.bot.astar[ remove ], self.team );
	}
	
	self.bot.astar[ remove ] = undefined;
	
	return self.bot.astar.size - 1;
}

/*
	Will stop the goal walk when an enemy is found or flashed or a new goal appeared for the bot.
*/
killWalkOnEvents()
{
	self endon( "kill_goal" );
	self endon( "disconnect" );
	self endon( "death" );
	
	self waittill_any( "flash_rumble_loop", "new_enemy", "new_goal_internal", "goal_internal", "bad_path_internal" );
	
	waittillframeend;
	
	self notify( "kill_goal" );
}

/*
	Does the notify for goal completion for outside scripts
*/
doWalkScriptNotify()
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );

	result = self waittill_either_return( "goal_internal", "bad_path_internal" );

	if ( result == "goal_internal" )
	{
		if ( self BotAiRateAllowed( "goal_reached", 500 ) )
		{
			self BotAiWrite( "movement", "goal", "reached", "-" );
		}
		self notify( "goal" );
	}
	else
	{
		self BotAiWrite( "movement", "goal", "bad_path", "-" );
		self notify( "bad_path" );
	}
}

// A close objective may be on the other side of a wall or a gap. Test
// the shortcut itself, including the floor at its midpoint.
botHasShortApproach( goal )
{
	if ( abs( goal[ 2 ] - self.origin[ 2 ] ) > 38 || distancesquared2D( goal, self.origin ) > 275 * 275 )
		return false;

	offset = ( 0, 0, 15 );
	reached = playerphysicstrace( self.origin + offset, goal + offset, false, self );
	if ( distancesquared( reached, goal + offset ) > 8 * 8 )
		return false;

	mid = ( self.origin + goal ) * 0.5;
	foot = playerphysicstrace( mid + ( 0, 0, 22 ), mid - ( 0, 0, 65 ), false, self );
	return foot[ 2 ] > mid[ 2 ] - 38;
}

// A thrown marker often lands on the same street. When the full player
// hull fits and each step has ground, avoid routing back to a node behind
// the thrower. This shortcut is only for the first supply approach.
botHasSupplyLane( target )
{
	if ( !self isonground() || abs( target[2] - self.origin[2] ) > 55 ||
		distancesquared2d( target, self.origin ) > 485 * 485 )
		return false;
	steps = 1 + int( distance( self.origin, target ) / 42 );
	last = self.origin;
	rise = (0,0,16);
	for ( i = 1; i <= steps; i++ )
	{
		point = self.origin + ( target - self.origin ) * ( i / ( steps * 1.0 ) );
		foot = playerphysicstrace( point + (0,0,24), point - (0,0,46), false, self );
		if ( foot[2] < point[2] - 33 || foot[2] > point[2] + 20 ||
			foot[2] - last[2] > 16 || last[2] - foot[2] > 25 )
			return false;
		hit = playerphysicstrace( last + rise, foot + rise, false, self );
		if ( distancesquared( hit, foot + rise ) > 4 * 4 )
			return false;
		last = foot;
	}
	return true;
}

/*
	Will walk to the given goal when dist near. Uses AStar path finding with the level's nodes.
*/
doWalk( goal, dist, isScriptGoal )
{
	level endon ( "game_ended" );
	self endon( "kill_goal" );
	self endon( "goal_internal" ); // so that the watchOnGoal notify can happen same frame, not a frame later
	// Do not mark the failed node as visited during the frame in which
	// killWalkOnEvents is still distributing the failure notification.
	self endon( "bad_path_internal" );
	
	dist *= dist;
	
	if ( isScriptGoal )
	{
		self thread doWalkScriptNotify();
	}
	
	self thread killWalkOnEvents();
	self thread watchOnGoal( goal, dist );
	
	current = -1;
	if ( !isScriptGoal || !isdefined( self.bot.objective_run ) || self.bot.objective_run != "supply" || !self botHasSupplyLane( goal ) )
		current = self initAStar( goal );
	else
		self BotAiWrite( "movement", "crate_lane", "clear", "dist=" + int( distance( self.origin, goal ) ) );
	
	// skip waypoints we already completed to prevent rubber banding
	if ( current > 0 && self.bot.astar[ current ] == self.bot.last_next_wp && self.bot.astar[ current - 1 ] == self.bot.last_second_next_wp &&
		self botHasShortApproach( level.waypoints[ self.bot.astar[ current - 1 ] ].origin ) )
	{
		current = self removeAStar();
	}
	
	if ( current >= 0 )
	{
		// Keep the detour whenever a direct approach is obstructed.
		if ( distancesquared( self.origin, level.waypoints[ self.bot.astar[ current ] ].origin ) < distancesquared( self.origin, goal ) ||
			!self botHasShortApproach( goal ) )
		{
			while ( current >= 0 )
			{
				self.bot.next_wp = self.bot.astar[ current ];
				self.bot.second_next_wp = -1;
				
				if ( current > 0 )
				{
					self.bot.second_next_wp = self.bot.astar[ current - 1 ];
				}
				
				self notify( "new_static_waypoint" );
				
				self movetowards( level.waypoints[ self.bot.next_wp ].origin );
				self.bot.last_next_wp = self.bot.next_wp;
				self.bot.last_second_next_wp = self.bot.second_next_wp;
				
				current = self removeAStar();
			}
		}
	}
	
	self.bot.next_wp = -1;
	self.bot.second_next_wp = -1;
	self notify( "finished_static_waypoints" );
	
	if ( distancesquared( self.origin, goal ) > dist )
	{
		self.bot.last_next_wp = -1;
		self.bot.last_second_next_wp = -1;
		self movetowards( goal ); // any better way??
	}
	
	self notify( "finished_goal" );
	
	wait 1;
	
	if ( distancesquared( self.origin, goal ) > dist )
	{
		self notify( "bad_path_internal" );
	}
}

// Some short ridges pass the horizontal hull sweep but slide the player
// off when walked. Use a single normal jump on an authored directed link.
// A blocked takeoff falls back to the usual mantle and route recovery.
botRouteJump( goal, start )
{
	if ( self.bot.prone_route || self.bot.climbing || self.bot.isfrozen || self.bot.stop_move ||
		self isonladder() || self ismantling() || self isusingremote() || self inLastStand() )
		return false;
	if ( self getstance() != "stand" )
	{
		self stand();
		return false;
	}
	if ( !self isonground() || self.bot.mantle_active_until > gettime() )
		return false;
	gap = goal - self.origin;
	if ( abs( gap[ 2 ] ) > 50 || distancesquared2D( goal, self.origin ) > start.jump_range * start.jump_range )
		return false;
	dir = vectornormalize( ( gap[ 0 ], gap[ 1 ], 0 ) );
	if ( vectordot( dir, self getvelocity() ) < 65 && ( gap[ 2 ] < 12 || lengthsquared( gap ) > 82 * 82 ) )
		return false;
	top = self.origin + ( 0, 0, 34 );
	if ( distancesquared( top, playerphysicstrace( self.origin, top, false, self ) ) > 6 * 6 )
		return false;
	if ( !bullettracepassed( top + ( 0, 0, 45 ), goal + ( 0, 0, 68 ), false, self ) )
		return false;
	self thread jump();
	self BotAiWrite( "movement", "route_jump", "start", "from=" + self.bot.last_next_wp + ",to=" + self.bot.next_wp );
	return true;
}

/*
	Will move towards the given goal. Will try to not get stuck by crouching, then jumping and then strafing around objects.
*/
movetowards( goal )
{
	if ( !isdefined( goal ) )
	{
		return;
	}
	
	self.bot.towards_goal = goal;

	// Use a tighter approach on short corners and ladder entries. At sprint
	// speed the usual tolerance can skip almost an entire stair landing.
	precision = false;
	if ( self.bot.next_wp >= 0 && self.bot.second_next_wp >= 0 )
	{
		after = level.waypoints[ self.bot.second_next_wp ].origin;
		precision = distancesquared( goal, after ) < 96 * 96 || abs( after[ 2 ] - goal[ 2 ] ) > 38 ||
			level.waypoints[ self.bot.next_wp ].type == "climb" ||
			isdefined( level.waypoints[ self.bot.next_wp ].jump_landing );
	}

	launch = undefined;
	if ( self.bot.next_wp >= 0 && self.bot.last_next_wp >= 0 && isdefined( level.waypoints[ self.bot.last_next_wp ].jump_landing ) )
	{
		prev = level.waypoints[ self.bot.last_next_wp ];
		if ( distancesquared( prev.jump_landing, goal ) <= 4 && distancesquared( prev.origin, self.origin ) < 64 * 64 )
			launch = prev;
	}

	lastOri = self.origin;
	stucks = 0;
	timeslow = 0;
	time = 0;
	
	if ( self.bot.issprinting )
	{
		tempGoalDist = level.bots_goaldistance * 2;
	}
	else
	{
		tempGoalDist = level.bots_goaldistance;
	}

	// A waypoint can be closer than the normal completion radius while a thin
	// wall still separates it from the bot. Keep that segment active until the
	// mantle detector confirms that the direct path is clear.
	precisionDist = 19 * 19;
	if ( self.bot.edge_map == "mp_bo2yemen" && onNarrowWalk( goal ) )
	{
		precision = true;
		precisionDist = 10 * 10;
	}
	if ( self.bot.next_wp >= 0 && isdefined( level.waypoints[ self.bot.next_wp ].bw_corner ) )
	{
		precision = true;
		precisionDist = 10 * 10;
	}
	if ( precision )
		tempGoalDist = precisionDist;
	progress = gettime();
	closest = distance( self.origin, goal );
	// Give a planned takeoff a chance before a low step triggers the
	// independent mantle alignment. Normal recovery takes over on timeout.
	jumpUntil = 0;
	if ( isdefined( launch ) )
	{
		self stand();
		tempGoalDist = 19 * 19;
		precision = true;
	}
	mantleBlocking = !isdefined( launch ) && self botTryMantleNavigation( goal );

	while ( distancesquared( self.origin, goal ) > tempGoalDist || mantleBlocking )
	{
		self botSetMoveTo( goal );
		if ( isdefined( launch ) )
		{
			if ( time > 900 )
				launch = undefined;
			else if ( self botRouteJump( goal, launch ) )
			{
				jumpUntil = time + 630;
				launch = undefined;
			}
		}

		if ( time > 3000 )
		{
			time = 0;
			
			if ( distancesquared( self.origin, lastOri ) < 32 * 32 && !mantleBlocking )
			{
				// Breakable glass already has an aligned interaction. A
				// teammate in a doorway is not a reason to swing a knife.
				stucks++;
				sideStep = self botFindUnblockStep( goal, stucks );
				self BotNotifyBotEvent( "stuck" );
				if ( !isdefined( sideStep ) )
				{
					self botMarkNavigationFailure( goal, "no_footing" );
					return;
				}

				self.bot.wantsprint = false;
				until = gettime() + randomintrange( 355, 635 );
				while ( gettime() < until && distancesquared2D( self.origin, sideStep ) > 20 * 20 )
				{
					self botSetMoveTo( sideStep );
					wait 0.05;
				}

				if ( !self.bot.prone_route )
				{
					self stand();
				}
				
				self.bot.last_next_wp = -1;
				self.bot.last_second_next_wp = -1;
			}
			
			lastOri = self.origin;
		}
		else if ( timeslow > 0 && timeslow <= 2000 && ( timeslow % 1000 ) == 0 )
		{
			if ( !self.bot.prone_route )
			{
				self thread doMantle( goal );
			}
		}
		else if ( time == 2000 )
		{
			if ( distancesquared( self.origin, lastOri ) < 32 * 32 && !self.bot.prone_route )
			{
				self crouch();
			}
		}
		else if ( time == 1750 )
		{
			if ( distancesquared( self.origin, lastOri ) < 32 * 32 )
			{
				// check if directly above or below
				if ( abs( goal[ 2 ] - self.origin[ 2 ] ) > 64 && getConeDot( goal + ( 1, 1, 0 ), self.origin + ( -1, -1, 0 ), vectortoangles( ( goal[ 0 ], goal[ 1 ], self.origin[ 2 ] ) - self.origin ) ) < 0.64 && distancesquared2D( self.origin, goal ) < 32 * 32 )
				{
					stucks = 2;
				}
			}
		}
		
		wait 0.05;
		time += 50;
		
		if ( lengthsquared( self getvelocity() ) < 1000 )
		{
			timeslow += 50;
		}
		else
		{
			timeslow = 0;
		}
		
		if ( self.bot.issprinting )
		{
			tempGoalDist = level.bots_goaldistance * 2;
		}
		else
		{
			tempGoalDist = level.bots_goaldistance;
		}

		if ( precision )
			tempGoalDist = precisionDist;

		currentDistance = distance( self.origin, goal );
		if ( currentDistance < closest - 17 || self ismantling() || self isonladder() )
		{
			progress = gettime();
			closest = currentDistance;
		}
		else if ( gettime() - progress > 3950 && !self.bot.isfrozen && !self.bot.stop_move )
		{
			self botMarkNavigationFailure( goal, "no_progress" );
			return;
		}

		mantleBlocking = !isdefined( launch ) && time >= jumpUntil && self botTryMantleNavigation( goal );

		if ( stucks >= 2 )
		{
			self botMarkNavigationFailure( goal, "movement_stuck" );
			return;
		}
	}
	
	self.bot.towards_goal = undefined;
	self notify( "completed_move_to" );
}

/*
	Bots do the mantle
*/
doMantle( goal )
{
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "kill_goal" );

	if ( self.bot.edge_map == "mp_bo2yemen" && onNarrowWalk( self.origin ) )
		return;
	if ( isdefined( goal ) && self botTryMantleNavigation( goal ) )
	{
		return;
	}

	// Fallback for unusual collision that cannot be classified as a clean low
	// ledge. Face the actual route goal before using the legacy double tap.
	if ( isdefined( goal ) )
	{
		self.bot.mantle_goal = goal;
		self.bot.mantle_aim_pos = goal + ( 0, 0, self getplayerviewheight() );
		self.bot.mantle_active_until = gettime() + 650;
		wait 0.1;
	}

	self jump();
	wait 0.35;
	if ( self isonground() && !self ismantling() && !self isonladder() && lengthsquared( self getvelocity() ) < 75 * 75 )
		self jump();
}

// Back out before choosing a new entry. Only actual failed movement
// triggers this, never waiting on a flag, defending, or using equipment.
botRecoverFooting()
{
	origin = self.bot.recovery_origin;
	self.bot.recovery_origin = undefined;
	if ( self.bot.nav_failed_until <= gettime() || distancesquared( self.origin, origin ) > 45 * 45 ||
		!isdefined( self.bot.nav_failed_pos ) || self.bot.climbing || self.bot.prone_route ||
		self isPlanting() || self isDefusing() || self inLastStand() )
		return;

	point = self botFindUnblockStep( self.bot.nav_failed_pos, 2 );
	if ( !isdefined( point ) )
		return;

	self.bot.wantsprint = false;
	self.bot.recovery_until = gettime() + randomintrange( 460, 690 );
	while ( gettime() < self.bot.recovery_until && distancesquared2D( self.origin, point ) > 14 * 14 )
	{
		if ( self.bot.isfrozen || self.bot.stop_move || self isusingremote() || self isonladder() ||
			self isPlanting() || self isDefusing() || self ismantling() || level.gameended )
			break;
		self botSetMoveTo( point );
		wait 0.05;
	}
	self.bot.recovery_until = 0;
	self BotAiWrite( "movement", "unstick", "backout", "distance=" + int( distance( origin, self.origin ) ) );
}

// Try the side of the blocked route with room for the player's hull.
// The farthest clear ray can point through a gap or off a roof. Reject
// those and crowded landings before choosing a short step or backing up.
botFindUnblockStep( goal, attempt )
{
	// On Creek a player can be wedged between two props with the feet
	// slightly off the floor. A measured diagonal is the only free exit.
	if ( self.bot.edge_map == "mp_creek" && distancesquared( self.origin, ( -4116, 6465, 153 ) ) < 32 * 32 &&
		!self isonladder() && !self ismantling() && lengthsquared( self getvelocity() ) < 55 * 55 )
		return ( -4040, 6395, 163 );
	if ( !self isonground() || self isonladder() || self ismantling() )
		return undefined;

	from = self.origin + ( 0, 0, 16 );
	heading = vectortoangles( goal - self.origin );
	best = undefined;
	bestScore = -999;
	stride = 75 + attempt * 19;
	bias = randomintrange( -9, 10 );
	// The quick seven-way sweep can miss the only usable diagonal in a
	// narrow corner. A failed route merits a finer sweep in world space.
	samples = 7;
	blocked = vectornormalize( goal - self.origin );
	if ( attempt >= 2 )
		samples = 24;
	for ( i = 0; i < samples; i++ )
	{
		yaw = heading[ 1 ] + ( i + 1 ) * 45 + bias;
		if ( samples == 24 )
			yaw = i * 15;
		dir = anglestoforward( ( 0, yaw, 0 ) );
		dest = playerphysicstrace( from, from + dir * stride, false, self );
		length = distance( from, dest );
		if ( length < 35 )
			continue;

		mid = from + ( dest - from ) * 0.5;
		floor = bullettrace( dest, dest - ( 0, 0, 68 ), false, self );
		bottom = floor[ "position" ];
		if ( floor[ "fraction" ] >= 1 || floor[ "normal" ][ 2 ] < 0.69 || bottom[ 2 ] < self.origin[ 2 ] - 30 )
			continue;
		if ( bullettracepassed( mid, mid - ( 0, 0, 52 ), false, self ) || self botStrafePositionOccupied( bottom ) )
			continue;
		if ( self.bot.edge_map != "" && self botStepIsRisky( bottom ) )
			continue;

		score = length + randomint( 18 );
		if ( samples == 24 )
			score -= 35 * vectordot( dir, blocked );
		else if ( i == 1 || i == 5 )
			score += 17;
		if ( bullettracepassed( bottom + ( 0, 0, 27 ), goal + ( 0, 0, 27 ), false, self ) )
			score += 23;
		if ( score > bestScore )
		{
			best = bottom;
			bestScore = score;
		}
	}
	return best;
}

/*
	Bot will hold breath if true or not
*/
holdbreath( what )
{
	if ( what )
	{
		self BotBuiltinBotAction( "+holdbreath" );
	}
	else
	{
		self BotBuiltinBotAction( "-holdbreath" );
	}
}

/*
	Bot will sprint.
*/
sprint()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_sprint" );
	self endon( "bot_sprint" );
	
	self BotBuiltinBotAction( "+sprint" );
	wait 0.05;
	self BotBuiltinBotAction( "-sprint" );
}

/*
	Performs melee target
*/
do_knife_target( target )
{
	self endon( "death" );
	self endon( "disconnect" );
	self endon( "bot_knife" );
	
	if ( !getdvarint( "aim_automelee_enabled" ) || !self isonground() || self getstance() == "prone" || self inLastStand() )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	if ( !isdefined( target ) || !isplayer( target ) )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	dist = distance( target.origin, self.origin );
	
	if ( !self _hasperk( "specialty_extendedmelee" ) && dist > getdvarfloat( "aim_automelee_range" ) )
	{
		self.bot.knifing_target = undefined;
		self BotBuiltinBotMeleeParams( 0, 0 );
		return;
	}
	
	self.bot.knifing_target = target;
	
	angles = vectortoangles( target.origin - self.origin );
	self BotBuiltinBotMeleeParams( angles[ 1 ], dist );
	
	wait 1;
	
	self.bot.knifing_target = undefined;
	self BotBuiltinBotMeleeParams( 0, 0 );
}

/*
	Bot will knife.
*/
knife( target )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_knife" );
	self endon( "bot_knife" );
	targetId = -1;

	if ( isdefined( target ) )
	{
		targetId = target getentitynumber();
	}

	self BotAiWrite( "combat", "melee", "start", "target=" + targetId );

	self thread do_knife_target( target );
	
	self.bot.isknifing = true;
	self.bot.isknifingafter = true;
	
	self BotBuiltinBotAction( "+melee" );
	wait 0.05;
	self BotBuiltinBotAction( "-melee" );
	
	self.bot.isknifing = false;
	
	wait 1;
	
	self.bot.isknifingafter = false;
}

/*
	Bot will reload.
*/
reload()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_reload" );
	self endon( "bot_reload" );
	self BotAiWrite( "combat", "reload", "requested", self getcurrentweapon() );

	self BotBuiltinBotAction( "+reload" );
	wait 0.05;
	self BotBuiltinBotAction( "-reload" );
}

/*
	Bot will hold the frag button for a time
*/
frag( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_frag" );
	self endon( "bot_frag" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+frag" );
	self.bot.isfragging = true;
	self.bot.isfraggingafter = true;
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-frag" );
	self.bot.isfragging = false;
	self.bot.grenade_aim_pos = undefined;
	self.bot.grenade_aim_nade = undefined;
	
	wait 1.25;
	self.bot.isfraggingafter = false;
}

/*
	Bot will hold the 'smoke' button for a time.
*/
smoke( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_smoke" );
	self endon( "bot_smoke" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+smoke" );
	self.bot.issmoking = true;
	self.bot.issmokingafter = true;
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-smoke" );
	self.bot.issmoking = false;
	self.bot.grenade_aim_pos = undefined;
	self.bot.grenade_aim_nade = undefined;
	
	wait 1.25;
	self.bot.issmokingafter = false;
}

/*
	Bot will press use for a time.
*/
use( time, hold )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_use" );
	self endon( "bot_use" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+activate" );
	
	if ( isdefined( hold ) )
	{
		until = gettime() + int( time * 1000 );
		while ( hold.active && gettime() < until )
			wait 0.05;
	}
	else if ( time )
		wait time;

	self BotBuiltinBotAction( "-activate" );
}

/*
	Bot will fire if true or not.
*/
fire( what )
{
	self notify( "bot_fire" );
	
	if ( what )
	{
		self BotBuiltinBotAction( "+fire" );
	}
	else
	{
		self BotBuiltinBotAction( "-fire" );
	}
}

/*
	Bot will fire for a time.
*/
pressFire( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_fire" );
	self endon( "bot_fire" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+fire" );
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-fire" );
}

/*
	Bot will ads if true or not.
*/
ads( what )
{
	self notify( "bot_ads" );
	
	if ( what )
	{
		self BotBuiltinBotAction( "+ads" );
	}
	else
	{
		self BotBuiltinBotAction( "-ads" );
	}
}

/*
	Bot will press ADS for a time.
*/
pressADS( time )
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_ads" );
	self endon( "bot_ads" );
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	self BotBuiltinBotAction( "+ads" );
	
	if ( time )
	{
		wait time;
	}
	
	self BotBuiltinBotAction( "-ads" );
}

/*
	Bot will jump.
*/
jump()
{
	self endon( "death" );
	self endon( "disconnect" );
	self notify( "bot_jump" );
	self endon( "bot_jump" );
	
	if ( self isusingremote() || self.bot.prone_route )
	{
		return;
	}
	
	if ( self getstance() != "stand" )
	{
		self stand();
		wait 1;
	}
	
	self BotBuiltinBotAction( "+gostand" );
	wait 0.05;
	self BotBuiltinBotAction( "-gostand" );
}

/*
	Bot will stand.
*/
stand()
{
	if ( self isusingremote() )
	{
		return;
	}
	
	self BotBuiltinBotAction( "-gocrouch" );
	self BotBuiltinBotAction( "-goprone" );
}

/*
	Bot will crouch.
*/
crouch()
{
	if ( self isusingremote() )
	{
		return;
	}
	
	self BotBuiltinBotAction( "+gocrouch" );
	self BotBuiltinBotAction( "-goprone" );
}

/*
	Bot will prone.
*/
prone()
{
	if ( self isusingremote() || self.hasriotshieldequipped )
	{
		return;
	}
	
	self BotBuiltinBotAction( "-gocrouch" );
	self BotBuiltinBotAction( "+goprone" );
}

/*
	Bot will move towards here
*/
botSetMoveTo( where )
{
	self.bot.moveto = where;
}

/*
	Gets the camera offset for thirdperson
*/
botGetThirdPersonOffset( angles )
{
	offset = ( 0, 0, 0 );
	
	if ( getdvarint( "camera_thirdPerson" ) )
	{
		offset = getdvarvector( "camera_thirdPersonOffset" );
		
		if ( self playerads() >= 1 )
		{
			curweap = self getcurrentweapon();
			
			if ( ( issubstr( curweap, "thermal_" ) || weaponclass( curweap ) == "sniper" ) && !issubstr( curweap, "acog_" ) )
			{
				offset = ( 0, 0, 0 );
			}
			else
			{
				offset = getdvarvector( "camera_thirdPersonOffsetAds" );
			}
		}
		
		// rotate about x             // y cos xangle - z sin xangle                                  // y sin xangle + z cos xangle
		offset = ( offset[ 0 ], offset[ 1 ] * cos( angles[ 2 ] ) - offset[ 2 ] * sin( angles[ 2 ] ), offset[ 1 ] * sin( angles[ 2 ] ) + offset[ 2 ] * cos( angles[ 2 ] ) );
		
		// rotate about y
		offset = ( offset[ 0 ] * cos( angles[ 0 ] ) + offset[ 2 ] * sin( angles[ 0 ] ), offset[ 1 ], ( 0 - offset[ 0 ] ) * sin( angles[ 0 ] ) + offset[ 2 ] * cos( angles[ 0 ] ) );
		
		// rotate about z
		offset = ( offset[ 0 ] * cos( angles[ 1 ] ) - offset[ 1 ] * sin( angles[ 1 ] ), offset[ 0 ] * sin( angles[ 1 ] ) + offset[ 1 ] * cos( angles[ 1 ] ), offset[ 2 ] );
	}
	
	return offset;
}

/*
	Measures a remote killstreak platform per bot. Keeping this state on the bot
	avoids several aim threads overwriting a shared plane lastOrigin value.
*/
botGetRemotePlatformVelocity( platform )
{
	now = gettime();

	if ( !isdefined( platform ) )
	{
		return ( 0, 0, 0 );
	}

	if ( !isdefined( self.bot.remote_platform ) || self.bot.remote_platform != platform || !isdefined( self.bot.remote_platform_origin ) )
	{
		self.bot.remote_platform = platform;
		self.bot.remote_platform_origin = platform.origin;
		self.bot.remote_platform_time = now;
		self.bot.remote_platform_velocity = ( 0, 0, 0 );
		return self.bot.remote_platform_velocity;
	}

	elapsed = now - self.bot.remote_platform_time;

	if ( elapsed <= 0 )
	{
		return self.bot.remote_platform_velocity;
	}

	if ( elapsed > 500 )
	{
		self.bot.remote_platform_velocity = ( 0, 0, 0 );
	}
	else
	{
		measuredVelocity = ( platform.origin - self.bot.remote_platform_origin ) * ( 1000.0 / elapsed );
		self.bot.remote_platform_velocity += ( measuredVelocity - self.bot.remote_platform_velocity ) * 0.4;
	}

	self.bot.remote_platform_origin = platform.origin;
	self.bot.remote_platform_time = now;

	return self.bot.remote_platform_velocity;
}

/*
	Bots will look at the pos
*/
bot_lookat( pos, time, vel, doAimPredict )
{
	self notify( "bots_aim_overlap" );
	self endon( "bots_aim_overlap" );
	self endon( "disconnect" );
	self endon( "death" );
	self endon( "spawned_player" );
	level endon ( "game_ended" );
	
	if ( level.gameended || !gameflag( "prematch_done" ) || self.bot.isfrozen || !getdvarint( "bots_play_aim" ) )
	{
		return;
	}
	
	if ( !isdefined( pos ) )
	{
		return;
	}
	
	if ( !isdefined( doAimPredict ) )
	{
		doAimPredict = false;
	}
	
	if ( !isdefined( time ) )
	{
		time = 0.05;
	}
	
	if ( !isdefined( vel ) )
	{
		vel = ( 0, 0, 0 );
	}
	
	steps = int( time * 20 );
	
	if ( steps < 1 )
	{
		steps = 1;
	}
	
	myAngle = self getplayerangles();
	
	myEye = self geteye(); // get our eye pos
	myEye += self botGetThirdPersonOffset( myAngle ); // account for third person
	
	if ( doAimPredict )
	{
		aimHorizon = 0.05 * ( steps - 1 );
		curweap = self getcurrentweapon();
		isAc130Weapon = ( curweap == "ac130_105mm_mp" || curweap == "ac130_40mm_mp" || curweap == "ac130_25mm_mp" );

		if ( isAc130Weapon && isdefined( level.ac130 ) && isdefined( level.ac130.planemodel ) )
		{
			platformVelocity = self botGetRemotePlatformVelocity( level.ac130.planemodel );
			myEye += platformVelocity * aimHorizon;

			projectileSpeed = 10000;

			if ( curweap == "ac130_105mm_mp" )
			{
				projectileSpeed = 3000;
			}
			else if ( curweap == "ac130_40mm_mp" )
			{
				projectileSpeed = 5000;
			}

			if ( lengthsquared( vel ) > 400 * 400 )
			{
				vel = vectornormalize( vel ) * 400;
			}

			flightTime = distance( myEye, pos ) / projectileSpeed;

			if ( flightTime > 2.5 )
			{
				flightTime = 2.5;
			}

			leadAccuracy = 0.6 + self.pers[ "bots" ][ "skill" ][ "base" ] * 0.055;
			pos += vel * ( aimHorizon + flightTime * leadAccuracy );
		}
		else if ( curweap == "heli_remote_mp" && isdefined( level.chopper ) )
		{
			platformVelocity = self botGetRemotePlatformVelocity( level.chopper );
			myEye += platformVelocity * aimHorizon;
			pos += vel * aimHorizon;
		}
		else
		{
			myEye += ( self getvelocity() * 0.05 ) * ( steps - 1 ); // account for our velocity
			pos += ( vel * 0.05 ) * ( steps - 1 ); // add the velocity vector
		}
	}
	
	angles = vectortoangles( ( pos - myEye ) - anglestoforward( myAngle ) );
	
	X = angleclamp180( angles[ 0 ] - myAngle[ 0 ] );
	Y = angleclamp180( angles[ 1 ] - myAngle[ 1 ] );

	skill = self.pers[ "bots" ][ "skill" ][ "base" ];
	response = ( 0.28 + skill * 0.045 ) * self.pers[ "bots" ][ "human_aim" ].response_scale;

	if ( response > 0.66 )
	{
		response = 0.66;
	}
	else if ( response < 0.24 )
	{
		response = 0.24;
	}

	desiredX = X / steps;
	desiredY = Y / steps;
	previousVelocity = self.bot.aim_angle_velocity;
	stepX = previousVelocity[ 0 ] + ( desiredX - previousVelocity[ 0 ] ) * response;
	stepY = previousVelocity[ 1 ] + ( desiredY - previousVelocity[ 1 ] ) * response;
	maxStep = ( 300 + skill * 45 ) * self.pers[ "bots" ][ "human_aim" ].turn_scale * 0.05;

	if ( abs( stepX ) > maxStep )
	{
		stepX = maxStep;

		if ( X < 0 )
		{
			stepX = 0 - stepX;
		}
	}

	if ( abs( stepY ) > maxStep )
	{
		stepY = maxStep;

		if ( Y < 0 )
		{
			stepY = 0 - stepY;
		}
	}

	if ( stepX * X < 0 )
	{
		stepX = desiredX * response;
	}

	if ( abs( stepX ) > abs( X ) )
	{
		stepX = X;
	}

	if ( stepY * Y < 0 )
	{
		stepY = desiredY * response;
	}

	if ( abs( stepY ) > abs( Y ) )
	{
		stepY = Y;
		// A small, single horizontal overshoot on fast flicks. The next frame
		// has a reversed error and corrects naturally through the velocity filter.
		if ( doAimPredict && isdefined( self.bot.target ) && self.bot.target.trace_time &&
			abs( previousVelocity[ 1 ] ) > 4 && abs( Y ) > 0.15 && !self isusingremote() &&
			self.pers[ "bots" ][ "human_aim" ].name == "flick_corrector" && !isdefined( self.bot.target.flick_corrected ) )
		{
			self.bot.target.flick_corrected = true;
			tail = self.pers[ "bots" ][ "human_aim" ].flick_tail;
			if ( Y < 0 )
				tail = 0 - tail;
			stepY += tail;
		}
	}

	self.bot.aim_angle_velocity = ( stepX, stepY, 0 );
	myAngle = ( angleclamp180( myAngle[ 0 ] + stepX ), angleclamp180( myAngle[ 1 ] + stepY ), 0 );
	self BotBuiltinBotAngles( myAngle );
	wait 0.05;
}
