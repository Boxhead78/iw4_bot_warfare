# Weapon handling checks

## Recoil on Rust

Two connected runs used the same standing location, facing, ADS and
fire controls. Each gun fired three timed bursts in each run. Ammunition
was reset between bursts. The player received no corrective aim input
during a burst. The figures below average the largest absolute pitch
and yaw deviations in degrees in the three windows. The shot count
is the total for those windows, read from the clip changes. All three
stock guns retained their definitions.

| Weapon | Shots before / after | Vertical before / after | Horizontal before / after |
| --- | ---: | ---: | ---: |
| MW2 MP5K | 38 / 38 | 1.17 / 1.27 | 2.53 / 3.03 |
| MP5 with red dot | 33 / 33 | 1.73 / 0.87 | 0.53 / 0.97 |
| MW2 M4A1 | 33 / 33 | 0.73 / 0.73 | 0.50 / 0.50 |
| M27 | 33 / 34 | 1.77 / 0.77 | 0.43 / 0.60 |
| FAMAS Auto | 36 / 36 | 3.90 / 1.17 | 0.67 / 0.83 |
| MW2 M240 | 44 / 44 | 1.23 / 1.30 | 1.47 / 1.60 |
| Death Machine | 43 / 43 | 6.43 / 1.13 | 0.70 / 1.47 |
| Skorpion EVO with red dot | 43 / 42 | 10.00 / 2.40 | 1.90 / 3.40 |

The vertical extremes fell while the added weapons retained lateral
motion. View pitch and yaw were sampled to 0.1 degrees. There is random
variation between runs and the firing interval can change a burst by
one round. A short set of bursts is insufficient to determine overall
balance. The M240 and Death Machine also have different sight poses.

The local archive comparison found changes in 1,113 additional weapon
definitions. All 26 changed keys described gun motion or view recoil.
Shot damage, timing, clip size, reserve, motion and sound bindings were
unchanged. Automated checks also cover each generated attachment pair,
grip and fire-rate effects, recovery, both stances and the separate heavy
weapons.

### Follow-up on fast submachine guns

Six more timed bursts per gun compared the first adjustment with the
current build. In addition to pitch, the fastest submachine guns now
scale their random vertical and horizontal range with the interval
between rounds. The other weapons below are unchanged controls. As above,
each axis reports the mean of absolute peak angles in degrees.

| Weapon | Shots first / current | Vertical first / current | Horizontal first / current |
| --- | ---: | ---: | ---: |
| MW2 Vector with red dot | 87 / 87 | 0.85 / 0.83 | 1.40 / 1.35 |
| MW2 MP5K with red dot | 76 / 81 | 2.43 / 2.45 | 3.08 / 3.75 |
| Skorpion EVO with red dot | 85 / 87 | 3.40 / 1.68 | 2.20 / 1.35 |
| MP5 with red dot | 66 / 66 | 0.85 / 1.15 | 0.85 / 0.93 |
| PP90M1 | 87 / 89 | 1.58 / 0.87 | 1.47 / 1.15 |
| Uzi | 54 / 54 | 0.63 / 0.65 | 0.73 / 0.70 |
| Type 25 | 89 / 86 | 1.27 / 0.93 | 0.95 / 0.93 |
| Commando | 67 / 66 | 2.08 / 2.15 | 0.78 / 0.87 |

The largest sustained climb in the first EVO runs has fallen. Variation
on the unchanged weapons illustrates why individual bursts alone cannot
predict performance. The second sample used both red dots and iron
sights. Neither test measured controller aim assist or hit rates.

## Visibility of weapon parts

Before packing local weapon art, run the following command on each set
of generated first-person and world models with its matching definitions.

```powershell
py -3 -B tools/validation/check_model_surfaces.py $models $arsenalIwd
```

The check reads the dense single-skin GLBs produced by the armory tools.
It tries every distinct `hideTags` selection for each matching model.
IW4 can hide an entire surface when a single joint on it is hidden.
Keep interchangeable parts in separate primitives even if they use the
same material. A mask that hides every surface also fails the check.
The output identifies one affected loadout per distinct mask.

