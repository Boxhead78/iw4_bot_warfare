# Matching x64 inventory builds

The normal mod uses the IW4x protocol and a shorter list of Bling pairs.
The optional inventory build uses a different game protocol on **both**
ends. It cannot join stock IW4x servers. Stock clients cannot play on it.
Do not place a diagnostic build or a multiplayer executable in this repository.

## Scope of the source change

Start from [IW4x r5562](https://github.com/iw4x/iw4x-client/tree/269806c267a97e4cf45728ab478a4d39e63f0f44).
Use a separate clean checkout with its original submodules. With Python 3
run `python tools/iw4x_inventory.py <iw4x-client-checkout> --fxc <path-to-fxc.exe>`
from this repository. Use the Windows SDK shader compiler. The script checks
all fourteen original source files, compiles two Shader Model 3 programs and
verifies the resulting `Briefing.inc` before writing. Review `git diff` and
the new include. Compile the upstream Release x64 configuration. The changes
belong to the GPL-3.0 IW4x component. This repository distributes source
changes only. The local build includes neither the menu input fixture
nor the test renderer.

The module increases the weapon pool to 3,072. The game used 11 bits
for commands and several snapshot indexes even with 2,400 definitions
available. Twelve bits cover the entire pool. Both sides use protocol
17053. The game executable stays unchanged. The data layout, network field
names, widths and addresses in [inventory.inc](../tools/inventory.inc)
apply only to the pinned x64 release. Requalify another revision independently.
Save older demos and the corresponding unmodified modules separately.

The [local front end](Front_end.md) shares this build. It requires separate
client media. Without those files, the start page, music and mod selection
remain as supplied by IW4x. Dedicated hosts do not load the optional media.
Use the current pair for this arsenal. Older releases remain recognized
for migration and rollback. Installing this arsenal over an earlier pair
requires a matching upgrade of the two modules.

## Client restart and lobby preview

The paired client renders [lobby.inc](../tools/lobby.inc) with the current
weapon, attachment and reward catalogue. It keeps a small client-only
snapshot under `players/mods/mp_bots/loadouts.dat`. A full initial server
publication marks classes, package, ownership and headshots ready together.
The snapshot also holds unsent class and package selections. Only keys
and identifiers from the catalogue can be restored. The client never
persists purchase requests, point balances, menu commands, names or GUIDs.
A server still validates every purchase and loadout. A damaged or linked
file, an existing temporary file or a concurrent change prevents overwriting
the local data. The ordinary server profile remains available on connection.

To check the native reader and writer, generate `lobby.generated.inc` with
`iw4x_frontend.preview_schema()` in a separate build directory, add that
directory to the compiler include path and compile
[test_lobby.cpp](../tools/validation/test_lobby.cpp) as C++20 with assertions
enabled. Run the test in its own empty working directory. It exercises
restarts, truncated input, a pending class, mixed prestige, a confirmed
choice, interrupted writes and a second file link.

## Model registration on busy maps

The prior pair allowed the server to search 2,896 model indexes, although
only 512 native and 512 extra model configstrings were assigned. The larger
set of world models and finishes exposed the discrepancy on maps including
Paris and Terminal. The final script initialization message in the log
preceded a failure in the engine's model lookup. Restricting the number of
bots would still leave the level's precache step unchanged.

Protocol 17053 retains the 2,304 model slots. Its 512 native slots keep their
indexes. The remaining 1,792 follow the extended weapons at configstrings
6,011 through 7,802. The last 32 entries belong to rumbles. The model
lookup, server and client caches, initial registration loops and live
updates now agree on the same last model. The weapon limit stays at 3,072.
Both the 12-bit model index and the 13-bit configstring index still fit.
Previous builds cannot join this pair. Keep the matching 17052 modules
with previous recordings. A 17052 snapshot and a 17053 snapshot use
different field widths.

### Scripted props

The original client-state change covered players and attached equipment.
A scripted object on the ground uses a separate field in the entity
snapshot, `lerp.u.scriptMover.xModelIndex`. On Matmata the One Flag
objective occupied slot 1058. Sending that value in nine bits left slot
34, a Hunter drone. The separate attachment in slot 1059 survived pickup.
The paired build checks the field's name, offset and original width,
then gives it the same twelve bits as player attachments. It leaves
entity numbers, animation indexes and unrelated snapshot fields alone.
The existing legacy demo paths still skip the table change.

Two connected checks used a separate LAN server and a diagnostic client.
On Matmata, One Flag showed the correct pole in slot 1058 at both
approaches to the objective. The carrier showed slot 1059 after pickup.
On Bog the AC-130 uses a hidden animation rig, a visible airframe and
one stock compass contact. The previous network format resolved the
wrong model for the rig and left the contact near the rig origin, about
6,181 game units from the aircraft. A temporary script that moved the
contact in world space was removed after testing the native link.

With the wider field, all 358 live contact samples had a matching
airframe. At a tenth of a unit resolution, 357 positions coincided.
The last sample before contact removal differed by 9.39 units. The
largest angular difference after the model's 90-degree axis adjustment
was 0.1 degrees. The stock icon still meets the border when the aircraft
is outside the minimap extent. This check covers position and heading.

## External equipment motion

The source builder adds [equipment.inc](../tools/equipment.inc) to
`Rumble.cpp` before the engine processes the refreshed entity models.
It applies only to the two matching held models in `mods/mp_bots`.
Each player has separate joint transforms. Meshes, materials and shared asset poses stay
unchanged. The Death Machine turns one sixth of a revolution in 52 ms
during sustained fire and stops at an indexed position. The War Machine
opens and closes over the 2.4 second reload. A sequence of measured hand
positions moves the six-round carrier to the breech.

The client reads weapon events and the game's own time, including replay
time. A weapon change, a lost entity or a backwards time step clears the
action. The server still determines ammunition and damage. An older
module can load the weapons, but cannot show these external movements.

## Rotation and replay presentation

[MapRotation](../tools/rotation_apply.inc) supplies the dedicated rotation
with a native gametype entry and a map entry per row. The
[pool](../tools/rotation_pool.inc) and the [lobby](Match_lobby.md) use the
same rows. The startup script checks for the new reader before writing the
session files. Ship the module on both ends with the script and menu update.

The client uses [replay_labels.inc](../tools/replay_labels.inc) only in
`mods/mp_bots`. It suppresses overhead labels during class selection and
killcam playback. The client restores the previous sizes when the view
ends, on disconnect and on initialization. A change made independently
during playback takes precedence. The killcam card and victim marker have
their own rendering paths.

The paired module also keeps the [replay motor](../tools/replay_motor.inc)
alive on IW4's own sound clock. Its local stamp expires when the camera
cuts, the owner changes or the gun stops firing. Only the matching
two-dimensional replay voice is eligible. The weapon's normal reports
and live positional loops keep their own playback rules. Compile
[test_replay_motor.cpp](../tools/validation/test_replay_motor.cpp) as a
standalone C++20 test with assertions enabled to exercise the selection
and timeout with a synthetic mixer.

## Remote cameras

The local build adds [remote_optics.inc](../tools/remote_optics.inc) to
the view update in `Rumble.cpp`. IW4 clips close geometry when the view
follows a linked model. This made the ground disappear underneath the RC
car. Only a linked remote view on the hidden `bw_operator_eye` model in
`mods/mp_bots` changes the near plane from 100 to 8. The callback checks
the active snapshot, link flags, entity and bound model first. Ordinary
weapon views, other mods and player settings keep their own values.

The [script](../maps/mp/bots/_bw_remote.gsc) links the operator to the
camera's player joint. A low vehicle hides its body only for its operator.
Other players, including late arrivals, still see and can hit it.
`tools/validation/test_remote_optics.cpp` exercises the view conditions.
In the LAN test, each of the nine linked views followed a turn and
returned control to the previous weapon. Movement and visibility are
separate from camera placement.

IW4 resolves a linked player's `tag_player` parent during snapshot
playback. Deleting the parent on return to a weapon caused an engine
error and a reload of Rust before the first replay frame. This happened
at normal speed and in a faster test. Hiding or showing the parent did
not affect the result. Preserving it allowed all 16 viewers to finish in
both cases.

The server now allocates one hidden, non-solid camera per player slot
when first needed. The vehicle, inputs, HUD and player link still leave
with their session. The camera survives until level teardown, including a
disconnect, and moves to the next starting point on reuse. A Rust client
used the same entity for two Recon Drone flights and the RC-XD. The last
kill played through the explosion and the weapon return. In the 16-bot
regression the server recorded all 320 spectator samples and 16 exits.

## Reload cue lifetime

The private hand tracks add sound names to the script string pool when
their motions are loaded. Some installed IW4x weapons keep their original
motion, so the raw weapon definition is the sole reference to a new sound
name. The engine can release the loader's strings while the raw definition
is still cached. In a connected client that left perfectly valid clip
names pointing at unrelated menu text.

`weapon_cues.inc` keeps a separate reference for each local numeric cue
used by the weapon cache. Repeated loads of the same handle across maps
and variants reuse it. Only canonical `bw_cf_` identifiers with three
digits or four digits without a leading zero qualify. The bounded table
is process-local. Existing game strings keep their normal ownership.
The cue change itself uses no new wire fields. Supply the reviewed module on both
sides for the first upgrade with `--handling`. The previous lobby build
is recognized for rollback.

Compile `tools/validation/test_weapon_cues.cpp` as a standalone C++20
check. Verify cold joins and multiple maps in a connected test client.
Compare the resolved sound names in each animation map to the packaged
names before checking the recordings. A successful link or a server-only
load cannot detect reuse of a client string slot.

## Local installation and rollback

Use the existing installation procedure in a new private transaction
directory. During the first upgrade add `--inventory-module <path-to-iw4x.dll>`
to `tools/deploy.py prepare`. This is an explicit opt-in. The two
executables, both current module hashes and the local Release module must
match [the verified versions](../tools/iw4x_inventory.py). Compiler
changes and different build paths can change the module hash. The installer
will refuse a different binary. A baseline, when supplied, includes both
module hashes. Subsequent installations on the verified pair retain the
expanded menu without that argument. A mixture of one managed module and
one ordinary module is rejected.

Keep the private transaction directories. With both copies stopped, use
`python tools/deploy.py restore <transaction>` in reverse installation
order. Restoring the first inventory transaction returns both previous
modules together with their previous menus and packages. Use
`python tools/deploy.py check <transaction>` against the currently applied
transaction. It verifies the hashes of the applied release.
Do not run an updater between preparation and application. A subsequent
stock update can replace the module. Use the existing IW4x executable and
the usual server script to start a matching pair.

## Isolated test clients

A separate directory and UDP port alone still share the Windows client lock.
In this revision a second non-dedicated instance uses a transient identifier.
Its connection can then fail with `XUID doesn't match the certificate!`.
Exit the second client, let the first client shut down and start the regular
executable once. The server may keep running. Preserve the existing profile
and certificate.

For client QA use a dedicated test checkout and its independently built DLL.
The test helper in `tools/validation/client_isolation.py` applies only inside
the build context. Pass it the source tree after the inventory changes,
the independently marked lab directory and an exclusive lowercase slot.
Compile and copy the result to the matching lab inside this scope, then
rebuild the normal DLL before preparing any release. The helper validates
the four source revisions up front and restores their exact bytes on exit.

```python
with client_isolation.overlay(checkout, lab, "armory"):
    build_private_client()
    client_isolation.verify(private_dll.read_bytes(), "armory")
```

The lab client uses an independent mutex, both IPC endpoints and a private
state directory under its executable. It skips registration and evaluation
of the desktop URL protocol. The ordinary authentication code creates a
fresh identity for this client and validates it on the server. Keep that
state private. Never transplant a player's key or relax connection checks.

Check the DLL again before every launch. Wait while the regular client is
in use. Confirm a real connection on the loopback test server, the absence
of the ordinary client mutex during the trial, an unchanged URL handler and
normal release hashes. A dedicated server alone does not own the client
mutex. Keep validation binaries and state outside all deployment targets.

## Client compass and map lighting

The generated menu module also includes `scout_reports.inc`,
`scout_compass.inc` and `port_lighting.inc`. Update the generated
Menus.cpp source hashes and the exact binary hash together. These
callbacks are client-only and check the active mod. The engine draws
its own contacts first. The additional sweep is private to each
receiving player and contains sampled coordinates, an optional
heading and a lifetime. Zero clears the last sweep.

The map changes affect only a loaded world in memory. Geometry and
material checks identify matching copies of Carrier and Creek.
No map file, global shader or player graphics option is rewritten.
See [map checks](validation/Port_visuals.md) and
[reward checks](validation/Rewards.md).
