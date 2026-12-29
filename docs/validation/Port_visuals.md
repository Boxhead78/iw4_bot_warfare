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