In the private BO1 trial, 82 of 90 models had overlapping masks. The
first in-game check showed a missing receiver and stock on the AUG.
After splitting the surfaces, the same 768 combinations had no conflicts. The AUG body was visible during its reload on Rust
and Paris. The separate reference set passed 2,628 combinations across
324 referenced models. These results cover mesh visibility only.
Inspect hand placement, optics, reloads and world views in play before
adopting a model. Keep local sources, captures and builds outside Git.

## View hands

The strip protruding from the Olympia on Rust came from a fixed skin
attachment between the thumb and index finger. The imported position was
on the other side of the hand. The same issue affected 320 T5 and 156 IW3
actions. The 556 transferred actions already had the receiving position.
A second defect let the cut end of the sleeve enter the view, especially
on the PM63 and G11.

The optional fitting step takes the static position from the receiving
idle pose. The sleeve pass keeps both hand orientations and the effective
wrist positions. On 69 actions with 2,432 sampled poses, the largest
wrist displacement after packing was 0.0093 game units and the largest
angular difference was below 0.007 degrees. A new reconstruction of all
476 imported actions matched the in-game candidate to 0.0093 units across
15,317 poses, including the first pose. All 887 note names and times
matched, including end markers. A scan of the linked weapon definitions
found the expected glove positions on all 1,032 actions with hands.
The other 56 actions only operate sights.

The isolated Rust client showed the strip while aiming the Olympia.
It disappeared in the same position after fitting. The four accompanying
pistols were the ASP, Makarov, Python and CZ75. A second run covered the
HS10, L96A1, PSG1, Stakeout and M60. On Paris, the G11, PM63, HK21 and
Olympia used a different set of sleeves. Each run checked partial and
empty reloads in the game and sampled the grip, sights and reload poses
in the captured frames. These are first-person samples. They do not
establish third-person, audio or complete attachment coverage.

The five-weapon Rust and Paris groups and a final three-weapon Rust
group covered the 13 IW3 profiles. All completed both load tests.
On the M249 the server credited the empty reload 5.65 seconds after
the request. The captured Paris view showed an open cover and an empty
belt display at 125.75 seconds. About 0.11 seconds later the cover was
shut and the belt was full, with no loose reserve remaining. The gap
between captures limits the precision of this visual check.

## Shotgun reloads

The original transfer left a loose shell on the previous receiver's
path while the right hand moved to a different gate. That difference
was easiest to see during a jump. An early correction followed the hand
but also showed a second insert on the way in or a new shell as the gun
came back up. The later sequence puts the entry hand at the belt, seats
one shell in the loop and returns empty. The bullpups roll around their
loading gate. The Stakeout uses a separate, shorter correction to the
shell path on its T5 model.

The prepared R870, KSG, KSG 12 and T5 Stakeout were compared across
12 clips, 368 poses and 51 event markers. The maximum differences between
the reconstructed and in-game packages were below 0.002 game units and
0.006 degrees. Durations, event labels and times matched.

On Rust the isolated client jumped during a reload, switched away
during a second reload and fired the last shot to start an empty reload.
The KSG 12 and KSG no longer showed a loose shell at the bottom of the
tested closing poses. The R870 and Stakeout also completed their loads.
An earlier Stakeout sample had a 1.32 unit gap from the closest sampled
finger joint to the cartridge. A corrected sample measured 0.073 units.
These measurements use the joint centres and a capsule around the round.
They do not measure glove surface contact. Review hand placement, sound
and the ammunition display in motion whenever the geometry changes.

## Commando magazine handoff

The installed Commando used one moving magazine for the ejection and
insertion. Its original path included a return below the source camera.
In the MW2 view that path was exposed before the fingers closed. Both
the start and the end could look right and the ammunition transfer could
still be on time. Checking the weapon name, clip and events missed this.

The fitted reload preserves the ejection velocity and lets the outgoing
box fall out of frame. The replacement follows the support wrist until
the magazine enters the well. Shoulder, elbow, wrist and fingers follow
the insertion. Both actions keep their original duration, events and
ammunition transfer. The independent rebuild compared 187 poses and 11
events against the private package. Maximum differences were below 0.001
game units and 0.00001 degrees.

On Bog at 3440 x 1440, with the installed weapon archives in the isolated
client, the FMJ case lost contact in 23 of 34 samples. The worst measured
gap was 8.02 game units. At the same spot the fitted FMJ case peaked at
0.46. Ten complete ultrawide reloads and five complete 1920 x 1080 reloads
passed the carry check across 515 sampled poses. These include two jumps
with the extended magazine. An interrupted suppressed reload retained
21 in the magazine and 60 in reserve through the switch to a USP. A new
reload finished at 30 and 51. The interrupted action was checked
separately and excluded from complete reloads.

