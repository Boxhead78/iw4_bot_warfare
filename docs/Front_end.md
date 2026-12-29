# Local multiplayer front end

## Starting and changing mods

Open the existing `iw4x.exe`. The client selects **mp_bots** on its first
filesystem initialization when the local startup file and all four mod
archives are present. Create a Class and Callsign & Killstreaks now use the
same mod profile as the bot server before connecting. The base profile and
the mod profile keep their existing saves. There is no copy or merge step.

* **Mods** still lists the installed mods. Choose one and use **Launch**
  or Enter on the selected row. The additional Enter handler only applies
  to the recognized IW4x Mods menu. Other mods keep their own front ends.
* **Unload** stays in the ordinary profile until another mod is selected
  or the client is started again. A renderer or filesystem restart alone
  does not reapply the automatic selection.
* `iw4x.exe +set fs_game ""` starts in the ordinary profile.
  `iw4x.exe +set fs_game mods/<name>` gives an explicit mod priority.
  Startup with an explicit base path, home path, the legacy demo flag or a
  dedicated server also bypasses this default.
* The expanded inventory uses [protocol 17053](Inventory.md) regardless of
  which profile is selected. Unloading the mod does not change the protocol.
  An updater may replace the paired module. Check the installed hashes
  before using an updated client with this private server.

## Artwork, navigation and playback

