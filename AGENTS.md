# MW2 integration and quality

All player-facing additions must look, sound and behave like native Modern
Warfare 2 features. The quality target is at least that of the corresponding
stock feature. This applies to menus, class previews, weapons, attachments,
rewards, notifications, HUD, spectator views and replays.

* Put each action where players already look for it. Use the existing IW4x
  menu paths, controls, navigation, focus, back behavior, layout, fonts,
  materials, sound cues, terminology and localization. Keep project branding,
  debug controls and separate mod dashboards out of the playing experience.
* Check the actual installation first. Keep native weapons in their existing
  categories and avoid duplicate entries. Identify a handling variant as a
  variant. A borrowed platform alone does not establish a new weapon model.
* Preserve the player's MW2 classes, settings and unlocks. Show the difference
  between a permanent unlock and the points required to earn a reward during
  play. Verify eligibility on the server as well as in the menu.
* Verify every selection, including the last entry, with locked and unlocked
  states, saving, rejoining and switching classes. Check fit, focus and
  readability at supported screen sizes. Verify animations, audio and effects
  in their gameplay context. Keep diagnostics confined to test builds.
* Report technical tests and visual or audio reviews separately. Flag
  substitutions, missing assets and unverified presentation explicitly.
  Keep visual parity open when direct review is unavailable.

## Recognizable equipment in every view

* Apply this rule to existing releases and new work. If the references
  look different, players must be able to see the difference in game.
  A new name, handling, fire mode, tint or camouflage alone cannot establish
  a distinct model. Share parts only where the reference designs agree.
  Compare silhouette, receiver, stock, barrel, magazine and sights. Include
  the related and profile entries in the weapon inventory. Check the M14
  against the M14 EBR, Uzi against Mini-Uzi, SCAR-L against SCAR-H and
  AUG against AUG HBAR in particular.
* Match reward equipment, vehicle shape and characteristic motion to the
  actual reward. Check both Juggernaut suits and their loadouts, including
  whether the installed MW2 Spec Ops model can be used in IW4x multiplayer.
  Verify the Osprey Gunner's airframe, Death Machine barrel rotation and
  the War Machine reload sequence. Use permitted mounted content or original
  work and keep protected game files out of the repository.
* Review comparative in-game captures from the isolated client for the
  class preview, first person, third person and killcam wherever applicable.
  Correct visible discrepancies. A functional test cannot close visual review.
  For any remaining substitute or discrepancy, show the user comparison
  images before sign-off, explain the specific gap and its cause, and agree
  with the user on how to proceed.
* Give each new reward displayed on the minimap a recognizable, original
  overhead symbol. Keep the MW2 scale, team colors, heading, visibility
  and jamming rules. Verify friendly and hostile views, hidden states and
  removal when the reward ends. Do not mark stealth targets for opponents.

## Sound selection

* Prefer the matching original effect from the mounted game or user-supplied
  files. Identify the event, perspective and timing before using a recording.
  Use an original production only when a suitable source is unavailable.
  Keep supplied game data and derived audio out of the public distribution.
* Review reward, activation, warning, use and release separately. Verify
  the owner's mix, distance, looping, interruptions and cleanup in play.
  Share listening previews with the user and distinguish prepared samples
  from recordings of the isolated game client.

## Weapon sounds and motion

* Apply the same review to every existing and future addition, including
  all MW1, MW3, BO1 and BO2 weapons already installed. Check the actual runtime
  configuration for inherited, silent and mismatched actions.
* Prefer the corresponding game's original recording and animation from
  supplied material for each action. Preserve high-quality original work
  where it already fits. Check draw, stow, switching, movement, aiming,
  hip and aimed fire, last round, dry fire, cycling, tactical and empty
  reloads, each insert, interruption, melee and all other available actions.
  Include attachment variants and the view and sound of a nearby player.
* Match the mechanical action, visible magazine and ammunition transfer
  to the sound and HUD. Test in the isolated game and record the coverage
  and remaining differences per weapon. Keep supplied recordings, animation
  data and private packages out of the public distribution.

## Local lobby drafts

* Preserve the selected rewards when the client restarts. A purchase
  awaiting a server response requires fresh confirmation after a restart.
  Never persist a pending purchase command. The server validates ownership,
  remaining points, rank and prestige before granting the selected rewards.