On Rust, 31 distinct mounted combinations were tested with 9 rounds
missing and again after firing the last round. The first run provided
53 complete carry intervals and nine inconclusive intervals. The latter
remain recorded as incomplete. Five were covered in a repeat of the
first 20 combinations and four in a separate seven-combination run.
The repeat stopped at its time limit after 40 complete actions. No
later actions from that run count. Across the 62 distinct completed
checks there were 2134 sampled poses. The largest sample interval was
43 ms and the largest distance was 0.758 game units rounded up. Both the
magazine and reserve matched the expected counts for 30 and 45 round
magazines. These distances refer to finger joints and the surface of
the linked magazine. Glove appearance still requires visual review.

The Rust listening check used the isolated client process, with its own
sound session restored after the test. The first attempt stopped at the
process check before unmuting. The repeat recorded both actions without a
discontinuity. The mechanical release and seating were audible, followed
by the bolt cue on the empty action. The HUD changed from 60 reserve to
51 and 30 respectively at insertion. Relative to the local start of the
reload, the first sampled images with the new counts were near 1.53 s
and 1.51 s. Sampling resolution was about 44 ms. The server observed
both transfers on the following simulation ticks. The two preview files
use a constant 34 dB gain. This trial covers the operator's perspective.
It does not settle comparative loudness, third person or killcam quality.

## First equip, suppressors and reflex alignment

These are opt-in build steps. Apply them only to matching input tracks,
definitions and sound lists in a private build. The trials below used
an isolated client and server. The first three audio checks logged
mixer activity with muted output. Listening on the combined build,
including level matching at distance, remains open.

* The ASP and PM63 use the named suppressed lists from the supplied
  T5 multiplayer table. They select shared layers, with five ASP and
  four PM63 variants in each perspective. Seven suppressed loadouts
  and two open controls accounted for 25 owner and 23 nearby shots.
  All 37 suppressed reports used the intended lists.
* The equip check separated initial draw from empty hands, a switch
  from a FAMAS, putaway, return and instant spawn. The 13 weapons
  produced 65 matching paths, including 63 expected starts. An instant
  spawn without a draw must stay silent. A timing marker on a dedicated
  first-raise track leaves the ordinary raise intact.
* A nearby M40A3 initially missed its opening and closing sounds.
  The retest logged both stages on a one-round top-up and four middle
  inserts between them on a five-round refill. The obsolete continuous
  reload did not play. This trial covered 24 shots across 11 weapons,
  eight of which load individual rounds. Nearby first equip from empty
  hands needs a separate check.
* The red dot responds to the pitch of the mount. Correcting only its
  height could still leave the dot off target. The optional correction
  fades in and out on the paired sight animations of 14 profiles with
  55 affected definitions. It leaves the camera and bullet path alone.
  At 1280 by 720 on Rust, three held frames per adapted red dot gave
  57 observations. All 19 median centres were within 1.14 horizontal
  and 1.21 vertical pixels of screen centre. Twelve original sights
  supplied 35 comparison frames. The 28 tested variants, including
  nine other optics, had 62 trigger reports and 62 mixer starts.
  This check does not cover every attachment, transition or resolution.

## Per-weapon progression at death

The independent counters use the weapon and aim state recorded at
the end of the hit that put a player into Last Stand. A later swap
must not give the new gun a penetration or sight award. In a Rust
trial four deaths retained their original MP5 credit. The next session
read four, killed another six bots with 24 MP5 rounds and displayed
the first MP5 tier once at ten. Rapid Fire unlocked. MP5K and G18
remained at zero, including after spectator entry and a respawn.

In Search and Destroy the final headshot could close the round before
the obituary, with the challenge callback another 150 ms later.
Eligibility now comes from the live death. Matching the victim,
attacker, weapon and event time precedes consumption. A separate path
credits anti-air weapons for aircraft. The camouflage counter is updated
in the synchronous obituary. Announcements stop at the result.

Four isolated two-kill runs covered both teams and both head and body
hits. The client aimed and fired at bots on Rust. MP5 went from 13 to
21, with the two headshot records going from 1 to 5. All four inserted
post-round events were rejected. The attachment persisted and MP5K
and G18 stayed at zero. These were controlled target and log checks,
with the individual award reviewed in game. The original account
was not used.

