# Classic MW2 release

The regular build uses 84 selectable weapons, including both appearances of the
ballistic knife as one unlock, and 15 MW2 rewards. The full catalog stays
available as a separate lab build. The standard build command still produces
the full catalog. Rebuilding the reduced pair is an explicit action.

## Shared rules

- `tools/classic_rules.py` is the release list. It defines weapon levels, 12
  purchase milestones, kill requirements, and attachment choices for the
  four mounted IW4x weapons. The rank and prestige XP tables are unchanged.
- The class menu, server, bot pool and lobby cache use this list. The player
  selects three rewards with distinct kill counts for all classes. Death
  resets the counter. Only eligible kills contribute. Native MW2 handlers
  deliver the rewards.
- The stock inventory remains mounted. A disabled mounted weapon is excluded
  from the menu, match pool, saved selections and bot choices. Shared model
  and audio archives stay intact.
- The four mounted guns have separate counters on mastery page 8. They reuse
  MW2 tier requirements and XP. Paint is awarded by headshots with that gun.
  Existing records retain their original page numbers. The client references
  the eight paint materials already present in the private mod.
- Barracks → Challenges retains the stock primary and secondary categories.
  The six affected lists include the 40 active weapon records in level order.
  Native rows use the game's own details. Added rows and their class shortcuts
  read the same award table and per-weapon ledger as in-game notifications.
  The server sends headshots and Rapid Fire in `bwj_`, Veteran and Master in
  `bwz_`. The menu reads older previews until the next complete sync and
  identifies missing counters instead of displaying invented progress.
- The single Riot Shield uses the original direct equip action. The Classic
  build derives that action, the ticker removal and the shortened home menu
  from the player's mounted IW4x menus. Compact selectors play a hover cue
  only on a change of row, with at least 80 ms between cues.
- The new suppressed Peacekeeper and Dragunov configurations use silenced
  effects from MPL and M14 EBR respectively. Their mix, sight alignment and
  paint coverage still need in-game review.

## Lobby balance

The supplied server supplement enables the following rules for
`bots_skill 9` with `bots_skill_balance 1`. Every ordinary recruit draws
independently. Any number of players can share a regular skill. A retained
player keeps the same profile through lives, rounds and lobby travel.

| Level | Profile | Chance | First contact | Early reward chance |
|---:|---|---:|---:|---:|
| 1 | Beginner | 4% | 1,500 ms | 0% |
| 2 | Easy | 7% | 1,050 ms | 0% |
| 3 | Below average | 7% | 598–768 ms | 0% |
| 4 | Average | 25% | 425–570 ms | 4% |
| 5 | Advanced | 29% | 325–435 ms | 8% |
| 6 | Strong | 21% | 245–330 ms | 12% |
| 7 | Elite | 7% | 160–240 ms | 16% |

The delay applies to recognition of a new target. Actual time to the
first hit also depends on sight, turning, aiming and the weapon.
The server keeps up to ten anonymous results in
`mods/mp_bots/scriptdata/bw_form.txt`. Form can nudge the reaction time
within the ranges for levels 3–6. It cannot change the draw or the
reinforcement thresholds. Bot-only matches leave the history alone.

### Exceptional players

`bots_exception_chance 5` gives one 5% draw per **full match** for a new
exceptional player (80–140 ms, 20% early reward chance). It is independent
of lobby size and human performance. The lobby draws for the destination
and carries the result and whether the seat was filled. A side switch,
respawn or another S&D round reuses that decision. One returning exceptional
player can be joined by a second. There can be at most two at once.
Human arrivals and the lobby's normal departure budget have priority.
These bots aim faster and more precisely with ordinary health, weapon
damage and sight checks.

### Changes during play

With `bots_midmatch_turnover 1`, each human becomes eligible after 60
seconds of participation. The scoreboard K/D covers the current match,
including earlier rounds and kills from streaks. It uses the same kills
and deaths that MW2 displays. At 1.4 or above an eligible opponent can leave
after dying to make room for a stronger bot. At 0.5 or below the replacement
is weaker. With zero deaths it takes two kills to request a stronger
opponent. A score of 0–0, spectators and bot-only games trigger no requests.

