# Port graphics checks

## Carrier horizon

The ocean is one surface on the tested Carrier port. In the first client
check, 125 rays through different patches of water, including the dark
reflection, all reached the same water material. A separate set of 49
sky rays landed on the sky material. Replacing a missing water texture
would not address the dark strip at the far edge.

The map startup script now blends the edge into the existing grey sky with
a distant fog layer. The clear region covers the deck. Other maps retain
their own settings. The map archive and player video settings are unchanged.

Two repeatable views use pitch 6 degrees. On a private test server, place
the camera 60 units above these player positions and face the specified
yaw. Check the near waves, ship silhouettes and horizon separately.

| Position | Yaw | Original 1280 x 720 | Fog trial 1280 x 720 | Startup script 3440 x 1440 |
| --- | ---: | ---: | ---: | ---: |
| (-4835.54, 1399.2, 48.12) | 90 | 13.0 | 158.3 | 158.0 |
| (-6311.15, -835.34, 48.12) | -150 | 17.2 | 154.3 | 155.0 |

Values are the minimum row median of the pixel RGB mean on a 0 to 255
scale. The sample covers 24 to 84 percent of image width and 38 to 47
percent of height. The original view used FOV 78. The new views used
FOV 90. Treat these numbers as indicators of a wide dark band. The camera projections
differ between runs. Visual inspection confirmed that the black strip disappeared
and the ships remained visible. A darker, violet reflection in the second
view still needs separate investigation.

Private captures, game content and diagnostic code are excluded.

## Client-side lighting pass

The map startup fog change above removed the broad strip but left a
very dark violet patch at the near edge of the sea. Tracing the drawn
water showed an indoor reflection probe on surface 1456. The client
now selects the deck probe for that surface. The ocean shader stays
intact. On a separate metal ledge below the rack, direct sunlight
clipped the texture to white. The draw surface now keeps the baked
light without this extra direct pass. Changing the two bindings
independently isolated the causes. The material and geometry checks
restrict both changes to the matching Carrier world.

On Creek, points on the dark grid aligned with zero samples in the
single-channel lightmaps. A reversible in-game test changed only the
zeros to one on a 0 to 255 scale. The rectangles disappeared. Restoring
the previous samples brought the rectangles back. This affected
1,180,252 samples at 1024 by 2048 and 996,745 at 1024 by 1024.
Nonzero samples and the separate color maps stayed untouched.

Compare 20 fixed views at 1280 by 720 with the same FOV of 90. Measure
absolute differences in RGB mean over the first 85 percent of the
width and 25 to 81 percent of height. The median was zero in each
view. At the affected cliff, 22 percent of this region increased by
more than 24 brightness levels. At the second wall this was 4 percent.
The first-person review confirmed restored cliff detail. A small
median alone cannot rule out a local artifact.

The changes apply in memory in the active bot mod. The client checks
the map, geometry, material and texture formats before touching the
draw data. A device recovery requests another check. Map archives,
server collision data and global shader settings are unchanged.

A 3440 by 1440 rerun with the combined client covered 20 views per
map. No cliff grid appeared in these views. The water showed the sky
and distant ships. The horizon metric above was 158.0 and 155.0.
Direct highlights on the parked aircraft were still too bright from
a nearby elevated position. The water and ledge changes do not cover
aircraft materials. No device loss was forced during these passes.

## Aircraft on the flight deck

A separate 1280 by 720 comparison used a player position of
(-5527.4, -743.2, 167.13), yaw 42 and pitch 9 to 9.6 degrees. The
private test used the small pitch changes to select one setting at a
time. These are counts of pixels with **every** RGB channel at least 250.
The two samples cover x 939 through 1140 and y 425 through 514 on one
aircraft and x 472 through 577 and y 586 through 639 on the other.

| In-game condition | Wing | Near panel |
| --- | ---: | ---: |
| Original | 6,283 | 4,934 |
| Direct light off on parked jets | 0 | 0 |
| Different reflection probe only | 6,440 | 4,955 |
| Reduced ground light only | 6,506 | 5,005 |
| Direct light off and reduced ground light | 0 | 0 |
| Material tint reduced to 28 percent only | 6,537 | 5,030 |
| Direct light off and reduced tint | 0 | 0 |
| Original restored | 6,283 | 4,979 |

The wing panels and markings became visible with only the direct light
pass removed. The mean RGB value in the deck control region varied from
112.4 to 113.0 across the eight views. The client checks the positions,
model, scale, material, technique and reflection probes of all five parked
aircraft before changing the light index on those instances. It preserves
the material, probes, ground light and separate wreckage models.

The standalone C++20 test in `tools/validation/test_port_lighting.cpp`
also checks mismatched map data, another mod, a missing final model,
two extra instances sharing the model, repeated recovery notifications,
and Creek texture row padding. A simulated notification only exercises
the callback. A physical graphics device reset remains untested.
