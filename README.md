![GitHub Logo](/bw-assets/bw-logo.png)

# IW4 Bot Warfare
Bot Warfare is a GSC mod for [IW4x](https://alterware.dev/).

It aims to add playable AI to the multiplayer games of Modern Warfare 2.

You can find the ModDB release post [here](https://www.moddb.com/mods/bot-warfare/downloads/iw4-bot-warfare-latest).

## Contents
- [Features](#Features)
- [Installation](#Installation)
- [Documentation](#Documentation)
- [Changelog](#Changelog)
- [Credits](#Credits)

## Features

- [Arsenal and strike packages](docs/Arsenal.md) adds a native class editor, level-based equipment, Assault, Support and Specialist. Existing MW2 classes remain the default.
- A Waypoint Editor for creating and modifying bot's waypoints of traversing the map. Have a look at [Using the Waypoint editor](/bw-assets/wpedit.md).

- A clean and nice menu, you can edit every bot DVAR within in-game.

- Everything can be customized, ideal for both personal use and dedicated servers. Have a look at [Documentation](#Documentation) to see whats possible!

- Stock scripts stay on disk. Check for conflicts with other mods that replace the same killcam callback, spawn logic or objective entities.

- Loading waypoints from CSV files.

- Adds AI clients to multiplayer games to simulate playing real players. (essentially Combat Training for MW2)
	- Bots move around the maps with native engine input. (all normal maps, most to all custom maps)
	- Bots press all the buttons with native engine input (ads, sprint, jump, etc)
	- Bots play all gamemodes/objectives, they capture flags, plant, defuse bombs, etc. ( all normal modes, most custom modes)
	- Bots use all killstreaks. Including AC130 and chopper gunner.
	- Bots target killstreaks, use stingers and other weapons to take out all killstreaks. ( even sentry guns)
	- Bots can capture and steal care packages.
	- Bots target equipment, and can even camp TIs.
	- Bots can camp randomly or when about to use the laptop.
	- Bots can follow others on own will.
	- Bots have smooth and realistic aim.
	- Bots respond smartly to their surroundings, they will go to you if you shoot, uav, etc.
	- Bots use all deathstreaks, perks and weapons. (including javelin)
	- Bots difficulty level can be customized and are accurate. (hard is hard, easy is easy, etc.)
	- Bots each all have different classes, traits, and difficulty and remember it all.
	- Bots switch from between primaries and secondaries.
	- Bots can grenade, place claymores and TIs, they even use grenades and tubes in preset map locations.
	- Bots use grenade launchers and shotgun attachments.
	- Bots can melee people and sentry guns.
	- Bots can run!
	- Bots can climb ladders!
	- Bots jump shot and drop shot.
	- Bots detect smoke grenades, stun grenades, flashed and airstrike slows.
	- Bots will remember their class, killstreak, skill and traits, even on multiround based gametypes.
	- Bots can throwback grenades.
	- ... And pretty much everything you expect a Combat Training bot to have

## Installation

The dedicated server on this branch uses [Start-Server.ps1](server/Start-Server.ps1), a local `DedicatedServerBots.bat` for its existing settings and [a small configuration overlay](server/bw_settings.cfg). Run `.\Start-Server.ps1 -Preview` to see the next candidate rotation without writing files. Set `-FirstMap mp_shipment -FirstMode dm` to request an opening pair. Each launch builds a fresh list from the tested pairs available locally.

A manual start opens the IW4x console. A second start reports the running process and the local connection command, leaving the active rotation alone. Interactive launch errors stay readable until you press Enter. For unattended scripts use `-PassThru` to obtain a new process with a hidden window, or `-PassThru -ShowConsole` to keep its console visible. Both fail if the installation is already running.

The launcher reports `BeforeUsermap` in the preview and writes it as `bots_before_usermap` for the session. These are the maps immediately before a port, including the wrap to the first map. At match exit the server releases its own simulated clients after the scoreboard. This avoids reading the destination files again for each bot. Adaptive fill selects the roster for the new map. A manual roster retains its size.

The approved list includes all 11 modes. Use `-DisableGtnw` to omit Global Thermonuclear War for the current launch. This flag is independent of the Tactical Nuke killstreak. See [installation, recovery and local validation](tools/validation/README.md) for private deployments and [the German test report](docs/Pruefbericht.md) for results and limitations.

The [build tool](tools/build.py) produces the mod from this checkout. The client and server both need the corresponding map files. [The catalogue](tools/ports.json) identifies the tested ports. Keep fastfiles, images, entity extracts and locally built packages private. Use [the deployment tool](tools/deploy.py) with a separate recovery directory on the installation volume.

For a server that already has the maps installed, use the [packages-only update](tools/validation/README.md#updating-an-existing-installation). Both installations need the new shared `bw_arsenal.iwd`. The client also uses a lobby entry under `userraw/ui_mp`. See [class setup and unlock levels](docs/Arsenal.md) before joining.

### Upstream packaged release
0. Make sure that [IW4x](https://alterware.dev/) is installed, updated and working properly.
	- Download the [latest release](https://github.com/ineedbots/iw4_bot_warfare/releases) of Bot Warfare.
1. Locate your MW2 install folder.
2. Move the files/folders found in `Move files to root of MW2 folder` from the Bot Warfare release archive you downloaded into the root of your MW2 install folder.
	- The folder/file structure should follow as `.MW2 game folder\mods\mp_bots\z_svr_bots.iwd`.
3. The mod is now installed, now run your game.
	- If you are a dedicated server, you will need to set the DVAR `fs_game` to `mods/mp_bots`
	- If you are not a dedicated server, open the `Mods` option from the main menu of the game and select `mp_bots` and then `Launch`.
4. The mod should be loaded! Now go start a map and play!

## Documentation

### Menu Usage
- You can open the menu by pressing the Action Slot 2 key (default '5').

- You can navigate the options by pressing your movement keys (default WASD), and you can select options by pressing your jump key (default SPACE).

- Pressing the menu button again closes menus.

### DVARs
| Dvar                             | Description                                                                                 | Default Value |
|----------------------------------|---------------------------------------------------------------------------------------------|--------------:|
| bots_main                        | Enable this mod.                                                                            | 1             |
| bots_main_firstIsHost            | The first player to connect will be given host.                                             | 0             |
| bots_main_GUIDs                  | A comma separated list of GUIDs of players who will be given host.                          |               |
| bots_main_waitForHostTime        | How many seconds to wait for the host player to connect before adding bots to the match.    | 10            |
| bots_main_menu                   | Enable the in-game menu for hosts.                                                          | 1             |
| bots_main_debug                  | Enable the in-game waypoint editor at start of the game, or enable bot event prints. <ul><li>`0` - disable</li><li>`1` - for just debug events</li><li>`2` - for every event</li><ul> | 0 |
| bots_main_kickBotsAtEnd          | Kick the bots at the end of a match.                                                        | 0             |
| bots_main_chat                   | The rate bots will chat at, set to 0 to disable.                                            | 1.0           |
| bots_manage_add                  | Amount of bots to add to the game, once bots are added, resets back to `0`.                 | 0             |
| bots_manage_fill                 | Amount of players/bots (look at `bots_manage_fill_mode`) to maintain in the match.          | 0             |
| bots_manage_fill_mode            | `bots_manage_fill` players/bots counting method.<ul><li>`0` - counts both players and bots.</li><li>`1` - only counts bots.</li><li>`2` - exactly `0` but auto adjusts `bots_manage_fill` to map.</li><li>`3` - exactly `1` but auto adjusts `bots_manage_fill` to map.</li><li>`4` - bots are used for balancing teams.</li><li>`5` - exactly `4` but auto adjusts `bots_manage_fill` to map.</li></ul> | 0 |
| bots_manage_fill_watchplayers    | Bots will not be added until one player is in the game                                      | 0             |
| bots_manage_fill_kick            | If the amount of players/bots in the match exceeds `bots_manage_fill`, kick bots until no longer exceeds. | 0 |
| bots_manage_fill_spec            | If when counting players for `bots_manage_fill` should include spectators.                  | 1             |
| bots_team                        | One of `autoassign`, `allies`, `axis`, `spectator`, or `custom`. What team the bots should be on. | autoassign |
| bots_team_amount                 | When `bots_team` is set to `custom`. The amount of bots to be placed on the axis team. The remainder will be placed on the allies team. | 0 |
| bots_team_force                  | If the server should force bots' teams according to the `bots_team` value. When `bots_team` is `autoassign`, unbalanced teams will be balanced. This dvar is ignored when `bots_team` is `custom`. | 0 |
| bots_team_mode                   | When `bots_team_force` is `1` and `bots_team` is `autoassign`, players/bots counting method. <ul><li>`0` - counts both players and bots.</li><li>`1` - only counts bots</li></ul> | 0 |
| bots_skill                       | Bots' difficulty.<ul><li>`0` - Random difficulty for each bot.</li><li>`1` - Easiest difficulty for all bots.</li><li>`2` to `6` - Between easy and hard difficulty for all bots.</li><li>`7` - The hardest difficulty for all bots.</li><li>`8` - custom (look at the `bots_skill_<team>_<difficulty>` dvars)</li><li>`9` - Mixed skills with optional roster balancing</li></ul> | 0 |
| bots_skill_balance               | Use independent skill draws with skill 9. The supplied server supplement enables it. | 0 |
| bots_midmatch_turnover            | Permit exits after repeated defeats and up to five stronger or weaker opponents based on current match K/D. The supplement enables it. | 0 |
| bots_exception_chance             | Percent chance per full match for one new exceptional player, with at most two present. | 5 |
| bots_streak_bonus                 | Allow Classic bots at level 4 or above to receive selected rewards early, up to twice per match. | 1 |
| bots_skill_axis_hard             | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the axis team. | 0            |
| bots_skill_axis_med              | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the axis team. The remaining bots on the team will be set to easy difficulty. | 0 |
| bots_skill_allies_hard           | When `bots_skill` is set to `8`, the amount of hard difficulty bots to set on the allies team. | 0          |
| bots_skill_allies_med            | When `bots_skill` is set to `8`, the amount of medium difficulty bots to set on the allies team. The remaining bots on the team will be set to easy difficulty. | 0 |
| bots_skill_min                   | The minimum difficulty level for the bots.                                                     | 1          |
| bots_skill_max                   | The maximum difficulty level for the bots.                                                     | 7          |
| bots_loadout_reasonable          | If the bots should filter bad performing create-a-class selections.                            | 0          |
| bots_loadout_allow_op            | If the bots should be able to use overpowered and annoying create-a-class selections.          | 1          |
| bots_loadout_rank                | What rank to set the bots.<ul><li>`-1` - Average of all players in the match.</li><li>`0` - All random.</li><li>`1` or higher - Sets the bots' rank to this.</li></ul> | -1 |
| bots_loadout_prestige            | What prestige to set the bots.<ul><li>`-1` - Same as host player in the match.</li><li>`-2` - All random.</li><li>`0` or higher - Sets the bots' prestige to this.</li></ul> | -1 |
| bots_play_move                   | If the bots can move.                                                                          | 1          |
| bots_play_knife                  | If the bots can knife.                                                                         | 1          |
| bots_play_fire                   | If the bots can fire.                                                                          | 1          |
| bots_play_suppressive_fire       | Allows occasional bursts through smoke and plausible cover, including guesses from delayed cues. | 1          |
| bots_play_hearing                | Enables steps, reloads, bomb sounds and nearby gunfire when the minimap is unavailable.          | 1          |
| bots_streak_chance               | Chance per eligible elite to pursue the top loadout with skill balancing. The server supplement sets 40. | 36 |
| bots_dm_spawn_safety             | Recheck exposed FFA spawns for all players on selected crowded maps.                            | 1          |
| bots_play_nade                   | If the bots can grenade.                                                                       | 1          |
| bots_play_take_carepackages      | If the bots can take carepackages.                                                             | 1          |
| bots_play_obj                    | If the bots can play the objective.                                                            | 1          |
| bots_play_camp                   | If the bots can camp.                                                                          | 1          |
| bots_play_airstreak_avoidance    | If the bots seek protected camp spots during persistent enemy air killstreaks.                 | 1          |
| bots_play_airstreak_attackers    | Maximum launcher-equipped bots assigned to fight each persistent enemy air killstreak.         | 1          |
| bots_play_adaptive_loadouts      | If a limited number of bots can prepare an anti-air class for their next spawn.                 | 1          |
| bots_play_search                 | If bots search likely exits around an enemy's last-known position.                             | 1          |
| bots_play_turrets                | If bots can reserve and use stationary map-mounted miniguns.                                   | 1          |
| bots_play_personalities          | Enables stable match archetypes, weapon-specific shooting styles and bounded situational states. | 1        |
| bots_play_combat_classes         | Enables stable match-long combat classes with class-specific loadouts and tactics.             | 1          |
| bots_play_team_tactics           | Enables coordinated per-round rush, split-push, deep-flank, slow-execute and defensive-trap plans. | 1       |
| bots_play_jumpdrop               | If the bots can jump/drop shot.                                                                | 1          |
| bots_play_target_other           | If the bots can target other entities other than players.                                      | 1          |
| bots_play_killstreak             | If the bots can call in killstreaks.                                                           | 1          |
| bots_play_ads                    | If the bots can aim down sights.                                                               | 1          |
| bots_play_aim                    | If the bots can aim.                                                                           | 1          |
| bots_debug_decisions             | Prints high-level bot action changes to the console for AI balancing.                          | 0          |
| bots_test_mode                   | Writes structured bot events and periodic state snapshots to `scriptdata/bot_ai_test.log`.     | 0          |
| bots_test_log_interval           | Seconds between state snapshots while `bots_test_mode` is enabled (clamped to 0.5-10).        | 2          |
| bots_test_log_reset              | Clears the AI test log once on the next map start and then automatically returns to `0`.       | 0          |
| scr_finalkillcam_addon           | Use one synchronized IW4x round replay, including objective wins, halftime and overtime.        | 1          |
| scr_finalkillcam_time            | Requested seconds of replay (2-10). The engine may retain less footage for an old kill.       | 5          |

### Perception, killstreaks and round replays

Movement, noise and radar cues describe an area. A bot can check it after an individual reaction delay. Nearby enemies may hear a briefcase open, a defuse start or a completed plant. Aborting an interaction leaves the original sound to fade. It sends no update to the listener. A visible player may also give away their action. Running, intervening cover, different floors, perks, sensor sweeps and the listener's own gunfire affect different cues.

An automatic weapon may fire a short speculative burst. Bullet damage confirms a hit along the firing direction. Only a fresh sighting supplies a new visual target. Bots check ammunition and friendly players in the firing lane before spraying.

With skill 9 and balancing enabled, ordinary levels 1 through 7 have independent chances of 4%, 7%, 7%, 25%, 29%, 21% and 7%. A separate match draw can introduce one exceptional player. In Classic, eligible bots can occasionally receive an equipped reward early. The Tactical Nuke still requires the ordinary streak. See [Classic lobby balance](docs/Classic_release.md#lobby-balance) for the chances, K/D thresholds and local history.

The round replay follows the last eligible opposing kill and leaves regular death cameras in place. It runs after the score presentation, with time reserved before a halftime or overtime restart. IW4 supplies its localized round or final heading, the attacker's card, a countdown to impact and the slow motion. Old death prompts, bot submenus and late awards are cleared while the replay runs. Client HUD preferences remain in effect.

The replay uses the engine's recorded history. It skips suicides, team kills, environmental deaths and the mass kills from a Nuke. A round with no eligible kill, a disconnected shooter or insufficient game history can finish without a replay. The native game controls how much footage is available. To leave round replays to the original game, set `scr_finalkillcam_addon 0` before loading the map.

### AI test log

Enable `bots_test_mode` to record bot lifecycle, combat, targets, movement routes, goals, objective roles, intent changes, reloads and periodic state snapshots. Snapshots are written only while a bot is alive; connection broadcasts are omitted because the lifecycle record already identifies every bot once. The IW4x adapter writes the file to `<active mod>/scriptdata/bot_ai_test.log`.

Each record starts with `BOTAI|v=1` and uses named fields, so logs from real matches can be filtered or compared without relying on console text. Keep `bots_test_log_reset` at `0` in persistent configs; set it to `1` only when the next map should begin a fresh log.

Set `bots_skill_balance 0` to use the original 17-way lottery with skill 9. Both systems keep a bot's skill through a round restart. With balancing enabled the lobby also carries returning players' skill, reaction delay and aim style across maps. The optional test log records seat assignments, departures, stronger and weaker recruits, early rewards and streak stages.

Automatic weapons retain a stable base firing profile per bot and match: `controlled_burst`, `sustained_aim`, `hip_spray`, or `adaptive`. The current weapon then selects a compatible shooting personality: `mag_dumper`, `recoil_reset`, `run_and_gun`, `anchor_gunner`, `precision_tapper`, `prefire_player`, `hitmarker_chaser`, `ammo_conserver`, `shotgun_peeker`, `hardscoper`, `drag_scoper`, `panic_secondary`, `wallbang_specialist`, or `stealth_shooter`. Shotguns, sniper rifles, launchers, pistols, burst rifles, semi-automatic rifles, SMGs, LMGs and assault rifles therefore do not share an artificial one-size-fits-all cadence. Fire log records contain the base profile, weapon personality, concrete mode, requested hold/pause duration, minimum trigger commitment and actual held duration. Route records include the team tactic, route style, path length and detour ratio; snapshots distinguish the configured, visible and actually aimed-at body part.

### Bot personalities

With `bots_play_personalities` enabled, every bot receives one persistent match archetype and one small secondary trait. Available archetypes are `entry_frg`, `trader`, `objective_rusher`, `objective_anchor`, `flanker`, `lurker`, `rotator`, `hunter`, `anti_camper`, `camper`, `mobile_defender`, `supporter`, `grenadier`, `stealth`, `anti_air`, `opportunist`, `survivor`, `avenger`, `clutch_player`, and the deliberately rare `chaos` type.

Archetypes influence weighted decisions instead of replacing game-mode logic: objective commitment, team support, flanking route cost, camping, grenade use, survival/reload choices, care-package interest, anti-air duty and compatible weapon behavior. Temporary states such as `objective_push`, `clutch`, `survival`, `confident`, and `revenge` have six-to-eight-second leases. Critical objectives always override these leases, preventing rapid personality changes from making the bots erratic.

With `bots_play_team_tactics` enabled, both teams independently select one stable plan per round. `coordinated_rush` crosses the map quickly as a group, `split_push` assigns two shared route lanes, `deep_flank` sends most of the team through genuine detours, `slow_execute` stages briefly before a coordinated push, and `defensive_trap` occupies a patient medium ring. Balanced rounds remain common. Search and Destroy and Demolition also use the plan for stable bomb-site assignments. Arena reserves exactly one bot capture slot per team while every other bot secures a separated close perimeter; human players never occupy that bot slot, and a dead, disconnected or blocked capper is replaced automatically. After a bomb plant, Demolition, Search and Destroy and Sabotage attackers stop roaming and hold separated approach lanes; nearby guards can interrupt a defuse they see or hear. Domination limits spawn control to one bot, or two on a large competitive team, and cancels it as soon as an owned flag is threatened. During persistent hostile air support, Arena, Search and Destroy and One-Flag CTF check for shelter every 0.1 seconds; only their immediately required capper, plant/defuse ranks, carrier, escort or interceptor remains exposed. Critical plants, defuses and required objective occupants still force the direct safe route.

### Combat classes

With `bots_play_combat_classes` enabled, every bot also receives one stable combat class for the match. The class controls loadout and preferred combat method; the strategic archetype, secondary trait, weapon personality and difficulty remain independent layers. The unfiltered base distribution is:

| Combat class | Chance | Combat class | Chance |
|--------------|-------:|--------------|-------:|
| `flex_player` | 8% | `shotgun_breacher` | 5% |
| `quickscoper` | 4% | `overwatch_sniper` | 5% |
| `counter_sniper` | 3% | `akimbo_rusher` | 4% |
| `lmg_suppressor` | 5% | `combat_engineer` | 5% |
| `tactical_grenadier` | 5% | `bomb_technician` | 5% |
| `objective_bodyguard` | 5% | `retake_specialist` | 5% |
| `spawn_controller` | 5% | `anti_camper_breacher` | 5% |
| `stealth_infiltrator` | 5% | `scavenger_gunner` | 5% |
| `launcher_engineer` | 4% | `bait_and_trade` | 4% |
| `shield_breacher` | 4% | `knife_runner` | 3% |
| `noobtuber` | 3% | `one_man_army_explosives` | 3% |

Mode-incompatible roles are deterministically remapped: bomb technicians only appear in Search and Destroy, Sabotage and Demolition; retake specialists only appear in capture/objective modes; bodyguards and bait-and-trade players do not appear in free-for-all. Team composition is bounded to prevent gimmick stacking: at most one knife runner, shield breacher, noobtuber or launcher engineer per team, one One Man Army explosives class per lobby, two sniper roles per team, and two defensive roles per team. Free-for-all allows two of each limited specialist and three sniper or defensive roles. On a competitive team, One Man Army explosives is disabled and the effective knife-runner and noobtuber shares fall from 3% to approximately 2%; shield breachers are unchanged. Remapped slots go to reliable flex, retake, grenadier, anti-camper or scavenger roles.

Combat-class weapons follow the bot's real MW2 progression. Each of its five class slots selects a different role-compatible weapon where possible, but only from weapons unlocked at the bot's current level. Levels 1-3 use the available default classes until Create-a-Class unlocks. Difficulty controls preference rather than availability: stronger bots more often favor the proven choices near the front of each role pool, while weaker bots retain broader and more unusual kits. This applies to `flex_player` and every specialist class; prestige has no effect on weapon selection. Specialist contracts are strict: akimbo rushers receive akimbo primary and secondary weapons, noobtubers receive an underbarrel grenade launcher plus a secondary grenade or rocket launcher, launcher engineers carry a launcher, breachers carry their named close-range equipment, and suppressed roles only draw weapons that support their forced suppressor. Specialist classes do not replace their role loadout with Copycat. Adaptive anti-air remains an intentional temporary exception, but searches the bot's role-compatible custom classes before falling back to a stock launcher class. One Man Army explosives additionally requires level 45 and keeps the OMA pack in the secondary slot by design. AI test loadout records include base and fully assembled weapons plus a `context` (`combat_class`, `anti_air`, `copycat`, `default` or `one_man_army`) as well as `level` and `difficulty` fields for distribution analysis.

## Changelog
- v2.3.0
	- Fixed bots aiming in ac130/chopper being broken at times
	- Bots properly use pred missiles
	- Smoothed bot aim at range
	- Fixed bots_manage_fill_spec players being counted with bots_manage_fill_mode 1 (bot only)
	- Added bots_manage_fill_watchplayers dvar
	- Bots hop off turrets if they get stuck on one
	- Fixed script variable leak with opening and closing the in-game menu

- v2.2.0
	- Bots can now melee lunge
	- Fixed some chat related script runtime errors
	- Works with latest IW4x
	- Waypoints only load from csv now
	- Fix bots possibly being stuck in sab
	- Major cleanup

- v2.1.0
	- Bot chatter system, bots_main_chat
	- Greatly reduce script variable usage
	- Fix bots slowly reacting in remote streaks
	- Improved bots mantling and stuck
	- Improved bots aim
	- Fix some runtime errors
	- Fixed bots aim in third person
	- Bots sprint more
	- Improved bots sight on enemies
	- Bots play hidden gamemodes like one-flag and arena
	- Bots do random actions while waiting at an objective
	- Improved bots from getting stuck
	- Better bot difficulty management, bots_skill_min and bots_skill_max

- v2.0.1
	- Reduced bots crouching
	- Increased bots sprinting
	- Improved bots mantling, crouching and knifing glass when needed
	- Fixed possible script runtime errors
	- Fixed demolition spawn killing
	- Improved domination
	- Bots use explosives more if they have it
	- Fixed bots moving their player when using remote
	- Bots aim slower when ads'ing
	- Fixed bots holding breath
	- Bots are more smart when waiting for carepackages
	- Improved and fixed various waypoints for maps
	- Fixed bots rubberbanding movement when their goal changes
	- Added bots quickscoping with snipers
	- Added bots reload canceling and fast swaps
	- Bots use C4
	- Improved revenge
	- Bots can swap weapons on spawn more likely

- v2.0.0
	- Initial reboot release


- TODOs
	- Recoil for bots (engine, maybe script)

## Credits
- IW4x Team - https://github.com/iw4x/iw4x-client
- CoD4x Team - https://github.com/callofduty4x/CoD4x_Server
- INeedGames - http://www.moddb.com/mods/bot-warfare
- tinkie101 - https://web.archive.org/web/20120326060712/http://alteriw.net/viewtopic.php?f=72&t=4869
- PeZBot team - http://www.moddb.com/mods/pezbot
- apdonato - https://web.archive.org/web/20240516065610/http://rsebots.blogspot.com/
- Ability
- Salvation
- VicRattlehead - https://www.moddb.com/members/vicrattlehead

Feel free to use code, host on other sites, host on servers, mod it and merge mods with it, just give credit where credit is due!
	-INeedGames/INeedBot(s) @ ineedbots@outlook.com
