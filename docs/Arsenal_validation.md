# Arsenal and strike package verification

These are private LAN tests of the [IW4x implementation](Arsenal.md).
The [weapon inventory](Weapon_coverage.md) describes the remaining gaps in
the four reference rosters. No test establishes visual equivalence to another
game, or certifies that a player will like the controls or the balance.

## Combined package release, 26 December

[The new run summaries](validation/strike_packages.json) record the build
with 30 Assault, 16 Support and 12 Specialist entries. The earlier series
below document previous builds. They do not measure the Black Ops additions.

### Unlocks and classes

* On a synthetic r5550 client connected to r5510, the test executed the
  actual menu actions and checked the results over the network. All 58 rows
  were reachable. The test exercised scrolling, purchase confirmation,
  selecting and clearing choices. It completed 200 checks and spent exactly
  40 points. After both processes restarted, 120 checks passed with the same
  40 purchases, no new payments and zero points left.
* A separate profile with all twelve paid MW2 rewards already unlocked had
  28 available points. Asking for Tactical Nuke again left the balance at
  28 with zero new transactions. Both clean controls had 40. Another test
  saved Osprey Gunner and M.O.A.B. on separate classes for two points total.
* The dedicated test sampled 1,296 bot package assignments. All 144 attempts
  below level four were rejected. The remaining 1,152 covered 57 distinct
  choices. Tactical Nuke has a separate elite policy. A draw establishes
  eligibility and selection only. The two M.O.A.B. scenarios credited two
  objectives, retained progress over death and required 23 or 22 further
  direct kills depending on Hardline.
* All 12 Specialist perks ran through 48 steps over six spawns. Separate
  visibility and damage tests covered smoke, team restrictions, Marksman
  and expiry of the 3.5 second Recon mark.

### Matches and presentation

Eleven r5550 matches used 16 bots and one map per mode. One Flag ran at
normal speed. The other ten ran at four times speed. No rewards were granted
by the test in these matches. Observers inserted late HUD elements to check
cleanup. Across 18 rounds there were 927 spawns, 705 kills and 72 profile
kills attributed for challenges. All 288 viewer replays exited, with 5,760
sampled frames and zero retained test overlays. All 33 monitored device
lifetimes and 15 remote sessions ended. The deployment counters track custom
actions. An empty native action counter here does not measure stock reward use.

Separate granted exercises covered rare equipment, flight controls and
vehicle recovery. On Terminal the RC-XD reached the upper landing from three
starting headings and completed the descent. A separate round with active
opponents confirmed a bot kill and return to the original weapon. A private
r5550 client showed the earned weapon views, aim, hit and round-ending
replays for Death Machine, War Machine and the mounted shepherd. The
shepherd camera follows the moving animal. In-game sound playback and
full visual parity with the stock game still need independent review.

### Accepted native calls

The [native action follow-up](validation/stock_calls.json) uses a separate
LAN observer on the actual stock handlers. Each recorded use requires a
matching award, a successful handler return and removal of that specific
ticket on the next server frame. The figures exclude independent pickups.

In nine r5550 TDM matches the observer confirmed 39 calls across all 17
package choices that use native handlers. One match had no injected rewards.
Its bots earned and used UAV, Care Package, Counter-UAV and Emergency Airdrop.
The other eight matches granted rare rewards at spawn, leaving navigation,
targeting and activation to the bots. These include an accepted Tactical
Nuke. That proves deployment, with no inference about how often a bot can
earn one. The two four-recipient Emergency Airdrop exercises on Terminal saw
five of eight recipients make a successful call before time expired.
The separate mixed exercise there also ended with one unused delivery.

### Rotation and installation

[All 85 maps](validation/field_survey.csv) passed the dedicated rig and
collision tests. The route graphs loaded 35,388 nodes. The test checked
one clear line per map, the head joint offset, and a trace hitting only
the hidden damage body. It does not measure path quality on every surface.

In three more runs the uninstrumented release archives joined an r5550
client to r5510 with 16 bots. Each pair kept the client in the session
across a normal map change.

| Rotation | Joint LAN replies before | After |
| --- | ---: | ---: |
| Yemen to Rust | 103 | 56 |
| Nightshift to Nuketown | 93 | 70 |
| Carrier to Matmata | 85 | 69 |

A separate developer-mode transition from Yemen with an arena dependency
to Rust failed with exit code 0xC0000005 on r5510 and r5550. Normal rotation
and normal map loading passed. This remains a developer-mode limitation.
The matrix runner uses the normal rotation for this case and records the
actual speed. It does not repair the engine.

The deployment verified 53 independent backups, including both copies of
all 24 port arena files. The 57 targets matched the tested versions after
installation. The launcher, server settings, player stats and 48 entity
adapters retained their previous hashes. The standard PowerShell launcher
started Demolition on Toujane. LAN status and bot telemetry confirmed play.

## Earlier combat and replays

[Run summaries](validation/armory_runs.json) separate ordinary combat from
targeted exercises. Each of four series used 16 bots in Team Deathmatch,
Free-for-All, Domination, Headquarters, Sabotage, Search and Destroy,
Demolition, Capture the Flag, Arena, One Flag and Global Thermonuclear War.
The first three series ran on r5510, the fourth on r5550. Tests used short
mode limits at four times speed, synthetic identities and a local server.
Bot decisions during these 44 matches were autonomous. The server observed
equipment, scoring and replay events and injected late HUD elements to test
cleanup. The same 16 bot slots were reused. The counts below are cumulative.

| Observation | Result |
| --- | ---: |
| Spawns | 3,993 |
| Opponent kills | 3,158 |
| Kills mapped to the underlying weapon for challenges | 386 |
| Player slots with Assault / Support / Specialist | 68 / 61 / 32 |
| Package points from direct kills | 582 |
| Points for plants / defuses / captures / destroyed streaks | 5 / 3 / 3 / 1 |
| Devices created / removed | 19 / 19 |
| Remote controls acquired / released | 4 / 4 |
| Round results with replays | 71 |
| Viewer starts / exits | 1,136 / 1,136 |
| Sampled viewer frames / flagged leftover HUD elements | 22,720 / 0 |

An early Demolition trial ran past its time budget. Its replacement was
allowed to finish. Durations in the JSON are engine time. The replay figures
come from instrumented server state. They cannot detect an unrelated
client-side overlay, check the appearance of motion or confirm frame timing
on a monitor.

## Focused exercises

The 37 runs in `exercises` use the numbered [validation probes](../tools/validation/README.md).
They include controlled rewards, score events, movement, damage, inventories
and simulated menu responses. They do not measure how frequently bots earn
high streaks in ordinary play.

* The weapon sweep covered 1,192 loadouts across the 53 choices. The handling
  exercise cycled all 212 generated weapon definitions. It inspected the
  equipped weapon, model and tags, aiming, firing and reloading. The rank
  tests covered all 53 weapon choices and 37 selectable package rewards.
  Seven secondary requests in the inventory test were blocked by One Man
  Army as intended.
* The class editor exercised 144 transactions. Two 18-player runs, on Rust
  and Carrier, completed 216 class transfers including invalid input and
  recovery. Nine quick-menu resets also passed.
* The union of native action-slot calls and custom deployments covered all
  27 active selections plus the M.O.A.B. The 10 Specialist passives were
  sampled through 384 scoring steps and 48 respawns, including Hardline
  and changed classes. Counterfire tests registered 168 hits against 12
  targets. Eight denied placements retained the SAM before a successful
  deployment. Shooters used separate time windows to avoid crossfire.
* One additional Domination exercise in this set used ordinary play with a
  forced package selection rate to check objective and assist scoring.
  These events are excluded from the 44-match totals.

## Menu and client checks

An isolated English r5550 client used a synthetic profile. Local menu actions
were executed through the engine and checked through responses and state
queries. A separate r5510 server supplied the network trials. No live player
profile was imported.

* The 18 additional weapon unlocks and 37 package choices passed 110 checks
  immediately below and at their XP thresholds. All 12 profile promotions
  supplied a matching title and visible emblem state. Extended access to 15
  class slots was simulated. Prestige was not advanced on a real profile.
* A client verified the equipped weapon and clip for all 212 generated
  variants. Five pending classes transferred on a cold join. The selected
  class equipped and all five were restored after a fresh start. Switching
  to a second server exposed stale previews during development. A repeat
  with the fix restored all five defaults. Incomplete saves did not switch
  classes. A custom reward could be deployed while retaining an earned
  native reward.
* Controlled kills verified the SCAR challenge counters with zero, one
  and two attachments. Bling advanced with two. The attachment states
  changed after 10, 25 and 75 kills. Progress carried from Rust to Terminal.
* Width checks used the installed English and German font metrics. Each
  set covered 1,290 fixed labels and 726 combinations without a width
  overflow. This does not imply full translation or a visual inspection.

## Map rotation

The [rotation log](validation/armory_rotation.csv) covers all 85 configured
maps with the first installed arsenal build. The private server used the
play archive without probes at normal speed. It reached 16 bots on every
map and reported the expected 35,388 waypoint records across the rotation.
`replies` counts local status responses and `seconds` measures the time
from the first response on one map to the first on the next, including
gameplay. It is not a map load benchmark. These were short Team Deathmatch
games. The [earlier mode coverage](Pruefbericht.md) predates the arsenal.