## Optional secondary menu

Only a mounted package with matching definitions, cards and sound
data can enable the additional choices. The five T5 trials used
M72 LAW, Strela-3, China Lake, Ballistic Knife and Crossbow.
The class picker retained all five on different test classes across a
fresh client and server start. Lock-only launchers progress from a
credited aircraft instead of a splash casualty. Retest the complete
set, attachment exclusions, alternate forms and both perspectives
after adding the remaining game-specific assets. Do not infer availability
from a catalogue or from a recognized saved class identifier alone.

## Last-shot timing in the paired build

When IW4x read the raw definitions the compiled last-shot duration was
zero. A held trigger could issue a dry click after one fire interval
while the last live round was still cycling. The paired build restores
only a missing duration. It requires the four hip, aimed and last-shot
clips to belong to that profile and to agree on frame count and rate.
It keeps the rate of live fire and leaves existing nonzero values alone.

On the first integrated Rust build the client enumerated all 1,165
raw definitions. The independent clip inventory matched on all 1,111
weapon variants. There were 789 corrections across 61 profiles, 133
incompatible pairs, 97 bolt actions, 81 burst configurations and 11
segmented reloads. The 29 other original or IW4x definitions, three
held rewards and 22 feed descriptors did not change. The isolated
server agreed on the eligible variants and their durations. This is
a measured classification of that build, never a fixed list. Repeat
the comparison after adding or replacing clips.

The MP7 went from a 67 ms interval to a 200 ms last-shot hold. The
PDW-57 and KAP-40 had a 166 ms hold and the Five-seven and TAC-45
had a 291 ms hold. Two perspectives of the shot and dry-trigger
exercise no longer logged the five extra owner clicks or the four
extra nearby clicks. The ordinary MW2 controls retained their events.
This establishes timing and event dispatch. It does not certify the
mix or the separate melee sounds. A gap in one observer trace requires
another run for the latter.

## Start ammunition and cycling check

The supplied MW3 multiplayer tables, including the patch, agree on
32 rounds for the PM-9. With the local Extended Mags rule the clip
holds 48. Reserve ammunition on a clean spawn is 64 or 48. The BO2
FAL OSW starts with 25 and 50 spare. Its 1.345 multiplier gives 33.625,
so this build rounds to 34 with 41 spare. That rounding choice is for
IW4. M8A1 remains at 32 or 40. Two isolated issue passes covered both
ends of all 186 initial grants, including seven stock controls. The
second pass supplied the 37 client observations missed on the first.

The M60 now uses its own BO1 hip and aimed clips for the final round in
all 11 variants. Repeating the client enumeration on Rust after merging
the changes found 800 eligible variants across 62 profiles. All 1,111
labels agreed with the independent action list after accounting for the
M60. The other 54 definitions kept their original durations.

The empty B23R, Five-seven, P99 and TAC-45 already start locked back in
IW4. Applying the full source displacement again moved the slide beyond
its rails. Fit the source release to the existing open and closed stops
around the actual insertion. The isolated action pass had 354 slide
samples within the stops. The ammunition transitions were at most 20 ms
from seating. The merged zone retained all 38 events, the other movement
tracks and 95 separately checked actions. A correctly moving joint does
not establish that an optic or barrel mesh follows the right joint.
The B23R sight and P99 barrel still require review in the new model pass.

The optional local sound pass updates 60 definitions and adds nine BO2
swing takes across two alias lists. The nearby-player repeat covered all
21 final-shot, separate empty-trigger and melee cases, including the three
previously missed controls. The eleven MP7 variants still share a distant
mechanism sound. The mixer was muted in these measurements. Listening
at equal distances remains a separate check.

## Expanded weapon and finish notifications

The expanded archive registers the three-item weapon notice alongside
the normal award menu. A row selects the weapon in the class table and
either the level or the finish in the camouflage table. The two alternate
designs retain the base progression. The 103 level notices and 408
weapon-specific finish notices use the same presentation. This keeps
the 105 class cards out of the server shader configuration strings.
When another splash takes over, all three items check the active row
before drawing. The fallback for older packages remains available.

