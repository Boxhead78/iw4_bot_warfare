# Arsenal and strike packages

This expansion runs inside the existing Bot Warfare mod. Your Create-a-Class slots,
unlocks, camo, controls and saved MW2 killstreak selection stay in the game. A class
starts with its **original MW2 weapons and streaks**. Opting in is separate for each
custom class, and weapon and streak changes can be undone independently.

## Using the class editor

* In **Create a Class**, choose **Arsenal & Strike Packages**, then a custom
  class. The same button in the primary weapon category opens the current class.
  The available custom slots follow MW2 level and prestige rules. IW4x has
  separate statistics for the base game and each mod. Load **mp_bots** from
  **Mods** to use that profile in the lobby, or edit the class in the match.
* The regular weapon lists also offer **More assault rifles**, **More
  submachine guns** and **Marksman rifles** under assault rifles, SMGs and
  sniper rifles. **Machine pistols** on the handgun list includes the MP9 32.
  All four shortcuts take the current class straight to the corresponding
  selection. Pick a weapon, set its attachments and confirm in the editor.
* Choose a weapon group, a weapon and any compatible attachments. Use **Keep
  first attachment** to finish with one attachment on a Bling class. The second
  slot requires the normal secondary Bling unlock. One Man Army reserves the
  secondary weapon slot. Removing Bling hides the extra attachment and
  keeps the first one if it is still unlocked. The editor checks the perk
  again when saving. Cancel leaves the previous selection intact.
* Highlight an attachment for its icon, effect and availability. **Locked**
  shows the required weapon challenge and current progress when the mounted
  tables define a matching challenge. **Conflict** means the attachment is
  unlocked but cannot be paired with the current selection. The progress
  bar uses the underlying weapon's normal challenge data.
* Pick **Assault**, **Support** or **Specialist**. Select three rewards in
  the list. Selecting a checked reward removes it. A different reward at
  the same cost replaces it. Use **F1** to clear the three selections or
  **Suggested Rewards** for a complete set. Confirm with **Apply Package**,
  then **Save Class**. Cancelling an edit leaves confirmed purchases intact.
* In a match, **Change Class** has **Class arsenal & packages** below the perk
  preview. Highlighting a custom class shows its effective primary weapon, secondary
  weapon and package at the bottom left. The normal right panel shows the
  mounted weapon platform and attachments. One Man Army uses the same
  preview. A class saved only through the arsenal also appears when its
  original MW2 row is hidden. The editor shows the selected reward badges.
  The original player card continues to describe the base MW2 class.
* **Save class** keeps your current selection. In a match, **Save & select** also
  asks the normal class menu to switch to the chosen slot. This works even if
  you have never opened that slot in stock Create-a-Class. The request requires
  a complete, validated save. The game decides when you can respawn.
* To undo, select **Restore class weapons** and/or **Classic MW2**, then **Save
  class**. Editing the original weapon or attachments in Create-a-Class also
  supersedes the corresponding weapon override.

### Saving and rejoining

A lobby save stays pending in the running client. **Pick a custom class on a
compatible server before quitting.** After validating that slot, the server
requests the other pending classes one at a time. This also works when the
selected class still uses its MW2 defaults. Only the selected class equips.
Wait for the pending labels to disappear. If a class stays pending, check its
level, attachments and rewards and save it again in the match.

In-match saves go to the server directly. The server validates every selection
independently. An incomplete frame or a reply for another class cannot replace
a saved class. During a simultaneous join the server handles up to three
transfers at once to stay within IW4's script variable pool.

The server remembers a changed class for an identified player under
`mods/mp_bots/scriptdata/bw_classes/v1_<guid>_<slot>.txt`. The identifiers and
preferences are private to the server. Keep that folder out of Git and public
reports. Set `bw_save_classes 0` before map load to disable file storage.
Temporary choices also survive map rotations in IW4x memory. A fresh client
gets the saved choices back on connection. Every eligible slot also receives
a fresh preview from that server, including classes that use the MW2 defaults.
Unsaved lobby choices retain priority until the server confirms the save.
A rank or perk change can disable a saved attachment, weapon or package.
The server keeps the other valid choices. Loading a class never rewrites
its preference file. The lobby cannot read an offline server's preferences
at startup. The mod never writes the player's MW2 experience, saved classes,
unlock tokens or bindings.

### In-match shortcuts and earned rewards

* **Change Class → Ready rewards** lists earned package rewards while playing
  a custom class. **Select** moves an owned native reward to the front for the
  normal key. **Deploy** activates an additional reward directly. A blocked
  activation leaves it available. Standard MW2 rewards continue to use their
  original control. The normal reward key (`+actionslot 4`) uses the native
  queue first, then the newest additional reward.