The menu and combat checks above span several development revisions.
`shared_menu_sha256` identifies the shared arsenal archive, not the server
script build. The following tests cover the later air support changes.

## Air support and objective credit

The [airspace survey](validation/armory_air.csv) ran on all 85 configured
maps under r5510. It checked the 38 reward registrations twice and traced
6,383 connected waypoint samples. Seventeen maps have a solid upper surface
where the engine's sky test fails. The additional test accepts only the
measured elevation within two units, the correct surface and at least 800
units of empty space below it. Lower obstructions still block the trace.

| Geometry check | Earlier rule | Updated rule |
| --- | ---: | ---: |
| Clear sites | 3,658 | 4,517 |
| Maps with no clear site in the sample | 15 | 0 |
| Sites visible from the Reaper position | 3,381 | 3,446 |
| Maps without a visible site in the sample | 1 | 0 |

Registration measures whether the service is available. The following
[focused tests](validation/armory_ports.json) exercise the underlying mechanics.

* Twelve flights on Carrier and Matmata used Attack Helicopter, Pave Low
  and Osprey Gunner on both builds. The logs contain 767 flight samples,
  576 with a visible target. Attack Helicopter and Pave Low caused 56 kills.
  The four Osprey sorties delivered 16 crates. r5510 can omit damage and
  kill lines for bots in the game log. The victim's death callback supplied
  the count there. The r5550 count also matched the native kill records.
* Eight separate matches ended with a helicopter kill. In every case the
  last-kill camera used the vehicle, its owner received one Assault point,
  and the direct-kill counter stayed at zero. All 128 replay viewers exited.
* Reaper launches on the 17 maps produced 154 missiles and 154 impacts.
  Escort Airdrop released 84 crates. The two Strafe Run tests are separate
  in the same group. All 17 remote sessions ended and all 101 tracked
  devices were removed.
* Six controlled objective tests produced four HQ captures, three HQ
  destructions and three GTNW site awards. Each of the ten XP awards
  produced exactly one package point. The three GTNW matches ended with
  their own nukes and 18 victim deaths.
* The class checks cover 165 preset transitions, 288 editor transactions
  and 216 class transfers. Of 1,728 bot package draws, 288 below level
  four were denied. Every other draw produced a legal set. The earlier
  draw rule sometimes exhausted the last cost band on low-level classes.
* Six ammunition drills paired all eleven primary profiles with the MP9 32,
  with and without extended magazines. Across both game builds, 132 pairs
  and 264 reloads conserved rounds and left the other magazine and reserve
  unchanged.

### Native deliveries

The 16 maps missing a collision template each have a completed Care Package
and Sentry pickup on both game builds in `supplies`. These 64 pickups
are successful examples. Earlier attempts also lost drops to roofs or
awkward terrain. The Winter Crash example on r5550 is also part of
the subsequent throw series. Do not count it twice.

The `throws` array retains **all** attempts in that series. It covers the
same maps plus Broadcast and Rust. The median distance from the intended
position was 84.5 game units for the marker and 92 for the crate across 72
throws. An early pickup check found standing room and registered inventory
even when one Yemen crate was 1,316 units below its nearest connected node.
Only 71 of the 72 deliveries passed the additional proximity check.
`waypoint_offsets` records distance and height difference. This check is
a screen for inaccessible drops and does not prove a walking path.

Later builds require a connected waypoint within 256 units, at most 80 units
of elevation change, a clear trace and actual standing room before Use.
The `street` drills repeated six ordinary drops and six simulated losses on
Yemen. One forced loss used the marker and crate coordinates of the original
fault. The same six lost crates were recovered near their markers. All twelve
were picked up using the normal game interaction. The fixture positions the
operator at the site. No test awards an item simply for being close.

## Additional match series

The eleven `matches` in the air support report cover all eleven modes
with the later changes on r5550. These add 904 spawns, 692 opponent kills,
18 round results and 288 viewers. The five series together cover 55
autonomous matches with 4,897 spawns and 3,850 kills. All 1,424 replay
viewers exited. The cleanup probe found no remaining instrumented HUD
elements in 28,480 sampled viewer frames.

## Class switcher regressions

In a private client and server pair, a synthetic editor session checked
four perk combinations, a cancellation with all nine draft fields intact,
and three back-to-back class transfers. The native Change Class and One Man
Army menus read both accepted and pending weapon and attachment choices.
A separate case selected a class the original editor had never marked in
use. An earlier experimental build could recursively reopen a preview from
a focus event. The shipped path updates the local display fields inline.
Tests changed the initial focus in a temporary menu to exercise specific
rows. They did not send mouse or keyboard input to the user's game.

## Further weapon configurations and replay timing

The [additional checks](validation/armory_attachments.json) follow the earlier
212-definition build. Both r5510 and r5550 issued 1,330 equipment combinations
across the 53 choices. The two handling exercises covered all 350 generated
configurations on each version, including every compatible Thermal, Heartbeat,
Rapid Fire and Foregrip pair. They checked nine model indices, the visible
attachment tags against the stock platform, raising the weapon, aiming,
firing and refilling the magazine. During development the comparison found
15 mismatches on the FAL, AUG and ACR platforms. All were corrected before
the recorded sweeps. These tests inspect identifiers and gameplay state.

An isolated r5550 client joined an r5510 server. The server equipped each
of the 350 configurations, cycling the camo index, and checked the current
weapon and magazine. The client acknowledged a menu request after every
switch. The response was paired with the current server weapon again.
These acknowledgements verify a live connection. They cannot establish
the appearance of the scope, hands, texture or thermal highlights.

The sixth eleven-mode combat series on r5510 produced 900 spawns, 694
opponent kills and 18 rounds. All 288 viewers left the replay, with no
remaining instrumented overlays. One Free-for-All replay on Paintball
failed the independent timing check. During playback the available history
fell from 11,900 to 11,300 ms. The timer and slow motion were 600 ms late.
That run is retained separately under `prior_failure`.

The replay now tracks a contracting snapshot buffer before impact. One
synthetic viewer lost 600 ms before slow motion and another 200 ms during
the ramp in four exercises covering Paintball and Carrier on both builds.
The effect and timer moved from 3,700 to 2,900 ms relative to presentation.
Every viewer shared the adjusted history, with one camera and a clean exit.
Two controls had no forced trim. Three further matches on Paintball,
Matmata and Backlot Snow passed without forced changes.

The 16 earlier `supply_routes` exercises verified 32 native crate pickups
against standing room and the waypoint network. These positioned the
thrower beside the box for Use and cannot establish the approach on foot.

## Attachment challenge display

The unlock table supplied 321 matching weapon and attachment prerequisites
for the editor. Eleven options on the IW4x Classic AK-47, AK-74u and Gold
Desert Eagle have no matching challenge entry in that table. They keep
the engine availability check without a fabricated target. Both measured
fonts fit 1,520 fixed and 762 variable layout samples. The test only
measures text bounds.

A synthetic LAN client exercised 22 locked previews, one compatible and
one conflicting state. It compared each target and progress expression
with direct lookups on that client, including the sixth Marksman tier
and challenges tied to a previous attachment. The view tests forced
the lock condition without editing player data. Five further test views
focused the Heartbeat Sensor, Foregrip, Thermal Scope, Extended Mags and
Rapid Fire rows. All 29 menu responses matched.

### Walking to a live delivery

[Physical pickup trials](validation/armory_collection.json) use a private
r5510 host at 4x with ten test bots. The fixture looks for a suitable ground
position before the throw, freezes other players and disables shooting.
Once the real marker is thrown the actor must pick its own landed crate,
walk there, face it and hold Use. The observer measures every 50 ms.
It checks actual button frames and the granted reward, including a depleted
weapon's ammunition when the reward is a refill.

* In the first paired run, 34 of 36 deliveries on 18 maps were claimed.
  Summit had one route timeout. One Terminal bot spotted the opposing
  thrower and abandoned its retry. Neither received a reward.
* Two more paired runs on each map yielded four claims on Summit and
  two on Terminal. Terminal had two more combat deferrals. Separate
  Terminal runs for the supply and sentry deliveries both succeeded.
* Across the 46 approaches, all 42 successful claims had at least three
  movement samples and eight Use samples. The four failures are included
  in the record. These are isolated path and interaction tests. They do
  not predict how often a player in combat will collect a package.

Only the original box or its linked team models count as a visible
target. Ground and collision checks permit a short walk on the same
street. A blocked path can use the authored waypoint network for a
second approach. A close fight or a critical mode objective can interrupt
the trip. No failed path grants a reward.

## Level 100 and selectable Support M.O.A.B.

The [progression results](validation/armory_progression.json) cover 16
dedicated exercises and four remote-client checks. Earlier reports describe
the previous 70-level build with automatic M.O.A.B. credit. The current
requirements and boundaries are in [Career](Career.md) and [Arsenal](Arsenal.md).

* Both dedicated builds exercised all 100 purchase allowances and eleven
  separate prestige states. Malformed data, duplicate orders, invalid rewards,
  ineligible levels and overspending were rejected by the isolated ledger test.
