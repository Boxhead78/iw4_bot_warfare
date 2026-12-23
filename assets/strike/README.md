# Strike package artwork

Thirty original gold ribbons and two Specialist plates are included.
[Source and art direction](Prompts.md) document the generations. The
existing game's own rewards and perks keep their mounted materials.

The deployment tool uses the pair in `runtime/`. IW4 requires both
the 2D material definitions in `mod.ff` and the matching image files
in `bw_assets.iwd`. None of the game's image data or shader binaries
is in this pair. The materials reference the installed 2D technique.
The manifest binds the outputs to the source sheets and sprite order.

## Rebuilding from the sheets

Use Python 3, FFmpeg (tested with 7.1.1) on PATH and the
[OpenAssetTools 0.34.1 linker](https://github.com/Laupetin/OpenAssetTools/releases/tag/v0.34.1).
Run from the checkout with a new empty staging path outside it.

```powershell
py -3 -B tools/strike_assets.py $staging $linker
```

The generated `runtime` folder contains the deployable files and
their manifest. Rebuild the entire pair when replacing art. Check
the new output in a test instance before updating this directory.
Import reads each sprite's calibrated bounds from the original RGBA
sheet. Non-streamed 128x128 BGRA8 textures retain alpha at the edge.
Only the generated zone header's creation time is normalized.
