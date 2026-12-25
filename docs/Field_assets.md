# Field assets for IW4x

The release supplies `assets/strike/runtime/mod.ff` and `bw_assets.iwd`.
Use the paired deployment tool so the server and client see the same version.
The regular install path needs neither Blender nor a compiler. The archive
includes [credits](../assets/strike/Attribution.md) for the adapted dog and
bark. See the [icon sources](../assets/strike/Prompts.md) for the menu artwork.

## Rebuilding the field assets

The tested Windows recipe uses Blender 3.4, Python 3, FFmpeg and the Win32
Release linker from [OpenAssetTools v0.34.1](https://github.com/Laupetin/OpenAssetTools/tree/v0.34.1).
Use a private working tree under one build directory. Use the exact
[Shepherd GLB](https://vinish-models.pages.dev/dogs/german-shepherd.glb)
identified by the credit. The importer validates its hash and license.

1. Prepare a clean checkout of OpenAssetTools at
   `4aa783b31f251d1201ede2a261d0bc188e4793c7` with its pinned dependencies.
2. Run `py -3 -B tools/strike_linker.py <private-checkout>` from this repository.
   It verifies the commit and refuses unrelated source edits. It adds support
   for the local collision descriptions and short PCM cues. It keeps IW4 model
   surfaces inline and clears a runtime pointer that would otherwise vary
   across builds. The [IW4 format declarations](https://github.com/Laupetin/OpenAssetTools/blob/v0.34.1/src/ZoneCode/Game/IW4/XAssets/XModel.txt)
   describe that distinction. See also [the upstream issue](https://github.com/Laupetin/OpenAssetTools/issues/812).
3. Generate the VS2022 solution with the upstream toolchain, then build
   `Tools\LinkerCli` for Win32 Release. The editor and the installed game
   keep their existing converters.
4. Run `py -3 -B tools/strike_assets.py <new-directory> <Linker.exe> --blender <blender.exe> --shepherd <german-shepherd.glb>`.
   Choose a new directory each time. The `runtime` subdirectory contains the
   deployable pair and its manifest. Compare two independent builds before
   replacing the tracked package. Build logs and intermediate models stay
   outside Git.

The two packaged files from the repeat builds matched byte for byte. The
compiler's wall-clock field is cleared. The rigged mesh uses a single worker
for normal reduction so its packed normals remain stable. These checks cover
the tested tool versions and input files.

## Geometry and sound

* The three dog detail levels share a UV layout. Four local pose clips run
  independently of movement along game waypoints.
* The ground vehicle uses four animated hubs with idle, forward and reverse
  tracks. The quadcopter uses four independently pivoted counter-rotating
  propellers. The directional emitter and folding-wing drone are rigid meshes.
* The generator describes collision in inches using closed hulls. Each
  triangle includes a unit plane and two dual vectors for the engine's
  point-in-triangle test. A LAN probe on Rust compared 27 rows by 24 columns
  from four directions on five models with the authored hulls. All 12,960
  results matched, including shots through gaps. This tests static collision
  against the specified volumes. It does not imply per-limb animation tracking.
* Six short mono cues at 22,050 Hz use the same type of positional channel
  as other field equipment. Five loops are synthesized in sample space and
  the one-shot bark uses the attributed source. The build checks sample
  lengths, level, loop seams, media contents and unique texture data. The
  camera test uses a muted private game client. An issued sound command
  alone does not establish audible mix quality.

The meshes and authored sounds are new project assets or attributed
adaptations. Any references to stock content are resolved by the local game.
No game archive, player profile or captured game frame is in this package.
