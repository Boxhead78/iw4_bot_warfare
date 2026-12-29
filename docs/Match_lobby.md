# Match lobby and loading scenes

The private client and dedicated server use the same inventory build. The client
has an additional local camera directory. Game images, profiles and compiled
IW4x modules stay outside this repository.

## Playing between matches

Start the dedicated server as usual with `Start-Server.ps1`. A full match
opens a 60-second lobby after the replay and results. The native script popup
owns the cursor and input until the map changes. Its music loop uses the
active main menu track. The server fades the level track on entry. Static
CreateFX loops are positional, so the inactive intermission camera moves
out of their range after the menu opens. A fresh spawn on the next level
sets the normal view. This does not change mixer settings. The scoreboard
handler yields to the lobby, including when a held scores key is released.
The class editor and player-wide streak packages open through the familiar
menu actions. The leaderboard area uses the connected clients' actual names,
levels and prestige badges. Select a different card to move your vote.
Voting closes five seconds before the next map. Random draws from the other
remaining map and mode pairs. The winning card shows the destination.

The server accepts at most one vote per connected player. Leaving removes that
vote. Equal winning totals give each tied option the same chance. With no
votes the first remaining pair is used. With exactly two maps left, Random draws from those
two. With one left, Random and the default both lead to it. When there are at
least three maps in the catalog the second visible card offers a map from
the least recently played quarter. An explicit win for that alternative
carries the unplayed map over to the first card of the next cycle. Smaller
catalogs offer a single card when only one destination is possible.
The selector never accepts a map name or console command from a player.

* `bots_matchmaking` defaults to 1. Set it to 0 before loading a map to keep
  the usual end-of-match timing.
* `bots_lobby_seconds` defaults to 60. The supported range is 12 to 180.
* A short, manually configured `gametype ... map ...` rotation still works
  without the pool. Independent random rotation, party hosting and explicit
  next-map overrides have their own native paths.
* A round restart, halftime or a side swap does not qualify as a match end.

Bots decide at different times. Their choices reflect map size, objectives,
preferred range and playing style. Some abstain. A longer stay makes departure
more likely. At most about a third of the roster turns over in one intermission,
with a delay before another bot joins. A human joining takes priority.
A returning bot can reuse a name from the server's own list, a personality,
a rank and a calling card. The next map's adaptive capacity still applies.
One-transition records are private server state. No player profile is used
for bot identities.

Only a new connection or a disconnect during this intermission plays the
mounted MW2 player sound for existing listeners. A transport slot can appear
several seconds before the client is ready. `bwl_slots` ties the rows to the
server admission event, so an unfinished load is silent and has no row.
The client reuses the native name and rank for each admitted slot. A row
stays visible until its slot is withdrawn or the menu closes. This covers
the handoff to user maps when the server has already released its transports.
A list refresh, rename or side switch is silent. The event listeners end
before the engine releases slots for a user map. The server reserves time
for replacements before allowing a bot to leave. The last departure is
eligible at 00:10 and the last request for a replacement at 00:08. A late
or blocked request expires, and 00:05 closes the ballot. Player connections
continue to take priority after the bot roster settles.

A map which has not been mounted yet may have no localized title in the
current arena list. The client then looks up the matching local arena's
quoted `longname`. The identifiers used for voting do not depend on these
display strings. Castle and U-Turn are two examples. Stock and DLC labels
use the translated arena name, local base arena or the known map title
before considering a readable fallback. For example, `mp_complex` is Bailout.

A short popup uses native list focus for the mouse wheel. Its click
handler checks IW4's current hit flags because a popup can open under
a stationary cursor before its local variables are initialized. Long
lists retain their own viewport and scroll arrows. A complete class
choice saves immediately. A partial selection can be backed out of
without changing the original weapon.

During a real map change the server keeps the number of human team
members and the expected map and mode for that transition. The first
round waits for that many active human players before starting the
normal countdown. Bots cannot satisfy this check. A missing player
blocks the countdown for at most 90 seconds with the default settings.
A longer `scr_game_playerwaittime` takes precedence. The next restart
and side switch consume no further ticket.

A cold Underground S&D test reached team selection after the former
50-second budget and stayed in spectator mode after choosing a class.
With one returning player and eight bots, delaying team selection to
68.65 seconds put that player in the first round at 69.25 seconds with
the selected FAMAS. The three-second countdown began then. The wait
protects the first round and does not shorten the map loading time.

### Connected transition check