An isolated Domination run on Rust showed the XM25 and shield unlocks,
a regular challenge and an unrelated package notice. An earlier build
left empty artwork and a level suffix on the next message. That case
was clear in the repeat. Controlled headshot totals reached five for
Type 25 and 75 for M14. The client showed Woodland and Blue Tiger,
respectively. The LAW and SMAW notices were observed following a death.
These were display checks with temporary counters, separate from the
saved final-kill progression tests. The row count describes generated
coverage. It does not imply 511 individually observed unlocks.

## Keeping class and reward images available

A dedicated Domination start on Resistance (mp_paris) stopped at the
4,096 material ceiling before a player could connect. The sorted world
material index is 12 bits. The client and server now keep the armory's
flat HUD and menu art in stable entries beside the sorted world table.
Only single-image 2D assets from the active mod qualify. The engine
continues to load and own their image data. A lookup requires the
current image, yields to a real material from another zone and cannot
reuse an entry from an unloaded image. Map and model materials use the
original path. The standalone C++ test exercises the same registration,
invalid material shapes, a mod change, an image replacement, a competing
map entry and reuse of a cached address.

The combined candidate had 105 class cards, 105 weapon silhouettes,
32 badges, 30 action icons and 24 kill feed images. The game resolved
all 296 on a private set of nine display sheets on Resistance. Every
entry drew pixels. Thirteen special weapon HUD icons still used dark
previews in this build.

With these assets the client showed 2,920 registered materials on Rust
instead of 3,216. The same client continued to Underground (3,705) and
Resistance (3,739). All three showed the feed, award and action icon.
The class editor showed Commando and M72 LAW on the first and last
map. A long frame spanned that menu on Underground. A repeat from Rust
to Underground kept the editor open for 4.2 seconds and showed both
weapon cards, then the Osprey notice, action and feed after travel.
The client counts are snapshots after loading, not peak allocations.

A separate dedicated run started on Resistance in Domination and switched
to Underground S&D, Nightshift TDM, Creek Domination, Carrier One Flag,
Resistance S&D and Rust TDM. Each of the seven stages reached 16 live
bots. This was an accelerated sequence of real loads with a fixed test
order, separate from full matches and player voting.

In the expanded build with the Type 25 camouflage revision, compare
the two archives with the previous candidate. The changed members
are 13 HUD images out of 576 files and two SMAW definitions out of
1,261 files. Both weapons change three image aspect fields each. The
class images, 92 earlier silhouettes, reward graphics and all other
weapon records match. The zone source has eight additional camouflage
materials. The two-dimensional set still has the same 296 keys.

On Resistance with the new images, the private 1280 by 720 comparison
again exercised all nine sheets. The engine found every material. All
296 cells have at least 495 foreground pixels, measured more than 12
levels away from the gray background in at least one channel. In each
of the 159 weapon, action and kill feed silhouettes at least 15 percent
of those pixels have all three channels above 231. The earlier 13 dark
previews fail this check. Inspect the cells in addition to the counts.
These sheets test loading and contrast. Test the actual kill feed and
action slot separately for aspect ratio, reward identity and timing.

## Attachment contact after linking

From the repository root, run the linked geometry check on a matched
private pair. It requires NumPy and SciPy.

```text
python -B tools/validation/weapon_mount_contact.py <mod.ff> <bw_arsenal.iwd>
```

With 352 directly stored weapon models the test checks 2,828 active
mount and visibility combinations. It ignores unrelated optics as
supports. A heartbeat sensor needs a physical bridge between its moving
housing and its own fixed hinge. Acceptance requires a nonempty
inventory and zero disconnected housings. These counts describe
combinations, so one missing bracket can affect many variants.

| Private input | Disconnected combinations |
| --- | ---: |
| Combined loadout with the previous mounts | 367 |
| After fitting 35 surfaces on 23 models | 250 |
| After the sensor and M14 Classic mounting pass on 38 models | 0 |

All three results were reproduced with the public checker on the
finished private files. The last build retains 1,389 clips, 2,932 action
markers and 10,958 valid visibility masks. It adds one reference to the
mounted MW2 sensor material. The M4 sensor uses its original housing,
screen coordinates and support with a fitted pivot. Models without the
M4 switch omit the cable that would end in open space. A rail section
from the M14 Classic closes the gap under its external mount.

This check runs at rest. A passing result says nothing about display
updates or hand position during movement. Review those separately on
the actual rig and compare first person, third person and replay views.

