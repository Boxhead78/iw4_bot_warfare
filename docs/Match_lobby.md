# Match lobby and loading scenes

The private client and dedicated server use the same inventory build. The client
has an additional local camera directory. Game images, profiles and compiled
IW4x modules stay outside this repository.

## Playing between matches

Start the dedicated server as usual with `Start-Server.ps1`. Its generated
`sv_maprotation` supplies both the map and its mode. In the default configuration
the end of a full match opens a 60 second lobby after the replay and results.
The class editor and player-wide streak packages open through the familiar
menu actions. The leaderboard area uses the connected clients' actual names,
levels and prestige badges. Select a different card to move your vote.
Voting closes five seconds before the next map. Random draws from the other
remaining map and mode pairs. The winning card shows the destination.

The server accepts at most one vote per connected player. Leaving removes that
vote. Equal winning totals give each tied option the same chance. With no
votes the first remaining pair is used. A rotation with fewer than three
alternatives only offers the available choices. A skipped map returns to
the queue. The list is replenished from the server rotation as it runs down.
The selector never accepts a map name or console command from a player.

* `bots_matchmaking` defaults to 1. Set it to 0 before loading a map to keep
  the usual end-of-match timing.
* `bots_lobby_seconds` defaults to 60. The supported range is 12 to 180.
* The lobby expects the launcher's ordered `gametype ... map ...` pairs.
  Private parties, independent random rotation, malformed lists and preexisting
  next-map overrides retain the engine's control.
* A round restart, halftime or a side swap does not qualify as a match end.

Bots decide at different times. Their choices reflect map size, objectives,
preferred range and playing style. Some abstain. A longer stay makes departure
more likely. At most about a third of the roster turns over in one intermission,
with a delay before another bot joins. A human joining takes priority.
A returning bot can reuse a name from the server's own list, a personality,
a rank and a calling card. The next map's adaptive capacity still applies.
One-transition records are private server state. No player profile is used
for bot identities.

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
