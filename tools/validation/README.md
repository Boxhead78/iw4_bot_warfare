# Local validation and recovery

The [German report](../../docs/Pruefbericht.md) explains the measured results. [Public tables](../../docs/validation/) contain anonymous counts, rates and checksums. Private server files, game data and raw player logs stay outside this repository.

## Offline checks

Use Windows with Python 3.10 or later and `psutil`. NumPy is only needed to recalculate the paired intervals. The offline unit tests also compare the approved rotation with the result tables, hashes and navigation graphs in this checkout. Run these commands from the repository root. Set `$work` to an existing private directory outside the checkout. The installer refuses to build inside the repository, including in unit tests.

```powershell
$suite = (Resolve-Path -LiteralPath 'tools\validation').Path
Push-Location -LiteralPath $work
try {
    py -3 -B -m unittest discover -s $suite -p 'test*.py'
    if ($LASTEXITCODE) { throw 'Offline validation failed' }
} finally {
    Pop-Location
}
py -3 -B tools\validation\intervals.py docs\validation\balance_matches.csv "$work\intervals.csv"
```

The latter reproduces 10,000 paired resamples, with replacement within each map and mode. It preserves the number of matches per group. The observations are match pairs. The shot and kill counts inside one game are correlated.

### Classic intermission

Run the lobby and packaging tests from a private work directory with
the repository's `tools` and `tools/validation` on PYTHONPATH. Build the
standalone C++ check there using a C++20 compiler and assertions enabled.
It exercises the actual roster reader, placement, selection, stale slot
handling and automatic report against small stand-ins for the game UI.

```powershell
py -3 -B -m unittest test_matchmaking test_classic_room test_classic_lobby test_classic_barracks
cl.exe /nologo /std:c++20 /EHsc /utf-8 /DNOMINMAX "$suite\test_classic_room.cpp"
if ($LASTEXITCODE) { throw 'Room build failed' }
.\test_classic_room.exe
if ($LASTEXITCODE) { throw 'Room regression' }
```

In the game, compare an entry-level and a max-rank test profile. Check the
automatic report and the manual button, including F1, each page and Back.
Check the locked class picker, earned items, title and emblem, changes to
a custom class on the next map, the reward editor and the Barracks paths
through challenges, records and read-only Prestige progress. Check the
normal front end retains Enter Prestige and its administrative controls.
A player card in the match has no stat edits,
voice actions or human team invitations.

Track each admission and departure around a two-bot party change. Check
the visible player count and the two distinct original sounds against
actual connections. Exercise a full roster, the last accepted change,
an attempted late change, side switches, a smaller and a larger destination,
and a map from the full rotation. Compare the roster at 00:05 with 00:01
and the players on the next map. Only count real map loads as travel tests.
Keep the game captures and any private probe outside the repository.

### Equipment motion

With an x64 Visual Studio developer shell, point `$work` to an empty
private build directory. This standalone test compiles the same source
as the release with small fixture models. Keep assertions enabled.

```powershell
$motion = (Resolve-Path -LiteralPath 'tools\validation\test_equipment_motion.cpp').Path
Push-Location -LiteralPath $work
try {
    cl.exe /nologo /std:c++20 /EHsc /permissive- /W4 /WX /Od /MT $motion
    if ($LASTEXITCODE) { throw 'Motion check did not build' }
    & .\test_equipment_motion.exe
    if ($LASTEXITCODE) { throw 'Motion check failed' }
} finally {
    Pop-Location
}
```

Check independent players, the event counter wrap, rebuilt player objects,
the six-barrel firing interval, the loader path, an interrupted reload,
replay rewind and an unrelated model. Include slow frames, a second press
during rundown and a change of first-person subject. Review the real
first-person, external and replay views separately.

For the Death Machine, sample the final barrel orientation relative to its
parent every rendered frame through hip fire, aimed fire and release.
Measure the unwrapped angle. A tag returning to bind between two advancing
samples fails the test even if the six barrels look similar. Check the
first draw separately. A tap plays a report, a burst adds one motor and
release. Check the positional and owner channels independently in the
mixer and in isolated recordings. Repeat with a weapon switch, a death
and no remaining rounds. Confirm the original class ammunition survives.

Run `tools/validation/test_replay_motor.cpp` with the same compiler flags.
The mixer fixture checks inactive voices, multiple shooters, a different
mod, clock rewind, an interrupted burst and playback on the last 2D
channel. In the real client count distinct reports. Confirm a single
sustained layer from the second shot, one natural rundown and no motor
after the first rendered frame outside a skipped camera. Repeat with
the score limit triggered during the burst. Compare the entire sequence
in slow motion, including shots after the winning impact. An alias lookup
or successful server request cannot establish playback.

## Keeping test clients separate

Use `client_isolation.overlay` only on a private checkout with exclusive
build access. Give each lab a unique slot, a marked game directory and
distinct local ports. Its singleton, both IPC endpoints and persistent
identity must belong to that slot. Test clients neither register a URL
handler nor publish Discord activity. Call `client_isolation.verify` on
the resulting DLL before starting it. Confirm the test log contains no
presence connection and that the ordinary client remains closed. Keep
the original authentication and the release build intact.

Launch the isolated client only through a dedicated, single-purpose
launcher process. Use `isolated_desktop.isolated_desktop()` around
creation and the complete lifetime of its child. Pass the yielded
station and desktop together in `STARTUPINFO.lpDesktop`, preserve the
context's environment, hide the window and keep the game windowed.
A hidden window alone can still affect the interactive mouse.

