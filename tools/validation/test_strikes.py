"""Static contract checks. The LAN probes exercise the actual GSC VM."""
from collections import Counter
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import build

STRIKES = (ROOT / "scripts/mp/bw_strikes.gsc").read_text(encoding="ascii")
MODULES = {p.name: p.read_text(encoding="ascii")
           for p in (ROOT / "maps/mp/bots").glob("_bw_*.gsc")}
ALL = "\n".join([STRIKES, *MODULES.values()])
REGISTRY = re.compile(
    r'register\( "(\w+)", "(\w+)", (\d+), "([^"]+)", "([^"]+)", "(\w*)"(?:, ::(\w+))? \);')
ASSAULT = {
    "uav": 3, "airdrop": 4, "ims": 5, "predator": 5, "sentry": 5, "precision": 6,
    "heli": 7, "strafe": 9, "overwatch": 9, "reaper": 9, "assaultdrone": 10,
    "ac130": 12, "pave": 12, "jugger": 15, "osprey": 17,
    "harrier": 7, "chopper": 11, "nuke": 25,
    "rcxd": 3, "hunter": 4, "napalm": 5, "hellstorm": 6, "valkyrie": 7,
    "deathmachine": 8, "dragonfire": 8, "warmachine": 9, "stealthhelo": 10,
    "dogs": 11, "gunship": 13, "swarm": 18,
}
SUPPORT = {
    "radar": 4, "counter": 5, "vest": 5, "trap": 5, "sam": 8, "recon": 10,
    "advanced": 12, "remote": 12, "bomber": 14, "emp": 18, "reconarmor": 18,
    "escort": 18, "moab": 25, "emergency": 8, "guardian": 7, "mortar": 8,
}


