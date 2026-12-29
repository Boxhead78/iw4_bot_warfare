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