First validate the same launcher with a disposable Python child running
`isolated_desktop.verify_child()`. The test client removes raw mouse
handling and recentering. It checks its own desktop and noninteractive
station, opens a reduced handle, sets it and checks the actual access
mask before client input starts. The launcher cannot infer that mask
from its own handle. Windows can grant a process more rights at startup.

Use `BoundsCheck()` before launch, `guard.wait(wait_ms, timeout_ms)`
while waiting and `guard.check()` at exit. The callback waits on the
exact private process handle and returns the Windows wait result.
Supervise the complete test. Abort the private child if validation fails.
Never move, release or reset the user's cursor, and never fall back to
an interactive station. The bounds check only reads the clipping rectangle
and virtual screen dimensions. It does not record pointer positions or
keyboard events. These safeguards belong exclusively to the validation
build and launcher.

## Installing a verified release

For a fresh deployment, set `$client` and `$server` to distinct IW4x installations. Each needs its existing clean `mods/mp_bots/z_svr_bots.iwd` and stock navigation. The server needs its local `Unlinker.exe`, `DedicatedServerBots.bat`, `userraw/serverbots.cfg` and `mods/mp_bots/bots_names_raw.txt`. Use a private `$work` on the same volume as both games, outside both installations and the repository. Close both games before applying or restoring a release.

Use local port folders under `$inputMaps` with the revisions in [ports.json](../ports.json). Each folder holds the map's fastfile, load fastfile, IWD and arena file. The staging tool checks file digests, updates the game types and team metadata, and excludes the unrelated audio track from the winter Bakaara archive. No map files are distributed here.

```powershell
py -3 -B tools\stage_ports.py "$inputMaps" "$work\stage"
py -3 -B tools\deploy.py prepare "$work\recovery" --client "$client" --server "$server" --staging "$work\stage"
py -3 -B tools\deploy.py apply "$work\recovery"
py -3 -B tools\deploy.py check "$work\recovery"
& "$server\Start-Server.ps1" -Preview -FirstMap mp_shipment -FirstMode dm
```

Check each exit code before continuing. Use a fresh staging directory and a fresh recovery directory for `prepare`. The optional `--baseline` accepts a private JSON list of `[role, relative_path, sha256]` from the initial backup. The installation plan rejects an existing port directory with contents and any unexpected change to a managed target. Keep the **recovery directory**, including `plan.json`, `originals` and `packages`. Repeating `apply` after interruption uses verified sources. To undo the managed files, run the following command separately.

```powershell
py -3 -B tools\deploy.py restore "$work\recovery"
```

Restoration checks all current hashes first. It copies back replaced files and moves only unchanged additions to `recovery\withdrawn` on the same volume. Empty port directories may remain. A separately edited managed file stops the operation before replacements. Local settings, game logs and the runtime rotation and name files generated by a later server launch are outside this transaction.

For ordinary play use `Start-Server.ps1`. The script reads only the local batch launcher settings. `-Preview` writes nothing. `-DisableGtnw` omits the zone mode for that launch. `-FirstMode` and `-FirstMap` select an eligible opening pair. The [dedicated map pool](../../docs/Match_lobby.md) includes every eligible row for the full session. Use the paired module and launcher.

