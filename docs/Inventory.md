# Matching x64 inventory builds

The normal mod uses the IW4x protocol and a shorter list of Bling pairs.
The optional inventory build uses a different game protocol on **both**
ends. It cannot join stock IW4x servers. Stock clients cannot play on it.
Do not place a diagnostic build or a multiplayer executable in this repository.

## Scope of the source change

Start from [IW4x r5562](https://github.com/iw4x/iw4x-client/tree/269806c267a97e4cf45728ab478a4d39e63f0f44).
Use a separate clean checkout with its original submodules. With Python 3
run `python tools/iw4x_inventory.py <iw4x-client-checkout> --fxc <path-to-fxc.exe>`
from this repository. Use the Windows SDK shader compiler. The script checks
all seven original source files, compiles two Shader Model 3 programs and
verifies the resulting `Briefing.inc` before writing. Review `git diff` and
the new include. Compile the upstream Release x64 configuration. The changes
belong to the GPL-3.0 IW4x component. This repository distributes source
changes only. The local build includes neither the menu input fixture
nor the test renderer.

The module increases the weapon pool to 3,072. The game used 11 bits
for commands and several snapshot indexes even with 2,400 definitions
available. Twelve bits cover the entire pool. Both sides use protocol
17051. The game executable stays unchanged. The data layout, network field
names, widths and addresses in [inventory.inc](../tools/inventory.inc)
apply only to the pinned x64 release. Requalify another revision independently.
Save older demos and the corresponding unmodified modules separately.

The [local front end](Front_end.md) shares this build. It requires separate
client media. Without those files, the start page, music and mod selection
remain as supplied by IW4x. Dedicated hosts do not load the optional media.
A pair of the previous expanded inventory modules can continue using the
expanded list. To add the local menu, upgrade the pair in the same transaction.

## External equipment motion

The source builder adds [equipment.inc](../tools/equipment.inc) to
`Debug.cpp` beside the existing frame callback. The callback applies
only to the two matching held models in `mods/mp_bots`. Each player has
separate joint transforms. Meshes, materials and shared asset poses stay
unchanged. The Death Machine turns one sixth of a revolution in 52 ms
during sustained fire and stops at an indexed position. The War Machine
opens and closes over the 2.4 second reload. A sequence of measured hand
positions moves the six-round carrier to the breech.

The client reads weapon events and the game's own time, including replay
time. A weapon change, a lost entity or a backwards time step clears the
action. The server still determines ammunition and damage. An older
module can load the weapons, but cannot show these external movements.

## Local installation and rollback

Use the existing installation procedure in a new private transaction
directory. During the first upgrade add `--inventory-module <path-to-iw4x.dll>`
to `tools/deploy.py prepare`. This is an explicit opt-in. The two
executables, both current module hashes and the local Release module must
match [the verified versions](../tools/iw4x_inventory.py). Compiler
changes and different build paths can change the module hash. The installer
will refuse a different binary. A baseline, when supplied, includes both
module hashes. Subsequent installations on the verified pair retain the
expanded menu without that argument. A mixture of one managed module and
one ordinary module is rejected.

Keep the private transaction directories. With both copies stopped, use
`python tools/deploy.py restore <transaction>` in reverse installation
order. Restoring the first inventory transaction returns both previous
modules together with their previous menus and packages. Use
`python tools/deploy.py check <transaction>` against the currently applied
transaction. It verifies the hashes of the applied release.
Do not run an updater between preparation and application. A subsequent
stock update can replace the module. Use the existing IW4x executable and
the usual server script to start a matching pair.