* The Support drill crossed death with two objective points. It earned the
  chosen M.O.A.B. at 25 total points, or 24 with Hardline. Both runs verified
  a single deployment, enemy EMP and continued play. Neither Assault nor
  Specialist earned an automatic M.O.A.B. after 25 direct kills.
* Six bots drew 1,296 packages at nine ranks. The exercise checked cost,
  eligibility and duplicate exclusions independently of human purchases.
  The rank distribution for randomly generated bots scales with the new cap.
* The r5550 LAN client tried a locked Osprey, bought it and tried again.
  The first order cost one point and the retry was free. A lobby batch
  submitted the remaining rewards, saved two distinct classes and retained
  them after both processes restarted. The fresh client received no extra
  points on a repeated order.
* A separate, session-only profile exercised 18 checks using the generated
  menu actions, including cancelling a purchase, two confirmed purchases,
  three valid selections, and a Specialist removal and replacement. The
  frames reached the server on three independent classes. Test acknowledgments
  run in separate frames from the actions to avoid masking a menu response.
  No desktop input was simulated.

## Blocked call-ins and simultaneous rewards

When a native supply marker has no clear throw, the bot can look for a
nearby launch site along its existing waypoint graph. A bounded search
ranks reachable points by walking cost, checks the corridor and sky, and
rejects approaches close to a remembered threat. The bot checks the throw
again from its real position. A new task, combat or an urgent objective can
interrupt the walk. No step places the bot, teleports a marker or guarantees
a drop. An outstanding native ticket gets eight seconds of priority before
another earned field item can be attempted. This applies to bots only.

The [r5510 ticket timelines](validation/queued_rewards.json) show four
two-reward assignments in each of four sessions. These were seeded grants.
The first three 16-bot matches on Terminal and Highrise used 22 of the 24
assigned rewards before the time limit. Two approaches reached their goal
and five were interrupted. On Terminal slot 3 deployed a Guardian at 17.90 s
and the native sentry marker was consumed at 58.35 s. On Highrise a mortar
at 17.75 s preceded a successful Emergency Airdrop at 37.60 s.

The last session deliberately disabled normal movement and attacks. Six
attempts expired as expected. All four alternative field items still
deployed. Two native markers were consumed. A null use time records no
activation during that round. These observations measure use after an award,
without estimating the chance of earning one.

## M1911 and the in-match editor

The [sidearm results](validation/sidearm.json) cover the M1911 and the
in-match editor in 9c0ffed. The two dedicated builds ran the same four
probes on Rust with 16 bots. Each applied 1,337 logical configurations,
exercised the 357 generated weapon files, checked 24 paired inventories
and tested 54 rank boundaries. One r5510 bot independently equipped the
M1911 at spawn. The seven M1911 combinations used seven or ten rounds.

An English r5550 client connected to a German r5510 server. The server
equipped 357 distinct configurations. All 357 client responses matched
the weapon and all initial clip counts matched the definition. The last
acknowledgement and completion marker were logged before the harness
timeout. Separate in-engine frames show the iron sights, slide, magazine
change and suppressor. In a score-limit game three close shots took a bot
from 100 to 52, 4 and 0 health. The M1911 had its own obituary and the USP
challenge parent. Ten replay samples and the final frames covered the kill.

In the private client, scripted menu actions checked 16 sidearm states
and 13 package states at both 1024 x 768 and 1280 x 720. These included
the level 9 boundary, saving and reopening a class, the last gold pistol,
Osprey Gunner, the M.O.A.B., Specialist and cancelling a purchase with 40
points unchanged. A fullscreen pause during an active connection had
prevented the first Assault panel from responding. The retained editor
uses an opaque backdrop without suspending the game. The widescreen
package run tested that correction as an override. The 4:3 run used the
released property. The client test supplied focus and menu actions
through game scripts. No physical input devices were tested.

All 21,888 RGB samples from eight 72 by 38 control regions in the match
matched the front end after restoring the eight material bindings.
These comparisons cover individual controls. Subjective audio quality
and overall parity with stock content still need independent review.

## G3 and weapon list scrolling

In [four runs per build](validation/g3.json), both German r5510 and English
r5550 passed the same checks. Sixteen bots exercised all 55
level boundaries and all 368 installed profile combinations.
The full roster applied 1,348 configurations, including all 11 G3 builds.
A separate set of 13 bots checked 26 primary/secondary inventories with
both magazines and 52 reloads. Equipping the G3 before 886,700 XP failed.
It succeeded at level 45 and failed after the rank was reset.

The English r5550 client aimed, fired and automatically reloaded the base
G3, a Red Dot with Extended Mags and a silenced G3 in three separate cycles.
The initial rear sight blocked the post and the optic sat above center.
The final captures on Rust show both sights at the screen center, the
magazine change and the combination-specific sights. Two LAN sessions
each passed 16 scripted menu steps including the unlock, a saved class,
cancel and the actual Page Down action to the level 100 AK-47 at the
bottom of 19 entries. The test scripts set focus in the popup. At both
1024 x 768 and 1280 x 720 the bottom name, badge and focus remained visible.
The front end and match menu use the same controls for long weapon lists.

## G36C and class input

The [G36C checks](validation/g36c.json) use a single entry for both game
rosters. The connected r5550 client saw the locked class at 159,499 XP
and the unlocked class at 159,500. Both menu sizes passed all 16 steps
including save, reopen, cancel and moving to the last of 20 rifles. The
gun fired from the standard and extended magazines, reloaded to 30 and
45 and returned to 30 with the suppressor. Moving the aperture forward
gave the player more space around the front post. The post and the
reflex dot lie at the center in aimed views. Audio references match
both installations. The private client was muted.

The first English level test recorded a drawn G3 with no rounds spent.
The probe now samples the input gate after spawning. Eight of sixteen
bots had regained control by this point in each repeat. Freezing input at
this boundary allowed two full English tests to complete. Interrupted
draws are logged and an unfired weapon still fails the test. Combat
behavior is unchanged.

Both dedicated builds passed the 56 gates, 28 inventory pairs and 56
reloads. Each applied 1,359 configurations and fired all 379 profile
combinations. The level 21 bot spent six G36C rounds in each rank test.

## MP44, Skorpion and bot trigger selection

The [two-engine checks](validation/vintage.json) cover the MP44 at
5,156,300 XP and the Skorpion at 641,900 XP. Level 39 places the Skorpion
between Vector 36 and Mini-Uzi without moving a point award. Both engines
checked 58 rank boundaries, 32 paired inventories, 64 paired reloads and
1,381 issue configurations. Each completed 401 profile cycles including
the 22 new ones. The six first-person client cases used iron sights,
Red Dot with Extended Mags, and a Silencer on each gun. Each consumed
ammunition and refilled the expected 20, 30 or 45 rounds.

The 19-weapon control on r5510 found three incorrectly inherited trigger
modes. FAL Auto, MP44 and FAMAS Auto now request automatic fire. The stock
weapons and the two weapon rewards retained their modes. Probe 14 compares
the trigger query and the value cached by the real weapon change event
with the generated weapon. It checks the interval to half a millisecond
and verifies the tactical category. Both engines passed all 279 automatic
rifle, 88 SMG, 27 semi-automatic rifle and seven pistol cases. G3 and M14
EBR use the semi-automatic timing rules. A burst count of zero alone cannot
distinguish a semi-automatic trigger from an automatic one.

Probe 27 checks every configuration one XP below its threshold and tests
a max-rank bot's stable random draw with the profile chance at 100 percent.
Both engines selected all 17 profiles across their 401 requests. For 262
requests there was one compatible option, for 106 there were two and for
33 there were three. The second pass in each request supplies the index
of the intended option to test all 401 ordinary bot issues deterministically.
Each replaced the base gun, kept its attachments and rejected the additional
launcher control. Those counts measure eligibility and issue paths. Actual
match frequency depends on class, level, attachments and the normal 32
percent roll.

The real English client returned all 16 menu responses per weapon at both
1024x768 and 1280x720. Each case covered the last locked XP, the opening XP,
the preview, the attachment menu, cancel, save, reopen, focus on the last
weapon, and restoration of the test kit. The 40-point balance stayed intact.
Both rifles and SMGs now update the same rank line and five-bar comparison
panel used by all added configurations. No controller or physical mouse
input was simulated.

## Primary weapon camouflage

[Finish checks](validation/finishes.json) cover 15 primary profiles. Probes
28, 16, 21, 17 and 27 ran in separate LAN games on both r5510 and r5550.
Each server checked all 135 weapon and model-slot combinations. Each of the
90 gated pairs had to fail one headshot early and work exactly at the
threshold. The tests also covered class migration, invalid counters, invalid
secondary slots, a different prestige, cancellation, packet validation and
all 401 bot loadout combinations. The rank, class and challenge fixtures
were isolated from the installed player data.