Before a departure, round the average skill of all active bots to the
nearest level. Move one step (65%) or two (35%) in the requested direction
within levels 1–7. The incoming bot must actually be stronger or weaker
than the outgoing bot. A larger K/D does not increase the step. The server
counts a change only when the replacement starts playing on the correct
side. There are up to five confirmed changes per match across both
directions, with a 30–60 second wait before the next request.
In single-life modes, a loss can open a seat before the next round. Only
an actual replacement triggers a four-second native countdown. In
Demolition, all attackers carry a bomb. A dead attacker can leave without
removing a unique objective. Planting and defusing remain protected.

The normal population target and human priority remain in force. Bot
parties and held rewards are protected. A separate frustrated player can
leave after four lives without a kill, at most once with 6–11 bots or twice
with 12 or more, at least 90 seconds apart. Set `bots_midmatch_turnover 0`
to keep turnover in the lobby only.

### Classic killstreaks

`bots_streak_bonus 1` lets eligible bots receive an equipped native reward
early. The last column above applies once per eligible reward per life.
A direct kill can trigger the roll when the bot has no queued reward
and earns no ordinary reward on that kill. Rank, unlocks, availability
and the usual activation rules apply. Earliest eligible streak counts are
4 for Predator or Precision Airstrike, 5 for Harrier or Attack Helicopter,
6 for Pave Low or Stealth Bomber, 8 for Chopper Gunner or AC-130 and
12 for EMP. The Nuke always needs the regular streak, including the
usual Hardline rule if equipped.

A successful early grant counts once for that life, even when the normal
threshold is reached later. It adds no kills, points or unlocks. Across
the entire match there can be two early awards, at least 90 seconds apart.
`bots_streak_chance 40` separately controls each eligible elite's chance
to select the Harrier, gunner and Nuke loadout. An exceptional bot prefers
it if eligible. Other class and objective priorities still apply.

Use `bots_skill_balance 0` for the legacy 17-way lottery. The optional
loopback probe `tools/validation/balance.gsc` checks the lottery, delay
serialization, form, K/D boundaries, steps and reward gates. It requires
`bots_test_mode 1` and is excluded from delivery.

## Intermission on a dedicated server

The server starts straight on its first map. With matchmaking enabled, the
normal final replay and the game's full-match intermission lead into a
60-second lobby. A round restart, halftime or a side swap does not open it.
The installed server script still supplies the map pool. The two proposals
and Random share one ballot, including bot preferences. Time spent in the
report, a player card or an editor counts towards the same deadline.

The PC lobby uses **Create a Class**, **Callsign & Killstreaks**, **Barracks**,
**Game Summary** and **Back**. The first two respect the stock class unlock.
The new-item markers come from the mounted lobby conditions. The rank and XP
bar use the same level thresholds as the report. The regular front end keeps
its administrative stat actions. The match-specific Barracks includes
challenges, accolades, statistics, title, clan tag and read-only Prestige
progress. Enter Prestige from the main menu. IW4x does not permit the
profile change on a connected client. Voice, invites and human party
management are outside this menu.

When IW4 requests an end-of-match report, the client opens its installed
summary once for players who played. F1 and Game Summary reopen the report.
The game supplies rewards, progression, accolades and scores. The client
registers mounted child menus that IW4x normally drops when loading a map.
Keep local weapon challenge and reward overrides ahead of those defaults.

IW4's online party list does not contain dedicated-server participants.
The room uses the connected client slots, an admission number and a
snapshot of each participant's match results. Select a row to inspect the
player's callsign, rank, score, kills, assists, deaths and XP gained.
Reusing a slot closes a departed player's card. No network identifiers
are sent in the roster. A green stripe groups bot partners.