## Direct projectiles and the second blade

Seven lethal hits on Rust reported MOD_IMPACT. The kill feed selected
the correct silhouette but the challenge filter previously discarded
that cause. The two paths now use the same seven-entry condition. A
controlled client fired a China Lake, both crossbows, both ballistic
knives, an M320 and an XM25 at test opponents. Each direct kill advanced
exactly one counter by one. The two knife designs share the Ballistic
Knife entry. The crossbows have separate entries. Eleven other sampled
counters were unchanged after each shot, including the USP platform.
An ordinary throwing knife remains outside this rule.

Three additional kills went through Last Stand. A G18, an MP5 Compact
and a USP each received one kill after a weapon switch. The MP5K stayed
at zero. The stock match log identifies some underlying weapons. The
assertions checked the actual challenge counters on the private profile.

In the private build with both left-hand blade models, the third-person
view showed both grips. The extra blade disappeared on a primary swap,
returned on re-equipping and was absent in Last Stand. A separate
dedicated comparison caught a ballistic knife remaining active while
downed. With the corrected secondary selection, the fallback was an
M9 when no suitable sidearm was available. An existing USP stayed
available. Builds without the pair of left-hand models leave
the attachment path off.

The interrupted-switch test exposed another error. Cancelling at
50, 200 or 350 ms could remove the BO1 left blade for the rest of the
equip period. Detachment now follows the actual weapon change. In the
repeat on Rust, both ballistic knives retained exactly one left blade
at all three cancellation points. A full switch at 1,250 ms removed
the blade on the M4 and restored it once on return. The four USP
controls had no blade. This test checks attachment state separately
from animation quality.

### Heartbeat sensor alignment

Use `tools/validation/tracker_projection.py` with an unobstructed stock
M4 reference and saved lossless frames from the same scene. A frame
must show the display at hip height. The script checks the scan arc,
white origin and obstruction separately. It rejects ambiguous displays
and bad controls. Six automated cases include synthetic measurements
at 1024 x 768, 1280 x 720, 1920 x 1080 and 3440 x 1440.

On Rust at 1280 x 720, the Commando glove covered 557 and 565 interior
pixels with two different sights. Moving the casing alone cleared both
but lost the white origin and put the top of the scan at 30.5 and
31.2 percent of the screen height. The private correction moves the
bracket and all eight joints of the sensor together in four models.
Both cases then showed no overlap, an origin around 85.4 percent down
the display and a scan starting at 13.0 percent. The stock control
measured 85.9 and 12.7 percent. The M4 grip lead would end behind
these mounts and stays specific to its original assembly.

Independent repeat measurements of twelve saved frames from each of
the three builds caught both regressions and accepted the corrected
set. The final in-game check covered 92 display samples, 14 local
and 14 nearby cases, 25 local shots and 23 nearby shots. The test
clients were muted. Mixer triggers and ammunition changes were
observed. Sound balance, motion outside those actions and other
resolutions require separate in-game review.

## Weapon descriptions in the native selector

The selector used to print the firing mode twice for the Commando,
FAL OSW, M4 Carbine, M16 and SCAR-L. The selector now prints it once.
The revised descriptions also cover Uzi and Chicom handling, the
default magazines of the MPL, G11 and USAS 12, the three revolvers
and both ballistic knife designs. The knife designs share progress.

The two private menu builds changed one of 1,263 archive entries.
A separate comparison reproduced both edits from the previous text
and checked all remaining entries byte for byte. It matched 319 menu
occurrences to 105 selectable profiles, 1,111 generated definitions
and 13 special definitions. The three weapons issued as rewards are
outside this comparison. These counts describe the definitions only.
Spawn ammunition needs an observation after class assignment.

All 15 edited descriptions were visible in the isolated 1280 by 720
selector. That early check used a blank front menu. A return from
XM25 to SMAW lost the click, and the knife preview showed one blade.

The new list equips each weapon directly. Two independent builds
agreed on all 1,263 files in the local archive. Six entries changed,
including the two menus, both pickup names and the two label tables.
The complete front menu ran on an isolated client at 1280 by 720.
One click changed class four from Strela-3 to SMAW. In class five
one click changed a crossbow to Ballistic Knife. The two blades
appeared in the row preview and on the class card. The test account
retained its two knife kills. Both tests reopened the list, cancelled
on another weapon with Escape and reselected the original row.
The saved identifiers were `smaw` and `knife2`.

