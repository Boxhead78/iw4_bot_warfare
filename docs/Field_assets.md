# Field assets for IW4x

The [public runtime](../assets/strike/runtime) stores the two game files in
numbered parts of at most 48 MiB each. Use the paired deployment tool. It
joins the parts in the staging directory and checks each complete file
against the release manifest before installing ordinary `mod.ff` and
`bw_assets.iwd` files on both sides. The game loads those two files
directly. A partial set, mixed split and whole files or a mismatched
checksum stops deployment. No Git LFS checkout or extra loader is needed.
The regular install path needs neither Blender nor a compiler. The archive
includes [credits](../assets/strike/Attribution.md) for the adapted dog and
bark. See the [icon sources](../assets/strike/Prompts.md) for the menu artwork.

## Rebuilding the field assets

The tested Windows recipe uses Blender 3.4, Python 3, NumPy 2.1.1 and Pillow 12.2.0 in the
build environment for DXT1 export, FFmpeg and the Win32
Release linker from [OpenAssetTools v0.34.1](https://github.com/Laupetin/OpenAssetTools/tree/v0.34.1).
Use a private working tree under one build directory. Use the exact
[Shepherd GLB](https://vinish-models.pages.dev/dogs/german-shepherd.glb)
identified by the credit. The importer validates its hash and license.

1. Prepare a clean checkout of OpenAssetTools at
   `4aa783b31f251d1201ede2a261d0bc188e4793c7` with its pinned dependencies.
2. Run `py -3 -B tools/strike_linker.py <private-checkout>` from this repository.
   It verifies the commit and refuses unrelated source edits. It adds support
   for local collision descriptions, short PCM cues, stream references and
   material overrides for shared camouflage surfaces. It keeps IW4 model
   surfaces inline and clears a runtime pointer that would otherwise vary
   across builds. The [IW4 format declarations](https://github.com/Laupetin/OpenAssetTools/blob/v0.34.1/src/ZoneCode/Game/IW4/XAssets/XModel.txt)
   describe that distinction. See also [the upstream issue](https://github.com/Laupetin/OpenAssetTools/issues/812).
3. Generate the VS2022 solution with the upstream toolchain, then build
   `Tools\LinkerCli` for Win32 Release. The editor and the installed game
   keep their existing converters.
4. Run `py -3 -B tools/strike_assets.py <new-directory> <Linker.exe> --blender <blender.exe> --shepherd <german-shepherd.glb>`.
   Choose a new directory each time. The `runtime` subdirectory contains the
   deployable pair and its manifest. Add `--checkout <empty-output-path>`
   with a new, separate path to export the public checkout files.
   Keep the private fastfile and all supplied media outside this tree.
   Compare two independent builds before
   replacing the tracked package. Build logs and intermediate models stay
   outside Git.

The two packaged files from the repeat builds matched byte for byte. The
compiler's wall-clock field is cleared. The rigged mesh uses a single worker
for normal reduction so its packed normals remain stable. These checks cover
the tested tool versions and input files.

## Mounted dog and portable rig

The [optional local install](../tools/validation/README.md#optional-mounted-shepherd)
uses an IW4x asset named `german_sheperd_dog` and the stock shepherd clips.
The spelling is the actual model identifier. Nuketown and Firing Range
already have it. The dependency entry on the other approved maps uses
`./mp_nuked`. The distinct key lets IW4x load the playable world on a direct
switch to Nuketown. The previous plain key caused a missing BSP on that
transition. IW4x treats the world in a dependency differently from a map
loaded for play. See [Maps.cpp](https://github.com/iw4x/iw4x-client/blob/r5550/src/Components/Modules/Maps.cpp)
and [FastFiles.cpp](https://github.com/iw4x/iw4x-client/blob/r5550/src/Components/Modules/FastFiles.cpp).

The mounted rig is attached to one hidden, damageable body. The 14-inch
forward offset aligns the two origins. A [per-map exercise](validation/field_survey.csv)
checks the bind pose and a bullet trace through a previously empty line.
Live pursuit uses the map's original waypoints, including short checks of
ground height and visibility. At most four active dogs share the field.
Up to seven can join during a 34-second attack. A separate observer for
the winning kill records a trailing view with a clearance check. The
visible dog may finish the charge after the damageable body is released.

## Capacity in the public rotation

The [per-map measurements](validation/asset_pools.csv) come from r5510
dedicated TDM with four bots, the shared release menu and mounted shepherd.
Each value is a snapshot 2.5 seconds after map initialization, before
the transient rig check. All 85 checks completed and reached the next map.
The lowest headroom was 796 weapon entries on Nightshift, 283 materials
on Resistance (`mp_paris`) and 328 raw files on Hardhat. An attachment
combination can consume a weapon entry. The limits do not predict image
memory usage or authorize a different client package.

A separate experiment mounted Killhouse as an additional dependency to
test its first-person weapon references. Rust went from 3,009 materials
to 3,528. Resistance and Underground could not load and reported the
4,096 material limit. The release has no added Killhouse dependency.

## Multiplayer menus

The in-match UI unloads several materials used in Create a Class and
Killstreak Rewards. Eight material bindings in the mod refer to the
installed images for two selection bars, three reward check states,
the New and locked marks and the inset border. The linker sees image
dimensions and zeroed storage. The media archive excludes those images.
In the real English r5550 client each control was drawn into the same
72 by 38 sample area first in the main menu and then on Rust. All eight
matched the reference RGB values after applying the mipmapped border
filter. The test only covers these controls at this size.

## Geometry and sound

* The three dog detail levels share a UV layout. Four local pose clips run
  independently of movement along game waypoints.
* The ground vehicle uses four animated hubs with idle, forward and reverse
  tracks. The directional emitter and folding-wing drone are rigid meshes.
* [Remote vehicles](../tools/strike_mobility.py) include a tracked
  assault drone and a small coaxial scout. The tread pads move around
  the wheels with three rotational joints per pad. The client keeps
  these rotations even where a moving joint's translation is lost.
  A Rust test measured about 169 units per second in both directions
  and stationary pads at rest. The quadcopter retains four rotors.
* The [tiltrotor](../tools/strike_aircraft.py) has its own exterior,
  animated rotors and supply drops. The original gunner still flies the
  standard helicopter. [Radar contacts](../tools/strike_contacts.py)
  distinguish equipment and team. Visibility follows gameplay rules.
* [English radio cues](../tools/strike_radio.py) use 86 original voice
  takes for the player, allies and enemies. The
  [announcement queue](../maps/mp/bots/_bw_radio.gsc) sends a launch
  only after a confirmed activation. Cancelling a target leaves the
  reward available. Urgent warnings can displace an ordinary pending
  call. A hidden hostile device remains unannounced. The raw recordings,
  intermediate mixes and private game effects stay outside the repository.
* [The M14 family](../tools/arsenal_heritage.py) includes the regular
  wood-stock M14, scoped M21 and modern MK14. The last uses a separate
  rifle body and the existing M14 EBR save key. The mounted M21 EBR
  retains its own slot.
* The generator describes collision in inches using closed hulls. Each
  triangle includes a unit plane and two dual vectors for the engine's
  point-in-triangle test. A LAN probe on Rust compared 27 rows by 24 columns
  from four directions on five models with the authored hulls. All 12,960
  results matched, including shots through gaps. This tests static collision
  against the specified volumes. It does not imply per-limb animation tracking.
* The [two equipment weapons](../tools/strike_loadout.py) have custom first-
  person and world models. Each uses a 2048-pixel DXT1 color texture and a
  separate 1024-pixel specular map. Texture parameters are stored in engine
  hash order. The Death Machine has six open barrels and fourteen belt
  pivots. The [local actions](../tools/field_rotary.py) adjust its carry
  and sight transitions together with both hands. The firing clips retain
  their 142 original tracks. The [inventory module](Inventory.md) turns
  the hub independently in both views. Keep the two firing clips and
  module together. A rotor curve in the clip would reset on every shot.
  The original BO2 motor loop begins on consecutive rounds. The shooter
  gets a stereo layer and bystanders get a separate positional source.
  A replay uses the same stereo recording on the handling channel.
  It keeps the original loop bit and relies on the [client frame
  callback](../tools/replay_motor.inc) for renewal. The native camera cut ends
  it even when the shooter is no longer the listener.
  On the War Machine, the M79 hand tracks pull the spent cases out together
  and seat six new rounds in the open drum. The module moves a separate
  ammunition carrier along the third-person hand track. Without the local
  media, first-person motion uses the mounted M240 and M79 actions.
  Without the module, the rotor and external loader stay at rest.
* The [two carrier rigs](../tools/strike_carrier.py) fit the Spec Ops
  Juggernaut from the local package to the multiplayer arms. The assault
  loadout holds the M240. Recon carries a radio, shield and pistol.
  [Suit changes](../maps/mp/bots/_bw_armor.gsc) release stowed weapon
  masks before each skeleton change. Only the player's original head is
  removed and later restored with the saved body. The shield keeps its
  normal damage blocking. A vest cannot replace either suit.
* Four [stocked weapons](Arsenal.md#mp5-mp9-and-scar-variants) share a
  [mount library](../tools/arsenal_mounts.py). Its first-person display
  surfaces reference the game's Red Dot, ACOG and Heartbeat materials.
  The external model shows the hardware without a second reticle or
  tracker overlay.
* The [M1911](../tools/arsenal_sidearms.py) has its own first-person and
  world geometry, 1024-pixel color and 512-pixel specular map. Its optional
  pieces occupy separate model surfaces. The extended magazine follows the
  magazine bone through a reload. The inventory, HUD and promotion card are
  rendered from that same model. The seven configurations share their
  weapon image. The USP provides hand animations and suppressed fire audio.
  The other fire aliases are the mounted M1911 references.
* The [G3](../tools/arsenal_longarms.py) has separate surfaces for the
  magazine extension, silencer, reflex sight and iron sights. The game
  uses the FAL hand animations and challenge parent. It references the
  mounted G3 fire and reload aliases and the silenced M4 sound. The
  1024-pixel color atlas gives more space to the near sights. The
  512-pixel specular map shares those coordinates. The 4:1 HUD silhouette
  and 2:1 class portrait use the same geometry.
* The [semi-automatic pistols](../tools/arsenal_pistols.py) have
  individual slides, controls, frames and magazines. The CZ75 uses the
  M9 motions. The other five use the USP set. The [revolvers](../tools/arsenal_revolvers.py)
  use the .44 Magnum hammer, cylinder and speedloader joints. The
  separate ammunition and loader surfaces appear only in first person.
  The base MP412 uses the same swing-out reload. The
  [machine pistols](../tools/arsenal_machinepistols.py) use the M93
  Raffica and G18 sets. B23R and KAP-40 carry the rear sight with the
  slide. The FMG9 uses a fixed sight bridge. The basic package uses
  mounted sounds. The complete private package has separate sound bindings.
* The [bullpup and top-feed rifles](../tools/arsenal_bullpup_rifles.py)
  and [front-fed rifles](../tools/arsenal_service_rifles.py) have
  independent magazines, controls, handguards, front and rear sights,
  furniture, muzzle devices and reflex mounts. The G11 moves the magazine
  above the receiver and only swaps the upper sight. The Galil and AN-94
  use AK-47 reloads with a separate SCAR-H challenge record.
* The [long-range rifles](../tools/arsenal_marksmanship.py) and
  [heavy and rear-feed rifles](../tools/arsenal_heavy_rifles.py) have
  independent scope bodies, turret controls and clamping shoes. Their
  telescopic overlay comes from the mounted M40A3. The models use
  magazine, charging handle, bolt and barrel joints where available.
* The [magazine-fed support weapons](../tools/arsenal_support_guns.py)
  use straight, curved and drum magazines. The [belt-fed models](../tools/arsenal_belt_support.py)
  add linked rounds, moving covers and separate containers. The shared
  sight window uses the existing red dot material.
* The [G36C](../tools/arsenal_carbines.py) has a skeleton stock, short
  handguard, raised sight rail and a separate, animated magazine. The
  game uses M4A1 hands, suppressed fire and challenge requirements. Normal
  fire and reload use the mounted G36C and G36 references. The G36C has
  the same texture format and artwork sizes as the G3.
* The [MP44](../tools/arsenal_vintage.py) uses a wood stock, a pierced
  handguard, an open rear notch and a curved magazine. The FAL provides
  the hands and challenges. Fire and reload reference the mounted MP44
  aliases. Suppressed fire uses the M4 reference.
* The [Skorpion](../tools/arsenal_compacts.py) has a folded wire stock,
  a short magazine, a wood grip and a separate rear latch. It uses MP5K
  hands and challenge requirements. Normal fire, suppressed fire and
  reload use the mounted Skorpion references. Both guns switch the iron
  sights, optic, muzzle device and magazine extension independently.
* The [M60E4 and M249 SAW](../tools/arsenal_belts.py) have separate
  stocks, feed covers, grips, barrels, sights and ammunition boxes. Each
  belt follows the hand animation's cartridge joints in first person.
  The dropped gun uses a curved resting belt. The M60E4 uses the RPD
  reload and the mounted M60 audio references. The M249 SAW uses M240
  hands and M249 SAW references. Both use the suppressed LMG shot alias.
* The [W1200 and R700](../tools/arsenal_actions.py) have articulated
  actions and interruptible single-round reloads. The pump follows
  the SPAS-12 fore-end joint. The R700 uses the M40A3 bolt motion
  and scope overlay. Both have separate view and world meshes.
  Fire, cycling and insert cues reference the mounted Winchester and
  Remington aliases. Suppressed shots use the AA-12 and sniper cues.
* The [Stakeout and Remington](../tools/arsenal_patrol.py) use the
  Winchester cycling and insert cues with separate short shotgun and
  M1014 firing aliases. They have individual stock, sight and pump
  geometry. The [L96A1 and L118A](../tools/arsenal_precision.py) use
  the CheyTac motion set, separate magazines and folded bipods.
  Their firing aliases are from the mounted M40A3 and AW50 sets. The
  optical overlay is shared with the R700.
* The [MP7, PM-9, MAC11, PM63 and MSMC](../tools/arsenal_machine.py)
  have grip-fed magazines and use the Mini-Uzi hand set. Each rear plate
  is modeled separately, including the slide cap and the stock hardware.
  Their iron and Red Dot poses use different measured axes.
* The [MPL, Kiparis, Spectre, PP90M1 and Skorpion EVO](../tools/arsenal_folded.py)
  use front magazines and MP5K motion. The PP90M1's ridged helical magazine
  and extension follow the moving magazine joint.
* The [PDW-57 and Chicom CQB](../tools/arsenal_bullpups.py) use P90
  and TAR-21 motion for top and rear loading. The PDW-57 has a separate
  magazine under the sight bridge. The Chicom uses an engine burst of
  three shots. Its attachment track belongs to the MP5K.
* [Primary camouflage](../tools/arsenal_finishes.py) uses eight shared
  512-square BC1 tile sets for the original meshes. An independent
  painted surface layout preserves the rig, moving controls and sight
  picture. Dominant-axis projection avoids stretching over raised parts
  and caps. The seven additional material variants share the first
  painted mesh. Stock handling variants continue to resolve their own
  view and world materials by the engine's camouflage index. UI labels
  and preview swatches come from the mounted game. The procedural
  patterns are original interpretations of those finishes.
* The private IW4 linker sets a unit translation scale for authored
  first-person models. Its default zero still rotates the magazine but
  leaves it in the well as the hand moves away. The engine now drives
  translation and rotation together. Woodland and its material variants
  inherit the same scale. The media test checks the compiled XModel for
  every finish. Installed game models and the toolchain outside the
  private build stay unchanged.
* The insert loops move an individual brass and copper round for R700
  and a red shell for W1200, Stakeout and Remington 870 MCS. The loading
  hands and shell lifter use the mounted joints. The separate surface
  for the loose round is omitted from world models, class cards, unlock
  art and silhouettes. Fixed shells on the receiver stay with the gun.
* The original notification queue uses a square image by default.
  Authored guns share a single 512 by 256 material between the class
  menu and their unlock notification. Only the current custom weapon
  notice uses the wider aspect ratio. Reusing the portrait saves one
  material slot per gun on maps such as Resistance. The next stock
  notice retains its square image.
* The new red dot sights use the mounted `mc/mtl_weapon_red_dot2`
  material. A separate first-person surface shares the selected sight
  joint. Removing the sight also removes the red dot. The open housing,
  mounting plate and adjustment controls use the weapon's own surfaces.
  The world models and the HUD and class art omit the lens reflection.
  When measuring placement with
  [sight_projection.py](../tools/validation/sight_projection.py), use
  `--reticles` on a settled ADS frame and compare the centroid and red
  area with the mounted weapons at the same resolution. Sway changes
  the offset from frame to frame.
* Ten short positional cues use 22,050 Hz mono PCM. Five loops are synthesized
  in sample space. One bark uses the attributed source. Four new one-shots
  cover alerts, close attacks, paws and a yip. Three additional stream
  references play the installed multiplayer dog calls with a distance curve.
  The long calls avoid immediate repeats and share a cooldown. The campaign
  growl and other campaign-only recordings are absent. The build checks
  sample lengths, levels, loop seams, media contents and unique texture
  data. The camera test uses a muted private game client. Audible in-game
  mix quality still needs review.

The meshes and authored sounds are new project assets or attributed
adaptations. Any references to stock content are resolved by the local game.
No game archive, player profile or captured game frame is in this package.

* [Apertures](../tools/arsenal_apertures.py) attach to the same optional
  joint as the front sight. Selecting a reflex sight folds both. Round,
  open and polygonal sights use different uprights, adjustment drums,
  indexing marks and guards. The G11 retains its
  unmagnified tube. The aim line comes from the mounted hand motion.
* [Weapon material pages](../tools/arsenal_atlas.py) pack sets of four
  complete finishes into a two-by-two grid. The builder adjusts UVs on
  just the affected surfaces. It preserves camouflage, UI and dot surfaces.
  It copies BC1 blocks down to the last complete 4 by 4 block of each
  color map and all individual levels of the specular maps. At the final
  page levels where four tiles no longer fit, one tile supplies the
  fallback. This shares material entries without shrinking the weapons'
  working textures. Class portraits, killfeed silhouettes and unlock
  flashes keep their individual materials.
* [Carried and dropped geometry](../tools/strike_loadout.py) is simplified
  after the first-person mesh has been exported. The builder uses the
  source bone groups, checks the reduced vertices for ambiguous weights
  and retains each rigid surface and its joint. The foreground and rear
  sight views use the original meshes. Always check pickups and another
  player's hands in addition to the binding tests. Smaller geometry saves
  model memory and transfer space. Material allocation is a separate limit.

## Optional local character and motion package

The public release remains self-contained. Run the separate
[local builder](../tools/field_local.py) with the three required sources
listed in its input table. It accepts the supplied staged MP archives and
the English Spec Ops archive. It does not modify any of them. Use the
unmodified OpenAssetTools 0.34.1 Linker for this step. The extended, private
linker used to bake the public art serves a different purpose.

```powershell
py -3 -B tools/field_local.py $client $linker $newPrivateDirectory
```

Choose a fresh directory outside the checkout and game folders. The builder
first relinks just the public zone and rejects a difference after timestamp
normalization. A second pass adds the shepherd body with its five animation
clips, the supplied suit model, a sequenced empty reload for the four
bolt-action rifles with detachable magazines and ten rotary weapon clips.
The latter cover idle, raising, lowering, three sprint actions, both
aim transitions and both firing modes. The script preserves the hand
and belt tracks, adds one rotation to each firing mode at the tube
hub, and adjusts translation indices after the insertion point. The rig
already sets the pivot position. A translation on this new animation track
would apply that position twice.

### Optional local sound effects

For the reviewed sound banks, add both audio arguments to the same build.
Use Python with NumPy and SciPy available, and put ffmpeg on PATH. The
plain local build and the public package do not require these audio tools.

```powershell
py -3 -B tools/field_local.py $client $linker $newPrivateDirectory --mw3-main $mw3Main --bo2-sound $bo2Sound
```

[The input table](../tools/field_recordings.py) identifies four MW3 IWDs
and four Black Ops II banks by name and SHA-256. The builder reads the
selected effects only. It downmixes spatial sources and stores the result
in the private fastfile. The [event assignments](../tools/field_audio.py)
include separate owner and world slots. A missing slot keeps its original
IW4 effect. The 37 firing assignments cover 31 weapons. Fire and reload
use different events, so the Type 25 retains the TAR-21 hand sounds.

The 120 local effects include the two heavy rewards, dog calls, equipment,
aircraft, reward notifications and three M1216 mechanism sounds. The presence of a prepared clip does
not verify its trigger in a match. See the [runtime report](Arsenal_validation.md)
for the reviewed cases. Never publish the inputs or the local fastfile.

### Loaded projectile and vehicle loops

The private T5 reader supports the short Microsoft ADPCM recordings in
the supplied multiplayer zone. A block stores 512 frames in 262 bytes
per channel. Preserve the individual sample rate before conversion to
the engine mix, including the small offsets from 48 kHz. Validate both
channel predictors, reject unexpected seek tables and require an exact
decoded frame count for these loops. Existing XWMA recordings keep their
own codec, packet size and padding checks.

The reader decoded the 61 mono and six stereo recordings in this format.
Both initial samples per channel matched the stored seeds in every one of
10,959 blocks, for a total of 5,611,008 frames. This includes two general
flight loops, two close passes and four tones from the guided launcher.
These measurements verify the source conversion. Check the mix, loop
seams, distance and cleanup separately in a private game.

Some aliases also refer to separate streams. Resolve the specific alias
through the local table before loading the recording. The main impact
event of the guided launcher points to a file labelled for Sabotage.
The supplied stream passed the padded-header checks and all 290 blocks
decoded to 148,480 mono frames at 48 kHz. Keep the stream, private package
and listening samples outside the repository.

### Shotgun actions

The compact build uses eleven additional view clips from the supplied
hand sets. Six move the SPAS-12 and M1014 shell handling behind the
pistol grip. One repositions the Ranger shells vertically. The two
M1216 fire clips drive the tube cluster in hip fire and when aimed. Two
AA-12 reload clips place the support hand around that rotating assembly.
The S12 and USAS 12 retain the box-magazine motion. The inventory update
uses frame 50 in each AA-12 reload, at the end of the magazine's return
to its seated position. The ammunition update and the audible latch are
separate events.

### Local IW3 and T5 hand tracks

The full inventory can use a second optional layer. Set the IW3 directory
to the folder containing the supplied multiplayer zone and its German
localized companion. Set the T5 directory to the supplied Common zone.
The viewmodel directory is the public asset build's `raw/model` folder.
Use the paired Linker and Unlinker builds and the audio tools above.

```powershell
py -3 -B tools/field_local.py $client $linker $newPrivateDirectory --mw3-main $mw3Main --bo2-sound $bo2Sound --iw3-zone $iw3Zone --t5-zone $t5Zone --unlinker $unlinker --viewmodels $models
```

The builder checks the input digests before reading the plain zones. The
offline step uses FFmpeg's [XWMA reader](https://github.com/FFmpeg/FFmpeg/blob/master/libavformat/xwma.c)
for the short T5 effects. It binds the foreign hand tracks to the authored
model joints and leaves the IW4 arms, knife and sight transitions intact.
The local directory receives the compiled zone and two inspection files,
`cards.json` and `mix.json`. Keep these together outside the checkout.
Only `mod.ff` is mounted. The public [binding plan](../assets/weapon_motion.json)
provides identifiers and timing. Deployment checks the plan and the private
zone separately and only refers to the new clips with that zone installed.

The [coverage table](validation/weapon_motion.csv) records the first-person
tests. Each entry has one partial and one empty reload. The two elapsed
columns include command dispatch and game ticks. The empty test also
includes the final shot and recovery. The commit column is the configured
point in the reload. For tube and single-round loads it describes one
repeat cycle. The first round has a separate time. In the belt rigs the
closing frame sets ammunition. When an optic moves with the lid the front
post stays on the barrel and each sight group can be hidden independently.

A captured sound test covers the shot and empty reload in a real local
match. Offline rows only have decoded samples, cue resolution and timing
checks. The Commando and Galil sound tests preceded the final wrist pass.
The M4 and G3 share the audited sound sources with the later package.
The clips are retargeted performances. Their timing, grips, sleeves,
sprint transitions and finger placement can differ from the source game.
Weapons with a mounted suppressed pair keep their existing suppressed
sound where the supplied zones lack a matching pair. Cues for a common
mechanism can be shared by multiple weapons. Empty events that use the
same animation reuse its notes. The Kiparis handling annotation without a
matching sample is omitted. The IW4 knife, movement sounds and existing
effects continue to cover actions with no local replacement.

For an additional weapon check both sound perspectives, aimed and hip
fire, an empty trigger, draw and switch, sprint, partial and empty reloads,
rechamber and individual insertions. Check locked and unlocked profiles
and retest every compatible attachment. Update the local plan, digests
and coverage with the same build. Keep each substitution explicit and
compare the class, hand, world and replay views separately.

### Fitting the receiving view hands

Append `--fit-hands` when building with the full IW3 and T5 inputs.
The importer checks the static mount between the right thumb and index
finger against the receiving glove. It keeps an animated attachment intact
by rejecting an unreviewed movement. The R700 uses its own imported idle,
so its reference comes from the same IW4 glove on a mounted shotgun.

The sleeve adjustment keeps the wrist in place. It moves the shoulder
within the reach of the two arm segments and carries the bend of the elbow
with the arm. It only acts on profiles where the edge of the sleeve
entered the view. Apply this step once to the imported actions, before
adding tracks that only operate an optic. An edited camera angle or a new
hand model requires another review. The option is off for reproducing a
previous build. See [the in-game checks](validation/Arms.md#view-hands).

With `--motions` the same option also fits the R870, KSG and KSG 12
using the mounted hand and shell trajectory. The receiving weapon
determines the loading port and the orientation of the hand. The port
stays fixed relative to the gun as it rolls. The transfer keeps the
three original time spans, the ammunition schedule and every sound cue.
When using the separate T5 Stakeout body, apply `field_shells.stakeout`
to its three load clips before the view-hand fit. Its forward gate and
shell offset are specific to that body. Keep this adjustment out of the
older assembly with a different mesh.

### Fitted IW4 actions and installed weapons

Append `--handling` to the complete local command above to extend the
39 imported profiles with the other 53, including their attachment-only
actions. This option also requires the reviewed client
`main/iw4x/stage/iw4x_00.iwd` and the BO2 `mpl_patch.all.sabl` in the
sound input directory. Build in a new private directory. The old command
still targets the smaller set. The digest of the local fastfile selects
the corresponding setup in the server and client packages.

* `field_carry.py` works from the mounted IW4 hand performances. It fits
  the wrist, clearance and reload contact, then retimes interior joint keys
  and cues together. The original start and end poses remain compatible
  with the adjacent actions. Shared idle, sight transition and melee actions
  stay with the base game. The two higher tiers below use prepared
  MW3 and BO2 actions.
* `field_cues.py` and `field_modern.py` link 556 actions to the additional
  53 profiles. Of these, 31 use a single T6 shot, including the BO2 KSG
  for the MW3 KSG 12. The bank includes MP7 and AS50 identifiers. This
  identifies the source take, without implying a verified MW3 recording.
  The other 22 mix related T6 impulses. Six of 51 suppressed pairs use an
  individual suppressed take. The rest combine a suppressed effect from the
  same handling family with the action's short mechanical tail. Dry fire,
  draw, stow, knife and handling sounds can also be shared. World sounds
  can use a timed mix of local hand events and a filtered owner recording
  where no separate third-person take exists.
* `field_native.py` reads only the 29 existing raw weapon definitions
  in the checked client archive. The overlay includes the AK-47 Classic
  and its GP-25, AK-74u, M40A3, Dragunov and Peacekeeper. The latter uses
  the BO2 patch shot with fitted T6 controls. Installed animations, models,
  unlocks, identifiers, kit and ammo capacity stay in place. The overlay
  replaces individual sound and transfer fields while preserving duplicate
  fields and unrelated bytes. The mod never edits the IW4x archive.
* `assets/weapon_handling.json` contains field bindings and timings.
  `field_handling.py` checks the digest and exact coverage of profiles
  outside the imported set. A new profile, a new motion on any supported
  setup or a missing suppressed pair must be reviewed before deployment.
  The assembled zone, `personal.json`, `adjusted.json`, `cards.json`,
  `mix.json`, audio and animation samples remain local. The three
  segmented shotguns with a single repeated insertion use that action for
  both slots after the first shell.
* The simple counter checks in `validation/weapon_handling.csv` run from
  command or last trigger to the server's first observed transfer. They
  include command/poll latency and, for the empty case, fire recovery.
  Tube reloads report time to the last round. The single transfer delay
  in the weapon definition is measured from the action start.
  Frame captures and process audio qualify
  presentation separately.

### Transferred actions and multiplayer sound

The three full handling builds keep the same weapon and class keys.
The first uses fitted IW4 actions. For the second, pass
`--motions <private motion directory>` as well as `--handling`.
`field_transfer.py` checks the three prepared files before linking. It
imports 556 first-person actions for 21 MW3 and 32 BO2 profiles. The
transfer retains the current view and world models, attachment choices,
clip capacities, third-person locomotion, idle, sight transition and melee.

* The intermediate zone retains 520 sets of original motion tracks.
  `field_contacts.py` fits 36 actions to the actual grip and insertion
  positions, including revolver cylinders, belt boxes and segmented
  reloads. The heartbeat FAL has its own empty insertion frame. The MSR
  brings its magazine to the receiver before the latch frame. The three
  repeat-load shotguns align both wrists, the weapon and the shell at
  the start, repeat and end joins.
* `field_cadence.py` retimes selected BO2 cues from the prepared action
  events. The intermediate plan adds the reviewed keys to the base
  weapon definitions. Its 554 cue events apply to that zone only.
* The third build pairs a private sound zone with its complete
  `weapon_handling.json` in the same directory. It contains 560 timed
  cues and includes player and world shots, silenced shots, loading
  sounds for observers and separate hand events. The 650 variants
  include 219 with suppressors. Each uses its own attachment path.
  Keep the private recordings, sound tables and weapon files outside
  the checkout. The installer checks the two hashes separately and
  rebuilds the menu from the complete plan. It never falls back to
  the base bindings or applies the intermediate additions on top.
  The private IWD supplied for comparison stays outside the installer.
* In the complete build, six additional actions hold the support hand
  against the sliding fore-end on the KSG, KSG 12 and R870. This leaves
  514 original position and rotation tracks unchanged across 556 actions,
  counting one set per action. Both hip and aimed cycling use the grip
  constraint. Time the entire action, including the end of the return.
  IW4 plays bolt and pump notetracks at the asset's own rate. When that
  duration exceeds the weapon cycle, `cycle_rate` fits playback within
  it. Ten actions across these three weapons, Stakeout and L96A1 needed
  a rate change. The shot interval and the relative cue markers stay fixed.
* The world sound for drawing a weapon can differ from the first-person
  action. For 801 definitions the world first draw now uses the same
  lift as a regular switch. For 394 of these, including 298 from this
  transfer, the owner also needs a lift. A dedicated first-draw event
  always takes precedence. Check for separate action cues when adding
  entries to `PLAIN_FIRST_DRAW`.

The BO2 multiplayer event table maps the SVU-AS shot to the SVT source,
the S12 to SRM1216 and the XPR-50 to AS50. Several suppressed sniper
shots share the Ballista take. The MW3 suppressors use weapon families.
For the first PP90M1 draw, IW4x supplies the named PP2000 lift.
The empty reload still uses the PP90M1 lift. The MG36 and RSASS use
their ordinary raise for the first draw without an extra bolt sound.
The KSG 12 begins with a lift. Shell insertion starts in the next
action. The MP412 trigger supplies the shot once.

51 BO2 gear and handling markers have no confirmed multiplayer match
in the supplied table. Those keep the existing equipment sounds.
The source games' distance effects, mixing and environmental processing
are approximated by IW4x. The suppressed MW1 M21 still uses an IW4
sniper sound. Third-person movement uses the IW4 character rig.


### Timing and signal separation

Check every pair of hand events within each action, including different
magazine and sight setups. A resolved alias can stop too soon if the next
event takes over the same channel. Compare the full recording with a
repeat without gunfire. Check the portion after the next event starts.
Leave the original start time and ammunition transfer in place when only
playback is at fault. During a weapon change, check that later events from
the cancelled animation do not start.

The private sound build separates the equipment and mechanism layers
where they overlap a later event. The regular player reload channel
retains the main actions. The S12 previously lost the end of one sound
when the next one started about 45 ms later. A server log alone could
not detect this. No sample or relative event time changed during that channel fix.

[Transfer checks](validation/weapon_transfer.csv) describe the first-person
action count, cue coverage, load tests and remaining differences for each
profile. The nearby player uses IW4 character movement and separate
distance sounds.

The per-weapon notes distinguish use of the same source action in
several slots from separate recordings. A first draw can use the
ordinary raise, an aimed shot can use the hip recoil, and a final shot
can use the regular shot. The AN-94 reuses the ordinary drop for its
quick drop. The TAC-45 uses its drop and raise for sprint entry and
exit. The B23R shares the final-shot movement between hip and ADS.
The Five-seven and MP7 use BO2 actions for their shared entry.
The repeated FAL and SCAR-H reload slots match their mounted sight
setup. A retained marker denotes a sound of uncertain source identity.
The count of separated cues refers to individual timed uses of the
47 affected aliases, including repeated uses of the same sample.

### Private deployment

Pass `--local-field <newPrivateDirectory>/mod.ff` to `deploy.py prepare`
in place of `--native-hounds`. The client and server need the same private
zone, matching public texture archive, menu and scripts. Deployment
requires the reviewed public and private hashes. A compact build uses
the original map catalog and restores only the known dependency edit in
each approved custom arena file, with backups. Unrecognized edits stop
preparation. Keep the local build, source files, captures and installation
recovery directories outside Git.

### Original text cues on ports

Some ports provide the general text beep but omit both events used by
`setPulseFX`. The English staged Rust zone contains the two matching
recordings. Add `--text-cues` to the private build to make them available
independently of the map. This requires the exact source revision pinned
in [field_text_audio.py](../tools/field_text_audio.py). There is no map
dependency and no extra playback thread. The engine triggers each native
alias in the existing HUD sequence. The samples use private names.

The local conversion preserves both mono PCM16 recordings at 44.1 kHz.
It retains each alias's minimum and maximum volume, pitch range, channel,
flags, distances and delay. The builder checks the source hash, alias count,
mix, sample format and size before linking. The optional switch makes a new
private fastfile. The deployment allowlist remains separate from this build
option.

The isolated Search and Destroy comparison on Toujane used the same
Rangers spawn and a recording of only the game process. Before the change
neither alias resolved. The original writing sample matched 23 times
during the regular team and mission messages after the change, with no
matches in the control. This comparison used the 3.8 to 11.52 second
interval of each recording, a pitch sweep over the source range, a 650 to
9,300 Hz band and a normalized correlation threshold of 0.28. A separate
timed text element and direct reference cues followed this interval.
Both writing and erasure were audible. The team music remained audible
through the regular sequence. A custom test element alone does not
verify the complete end-of-match sequence.

### Checks for shared textures and loaded sounds

The packaging step checks the material names in the linked zone before
writing the runtime files. A mesh still bound to a loose rifle texture
can pass a dedicated server test and fail during client loading. The
regression fixture models this case with the Galil. Both a missing sheet
and a stale standalone material fail the check.

A local sound event can use one recording or a tuple of up to eight takes.
The converter accepts signed PCM16, mono or stereo, at 22,050, 44,100 or
48,000 Hz. Every take has its own sample name. A duplicate loaded sample
name fails the build. Existing single-take events keep the same layout
and default sample rate. The native linker round trip retained 94 samples
in 62 events for a four-weapon test, including five normal and suppressed
takes for both Commando and Galil in each perspective. That test used a
private development package. No source recordings ship in this repository.