Bot departures depend on match performance, advances and time in the room.
A pair reserves both openings before leaving. When no possible destination
requires more bots, voting closes at 00:05. Otherwise, the server reserves
one second per additional bot plus two retry ticks before the last admission
at 00:08. This calculation includes the maps behind Random. Only the winning
map requests new bots, using its mode and the current human population.
For example, growing from eight to sixteen participants closes voting at
00:17 in a 60-second room. At 00:05 the roster freezes and the server
assigns teams. Human connections retain priority.
On an automatically assigned team map, the server plans both sides using
the winner's population target and the players' strength. It keeps pairs
together when space permits. Extra participants on a smaller destination
appear under Reserve, including in free-for-all, which has no team headings.
Returning players use a one-use server-local assignment for the selected
map and mode. In free-for-all, a returning participant uses the stock
Auto-Assign response if the game prompts for a faction. The
fill loop accounts for players still loading and places additional bots
on the lighter side. Returning bots reconnect in alternating team order.
The periodic balancer waits for that lineup to take its seats before
handling later changes in population. A new match starts with fresh scores.

## Class editing, sprint transitions and round cues

The Classic intermission and pause actions now open the same Create a Class
picker as the front end. The client keeps the localized menu zone resident
while the bot mod is loaded. On entering a map, it registers missing pages
from that zone, leaving the mixed weapon lists and other overrides intact.
Back returns to the parent category, then to the class list and finally to
the ballot or pause menu. The scoreboard passes wheel events to the weapon
lists. The assembly check counts native and added entries, including the gold
pistol and the direct shield action, and rejects duplicates and missing rows.

The installed class pages own the footer, localized input hints, hit areas and
key handling in both contexts. On PC the class picker has no extra footer.
Click a row or press Enter to select it. The editor uses the original Back
row. Escape unwinds the open pages in order. When a native action rereads
both base weapons, a read-only refresh restores the selected variants.
This also applies after changing only equipment or a perk. Both routes check
the same editor stack each frame, independently of the slower roster updates.
A stock weapon replaces a profile when MW2 commits the weapon to the slot.

When a map loads with the editor still open, IW4 may discard the stack
without closing its preview. Registration clears stale focus and visibility
on detached imported pages. It leaves the active stack and the normal
in-game class selection intact.

The local preview schema includes stock weapons from both native class
selectors as well as added weapons. An Intervention stored under its IW4
name `cheytac` used to invalidate the whole preview on restart and prevent
subsequent updates. The preview remains separate from the native profile and
the server ledger. A newly connected client waits for the full set of
confirmed fields before replacing a complete local preview. Keep local
drafts, confirmed class choices and reward ownership separate when restoring
an older installation.

The front end and match lobby open one reward editor. Closing it through
Escape, Back or Apply returns to the callsign menu. Back from there restores
the ballot. A nested unlock dialog keeps the editor active. Hiding the
ballot may clear focus on the row that opened the editor. On return, let
IW4 restore that row once if its index is unchanged and no other row owns
focus. A second click at the same position must reopen the editor without
requiring the player to move the mouse.

For comparison, capture the same profile and resolution through both routes.
Check the picker, footer in both focus states, first and last weapons, a locked
weapon, attachments, camo, perks, equipment and rewards. Select FAMAS Auto,
Semtex, G18 and Sleight of Hand in sequence. Check that the primary preview
still says FAMAS Auto after each return and after reopening. Select the AK-47,
reopen the class and verify the actual weapon on spawn. Check both keyboard
and mouse navigation and confirm the vote becomes interactive only on leaving
the outermost editor.

The private sprint pass reads only the actions referenced by Classic weapon
definitions. It joins sprint entry, loop and exit to each weapon's idle pose.
It preserves clip lengths and events and uses the existing arm solver to keep
the hands on the grips. The two knife rigs have independently moving hands.
The December 30 build changed 75 clips for 25 profiles (281 definitions).
The other 1,340 indexed first-person actions retained their track data.

The subsequent wide-screen pass changes six clips relative to that build.
The KSG 12 carries its receiver and both hands forward through sprint entry,
loop and exit. On the MK46, MK48 and PKP, a shared tactical and empty reload
per weapon keeps the left sleeve behind the lower or side edge of the view
while the wrist follows the original ammunition box. The linker checks
the decoded wrist positions, clip timings and unrelated tracks. Review
the actual sleeves at 3440 × 1440 and FOV 90, including the first and last
sprint frames, the low point of the box exchange and the return to idle.
These changes do not adjust the player's camera or saved settings.

The first playable spawn of each round starts the faction cue. On fast
restarts, the local sound guard ends 550 ms after connection. Time already
spent selecting a team and class counts toward this guard. Intermediate
results keep the round announcer. The native match result handles victory
and defeat music, including the last round of a multi-round mode.