Build `test_rotation_pool.cpp` and `test_replay_labels.cpp` separately in C++20 with assertions enabled. Run `Test-Rotation.ps1` and `Test-ServerLaunch.ps1` on both supported PowerShell versions. The larger catalogs in the pool tests contain synthetic identifiers. Only the [isolated rotation log](../../docs/validation/rotation_pool.csv) describes actual map loads. Read the [validation report](../../docs/Pruefbericht.md#kartenpool-und-spiellobby) for the shortened match sequence, live input and sound checks.

## Updating an existing installation

When the map collection, adapters and launcher are already installed, update the
[arsenal](../../docs/Arsenal.md) in a **new** recovery directory. Keep the
earlier recovery data for map installations separately.

```powershell
py -3 -B tools\deploy.py prepare "$work\equipment" --client "$client" --server "$server" --packages-only
py -3 -B tools\deploy.py apply "$work\equipment"
py -3 -B tools\deploy.py check "$work\equipment"
```

Each installation gets four files under `mods/mp_bots`. The two
`z_svr_bots.iwd` files retain private entries from their respective installations.
The shared files are `bw_arsenal.iwd`, `mod.ff` and `bw_assets.iwd`. The class
editor loads from the mod. When upgrading, an earlier loose copy in
`userraw/ui_mp/bw_loadouts.txt` moves into recovery only if it matches the
previous package exactly. An unrelated loose file blocks the update. The
launcher, geometry, waypoint data and private preferences in
`scriptdata/bw_classes` remain in place.

### Optional mounted shepherd

For the 85-map rotation, append `--native-hounds` to **prepare** to use an
existing IW4x model and clips on every approved map. The two installations
must have matching catalogues, the expected local DLC zone and the checked
port files. Without the option, the supplied rig remains available.

This opt-in changes shared map metadata. For 59 standard maps a dependency
lives in the mod's base map list. Two maps already mount the dog. For each
of the 24 ports the game reads the adjacent `.arena` even outside this mod.
Both copies of each existing file are backed up and verified during prepare,
before apply can write a single reference. Preserve the recovery directory.
Use `restore` against that same directory to reverse this release, including
the metadata. A later update should use the same option. Rolling back an
update to a previous opt-in build keeps that build's existing references.

Use a separate private, paired installation for the rig exercise. Build the
script archive with `--probe hounds`, keep the verified media and menu
packages and set `sv_lanonly 1`, `bw_survey_hounds 1`, four bots and TDM.
Append a sentinel map after the requested rotation and name it in
`bw_end_map`. Archive `scriptdata/bw_hound_test.log` per batch together with
a `rotation.jsonl` containing the map, mode, max_bots and replies from LAN
polling in order, excluding the sentinel. Include the transition from
`mp_nightshift` straight to `mp_nuked` within one batch. Run
`py -3 -B tools/validation/field_survey.py <new.csv> <batch1> <batch2> ...`.
The check requires a clear test line, expected head joint, subsequent hit on
the intended body, expected runtime waypoint count and all 85 distinct maps.
The rig exercise does not assess pursuit or contact animation.

Set `bw_survey_pools 1` in the same LAN exercise and capture the dedicated
server's `-stdout` stream as `stdout.txt` in each batch directory to include
asset capacity. Pass `--pools` to `field_survey.py` with a separate output
file. This retains the rig checks, pairs each engine `listassetpool` report
with its map and records used slots and limits. Keep build, language and
packages constant across batches. A normal sentinel at the end of each
batch is excluded. Counts refer to those loaded assets at sampling time.
Memory consumption, client limits and peaks later in combat need separate
checks.

## Engine trials

Use the normal `+map_rotate` start on Yemen when its shared dependency is
active. On both tested builds, loading that combination with `+devmap` can
terminate the dedicated process with 0xC0000005 during the next map change.
The same fault occurred at normal speed with that command. Removing only
the dog scripts from consideration did not prevent it. On r5550 the
[rotation code](https://github.com/iw4x/iw4x-client/blob/r5550/src/Components/Modules/MapRotation.cpp)
dispatches another developer load while cheats are enabled.
`run_matrix.py` now selects the playing server's normal 1x rotation path for
this case and logs the requested speed, effective speed and launch command.
This avoids the failing developer path. The engine is unchanged.

Use isolated LAN copies with distinct ports, synthetic names, an independent mod, configuration, logs and writable script data. Never run a test probe on the playing client or public server. Choose a new output directory for each run. Combat, scenario and traversal require different packages. Set `$base` to a clean play IWD and `$adapters` to the local `recovery\adapters` directory. The base must be an uninstrumented package. The build tool rejects a test package as a production base.

```powershell
py -3 -B tools\build.py "$work\combat\z_svr_bots.iwd" --base "$base" --adapters "$adapters" --probe objectives --probe profile
py -3 -B tools\build.py "$work\drill\z_svr_bots.iwd" --base "$base" --adapters "$adapters" --probe objectives --probe scenario
py -3 -B tools\build.py "$work\walk\z_svr_bots.iwd" --base "$base" --adapters "$adapters" --probe traverse
```

Each test root below is a disposable game copy with the corresponding package installed in `mods/mp_bots`. Give each a `ready.txt` file containing `Fresh isolated test instance`. Matrix and traversal copies have no `Start-Server.ps1`. The separate launcher test uses the real project launcher with LAN-only settings. The matrix runner sets the local loopback address, applies shortened limits, archives existing private logs and waits for a new map. Speed 1 uses normal map rotation. Higher speeds use development mode, which can affect rewards and timing. Use the optional process-local `BW_TEST_CPUS` variable only if you need to restrict worker CPU affinity.

```powershell
py -3 -B tools\validation\run_matrix.py --root "$combat" --output "$work\games" --maps mp_creek --modes dom gtnw --spawn-check --late-hud
py -3 -B tools\validation\run_matrix.py --root "$drill" --output "$work\missions" --maps mp_creek --modes dom gtnw --scenario
py -3 -B tools\validation\run_matrix.py --root "$drill" --output "$work\radios" --maps mp_creek --all-hq
py -3 -B tools\validation\run_matrix.py --root "$drill" --output "$work\taps" --maps mp_hardhat --modes sd dd sab --bomb-feint
py -3 -B tools\validation\traversal.py "$walk" "$work\visits" mp_creek
py -3 -B tools\validation\replays.py "$work\games" --csv "$work\viewers.csv"
```

### Faction music and HUD sounds

Use a combat test package with the intended private audio fastfile in the
LAN copy. A complete run visits the selected map and a rotation target.
Pass both names when checking a single log. Runs that start on Rust finish
on Terminal. Other starting maps finish on Rust.

```powershell
py -3 -B tools\validation\run_matrix.py --root "$combat" --output "$work\music" --maps mp_toujane_v2 --modes war --music
py -3 -B tools\validation\check_music.py "$work\music\mp_toujane_v2\war\audit.log" --maps mp_toujane_v2 mp_rust
```

The observer checks both factions' spawn, victory, defeat, lead and
trailing aliases, the six suspense cues, the nuke and both HUD text
effects. An intentionally absent alias must fail on every load.
The checker rejects missing or duplicate events and mismatched groups.
Test audible playback separately on a real client across successive
rounds, including each side of a team switch, death and the final result.

### Trial types

- **Combat** keeps the AI, measures movement, shots, objectives, outcomes and transitions, and records the last eligible opponent kill independently. With `--late-hud`, the LAN observer stages a prior death prompt, a nested bot menu and a stale award on one test client. It also registers late results on all test viewers. The replay check compares the result boundary, title, countdown lifetime, slow motion and cleanup with the recorded frames. Camera state and HUD events cannot prove the final rendered frame.
- **Late archive trim** adds `--archive-trim` to a combat run with a five-second replay. The LAN observer shortens one synthetic viewer's snapshot history by 600 ms before slow motion and another 200 ms during the ramp. The check requires two confirmed changes, a consistent timeline for every viewer and a single presentation. A camera with too little pre-impact history cannot exercise this case. Run a control match without the option as well.
- **Scenario** directs actual bots to objectives with competing combat and strategy threads disabled. The game must accept interactions and award points. A controlled route establishes feasibility. Use `objective_play.py` to measure unscripted performance separately.
- **Traversal** moves bots to actual waypoints. The optional `--edges` file maps map IDs to arrays of ordered node pairs. In that exercise the bot first walks to the source normally, then the fixture selects the requested adjacent leg. A failure to enter the source is distinct from a failed crossing. `route_proof.py` expects a map-indexed JSON object with `first` and `retry` lists of relative trial directories. It checks every requested node against the exact CSV and the recorded arrival coordinates.
- **Release** uses `campaign.py INDEX WAYPOINTS OUTPUT`. The private index maps each map ID to a `kind` and `trials` object covering every mode. A trial requires `first`, a separate `drill` for objective modes, `circuit` for HQ, and an optional `sample` list. `repair` is reserved for a verified repeat of a known posthumous bomb replay failure. Paths are relative to the index. The aggregate export retains the measured waypoint count and the release count separately. Review all outputs and the return code before updating the approved rotation.
- **Usermap transitions** can be checked on a private server with a launcher rotation that includes a stock map followed by a port. Time each transition from `Rotating map` to the destination waypoint load. Capture the process read counters independently. With the observer on a LAN server, `bw_rotation_test 1` exempts one synthetic slot from Bot Warfare ownership at intermission. Compare `exempt_slot` with the `port_rotation` release count and the next map's connections. This does not measure a remote player's timeout.
- **Stability** uses `soak.py ROOT OUTPUT --mode gtnw --map mp_creek --minutes 45 --transitions 11` on a separate marked copy. See `inspect_root` for the private 18-bot settings. A transition counts only once the next map reports ready. Repeated rounds on the same map are grouped. Use `Test-Rotation.ps1 -Launcher PATH -Iterations 350` for read-only preview statistics. Use `-WithoutNukeMode` on that test script to exercise the launcher's `-DisableGtnw` flag.

### Objective points in HQ and Global Thermonuclear War

Use a current build with `--probe scenario` on a private copy. The following
drill equips six synthetic players with Support, disables competing combat
and lets the normal game triggers decide which players receive credit.

```powershell
py -3 -B tools\validation\run_matrix.py --root "$drill" --output "$work\credit" --maps mp_rust --modes koth gtnw --capture-check
py -3 -B tools\validation\analyze_armory.py "$work\credit\mp_rust\koth" "$work\credit\mp_rust\gtnw"
```

The check compares each native capture award with a single package point for
the same slot in the same frame. HQ must include a capture and a destruction.
GTNW runs through full capture. The scorer compares the winning team and the
player launching the nuke with all six victims in the first game. Keep
`games_mp.log` and `bot_ai_test.log` beside `audit.log`. Some builds omit bot
records in the native log. The bot log must pair each kill with the
corresponding death at the time of the win. If the game records the player
events as well, both sources must agree. The scorer exports counts only.
A timeout, duplicate credit or a missing death fails the check.

## Arsenal exercises

Build the following pair **only** for a marked LAN lab and place both archives
in its `mods/mp_bots`. The client-facing package is identical to play builds.
The scripts in the other archive here are instrumented. Keep both the lab's
configuration and the generated logs private.

```powershell
py -3 -B tools\build.py "$work\armory\z_svr_bots.iwd" --base "$base" --probe equipment
py -3 -B tools\build.py "$work\armory\bw_arsenal.iwd" --menu --iw4x "$lab"
py -3 -B tools\validation\run_matrix.py --root "$lab" --output "$work\fight" --maps mp_rust --modes war --bots 16 --equipment 1 --late-hud
py -3 -B tools\validation\analyze_armory.py --match "$work\fight\mp_rust\war"
py -3 -B tools\validation\run_matrix.py --root "$lab" --output "$work\transfer" --maps mp_rust --modes war --bots 18 --equipment 17
py -3 -B tools\validation\analyze_armory.py "$work\transfer\mp_rust\war"
```

The shared archive includes progression tables generated from the local IW4x
unlock configuration. Keep it private. When deploying the two copies,
`tools/deploy.py` checks that all mounted base tables match before writing
either installation. The deployment neither opens nor rewrites player saves.

| Probe | Exercise |
| ---: | --- |
| 1 | Unassisted combat, inventory, events and replay cleanup |
| 2 | Quick weapon panel and reset |
| 3 | Package, death, score reset and M.O.A.B. |
| 4 | Field deployment, collection and native action-slot activation |
| 5 | Controlled remote inputs |
| 6 | Ready reward selection and queue ordering |
| 7 | Weapon invalidation, player package retention and a map rotation |
| 8 | Catalogue, primary and secondary loadouts |
| 9 | Base, single and double attachment variants |
| 10 | Controlled counterfire |
| 11 | Grant specified rewards at the start, then permit combat |
| 12 | Hardline, assists, objectives and same-life scoring |
| 13 | Armor absorption and depletion |
| 14 | Draw, model, tag, sight, trigger, fire and reload checks on every generated variant |
| 15 | Weapon XP thresholds, draw, firing and downgrade with test inputs isolated after spawn |
| 16 | Class transaction validation and physical spawn |
| 17 | Simultaneous menu frames, invalid input and recovery |
| 18 | All three starting sets and each package reward XP boundary |
| 19 | Specialist perk state at each point, Hardline, death and restored class perks |
| 20 | Map support, airspace, native helicopter paths and crate delivery |
| 21 | Restore weapons and preserve the player package through perk, attachment, rank and slot changes |
| 22 | Draw three eligible bot rewards for every package at nine ranks |
| 23 | End a short Team Deathmatch with a native helicopter kill |
| 24 | Reload each profile with its companion weapon and check both ammo reserves |
| 25 | Point grants, duplicate spends, demotion, prestige separation and invalid account data |
| 26 | Recon splash reports and Marksman identification with aim, smoke and cover controls |
| 27 | Bot profile eligibility, stable draws, attachment retention, issue and launcher exclusion |
| 28 | Primary finishes, exact headshot gates, class transfer, model identity, revalidation, secondary exclusion and private record parsing |
| 29 | Per-cartridge reload, reserve conservation, interrupted reload and shot with the standard and extended capacities |
| 30 | Ammunition after a native-to-custom weapon exchange with and without Scavenger Pro |
| 31 | Measure live magazine and reserve transfer on partial and empty reloads with and without Sleight of Hand |
| 32 | Two test bots on Rust in Team Deathmatch. Verify aimed and hip damage, ammo and alignment for every BO2 KSG configuration. Allow at least 2 minutes of game time. |

For probe 30 use 12 bots and allow two minutes at normal game speed.
Each standard, single and double attachment configuration is issued twice
to a test client. The first pass checks loaded and spare rounds. The second
pass enables the extra ammo perk through the game and expects full reserve
without changing the magazine. Both passes check that class weapons inherit
perks in the engine. Never enable equipment tests on a live server.

For probe 29 use four bots and allow a full minute on a small map. Each
bot runs a subset of the weapons using individual inserts. For each
capacity the test reloads from one remaining round, then repeats the
test and requests a shot after the first insert. Review reload_sequences,
reserve changes, the first-insert time and the final clip together.
The analyzer counts inserts actually received before the shot. A completed
reload followed by a shot does not qualify as an interruption.

Pass e.g. `--exercise ims,sam,vest` for probes 4, 5, 10 and 11. Choose IDs
appropriate to the exercise, such as `reaper,remote,recon,assaultdrone` for 5.
For 4, test compatible combinations in separate rounds, for example
`airdrop,sentry`, `precision,bomber` or `osprey,escort`. For native rewards
the fixture uses the action-slot weapon, throws a marker or confirms the
target if required, and checks that the game consumes that exact entry.
Competing calls can block each other when airspace is occupied. Inspect
`native_actions` and `failures` together. The run manifest records requested
reward IDs in slot order so missing calls cannot silently pass.

For probes 1, 4 and 11, `native_watchers` counts installations of the observer
on the 15 distinct stock handlers. The two UAV prices use the same handler,
as do Chopper Gunner and the Osprey gun seat. The LAN observer delegates the
call with its original arguments, records the return, then verifies removal
of the very same inventory ticket one server frame later. `native_uses`
counts the resulting package IDs. The observer excludes unrelated rewards
from pickups. `native_retries` counts a handler returning false, even if a
later attempt succeeds. Requests rejected before the handler are outside
that count. No observer, recorded as zero, means use is unknown for this
metric. Check `failures` before using any counts. Only probe 1 observes
unassisted earning and use. Probe 11 supplies a reward at spawn and lets
the bot decide what to do next. With probe 11 only, put two IDs in one
slot with a period, for example `--exercise emergency.radar,sentry.dogs`.
That queues both rewards for the same bot. The audit requires both grants.
Compare `bw_deployed` against the exact slot and `hardpoint_used` time to
distinguish a blocked marker from an item deployed after a successful throw.

Probe 10 assigns a fresh enemy shooter to each deployed device. Use enough
players on both teams (e.g. 14 players for four devices) and allow 9.6 seconds
per device after setup. Every shooter must survive and register positive
damage on its own target. After a denied SAM placement, only the frozen test
actor moves to an outdoor waypoint to try again. A lost item, missing target
or crossfire casualty fails the run. Older counterfire logs without the hit,
death and shooter columns must be rerun before they can pass.
For 19, odd-numbered players are given Hardline. The test samples the actual
engine flags for ten perks and two additional script states before scoring
and at each of eight points. On
respawn the flags must match the new class even if a bot switched classes.
For 20 choose one of the following with `--exercise`.

* `scan` checks the 38 available callbacks, including the bonus, at two
  points during initialization. It checks all four helicopter node types.
  At up to 112 connected waypoints it compares the original sky trace and
  Reaper viewpoint with the active code. A new clear site must reach the
  configured upper plane with enough room for the drop. The map needs at
  least one open site, a viable bot approach and one sight line. It also
  evaluates the bot's five-ray shelter test. A scan alone proves neither
  flight nor delivery.
* `heli`, `pave` or `osprey` exercises the action slot and follows one
  aircraft. The analyzer needs at least twelve position samples, movement
  over 1,500 units and line of sight to an opponent. Pave Low needs both
  turrets. Osprey needs a gunner and one to four cargo releases.
* `escort,reaper` moves frozen actors to connected outdoor locations.
  The escort must create supply crates and the Reaper must acquire its
  own targets and fire one to twelve missiles. The number of impacts must
  agree with the number of launches. The actor teams, pilot, perks, sight
  tests and ammunition rules still apply.
* `emergency` uses the real marker for the four-crate drop. Each distinct
  crate must transition from flight to a landed package with its original
  cargo. Opening all four crates is a separate gameplay check.
* `airdrop`, `sentry` or `airdrop,sentry` tests the real native marker and
  tracks each crate through flight, landing and capture. The frozen thrower
  tries the bot's usual sky and cover search. If there is no candidate it
  can move to another waypoint. `marker_target` and `marker_result` record
  the approach distance and the eventual error. The fixture moves
  the frozen recipient to a nearby standing position and holds Use only
  after checking the landed item against a connected, visible waypoint
  within 256 units and 80 units of height. A surface under the playable map
  cannot pass on standing room alone. The manifest requires a `crate_route`
  for each claim. The last two flags mark a paired Yemen signal and a
  below-street recovery, respectively. Ammo refills use an emptied reserve.
  The analyzer checks the resulting inventory against that crate's identity,
  reward and owner.
* Add `--walk-crates` to a native delivery exercise to release the thrower
  at landing. The actor chooses a crate, plots a path and holds Use through
  the play code. No placement command runs on the way to the box. A valid
  approach starts at least 100 units away, includes actual walking steps
  and ends with eight or more Use samples within normal reach. The analyzer
  also checks the largest single step and matches the actor and crate to
  the native reward receipt. This test isolates walking from combat.

Probe 7 needs a rotation with a second map. Check `map_package` on the next
map even if the first map reported all three local checks. The account
preference must survive a stale weapon, a change of slot and the rotation.

Use 12 bots for probe 12. The first six exercise the three packages. Each
needs a hostile player outside the first six slots for the callbacks that
check kill credit. Six bots alone cannot produce a complete result.

Use probe 21 without `--exercise`. This checks eleven stages on each test
client, including an equipped Bling class, a switch to One Man Army, a
return to a regular perk, conflicting live frames, a changed base weapon,
an unknown token, lower XP and a return to the original unlocks. It calls
the preference decoder with in-memory records. Bot clients cannot save to
the server's class preference folder.

Probe 22 tests eight draws per package at each of levels 3, 4, 8, 14, 30 and
70. It uses the unrestricted bot item pool. Level 3 must give no package.
Every higher level needs three distinct unlocked items at compatible costs.
Allow at least 30 seconds of match time for each bot to complete its draws.

For probe 23 use Team Deathmatch with `--exercise heli` or `--exercise pave`
and a full 16-bot roster. The fixture awards one aircraft to the first
player. The native pilot must score a kill. The observer checks the
vehicle owner and life, director's camera entity, the Assault chain point,
unchanged direct counter, round winner and one replay per participant.
This check fails if a different event ends the game.

For probe 24 use 12 bots and a Team Deathmatch time limit of at least
one minute. Primary profiles pair with the MP9 32. The additional sidearm
pairs with the FAMAS Auto. Both ordinary and
extended magazines are tested. The actor reloads its primary, switches
and reloads its secondary. Each reload must fill only that weapon's
magazine, conserve rounds and leave the other slot unchanged. Belt-fed
weapons start the exercise with seven reserve rounds beyond a full box
and get time to complete a cover reload. For probe 14 compare every
primary finish and the base secondary model. A platform may contain
unused camouflage models even when the class does not allow them.

Run flight and delivery tests separately with at least two active teams.
An occupied landing area or an indoor throw may lose the marker. Check the
per-map diagnostic events before deciding whether to repeat a test.
Only 1 and 11 allow `--package-chance`. For 14 use 16 players and for 17 use 18.
Run controlled tests separately from natural rounds. Only a natural match
can be used with `--match`. The analyzer checks device and replay lifecycles,
inventory, and completeness of exercises 14-24. The run records the menu
archive's `mp/bw_bling.csv` mode. Standard and expanded inventories have
different pair coverage. Older logs without a mode used the full catalog.
Probe 21 verifies both orders of one enabled pair, an unavailable saved
pair and an attempt to apply that pair through the live menu. It also checks the results
of 2-10, 12 and 13, including quick menu class resets, Hardline, M.O.A.B.
activation, remote exit, counterfire, armor depletion and reward ordering.
Review the event log for details such as supply drops, pickups and impacts,
and inspect the quick panel separately. A rotation by itself proves only
that the server reached the following map. Front-end button behavior and
post-spawn client responsiveness also require a client test.

### Menu text and native headings

To check the generated editor and common quick-menu combinations, pass one or
more paths to the installed IW4x language zones. Use the private local stage
files. The checker reads character advances in memory and prints counts or the
offending labels.

```powershell
py -3 -B tools\validation\menu_layout.py "$client\zone\iw4x\stage\english\localized_code_post_gfx_mp.ff" "$server\zone\iw4x\stage\german\localized_code_post_gfx_mp.ff"
```

This checks UI scale and space for the level and lock indicators. User-supplied
class names, translated stock strings, art, live HUD layers, display scaling and
mouse or controller navigation need separate checks. The offline unit tests
also check that every page keeps its game title as the user navigates.

## Remote replay regression on Rust

Choose `--equipment 33 --maps mp_rust --modes war --bots 16` with the
equipment probe in a private LAN copy. Keep the five-second final camera
enabled. The exercise drives an RC-XD along a fixed line, triggers it and
waits until its operator has returned to the rifle before ending the match.
The trial supplies the reward. Do not count this as an earned streak.

Check the same operator and vehicle action in the start, impact, release
and opposing kill records. The same camera entity must be retained for
the archive. All spectators must follow the correct attacker, see the
duration and return cleanly. A reload of Rust is a failure even if its
second match eventually advances to the sentinel map. Review both
`analyze_armory.py` and `replays.py` for this test.

## Check sight alignment in a disposable client

Use a separate test mount and an empty directory outside the game. Run
`blender --background --factory-startup --threads 1 --python tools/validation/sight_fixture.py -- ABSOLUTE_TEST_FOLDER`.
In the test build only, substitute the generated models and textures for
the G3. Keep the same hand rig, animation names and ADS parameters as the
weapon being checked. For other animation sets point only the disposable
view model reference to `viewmodel_bw_g3`. Do not deploy the fixture.

Record numbered game-rendered PPM frames locally and log the order and
timing of fully aimed poses. With NumPy, OpenCV and Pillow installed, run
`py -3 -B tools/validation/sight_projection.py FRAME_DIRECTORY --gap 62`.
Match groups back to the recorded poses. Use at least two samples per
pose. The five colored marker pairs allow for camera roll. Three pairs
at distinct depths are required for an estimate. In the exported scene,
the approximate height of the line of sight is `height + tilt * x`.
Check again in the game with the shipping model, including its rear
sight, front post, optional optic and reload. Rebuild and compare the
production manifest before any deployment.

The [r5550 observations](../../docs/validation/aim_poses.json) cover 21
poses at 1280 by 720. The estimates are initial placement aids. Idle
motion and pixel sampling can still move a sight by a few pixels.
The [additional sample set](../../docs/validation/aim_poses_more.json)
covers 37 combinations, including the RPD, M240, SPAS-12 and M40A3
hand sets. Frame numbers are relative to the indicated run. Keep the
platform's actual idle and ADS clips together. A model without the
appropriate idle clip can appear at the camera origin in the test build.

### Natural reward use

For a baseline use equipment probe 1 with an empty `bw_exercise`, enable
`bots_play_killstreak` and leave movement and combat on. The `activity`
object from `analyze_armory.py` separates the first recorded kit of
each slot, issued tickets, matched calls, unmatched uses, Specialist
events and unclaimed rewards. The audit matches each native callback or
script deployment to an earlier ticket for the same slot and reward.
An identical reward earned twice consumes two separate tickets.

For an unclaimed ticket, the optional private bot log provides counts of
targets, cover searches, supply runs and killcams between earning it and
the end of the match. These can overlap. They cannot establish why a bot
deferred a launch. An empty observations object can indicate missing
telemetry. Keep controlled trials and unassisted matches separate.

## Reconnaissance reports

Compile `tools/validation/test_scout_reports.cpp` as a standalone C++20
executable with assertions enabled in a separate build directory.
It uses the same decoder and projection as the game. Exercise the
native compass separately. Place targets ahead, to the side and near
the edge. Turn the operator, move a target after a single report,
block radar, remove the block, change Cold-Blooded and destroy the
aircraft. Compare a moving and a fixed compass. A dot must stay at the
last reported point until another observation or expiry. Check the
full map, other players' views and the next match for stale contacts.

## Magazine contact during a reload

Use the mesh linked into the isolated build and the recorded first-person
joint and playback traces. Check the equipped magazine, the actual hand
and the action binding before choosing the interval. Use the complete
carry phase from pickup to seating. Include the transition and release in
the visual review. For the fitted Commando, the carry phase spans 645 to
1407 ms of the 2060 ms tactical action, and 668 to 1434 ms of the 2470 ms
empty action. Add the action start time in the trace. An example for the
first-person FMJ capture of a tactical reload starts at 87358 ms.

```powershell
py -3 -B tools/validation/magazine_contact.py $log $model m4_fmj_none_bwm4commando_mp 88003 88765 --finish 89418 --part tag_mag_standard
```

Select `tag_xmags` for the extended box. Use `--hand ri` for a right-hand
carry. For other rigs verify the actual joint and the geometry first.
The test requires thumb joint proximity and index or middle finger
proximity to the rigid surface within one game unit at every sample.
A missing joint, mismatched model handle, interruption, skipped interval
over 55 ms or clock discontinuity leaves the check incomplete. With
`--finish` the live weapon countdown must also agree with its expected
end. A renderer stall can otherwise make a falling discarded magazine
appear to be in the carry phase.

Exit codes are 0 for measured contact, 1 for a measured separation and
2 for incomplete evidence or invalid invocation. The joint test measures
proximity. It cannot certify grip, glove penetration, perspective, clipping
or visible timing. Inspect a sequence in the game and compare the HUD and
sound at normal speed. Use the appropriate cartridge, belt or regrip
trajectory for feeds that do not use a rigid removable box.

### Magazine transfers with separate grip windows

Use `magazine_phases.py` when the supporting hand lets go between
removing one magazine and seating the next. Keep the four inputs local.

```powershell
py -3 -B tools/validation/magazine_phases.py $log $setup $model $plan
```

Record model axes together with weapon bindings, clip lengths, the
animation clock, the owner's slot and ammunition. Pin the three mounted
archives in the test setup and in the plan. Specify the mesh digest,
weapon name, rigid parts, joint and hand. Declare disjoint grip windows
in animation frames for the partial and empty reloads. A free interval
between those windows is allowed for a discard.

The check needs complete runs of both actions. A verified switch with
unchanged ammunition can end a run early. It cannot satisfy a missing
action or erase a separation already measured before the switch.
Check the returned hashes before reusing a result. A new mesh, action,
game package or trace requires a fresh check. Verify the appearance
and audio independently.

### Repeated magazine tests

Use `reload_series.py` for repeatable comparison across the whole
attachment list of a calibrated profile. The inputs below are private.
Each client run has a sibling named after it with the suffix `_server`.
The module reads the recorded client poses from `stdout.txt` and the
server events from `bw_uiqa.log` in that sibling.

```powershell
py -3 -B tools/validation/reload_series.py m4commando $model $runA $runB $runC --details
```

Record one `QA <ms> readySlot <slot> <position> <weapon> <loaded>`
per action, followed by `QA <ms> count <weapon> <loaded> <reserve>`
at the start and at each change. End with
`QA <ms> reloadend <slot> <weapon> <loaded> <reserve>`. Start the
partial test nine rounds below capacity. Start the empty test with
one round, fire it and reload. Supply two magazines in reserve.
Include both actions for every mounted variant, with the appropriate
capacity and visible mesh for extended magazines. Rerun after changing
the profile, rig, attachment set, animation or client.

Newly added variants automatically become outstanding. A measured gap,
wrong ammunition transfer or refill outside the mechanical sequence
fails the series even if a later attempt passes. Incomplete samples stay
in the counts and can be repeated. The results include SHA-256 digests
of the inputs. The server transfer time is separate from the on-screen
counter. Review both with the actual audio and animation. Only the
Commando has calibrated rigid magazine intervals in this check so far.

### Keeping observations tied to the build

Use `release_review.py --plan` to enumerate the candidate catalogue.
It includes optional entries for planning. A row is neither proof of a
mounted weapon nor a completed test. Review each row against the version
actually running. For a compass check include a missing or hidden symbol
when that is the intended behavior. Log a failed comparison even if the
underlying action worked.

Use a private working directory for the evidence and manifest. Begin with
`components.common` listing the game package and matching client and server
builds. Add subject-specific inputs such as a weapon mesh or animation
under `components["weapon/m4commando"]`. All files use paths relative to
the private root. Run the following to get each subject's current build
fingerprint and outstanding observations.

```powershell
py -3 -B tools/validation/release_review.py --review $manifest --root $private --details
```

Record each observation under `reviews` with its exact key, for example
`weapon/m4commando/view.empty`. Include the observed `build`, a `result`
of `failed`, `incomplete` or `passed`, a specific `note` and a `files`
object mapping evidence paths to their SHA-256 values. A passing row
needs independent review of its relevant evidence. Use logs or JSON for
play, a game PNG or video for appearance and an isolated WAV for sound.
One clip can support several observations if it actually shows each
one. Preserve the recorded build fingerprint when a file changes.

The `play.contact` row also requires the combined detailed JSON from
`reload_series.py`, the relative `model` path and a list of relative
`runs` directories. The auditor repeats the measurement on the logs.
A missing frame sequence, changed input, missing file, damaged recording
or stale review stays open. Use the detailed results to select reruns.
A silent waveform cannot establish that an effect was audible. File
checks cannot establish visual or acoustic parity on their own.
Keep the manifest, extracted data, recordings and gameplay logs private.

### Two-dimensional material lifetime

Compile `test_weapon_art.cpp` with the same options as the equipment
motion check. Exercise the resulting mod in the isolated client and
dedicated server. Verify cards, weapons, live action icons and consecutive
kill messages before and after a level change. Compare the number of flat
images outside the sorted table against those actually resolved in the
client. Treat the in-game count as a snapshot. Missing images, stale
pointers and collisions with real materials need separate checks.

Use `python tools/validation/hud_sheets.py mod.zone --menus` to print
the test menus for the active zone. Add those to the isolated client only.
Open each from the numbered test script and save one settled frame per page
in order. Log each unique successful lookup as
`BWDRAW88 find <name> <image-zone-index> -1 1` from the test build.
Use `python tools/validation/hud_sheets.py mod.zone --log stdout.txt`
followed by the capture paths. The test checks registration, visibility,
contrast and missing or repeated pages. It cannot identify a swapped
image, judge the shape or replace the real menu and kill tests.

### Final weapon surfaces

Run the following check on the three-file private candidate after the
last link or rebase. Use the actual pair from the same package.

```powershell
py -3 -B tools\validation\weapon_surface_visibility.py $zone $arsenal
if ($LASTEXITCODE) { throw 'Check linked weapon surfaces' }
```

The check reads the weapon definitions in the IWD and the single-LOD
XModels in the linked Fastfile. It applies the hide tags of each
attachment and finish to the bone mask of each surface. A combined
receiver and removable sight can disappear together even when the mesh
before linking looked complete. A missing model, an unsupported layout
or inconsistent references to shared geometry stop the check. Review
both views and each affected attachment in game. This test cannot
judge alignment, color, reflections, hand contact or reload timing.

### Reward credit and kill feed

Check `play.credit` with a real victim, the kill record and the reward
owner. For `view.feed`, examine both names and the silhouette at normal
size, with several consecutive messages on contrasting terrain. Check
the direct and split Hellstorm paths independently. The split uses
`play.clustercredit` and `view.clusterfeed`. Do not infer kill attribution
from a forced obituary or from the name of the underlying damage weapon.
A credit for a held weapon must not appear as a second vehicle kill.

### Gunship flight and gunnery

Confirm cannon and rocket fire separately. Hold one trigger at a time.
Compare a fixed target along the nose with one across or behind the
aircraft while the pilot can still see it. For `play.offaxis` require
an impact along the aim ray in the second case. For `play.cover`,
place a solid obstacle between the rack and the ground target, then
move a target into cover after launch. A round must stop on the first
surface. Check that allies and protected spawns survive. Use
`play.ammunition` to cover a quick button press, a sustained press,
cooldown, empty racks and rejected shots above the horizon.

Inspect the launch, flight, impact and actual damage in the same trial.
A vehicle credit, a counter decrement and a sound event by themselves
cannot prove a hit. Review each weapon and the explosion in both
the pilot and nearby listener recordings. Check for the return of
the regular minimap, weapon and equipment after leaving the seat.
