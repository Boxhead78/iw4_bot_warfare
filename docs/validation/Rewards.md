# Combat reward checks

This record distinguishes receiving an item, calling it and observing its
effect. The first isolated LAN pass covered all 46 selectable reward
slots. Assault and Support have separate UAV entries. Specialist grants
perks and has its own point and reset checks. An activation alone does
not establish correct damage, presentation or balance.

* Every entry below was issued and activated at least once. Tests
  included controlled temporary awards to reach rare actions. For native
  streaks the audit checks the real hardpoint callback. For scripted streaks
  it checks the deployment event.
* **Earned** records a later reward during combat outside the scripted
  grant for that bot and item. **Used in combat** includes controlled
  grants if the AI subsequently selected the item while fighting.
  The two columns can refer to different rounds. A dash means no
  qualifying observation in this sample.
* Kill totals describe a particular trial. Frozen targets, compact maps
  and elevated skills can make those numbers very different from normal
  play. These observations cannot establish overall frequency.
* Server observations are separate from client reviews. Unless noted,
  map icons, perspective, animation, faction audio, countermeasures,
  interruptions and clean exit remain open for individual review.
  No recordings, profiles, test DLLs or extracted game files are included.

## Assault

| Reward | Points | Earned | Used in combat | Observation or specific follow-up |
| --- | ---: | --- | --- | --- |
| RC-XD | 3 | yes | yes | Forward movement, manual detonation at 63 units, enemy kill, return to the FAMAS and complete round replay on Rust. Obstacles and audio need review. |
| UAV | 3 | yes | yes | Native UAV call accepted. Check sweep, cancellation and blind targets. |
| Care Package | 4 | yes | yes | Native drop marker accepted. Check crate, theft and award. |
| Hunter Killer | 4 | yes | yes | One impact during bot combat. In a separate controlled trial its owner received an artillery kill. |
| I.M.S. | 5 | yes | yes | Equipment placed and sentry damage credited in a controlled trial. |
| Napalm Strike | 5 | yes | yes | Eleven impacts in a controlled trial and ten on Rust in bot combat. Verify persistent fire and attribution. |
| Predator Missile | 5 | yes | yes | Stock remote missile activated. Seven enemy kills in a staged attack. |
| Sentry Gun | 5 | yes | yes | Sentry delivery activated. Verify retrieval, placement and fire. |
| Hellstorm Missile | 6 | yes | yes | Direct fireball and six traced impacts reviewed on Carrier. See [guided trials](Guided.md). |
| Precision Airstrike | 6 | yes | yes | Six enemy artillery kills in the isolated airstrike trial. |
| Harrier Strike | 7 | yes | yes | Seven strike kills and five gun kills during the control run. |
| Attack Helicopter | 7 | yes | yes | Cannon kill and point credit confirmed. |
| Valkyrie Rockets | 7 | yes | yes | Private launcher on Rust. Separate shots, boost, manual detonation, two kills and original rifle restored. See [guided trials](Guided.md#two-ground-launches). |
| Death Machine | 8 | - | yes | Sustained fire consumed all 150 rounds and returned the original weapon. A bot also hit two targets on Rust. |
| Dragonfire | 8 | - | yes | Forward flight, manual fire, one rifle target killed and safe return to the FAMAS. Pilot rotor loop restored. Also launched during a bot match. |
| AH-6 Overwatch | 9 | yes | yes | Six bursts, three cannon kills and departure. |
| Reaper | 9 | - | yes | Five confirmed kills within the active session on Carrier. A separate Rust flight ended 1.45 seconds after launch when a gunship rocket killed the pilot. |
| Strafe Run | 9 | - | yes | Two passes by all five aircraft on Rust with separate friendly and hostile views. Review damage and the overlapping icons at long range. |
| War Machine | 9 | - | yes | Six loaded and six in reserve. Direct hit, splash kill, reload and return verified. See launcher tests below. |
| Assault Drone | 10 | - | yes | Moved over the ground and fired on command. Target at 164 units died. Idle and moving tracks recorded. Check collision. |
| Stealth Chopper | 10 | - | yes | Sixteen bursts, eight kills and departure. Four kills on Carrier. Hostile aircraft hidden on a Rust minimap. |
| Chopper Gunner | 11 | - | yes | Forty-eight mounted gun kills on Rust in a high-skill stress case. |
| Attack Dogs | 11 | - | yes | Ten bites after a controlled grant. See [paths and replays](#dog-attacks-and-cleanup). Check counterplay and more routes. |
| AC-130 | 12 | - | yes | One 105 mm and two kills each with 25 mm and 40 mm on Bog. Aircraft and native marker matched in 357 of 358 samples, within 10 units on the last frame. |
| Pave Low | 12 | - | yes | Sixteen aircraft gun kills. SAM encounter measured. |
| Gunship | 13 | - | yes | Four rocket kills in a controlled trial. Rust logged four cannon and two rocket kills, including an opposing Reaper pilot. Operator release and departure recorded. |
| Juggernaut | 15 | - | yes | M240, stowed pistol, suit and 550 protection observed. See [collection tests](#armor-and-collection). |
| Osprey Gunner | 17 | - | yes | Three cargo awards and 30 turret kills on Rust. Review body and contact. |
| Swarm | 18 | - | yes | Twelve impacts in bot combat. Also twelve impacts and thirteen kills in a staged formation. |
| Tactical Nuke | 25 | - | yes | Twelve deaths on a 6v6 server, both teams included, match ended. |

## Support

| Reward | Points | Earned | Used in combat | Observation or specific follow-up |
| --- | ---: | --- | --- | --- |
| UAV | 4 | yes | yes | Support UAV called through its own slot. Verify team radar. |
| Counter-UAV | 5 | yes | yes | Stock call accepted. Confirm hostile-only interference. |
| Airdrop Trap | 5 | yes | yes | Deployed in combat. Check enemy pickup, blast and friendly handling. |
| Ballistic Vests | 5 | yes | yes | Pickup and extra protection observed. Test multiple teammates. |
| Guardian | 7 | yes | yes | Deployment in combat. Check aim cone, obstruction and damage. |
| Emergency Airdrop | 8 | yes | yes | Four separate deliveries and four landings verified. |
| Mortar Team | 8 | yes | yes | Nine impacts from one call in both a controlled run and a bot match. |
| SAM Turret | 8 | yes | yes | Two intercepts and two tracked takedowns in the anti-air fixture. |
| Recon Drone | 10 | yes | yes | The pilot received a red confirmation on a successful tag. Cold-Blooded prevented the same hit. An independent bot marked one target. Review the map display. |
| Advanced UAV | 12 | - | yes | On Rust a real activation showed two enemy headings, lost both under radar block and recovered them on the next sweep. A third arrow appeared only after Cold-Blooded was removed. |
| Remote Sentry | 12 | yes | yes | Fixed gun achieved a manual kill. Also called via the selected reward entry with a UAV already queued. Rifle restored on exit. |
| Stealth Bomber | 14 | yes | yes | Five credited stealth bomb kills in the controlled attack. |
| EMP | 18 | - | yes | Stock call accepted. Verify electronics, recovery and HUD. |
| Escort Airdrop | 18 | - | yes | Five deliveries, gunfire, kill and departure recorded. |
| Recon Juggernaut | 18 | - | yes | 425 protection, shield, stowed shield and radar observed. See [collection tests](#armor-and-collection). |
| M.O.A.B. | 25 | - | yes | Six enemy deaths in a 6v6 trial. Owner and allies survived and play continued. |

## Bot-selected rewards

Six short Team Deathmatch checks used 16 bots each, moving and fighting,
with no equipment grants. Each pair used the same map, game-time limit
and speed setting. The two samples had different players, ranks and
match outcomes. They show actual choices and usage, not a population
estimate. No reward costs, bot scores or player selections were changed.

| Team mix | Map | Assault | Support | Specialist | Opponent kills | Issued | Used | Perk events |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous | Rust | 6 | 5 | 5 | 112 | 12 | 11 | 16 |
| Previous | Matmata | 5 | 6 | 5 | 110 | 13 | 13 | 11 |
| Previous | Carrier | 2 | 8 | 6 | 94 | 6 | 5 | 18 |
| Revised | Rust | 6 | 4 | 3 | 138 | 13 | 12 | 6 |
| Revised | Matmata | 7 | 7 | 2 | 96 | 7 | 7 | 9 |
| Revised | Carrier | 7 | 5 | 4 | 83 | 8 | 8 | 4 |

Three rank-one players on the revised Rust run had no package. The
first Rust trial ended 14.3 seconds after a bot earned Remote Sentry.
That bot sought cover, followed a drop and had a target in all seven
samples. A Carrier bot earned a vest four seconds before the end and
entered a killcam. The remaining unused reward on the revised Rust run
was a supply drop. Its owner used a Predator and entered three killcams.
All other recorded tickets had a matching action by the same slot.

One bot on Matmata earned Hunter Killer and Valkyrie. The first drone
locked and hit. The pilot recorded two rocket impacts and returned from
the remote session. The current automatic second launch needs a separate
launcher and reload review.

## Rare rewards and launcher safety

Six additional combat checks gave pilots temporary access to selected
items on Rust, Highrise, Carrier, Bog and Matmata. Across all runs bots made calls
in live fights for each of the 46 Assault and Support slots. There were 25 slots with independent earning evidence.
The two UAV slots share their underlying effect. The remaining 21 need
a natural award observation before making any frequency claim.

In a four-bot Rust setup the pilot received a weapon, then chose when
to aim and fire. The first open shot killed one target directly and
another with splash. A teammate beside the next target exposed a race
between selecting a safer gun and firing a launcher. The initial pilot
spent two grenades before the swap, even though its preferred weapon
was already the rifle. The new check runs at each trigger request and
wakes the weapon selection logic when the shot is unsafe.

Five fresh runs confirmed the following behavior. The reference targets
had 100 health. Other players' fire was disabled during the setup.

* With a teammate about 56 units from the target on two runs, the
  bot used its FAMAS or AUG and retained all six loaded grenades.
* At about 160 units the bot chose its ACR and kept the full cylinder.
  With an open lane at about 436 units the launcher delivered the kill.
* With the same friendly placement the Death Machine could still fire.
  The bot killed both enemies and kept 144 rounds.

These checks cover the AI trigger path. The range was staged. They
do not establish the frequency of these situations in ordinary play.

## Compass checks

An Advanced UAV activation on Rust showed two sampled headings on
the normal compass. A third opponent had Cold-Blooded. Turning the
player by 45 degrees rotated the two bearings along with the map.
The player radar-block flag obscured both contacts. The arrows returned
on the sweep after the flag cleared. Removing Cold-Blooded revealed
the third heading. The normal UAV sweep can light up the center of
an arrow.

A separate single report had no heading. Its dot stayed at the sampled
position after the target moved, rotated with the player's view and
expired. The client receives no entity number or reference to track.
The standalone C++ test exercises invalid packets, timing, clipping,
fade and rotation. The Rust client check used 1280 by 720.

A follow-up on Rust activated an opposing Counter-UAV through the
game's UAV script. Its lifetime was set to nine seconds for the test.
In all three runs the server reported an active jammer, the client
showed static with no contacts, and contacts returned after the jammer
left. Setting the Advanced UAV's health to zero and signaling its death
removed the active UAV and the last arrows. This was an injected death
on a live aircraft. A launcher hit is a separate check.

* At 3440 by 1440, two contacts rotated with the player and a third
  appeared on removal of Cold-Blooded.
* At 1280 by 720 with compass rotation disabled, the heading-free
  sample and both arrows stayed fixed as the player's arrow turned.
* With 16 bots the pause menu showed the contacts on its larger
  north-up map before and after the interference. Two views faced
  45 and 190 degrees. Nearby enemy icons can overlap at this scale.

Compare the rendered symbol with the aircraft position and yaw
interpolated from the client's snapshots. Separate edge samples
from interior measurements. The counts below are frames with a
clear match to the expected icon. Orientation is measured in
five-degree steps.

* Overwatch and Escort Airdrop each had a median center error below
  0.6 pixels in 26 and 17 interior frames respectively. The largest
  observed error was below three pixels and one rotation step.
* The strafe run showed five aircraft. The 29 friendly and 21 hostile
  interior samples stayed within 1.6 pixels. Each matched the expected
  orientation to the nearest tested step. Distant aircraft at the edge
  of the compass can appear bunched together.

A four-aircraft trial on Rust launched a friendly Stealth Chopper
and Gunship alongside an opposing AH-6 Overwatch and Escort Airdrop.
All four calls succeeded. Of 92 interior samples, 87 matched the
expected icon at a normalized correlation of at least 0.65. The
largest center error among those matches was 1.17 pixels. A single
five-degree measurement step was the largest heading difference.

For Osprey Gunner, a player on the ground observed two bot pilots,
one on each team. The friendly aircraft had five interior samples
with a maximum center error of 0.89 pixels. The opposing aircraft
remained outside the map's interior. In a separate pass, normalizing
the image match over the visible part of clipped symbols gave 46
friendly and 51 hostile edge samples. The maximum difference from
the expected point on the edge was 0.62 pixels, with no detectable
heading difference at five-degree resolution. These measurements
use views from the ground at 1280 by 720. The engine clips icons at
the screen boundaries.

An opposing Gunship produced 10 clear interior matches within one
pixel. Of 34 edge samples, 33 passed the same correlation threshold.
The largest edge error in these 33 was 0.69 pixels. The remaining
sample lay in the lower right corner and measured 0.642, below the
threshold. No qualifying sample missed a five-degree step.

These trials verify particular views. They do not cover every map,
icon, aspect ratio or deployment path.

## Motors in remote views

The original five-device client exercise on Rust recorded engine start
and stop events, damage or marking, and the matching return to the
FAMAS. The sound mixer showed no track or rotor loop for the Dragonfire,
Assault Drone or Recon Drone. The Assault Drone still played its start
cue. The RC-XD, which remains visible to its driver, played both engine
states in the same exercise.

IW4 suppresses the pilot's loop on a model hidden from that pilot.
For the three internal views a single spatial emitter now follows the
physical vehicle. The model stays hidden from the operator. Bots retain
their existing on-model sound. Each remote session owns its emitter
and explicitly stops it before removal. A stationary turret has no
travel loop.

On the repeated run, all three vehicles switched from idle to motion
and back exactly once. Each active segment used a single mixer slot.
The motion cue began 1.77 to 1.80 seconds after deployment and the
coast back to idle completed around 3.18 seconds. The client reported
no matching motor between 220 ms and 2.25 seconds after each release.
The three session emitters, three units and three remote states were
gone on the subsequent server check. The RC-XD retained the same
two transitions. The mounted gun and both armed drones killed their
targets, the Recon Drone marked its target and the RC-XD detonated.
All five exits returned the original rifle.

The separate pilot recording of the Assault Drone includes the start,
track motion, firing and return. The idle bed uses a BO2 sample, the
moving track uses the supplied MW3 recording. The two small flying
drones currently share an idle and flight pair. A second isolated pilot
recording included both Dragonfire states mixed with a suspense cue.
Both recordings returned the test session to its muted state and
reported zero lost audio blocks. Check observer distance, destruction,
late viewers and a concurrent second unit independently.

## Armor and collection

On Rust an opposing bot received separate test grants and used the
interaction control to collect the supply box 72 units ahead. The same
actor performed both trials so a stale helmet, body or holster from the
first suit would be visible. The view from the ground covered eight
orientations per suit. Switching to the USP exposed the stowed M240
and, in the second trial, the shield attached to the back. Both suits
use the MW2 Spec Ops body with a different MP carrier rig. They share
the helmet and main armor. The shield, radio and loadout distinguish
Recon. Depleting the separate 550 and 425 point pools in a controlled
damage calculation returned the original head and body each time.

A second run used the local player's view. Both hold-to-use interactions
removed the crate. The M240 went from 100 rounds to 93. Switching to the
USP and back preserved those 93 rounds. Recon switched from shield to
pistol and back. Three pulses saw a nearby enemy before Cold-Blooded was
enabled. No report was sent for that target during the next sweep. The
first sweep after removing the perk saw the target again. The minimap
showed the corresponding change. The 4.2 second measured interval
includes the periodic armor check.

A separate firing test exposed an unintended bypass. A single knife
strike killed the wearer of either suit even with most of the armor
left. After the change, actual FAMAS bursts against the raised Recon
shield and the stowed shield on the back left 425 protection and 100
health. The exposed side fell to 323 and 76. The first knife strike
then left 207 protection. Further strikes exhausted the armor before
death. The standard suit fell from 550 to 448 on the rifle burst and
to 330 on the first knife strike. Health was allowed to regenerate
between some attacks. A fresh life had the faction model, 100 health
and no suit balance. The same knife still killed an unarmored target
and a wearer of the 50 point vest on the first hit. These are isolated
Rust trials with controlled grants and real weapon input.

## Dog attacks and cleanup

On Paris, ending the controlling script at removal could leave four
disposed dogs in the world and stop all replacements. The regression
test ends the worker on its own removal signal. A separate cleanup
thread now removes the entity. The rerun saw seven dogs in total,
at most four active, and agreement between the world and roster on
all 69 samples. Both ended at zero. The test observer also checks the
original entity after a delay so that receiving the signal alone
cannot pass the test.

At a van on Paris the same approach worked with a clear street and
stalled with two teammates in the path. Steering around nearby actors
restored contact with the intended target. In two follow-up runs the
second approach took 2.45 and 3.35 seconds. The feed credited the bite
and the dog was removed. The last approach was outside the observer's
field of view. These checks cover one obstruction, not all routes.

On Rust the ordinary replay used to show the owner's empty street.
A bite now uses the recorded attack camera when the entity and enough
history exist. A normal replay showed the dog, victim, YOU arrow and
player card. A final replay began on the attack. Skipping and taking
a subsequent rifle death cleared the tracked attack. Some low angles
still put the dog near the card. Tight turns need further review.

## Multi-barrel equipment

On Rust, logging each rendered pose exposed a discontinuity hidden by
the symmetry of the Death Machine. The firing clips restarted their
rotation on each shot. In the first-person test this produced 147
backward steps in 450 firing frames. Removing only the hub curves lets
the weapon keep the original 142 hand, recoil and belt tracks per
action. Comparing the regenerated actions against the test zone found
identical orientations and note times. The maximum measured positional
difference was less than 0.00005 game units.

The motor now advances on the client clock, including through ADS,
and coasts to a 60-degree position that persists across bursts. The
first external version still jumped 54 times over four bursts. The
network update rebuilt the weapon after it was posed. An experiment
after entity processing was also too late as IW4 had already locked
some skeletons. The current callback sets the pose after the snapshot
refresh and before entity processing. The same test with four bursts
showed no backwards step in 557 external samples including 238 firing
frames. The separate player test recorded 751 poses including 450
firing frames, three bursts, 150 reports and no reversed step. A
regular death replay showed 121 firing frames without a reset.
A one-round tap consumed a single round with no motor. An interrupted
burst relinquished its emitter when the shooter changed to the M4.

The two perspectives have distinct motor and rundown cues. The game
played the individual reports but never started the sustained sound
from the hand-held weapon fields alone. The fixture with recorded
first-person audio included two bursts. A separate observer run
recorded the spatial loop and release. In the 150-round pass all
three loops ended with one release each. Setting the first draw fields
alone fixed the third-person lift. Matching the time-zero animation
marker fixed the owner's first and subsequent draws. A repeat through
the M4 registered one lift per draw. The archived death camera
replayed the gun reports but initially omitted the extra motor. A
direct local loop request lasted only one frame. A long non-looping
test voice then stopped at the next gunshot after 69 ms. Separating it
from the reports fixed the burst, but that test voice could continue
through a skip. The client had already reverted to its own sound owner.
Sending additional stops after the switch did not help.

The paired implementation keeps the original 1.664 second stereo cycle
on the handling channel. The server records confirmed bursts on the
shooter. An archived viewer follows the replay clock and the paired
client renews that one loop while firing. The mixer discards a loop
that receives no fresh stamp. A built-in use command skipped the normal
replay during a burst. In this trial the motor stopped 12 ms after the
cut, with no release triggered by the skip. At the score limit the
original live device stopped at the decisive hit. The final replay
preserved all 27 reports and the motion past that hit. The motor ran
once over 2.755 seconds of game time including the slower frames.
The 136 firing poses in that pass had no reversed step.

The repeat on the paired build produced a single 730 ms loop for the
nine replayed reports before a skip. The mixer dropped that loop on
the first frame after the cut (5 ms). In the separate final replay it
kept all 27 reports, a 2.736 second motor and 139 firing poses with
no backwards step. The final card and YOU arrow remained visible
without labels over the models. The timer, card and camera cleared
together at intermission.

The normal unskipped camera played all 27 reports and one 2.653 second
loop. A process-only recording had zero discontinuities. The stereo
loop and release matched the local BO2 layers with normalized
correlations of 0.885 and 0.891 over the first 540 ms of each.
The mixer dropped the motor at the start of rundown. The separate
native release missed a strict 180 ms cutoff. Its voice ended 268 ms
past the camera cut and 1.982 seconds before active play. The source
had already fallen by about 37 dB at the cut. The remaining decay
was below the background in this sample. The test retains the
original rundown without truncating the recording. Compare world
poses separately on each side of a replay clock rewind. In this run
the live actor had 153 firing frames and the archived first person
had 122, with no reversal within either interval.

The War Machine test exhausted the initial six grenades and the six
in reserve. All four loader markers played. In one first-person pass
the carrier had seated at 1.613 seconds and the server transferred
the magazine at 1.612 seconds relative to the first reload frame.
The independent external abort stopped the reload sound after about
0.4 seconds and left six grenades in reserve with an empty cylinder.
Drawing again completed the load and a real hit on the viewer started
a regular death camera. The open cylinder, insertion, close, sights,
YOU marker and player card were visible. Both exhaustion cases restored
the M4 with 30 loaded and 60 spare. The single test map does not
establish timing or presentation on every client or game mode.

## Objective markers in replays

In isolated Search and Destroy on Rust at 3440 x 1440, the objective
markers used to overlap the image in killcams. IW4 clamps zero to a
positive minimum on the four waypoint sizes. Only the local replay
and class view now temporarily reduce the icon and direction pointer
sizes. Each value is restored independently on exit if still owned by
that view. Neither the team elements nor their archived state change.

The ordinary death replay showed the YOU marker and player card.
In live spectator view the two bomb sites returned after expiration
and after a deliberate early skip. In the skip test, client sampling
saw the sizes return from 0.01 to 36, 36, 25 and 12 after 989 ms.
A separate round ended with two actual MP5 kills. The five-second
winning replay included the last kill and its card without objective
markers. The next round showed the bomb and both attack markers.
The countdown reached zero at the last hit. The remaining slow-motion
tail follows IW4, whose timer covers the approach to impact.
These trials cover one map, two sides and one display resolution.

## Action slot and native weapon priority

The local build generates 30 action silhouettes with
`strike_slots.prepare` in a fresh linker directory. Merge its returned
images into the local weapon archive and use `strike_slots.bind` on
the matching feed registration before packaging. The registration runs
before init. Registering both each menu ribbon and the action version
on the server exhausted the shared shader table in the first Rust test.
The action replaces that registration, leaving the full ribbon in the
menu and award splash. A package without these resources retains its
existing icon path.

In isolated Rust TDM at 1280 x 720 all 30 distinct keys appeared beside
the native action binding. These were controlled queue displays. A
separate grant put Hellstorm, Dragonfire and Reaper in order. A stocked
UAV temporarily took priority, deployed, and returned the display to
Reaper. The dog command dispatched once, left no queue entry or display
weapon and produced two combat kills. A separate Osprey test wrote an
independent, already registered dog icon to the same slot. Hiding the
reward left that icon alone. Releasing it restored the Osprey. These
checks cover rendering and input ownership. They do not establish that
every item can be earned and activated in ordinary play.

## Kill feed and Assault chain

Use `strike_obituaries.prepare` on an empty staging directory, append
the returned images to the private IWD and run `strike_obituaries.bind`
on exactly the 25 weapon records in `RECIPES`. The two Valkyrie entries
share a silhouette. The action key, full menu ribbon and feed have
different artwork. Only `killIcon` and `killIconRatio` change. Retain
the native renderer, including team colours, names and the message fade.
There are no feed-only weapons in the player's inventory.

In two isolated Rust matches, the client displayed all 24 silhouettes
in four-row groups, with stock helicopter, missile and aircraft controls
at 1280 x 720 and 3440 x 1440. These were scripted obituary events.
In the first design the taller glyphs touched adjacent rows. After
resizing, the bright areas fit within 23 px at a 27 px row pitch at
720p. Test the stroke against bright and dark terrain as well.

Three separate guided shots on Carrier credited the player once each.
The ordinary flight took 5.45 seconds and the boosted shot took 3.80.
The split produced six independently timed impacts and one credited
kill. The adjacent ally retained 100 health on every pass. The original
rifle returned and the pilot saw the Hellstorm silhouette in each case.
These three passes used controlled grants.

A separate level 100 lab profile started with 40 free points. A server
transaction bought Hellstorm, Dragonfire and Reaper and saved all three.
After restarting both endpoints and changing from Rust to Carrier, the
active kit matched the saved order and the balance was 37. In a single
life the player fired the FAMAS at positioned bots. Six kills earned
Hellstorm, its cluster contributed the seventh point, another rifle kill
earned Dragonfire and its gun earned Reaper. The Reaper hit started the
next cycle at one, while the direct count remained seven. The score log
credited all ten deaths to the operator. Each deployment consumed one
receipt through the bound action, drew its own feed icon and returned
the FAMAS. No Predator appeared. This sequence tests the server purchase,
persistence and real input path after spawn. It does not test the act
of clicking a purchase in a menu or leaving it with Escape.

The expanded weapons exceeded the sorted world material table on
Resistance (mp_paris). The isolated pair with separate two-dimensional
art subsequently showed the Osprey action, notice and staged kill feed on
Rust, Underground and Resistance. See [weapon art](Arms.md) for the load
sequence and limits. Repeat the earned streak and real kill cases after
combining the art with the remaining equipment changes. Remote control
presentation and map inspection remain open.

## Rust equipment and cover

Two controlled LAN exercises used twelve test clients on the dedicated
server. The script fixed placement and issued use actions through the
bot input path. No human input or rendered client was involved.

* The Guardian at (1504, 1101, -232) facing 90 degrees dealt 14 per
  tick to an enemy 185 units away and 7 per tick at 403 units. Both
  friends in the beam retained 100 health. At 144 degrees, the visible
  side and rear targets and the target behind a wall retained 100.
  On a clear lane, the target 596 units away went to 72 while the
  target 760 units away remained at 100. The two lethal contacts in
  the first setup generated two Guardian credits.
* The vest crate supplied 50 points to each of three teammates,
  including the owner. Further requests from the same recipients
  and a request from an opponent were ineligible. A teammate and a
  brief enemy press left the trap armed. A full enemy press generated
  one trap credit, consumed the box and left both nearby friends intact.
* A metal panel between (1624.78, 1140.25, -217.26) and the position
  (1696.28, 1141.15, -212.39) passed a trace toward the crate but
  blocked the reverse trace at fraction 0.536. Earlier code spent the
  trap without hitting the user. Checking both directions kept it armed
  on this attempt. Moving from the open side around the corner while
  holding use also cancelled the action. Seven checks over the next
  second found the player still eligible and within 72 units but behind
  cover. Returning for a full press consumed the trap with one kill.
  A bot with the detection perk was ineligible before that test.

The trap now emits its charge once. Shooting the device to destroy it
still uses the equipment breakup effect. Audio and visibility need
separate client review. This test covers capture and effects of the
placed equipment. It does not rate autonomous site selection.

## Gunship, drone and missile controls

A linked pilot now sees IW4's own missile or cannon sight. The RC-XD
has no gun sight. Use the same input labels as the local game. A slight
dark offset on the cannon mask keeps the centre visible on a bright
deck. Only the backing moves. Releasing the controls restores the
normal panels. The previous helicopter camera periodically entered
the hull during a sharp turn. Updating the camera once per simulation
step and keeping it below the fuselage cleared the view on Carrier.

The Gunship fires from its rocket rack toward the sight's world point.
Eight shots are available, at least 1.35 seconds apart. A press between
two server updates also counts. The missile travels at 3,000 units per
second. It follows one continuous movement while the server tests each
segment for a hit. It does not follow a player who left the aim point.
A hit checks both distance and cover before applying damage. The outer
edge deals 35 damage. This is a gameplay setting for ground use.

* Two dedicated Carrier runs each recorded eight launches. Repeated input
  after 50 ms and a ninth attempt did not fire extra rounds. Seven
  targets died. One moved after launch and survived. A nearby teammate
  took no damage. These cases used staged targets and real projectiles.
* In the isolated client, the model stayed within half a unit of the ray
  in two sets of 22 and 55 samples. Four shots in the second run each
  had one launch, one flight loop and one detonation. The pilot heard
  a single continuous cannon burst in the separate stereo recording.
  The helicopter motor and both radio calls are part of that recording.
* In a 3440 by 1440 test, recon marked a target. The remote turret,
  Assault Drone, RC-XD, Gunship and Dragonfire each earned a kill. The
  player returned to the rifle after all six uses. The test supplied
  these rewards. Follow-up checks on Carrier at 1280 by 720 and
  3440 by 1440 compared the aim point on reflective and dark surfaces.
  They do not establish sight clearance on every spawn or piece of cover.

## Live bot match observations

Two unaccelerated team deathmatches used 16 bots, the regular skill
spread and a 7,500 point limit. No streaks were granted by the test.
Rust recorded 18 earned and 16 used. Terminal recorded 22 earned and
19 used. The counts cover streaks, with three Specialist perk awards
counted separately. On Terminal a bot earned Hellstorm, launched it
15.75 seconds later and killed a target with a submunition after another
5.4 seconds. The hit and the feed matched the same victim. Another bot
received the War Machine with six rounds. Receiving a weapon does not
demonstrate a successful shot.

Two Rust rewards arrived in the last seven seconds and Guardian arrived
at the end of Terminal. An Emergency Airdrop and a SAM Turret waited
much longer. The two 60-second votes ended at 4/8/1 and 6/5/4. Both
transitions followed the winners. The bot slot lists were stable through
the final five seconds.

### Supply routes from indoor spawns

A Terminal probe checked all 289 waypoints in the running server. From
one indoor start the first viable SAM site required at least 60 visits
on the walkable graph. The old search stopped at 52. From a different
start the first potential emergency toss took more than twice the old
walk budget. Five approach rays and a clearance check left 24 of the
289 points as possible destinations for an Emergency Airdrop. These
counts describe that snapshot, including its players and obstacles.

The bot now spreads a longer search over multiple ticks. It keeps a
shorter range in objective modes and after recent contact. Orders,
threats, hits, urgent objectives and loss of the reward invalidate an
approach. A bot can use an opening along the way once back on its feet.
Throwing still requires a clear line from the actual eye, a safe bounce
corridor and the normal in-game marker.

In a four-bot Terminal control, two bots started at the failed indoor
positions. Opponents stayed at spawn. The SAM Turret was placed 19.95 s
after the grant and the emergency marker consumed its ticket at 21.70 s.
A separate armed trial showed a contact abort and a new emergency
attempt on the next life. These were deliberate grants to test decisions.
A launch and a successful delivery of every crate are separate checks.

### Emergency Airdrop

The C-130 releases four crates in sequence. A safe place for the smoke
marker alone did not keep the last boxes off nearby roofs. The first
estimate checked four points 200 units apart, with three clear landings
as its minimum. The route check uses the waypoint index when present.
Comparison with a full search
agreed on all 1,853 Paris probes and all 602 Shipment probes, including
the map without an index.

On Shipment the first bot turned away from the planned lane to aim at
an opponent during the throw. Only one crate ended near a route. The
new throw checks its actual bearing after equipping the marker. It
keeps the ticket on interruption and holds the direction during release.
The bot waits briefly for the smoke to activate unless threatened or
needed at an objective. IW4 still controls the throw and crate physics.

In the repeat the first attempt was interrupted, the second released
one marker and two bots collected all four boxes within 44.4 seconds
of the grant. In a separate Terminal repeat, starting indoors, the
marker was released after 34.25 seconds. The owner took three boxes
and the other bot took the fourth. That bot also deployed its SAM
after 80.65 seconds. Opponents were held at spawn in these four-bot
probes. On Paris the previous aiming revision put all four by a route,
with three actual captures. Four landings, four reachable points and
four captures are distinct observations. The matrix now checks each
landed box for a route even if another box from the same drop was taken.

### Short and long bounces

A further live Shipment throw produced just two connected landings.
The second box stopped on top of cover and the fourth bounced outside
the accessible strip. The new landing check detected both. The test
wrapper expected an optional throw diagnostic that was absent in this
run. The saved four flight, landing and route records were checked
independently. A separate instrumented rerun recorded both diagnostics.

Observed rolls put the first crate about 275 to 460 units ahead of the
operator on level ground. The bot now samples five points 200 units
apart, starting at 275 and offset 32 units laterally. All five need
reachable ground and open sky. It checks between them and repeats the
test in the actual aim direction just before firing. This estimates
room for four releases over the observed range of marker rolls. A
moving player or collision can still affect an individual crate.

In the Shipment repeat the same starting position and bearing failed
the new check. The bot moved on and aborted one later attempt on
contact. The next throw put four of four on connected ground. Three
captures were observed. On Terminal the two indoor starts led to a SAM
after 10.75 s and a marker after 27.1 s. The owner and teammate took
all four boxes by 71.4 s. Both assisted runs used four bots and the
real release, landing and collection rules.

### Two unassisted matches before the final corridor revision

Two more team deathmatches filled to 16 bots at normal speed with the
60-second room and normal reward rules. The observer listened for
rewards, successful calls, projectile impacts and capture events.
The only test overrides were match settings and observation. No one
was moved, frozen, given a reward or told when to fire.

| Map | Assault / Support / Specialist | Earned | Activated | Supply captures | Vote |
| --- | --- | ---: | ---: | ---: | --- |
| Terminal | 6 / 6 / 4 | 12 | 12 | 1 of 1 | 4 / 5 / 2 for Paris |
| Paris | 8 / 5 / 3 | 16 | 16 | 3 of 3 | 1 / 5 / 1 for Carrier |

Each accepted use matched an earlier reward for the same bot and type.
The SAM was deployed after 33.45 seconds. The five RC-XDs and four
Hunters were used across both games. A bot on Paris earned Hellstorm
at six points, launched 1.15 seconds later, hit after 5.50 seconds of
flight and handed control back 1.10 seconds later. The impact event
alone does not establish a kill. The four single crates landed near a
route and a bot took each one. The multi-crate exercise above used a
grant. Neither of these two matches earned an Emergency Airdrop.

Both votes loaded their winner and both rosters held through the last
five displayed seconds. The next server load reached Carrier. The log
also reported 1,934 image category warnings after reading the Paris
waypoints and before the next rotation. The first names the Paris load
screen. The developer log alone does not establish a display defect.
This test did not include a rendered client.
