# Guided reward checks

## Hellstorm

Check both views. The pilot has to see the result before the feed closes.
A second player on the deck needs to see and hear the strike from the world
position of the hit. A reward notification alone proves neither of these.

The old Rust control split the rocket after 1.70 to 1.75 seconds in five
runs. All 30 secondary impacts came after camera release. In a separate
horizon test an outward trajectory lost most of the charges over the map
edge. This explains how the operator could miss a damaging strike and how
an actual miss could occur. It does not establish damage for every shot
in a recorded game.

The revised approach selects a clear lane over playable terrain without
consulting enemy positions. An early press cannot trigger an instant split.
Boost remains optional. A direct hit flashes over the impact plume, while
the small charges each produce their own plume and flash. The sound source
outlives the missile. Damage is applied once per traced explosion.

| Exercise | Measured result |
| --- | --- |
| Carrier, direct dive | 5.45 s to impact in the fixed-aim flight, followed by roughly a second of video |
| Carrier, boost | 3.75 s to impact in the fixed-aim flight |
| Carrier, early split | Six hits between 2.05 and 2.20 s after the split |
| Carrier, manual split in the revised effects pass | 3.25 s to split, impacts at 4.50 through 4.90 s, release at 5.90 s |
| Carrier, pilot and target | Both direct and split passes killed the target, preserved 100 health on the nearby teammate and returned the operator to the FAMAS |
| Carrier, normal bot control after a test grant | The bot split the salvo, produced six impacts and received an opposing kill before release |

The manual pass used the isolated client's normal command listeners with
scripted input. The world-position comparison used a separate observer
and the same point on the deck. A process-only recording confirmed the
impact, the explosion tail and the return to play. The replay and recordings
stay private. These checks cover one scene, not all maps or every launch
condition. Menu navigation, earning the reward and map icons have separate
tests.

The second Carrier pass used the extended model snapshot format.
The operator saw the engine's hostile target boxes after the initial
camera switch. A direct approach stayed 448 game units back from the
impact, subject to a clear trace. The operator view ended 1.10 seconds
after a direct hit, 1.00 second after the last cluster impact, and
1.10 seconds after a boosted hit. Each pass returned the original
FAMAS and cleared remote control.

A separate run from ground level showed the flash, fragments and
smoke. The observer saw direct impact and splits at 1.85 and 4.25
seconds. Both splits produced six traced impacts. Each of the six
controlled attacks across the two runs killed the intended opponent
once and left the nearby ally at 100 health with friendly fire off.
The test exercised scripted input timing. Free steering, premature
death, obstruction and countermeasures require their own checks.

The isolated equipment exercise uses probe 5 with Hellstorm selected.
The analyzer requires one split, six actual traced impacts and at least
850 ms after the final hit before release. It reports incomplete coverage
separately from early camera release. Do not apply this fixed-exercise
criterion to a player choosing direct impact or a pilot who dies.

## Winning kill from a linked camera

A second Carrier run with a human client and six test bots used the
same view socket for all three launches. One direct launch, one manual
split and one boosted approach each killed the intended target and
left the teammate at 100 health. The five-second winning replay used
the boosted launch. Before adjusting the replay window, the engine
unlinked at 91,825 ms and the replay still showed a rifle at 91,938 ms.

The server now records the camera release on the particular session that
filmed the kill. If at least 550 ms of that view survives the impact,
the replay ends at least three server frames before the unlink. The added
footage comes from the approach when the archive allows it. A short
archive can shorten the replay. An immediate RC-XD cut keeps the real
transition to the driver's view of the explosion.

On a repeat run, the overlay was active through 94,250 ms. The last
captured frame still showed the explosion over the deck. The engine
reported the unlinked state at 94,324 ms, after the replay. The LAN
analyzer checks the recorded end against the final impact schedule
and flags an early cut separately from an aborted replay.

## Two ground launches

The local equipment set supplies the launcher itself. Check for the matched
flight and detonation aliases before precaching it. The standalone script
path without that set still uses two automated flights. The equipped path
grants the launcher directly. Package delivery, the projectile model and
the explosion plume are differences from the reference. The latter two
use IW4's Javelin assets. No donor files are included in this repository.

The first test on Rust showed why timed rockets were unreliable. A second
automatic launch could end at an obstruction before the operator aimed it.
The new path waits for the equipped weapon to fire. A blocked muzzle leaves
the native projectile under engine control. On an open shot it hands off
once, reserves the spare round until release, and requires a fresh attack
command for manual detonation. The launch trigger can stay held. Flight
speed is 350 game units per second or 700 with boost after the arming
interval. The feed brakes up to 274 units before an obstacle and holds
through the explosion. Damage uses a 300-unit radius, 400 at the center
and 100 at the edge, with the shared cover, team and spawn checks.

On a private LAN client the temporary seven-point grant left one round
loaded and one in reserve. It generated two distinct weapon fire events.
A manual airburst and a separate boosted hit each killed the intended
opponent. The teammate stayed at 100 health. The original M4 came back
with its original 30/60 rounds and the queue was empty. On an open lane
two unboosted flights took 2.10 seconds each. The client showed the fireball
and smoke before returning to the operator. The scope was reviewed at
1280 x 720 and 3440 x 1440. Earlier builds stretched the reticle or drew
white margins. The private overlay now keeps the central artwork square.

The private build uses the supplied launcher models in both views, 13
distinct movement clips, the matching shot and handling cues, three flight
layers and six components of the detonation. The observer reload uses the
same source action placed at the weapon. In the first audio test the owner
could not hear the motor on a model hidden from that owner. The loop now
follows the projectile on its own spatial source. A recording of the test client contains
the launch, flight, explosion and reload. In a 7.02-second comparison the
shot starts at 0.34 s, the main blast at 1.32 s and the reload sound at
4.66 s. The spawn channel was still active during the first two seconds.
A separate recording is needed to evaluate the observer mix.

In a four-bot Rust exercise the pilot used its own firing logic. The
targets were held in place with their weapons disabled. The original bot
search turn could send a perfectly aimed rocket 48 degrees off course per
second when the feed had no target. The pilot now holds the last heading
until it has a new sighting. The corrected exercise confirmed one tracked
kill and two direct hits without acquiring a Cold-Blooded target. Both
a teammate 59 units from the target and a 161-unit close encounter prompted
the pilot to switch to a small arm, retaining one loaded round and one
spare. These checks do not measure performance against a moving team.

A separate client held the launch trigger, lifted it and used melee to
exit after 1.25 seconds of flight. There was no detonation. The server
confirmed release 100 ms after the request and a reload to 1/0. A second
held shot flew for 2.10 seconds before impact. After each release, the
motor, projectile, remote flag, active session, flight lock and loaned
remote weapon were all absent at the 750 ms sample. The test ended with
the original M4 at 30/60.