Fresh bot classes choose the same body as the menu and still check
the mounted weapon and rank. The bodies differ in reload time, recoil
or ammunition, so alternating them randomly would give bots access
to different stats under the same name.

## Timing the weapon sounds

Use `tools/validation/weapon_action_cues.py` on a private single-client
trace. Supply the actual weapon identifiers. Repeat `--require` for
each action that needs proof. A normal stow and a quick stow have
different animations. The checker reads the local sound field and the
animation markers, pairs active voices by slot and identity, and
checks the time of each start. A cancelled marker must stay silent
through its original window, including a redraw that reuses the same
alias. Gaps and incomplete windows need a fresh run.

In an isolated Rust trace with six weapons, 114 scheduled events
started within 23 ms of the expected time. The 24 markers after
an interruption did not play. Matching those events alone missed
two silent actions. Of 51 observed actions the checker now flags
the Commando and M60 quick stows. Neither has a local event in
its field or its animation. A separate check on the linked table
found 440 such normal stows and 451 quick stows across variants.
The classic M4 has a marker on normal stow only. A shared field
on that weapon would play two sounds during a normal switch.

The normal stow mapping was checked on both the Five-seven and
S12 during two more private runs. These are control and coverage
measurements in muted clients. Audibility, volume and perspective
need separate in-game recordings.

## Challenge text before the next notification

First Blood could start while the Commando heartbeat sensor title
was still being written. The title now advances every 40 ms and the
description every 20 ms. The queue, three-second hold, glow and
half-second fade use the same settings as before.

The isolated Rust repeat used the last required kill for each of
eight weapons. Each expected weapon advanced once. The Commando
title and attachment were both legible before First Blood. The MK14
showed Mastery and Thermal Scope successively. These checks cover
the English text at 1280 by 720. A second check against the active
private archive reproduced the exact existing menu definition and
changed just the two timing values.

## Stowing a weapon

A trace of an interrupted jump and reload on Rust exposed silent quick
switches on the Commando and the BO1 M60. A separate set of fifteen
variants included seven silent quick switches. The linked game reported
`null.wav` for the general putaway alias. Checking only that a sound
field existed missed the silence.

The private build recipe in `tools/field_stow.py` compares the regular,
quick and empty stow tracks. The 501 affected definitions include variants
with attachments. They break down as follows.

* 475 had no owner marker on any of the three tracks and needed both
  owner and positional bindings.
* 13 had a mechanical event on the usual track. Eleven classic M4 variants,
  the M72 LAW and China Lake had empty quick tracks. Only those three
  clips receive a new marker at the start. Lowering an empty LAW shares
  its quick track. Keep the existing release or sight movement on the
  long animation.
* 13 had owner events on all three tracks. Only the positional binding
  changes on the eleven M60E4 variants, Death Machine and War Machine.

No distinct matching stow was found for each weapon. The new private
handling cues use three short gear takes from IW3 or T5 respectively.
The prepared T6 shoulder and generic movement aliases cover the T6
launchers, crossbow and reward weapons. The XM25 and M320 share the
IW5 SMAW lowering sound. These are substitutions. No recording is part
of the public recipe.

The combined private candidate retained the expected motion on 85
custom stow clips. Three new marker tracks were read back, with no change
to the other 82. The linked zone contained all twelve samples for four
new aliases. This verifies the data. A fresh client test must still
check playback, switching under interruption, adjacent listeners and
the volume of each effect alongside the next draw.

## Nearby weapon sounds

The old build played other players' reloads and draws on the local
`reload2d` channel. This could make a distant weapon sound close to the listener. The mounted game uses `reload` for all 39 standard world
reloads checked. The private rebuild moved 390 takes in 360 world
aliases to that channel. The Death Machine now uses a separate world
alias for the lift. The original owner cue still runs on its own track.

`tools/validation/weapon_sound_space.py` accepts the private weapons
archive and linked zone. Add `--trace` with the isolated client log
to check the channel table and each live binding. The pre-fix log
failed on 361 bindings. Two Rust traces matched all 1,307 aliases
and 1,700 takes. They include 548 world aliases, 310 owner aliases
and 458 animation cues. Some fields share an alias. Eight cues have
their own spatial layers. This comparison checks the mixer settings.
It does not establish that each sound played at the right moment.