## Air support

Classic restores the missing approach and patrol network on Matmata and
Carrier before the native helicopter rewards are evaluated. Existing map
paths and normal airspace limits remain in force. The same setup provides
the 17 measured ceiling heights for bot drop-site checks. The original
[85-map survey](validation/armory_air.csv) documents those heights.
The map list and rotation are unchanged.

## Firing Range and Bloc

The two maps use different programs under the same name,
`particle_cloud_outdoor.hlsl`. Putting the Bloc shader in `mod.ff`
also changes Firing Range. Keep the two small zones in `mods/mp_bots`.
The Classic loader converts them using IW4x's mod converter, attaches them
to the matching map patch on both sides and frees them with the map.
The stock patches and the main fastfile stay intact.

* `bw_fx_bloc.ff` supplies the outdoor snow pixel shader referenced by
  `weather/snow_light_mp_bloc`. The vertex shader, technique, flake and
  weather definition come from the mounted game.
* `bw_fx_firingrange.ff` supplies 14 material definitions and their image
  bindings, including the two direct image references for scattered smoke
  and debris. Nine additional mip chains go into the common arsenal IWD.
  Five images continue to use their installed IW4x versions.

For a focused check, start both maps in isolated copies and change directly
from Firing Range to Bloc. Check both consoles for missing resources. Verify
the spark, smoke, water and heat effect bindings, the existing Firing Range
shader and the five snow rendering passes on Bloc. Check that the Firing
Range materials have unloaded. Keep diagnostic modules and captures private.

## Private assembly

1. Keep a complete matched input pair. With both applications closed, preserve
   the two mod archives, both IW4x modules, profile files and the server's
   `mods/mp_bots/scriptdata/bw_classes` directory.
2. Run `py -3 -B tools/classic_release.py CLIENT SERVER OUTPUT --oat OAT_FOLDER --black-ops BO1_FOLDER` on those
   inputs. The command checks the source hashes, emits a common
   `mods/mp_bots/bw_arsenal.iwd` and separate client and server script
   archives, and checks their catalog consistency. Use an empty output
   directory outside this repository. Supply the pinned local OAT tools
   for the paired sprint fastfile. The map effects also require the supplied
   BO1 common zone and image archive, the IW4x Nuketown zone, mounted DLC
   images and the Shipment Long patch. Omitting `--black-ops` skips the map
   resources. Omitting both options only rebuilds the base IWD archives.
   Keep the full lab fastfile as the source for future links.
3. In an isolated copy of the matching release sources, apply
   `classic_native.render(name, data)` to the regular inventory build's
   four files in `classic_native.SOURCES` (`Menus.cpp`, `Weapon.cpp`,
   `FastFiles.cpp`, `Console.cpp`)
   after the inventory and radio preparation. Compile Release x64. Keep
   the same paired network format, launcher and room rotation support.
4. Only when first moving from the full catalog to Classic, stage
   `classic_migrate.project(path, contents)` for the text class files
   and `players/mods/mp_bots/loadouts.dat` on each side. It preserves native
   purchases and valid selections. It drops mounts and paint from replaced
   guns. Preserve the unmodified snapshot for a return to the full catalog.
5. Install the same regular DLL, `mod.ff`, common arsenal and both map
   zones on each side and use the matching role-specific scripts. For an
   update from the previous matching Classic release only the DLL, arsenal
   and two map zones need to change. Verify the destination hashes. Keep
   assets, backups, binary profiles and player data private.

The packaging checks are structural. They cannot establish playability,
audio quality or visual parity.

## Dedicated startup check

The server compiles the class script when the first map loads. Copycat and
mode-provided classes bypass custom class validation. Leave their camo
unchanged and read the player's slot only for a validated custom class.

To reproduce the startup check on a test server, run
`.\Start-Server.ps1 -FirstMap mp_showdown -FirstMode dd -PassThru`.
Check the new console log for script errors, query `getinfo` on the configured
UDP port and wait for `sv_running` to reach `1` with the requested map and mode.
Bots join later. Check new join and combat events in the game log before
stopping the test instance. Repeat without map or mode overrides to verify
the normal rotation.