The opening page places the existing MW2 logo over a text-free reconstruction
of the supplied soldier picture. A frame from the user's video and the
512 by 288 reference guided the restoration. The result is a 1935 by 812
image sampled at the game's display resolution. The shader changes the framing
for narrower screens. The [exact image prompt](#image-restoration-prompt)
is included below. The private image is kept outside the project.

The globe uses a spherical projection in the pixel shader. One revolution
takes 120 seconds. The fragment program samples coastlines, city lights and
local time on the same rotated sphere. The position shifts smoothly in
lobbies, class menus and package views to keep player names, descriptions
and map previews visible. The menu controls retain their original anchors.
A graphics restart recreates the two textures and shader programs. The
ordinary gameplay HUD, loading images and replay backgrounds are separate.

The MP4 reference repeats a 110.4 second track. Five passages match the
user-supplied BO2 sound bank. The local build decodes that bank's stereo
FLAC at 48 kHz. It removes one trailing sample frame and fades the two
edges over 72 samples each. The 5,299,200-frame PCM file uses the original
multiplayer menu alias and game volume controls. The client redirects
the recognized stream and doubles its original gain from 0.324 to 0.648.
It remembers the previous volume range and restores it with the original
filename when returning to the stock alias. Repeated checks cannot
compound the gain. Other mods keep their own aliases. This leaves the
archive, separate single-player menu and player's settings unchanged.

At a fixed in-game volume of 0.13 a Bog vote with music measured
-41.4 LUFS over 11.5 seconds, compared with -46.0 before the changes.
Both tests included the countdown. The newer vote also included two
roster effects. The earlier one had stray world effects. A short Rangers
spawn on Toujane measured -38.7 LUFS including speech. These are levels
of different in-game mixes. The 6 dB alias increase applies only to
the backing track. All 24 measured windows in the new lobby matched
the intended local recording.

## What the lights mean

An amber point indicates a concentration of people likely to be awake.
The input is town and city population, weighted by an estimate of wakefulness
at the local clock time. Activity increases between 04:30 and 09:36 and
declines between 20:30 and 02:42. A dim floor keeps major cities visible
overnight. The daily curve is a design approximation. Settlement reporting
varies by region, rural populations are underrepresented and the lights
cannot give an exact count. No player telemetry, geolocation or Internet
connection is used.

The 4096 by 2048 grid combines 139,106 settlements in 380 time zones.
There are 76 distinct schedules with 1,879 entries, including the initial
offsets. The client uses its own UTC clock and updates the texture when
a civil time offset changes. The schedule covers 2020 through 2050.
Changes to national time rules require regeneration. Beyond the recorded
schedule the last offset stays in use.

* [GeoNames cities1000](https://download.geonames.org/export/dump/),
  retrieved on 2026-12-27 under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  The grid filters populated places, assigns time zones and combines
  settlement sizes into illuminated footprints with soft halos.
* [Natural Earth](https://www.naturalearthdata.com/about/terms-of-use/),
  public domain. The 1:50m land and lake outlines are converted to a
  signed distance from the nearest coast.
* [IANA time zone database](https://www.iana.org/time-zones), version
  2026f, from the [tzdata 2026.6 data wheel](https://pypi.org/project/tzdata/2026.6/).
  The grid stores a compact table of UTC offsets.

## Local build and verification

Follow [Inventory](Inventory.md) to prepare the matched client and server.
No game music, game archive, executable, user picture or generated local
texture is distributed here. Keep the four local data archives, private
image, sound bank and all outputs separate from the repository. The scripts
read local files only. The tested atlas used NumPy 2.1.1 and SciPy 1.15.3.
The media converter also requires FFmpeg on the command path.

1. Supply `cities1000.zip`, `ne_50m_land.zip`, `ne_50m_lakes.zip` and
   `tzdata-2026.6-py2.py3-none-any.whl` in a private data directory.
   Run `python tools/frontend_atlas.py <data-directory> <new-earth.dat>`.
2. Run `python tools/frontend_local.py <operators.png> <earth.dat> <mpl_common.all.sabs> <new-stage>`.
   This accepts the approved local inputs and verifies all five outputs.
   A newly generated picture will have a different hash and requires a
   separate review. The private installation includes a copy of the
   geographic credits.
3. Add `--local-menu <new-stage>` and the matched `--inventory-module`
   to the private deployment preparation. The installer refuses a partial
   set, an unfamiliar existing file, a changed source or an unmatched
   module. Only the client receives media and the startup file. Restore
   transactions in reverse order with both processes stopped.

[Validation records](validation/frontend.json) separate navigation with
test-only internal events, offline checks, isolated-client sound measurements
and the uninstrumented release run.

## Image restoration prompt

The OpenAI image generator used the two supplied references. The following
is the exact request, including the requested output size.

```text
Edit the two supplied versions of the SAME artwork into one extremely high fidelity clean digital restoration of the image, in cinematic ultrawide landscape aspect ratio 2.39:1 (3440 x 1440 requested, as many pixels as possible). Image 1 shows the intended rich dark tonal range and the detail in the fog and mist. Image 2 is a higher resolution still of the exact same scene with text over it and washed-out contrast, useful to recover the shape of the soldiers. Keep this exact scene, poses, optics, darkness and proportions, one-to-one. Enlarge and refine fine details lost to compression, use the whole original image height, then extend the image on the LEFT in subtle smoky darkness (the main helmeted soldier's face at around 67% width and 23% height when finished). Smoothly extend a little matching darkness on the right so the last figure is still fully visible. Preserve the three anonymous, mostly silhouetted adult soldiers in the exact poses and arrangement. Dominant tall helmeted operator in front, with ballistic goggles, headset, face covering, armored vest and realistic black gloves, raising his carbine diagonally across his face up to the left, its barrel near the top edge with rim highlights on details. Smaller hooded masked scout to his lower left partly hidden by fog, smaller helmeted rifleman with goggles and shadows to the rear right. Very dark neutral cool monochrome photo-realism as in image 1, silver shafts of diagonal light from upper right backlighting the gun barrel and helmets through rolling black smoke, wisps below, minimal streaks of rain. Intricate gear surfaces, seams and backlit micro-edges, accurate arms, fingers and weapons, true deep blacks, soft lit fog, retain moody underexposure of the original, no colors. Preserve close visual likeness to the reference rather than a new interpretation. Clear ALL letters, numbers, HUD, logos, icons, lines and menu text from both versions, restoring uninterrupted black smoke behind those areas. The left 38% should be extremely dark subtle smoke and negative space for native game UI added later. Full bleed clean plate only, with absolutely no letters, words, typography, UI, logos, watermarks or border.
```

## Cold connection and spectator playback

Two instrumented starts received a connection request before the mod and
its profile were loaded. The first menu became available over eleven seconds
later. The native ten-second stats deadline had already expired. The client
now queues that early request while the selected bot mod loads. The normal
connection and stats checks start when the menu is available. The pending
request expires after a minute. A later selection supersedes it.

A client waiting at team selection can have two score displays. The native
scoreboard menu contains the heading and the game draws the rows separately.
The final replay marks each participating viewer and closes the score menu.
The paired module suppresses the score rows only during that viewer's
archived playback. The script resets the flag on exit and on a fresh join.
Ordinary death cameras keep the original score handling.

A release client joined a private game from the command line with no
explicit mod. It stayed in team selection through Paris and Underground,
each with 16 bots. The last shots were a FAMAS hit and a posthumous M79
explosion. The score columns disappeared throughout 53 sampled frames with
the winning kill title. The table returned after each replay. A separate
Rust fixture checked the regular cameras after joining a team and the
last kill at the score limit.