A separate English client joined the German server with a synthetic profile
at 5,652,499 XP. An aimed G36C headshot against an enemy with 36 health took
Woodland from four to five. M4 Commando remained at two. The stock M4 Expert
counter remained at zero and the shared Marksman counter advanced to one.
The server rejected five invalid requests including slot 9, an unearned
finish, a different profile, the original M4 and the M1911. After both
processes restarted, the fourth custom class actually spawned with the
Woodland G36C. This live shot checks the award path. The other thresholds
use controlled counters.

The MP44 picker passed 16 actions at each of 1024x768 and 1280x720. The
tests included the Blue Tiger boundary at 74 and 75, saving, backing out,
and returning to the stock choice. A separate full-rank G3 pass covered
all nine selections, changing weapons and discarding a pending change.
The test exercised the real item actions and checked the server records.
No desktop input was simulated.

An earlier complete sweep had three missing SCAR-H 30 model observations
despite correct clip counts. A targeted rerun passed all 27 slot checks.
The final sweep waited for weapon and model readiness before proceeding.
It received 401 matching remote acknowledgments with correct magazines.
This is a technical check. It cannot certify the appearance of each view,
the sound mix or the handling of every animation.

## Release check and additional hand poses

The camouflage release passed two independent builds. The r5510 pilot
probe on Rust credited the helicopter to its player and matched the
recorded replay entity. The stacked delivery run accepted and used the
Emergency Airdrop. Pool snapshots from Resistance, Nightshift and
Underground peaked at 3,846 of 4,096 materials and 1,655 of 2,400 weapon
definitions. With the probes removed, a remote r5550 game stayed connected
across Resistance and Underground with 16 bots. The server returned 108
and 93 full-occupancy replies respectively. Each of the eight installed
package files matched the corresponding tested file.

[Additional sight observations](validation/aim_poses_more.json) contain
37 distinct platform and optic combinations from two independent passes.
Only consecutive samples with the full calibration geometry were kept.
The largest fit residual was 0.0329 in model coordinates. A repeat
measurement supersedes the older sample for a duplicated pose. Missing
animations in a test configuration invalidated that measurement. No test
model or test weapon ships with the release.

## Belt-fed light machine guns

The [M60E4 and M249 SAW checks](validation/belts.json) used r5510 and
r5550. On each build, 60 rank boundaries, 1,403 loadout and stat
combinations, 36 paired inventories and 72 independent reloads passed.
The two additions each have 11 configurations. Each server also exercised
all 423 profile definitions with all of these conditions required.

* The intended gun must be active and have a full magazine at issue.
* The equipped model, visible attachment set, trigger mode and bot weapon
  family must agree. Mounted primary models must also match every finish.
* The bot must reach full aim, fire live rounds and refill the weapon.
* A separate bot choice run must reject the locked option, preserve the
  random pick, issue the indexed eligible configuration and reject an
  incompatible launcher. All 19 profiles appeared in the random draws.

The first version of the inventory exercise supplied too little ammunition
for a belt. The corrected test starts the primary reserve at one full box
plus seven and still requires exact round conservation. The handling test
also used to compare eight unused MP9 32 skins. Secondary checks now
compare the issued base model. The finish exercise separately refuses
secondary skin requests and covers all 153 primary models per engine.

A connected client aimed, fired and reloaded six kits on Rust, including
the Red Dot and Extended Mags pair, and FMJ with Silencer. It showed 100
and 150 rounds after a forced empty reload. Four dropped weapons used
their own world models and HUD art. The hand, belt and iron sight checks
are visual samples. The muted LAN capture does not establish sound mix
or complete animation parity.

For each LMG, 17 front-end responses passed at 1280x720 and 1024x768.
They cover one XP below the threshold, the exact unlock, configuration
and camouflage, class storage, cancellation, the last entry (M249 SAW)
and restoration. The synthetic account had 40 points before and after.
These are connected client checks with test-only focus and input.

The first rapid-switch LAN sequence had three mismatched replies around
FAL Auto. One gap reached 8,150 ms. To avoid dispatching another weapon
during a stall, the repeat allowed 15.5 seconds for each ready state
and reply. It retained the same 450 ms initial delay. All 423 equipped
weapons and magazine sizes matched, with 423 matching client responses.
The slowest ready observation took 450 ms and the longest interval
between replies was 850 ms. The initial stall has no confirmed cause.

On the three-map asset check the smallest reserves were 242 materials
on Resistance and 723 weapon slots on Nightshift. Both maps and
Underground loaded and rotated to the next map with four bots. The
localized font check covered 558 fixed labels and 425 samples in each
of English and German with no measured overflow.

## Pump and bolt actions

[Checks for W1200 and R700](validation/bolt_pump.json) cover the German
r5510 dedicated instance and the English r5550 dedicated instance. Each
completed eight insert sequences, 62 rank checks, 40 paired inventories
with 80 independent reloads, 1,421 registered names and stat lookups,
441 handling sequences and 441 controlled bot choices. The spawn role
test seeds the opposite sniper status before replacing a primary weapon
and alternates the status before replacing a secondary. The flag must
agree with the primary afterwards. Both runs also checked 162 camouflage
models, all three secondary exclusions and class editing and recall.

A separate English client joined the German server. Each resolution
(1280x720 and 1024x768) passed 16 W1200 and 17 R700 menu checks with
a synthetic account. The last visible and selectable entries were
Model 1887 and M14 EBR. The account retained all 40 reward points.
In first person six equipped configurations lost ammunition on firing
and reloaded from empty one round at a time. The server observed
7, 4, 10, 6, 7 and 4 inserts, respectively, and exact reserve deltas.
Four dropped configurations and six bot-held configurations were
reviewed in the test client. The third-person meshes were adjusted
against the hand positions relative to tag_weapon_right. The first-person
hand sets are SPAS-12 and M40A3. Audio aliases were checked separately.
The rendering trial used muted audio.

For the counter test each participant used private test records. Enemy
bots had 36 health. With four headshots on each test weapon, the control
round recorded a headshot for M60E4 and two ordinary bullet kills for
M249 SAW and R700. Only the first counter advanced. At closer range all
three aimed kills were headshots. Each weapon unlocked Woodland. The
corresponding MW2 Expert records stayed at zero. Each platform still
counted one Marksman kill. After restarting both processes, the client
received the selected Woodland R700, switched to an unpainted W1200,
failed to apply Desert to it and switched back.

The connected run issued all 441 weapons. At each step the server checked
the equipped weapon and clip, opened a private client menu and waited
for a reply. All 441 replies arrived with the expected weapon still
active. The server sampled at 450 ms and all were already active. The
longest gap between replies was 850 ms. A second run required the
client menu to compare weaponname() with the issued name before
responding ready. All 441 matched. This time the longest measured
ready time was 500 ms and the longest gap was 750 ms. Only the server
checked the number of rounds.

The three dedicated map trials with four bots left at least 234
material slots and 705 weapon slots free. The limiting maps were
Resistance and Nightshift respectively. Both maps and Underground
completed rotation. The English and German font measurements each
covered 601 fixed labels and 429 samples without overflow.

## Two additional sniper rifles and two additional pump shotguns

[The validation record](validation/patrol.json) covers L118A, L96A1,
Stakeout and Remington 870 MCS. Both r5510 and r5550 completed 66 rank
checks, 48 paired inventories with 96 independent reloads, 1,457 weapon
and stat lookups, 477 handling checks, 477 forced bot choices, 180 finish
checks on 20 primaries and the five secondary exclusions. All 25 profiles
appeared in each set of random choices. Each build also passed 16 complete
and interrupted reload cases, 48 editor actions, 33 preset checks and 108
transfers with 18 players. The weapon draw fixture forces the selection
chance to 100 percent for coverage.

The remote English client passed 66 checks per resolution, at 1280x720
and 1024x768. Each series exercised the gate, last row, cancel, save,
reopen and restore. No points were spent. The English and German font
measurements covered 621 fixed labels and 437 samples each with no
overflow. A second network trial required a client-side weaponname()
match and an independent server check of weapon and clip. All 477
configurations passed. The slowest measured ready time was 500 ms.
The longest interval between replies was 1,050 ms.
Resistance, Nightshift and Underground rotated with four bots. At least
218 material slots and 669 weapon slots remained free.

The three sniper profiles share Intervention mastery. Starting at four
headshots each, R700, L118A and L96A1 earned Woodland in separate steps
against 36-health test bots at close range. The three counters advanced
one by one. Intervention Expert stayed at zero. Marksman advanced to
three. After restarting both processes, the client retained all three
counters, issued Woodland L96A1, switched to Remington 870 MCS and back,
and could not apply Desert to the secondary.

The r5550 client recorded 19 aim, fire and reload sequences on the
translation fix. The trial included 13 authored class weapons and the
two heavy rewards. The rewards received test ammunition. A second pass
exercised the four single-round loaders after adding ammunition in the
loading hand. The empty clips increased one round at a time with the
corresponding reserve debits. The world checks covered eight fired
configurations and eight pickup displays. The finish and optic
combinations varied by gun. Details of the hand motion remain specific to
the mounted SPAS-12, M40A3 and Intervention animations. The audio checks
compare aliases in both game installations. The client was muted.
A closer 1280x720 comparison with the mounted SPAS-12 confirmed the
loose shell on the Remington and the R700 cartridge in the hand. The
side carrier and scope cover part of the insertion in first person.