In a 1280 by 720 isolated match, a test player edited the third custom
class on Rust. The test clicked the down arrow four times and the up
arrow once in the weapon list, finished the M27 selection
without attachments or paint, then backed out with Escape. Scrolling
past Osprey Gunner reached the Nuke. The player replaced Reaper with
UAV in the Assault package, returned to the vote and chose Underground.

The next server reported a 23.3 second interval before the player
arrived. The round started 3.05 seconds after that arrival. The player
spawned with the selected M27 and the package contained Hellstorm,
Dragonfire and UAV. In the baseline run the player arrived after the
round had started. This check covers the initial wait, not faster map
loading. A separate client trace resolved all 85 pool titles.

### Wheel input during the vote

The first transition check established that the arrows worked. It did
not distinguish an arrow click from a wheel message. A later control
found that the match input path lost wheel and page keys during
intermission. The same key advanced the same focused menu when passed
directly to IW4's UI. The paired client now routes list keys through
the stock UI handler while the match board is behind a focused list.
This requires a visible, focused list item, an action for that key and
the exclusive UI input catcher. It does not remap any key bindings.

In a 1280 by 720 isolated match, 24 presses from IW4's event queue
reached the UI exactly once each. The 15 Assault inputs included wheel
steps over the rewards and arrows, Page Down, Page Up, End at Tactical
Nuke and Home at UAV. Five successive wheel steps moved the first row
from zero to five and made Reaper available to click. Two wheel steps
in opposite directions selected the second custom class then returned
to the first. Seven more scrolled through the assault rifles, including
the Commando, the bottom page and the return to the top. The test
used the game's own event queue, without desktop input.

A second run at 3440 by 1440 delivered all eleven list inputs once.
Support reached M.O.A.B. and returned to UAV. Specialist moved from
Sleight of Hand to Cold-Blooded and back. With no pointer movement,
four wheel steps below Dragonfire and a click selected Reaper. One
step below the M4 Carbine and a click opened the Commando attachments. The
test backed out of the attachment menu without choosing a new build.
The fifth class spawned with the ballistic knife on Rust. After the
vote, the fourth class spawned with the SMAW on Terminal. The confirmed
Assault package and the balance of 37 points survived both transitions.

### Focus after a scroll

After the list moves, the game can keep its mouse-over flag on the
previous button. The click handler now compares the focused row with
its visible button in the current screen placement. This check is
specific to a mouse click. Keyboard and controller selection work
without a cursor. When changing a class, the preview is restored after
IW4 refreshes the underlying weapon data.

The isolated in-game class editor previously left the FHJ-18 AA in
focus when the test clicked the SMAW after scrolling. The corrected
list reached the last row, the XM25, and opened the SMAW when clicked
near the lower right edge of its own row. Checks included 4:3 and
3440 by 1440, mouse wheel, arrow clicks and keyboard traversal.
Another 3440 by 1440 check selected the Type 25, opened attachments
and returned to its row.

At 1280 by 720, simulated controller samples in a private test client
used IW4x's controller dispatcher. Down moved from the SMAW to the
repeating crossbow, Up returned to the SMAW and A opened its two
designs with the saved Black Ops II choice selected. Both press and
release reached the menu. The test did not use physical input.

## Rotation pool

The launcher builds a shuffled list from [the approved map and mode
pairs](../server/bw_maps.csv), checking the installed map files and navigation
data. `-Preview` returns the complete preferred order and the allowed modes
for each entry without writing anything. `-FirstMap` and `-FirstMode` select
an eligible opening pair. `-DisableGtnw` removes GTNW for that session.

On startup, `userraw/bw_rotation.pool` holds a session identifier, the
expected map count and a line per map with its type, preferred mode and
allowlist. `bw_rotation.cfg` refers to this session. Install the matching
IW4x module with the launcher. An older module cannot read the pool. The
server rejects a missing, stale, malformed or incomplete pool and reports
the problem in the console.

The dedicated module registers each map and its preferred mode in the same
native list used by IW4x's `addMap` and `addGametype`. Only the current map
and three candidates go to the server script. The blind choice stays on
the server until voting closes. Only a card from this ballot may win.
At the transition the engine applies the exact winning mode and map through
its normal handlers. An ordinary round restart consumes no entry.

A skipped card returns to the back of the queue. A played map waits until
the remaining maps have had their turn. The server replenishes and reshuffles
the queue in memory. A fresh cycle never starts with the map just played
when another map exists. Modes are chosen from each map's allowlist, avoiding
the last match's mode, the last mode used on that map and duplication across
the ballot where possible. Less frequently played modes get priority.

