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