## Twelve additional submachine guns

[The validation record](validation/smg.json) covers the menu, dedicated
servers and a remote English client. On both r5510 and r5550 the dedicated
probes passed 78 level checks, 72 paired inventories with 144 reloads,
1,589 catalog lookups, 609 firing and handling cycles, 609 bot selections,
288 finish combinations and the exclusion of five secondaries. All 37
profiles appeared during the forced bot draw at maximum rank. Each of the
11 Chicom CQB setups fired three rounds while the trigger was held for
850 ms. Each engine also completed 16 single-round reload sequences,
48 editor actions, 33 preset checks and 108 transfers with 18 players.

The private client tested 12 selections at both 1280x720 and 1024x768.
All 408 responses passed. An additional 14 checks per resolution
followed the mounted Primary Weapon menu through the last SMG entry,
attachments, camouflage, back, save and review. The title now follows
the active page. The English and German font measurements each covered
681 fixed labels and 461 samples without overflow. Raising a synthetic
profile from 36,499 XP to 36,500 XP at level 11 granted the MPL and one
killstreak unlock point. The promotion and weapon notifications lasted
3.5 seconds each and the longer point message lasted 4.8 seconds.

All twelve guns earned Woodland independently. A synthetic profile
began with four headshots on each gun. Each lethal headshot against
an enemy test bot advanced only the equipped primary to five. Expert
on the underlying gun stayed at zero. Marksman advanced normally. Four
groups of three classes retained their selections across restarts of
both processes. A supplementary weapon mapping message was missing in
one group. The repeat confirmed all three messages. A shot blocked
by a riot shield gave no credit.

The client recorded iron sights, red dots, firing and empty reloads on
all twelve guns. A stalled EVO trial left a round in the magazine. A
repeat of that six-gun group passed. The exterior checks covered all
twelve dropped models and equipped bots firing with alternating bare
and Woodland finishes. Additional trials compared MP5K, Mini-Uzi, G18
and the shorter two-handed grip, now used for the MAC11 and PM63.
The reward check showed a bot firing the Death Machine and a second
test with the War Machine. The clip counts changed from 150 to 148
and from six to five respectively. The client was muted. The check of
mounted sound aliases does not establish mix quality.

In the release build 66 settled aim frames covered all 21 authored Red
Dot combinations. The comparison used 36 frames of nine mounted weapons
on the same map at 1280x720. In each frame the measurement uses the
largest connected red region near the middle of the screen. This keeps
an enemy's red equipment separate from the sight. On the additional guns
the farthest median offset on either axis was 3.11 pixels. On the mounted
guns it was 5.12. The median glowing area ranged from 122 to 196 pixels
on the added sights and 115.5 to 220.5 on the mounted sights. A smaller
quad did not consistently shrink the glow. These measurements describe
the sight picture and include weapon sway. They do not measure impacts.

After the sight revision, the English client and German server agreed
on the active weapon and clip for all 609 configurations. The slowest
measured ready time was 500 ms. The longest interval between replies
was 1,200 ms. Resistance, Nightshift and Underground rotated with four
bots and at least 170 free material and 537 free weapon slots.

## Additional handguns and machine pistols

The [sidearm results](validation/sidearms.json) separate trigger and inventory
checks from the client observations. Each of r5510 and r5550 tested 90
unlock boundaries, 1,670 catalogue combinations, 690 trigger and fire
cycles and 93 paired inventories with 186 reloads. All 11 B23R combinations
reported and fired three shots. With the profile draw forced for the test,
all 49 profiles appeared. The 690 indexed bot issues are separate from the
random draws. All 288 primary finishes still loaded. The paint test rejected
all 17 secondaries. Checks also covered 16 interruptible reload sequences,
48 editor cases, 33 preset checks and 108 transfers per build.

The English client exercised 16 steps for each of the 12 additions at
1280x720 and 1024x768. The 384 replies included locked and eligible
selection, attachment choice, saving and return to the stock choice.
The bottom rows were Gold Desert Eagle and MP9 32. In two further tests,
17 steps each, the MP7 and Executioner remained selected across a class
change. The FMG9 appeared only in the pending preview. Cancelling brought
back the Executioner. Test actions targeted menu items directly. These
checks do not simulate mouse movement.

The private client fired and reloaded all 12 base configurations and
12 fitted alternatives from empty. After every reload the magazine
reached the expected size and the reserve decreased by the same amount.
The ground and pickup models, prompts and icons were inspected for all
twelve. A bot also equipped and fired each fitted version. The MP412
uses the mounted swing-out reload in place of a top-break mechanism.
Audio references use existing aliases. The test client was muted.

The War Machine now ejects six shells and inserts six rounds. The
first render placed the incoming rounds off centre. Both carriers
now follow their mounted joint positions and the clip reached six.
The Death Machine belt moved during hip and aimed fire. Its clip went
from 150 to 135 to 123. A separate spinning-barrel experiment displaced
the hands. It was excluded. The barrels remain stationary.

An earlier promotion test needed a manually registered image. The
release now uses the class portrait in a 2-to-1 rectangle for the
duration of its own splash. The MPL, M1911 and L96A1 kept their proportions
and the following M4 badge was square. This removed 37 redundant materials.

The parent menu for secondary categories is part of the front end.
Jumping straight to a category during a match omitted its parent
heading. At cold startup the profile was unavailable to the test hook.
The final tests opened Create a Class after leaving a private match,
with an initialized level-100 profile. Both category paths retained their
localized titles through the attachment page, two Back actions and
reopening the same weapon. Menu actions were invoked programmatically.

The client reported all 690 active weapons in the expected order and
the server counted 690 correct clips. Each server check found the weapon
active at its first sample (500 ms). The longest interval between replies
was 1,050 ms. With four bots each on Resistance, Nightshift and Underground,
the smallest remaining reserves were 159 materials and 456 weapons.

## Additional assault rifles

The [assault rifle results](validation/assault_rifles.json) cover separate
dedicated sessions on r5510 and r5550. Both checked 102 level boundaries,
1,795 catalogue entries and their stat mappings, 815 active configurations,
and 116 pairs with 232 reloads. Holding the trigger for 850 ms consistently
fired three rounds on each SWAT-556, Type 95 and G11 and four on each M8A1.
The controller classified all 37 of these configurations as burst rifles.

All 61 profiles appeared in the random draw with the profile chance forced
to 100 percent and the test bots at maximum level. Separately, the indexed
pass issued all 815 configurations. Each build covered 396 primary model
and finish combinations, 17 excluded secondaries, 16 interrupted and
complete reloads, 48 editor cases, 33 preset checks and 108 transfers.

The isolated client checked each rifle at 1280 by 720 and 1024 by 768.
All 408 actions included lock checks and selection, cancelling, restoring,
switching classes and reaching the bottom AK-47 row. The visible card and
last-row samples were reviewed at both sizes. All twelve weapons fired in
both their basic and reflex configurations. The checks included magazine
and reserve changes, the in-game reload and the issued model. The level 53
test advanced from 1,282,099 XP by one point. Rank, B23R, SWAT-556 and the
reward token appeared in sequence. Both weapons became available and the
shared balance increased from 21 to 22.

Four pairs of private client and server starts tested individual Expert
counts. One aimed headshot per rifle advanced its count from four to five.
The other counters did not move. The native Expert counter remained at zero.
Marksman advanced once per kill, including from 75 to 77 across the two
SCAR-based kills with the Galil and CM901. The saved first finish survived
relaunch. Each group switched its third primary to the Remington 870 MCS and
back without lending the shotgun the primary's finish.

The first build with separate body materials exhausted IW4x's material
pool on Paris twice. Neither failing package was deployed. The revised
build groups 48 weapons on 12 texture pages. The color blocks through
4 by 4 and every original specular level matched byte for byte. The very
small shared tail of each BC1 page cannot preserve four independent final
samples. The final in-game survey covered Paris, Crosswalk, Underground,
Plaza, Seatown, Bravo and Nightshift with four bots. Paris used 3,937 of
4,096 materials after loading. The highest weapon count was 2,069 of 2,400.
The post-load counts do not measure temporary allocations during loading.
Each new package requires another test on the most demanding maps.

Two private network passes each returned all 815 matching weapon names and
magazine sizes, including all nine primary finish indices. In the second
pass two server-side handovers took at least 3.1 seconds and the longest
interval between client acknowledgements reached 7.7 seconds. These
intervals include loading and test-side work. They do not measure ping.
The delivered media reproduced the full menu test. First-person samples
covered the basic and reflex configurations of all 12 rifles after the
last sight and geometry changes. In 36 rested views, the measured red
cluster stayed within 1.71 horizontal and 1.61 vertical pixels of screen
center at 1280 by 720. The resulting world models kept 430,212 of
1,785,178 triangles across the 84 carried and dropped meshes. The change
affects distant detail. The twelve new rifles were inspected on the ground,
in bot hands and in ten regular and two round-ending replays. The preceding
and final replay runs are recorded separately.

