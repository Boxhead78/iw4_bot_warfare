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

The supplied `bw_settings.cfg` enables `bots_skill_balance` for `bots_skill 9`.
The server draws one target mix for a match. Existing players keep their
skill through respawns, round changes and the intermission roster transfer.
The targets below assume 16 bots and a neutral history.

| Match | Chance | Slightly below | Regular | Advanced | Strong | Outstanding |
|---|---:|---:|---:|---:|---:|---:|
| Relaxed | 20% | 3 | 8 | 3 | 1 | 1 |
| Standard | 50% | 2 | 7 | 4 | 2 | 1 |
| Challenging | 20% | 1 | 6 | 5 | 3 | 1 |
| Very challenging | 10% | 1 | 5 | 6 | 3 | 1 |

The outstanding place is conditional. The supplement sets
`bots_streak_chance 40`. A failed draw adds a regular place. The role
requires an eligible gunner and at least four bots. Smaller rosters scale
the other bands to fit. Actual teams can differ as returning players,
human arrivals and map capacity take priority. A surplus band can supply
the first departure within the usual lobby turnover budget. Voting and
the final five seconds keep their existing timing.

The top player's initial recognition time is 160–240 ms. Others have
longer delays and spend time settling on a newly selected target. A
streak changes movement and risk tolerance at 4, 7, 11 and 18 kills.
Critical objectives still take precedence. Some bots choose UAV, Predator
and Harrier. More experienced gunners can take Predator, Harrier and a
gunner reward. The native unlock and availability checks apply to both.
Eligible advanced, strong and outstanding players prefer Hardline in
one, two and three of their five classes respectively. It replaces the
second perk, preserving role-specific equipment such as Danger Close.
The game's usual Hardline rule applies only on a class that has it.

With `bots_midmatch_turnover 1` a frustrated bot may leave **after death**
following four lives without a kill. The cap on spontaneous exits is one
with 6–11 bots or two with 12 or more, at least 90 seconds apart.

There is also one opportunity per match to send in a stronger opponent.
After a human has played at least 60 seconds, compare their current match
to all other participating players, including bots. Scale the totals of
the other players to the human's playing time. Direct kills contribute
45%, avoiding direct deaths 25% and scoreboard points 30%. Compare the
death totals inversely, adding one on each side. Each ratio is capped at
twice the reference. Rewards contribute only through scoreboard points.
At 130% of the reference with an above-average direct result, the next
eligible opponent to die vacates one seat. Kill order and previous
matches have no bearing on this decision.

The usual fill queue has 20 seconds to seat a strong replacement.
MW2 assigns the smaller opposing team. A human joining takes priority.
Both exit paths require auto-filled respawn matches with at least six
bots. The first minute, critical objectives, pending rewards, top players,
limited lives, the closing score or clock and the lobby are protected.
Set `bots_midmatch_turnover 0` to keep turnover in the lobby only.

The server keeps up to ten anonymous match scores and one rating in
`mods/mp_bots/scriptdata/bw_form.txt`. A completed match needs 45 seconds
of participation on both sides and three direct eliminations involving
players and bots, or a human objective. It compares direct results,
reciprocal gunfights, points per minute and objective events in the same
match. The first result is neutral. The rating can move one step per
match between -2 and +2. It influences the ordinary roster mix. Bot-only
matches leave the history alone. Individual match totals stay in memory.
Set `bots_skill_balance 0` for the legacy mix without these adaptations.

For an isolated loopback server, `tools/validation/balance.gsc` checks
720 roster combinations, the history window, dominance and streak
boundaries. It requires `bots_test_mode 1` and is excluded from delivery.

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
A pair reserves both openings before leaving. Leave two retry ticks for
temporarily unavailable seats. Bot requests stop at 00:08. At 00:05 voting
closes and the roster freezes. Human connections retain priority.
On an automatically assigned team map, the server plans both sides using
the winner's population target and the players' strength. It keeps pairs
together when space permits. Extra participants on a smaller destination
appear under Reserve, including in free-for-all, which has no team headings.
Returning players use a one-use server-local assignment for the selected
map and mode. In free-for-all, a returning participant uses the stock
Auto-Assign response if the game prompts for a faction. The
fill loop accounts for players still loading and places additional bots
on the lighter side. A new match never inherits scores from the last one.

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

## Private assembly

1. Keep a complete matched input pair. With both applications closed, preserve
   the two mod archives, both IW4x modules, profile files and the server's
   `mods/mp_bots/scriptdata/bw_classes` directory.
2. Run `py -3 -B tools/classic_release.py CLIENT SERVER OUTPUT --oat OAT_FOLDER` on those
   inputs. The command checks the source hashes, emits a common
   `mods/mp_bots/bw_arsenal.iwd` and separate client and server script
   archives, and checks their catalog consistency. Use an empty output
   directory outside this repository. Supply the pinned local OAT tools
   for the paired sprint fastfile. Omitting the option only rebuilds the
   IWD archives. Keep the full lab fastfile as the source for future links.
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
5. Install the same regular DLL, `mod.ff` and common arsenal on both sides and use
   the matching role-specific scripts. Verify the destination hashes. Keep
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