* The in-match class picker also offers **Current weapons** and **Current
  package** for the class in play. The shortcuts `!arsenal`, `!streaks`,
  `!rewards` and the existing `+actionslot 1` binding remain optional. In this
  quick list, click a chosen reward to remove it. Select **Apply to this class**
  after choosing three. Esc returns to the previous level.
* Use a clear level area for equipment, open sky for airborne deliveries and
  hold **Use** beside a landed crate. Team changes and spectating clear additional
  earned items. Changing package or leaving package play resets package progress.

## Weapon coverage

The four groups contain **53 distinct choices**. They share 41 weapons already
mounted by IW4x. Twelve new configurations use their existing models and motion
sets by name. A weapon listed in two groups has the same unlock and challenge
history in both. The labels identify the IW4x configuration you will actually
receive. Some are related weapon families from the same series. These are
partial rosters. Original models, artwork, animations and sounds from the other
titles are outside this release.

| Group | IW4x choices |
| --- | --- |
| Modern Warfare (19) | AK-47 Classic, M16A4, M4A1, M14 EBR, MP5 Compact, AK-74u, P90, Mini-Uzi, RPD, M40A3, Dragunov, Barrett .50cal, M21 EBR, M1014, M9, USP .45, Desert Eagle, Gold Desert Eagle, RPG-7 |
| Black Ops (16) | AK-47 Classic, FAMAS Auto, AUG 30, M4 Commando, M14 EBR, M16A4, FAL, MP5K, Mini-Uzi, AK-74u, Dragunov, WA2000, SPAS-12, AUG HBAR, FAMAS (burst), RPG-7 |
| Black Ops II (12) | Peacekeeper, SCAR-H 30, Vector 36, FAL Auto, Tavor CQB, SCAR-H, TAR-21, FAL, Vector, Riot Shield, M93 Raffica, RPG-7 |
| Modern Warfare 3 (27) | M4A1, ACR 6.8, M14 EBR, M16A4, SCAR 5.56, AK-47, ACR, MP5 Compact, UMP45, P90, L86 LSW, Barrett .50cal, Dragunov, Riot Shield, SPAS-12, AA-12, Striker, Model 1887, USP .45, .44 Magnum, Desert Eagle, G18, TMP, MP9 32, Javelin, Stinger, RPG-7 |

The [multiplayer coverage table](Weapon_coverage.md) identifies the missing
weapons and maps every available option to its measured level.

### Progression

New profile and package unlocks use the normal in-game award queue after a
rank change. Each new configuration has the square emblem of its underlying
weapon on the promotion card. A large rank jump produces one summary. The weapon menu uses
your one-based MW2 level. The server checks its experience
threshold, the original weapon and every selected attachment again. Original
challenge unlocks, Bling compatibility and camo continue to come from the parent
weapon. Profile kills use the underlying gun and its actual attachments for
stock challenges. The Bling challenge requires two attachments. A rank reset
can make a previous choice unavailable. The class then
uses its regular loadout. Unlocks on a modified server cannot precede the
corresponding MW2 platform.

The [100-level career](Career.md) keeps the original XP thresholds and
redistributes weapon unlocks. New handling variants and IW4x weapons follow
the schedule below. All other base items use the same [local generator](../tools/career.py).

| Level | Weapon | Mounted platform or source |
| ---: | --- | --- |
| 6 | FAMAS Auto | FAMAS, full auto |
| 10 | MP5 Compact | MP5K, lighter handling |
| 18 | M4 Commando | M4A1, close-range handling |
| 28 | Vector 36 | Vector, 36 rounds |
| 40 | SCAR-H 30 | SCAR-H, 30 rounds |
| 52 | FAL Auto | FAL, full auto |
| 58 | AK-74u | IW4x |
| 62 | AUG 30 | AUG HBAR, rifle handling |
| 68 | SCAR 5.56 | SCAR-H, lighter round |
| 70 | Peacekeeper | IW4x |
| 76 | Tavor CQB | TAR-21, compact configuration |
| 80 | M40A3 | IW4x |
| 82 | ACR 6.8 | ACR, heavier round |
| 86 | Dragunov | IW4x |
| 88 | MP9 32 | TMP, secondary weapon, 32 rounds |
| 92 | M14 EBR | M21 EBR, semi-auto, standard ACOG |
| 96 | Gold Desert Eagle | IW4x |
| 98 | AK-47 Classic | IW4x |

These twelve configurations use original text definitions for damage falloff,
rate of fire, recoil, handling, clip size and reload timing. All twelve take
Silencer, FMJ and Extended Mags after the appropriate weapon challenges.