These are original builds for the installed MW2 animation sets. AN-94
opening recoil is reduced for two shots at a fixed cyclic rate. The G11
uses a fixed non-magnifying sight or reflex, a 48-round top magazine and
the local P90 hand motion. It offers FMJ but no suppressor or larger
magazine. These choices do not establish matching source-game mechanics.
Mounted sound references were checked on both installations. The isolated
captures were silent. Sound in play, every possible camera angle and final
visual equivalence remain open.

The isolated r5550 client failed early connection from its startup config
with "Unable to read your stats." Both synthetic profiles showed that issue
even with a longer command sequence. IW4x has a ten-second wait for this
[read on connection](https://github.com/iw4x/iw4x-client/blob/r5550/src/Components/Modules/Party.cpp).
A client-only test menu waited for the front end to open before issuing the
same connection. The gameplay and menu packages were the release files.
With the original test profile the client reached team selection on Paris
and followed the r5510 server through a normal change to Underground with
16 bots. Startup connections before the profile is ready remain unreliable.

## Long-range rifles and player model order

[Anonymized run records](validation/sniper_rifles.json) cover the PSG1,
Ballista, AS50, SVU-AS, MSR, RSASS, DSR-50 and XPR-50. Each has seven
variants and nine finish indices, including the unpainted model. The same
series of checks ran on r5510 and r5550 before and after the compact
character package. Each build passed 110 availability boundaries, 1,851
catalog rows, 871 firing cycles and 132 paired loadouts. Both weapons in
each pair were reloaded. The earlier series also covered 69 custom bot
profiles and played each attachment configuration.

An isolated r5550 client returned all 272 menu responses over an r5510
LAN connection. Each rifle passed 17 checks at both 1280 by 720 and 1024
by 768, including rejection below its level, the last entry, saving and
returning. Three groups of three classes covered every new rifle. The RSASS
was a shared control in two groups. Each rifle advanced its own headshot
count from four to five without advancing the stock Expert tracker. The
test used a separate profile. On restarting the isolated client and server
a woodland XPR-50, an unpainted 870 MCS and the rifle again were visible
in the saved class.

A regression made the gun disappear when the hand model changed, including
with the stock Barrett in killcam. A control without the armor or minigun
had the same defect. Delaying the weapon list until after the first frame
prevented full registration. Resolving both teams and the environment's
ghillie suits first, then registering the weapons during the same startup
phase, kept all 15 weapon and hand combinations visible. Rust held 2,123
weapon entries. The matrix used the FAMAS, a woodland AS50 and the 870 MCS
with five hand sets.

The visual review covered basic and suppressed handling, magazine changes,
in-hand and dropped models, six regular replays and two final replays.
It included a second trial of the revised PSG1 eyecup and RSASS mount.
The DSR-50 uses a WA2000 hand set for the rear magazine and an Intervention
bolt action. The rifles share the installed M40A3 magnified overlay.
These are visual and mechanical adaptations. Exact source appearance,
each transition angle and sound in play remain separate checks.

The compact test carried the patrol shepherd and the rotary animation in
a local zone. It used the original map metadata and included no campaign
map dependency. Normal rotation loaded all 85 maps with four bots. The
tightest post-load pools were materials on Paris (3,583 of 4,096) and
weapons on Nightshift (2,125 of 2,400). These counts measure the state
after loading. They do not measure temporary allocation peaks.

The client identified every selected weapon and its magazine size in two
complete network passes. The later one had no server handover above 500
milliseconds. The longest interval between replies was 1.05 seconds,
compared with 5.75 seconds in the earlier run. These figures include client
and test work. Multiple scene checks in this section were silent.

The isolated test client joined a 16-bot server on Paris and followed
the normal rotation to Underground with release gameplay and menu files.
With the original arena data restored, both engine builds also completed
the private four-bot developer test from Yemen to Rust at 4x. This covers
the new compact load path. Keep the existing normal-speed safeguard for
servers that still load the entire extra map.

### Remote weapon selection after a successful map load

The 871 added configurations were not the whole inventory. With the full
set loaded, a connected client could report ownership of a stock action
slot and still fail to switch to it. The startup path now registers the
native reward table, remote helicopter controls and three AC-130 calibers
before attachment variants. In the LAN test, the Osprey controller switched
to the remote gun, fired and released the seat after the sortie.

This is a research milestone on the feature branch. Do not deploy the full
combination list to a standard pair of IW4x installations. The weapon pool
has room for 2,400 definitions, but the normal network format transmits
only 11 bits for a selected inventory item. The last confirmed entry in
the measured stock list was 1,111. Entry 1,112 already failed. Late items
included the Dragunov and several AK-47 Classic configurations. Removing
all added pairs for a control restored those weapons. Registration on demand
after a map had loaded caused a client disconnect.

A separate private experiment used matching 12-bit builds on both ends
with a different protocol number. The client confirmed 111 of 111 sampled
stock names, including the end of the list. The Dragunov and the suppressed
AK-47 Classic with extended magazines both fired, reloaded, dropped, returned
to inventory with the right ammunition and allowed a normal respawn. The
first pickup attempt placed both dropped guns together. Separate drop
locations removed that ambiguity. No engine binary ships with this change.
The standard-build configuration still requires a bounded pair list.

## One strike package per player

The menu and game now use a single choice for the current player and
prestige. Changing weapons, editing a class, toggling Bling and switching
to a default class leave this choice alone. Only an explicit package edit
sends the three reward IDs. The server validates all three before saving.
It keeps the active life separate from the next spawn. The first valid
older choice in class order can seed a missing player record once. Changing
prestige cannot import the previous choice again.

The isolated r5562 client used a private test driver to deliver UI events
inside the game. The r5510 server logged class responses and actual weapons.
On a 3440 by 1440 surface the original class menu had a centered 4:3 parent
and left-aligned items. The engine found the hovered row but discarded its
click outside the parent. Expanding the parent to the viewport fixed the
first click at 17 and 66 percent across a row on entry and at 31 and 66
percent in the pause menu. The native actions selected a Type 25, then an
MP5K on the next life. Auto-assign, One Man Army and the change-class dialog
use the same parent correction. Auto-assign was also tested during a match on the isolated server.
The pause menu hides behind the editor until the last child closes.

The client exercised native button actions and list scrolling at 1280 by
720 and 3440 by 1440. A separate 1024 by 768 capture checked the background.
The test retained the full IW4x class and reward action paths. An isolated
player with five pre-existing class records and an unlock ledger imported
UAV, Predator Missile and Osprey Gunner. Editing the package retained the
current life and applied three Specialist perks on the next spawn. After a
full client and server restart, both a custom and a default class received
the saved package. The six old files stayed byte-identical.

See [the menu and server measurements](validation/player_packages.json).
The interactive checks used the installed weapon roster with staged menu
and script changes. The dedicated equipment checks used the expanded
69-profile build. These tests do not establish inventory compatibility of
the expanded client with a standard server.

## Magazine timing, sounds and ammunition

The [reload measurements](validation/reload.json) cover 79 unchanged
stock controls, 134 new class configurations with stock or extended
magazines and both temporary weapons. The starter grant is the total
number of rounds, including the loaded magazine. The cap applies to
spare ammunition only. Extended magazines move existing rounds from
reserve into the weapon. They do not multiply either allowance.
Probe 30 exercised all 871 configurations twice on a dedicated r5510
test server, through the actual bot weapon exchange. It checked the
magazine and reserve with and without the extra ammo perk. Probe 24
tested 132 two-weapon loadouts. All 264 reloads conserved rounds and
left the other weapon unchanged. Probe 29 passed 16 complete and
interrupted single-round sequences.

The first-person sound events use the multiplayer hand clip's own
names. Alternate G36 and M1911 alias names were present in localized
data but failed an audible comparison. The M4 and USP actions sound
correctly with their own notes. Isolated process recordings confirmed
the change for these and the Type 25 on Rust. Availability checks of
other event names do not constitute an audible test of each gun.

The engine exposes one ammunition transfer time per weapon. Magazine
seating is measured across tactical and empty clips. Belt-fed guns keep
their existing box until the feed cover closes. Pumps and the R700
retain per-round commits and separate start and end sounds. Four bolt
rifles use an additional local-only empty action. Both reload clips
seat the magazine at frame 47. The empty one then works the bolt and
finishes at frame 116. Two local builds produced identical files.
The public build only references the mounted clips, whose empty action
opens the bolt first. Its magazine event runs later than the HUD.

The new class definitions had omitted the engine's perk inheritance flag.
With Sleight of Hand the Type 25 now reached magazine transfer in 800 ms
instead of 1,500 ms. The G36C changed from 1,350 ms to 700 ms. The TAR-21
and M4 controls were unchanged. Probe 30 also checks the engine's perk flag
for each variant. Both finite streak weapons keep their separate rules.
Two controlled Type 25 switches confirmed that interrupting before contact
keeps one round and sixty spare. After contact the result was thirty and
thirty-one. No ammunition was added or lost.

## Standard IW4x inventory

On the standard network the client must be able to select the entire
stock roster, including controller weapons and the weapons at the end of
the original list. The stock and added lists use the same weapon index
space. The game can load more definitions than it can send in a selection.
The default build keeps all original definitions, all additional weapons
and every single attachment. The menu and the server read the same list
of allowed pairs, including both selection orders, from `mp/bw_bling.csv`.
Original attachments and their unlock requirements remain in effect.

The [standard inventory checks](validation/standard_inventory.json) cover
the 69-weapon release. A connected client covered all 584 added variants.
Each selection also required a matching server-side weapon and clip count.
A second run sampled 111 original weapons. All were selectable, including
the Dragunov, the AK-47 Classic with Silencer and Extended Mags, and the
AUG HBAR with FMJ and Thermal. A separate unmodified r5562 client fired,
reloaded, dropped and retrieved both the Dragunov and the AK-47 Classic
on an unmodified r5510 server. After each death it spawned with a FAMAS.
The earlier 12-bit prototype was confined to a separate test installation.

The preset probe logged 56 phases across four players. In a saved class
with Red Dot Sight and FMJ on the SCAR-H 30, the first attachment
remained usable. Both attachments were unlocked. A valid pair restored
in reverse order. A new request for the unsupported pair left the active
pair, sidearm, package and original weapon slots intact.

The menu test used a private r5562 input build. The Type 25 opened after
ten wheel steps at 3440 by 1440. FMJ and Extended Mags worked in either
order. Selecting a conflicting attachment kept the first and remained on
the correct screen. Returning from camouflage allowed a new second choice.
On Shipment Long in GTNW, the first click selected a custom SCAR 5.56
and the second selection switched the next life to a stock Grenadier
class. The saved Specialist package applied to both lives.

## Eleven more light machine guns and local effects

The [test record](validation/light_machine_guns.json) covers the standard
network format on r5510 and r5562. Each server checked all 672 active
combinations of 80 additions, 121 unlocks, 1,652 catalog entries and 154
loadouts with 308 reloads. Bots drew every profile at the level cap.
Issue tests checked 1,344 ammunition loads with and without Scavenger Pro.
The separate magazine test measured a partial and an empty reload on 76
profiles with and without Sleight of Hand. The 304 timings matched to the
50 ms update on each server. Single-round feeds have separate tests.

The isolated client confirmed 374 menu steps across 1280 by 720 and 1024
by 768. These included locked and eligible selections through the last
entry, saving and returning. At 3440 by 1440 two sessions on Shipment Long
in GTNW exercised the left side of the team and class buttons, the weapon
category selector, the HAMR, Desert and a class change during play. The
player's Support package remained active on the next spawn. The input
fixture ran in the isolated client only.

Live scenes showed the eleven guns with iron sights and with Red Dot Sight
and Extended Mags, including fire and empty reloads. Two passes covered
dropped and carried guns with and without optics. Bots fired all of them.
The first spectator pass covered eight ordinary and three game-winning
kills. The HK21 rear sight initially covered too much of the screen.
The M60 needed a different rear sight and the PKP handle obstructed the
front post. Further in-game checks covered the three revised guns in
both configurations and six more killcams. The LSAT display remains
static. The HAMR has a fixed rate of fire. Its first seven rounds have
reduced recoil. Full visual equivalence has not been established.

With the first sight set, all 85 maps loaded in the isolated rotation.
Paris used 3,607 of 4,096 material slots. Nightshift used 1,926 of 2,400
weapon slots. These are measurements after loading. Both servers completed
the devmap transition from Yemen to Rust. The final set of sights used
the same material, animation and weapon names. A connected client checked
all 672 variants and 111 stock weapons. The Dragunov and AK-47 Classic
retained ammunition across a drop and pickup. A second join with the
release scripts and 16 bots covered Resistance and Underground.

The optional private package links 114 effects from the supplied files.
A process-only capture of the isolated client on Rust included fire and
manual reloads of the Type 25, HAMR, QBB LSW and LSAT. Comparison of the
shot onsets against the four linked recordings gave peak normalized
correlations of 0.78 to 0.93. The two stereo recordings had no reported
discontinuities. Audible magazine and belt movements used the MW2 hand
actions. In consecutive sampled frames the reserves changed from 60 to 57,
150 to 148, 150 to 147 and 100 to 96. This review covers the owner mix
of those four weapons. It does not establish audibility for all effects,
other players, attenuation, interruptions or every map.

## Class choice on join and during a match

[The isolated client and server results](validation/class_choice.json)
separate a click from the equipment actually issued. The player received
the expected weapon after a first selection, a mid-match change and the
next spawn. This includes automatic team assignment, free-for-all,
a saved selection on an unused MW2 slot and the five stock classes.

Three controlled cases reproduced a closed menu with no spawn or the
wrong class. First, a class response could arrive in the same server frame
as the profile response. The normal listener missed it. An exact class
listener now retries that choice once after one frame, only when still
eligible and unhandled. Second, a slow profile transfer no longer prevents
the listener from receiving a later selection. In the 100 ms overlap test
the second choice won. Third, a spectator with the same class and primary
already recorded could not make the first spawn. The script clears the
transient duplicate marker only if the stock spawning rules already allow
that first life. The original handler still performs every spawn.

A late join on Sub Base in Search and Destroy remained in spectator mode
through both selections. The first spawn of the next round issued the
second choice. The test did not require a change to the spawn timer,
the respawn rules or existing player saves.

The game saved the synthetic Prestige 10 profile and read it again on a
fresh client and server. All 15 custom and five stock buttons produced a
single expected response and the correct equipped weapon. A control
profile with only two active custom choices produced no selections on
the 13 inactive rows. In Global Thermonuclear War, Save and Select kept
the M4 for the current life and issued the HAMR at respawn. The Support
package stayed in effect throughout. These input and server checks do
not establish that every row has a visible label. On the fixture the
last five active slots had blank names.

## Empty custom class names

The synthetic profile confirmed a separate presentation issue. IW4x has
15 class slots while the installed slot labels end at 10. The five
unnamed rows accepted input even when their text was blank. When a name
is empty the menu now composes a numbered label from the localized MW2
strings. Hovering, playing or going back leaves the name untouched.
Opening an empty name for editing in Create a Class saves that title in
the selected slot so that the original editor can also display it.
A named slot never enters this branch.

The [button and spawn results](validation/class_labels.json) cover the
return focus in the class editor and the last row in the lobby. The
isolated client displayed the localized slot number and the chosen name
"Frost" side by side. The lobby was checked at 1024 by 768 and 3440 by
1440. The match editor and the complete 20-choice test used 1280 by 720.
The connected client again received the matching weapon for every choice.

The final lobby check reopened the 15th slot on a fresh game process.
The in-game images showed the new title and "Frost" on slot 12. Both
[IW4x labels](https://github.com/iw4x/iw4x-client/blob/269806c267a97e4cf45728ab478a4d39e63f0f44/src/Components/Modules/ModList.cpp#L115-L150)
carry the regular asterisk. The initial text checks omitted this prefix,
so those comparisons failed. The client confirmed that slots 13 and 14
were still empty. The
One Man Army panel also showed the last row. Cancelling preserved the
current slot. The tests used synthetic profiles and in-engine input.

## Matched x64 inventory builds

The [optional inventory release](Inventory.md) uses protocol 17051 and a
pool of 3,072 entries. [The runtime results](validation/inventory.json)
include both a release client and a release dedicated server. The first
test added 320 temporary definitions on both ends to take the Rust pool
to 2,564 entries, over the earlier 2,400 limit. After firing, reloading,
dropping and retrieving the weapon, the Dragunov held ten rounds with 19
in reserve. The AK-47 Classic with Silencer and Extended Mags held 45 with
42 in reserve. The player received the expected FAMAS after both respawns.
The artificial definitions were removed from both ends.

After removing the test entries, the connected client acknowledged 992
unique configurations across all 80 additions, including 334 single
attachments and 578 Bling pairs. Magazine capacities matched the generated
definitions for every entry. The run covered all nine finish indices.
All 111 sampled stock configurations became ready. These included the
AUG with FMJ and Thermal at the previous failure point. With no test
scripts in the archives, a connected client and 16 bots passed from
Resistance to Underground. The LAN observer recorded 84 and 118 replies
respectively with all 17 slots in use. The harness ended that session
after the observation window.

A separate pickup control on Rust did expose a limitation. An AK-47
Classic dropped inside the container showed no use prompt on the first
run. The two open-ground checks succeeded with both weapons. Moving a
dropped item by script to a fixed point produced inconsistent results.
In the last paired comparison the unchanged r5562 pair with protocol
153 and the new pair with protocol 17051 had the same outcome. The AK
showed a prompt and could be picked up inside. The subsequent Dragunov
did not show a prompt and could not be collected at either player
position or after repositioning it outside. The comparison gives no
evidence of a difference between the two protocols for this case.

In the follow-up, weapons stayed where they landed. The client took the
AK-47 Classic and Dragunov inside the container, then the Dragunov and
AK outside, each on the first attempt with unchanged ammunition. The
first missing prompt remains unexplained. No automatic pickup or extra
input was added to the release.

A second class name readback now includes IW4x's displayed prefix on
nonempty values. The uninstrumented client returned both expected names
and both empty names on the first main menu event. Prestige did not yet
report 10 there. The isolated UI test using the identical saved profile
confirmed all four checks inside the class menu. The result was
`* Frost` on 12, blank on 13 and 14, and `* Custom Class 15` on 15.
Only opening an unnamed slot for editing supplies its localized title.

## Seven additional shotguns on r5562 with protocol 17051

[Shotgun evidence](validation/shotguns.json) covers the new secondary
selections, the existing firearms and the two heavy rewards. Each language
was tested on a private dedicated instance. A separate English client
connected over loopback. The release does not install the probes, synthetic
saves, input driver, recording utilities or the source game archives.

### Allocation, loadouts and reloads

* The German and English trials each checked 128 progression entries,
  2,040 weapon records, all 1,060 configurations on bots and 2,120
  ammunition issues. Both sides included the 167 paired loadout tests.
  They exercised 334 individual reloads. Scripted draws forced every
  configuration. The random choices at max rank covered all 87 profiles
  on the English server and 86 on the German server. The Executioner
  was only issued by the controlled check on the latter.
* Each server measured 320 magazine timings across 80 profiles and 28
  segmented sequences. Standard and fast reloads were checked separately.
  Empty and partial reloads on the AA-12 hand set both seat the magazine
  at frame 50. Tactical and empty lengths differ. The counter updates at
  the seat event. A 20-shell KSG filled from one shell took 11.05 seconds.
* A previous short wait checked the extended KSG in both pair tests before
  the ninth shell was in. The new deadline scales with the shells missing.
  It does not change reload speed. Full pair runs were repeated. The
  extended USAS 12 and S12 also exposed an overestimate in the test oracle.
  It now respects the reserve ceilings of 24 and 40 even if three extended
  magazines would hold more. Oversized values still fail the test.
* The pool survey completed on all 85 maps. Paris used 3,625 of 4,096
  materials. Nightshift used 2,314 of 3,072 weapon definitions. Both
  language variants also completed a devmap start on Yemen followed by
  Rust with the regular map metadata. These checks cover loading and
  allocation. The earlier mode and waypoint results are separate.

### Single projectile and replay

A one-pellet definition on the spread path consumed a shell but failed
to hurt the target. Doubling the pellet count could deal double damage
from the hip. The BO2 KSG now follows the engine's single-bullet path.
It keeps the SPAS-12 parent, pump action, shotgun menu position and
shotgun unlock rule. The MW3 KSG 12 still fires buckshot. The bot uses
the precision tap style for the slug and can aim down sights.

The damage check uses two test clients on Rust with Stopping Power removed.
Bling stays enabled because the stock class builder otherwise strips the
second attachment. Each language passed all 11 distinct configurations
at a horizontal range of 39 units from the hip and 250 units when aimed.
All 44 shots consumed one shell, hit the target directly and reduced
health by exactly 147. Four replay runs confirmed ten normal kills and
four final kills. The last kills used an M1216, S12, BO2 KSG and Olympia.

### Network

A connected client acknowledged all 1,060 selected configurations and
the expected clip sizes. A separate control checked 111 stock selections.
A live sequence covered firing, reloading, ground pickup and respawning.
The uninstrumented server and client joined Paris and moved to Underground
with 16 bots in the game. The older ground-item limitation with a scripted
item relocation inside a container is documented in the inventory results.

### Player input and presentation

Two screen shapes covered 16 phases for each shotgun, including a denied
selection just before the unlock threshold, a class edit, cancel, save,
reopen and restore. The balance stayed at 40. The final caption pass
removed repeated firing descriptions and corrected the Olympia text.
The updated menu was then checked at 3440 by 1440 with access and at
1024 by 768 while locked. Wheel down, wheel up and three single arrow
clicks produced first rows 1, 0, 1, 0, 1 in both runs. Clicking the last
entry opened the M1216 attachment page only for the eligible player.

In Global Thermonuclear War on Shipment Long, the player spawned with an
M4A1. Save & Select recorded a Type 25 and M1216 on class 3. The next
spawn issued the rifle. The secondary came out with 16 rounds and 16 in
reserve. The active Support package stayed Radar, Vests and SAM across
four observations. This test used a temporary account with disk saving
off. The profile migration and restart trials are documented separately.

In 14 first-person configurations the operator aimed, fired and reloaded.
Each shotgun was also inspected in the hands of another player and on
the ground. The camera trials use a stationary target set to 16 health
and scripted bot attacks. The score limit triggers the final replay.
These trials check the presentation, event order and attribution. Match
balance requires separate live games.

One heavily delayed client/server run missed a short scripted trigger
press. The game predicted the reload while the authoritative clip still
held one round. The log shows a hitch of about five seconds. The retry
on the same weapon settings registered all four rounds, the final
single round and the full reload. Two earlier rotation checks also
timed out after the round was over. The repeats used normal priority on
the isolated server and a longer map-load timeout. They kept the firing
and reload assertions. Heavy system load can still delay input.

Four separate client-only audio recordings cover all seven guns. The
signal check matched four M1216 shots and separate indexing, removal
and seating sounds, a suppressed S12 and the BO2 KSG. Visual inspection
included the USAS 12 sight clearance, the M1216 support hand, the
Olympia's two vertically aligned shells and the rear ports of the HS10
and KSGs. The hand sets are adapted from MW2. The M1216 uses a four-shot
burst and does not remember the tube angle across weapon changes.

## Weapon fit, heavy suits and launchers

[Field test records](validation/field_motion.json) separate early coverage,
the carried-weapon adjustment and the final blast test. The releases share
the same x64 module. The local zone includes the supplied Spec Ops suit,
shepherd and hand clips, plus 120 short and looping sound effects.
No mounted game assets or recordings are part of the checkout.

* The same 1,060 weapon definitions loaded on German and English servers.
  The team, challenge and rank checks include all four converted selections.
  The test player exercised MP5, MP9, SCAR-L and SCAR-H 30 in both 16:9
  and 4:3. The 134 menu responses include purchases rejected below the
  threshold, fits, cancellation, save, restore and the final entry.
  A separate ultrawide run selected the SCAR-L. A page change moved the
  other SCAR offscreen and the pointer selected the SMR under it. A repeat
  at the top of the list selected both intended rifles.
* The carried MP9 now places the front hand behind the muzzle. Both
  compact weapons keep the stock SMG motion and separate view and world
  scales. The sight lines, first-person geometry and interface images
  were identical before and after the hand adjustment. Both rifles and
  SMGs fired and reloaded in third person. The two replay sets include
  six ordinary kills and two match winners. Counts and screenshots are
  separate observations. The repeated SMG tests used a maximum reserve.
* The Juggernaut wears the local Spec Ops suit over a multiplayer rig.
  The Recon variant uses the same primary shell with radio equipment
  and a shield. Both use the class's normal first-person hands. A previous
  stowed weapon could mask the body. Ten incoming loadouts, 24 external
  views, 32 damage probes and two fatal melee attacks covered the fix.
  Both ordinary killcams showed the suit. Each respawn restored the class,
  head and equipment without the old rig. Recon contacts still use a
  separate HUD panel in this build. Their compass presentation is open.
* An actual six-round reload showed the new packet moving with the hand,
  and the ammo change at seating. Different hand animations drive the
  first-person and carried launcher. The carried motion is a fit to
  the MW2 pose. The Death Machine has six rotating barrels. The final
  replays used the correct source weapon and scoring platform.
* Without a damage cone, six nearby impacts had no effect and the direct
  hit applied 284 damage. A full cone restored splash damage. At 19,
  32 and 86 game units the recorded values were 162, 149-150 and 103.
  The 206-unit impact remained outside the 170-unit radius. The control
  reset the target to 600 health before each shot. A normal 100-health
  victim then died to a nearby burst. The last three sampled frames of
  the replay used the projectile camera. The scoreboard returned after it.

The 85-map survey preceded the carried scale and cone changes. It checked
35,388 waypoint records and the existing hit rig on each map. It was not
a fresh game-mode matrix. A clean client and server pair then loaded Paris
and Underground using the final build. One earlier menu run ended before
the last reopen, and another missed a response under load. The isolated
test driver now waits for each receipt. All 269 unit tests and the separate
native motion test passed.

## Uzi, M4 Carbine, M16 and seven upgraded models

This playable revision adds three class choices and retains the seven
saved keys for the Vector K10, FAMAS Auto, AUG, MTAR, Commando, FAL OSW and
ACR 6.8. The two public builds produced matching hashes, as did two private
relinks with the supplied effects. The installer verified eight replacements
and their separate recovery copies. Both installed archives and the prior
profile files passed comparison. The protocol is the existing paired 17051.

* The isolated client equipped 35 configurations including mounted controls,
  compared raised and lowered sights, and exercised the AUG grip, heartbeat
  display, red dot, holographic, magnified and thermal sights.
* A second set of 12 reloads covered a partially spent and an empty magazine
  for the mounted FAL, FAL OSW, G3, MP44, HK21 and HK21 with Extended Mags.
  The four custom guns use both FAL magazine joints during an exchange.
  The outer view contains only the seated magazine.
* The first comparison of external models identified a high right-hand
  grip on the Vector K10. The three related AR receivers also need clearer
  differences around the rear sights. This revision remains under review
  for those details, the class cards, replay and full map matrix.
