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

The isolated equipment exercise uses probe 5 with Hellstorm selected.
The analyzer requires one split, six actual traced impacts and at least
850 ms after the final hit before release. It reports incomplete coverage
separately from early camera release. Do not apply this fixed-exercise
criterion to a player choosing direct impact or a pilot who dies.
