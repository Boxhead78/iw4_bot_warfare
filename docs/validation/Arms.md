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