* Red Dot and Holographic sights fit every profile except the M14 EBR. The
  M14 starts with an ACOG and can switch to Thermal. The other primary
  weapons have both optics as options. The secondary MP9 32 has neither.
* Heartbeat Sensor is available on the rifles, including the M14 and AUG.
  It uses the engine's motion tracker. Thermal uses the mounted scope,
  aim animations and EMP variant. Its stronger zoom takes longer to aim.
* MP5 Compact and Vector 36 offer Rapid Fire with increased recoil and
  hip spread. The AUG 30 offers a Foregrip for reduced sway and recoil.

All 350 combinations are registered before map start so remote players can
use them as soon as the server selects them. The lobby shows the original IW4x
stat bars for the mounted weapons. For the new configurations, it shows the
definition values for damage, rate of fire, magazine size and aim time.

## Scoring and rewards

The package concept and reference costs follow the original 2011 game's
[pointstreak overview](https://gameinformer.com/b/features/archive/2011/11/05/the-complete-guide-to-modern-warfare-3-39-s-killstreaks)
and [multiplayer guide](https://gamefaqs.gamespot.com/xbox360/679121-call-of-duty-modern-warfare-3-collection-4/faqs/63501).
The implementation is specific to IW4x. Package selections start at level 4.
The **Unlock** column gives the player level for an automatic unlock or
**1 token** for a player purchase. **Points** is the in-match threshold.

Earn one unlock point at levels **5, 11, 17, 25, 31, 37, 43, 49, 57, 65,
71, 77, 83, 89, 95 and 99**. Choose any added Assault or Support reward
and confirm. These 16 purchases apply to all classes in the current prestige.
The original MW2 tokens remain independent. A click on a locked item opens
the dialog with Cancel focused. Clearing selections does not refund purchases.
A reconnect restores verified unlocks from the server. A lower level temporarily
suspends the newest purchases that exceed the current allowance.

At level 4 the suggested Assault set uses UAV, Predator and Attack Helicopter.
Support starts with UAV, Counter-UAV and Stealth Bomber. Specialist starts
with Sleight of Hand, Marathon and Steady Aim. Later suggestions can include
AC-130, EMP and Cold-Blooded. Existing choices are never upgraded automatically.

* A personal kill, a player capture event, planting, defusing or a credited
  streak destruction adds one point while alive. Hardline reduces thresholds by
  one. With its Pro upgrade, a pair of assists counts for one point.
* **Assault** resets on death. A qualifying strike earned during the same life
  can continue the chain. For a helicopter kill the owner receives the
  point and the vehicle supplies the killcam view. **Support** keeps points
  through death and excludes strike kills. Either package starts another
  cycle after the highest chosen cost.
* **Specialist** grants three extra perks at 2, 4 and 6. Perks already equipped
  are skipped. At 8 the remaining supported passives are applied for that life.
  The set comprises Sleight of Hand, Cold-Blooded, Steady Aim, Marathon,
  Lightweight, Scavenger, SitRep, Ninja, Stopping Power and Commando.
* **M.O.A.B.** requires a selected Support slot and 25 points, or 24 with
  Hardline. Objective credit counts and death preserves progress. After a
  ten-second warning it strikes opponents and applies the IW4x EMP. The mode
  still decides when play ends. The original MW2 Tactical Nuke and GTNW's
  objective detonation use their own code. An incoming native nuke takes priority.

| Assault | Unlock | Points | IW4x implementation |
| --- | ---: | ---: | --- |
| UAV | 4 | 3 | Native radar sweep |
| Care Package | 5 | 4 | Native drop marker |
| I.M.S. | 1 token | 5 | Four proximity charges, line-of-sight and warning delay |
| Predator Missile | 4 | 5 | Native guided missile |
| Sentry Gun | 14 | 5 | Native sentry delivery |
| Precision Airstrike | 9 | 6 | Native directional strike |
| Attack Helicopter | 4 | 7 | Native patrol |
| Strafe Run | 1 token | 9 | Five Little Birds fly two passes |
| AH-6 Overwatch | 1 token | 9 | Little Bird protects the operator |
| Reaper | 1 token | 9 | Aim and steer up to twelve air-to-ground missiles |
| Assault Drone | 1 token | 10 | Steer a ground unit with a burst-limited gun |
| AC-130 | 38 | 12 | Native gunship |
| Pave Low | 46 | 12 | Native armored helicopter |
| Juggernaut | 1 token | 15 | Delivered armor, M240, USP, slower movement |
| Osprey Gunner | 1 token | 17 | IW4x Chopper Gunner and up to four supply crates |

| Support | Unlock | Points | IW4x implementation |
| --- | ---: | ---: | --- |
| UAV | 4 | 4 | Native radar sweep |
| Counter-UAV | 4 | 5 | Native radar jammer |
| Ballistic Vests | 1 token | 5 | One vest per friendly player per crate |
| Airdrop Trap | 1 token | 5 | Explodes after an opponent attempts to claim it |
| SAM Turret | 1 token | 8 | Launches Stingers at hostile aerial targets |
| Recon Drone | 1 token | 10 | Mark an exposed enemy and briefly disrupt the target |
| Advanced UAV | 1 token | 12 | Native UAV plus short-lived contacts with headings |
| Remote Sentry | 1 token | 12 | Aim and fire a stationary gun |
| Stealth Bomber | 4 | 14 | Native stealth airstrike |
| EMP | 57 | 18 | Native disruption |
| Recon Juggernaut | 1 token | 18 | Delivered armor, riot shield, USP and local sweeps |
| Escort Airdrop | 1 token | 18 | Guarded drop with up to five supply crates |
| M.O.A.B. | 1 token | 25 | Enemy blast and EMP without ending the match |

Specialist can select six initial perks at level 4. Scavenger unlocks at 13,
Cold-Blooded at 25, Ninja at 29 and SitRep at 37. The eight-point bonus
remains a temporary reward and cannot unlock a perk in player data.

Use the usual look controls, **Fire** to shoot or mark, **Forward / Back** for
mobile drones and **Melee** to exit remote control. Aim down at terrain with the
Reaper. The operator stays vulnerable. Destruction, death, EMP, expiry and match
end release control. These are IW4x implementations with existing props, flight
models, weapon effects, radar and controls. In particular there is no imported
tiltrotor, heavy player model, original MW3 cockpit or new voice-over.

## Map support and objective credit

Carrier and Matmata receive scripted helicopter approaches, patrols, exits
and a crash path where the corresponding route is absent. The native pilot,
gunner and weapon code still control the helicopter. Existing mapper routes
take priority. Native deliveries use the map's registered drop types. Some
ports support a working crate without defining a collision template.

Some outdoor areas return a solid trace at the upper boundary of the map.
On surveyed maps only that plane can pass the additional sky check. Lower
roofs remain cover. The same test helps bots choose drop sites and shelter.
The Reaper camera on Matmata sits over the playable area below its ceiling.
Bots prefer connected, level delivery sites with space for a moving crate.
They angle the throw down at close range to allow for the marker bounce.
Projectile and crate physics can still move a delivery away from the target.
On Yemen a single Care Package or Sentry can fall through the street onto
the bottom of the map. Only a paired, reachable marker can return that
same crate to open ground. The ordinary pickup and theft rules apply.
A marker itself thrown off the playable surface cannot trigger this fix.

In Headquarters, capturing a radio and disabling an occupied radio each
count. In Global Thermonuclear War the players credited by the game for
securing the site get the package point. Presence alone and repeated score
ticks do not grant points. The existing XP callback and the objective nuke
remain responsible for experience and the match result.

See [verification and coverage](Arsenal_validation.md) for measured results.

## Bot mix

By default each eligible bot has a 24% chance to play a package. Within this
group, 40% are assigned Support, 22% Specialist when perks are enabled, and
the rest Assault. The mix is probabilistic. A small match can have no package
users. The existing occasional high-skill nuke specialist keeps the MW2 path.
Bot selections respect level and high-end reward restrictions. If a random
choice blocks the third slot, a legal starter trio can complete the package.
Bots check threats
and urgent objectives before using additional equipment or seeking cover.
Mobile drones can use the current waypoint graph. A visible enemy device can
be targeted without abandoning a critical objective.

| Server variable | Default | Effect |
| --- | ---: | --- |
| `bw_arsenal` | 1 | In-match menu and weapon overlays |
| `bw_arsenal_hints` | 0 | Show the optional shortcut reminder after spawning |
| `bw_weapon_profiles` | 1 | Register and issue the twelve handling profiles |
| `bw_save_classes` | 1 | Store private symbolic class choices on the server |
| `bots_weapon_profile_chance` | 32 | Percentage chance for an eligible class using a compatible platform |
| `bw_pointstreaks` | 1 | Enable package rules when the mode allows streaks |
| `bots_pointstreak_chance` | 24 | Chance in percent for eligible bots to use a package |
| `bots_loadout_iw4x` | 1 | Include the additional IW4x weapons in bot role pools |

Set startup variables before loading the map. A value of zero for the bot
package chance leaves human choices available. Disable both menu and packages
and the additional role weapons to return to the previous loadout behavior.
Disabling a server feature limits what it accepts. The client-side lobby
is a static catalogue and cannot predict every server's restrictions.
For private installation, backups, rollback and test switches see the
[validation guide](../tools/validation/README.md).