class StrikeTests(unittest.TestCase):
    def test_charges_own_one_spatial_cue_and_guided_effects_remain_separate(self):
        field = MODULES["_bw_field.gsc"]
        guided = MODULES["_bw_guided.gsc"]
        operations = MODULES["_bw_operations.gsc"]
        remote = MODULES["_bw_remote.gsc"]
        cue = field.split("\nchargeEffect( origin, source )", 1)[1].split("\nblast( owner,", 1)[0]
        self.assertEqual(cue.count("playsoundinspace( cue, origin )"), 1)
        self.assertIn('level.chopper_fx["explode"]["large"]', cue)
        self.assertIn("playfx( level.mortareffect, origin )", cue)
        self.assertIn('kind != "napalm"', cue)
        self.assertIn('kind == "mortar" && isdefined( level.mortareffect )', cue)
        for key, name in (("car", "small_vehicle_explosion"), ("charge", "grenadeexp_default"),
                          ("drone", "clusterbomb_exp")):
            self.assertIn(f'level.bw_{key}Burst = loadfx( "explosions/{name}" );', field)
            self.assertEqual(cue.count(f"playfx( level.bw_{key}Burst,"), 1)
        self.assertIn("if ( isdefined( effect ) )\n\t\tplayfx( effect, origin );\n\telse\n"
                      "\t\tchargeEffect( origin, source );", field)
        self.assertEqual(guided.count('playsoundinspace( "exp_airstrike_bomb", spot )'), 1)
        self.assertIn('"remotemissile_projectile_mp", level.mortareffect', guided)
        self.assertNotIn('playsound( "exp_airstrike_bomb" )', operations)
        self.assertNotIn('unit playsound( "sentry_explode" )', remote)
        self.assertNotIn('self playsound( "sentry_explode" );\n\t\tblast(', field)

    def test_supply_access_rechecks_cover_and_fires_only_one_charge(self):
        field = MODULES["_bw_field.gsc"]
        hold = field.split("\nholdingCrate( crate )", 1)[1].split("\ncollect()", 1)[0]
        for rule in ("distancesquared( self.origin, crate.origin ) > 8100", "self usebuttonpressed()",
                     "self canTake( crate )",
                     "handle = crate.origin + (0,0,18)", "eye = self geteye()",
                     "bullettracepassed( eye, handle, false, crate ) &&",
                     "bullettracepassed( handle, eye, false, crate )"):
            self.assertIn(rule, hold)
        access = field.split("\ncollect()", 1)[1].split("\ngrant( player )", 1)[0]
        check = "if ( !isdefined( player ) || !player holdingCrate( self ) )"
        self.assertEqual(access.count(check), 2)
        self.assertLess(access.index(check), access.index("need = 7;"))
        self.assertLess(access.rindex("wait 0.1;"), access.rindex(check))
        self.assertLess(access.rindex(check), access.index("if ( i < need )"))
        self.assertLess(access.index("if ( i < need )"), access.index("self grant( player )"))
        grant = field.split("\ngrant( player )", 1)[1].split("\n}", 1)[0]
        self.assertEqual(grant.count("blast( self.owner,"), 1)
        self.assertIn('if ( id != "vest" )\n\t\tself dispose( false );', grant)
        self.assertEqual(grant.count("dispose("), 1)
        hits = field.split("\nhits()", 1)[1].split("\ndispose(", 1)[0]
        self.assertIn("self dispose( true );", hits)

    def test_operator_reticle_uses_the_mounted_camera_art_and_bound_keys(self):
        remote = MODULES["_bw_remote.gsc"]
        panel = remote.split("\ninterface( s )", 1)[1].split("\nconfirmMark( s )", 1)[0]
        self.assertIn("setupSight();", remote)
        for material in ("missilecam_reticle", "ac130_overlay_25mm"):
            self.assertIn(f'precacheshader( "{material}" );', remote)
            self.assertIn(f'lens setshader( "{material}",', panel)
        self.assertNotIn('setshader( "white"', panel)
        self.assertNotIn("self line(", panel)
        self.assertIn('lens = self piece( s, 0, 0, "middle" );', panel)
        self.assertIn('shadow = self piece( s, 0.55, 0.55, "middle" );', panel)
        self.assertIn("shadow.sort = 4;", panel)
        self.assertIn("shadow.color = ( 0, 0, 0 );", panel)
        self.assertIn("lens.alpha = 1;", panel)
        self.assertIn('shadow setshader( "ac130_overlay_25mm", 352, 264 );', panel)
        self.assertNotIn('shadow setshader( "missilecam_reticle"', panel)
        self.assertIn("foreach ( h in s.hud )", remote)
        self.assertIn("s.hud[s.hud.size] = hud;", remote)
        self.assertIn("key settext( keys[i] );", panel)
        self.assertIn("s.status setvalue( s.rockets );", panel)
        self.assertIn("s.status setvalue( s.reserve );", panel)
        self.assertIn("s.timer = timer;", panel)
        self.assertIn("self thermalvisionon();", panel)
        release = remote.split("\nrelease( s )", 1)[1].split("\ncontrol( s )", 1)[0]
        self.assertLess(release.index("player thermalvisionoff();"), release.index("player unlink();"))
        for key in ("SPLIT", "DETONATE", "MARK", "FIRE", "BOOST", "ROCKETS", "MOVE", "EXIT", "RESERVE"):
            self.assertIn(f'precachestring( &"BW_PILOT_{key}" );', remote)
            self.assertIn(f'&"BW_PILOT_{key}"', panel)

    def test_gunship_round_leaves_the_rack_once_and_follows_a_fixed_ray(self):
        remote = MODULES["_bw_remote.gsc"]
        fly = remote.split("\nfly( s, now )", 1)[1].split("\ndrive( s, now )", 1)[0]
        launch, flight = fly.split("\nsalvo( bird, direction )", 1)
        self.assertIn("s.camera.origin = s.eye;", launch)
        self.assertNotIn("s.camera moveto", launch)
        for term in ('!s.keys["alt"] && !s.altPressed', '!s.rockets', 's.nextRocket > now',
                     'look[2] > -0.07', 'trace["surfacetype"] == "sky"',
                     'bird gettagorigin( "tag_store_r_2" )',
                     'bullettracepassed( rack, rack + direction * 64, false, bird )',
                     'rocket.lifeId = bird.lifeId;', 'rocket.bw_type = "gunship";',
                     'rocket.owner = s.user;', 'rocket.team = bird.team;'):
            self.assertIn(term, launch)
        self.assertEqual(launch.count("s.rockets--;"), 1)
        self.assertLess(launch.index("rocket thread salvo("), launch.index("s.rockets--;"))
        self.assertNotIn("fireweapon(", fly.lower())
        self.assertNotIn("missile_settarget", fly.lower())
        self.assertNotIn("s.heading", flight)
        self.assertIn("hit = bullettrace( pos, pos + direction * 150, true, skip );", flight)
        self.assertIn("wait 0.05;", flight)
        self.assertIn("playfxontag( level.bw_rocketTrail,", flight)
        self.assertIn('hit["surfacetype"] != "sky"', flight)
        self.assertIn('hit["fraction"] == 1', flight)
        self.assertGreaterEqual(flight.count("::hasOwner( self )"), 2)
        self.assertEqual(flight.count("::blast("), 1)
        self.assertIn('self delete();', flight)

    def test_drone_confirms_only_an_accepted_hit_with_a_fixed_reticle(self):
        remote = MODULES["_bw_remote.gsc"]
        confirm = remote.split("\nconfirmMark( s )", 1)[1].split("\nactive( s )", 1)[0]
        self.assertIn('precacheshader( "remotemissile_target_hostile" )', remote)
        self.assertIn("s.confirmation = s.user piece(", confirm)
        self.assertIn("hud fadeovertime(", confirm)
        self.assertNotIn("settargetent", confirm.lower())
        hit = remote.split('cast = bullettrace( eye, eye + forward * 2100, true, unit );', 1)[1]
        self.assertLess(hit.index("specialty_coldblooded"), hit.index("confirmMark("))
        self.assertLess(hit.index("target.bw_mark ="), hit.index("confirmMark("))
        self.assertEqual(remote.count('thread confirmMark( s )'), 1)

    def test_remote_exit_preserves_the_archived_view_socket_per_slot(self):
        remote = MODULES["_bw_remote.gsc"]
        self.assertIn("slot = self getentitynumber();", remote)
        self.assertIn("session.camera = level.bw_viewSockets[slot];", remote)
        self.assertIn("level.bw_viewSockets[slot] = session.camera;", remote)
        self.assertIn("session.camera.origin = session.eye;", remote)
        self.assertEqual(remote.count("session.camera = spawn("), 1)
        self.assertIn("session.camera hide();", remote)
        self.assertIn("session.camera notsolid();", remote)
        self.assertIn("s.camera = undefined;", remote)
        self.assertNotIn(".camera delete();", remote)
        self.assertNotIn("bw_viewSockets[slot] delete();", remote)

    def test_rewards_are_unique_and_have_one_backend(self):
        groups = {}
        ids = []
        for source in [STRIKES, *MODULES.values()]:
            for key, group, cost, label, detail, native, action in REGISTRY.findall(source):
                groups.setdefault(group, {})[key] = int(cost)
                ids.append(key)
                self.assertNotEqual(bool(native), bool(action), key)
                if action:
                    self.assertRegex(source, rf"(?m)^{action}\( id \)")
                self.assertLessEqual(len(label), 24)
                self.assertLessEqual(len(detail), 40)
        self.assertEqual(groups, {"assault": ASSAULT, "support": SUPPORT})
        self.assertTrue(all(n == 1 for n in Counter(ids).values()))
        perks = re.findall(r'perk\( "(\w+)", "[^"]+" \);', STRIKES)
        self.assertEqual(len(set(perks)), len(perks))
        self.assertFalse(set(perks) & set(ids))
        self.assertGreaterEqual(len(perks), 8)
        self.assertNotIn("hardline", perks)

    def test_class_defaults_are_coherent(self):
        defaults = re.findall(r'return strtok\( "([a-z0-9_,]+)", "," \);', STRIKES)
        perks = re.findall(r'perk\( "(\w+)", "[^"]+" \);', STRIKES)
        self.assertGreaterEqual(len(defaults), 3)
        for group, raw in zip((ASSAULT, SUPPORT, perks), defaults[:3]):
            picks = raw.split(",")
            self.assertEqual(len(set(picks)), 3)
            self.assertTrue(set(picks).issubset(group))
            if isinstance(group, dict):
                self.assertEqual(len({group[k] for k in picks}), 3)

    def test_only_the_finished_match_camera_can_move(self):
        # Check all reward scripts, including future modules. No ability may
        # teleport a player, even if it uses an alternate spelling or spacing.
        room = MODULES["_bw_match.gsc"]
        moves = [line.strip() for line in ALL.splitlines() if re.search(r"\bsetorigin\s*\(", line, re.IGNORECASE)]
        expected = "self setorigin( ( origin[0], origin[1], height ) );"
        self.assertEqual(moves, [expected])
        self.assertEqual(room.count("quietView( room )"), 2)
        opener = room.split("\nopenRoom( room )\n", 1)[1].split("\n}", 1)[0]
        self.assertLess(opener.index('"bwl_active", 1'), opener.index("self thread quietView( room );"))
        camera = room.split("\nquietView( room )\n", 1)[1].split("\n}", 1)[0]
        before, movement = camera.split(expected)
        self.assertFalse(movement.strip())
        self.assertIn('level endon( "exitLevel_called" );', before)
        self.assertIn('self endon( "disconnect" );', before)
        self.assertIn("wait 0.4;", before)
        self.assertIn(
            'if ( !level.gameEnded || !level.intermission || !room.active || !isdefined( self.bwl_shown ) || '
            'self istestclient() || self.sessionstate != "intermission" ) return;',
            " ".join(before.split()),
        )
        self.assertNotIn("wait ", before.split("return;", 1)[1])
        self.assertIn("origin = self.origin;", before)

    def test_optional_modules_are_staged_and_reachable(self):
        for module in ("_bw_field", "_bw_intel", "_bw_air", "_bw_remote",
                       "_bw_hounds", "_bw_ordnance", "_bw_operations"):
            self.assertIn(f"maps/mp/bots/{module}.gsc", build.SOURCES)
            self.assertIn(f"{module}::setup();", STRIKES)
        self.assertIn('setdvar( "bots_pointstreak_chance", 100 )', STRIKES)
        self.assertIn("self BotStreakSpecialist()", STRIKES)
        self.assertIn('"harrier," + gunner + ",nuke"', STRIKES)
        self.assertIn("self.killstreaks = [];", STRIKES)
        # Promotion in the Classic lobby is the one existing exception.
        # Check the receiver, scope, keys and bot gate below.
        for forbidden in ("bw_arsenal_test", "bw_exercise",
                          'setdvar( "bots_streak_chance"', "tryusenuke(", "endgame("):
            self.assertNotIn(forbidden, ALL.lower())

    def test_no_player_data_writes_outside_bot_callsign_promotion(self):
        writes = re.compile(r"\bsetplayerdata\s*\(", re.I)
        self.assertNotRegex(STRIKES, writes)
        for name, module in MODULES.items():
            if name != "_bw_roster.gsc":
                self.assertNotRegex(module, writes, name)
        roster = MODULES["_bw_roster.gsc"]
        promotion = re.search(
            r"(?ms)^promotion\( oldRank, rank \)\s*\{\s*"
            r"if \( !self maps\\mp\\bots\\_bw_match::isMember\(\) \|\| rank <= oldRank \) return;"
            r"(.*?)^\}", roster)
        self.assertIsNotNone(promotion)
        self.assertNotRegex(roster[:promotion.start()] + roster[promotion.end():], writes)
        expected = ['self setplayerdata( "cardIcon", item );',
                    'self setplayerdata( "cardTitle", item );']
        self.assertEqual([s.strip() for s in promotion[1].splitlines() if writes.search(s)],
                         expected)
        self.assertRegex(MODULES["_bw_match.gsc"],
                         r"(?m)^isMember\(\)\s*\{\s*return self istestclient\(\) &&")

    def test_suit_preserves_unrelated_attachments_and_refreshes_weapon_masks(self):
        path = "_bw_armor.gsc"
        self.assertIn("maps/mp/bots/" + path, build.SOURCES)
        field = MODULES["_bw_field.gsc"]
        self.assertIn("_bw_armor::setup();", field)
        self.assertIn("_bw_armor::removeSuit();", field)
        self.assertIn("_bw_armor::removeSuit();", STRIKES)
        issue = field.split("\narmor( id )\n", 1)[1].split("\nheavy( id )\n", 1)[0]
        self.assertLess(issue.index('id == "vest"'), issue.index("_bw_armor::wear( id );"))
        self.assertLess(issue.index("_bw_armor::wear( id );"), issue.index("self giveweapon( primary );"))
        code = MODULES[path]
        self.assertIn('if ( !level.bw_hasSuit', code)
        self.assertIn('getsubstr( name, 0, 5 ) != "head_"', code)
        self.assertIn("self.model != saved.rig", code)
        self.assertNotIn("detachall(", code.lower())
        for name in ("bw_plate_carrier", "bw_recon_carrier", "body_complete_sp_juggernaut"):
            self.assertIn(f'precachemodel( "{name}" );', code)
        wear, remove = code.split("\nremoveSuit()\n")
        for stage in (wear, remove):
            self.assertLess(stage.index("::detach_all_weapons();"), stage.index("self setmodel("))
        self.assertIn("self attach( item.name, item.tag, item.decorative );", remove)
        self.assertIn("::stowedWeaponsRefresh();", remove)

    def test_tests_are_only_injected_into_requested_builds(self):
        clean = {name: (ROOT / name).read_bytes() for name in build.SOURCES}
        original = clean.copy()
        build.instrument(clean, {"equipment"})
        self.assertNotIn("scripts/mp/bw_equipment.gsc", original)
        self.assertIn("scripts/mp/bw_equipment.gsc", clean)
        self.assertIn(b"bw_arsenal_test", clean["maps/mp/bots/_bw_remote.gsc"])
        self.assertNotIn(b"bw_arsenal_test", original["maps/mp/bots/_bw_remote.gsc"])
        self.assertNotIn(b"bw_exercise", b"\n".join(original.values()))

    def test_capture_credit_is_opt_in_and_old_scenario_builds_stay_independent(self):
        clean = {name: (ROOT / name).read_bytes() for name in build.SOURCES}
        active = clean.copy()
        earlier = clean.copy()
        del earlier["scripts/mp/bw_strikes.gsc"]
        build.instrument(active, {"scenario"})
        build.instrument(earlier, {"scenario"})
        key = "scripts/mp/bw_scenario.gsc"
        self.assertIn(b"armCaptureCheck();", active[key])
        self.assertIn(b"capture_xp", active["scripts/mp/bw_strikes.gsc"])
        self.assertNotIn(b"bw_capture_check", b"".join(clean.values()))
        self.assertNotIn(b"armCaptureCheck", earlier[key])
        self.assertNotIn(b"bw_strikes", earlier[key])

    def test_marker_aim_is_shared_and_never_teleports_supplies(self):
        bots = (ROOT / "maps/mp/bots/_bot_script.gsc").read_text(encoding="latin1")
        probe = (ROOT / "tools/validation/equipment.gsc").read_text(encoding="ascii")
        toss = bots.split("\nbot_call_airdrop_streak(", 1)[1].split("\nbot_killstreak_is_redundant(", 1)[0]
        aim = bots.split("\nbot_airdrop_marker_aim(", 1)[1].split("\nisAnyEnemyPlanes(", 1)[0]
        for name in ("bot_airdrop_marker_aim", "bot_get_safe_airdrop_position"):
            self.assertIn("self " + name + "(", toss)
            self.assertIn("_bot_script::" + name + "(", probe)
        self.assertIn("self SetScriptAimPos( aim )", toss)
        self.assertIn('5, "grenade_fire"', toss)
        self.assertIn("::clearance(", aim)
        self.assertIn("::clearApproach(", aim)
        for key in ("setorigin(", "setplayerangles(", "physicslaunchserver(", "botbuiltinbotangles("):
            self.assertNotIn(key, (aim + toss).lower())

    def test_supply_markers_hold_the_release_lane_or_retry(self):
        bots = (ROOT / "maps/mp/bots/_bot_script.gsc").read_text(encoding="latin1")
        motor = (ROOT / "maps/mp/bots/_bot_internal.gsc").read_text(encoding="latin1")
        strip = bots.split("\nbot_mega_strip(", 1)[1].split("\nbot_get_safe_airdrop_position(", 1)[0]
        self.assertIn("i < 5", strip)
        self.assertIn("275 + i * 200", strip)
        self.assertIn("side * 32", strip)
        self.assertIn("bullettracepassed( last, here, false, self )", strip)
        self.assertIn("clearApproach( ( last + here ) * 0.5", strip)
        for field in ("::floorPoint(", "::sky(", "::onRoute(", "::clearApproach("):
            self.assertIn(field, strip)
        self.assertIn("!maps\\mp\\bots\\_bw_field::onRoute( ground, self ) )\n\t\t\treturn undefined", strip)
        self.assertIn("self bot_mega_strip( dropPosition, anglestoforward( self getplayerangles() ) )", bots)
        check, issue = bots.split("\nbot_line_up_marker(", 1)[1].split("\nbot_call_airdrop_streak(", 1)
        issue = issue.split("\nbot_killstreak_is_redundant(", 1)[0]
        for field in ("getcurrentweapon()", "GetScriptAimPos()", "bot_still_needs_drop(",
                      "last_hit_at", "bot_has_critical_objective_need()", "hasThreat()",
                      "isonground()", "vectordot(", "getvelocity()", "getplayerangles()"):
            self.assertIn(field, check)
        self.assertLess(issue.index("changeToWeapon("), issue.index("bot_line_up_marker("))
        self.assertLess(issue.index("switchtoweapon( previous )"), issue.index("BotNotifyBotEvent("))
        self.assertLess(issue.index("BotNotifyBotEvent("), issue.index("fire_current_weapon()"))
        self.assertLess(issue.index('"grenade_fire"'), issue.index("released = gettime()"))
        self.assertLess(issue.index("released = gettime()"), issue.rindex("BotStopMoving( false )"))
        self.assertNotIn("BotPressAttack(", bots.split("\nbot_killstreak_think_loop(", 1)[1]
                         .split("\nbot_killstreak_think(", 1)[0])
        lock = motor.split('issubstr( curweap, "airdrop_" )', 1)[1].split("self.bot.grenade_aim_pos", 1)[0]
        self.assertIn("self thread bot_lookat( self.bot.script_aimpos, aimspeed )", lock)
        self.assertIn("return;", lock)

    def test_crate_proximity_covers_neighbor_cells_and_editor_without_index(self):
        field = (ROOT / "maps/mp/bots/_bw_field.gsc").read_text(encoding="latin1")
        graph = (ROOT / "maps/mp/bots/_bot_utility.gsc").read_text(encoding="latin1")
        index = graph.split("\nindexWaypointCells()", 1)[1].split("\n}", 1)[0]
        route = field.split("\nonRoute(", 1)[1].split("\n}", 1)[0]
        for part in (index, route):
            self.assertEqual(part.count("+ 65536 ) / 320"), 2)
            self.assertIn('x + "_" + y', part)
        self.assertIn("x = cx - 1; x <= cx + 1", route)
        self.assertIn("y = cy - 1; y <= cy + 1", route)
        self.assertEqual(route.count("routeReachable( level.waypoints[i], point, ignore )"), 2)
        self.assertIn("i < level.waypoints.size", route)
        self.assertIn("distancesquared( wp.origin, point ) > 256 * 256", field)
        for x in range(-65536, 65536, 17):
            for d in (-256, -1, 0, 1, 256):
                cell = (x + 65536) // 320
                neighbor = (x + d + 65536) // 320
                self.assertLessEqual(abs(cell - neighbor), 1)

    def test_supply_routes_recheck_combat_objectives_and_footing(self):
        bots = (ROOT / "maps/mp/bots/_bot_script.gsc").read_text(encoding="latin1")
        route = bots.split("\nbot_find_drop_approach(", 1)[1].split("\nbot_still_needs_drop(", 1)[0]
        check = bots.split("\nbot_can_plan_drop(", 1)[1].split("\nbot_watch_drop_route(", 1)[0]
        watch = bots.split("\nbot_watch_drop_route(", 1)[1].split("\nbot_seek_drop_site(", 1)[0]
        issue = bots.split("\nbot_seek_drop_site(", 1)[1].split("\nbot_call_airdrop_streak(", 1)[0]
        self.assertIn("gettime() >= deadline", route)
        self.assertLess(route.index("wait 0.05;"), route.index("bot_can_plan_drop("))
        self.assertNotIn("scan < 52", route)
        self.assertIn("!isdefined( contact )", route)
        self.assertIn("level.gametype", route)
        self.assertIn("step.f + reach + rise", route)
        for key in ("bot_still_needs_drop(", "bot_has_critical_objective_need(", "hasThreat()",
                    "HasScriptEnemy()", "isemped()", "last_hit_at"):
            self.assertIn(key, check)
            self.assertIn(key, watch)
        self.assertIn("!self HasScriptGoal()", check)
        self.assertLess(issue.index("bot_can_plan_drop("), issue.index("bot_find_drop_approach("))
        self.assertLess(issue.index("bot_find_drop_approach("), issue.rindex("bot_can_plan_drop("))
        self.assertLess(issue.rindex("bot_can_plan_drop("), issue.index("SetScriptGoal("))
        self.assertIn('path != "new_goal"', issue)
        self.assertIn('self.bot.objective_run == "drop_approach"', issue)
        self.assertIn("gettime() - moved", watch)
        for key in ("!self isonground()", "self ismantling()", "self isonladder()"):
            self.assertLess(watch.index(key), watch.index("::site("))
        self.assertLess(watch.index("bot_get_safe_airdrop_position("), watch.index("step.opening = true;"))
        self.assertIn("isdefined( step.opening )", issue)
        self.assertIn("item.bw_retry = gettime();", issue)

    def test_package_mix_is_per_side_and_only_applied_to_the_initial_bot_choice(self):
        mix = STRIKES.split("\npackageMix()\n", 1)[1].split("\nbotKit()\n", 1)[0]
        self.assertIn("!other istestclient()", mix)
        self.assertIn("level.teambased && other.team != self.team", mix)
        self.assertIn('getdvarint( "bots_pointstreak_chance" )', mix)
        self.assertIn('!getdvarint( "scr_game_perks" )', mix)
        bot = STRIKES.split("\nbotKit()\n", 1)[1].split("\nbotOffer(", 1)[0]
        self.assertLess(bot.index("self BotStreakSpecialist()"), bot.index("self packageMix()"))
        self.assertLess(bot.index('!isdefined( self.pers["bw_botset"] )'), bot.index("self packageMix()"))
        self.assertIn("used[alt] < used[pick]", STRIKES)

    def test_bots_must_walk_to_supplies_and_hold_use(self):
        bots = (ROOT / "maps/mp/bots/_bot_script.gsc").read_text(encoding="latin1")
        probe = (ROOT / "tools/validation/equipment.gsc").read_text(encoding="ascii")
        grab = bots.split("\nbot_defer_crate(", 1)[1].split("\nbot_crate_think()", 1)[0]
        self.assertNotIn("bot_hack_capture_unreachable_crate", bots)
        for text in ("setorigin(", 'notify( "captured"', "giveweapon(", "givekillstreak(", "setplayerangles("):
            self.assertNotIn(text, grab.lower())
        for text in ("bot_crate_entry(", "bot_in_crate_reach(", "bot_reserved_until", "bot_retry_at",
                     "crate.friendlyModel", "crate.enemyModel", "bot_sees_crate(", "bot_watch_crate(",
                     "BotPressUse(", "self bot_has_critical_objective_need()", "SetScriptGoal("):
            self.assertIn(text, grab)
        walk = probe.split("\nsampleApproach(", 1)[1].split("\ncheckDelivery(", 1)[0]
        self.assertNotIn("setorigin(", walk.lower())
        self.assertNotIn("BotPressUse", walk)
        self.assertIn("self usebuttonpressed()", walk)
        self.assertIn("_bot_script::bot_approach_crate( box )", walk)
        self.assertIn("_bot_script::bot_capture_crate( box )", walk)

    def test_recovery_is_local_to_a_real_yemen_marker(self):
        field = MODULES["_bw_field.gsc"]
        block = field.split("\nrecoverBelowStreet()", 1)[1].split("\nfloorPoint(", 1)[0]
        self.assertIn('getdvar( "mapname" ) != "mp_bo2yemen"', block)
        self.assertIn('self.origin[2] > -600', block)
        self.assertIn('!onRoute( site, self )', block)
        self.assertIn('!clearance( pos, self )', block)
        self.assertIn('!sky( pos )', block)
        for word in ('"captured"', "giveweapon", "spawn(", "setorigin("):
            self.assertNotIn(word, block)
        self.assertIn("gettime() - site.time < 4500", field)
        self.assertIn("self.owner.bw_delivery_site[self.dropType] = undefined", field)
        self.assertIn('self waittill( "explode", position )', field)

    def test_vehicle_kills_only_continue_the_current_assault_life(self):
        record = STRIKES.split("\nrecord( victim,", 1)[1].split("\nscore( reason )", 1)[0]
        self.assertIn("attacker = BotKillOwner( actor )", record)
        self.assertIn("actor != attacker || isKillstreakWeapon( weapon )", record)
        self.assertIn('attacker.bw_live.kind == "assault"', record)
        self.assertIn('life == attacker.pers["deaths"]', record)
        self.assertIn('attacker score( "streak" );\n\t\treturn;', record)
        self.assertIn("BotKillOwner(", (ROOT / "scripts/mp/final_killcam.gsc").read_text(encoding="ascii"))

    def test_combat_observations_do_not_disable_input_or_grant_rewards(self):
        import run_matrix
        self.assertEqual(run_matrix.equipment_settings(1), {"bw_arsenal_test": 1, "developer": 1})
        battle = run_matrix.equipment_settings(11, "recon,vest", 65)
        self.assertEqual(battle["bots_pointstreak_chance"], 65)
        self.assertNotIn("bots_play_fire", battle)
        self.assertEqual(run_matrix.equipment_settings(11, "emergency.radar,vest")["bw_exercise"],
                         "emergency.radar,vest")
        for args in [(11, "sam."), (4, "sam.radar"), (11, "sam..radar"), (11, "sam.radar.vest")]:
            with self.assertRaises(ValueError):
                run_matrix.equipment_settings(*args)
        self.assertEqual(run_matrix.equipment_settings(4, "sam")["bots_play_fire"], 0)
        self.assertEqual(run_matrix.equipment_settings(19)["bots_play_adaptive_loadouts"], 0)
        self.assertEqual(run_matrix.equipment_settings(20, "scan")["bw_exercise"], "scan")
        self.assertEqual(run_matrix.equipment_settings(21)["scr_game_perks"], 1)
        self.assertEqual(run_matrix.equipment_settings(22)["bots_loadout_reasonable"], 0)
        self.assertEqual(run_matrix.equipment_settings(23, "pave")["scr_war_scorelimit"], 100)
        self.assertEqual(run_matrix.equipment_settings(24)["bots_play_move"], 0)
        self.assertEqual(run_matrix.equipment_settings(25)["bots_play_fire"], 0)
        self.assertEqual(run_matrix.equipment_settings(26)["scr_game_perks"], 1)
        self.assertEqual(run_matrix.equipment_settings(27)["bots_weapon_profile_chance"], 100)
        self.assertEqual(run_matrix.equipment_settings(28)["bots_weapon_profile_chance"], 0)
        self.assertEqual(run_matrix.equipment_settings(29)["bots_weapon_profile_chance"], 0)
        self.assertEqual(run_matrix.equipment_settings(30)["bots_weapon_profile_chance"], 100)
        self.assertEqual(run_matrix.equipment_settings(31)["scr_game_perks"], 1)
        self.assertEqual(run_matrix.equipment_settings(31)["bots_play_fire"], 0)
        self.assertEqual(run_matrix.equipment_settings(32)["bots_play_fire"], 0)
        self.assertEqual(run_matrix.equipment_settings(32)["scr_game_perks"], 1)
        car = run_matrix.equipment_settings(33)
        self.assertEqual(car["bots_play_move"], 0)
        self.assertEqual(car["scr_finalkillcam_time"], 5)
        for args in [(34,), (33, "rcxd"), (32, "uav"), (31, "uav"), (30, "uav"), (29, "uav"), (28, "uav"), (27, "uav"), (26, "uav"), (24, "sentry"), (23,), (23, "osprey"), (22, "heli"), (21, "scan"), (20,), (20, "heli,pave"), (20, "ims"), (1, "sam"), (5,), (11, "sam,,sam"), (1, "", 101), (3, "", 44)]:
            with self.assertRaises(ValueError):
                run_matrix.equipment_settings(*args)

    def test_specialist_preview_and_grants_share_a_filter(self):
        self.assertEqual(STRIKES.count("self remainingPerks()"), 2)
        self.assertIn(r'if ( !self maps\mp\bots\_bw_specialist::has( id ) )', STRIKES)
        specialty = MODULES["_bw_specialist.gsc"]
        self.assertIn('return self _hasperk( "specialty_" + id );', specialty)
        self.assertIn('return id == "paint" || id == "marksman"', specialty)
        self.assertIn("state.life != self.pers", specialty)
        for marker in ("SmokeTrace(", "bullettrace(", "self playerads()", "enemy _hasperk(", "h setplayernamestring(", "3500"):
            self.assertIn(marker, specialty)
        self.assertIn('level.bw_defs[remaining[0]].label', STRIKES)

    def test_only_light_vests_exclude_melee_and_damage_pools_do_not_survive_respawn(self):
        field = MODULES["_bw_field.gsc"]
        body = field.split("\nabsorb( attacker, damage, flags, cause, weapon, location )\n", 1)[1]
        body = body.split("\n}", 1)[0]
        self.assertIn('( cause == "MOD_MELEE" && self.bw_armor == "vest" )', body)
        self.assertNotIn('cause == "MOD_MELEE" ||', body)
        self.assertIn("self.bw_armor = undefined;\n\t\tself.bw_absorb = undefined;", body)
        for owner in ("self", "victim"):
            self.assertIn(f"{owner}.bw_armor = undefined;\n\t{owner}.bw_absorb = undefined;", STRIKES)

    def test_armor_and_remote_damage_respect_game_boundaries(self):
        field = MODULES["_bw_field.gsc"]
        for marker in ('weapon == "nuke_mp"', 'location == "shield"', 'cause == "MOD_MELEE"',
                       'self.bw_absorb -= taken', 'missile missile_settargetent( target )',
                       'self maps\\mp\\bots\\_bot_script::bot_has_critical_objective_need()'):
            self.assertIn(marker, field)
        self.assertIn("self.pers[\"bw_ready\"] = queue;", STRIKES)
        self.assertNotIn('self reward( "moab"', STRIKES)
        self.assertIn('register( "moab", "support", 25,', STRIKES)
        self.assertIn("life == attacker.pers[\"deaths\"]", STRIKES)

    def test_radio_only_addresses_eligible_listeners_and_accepted_rewards(self):
        import strike_radio

        radio = MODULES["_bw_radio.gsc"]
        choices = {k for k, _, _, _, _, native, _ in REGISTRY.findall(ALL) if not native}
        self.assertEqual(set(strike_radio.REWARDS), choices | {"osprey"})
        self.assertEqual(len(strike_radio.NAMES), 86)
        calls = strike_radio.manifest()["clips"]
        self.assertEqual(len(set(calls.values())), len(calls))
        self.assertEqual(set(calls), {p.stem for p in strike_radio.ROOT.glob("*.wav")})
        self.assertIn("maps/mp/bots/_bw_radio.gsc", build.SOURCES)
        self.assertIn(r"_bw_radio::setup();", STRIKES)
        self.assertIn(r"_bw_radio::earned( id );", STRIKES)
        trigger = STRIKES.index(r"_bw_radio::deployed( id );")
        rejected = STRIKES.index("if ( !ok )", STRIKES.index("deploy( chosen )"))
        self.assertLess(rejected, trigger)
        self.assertIn("isdefined( item.bw_osprey )", radio)
        self.assertIn('self deployed( "osprey" );', radio)
        self.assertIn("level.teamBased && viewer.team == self.team", radio)
        self.assertIn("viewer istestclient()", radio)
        self.assertEqual(set(re.findall(r'id != "(\w+)"', radio)), set(strike_radio.PRIVATE))
        self.assertIn("self.bw_call.priority > priority", radio)
        self.assertIn("self.team != packet.team", radio)
        self.assertIn("self.leaderDialogQueue.size", radio)
        self.assertIn("self stoplocalsound( packet.line );", radio)
        self.assertEqual(radio.count("self thread transmit();"), 1)
        self.assertIn("!isdefined( self.bw_radioBusy )", radio)
        self.assertIn("self.bw_lastTime + 4500", radio)
        with self.assertRaises(ValueError):
            strike_radio.sample("bw_radio_enemy_trap")

    def test_gunner_calls_and_flight_cards_are_bound_to_the_tagged_seat(self):
        flight = MODULES["_bw_flight.gsc"]
        self.assertIn("maps/mp/bots/_bw_flight.gsc", build.SOURCES)
        self.assertIn(r"_bw_flight::setup();", MODULES["_bw_air.gsc"])
        self.assertIn('if ( chassis == "cobra_minigun_mp" && isdefined( owner ) )', flight)
        self.assertIn("isdefined( item.bw_osprey )", flight)
        self.assertIn("level.chopper.bw_pilot == player", flight)
        self.assertIn('card == "callout_destroyed_helicopter_minigun" && isdefined( self.bw_osprey )', flight)
        self.assertIn('aircraft mount();', flight)
        self.assertIn("aircraft.heli_type", flight)
        self.assertIn("aircraft.damageCallback", flight)
        self.assertIn('self waittill( "death" );', flight)
        self.assertIn("frame.bw_retired = true;", flight)
        self.assertIn("self stoploopsound( self.bw_loop );", flight)
        self.assertIn("isdefined( self.bw_falling )", flight)
        self.assertIn("self delete();", flight)

    def test_war_machine_rechecks_splash_at_the_trigger(self):
        src = (ROOT / "maps/mp/bots/_bot_internal.gsc").read_text(encoding="ascii")
        firing = src.split("botFire( curweap, fireMode, areaOnly )", 1)[1].split("\n}", 1)[0]
        self.assertIn('self.bw_ordnance.id == "warmachine"', firing)
        self.assertIn("curweap == self.bw_ordnance.weapon", firing)
        for action in ("self.bot.fire_request_until =", "self thread pressFire()"):
            self.assertLess(firing.index("::holdGrenade( areaOnly )"), firing.index(action))
        gear = MODULES["_bw_ordnance.gsc"]
        guard = gear.split("holdGrenade( areaOnly )", 1)[1].split("\n}", 1)[0]
        self.assertIn("self.bot.target.no_trace_time", guard)
        self.assertIn("self botPreference( self.bot.target.entity )", guard)
        self.assertIn('self notify( "bot_force_check_switch" )', guard)
        self.assertIn("distancesquared( mate.origin, threat.origin ) < safe * safe", gear)
        self.assertIn("safe = 175;", gear)
        self.assertIn('if ( gear.id == "valkyrie" )', gear)
        self.assertIn("safe = 305;", gear)
        self.assertIn('self.bw_ordnance.id == "valkyrie"', firing)

    def test_controlled_launcher_transfers_only_after_a_real_shot(self):
        gear = MODULES["_bw_ordnance.gsc"]
        guided = MODULES["_bw_guided.gsc"]
        remote = MODULES["_bw_remote.gsc"]
        self.assertIn('soundexists( "bw_valk_flight" ) && soundexists( "bw_valk_hit" )', gear)
        self.assertIn('return "rpg_none_none_bwvalkyrie_mp";', gear)
        self.assertIn('id == "valkyrie" && level.bw_hasLauncher && !isdefined( launcher )', remote)
        self.assertIn("::issue( id )", remote)
        listener = gear.split("\nguide( issued )", 1)[1].split("\ninventory(", 1)[0]
        for gate in (
            'waittill( "missile_fire", missile, weapon )',
            "self.bw_ordnance != issued",
            "weapon != issued.weapon",
            'self.pers["deaths"] != issued.life',
            'if ( !self maps\\mp\\bots\\_bw_remote::takeControl( "valkyrie", issued ) )',
        ):
            self.assertLess(listener.index(gate), listener.index("missile delete();"))
        self.assertIn("!isdefined( issued.flying ) && self getammocount", gear)
        self.assertIn("player.bw_ordnance == s.launcher", remote)
        self.assertIn("player setweaponammostock( s.launcher.weapon, s.reserve );", remote)
        self.assertIn("s.oldWeapon = s.launcher.old;", remote)
        self.assertIn("s.rounds = 1;", guided.split("if ( isdefined( s.launcher ) )", 1)[1].split("}", 1)[0])
        self.assertIn("speed = 17.5;", guided)
        self.assertIn("s.pressed || ( s.bot && s.keys", guided)
        self.assertIn('s.motor = spawn( "script_origin", s.unit.origin );', guided)
        self.assertIn("s.motor.origin = impact;", guided)
        self.assertIn("s.motor stoploopsound( s.cue );", guided)
        self.assertIn("s.motor delete();", guided)
        self.assertIn("::silence( s );", remote.split("\nrelease( s )", 1)[1].split("\ncontrol( s )", 1)[0])
        self.assertIn('playsoundinspace( "bw_valk_hit", spot )', guided)
        self.assertIn("blast( unit, spot, 300, 400, true );", guided)
        self.assertIn("level.bw_tubeBlast, 100", guided)
        coast = remote.split("!isdefined( sighting( s, s.focus ) )", 1)[1].split("if ( mobile( s.id )", 1)[0]
        self.assertIn("if ( isdefined( s.launcher ) )", coast)
        self.assertIn("s.heading = vectortoangles( s.course );", coast)
        self.assertIn("return;", coast)

    def test_rotary_motor_needs_two_rounds_and_releases_both_views(self):
        gear = MODULES["_bw_ordnance.gsc"]
        sound = MODULES["_bw_sound.gsc"]
        self.assertIn('if ( id == "deathmachine" && level.bw_localAudio', gear)
        self.assertIn(r"self thread maps\mp\bots\_bw_sound::watchBarrel( issue );", gear)
        self.assertIn('self notify( "bw_returnRotary" );', gear)
        for name in ("bw_roll_owner", "bw_roll_world", "bw_tail_owner", "bw_tail_world"):
            self.assertIn(f'soundexists( "{name}" )', gear)
        watch = sound.split("\nwatchBarrel( issued )", 1)[1].split("\nrotary(", 1)[0]
        self.assertIn('self endon( "bw_returnRotary" );', watch)
        self.assertIn('self waittill( "weapon_fired" );', watch)
        self.assertIn("self getcurrentweapon() != issued.weapon", watch)
        self.assertIn("isdefined( issued.lastShot ) && now - issued.lastShot < 140", watch)
        self.assertIn("continuing && !isdefined( issued.engine )", watch)
        self.assertIn("level thread rotary( self, issued );", watch)
        run = sound.split("\nrotary( owner, issued )", 1)[1].split("\nvoice(", 1)[0]
        self.assertIn("owner.bw_ordnance == issued", run)
        self.assertIn("gettime() - issued.lastShot < 140", run)
        self.assertIn("world.origin = owner geteye();", run)
        self.assertIn("local.origin = world.origin;", run)
        self.assertIn("local showtoplayer( owner );", run)
        self.assertIn("world showtoplayer( viewer );", run)
        self.assertEqual(run.count("viewer != owner && !viewer istestclient()"), 2)
        for source, listener in (("local", "owner"), ("world", "world")):
            play = f'{source} playloopsound( "bw_roll_{listener}" );'
            self.assertLess(run.index(source + " hide();"), run.index(play))
            self.assertEqual(run.count(play), 1)
            stop = f'{source} stoploopsound( "bw_roll_{listener}" );'
            self.assertLess(run.index(stop), run.index(source + " delete();"))
        self.assertLess(run.index("issued.engine = undefined;"), run.index('owner playlocalsound('))
        self.assertIn('owner playsoundtoplayer( "bw_tail_world", viewer );', run)

    def test_replay_motor_follows_the_archived_shooter_and_stops_on_skip(self):
        sound = MODULES["_bw_sound.gsc"]
        self.assertIn('level.bw_localAudio && soundexists( "bw_roll_replay" )', sound)
        self.assertIn(r"player thread maps\mp\bots\_bw_sound::watchReplay();", STRIKES)
        self.assertIn("run = owner rememberRun();", sound)
        self.assertIn("run.stop = gettime();", sound)
        self.assertIn("old.stop >= now - 65000", sound)
        lookup = sound.split("\nrecordedRun( at )", 1)[1].split("\nfollowBarrel(", 1)[0]
        self.assertIn("at < run.start", lookup)
        self.assertIn("!isdefined( run.stop ) || at < run.stop", lookup)
        follow = sound.split("\nfollowBarrel( playback )", 1)[1].split("\nendMotorReplay(", 1)[0]
        self.assertIn("self.forcespectatorclient == actor getentitynumber()", follow)
        self.assertIn('self endon( "killcam_ended" );', follow)
        self.assertIn("gettime() - int( self.archivetime * 1000 + 0.5 )", follow)
        self.assertIn("run = actor recordedRun( at );", follow)
        self.assertIn("isdefined( run ) && !isdefined( playback.run )", follow)
        self.assertEqual(follow.count('playlocalsound( "bw_roll_replay" )'), 1)
        self.assertIn("at >= last.stop && at < last.stop + 100", follow)
        for event in ("bw_roll_replay", "bw_tail_owner"):
            self.assertIn(f'self stoplocalsound( "{event}" );', sound.split("\nendMotorReplay(", 1)[1])
        self.assertIn('self waittill( "killcam_ended" );\n\t\tself endMotorReplay( playback );', sound)

    def test_burst_report_owns_one_emitter_separate_from_motor(self):
        field = MODULES["_bw_field.gsc"]
        sound = MODULES["_bw_sound.gsc"]
        shot = field.split("\nfireRound(", 1)[1].split("\nchargeEffect(", 1)[0]
        self.assertIn(r"self maps\mp\bots\_bw_sound::report( eye, weapon );", shot)
        self.assertNotIn('playsound( "sentry_minigun_fire"', field)
        report, burst = sound.split("\nreport( eye, weapon )", 1)[1].split("\nburst( unit, state )", 1)
        burst = burst.split("\n// IW4 plays", 1)[0]
        self.assertIn("self.bw_report.last = gettime();", report)
        self.assertLess(report.index("return;"), report.index("level thread burst("))
        self.assertIn('weapon == "cobra_20mm_mp" && level.bw_cannonReport', report)
        self.assertIn('state.world = "sentry_minigun_fire";', report)
        self.assertEqual(burst.count("world playloopsound( state.world );"), 1)
        self.assertIn("!unit.bw_session.bot", burst)
        self.assertIn("world hide();", burst)
        self.assertIn("viewer != unit.owner && !viewer istestclient()", burst)
        self.assertIn("pilot showtoplayer( unit.owner );", burst)
        self.assertIn("gettime() - state.last < 175", burst)
        self.assertIn("world.origin = unit.origin + state.offset;", burst)
        for flag in ("unit.bw_gone", "unit.bw_disposed", "unit.bw_session.closed", "level.gameEnded"):
            self.assertIn(flag, burst)
        for source in ("pilot", "world"):
            self.assertLess(burst.index(source + " stoploopsound"), burst.index(source + " delete()"))
        self.assertNotIn("endon(", burst)
        self.assertNotIn("bw_loop", burst)
        self.assertIn("unit.bw_report = undefined;", burst)

    def test_hind_rocket_audio_follows_the_launched_rocket(self):
        remote = MODULES["_bw_remote.gsc"]
        fire = remote.split("\nfly( s, now )", 1)[1].split("\ndrive( s, now )", 1)[0]
        self.assertIn('thread playsoundinspace( "weap_hind_rocket_fire", rack );', fire)
        self.assertIn('rocket playloopsound( "weap_hind_rocket_loop_close" );', fire)
        self.assertIn('else\n\t\tthread playsoundinspace( "weap_harrier_missile_fire", rack );', fire)
        self.assertLess(fire.index("self stoploopsound"), fire.index("self delete();"))
        self.assertEqual(fire.count("if ( level.bw_hindReport )"), 2)
        self.assertEqual(fire.count('playsoundinspace( "exp_airstrike_bomb", spot )'), 1)

    def test_internal_drone_loops_are_spatial_and_do_not_double(self):
        audio = MODULES["_bw_sound.gsc"]
        remote = MODULES["_bw_remote.gsc"]
        bind = remote.index(r"unit maps\mp\bots\_bw_sound::remote( session );")
        self.assertLess(remote.index("session.internal = true;"), bind)
        self.assertLess(bind, remote.index("level thread control( session );"))
        start = audio.split("\nremote( s )", 1)[1].split("\nshutdown(", 1)[0]
        self.assertIn('s.id == "dragonfire" || s.id == "recon"', start)
        self.assertIn('s.id != "assaultdrone" || !level.bw_localAudio', start)
        self.assertIn("source = self;", start)
        self.assertIn('s.engine = spawn( "script_origin", self.origin );', start)
        self.assertIn("source = s.engine;", start)
        self.assertIn('source motor( "bw_rotors" );', start)
        self.assertEqual(start.count("self thread travel( source,"), 2)
        travel = audio.split("\ntravel(", 1)[1].split("\nremote(", 1)[0]
        self.assertNotIn("self motor(", travel)
        self.assertIn("!isdefined( source )", travel)
        self.assertIn("s.engine.origin = s.unit.origin;", remote)
        self.assertIn(r"maps\mp\bots\_bw_sound::shutdown( s );", remote)
        self.assertLess(audio.index("s.engine stoploopsound("), audio.index("s.engine delete();"))
        self.assertIn("s.engine = undefined;", audio)

    def test_scout_contacts_are_sampled_and_use_the_game_compass(self):
        radio = MODULES["_bw_intel.gsc"]
        reset = 'setclientdvar( "bw_radar_contacts", "0" );'
        self.assertIn(reset, STRIKES)
        self.assertIn(reset, radio)
        for marker in ('_hasperk( "specialty_coldblooded" )', 'receiver jammed()',
                       'self.team != receiver.team', 'track.pos = target.origin',
                       'track.angle = -1', 'self.team != team', 'self thread clear();'):
            self.assertIn(marker, radio)
        scope = radio.split("\nscope()\n", 1)[1]
        self.assertEqual(scope.count('setclientdvar('), 1)
        self.assertIn("t.until - now", scope)
        for forbidden in ('getentitynumber', 'target.', '.origin', 'newclienthudelem'):
            self.assertNotIn(forbidden, scope.lower())
        client = (ROOT / 'tools/scout_compass.inc').read_text(encoding="ascii")
        self.assertLess(client.index('nativeEnemies(client'), client.index('decode(data'))
        for gate in ('ps.radarBlocked', 'ps.clientNum != cg.clientNum', '!ps.radarEnabled',
                     'cg.time < sweep.time', 'compassRotation', 'Game::COMPASS_TYPE_FULL',
                     'Game::ScrPlace_ApplyRect', 'cg.compassMapWorldSize'):
            self.assertIn(gate, client)
        for forbidden in ('cg_entities', 'nextState', 'centity_t'):
            self.assertNotIn(forbidden, client)

    def test_remote_view_and_scope_have_release_paths(self):
        remote = MODULES["_bw_remote.gsc"]
        for pair in [
            ('session.camera setmodel( "bw_operator_eye" )', 'playerlinkweaponviewtodelta( session.camera, "tag_player"'),
            ('self giveweapon( "heli_remote_mp" )', 'player takeweapon( "heli_remote_mp" )'),
            ("setUsingRemote(", "clearUsingRemote("),
            ("freezecontrolsallowlook( 1 )", "freezecontrolsallowlook( 0 )"),
            ("playerlinkweaponviewtodelta(", "player unlink()"),
            ("setmovespeedscale( 0 )", "updateMoveSpeedScale("),
            ("BotFreezeControls( true )", "BotFreezeControls( s.frozen )"),
        ]:
            for marker in pair:
                self.assertIn(marker, remote)
        self.assertIn("::release( self.bw_session )", MODULES["_bw_field.gsc"])
        self.assertIn("self thread clear();", MODULES["_bw_intel.gsc"])
        self.assertNotIn("newhudelem(", ALL.lower())
        for source in [STRIKES, *MODULES.values()]:
            if "newclienthudelem(" in source:
                self.assertIn(".archived = false", source)
                self.assertIn("destroy();", source)


if __name__ == "__main__":
    unittest.main()