A single nearby bot on Rust changed from Commando to AUG and back.
The isolated stereo recording placed the two raises to the left at
57.6 game units, then to the right when the listener turned 180 degrees.
Matching the original waveform in the high band gave 7.4 and 10.4 dB
more on the left, then 5.3 and 5.7 dB more on the right. The weapon
changed twice more at 1,289 units. No corresponding playback started.
The listener returned and heard a single AUG reload. The bot went
from 14 rounds plus 60 in reserve to 30 plus 44. One earlier attempt
exited in the client before joining. The repeat with sound and a
separate silent run completed. The exit has no confirmed cause.

A second Rust test compared the AUG, Commando and mounted FAMAS.
A switch to the USP at 350 ms preserved the ammunition in all six
cancelled reloads. Sleight of Hand moved the AUG transfer from
1,800 to 950 ms and the Commando from 1,600 to 850 ms. Both world
recordings still ran at normal speed. The local animation markers
and the remote recording need separate timing checks.

## Empty S12 magazines

The old cartridge pose ended at frame 24 of the empty reload.
The revised pose holds through frame 35, until the loaded magazine
comes into view. The isolated test covered eleven attachment variants,
44 carry intervals and 542 grip samples, including jumping, switching
and cancellation. The cartridge was hidden in 16 sampled views of
the empty magazine and visible in 50 loaded views. The HUD updated
between 1,672 and 1,693 ms against a target of 1,671 ms. The combined
private zone changed 33 bytes on one position track. It kept the ten
animation markers, other bones and the list of 8,196 assets. The
first test used the standalone motion build. Recheck the combined
build before deploying.

## Reloads heard by other players

The first Rust comparison exposed a fixed-length recording for the
entire third-person reload. The owner already followed the animation.
The private build now carries 246 short recordings for Sleight of Hand
and 16 corrected normal recordings for clips where the old event missed
mechanical actions. These counts are per clip and phase, not per gun.
The build uses the timing and audio of the existing animation markers
and retains the spatial mix of each source. It changes no ammunition or
weapon stats.

The client selects the recording while IW4 processes the remote player's
event. It restores the original definition before returning. The owner,
stock aliases, other mods and unsupported speed multipliers keep their
normal sound handling. IW4 also looks up the alias when a switch stops
a sound. An early test let the replacement continue through a switch.
A second test with the empty Dragunov caught one stop where the next
snapshot had already cleared the player flag. A stop may now use the
current valid identity in that case. Starting a new recording still
requires the next player snapshot.

On Rust six AUG, Commando and FAMAS magazine changes completed and six
interruptions kept 14 rounds plus 60 in reserve. The four replacement
reloads stopped 24 to 30 ms after switching. The regular FAMAS kept its
existing sounds. In a separate process-only recording the AUG insertion
layer moved from 720 to 360 ms. Switching at 350 ms stopped playback
44 ms later without another insertion. The comparison with a nearby
FAMAS and Commando included outdoor wind. These are listening samples
for specific events, not a loudness approval for every weapon.

On Paris the AK-47 Classic, AK-74u and Dragunov completed an empty
reload at both speeds. The rifles transferred at 1,800 and 950 ms,
the Dragunov at 2,000 and 1,050 ms. All six switches to the USP at
350 ms kept the magazine empty and all 60 rounds in reserve. The remote
sound stopped 23 to 38 ms after each switch. Both Dragunov switches in
that run had a valid next player snapshot. The current-only snapshot
case is covered separately in the C++ test.

## Shared asset table

With the new reloads, a dedicated Paris load failed while allocating
an entry. The shared entry table covers every asset type and includes
overrides. Its limit is independent of the 4,096 material slots. The
private r5562 build uses 61,440 entries instead of 49,332. It preserves
the 16-bit index format, allocator and reserved first entry. The two
ends of the free list follow the count. Apply the inventory changes
before preparing the radio client so both changes survive.

With the same content the isolated server loaded Paris with four bots.
A separate client enumerated 49,425 entries including overrides, with
99 indices beyond the old range. The highest observed index was 49,430.
The active material list contained 3,757 names and the enumeration
including overrides returned 3,889 material entries. This is a sample
after joining. It does not bound peak allocation during map travel.