## Local camera set

Each map in [the server inventory](../server/bw_maps.csv) has two game-camera
captures. At 3440 by 1440 the screen uses the entire first capture. Narrower
displays use the central part of that camera at full height. Displays wider
than 43:18 get an independently rendered 32:9 projection. The storage raster
and lens aspect are separate. A 32:9 lens stored at 3440 by 1440 recovers the
correct geometry on display, with less horizontal detail than a native 5120
pixel render. Wider ratios still fill the frame by reducing vertical extent.
Loading overlays keep the engine's anchors. Lobby previews sample a smaller
area at their own aspect.

The source is an in-game spectator view with the HUD and weapon hidden in
an isolated client. Use a single 8-bit RGB P6 frame per projection. Inspect
each capture after the intro fades. Check the center, all four edges, map
lighting, visibility of the landmark, foreground obstructions and any UI.
The packer preserves the RGB bytes. Its checks cover dimensions, the
declared projection, payload length and checksum.

```powershell
py -3 -B tools/briefings.py pack $standardFrame "$local/userraw/briefings" mp_rust
py -3 -B tools/briefings.py pack $panoramicFrame "$local/userraw/briefings/wide" mp_rust --wide
py -3 -B tools/briefings.py check $local
```

The two output directories must already exist. The packer refuses to overwrite
a file. A new approved set requires new hashes in
[the camera inventory](../assets/briefings.json). Only the exact qualified
pair for every map can be installed with `tools/deploy.py prepare` and
`--local-briefings $local`. Provide the matching `--inventory-module`
for both installations when upgrading. Existing unrelated files are protected.
Use the normal apply, check and restore workflow from [Inventory](Inventory.md).
The client can fall back to the mounted map art if a local image cannot load.

## Capture and review

The [camera list](validation/briefing_views.csv) records the spectator eye and
view angles reported by the running game. Each pair uses the same pose. For each
map, the two RGB files were matched to the capture records by their decoded
bytes. The private test client used 3440 by 1440, a 78 degree game FOV setting,
automatic aspect for the first pass and 3.5555556 for the second. Match the eye
position in the table after any view height adjustment. Moving dust, water,
flags and lighting mean a fresh capture can have a different file digest.

The render checks include Rust on 1024 by 768 and 2560 by 720 (a windowed
mode added only in the test client) and a complete Rust to Highrise transition
at 3440 by 1440. A sequence of 29, 19, 10 and 18 sampled loading frames,
respectively, retained the projected source throughout each load. Tests used
a central strip across the frame, avoiding the headings and progress bar,
plus visual review of full frames. The 32:9 run establishes framing at that
aspect. No physical 5120 by 1440 display was used. The C++ projection test
also checks the bounds and aspect for 110,222 width and height combinations.

## World sound at the end of a match

The vote can begin while map effects are still firing. The server
stops ambient playback and moves the inactive listener away from local
emitters. On Bog, that alone left audible impacts at a listener height
of 24,001 units. A controlled test isolated these to 3D audio. The
countdown itself belongs to the deliberate final ten seconds.

The client requests a free native volume layer when the actual
intermission board is on screen. It fades spatial channels over 100 ms
and retains the normal 2D goals. The game still owns the menu, music,
timer and roster cues. The client never changes the player's volume
dvars. It only clears a layer that still matches its own channel targets.
A level load can already have released it.

A Bog Headquarters trial without music previously contained audible
impacts throughout the 12-second measurement interval. With the new
mix, all ten clock tones matched the original reference. Between
those tones the mono fold-down peaked at one unit out of 32,768.
A separate Bog trial had music, an exit at 00:10 and a replacement
at 00:08. Both roster sounds matched their isolated references once,
1.98 seconds apart. The visible list remained stable from 00:05 to
00:01. The client joined Rust with the selected class in both runs.

A third pass went from Rust Team Deathmatch through a 22-second board
to Search and Destroy on Toujane. The Rangers used the selected custom
slot before the countdown ended. Compare the normal cue to a separate
reference triggered 5.32 seconds later. Five consecutive 350 ms windows
correlated above 0.98. A test explosion 220 units away was audible after
the change. The two Bog runs above used eight bots. The Toujane run
used six. This sample did not reproduce an intermittent music loss.

The Bog tests were local, controlled votes with one human client, eight test
players and a shortened 31-second room. Tests that isolate audio channels
in developer mode are separate from regular-mode acceptance. The client
disconnected on the developer-mode restart. The two regular-mode runs
above completed the transition.
