# Arsenal and strike packages

Choose one strike package for your player. It applies to every MW2 class,
including the defaults. Weapons, attachments, finishes and ordinary perks
still belong to the individual class. The original weapon setups, challenges,
bindings and MW2 killstreak array remain in the IW4x profile. IW4x tracks
progress for each mod separately. With the [local menu](Front_end.md)
installed, starting `iw4x.exe` opens **mp_bots** directly. Use **Mods**
to change the active mod or unload it. Without this option, select
**mp_bots** under **Mods** to edit its profile in the lobby.

## Using the class editor

* In **Create a Class**, open the regular weapon category. The additional
  handling variants appear in the assault rifle, SMG, sniper rifle and
  machine pistol lists. Find the G3, G36C, MP44 and [twelve other rifles](#additional-assault-rifles) in Assault Rifles,
  the Skorpion and the [twelve other SMGs](#additional-smgs) in Submachine
  Guns, the M60E4, M249 SAW and [eleven more](#light-machine-guns) in Light Machine Guns,
  the R700, L96A1, L118A and [eight additional rifles](#additional-sniper-rifles) in Sniper Rifles, the W1200, Stakeout and
  Remington 870 MCS plus [seven more](#additional-shotguns) in Shotguns,
  and the M1911 .45 and
  [additional sidearms](#additional-handguns-and-machine-pistols) in
  Handguns and Machine Pistols. Lists longer than 15 entries support the scroll arrows,
  wheel, Page Up, Page Down, Home and End. Pick a
  weapon and attachments. Selecting an original weapon replaces the override
  for that slot. Highlighting an entry or pressing Back leaves it unchanged.
* In **Callsign & Killstreaks**, open **Killstreak Rewards** and choose
  **Assault**, **Support** or **Specialist**. During a match press Esc and
  select **Strike Packages**. Both routes use the same three selections
  and unlock balance.
* The first time you connect, the server checks previous class selections in
  slot order. It imports the first complete, eligible package once. Existing
  unlocks stay credited. If none qualifies, the game groups eligible MW2
  selections into one package and fills gaps with starter rewards.
* Click a reward to select it or remove a checkmark. Choosing another reward
  at the same cost replaces the previous one. Choose three different costs.
  Specialist uses the order of the three perks. Turn the mouse wheel, use
  the arrows beside the list or press Page Up, Page Down, Home or End. Swarm
  and Tactical Nuke follow Osprey Gunner. The last Support entry is M.O.A.B.
* Press **F1** to clear the selection or choose **Suggested Rewards**.
  **Apply Package** saves the three selections for every class. In a match,
  they take effect on your next spawn. Back discards an unapplied draft.
  Confirmed purchases remain available.
* In the pause menu choose **Edit Class**, a slot, then **Primary Weapon**
  or **Secondary Weapon**. Choose a weapon category and then a weapon.
  Back returns through that category without replacing the equipped weapon.
  **Restore Class Weapons** clears both overrides.
  Completing the attachment and camouflage choices saves the weapon immediately.
  Backing out before the last choice discards that partial edit. Lobby changes
  follow the player into the next match. **Select Class** requests a switch
  during play when the mode allows it. Changing weapons does not
  spend a point or change your strike package. The class picker and One
  Man Army show the effective weapons in the normal loadout preview.
* Bling permits a second compatible attachment. **Keep first attachment**
  allows a single attachment on a Bling class. Secondary Bling requires its
  normal unlock. One Man Army reserves the secondary slot. Removing Bling
  keeps the first attachment if still eligible. Each added weapon tracks its own
  attachment progress. Additional primary weapons also track camouflage.

### Primary weapon camouflage

Choose a primary weapon, finish attachment selection, then choose its
camouflage. Back returns to the attachments. On a Bling class the first
attachment is retained. The final choice commits both attachments and the
finish to the same class. The green check marks the current finish. A
locked row shows the weapon's own headshot total and target.

| Enemy headshot kills with this weapon | Additional finish |
| ---: | --- |
| 0 | Standard, Desert, Arctic |
| 5 | Woodland |
| 15 | Digital |
| 30 | Urban |
| 75 | Blue Tiger |
| 150 | Red Tiger |
| 250 | Fall |

All added primary weapons and handling variants have their own counters.
All attachments on the same weapon contribute to that weapon. For example,
the G36C, Commando and original M4A1 have three separate Expert tracks.
A headshot with any G36C setup counts toward the G36C alone. The same
rule applies to Marksman and attachment objectives.
Kills made before the counter was installed cannot be attributed reliably.
The two free finishes are immediately available. There is no Gold reward
or extra weapon XP. Handguns, machine pistols and shotguns are
secondary weapons. They have fixed finishes.

The server checks the recorded fatal weapon, attacker and native headshot
classification. A teammate, a nonfatal hit or a client-side value cannot
award a finish. Bots keep their own round progress and use a stable,
eligible finish for each primary with a fresh draw after an unlock.
They never write a file. Real players use a separate record per server
and prestige in the private class directory. Existing class files without
a finish remain valid. Prestiging starts a new counter set. An ineligible
finish falls back to Standard on restore. The server also rechecks the
choice before issuing the weapon. A fresh installation gets its first
confirmed class and finish preview from a compatible server.

The progression uses the installed IW4x damage adapter described in
[Field assets](Field_assets.md). Without a matching local damage script,
independent headshot credit is unavailable. Menu data cannot supply it.

### Independent weapon challenges

An in-game award identifies the weapon credited with the kill. The 92
additional firearms each track their own Marksman, Expert and attachment
requirements. Single attachments and Bling combinations on one weapon
contribute to the same counters. For example, a kill with
the KAP-40 cannot earn an optic on the G18. The class editor shows the
progress and lock state for the selected weapon. The server verifies both
slots again before issue.

On the first connection after upgrading, the server records the
attachments that the player could already use. It retains existing
primary headshot counts and camouflage. Old shared kill counts cannot
be assigned to a specific weapon, so the new kill and attachment
objectives start at zero. The import pays no XP. It leaves MW2 challenge
counters, classes, ranks and earned rewards intact.

The platform names below identify the source of the thresholds and XP.
On the 68 weapons with a Mastery challenge, earning the last available
attachment completes Mastery once. A challenge whose stock reward is
unavailable can still award XP, but never advertises an unusable part.
For the MK14 the standard scope qualifies for Thermal after Marksman II.
The player then needs 20 aimed kills without a thermal optic.

Prestige resets regular weapon and attachment progress. Veteran and
Master begin with the first prestige and carry forward. The private
class directory stores the 92 weapon records across seven pages per
player and prestige. With the optional launchers, special weapons and
shield installed, an eighth page holds 11 more records. The two SMAWs
share one record, as do the two Ballistic Knives. Each crossbow has its
own record. The award card shows the design used for the kill.
Switching designs preserves the progress on that weapon.

The client stores an independent preview. A damaged or changed record
cannot enable a new attachment or grant XP. Back up these files together
with the classes when moving a server.

### Saving and rejoining

The paired client keeps a local preview of the last accepted package,
class cards, reward ownership, attachment and finish progress. It also remembers a
complete edited trio separately from that preview. Leaving the lobby and
quitting the game keeps the selection. If a purchase was never sent to the
server, the next launch restores the point and requires another confirmation.
Open a locked selection and choose **Unlock** again to submit that purchase.
Backing out of the dialog, browsing other rows or joining the server cannot
authorize spending. A draft with a locked slot stays visible. The match uses
the last accepted trio until all three selections are available and accepted.

The server receives purchases confirmed in this session and the player's
eligible package even if the player spectates. It also checks pending
classes one at a time. Only the selected class equips. If a class stays
pending, check its level and attachments and save it again in the match.

In-match saves go to the server directly. The server validates every selection
independently. An incomplete frame or a reply for another class cannot replace
a saved class. During a simultaneous join the server handles up to three
transfers at once to stay within IW4's script variable pool.

The server remembers a changed class for an identified player under
`mods/mp_bots/scriptdata/bw_classes/v1_<guid>_<slot>.txt`. The identifiers and
preferences are private to the server. The package uses a separate
`v1_<guid>_package_<prestige>.txt` record. Class files from previous
versions remain readable. Changing a class cannot overwrite the package
or reimport the old selections. A new prestige has its own record. Keep that folder out of Git and public
reports. Set `bw_save_classes 0` before map load to disable file storage.
Temporary choices also survive map rotations in IW4x memory. A fresh client
gets the saved choices back on connection. Every eligible slot also receives
a fresh preview from that server, including classes that use the MW2 defaults.
Unsaved lobby choices retain priority until the server confirms the save.
A rank or perk change can disable a saved attachment, weapon or package.
The server keeps the other valid choices. Loading a class never rewrites
its preference file. Until the next connection the preview describes the
last server, so remote changes can make the displayed balance stale.
Connection refreshes the preview even if the server uses different classes.
The local preview file does not change MW2 experience, saved stock classes,
unlock tokens or bindings.

### In-match shortcuts and earned rewards

* Press Esc and open **Ready Rewards** with any active class to see earned
  package rewards. **Select** moves an owned native reward to the front for the
  normal key. **Deploy** activates an additional reward directly. A blocked
  activation leaves it available. Standard MW2 rewards continue to use their
  original control. The normal reward key (`+actionslot 4`) uses the native
  queue first, then the newest additional reward.
* The shortcuts `!arsenal`, `!streaks`, `!rewards` and the existing
  `+actionslot 1` binding remain optional. The loadout shortcuts use the
  same editor as the class menu. Esc returns to the previous level.
* Use a clear level area for equipment, open sky for airborne deliveries and
  hold **Use** beside a landed crate. Team changes and spectating clear additional
  earned items. Changing package or leaving package play resets package progress.

## Weapon coverage

The four base groups contain **133 distinct choices** including 41 weapons
mounted by IW4x and 92 additional configurations with dedicated models
and inventory art. The MK14 retains the existing M14 EBR save key.
The optional private package adds 11 unlocks. SMAW and Ballistic Knife
equip directly in one step. The game also reads the two earlier class
identifiers. See the [reference list](Weapon_coverage.md) for
the models and levels. See [field assets](Field_assets.md#transferred-actions-and-multiplayer-sound)
for the additional first-person actions and audio checks.
A weapon listed in two groups has the same unlock and challenge
history in both. The labels identify the IW4x configuration you will actually
receive. This table lists the base rosters. The local install pairs a private
sound plan with the matching zone. Supplied recordings and animation data
stay outside the public packages.

| Reference group | IW4x choices by title, including shared entries |
| --- | --- |
| Modern Warfare (30) | AK-47 Classic, M16A4, M4 Carbine, M4A1, G3, G36C, MP44, M14, MP5, Skorpion, AK-74u, P90, Mini-Uzi, RPD, M60E4, M249 SAW, M40A3, Dragunov, Barrett .50cal, R700, M21, M21 EBR, W1200, M1014, M9, USP .45, M1911 .45, Desert Eagle, Gold Desert Eagle, RPG-7 |
| Black Ops (41) | HS10, Olympia, HK21, RPK, M60, Stoner63, PSG1, Enfield, Galil, G11, ASP, Makarov, Python, CZ75, MPL, Kiparis, Spectre, PM63, MAC11, AK-47 Classic, FAMAS Auto, AUG, Commando, M14, M16, M16A4, FAL, MP5K, Skorpion, Uzi, Mini-Uzi, AK-74u, Dragunov, WA2000, L96A1, SPAS-12, Stakeout, AUG HBAR, FAMAS (burst), M1911 .45, RPG-7 |
| Black Ops II (40) | M1216, KSG, S12, Mk 48, QBB LSW, LSAT, HAMR, Ballista, SVU-AS, DSR-50, XPR-50, M27, Type 25, SWAT-556, SMR, M8A1, AN-94, TAC-45, Five-seven, B23R, KAP-40, Executioner, PDW-57, Skorpion EVO, Chicom CQB, MSMC, MP7, Peacekeeper, SCAR-H 30, Vector K10, FAL OSW, MTAR, SCAR-H, TAR-21, FAL, Vector, Remington 870 MCS, Riot Shield, M93 Raffica, RPG-7 |
| Modern Warfare 3 (49) | KSG 12, USAS 12, MG36, PKP Pecheneg, MK46, AS50, MSR, RSASS, FAD, Type 95, CM901, P99, Five-seven, MP412, FMG9, PP90M1, PM-9, MP7, M4A1, G36C, ACR 6.8, MK14, M16A4, SCAR-L, AK-47, ACR, MP5, UMP45, P90, L86 LSW, M60E4, Barrett .50cal, Dragunov, L118A, Riot Shield, SPAS-12, AA-12, Striker, Model 1887, USP .45, .44 Magnum, Desert Eagle, G18, TMP, MP9, Skorpion, Javelin, Stinger, RPG-7 |

The [multiplayer coverage table](Weapon_coverage.md) separates the optional
designs from the base rosters and gives the unlock level of each option.

The five green class bars use the same positions and labels as the stock
cards. For the added weapons they are comparative ratings calculated from
recoil, damage, falloff, shot timing and movement. A bar is not a literal
damage or accuracy percentage.

The installer appends display-only references to the local weapon table.
These have no numeric weapon index. It checks the stock button macros on
both installations and adapts the three New conditions in the mod's own
editor. A weapon gated by its new level shows a lock until eligible. No
stored New flags are cleared by installation. Promotion notices mark
additional choices for the rest of the session or until inspected.

### Progression

New profile and package unlocks use the normal in-game award queue after a
rank change. Handling variants share their parent weapon's square emblem.
A new model uses the same picture as its class entry. A large rank jump produces
one summary. The weapon menu uses
your one-based MW2 level. The server checks its experience
threshold, the original weapon and every selected attachment again. The parent
weapon supplies base compatibility. When a player selects two attachments
on an extra weapon, the server checks that the pair is present in the active
inventory. General challenges still see the actual attachments. The Bling
challenge requires two attachments. A rank reset
can make a previous choice unavailable. The class then
uses its regular loadout. Unlocks on a modified server cannot precede the
corresponding MW2 platform.

The [100-level career](Career.md) keeps the original XP thresholds and
redistributes weapon unlocks. New handling variants and IW4x weapons follow
the schedule below. All other base items use the same [local generator](../tools/career.py).

| Level | Weapon | Mounted platform or source |
| ---: | --- | --- |
| 5 | ASP | New view and world models, USP .45 hand animations |
| 6 | FAMAS Auto | Separate bullpup with a full-length upper rail, full auto |
| 7 | M27 | New view and world models, M4A1 hand animations |
| 8 | HK21 | New view and world models, FAL hand animations |
| 9 | M1911 .45 | New view and world models, USP animation set |
| 10 | MP5 | New view and world models, MP5K hand animations |
| 11 | MPL | New view and world models, MP5K hand animations |
| 12 | PSG1 | New view and world models, M21 EBR hand animations |
| 13 | Makarov | New view and world models, USP .45 hand animations |
| 14 | M4 Carbine | New view and world models, M4A1 hand animations |
| 15 | L118A | New view and world models, Intervention hand animations |
| 17 | P99 | New view and world models, USP .45 hand animations |
| 18 | Commando | New view and world models, short barrel and wrapped furniture |
| 19 | Kiparis | New view and world models, MP5K hand animations |
| 20 | RPK | New view and world models, AK-47 hand animations |
| 21 | G36C | New view and world models, M4A1 hand animations |
| 23 | Stakeout | New view and world models, SPAS-12 hand animations |
| 24 | Ballista | New view and world models, Intervention hand animations |
| 25 | TAC-45 | New view and world models, USP .45 hand animations |
| 26 | USAS 12 | New view and world models, AA-12 hand animations |
| 27 | Spectre | New view and world models, MP5K hand animations |
| 28 | Vector K10 | Dedicated receiver, sliding stock, 36 rounds |
| 28 | Mk 48 | New view and world models, M240 hand animations |
| 29 | Enfield | New view and world models, TAR-21 hand animations |
| 31 | PDW-57 | New view and world models, P90 hand animations |
| 32 | KSG 12 | New view and world models, SPAS-12 hand animations |
| 33 | Type 25 | New view and world models, TAR-21 hand animations |
| 34 | AS50 | New view and world models, Barrett hand animations |
| 35 | PP90M1 | New view and world models, MP5K hand animations |
| 37 | Python | New view and world models, .44 Magnum hand animations |
| 38 | QBB LSW | New view and world models, L86 LSW hand animations |
| 39 | M14 | Walnut stock, rear aperture, FAL attachment thresholds |
| 39 | Skorpion | New view and world models, MP5K hand animations |
| 40 | SCAR-H 30 | New view and world models, 30 rounds |
| 40 | S12 | New view and world models, AA-12 hand animations |
| 41 | Skorpion EVO | New view and world models, MP5K hand animations |
| 43 | Chicom CQB | New view and world models, TAR-21 hand animations |
| 44 | MG36 | New view and world models, M4 hand animations |
| 45 | G3 | New view and world models, FAL hand animations |
| 47 | Remington 870 MCS | New view and world models, SPAS-12 hand animations |
| 48 | M16 | New view and world models, M4A1 hand animations, three-round burst |
| 48 | SVU-AS | New view and world models, WA2000 hand animations |
| 49 | Five-seven | New view and world models, USP .45 hand animations |
| 51 | MAC11 | New view and world models, Mini-Uzi hand animations |
| 52 | FAL OSW | Folding stock, separate magazine exchange, automatic setup, 25 rounds or 34 with Extended Mags |
| 52 | M60 | New view and world models, RPD hand animations |
| 53 | SWAT-556 | New view and world models, M4A1 hand animations |
| 53 | B23R | New view and world models, M93 Raffica hand animations |
| 54 | Uzi | New view and world models, Mini-Uzi hand animations |
| 55 | L96A1 | New view and world models, Intervention hand animations |
| 56 | Olympia | New view and world models, Ranger hand animations |
| 57 | MP412 | New view and world models, .44 Magnum hand animations |
| 58 | AK-74u | IW4x |
| 58 | PKP Pecheneg | New view and world models, RPD hand animations |
| 59 | PM63 | New view and world models, Mini-Uzi hand animations |
| 60 | MSR | New view and world models, Intervention hand animations |
| 61 | M21 | Leather cheek rest, fixed scope, Barrett attachment thresholds |
| 61 | M60E4 | New view and world models, RPD hand animations |
| 62 | AUG | Rifle barrel and pivoting grip, AUG animations |
| 63 | CZ75 | New view and world models, M9 hand animations |
| 65 | KAP-40 | New view and world models, G18 hand animations |
| 67 | W1200 | New view and world models, SPAS-12 hand animations |
| 68 | SCAR-L | New view and world models, SCAR-H hand animations |
| 69 | MSMC | New view and world models, Mini-Uzi hand animations |
| 70 | Peacekeeper | IW4x |
| 70 | MK46 | New view and world models, M240 hand animations |
| 71 | FAD | New view and world models, TAR-21 hand animations |
| 72 | HS10 | New view and world models, M1014 hand animations |
| 73 | PM-9 | New view and world models, Mini-Uzi hand animations |
| 74 | RSASS | New view and world models, M21 EBR hand animations |
| 75 | Type 95 | New view and world models, FAMAS hand animations |
| 76 | MTAR | Compact bullpup, TAR-21 hand animations |
| 76 | LSAT | New view and world models, M240 hand animations |
| 77 | Galil | New view and world models, AK-47 hand animations |
| 79 | M249 SAW | New view and world models, M240 hand animations |
| 80 | M40A3 | IW4x |
| 81 | FMG9 | New view and world models, G18 hand animations |
| 82 | ACR 6.8 | Separate receiver, magazine and stock, ACR hand animations |
| 82 | KSG | New view and world models, SPAS-12 hand animations |
| 83 | CM901 | New view and world models, SCAR-H hand animations |
| 84 | DSR-50 | New view and world models, WA2000 / Intervention hand animations |
| 85 | Executioner | New view and world models, .44 Magnum hand animations |
| 86 | Dragunov | IW4x |
| 86 | Stoner63 | New view and world models, M4 hand animations |
| 87 | R700 | New view and world models, M40A3 hand animations |
| 88 | MP9 | New view and world models, TMP hands, 32 rounds |
| 89 | SMR | New view and world models, TAR-21 hand animations |
| 91 | M8A1 | New view and world models, M4A1 hand animations |
| 92 | MK14 | Adjustable stock, railed chassis, M21 EBR attachment thresholds |
| 93 | MP7 | New view and world models, Mini-Uzi hand animations |
| 94 | HAMR | New view and world models, SCAR-H hand animations |
| 95 | AN-94 | New view and world models, AK-47 hand animations |
| 96 | XPR-50 | New view and world models, Barrett hand animations |
| 96 | Gold Desert Eagle | IW4x |
| 97 | MP44 | New view and world models, FAL hand animations |
| 98 | AK-47 Classic | IW4x |
| 98 | M1216 | New view and world models, AA-12 hand animations |
| 99 | G11 | New view and world models, P90 hand animations |

These 92 configurations have their own definitions for damage falloff,
rate of fire, recoil, handling, clip size and reload timing. All support
FMJ. Except for revolvers, the Olympia and the G11 they can also use Silencer and Extended Mags
after the appropriate weapon challenges.

* The M1911 has seven rounds, or ten with Extended Mags. It uses iron sights
  and a fixed finish. It follows the USP thresholds.
* The G36C uses 30 or 45 rounds. Red Dot replaces the aperture and post.
  Its default finish is charcoal. It uses M4A1 attachment thresholds.
* The Skorpion uses 20 or 30 rounds. It uses MP5K attachment thresholds.
  The MP44 uses 30 or 45 rounds and uses FAL attachment thresholds.
  Both accept a Red Dot in place of iron sights.
* The M60E4 uses RPD attachment thresholds. The faster M249 SAW uses
  M240 thresholds. Both carry 100 rounds or 150 with Extended Mags.
  Each has a separate headshot counter. Red Dot replaces the iron sights.
* The W1200 carries seven or ten shells, with eight pellets per shot.
  It uses SPAS-12 thresholds and accepts a Red Dot. It has a fixed finish.
* The R700 carries four or six rounds and uses a fixed magnified scope.
  It uses Intervention attachment thresholds and has its own Expert count.
  Both the R700 and W1200 load one round at a time. Firing interrupts
  the reload as soon as the action can close on a live round.
* The [Stakeout](https://www.youtube.com/watch?v=b1VX9-6f0AY) carries four or
  six shells and aims quickly. The [Remington 870 MCS](https://www.youtube.com/watch?v=3RR0K8D7w-0)
  has a closer pattern and holds eight or eleven. Both use SPAS-12 attachment
  thresholds and reload one shell at a time.
* The [L96A1](https://www.youtube.com/watch?v=arkEGdZQ0r0) and
  [L118A](https://callofduty.neoseeker.com/wiki/L118A) use five-round
  magazines. Extended Mags raises capacity to ten and seven respectively.
  Their fixed scopes, bolt actions, separate Expert records and
  Intervention attachment thresholds follow MW2 rules. The links describe
  the reference weapons. The exact handling and unlocks here are local.
* The semi-automatic G3 uses 20 or 30 rounds. Red Dot replaces both iron
  sights. Its default finish is olive. It uses FAL attachment thresholds.
* The M14 unlocks at 641,900 XP and holds 20 or 30 rounds. Red Dot
  replaces its aperture. The M21 unlocks at 1,770,500 XP with a ten-round
  magazine, or 15 with Extended Mags. Its dedicated sniper scope supports
  holding breath. The mounted M21 EBR remains a separate level 72 choice.
* The MK14 starts with an ACOG and can switch to Thermal. It moves to the
  assault rifle list and keeps its unlock at 4,569,800 XP. An existing
  selection retains its attachments and camouflage progress. The full
  attachment sets on the FAMAS Auto, AUG, FAL OSW, Commando, MTAR, ACR 6.8,
  SCAR-L and SCAR-H 30 include Red Dot, Holographic, ACOG and Thermal.
  The secondary MP9 uses Red Dot or Holographic.
* Heartbeat Sensor is available on the existing rifle platforms, including the MK14 and AUG.
  It uses the engine's motion tracker. Thermal uses the mounted scope,
  aim animations and EMP variant. Its stronger zoom takes longer to aim.
* MP5 and Vector K10 offer Rapid Fire with increased recoil and
  hip spread. The AUG offers a Foregrip for reduced sway and recoil.

On the standard IW4x network the game preloads 760 additional configurations.
This covers all 92 weapons, all 378 single attachments and 290 Bling pairs.
The attachment screen marks incompatible pairs in either selection order.
For example, the Type 25 accepts a Red Dot Sight and a Silencer, a Red Dot
Sight and Extended Mags, or FMJ and Extended Mags. All original IW4x weapons
keep their existing options. A player with an older unavailable pair keeps
the first eligible attachment in play. The stored selection stays intact
until the player saves a new choice.

With the optional [matching inventory build](Inventory.md), both endpoints
use a separate protocol. The same 92 weapons and 378 single attachments
are available with all 641 compatible pairs, for 1,111 configurations.
This setting requires the private x64 module on the client and the server.
The installer selects the corresponding menu after it verifies the two
modules. The class format, progression and unlock requirements are shared.

The lobby shows the original IW4x
stat bars for the mounted weapons. For each new choice it shows the same five
comparison bars, the weapon preview, the rank requirement while locked
and the weapon description after unlock. Bot trigger timing follows the
weapon in hand, even when an automatic rifle uses the challenge thresholds
of a burst or semi-automatic rifle.

### MP5, MP9 and SCAR variants

The [MP5](https://www.heckler-koch.com/en/Products/Military%20and%20Law%20Enforcement/Submachine%20guns/MP5)
has a longer barrel and handguard than the MP5K, a fixed stock and
a rotary rear sight. The [MP9](https://bt-ag.ch/en/product/bt-weapons/bt-mp-tp/bt-mp9-tp9/mp9-n/)
has a foregrip, a side-folding stock and a magazine extending below the
pistol grip. The MP5 uses MP5K attachment thresholds and the MP9 uses
TMP thresholds. Each weapon tracks its own progress.

The [SCAR-L](https://fnherstal.com/app/uploads/technical-data-fn-scar-l-mk2.pdf)
uses a curved magazine. The [SCAR-H](https://fnherstal.com/app/uploads/Technical-Data_fnscar-H.pdf)
variant has a larger magazine well, a straighter magazine and an extended
rail. The standard MW2 SCAR-H remains in its original slot. Each additional
rifle has its own sights, attachments, first-person model and external model.
These are original builds for the existing animation sets. All four weapons
retain their class keys, level requirements, attachment choices and Bling
pairs. The MP5 and both rifles keep their individual headshot records.
The MP9 remains a secondary without camouflage.

## Additional SMGs

All twelve have their own view model, world model, class portrait,
killfeed silhouette, level and headshot record. Pick Red Dot to replace
the iron sights. The linked references identify the weapons. The magazine
sizes below describe this mod. The same MP7 and progress serve both games.

| Level | XP | SMG | Standard | Extended | IW4x hand animations |
| ---: | ---: | --- | ---: | ---: | --- |
| 11 | 36,500 | [MPL](https://www.youtube.com/watch?v=WO2vMZx4y-M) | 32 | 48 | MP5K |
| 19 | 126,900 | [Kiparis](https://www.youtube.com/watch?v=Nm2Et4ut_Dw) | 20 | 30 | MP5K |
| 27 | 281,300 | [Spectre](https://www.youtube.com/watch?v=UR27o5ebmS4) | 30 | 45 | MP5K |
| 31 | 382,700 | [PDW-57](https://www.youtube.com/watch?v=MZyR0IEXIQ4) | 50 | 65 | P90 |
| 35 | 502,700 | [PP90M1](https://callofduty.jp/mw3/weapons/submachine_gun/pp90m1.html) | 36 | 54 | MP5K |
| 41 | 718,700 | [Skorpion EVO](https://www.youtube.com/watch?v=YPLScAcSh5k) | 32 | 42 | MP5K |
| 43 | 800,300 | [Chicom CQB](https://www.youtube.com/watch?v=MHKGrJdZC9w) | 36 | 48 | TAR-21 |
| 51 | 1,175,000 | [MAC11](https://callofduty.neoseeker.com/wiki/MAC11) | 20 | 30 | Mini-Uzi |
| 59 | 1,639,400 | [PM63](https://www.youtube.com/watch?v=u1imtJKYa8o) | 20 | 30 | Mini-Uzi |
| 69 | 2,354,900 | [MSMC](https://www.youtube.com/watch?v=Wxg3Q3Yr19o) | 30 | 40 | Mini-Uzi |
| 73 | 2,683,100 | [PM-9](https://www.youtube.com/watch?v=jLacdooFdss) | 32 | 48 | Mini-Uzi |
| 93 | 4,684,100 | [MP7](https://callofduty.jp/mw3/weapons/submachine_gun/mp7.html) | 40 | 60 | Mini-Uzi |

The Chicom CQB fires three rounds per trigger press with a full magazine.
It uses MP5K attachment thresholds. The other eleven weapons fire automatically
and follow the listed platform's thresholds. The PP90M1 has a helical
magazine, the PDW-57 feeds from the top and the Chicom loads behind the grip.
The Skorpion and the Skorpion EVO are separate selections.

### Additional handguns and machine pistols

The linked references identify the weapons. The capacities below describe
this mod. All twelve weapons occupy the secondary slot and have fixed
finishes. Use Handguns for the six semi-automatics and three revolvers.
Use Machine Pistols for B23R, KAP-40 and FMG9. Five-seven appears once
with the same progress for Black Ops II and Modern Warfare 3.

| Level | XP | Weapon | Standard | Extended | Base hands and thresholds |
| ---: | ---: | --- | ---: | ---: | --- |
| 5 | 6,200 | [ASP](https://www.youtube.com/watch?v=dRExhDKOCms) | 7 | 10 | USP .45 |
| 13 | 53,100 | [Makarov](https://www.youtube.com/watch?v=jIeO1avHCnQ) | 8 | 12 | USP .45 |
| 17 | 98,300 | [P99](https://bosslobbies.com/guides/cod-mw3-2011/weapons/p99/) | 12 | 18 | USP .45 |
| 25 | 236,700 | [TAC-45](https://www.youtube.com/watch?v=mem0AWeasgk) | 10 | 14 | USP .45 |
| 37 | 569,900 | [Python](https://www.youtube.com/watch?v=KS3hR3zgY2s) | 6 | - | .44 Magnum |
| 49 | 1,073,900 | [Five-seven](https://www.youtube.com/watch?v=gpULfgJFvFU) | 20 | 30 | USP .45 |
| 53 | 1,282,100 | [B23R](https://www.youtube.com/watch?v=soENNkFIoMo) | 15 | 21 | M93 Raffica |
| 57 | 1,514,300 | [MP412](https://www.youtube.com/watch?v=GDfCbiuJ2Tg) | 6 | - | .44 Magnum |
| 63 | 1,907,600 | [CZ75](https://www.youtube.com/watch?v=D77JpqyPYEM) | 12 | 18 | M9 |
| 65 | 2,050,700 | [KAP-40](https://www.youtube.com/watch?v=RtyXk83Xbmw) | 15 | 20 | G18 |
| 81 | 3,411,500 | [FMG9](https://www.youtube.com/watch?v=TKCRjE6ZoVc) | 36 | 54 | G18 |
| 85 | 3,811,700 | [Executioner](https://www.youtube.com/watch?v=JTaSdsXlKt4) | 5 | - | .44 Magnum |

The six semi-automatic pistols support FMJ, a suppressor and extended
magazines. The revolvers support FMJ and use the mounted .44 Magnum
reload. The MP412 uses a swing-out cylinder in place of its original
break action. Executioner fires eight pellets at short range. B23R
fires a three-round burst. KAP-40 and FMG9 fire automatically. All
three machine pistols can mount the Red Dot sight.

## Additional assault rifles

These rifles share the normal Assault Rifles list. Each has a separate
Expert record, eight paint finishes and a default finish. The linked
gameplay examples are visual and handling references. Timing, recoil,
damage and unlocks are tuned for this installation.

| Level | XP | Weapon | Fire mode | Rounds | Extended | Hand animations |
| ---: | ---: | --- | --- | ---: | ---: | --- |
| 7 | 13,500 | [M27](https://www.youtube.com/watch?v=GqJPVaxEaHs) | Automatic | 30 | 40 | M4A1 |
| 29 | 329,900 | [Enfield](https://www.youtube.com/watch?v=OnNphTz9VD8) | Automatic | 30 | 45 | TAR-21 |
| 33 | 440,300 | [Type 25](https://www.youtube.com/watch?v=3ZOx2FBqH3A) | Automatic | 30 | 40 | TAR-21 |
| 53 | 1,282,100 | [SWAT-556](https://www.youtube.com/watch?v=VP-D0JEwxis) | 3-round burst | 30 | 39 | M4A1 |
| 71 | 2,516,000 | [FAD](https://www.youtube.com/watch?v=xz2R4EGZjHw) | Automatic | 40 | 60 | TAR-21 |
| 75 | 2,856,200 | [Type 95](https://www.youtube.com/watch?v=ZAWXyVxggLs) | 3-round burst | 30 | 45 | FAMAS |
| 77 | 3,035,300 | [Galil](https://www.youtube.com/watch?v=TbuvWVynfgU) | Automatic | 35 | 50 | AK-47 |
| 83 | 3,608,600 | [CM901](https://www.youtube.com/watch?v=bmj4cYRPIv8) | Automatic | 30 | 45 | SCAR-H |
| 89 | 4,235,900 | [SMR](https://www.youtube.com/watch?v=hjIcB4zErrE) | Semi-auto | 20 | 26 | TAR-21 |
| 91 | 4,457,000 | [M8A1](https://www.youtube.com/watch?v=CETdQb-Qz5E) | 4-round burst | 32 | 40 | M4A1 |
| 95 | 4,917,200 | [AN-94](https://www.youtube.com/watch?v=d15iGAktS_E) | Automatic | 30 | 40 | AK-47 |
| 99 | 5,401,400 | [G11](https://www.youtube.com/watch?v=Ig6qcCZMabA) | 3-round burst | 48 | - | P90 |

The Galil and AN-94 follow SCAR-H thresholds. The AN-94 reduces the
initial kick for two rounds. It has a fixed cyclic rate. The G11 uses
TAR-21 thresholds and the P90 top-feed animation. Its standard tube is
an unpowered sight. Red Dot and FMJ are its only optional mounts. For
the other entries, the thresholds follow the base hand set. Burst
weapons use the engine's shot count for both the trigger test and bot
handling.

## Additional sniper rifles

Choose these in Sniper Rifles. Each has an independent Expert record and
a fixed telescopic sight. FMJ, Silencer and Extended Mags are available
through each rifle's own challenges. Levels do not move existing
unlocks. Capacity, shot intervals and damage use local tuning.

| Level | XP | Weapon | Fire mode | Rounds | Extended | Hand animations |
| ---: | ---: | --- | --- | ---: | ---: | --- |
| 12 | 44,300 | [PSG1](https://www.youtube.com/watch?v=DwxTLavtvzA) | Semi-auto | 5 | 10 | M21 EBR |
| 24 | 215,900 | [Ballista](https://www.youtube.com/watch?v=VWbrmnk2ckI) | Bolt action | 7 | 10 | Intervention |
| 34 | 470,900 | [AS50](https://www.youtube.com/watch?v=bgHg97onGs4) | Semi-auto | 5 | 10 | Barrett |
| 48 | 1,025,300 | [SVU-AS](https://www.youtube.com/watch?v=VNFHdxlJQbI) | Semi-auto | 12 | 18 | WA2000 |
| 60 | 1,704,200 | [MSR](https://www.youtube.com/watch?v=giss5nEnUmk) | Bolt action | 5 | 10 | Intervention |
| 74 | 2,768,900 | [RSASS](https://www.youtube.com/watch?v=6krbBtxwoOQ) | Semi-auto | 20 | 30 | M21 EBR |
| 84 | 3,709,400 | [DSR-50](https://www.youtube.com/watch?v=UV7gpktclnM) | Bolt action | 5 | 7 | WA2000 / Intervention |
| 96 | 5,036,000 | [XPR-50](https://www.youtube.com/watch?v=wibzCCfwQkI) | Semi-auto | 8 | 12 | Barrett |

The PSG1, AS50, RSASS and XPR-50 use Barrett attachment thresholds.
The SVU-AS uses WA2000 thresholds. The Ballista, MSR and DSR-50 use
Intervention thresholds. The DSR-50 combines a rear magazine and a
separate bolt cycle. Its forward box is a spare. All eight use the
mounted M40A3 overlay. The faster SVU-AS and RSASS need a second hit to
the upper chest at normal health. Every rifle can score a single-shot
headshot even with a suppressor.

## Light machine guns

These eleven additions use the Light Machine Guns list. Each has a separate
Expert record. The magazine-fed models use L86 LSW attachment thresholds.
The M60, PKP and Mk 48 use RPD thresholds. The MK46 and LSAT use
M240 thresholds. Each offers a reflex sight, a suppressor, FMJ and extended
magazines. Two attachments require Bling. Capacity and recoil use local
tuning.

| Level | XP | Weapon | Feed | Rounds | Extended | Hand animations |
| ---: | ---: | --- | --- | ---: | ---: | --- |
| 8 | 18,200 | [HK21](https://www.youtube.com/watch?v=QPTvJi4BpAI) | Magazine | 30 | 60 | FAL |
| 20 | 142,700 | [RPK](https://www.youtube.com/watch?v=Hoq8dLhbt4M) | Magazine | 40 | 80 | AK-47 |
| 28 | 305,100 | [Mk 48](https://www.youtube.com/watch?v=QOX1cmeOkP0) | Belt | 100 | 135 | M240 |
| 38 | 605,300 | [QBB LSW](https://www.youtube.com/watch?v=qtkQmX-CkRs) | Magazine | 75 | 100 | L86 LSW |
| 44 | 842,900 | [MG36](https://www.youtube.com/watch?v=YkU-rgDNh-0) | Magazine | 100 | 150 | M4 |
| 52 | 1,227,800 | [M60](https://www.youtube.com/watch?v=BrICwvgK6yQ) | Belt | 100 | 200 | RPD |
| 58 | 1,576,100 | [PKP Pecheneg](https://www.youtube.com/watch?v=pxKfLxeks48) | Belt | 100 | 150 | RPD |
| 70 | 2,434,700 | [MK46](https://www.youtube.com/watch?v=yJoPGky2Rn8) | Belt | 100 | 150 | M240 |
| 76 | 2,945,000 | [LSAT](https://www.youtube.com/watch?v=OWUOsQiWhCs) | Belt | 100 | 135 | M240 |
| 86 | 3,915,500 | [Stoner63](https://www.youtube.com/watch?v=N0BimtzHIyo) | Magazine | 30 | 60 | M4 |
| 94 | 4,799,900 | [HAMR](https://www.youtube.com/watch?v=FRH9U8MBiT0) | Magazine | 75 | 100 | SCAR-H |

The Black Ops M60 has a full stock and long handguard. The existing M60E4
remains available under its own name. The PKP has a ribbed metal can and a
shrouded barrel. The LSAT has a composite box. Its display is a tinted
window without a live counter. The HAMR has reduced recoil for its first
seven shots at a fixed cyclic rate. Extended Mags replaces the box magazine
with a drum on the HK21 and RPK. On the MG36, HAMR and QBB LSW it changes
the drum dimensions. The Stoner63 receives a longer box. Belt-fed weapons
retain their feed mechanism. Extension redistributes the existing supply
between the loaded weapon and its reserve.

## Additional shotguns

All seven appear under Secondary Weapons, alongside the existing shotguns.
Like the other MW2 secondaries they have fixed finishes. The magazine column
gives the regular and extended capacities. The links show the reference
weapons. Level, XP and handling are specific to this project.

| Level | XP | Weapon | Action | Capacity | Hand set |
| ---: | ---: | --- | --- | ---: | --- |
| 26 | 258,500 | [USAS 12](https://www.youtube.com/watch?v=tWV6zM5FgSA) | Automatic | 6 / 9 | AA-12 |
| 32 | 410,900 | [KSG 12](https://www.youtube.com/watch?v=nneoONPswb0) | Pump, buckshot | 12 / 16 | SPAS-12 |
| 40 | 679,700 | [S12](https://www.youtube.com/watch?v=xqKh1xDAAM0) | Semi-auto | 10 / 14 | AA-12 |
| 56 | 1,454,000 | [Olympia](https://www.youtube.com/watch?v=VJfDt4tH2SA) | Over/under | 2 | Ranger |
| 72 | 2,598,800 | [HS10](https://www.youtube.com/watch?v=srtxjGDfSaE) | Semi-auto | 4 / 6 | M1014 |
| 82 | 3,509,300 | [KSG](https://www.youtube.com/watch?v=tlikCnuGk0M) | Pump, single slug | 14 / 20 | SPAS-12 |
| 98 | 5,278,100 | [M1216](https://www.youtube.com/watch?v=P7OgibzlXOs) | Four-shot cycle | 16 / 20 | AA-12 |

Both KSGs load one shell at a time behind the grip. The BO2 version fires
one slug per trigger press. The MW3 version fires a spread. They share the
same underlying pump design and have separate stats. The HS10 is a
self-loading bullpup with a single loading port. The Olympia breaks open
with vertically stacked barrels and accepts FMJ only.

The USAS 12 and S12 have detachable magazines. The M1216 carries four
tubes. IW4 advances the cluster using the four-round burst trigger. The
private field build retargets the hand to the tube assembly, rotates it by
a quarter turn and plays the index sound. The four-shot animation has no
persistent tube position across weapon switches.
See [field assets](Field_assets.md) for the private motion and audio inputs.

## Scoring and rewards

The package concept and reference costs follow the original 2011 game's
[pointstreak overview](https://gameinformer.com/b/features/archive/2011/11/05/the-complete-guide-to-modern-warfare-3-39-s-killstreaks)
and [multiplayer guide](https://gamefaqs.gamespot.com/xbox360/679121-call-of-duty-modern-warfare-3-collection-4/faqs/63501).
The implementation is specific to IW4x. Package selections start at level 4.
The two numbers shown while choosing a series have different uses.

* **Unlock points** are earned by leveling up. One point buys one locked
  series for every custom class in the current prestige. The starter choices
  are free. Specialist perks use level requirements. The server verifies
  the balance and every selection again.
* **Points** on a selected badge show the in-match score needed to earn
  one use. Deploying a reward never spends a second unlock point.

There are **40 unlock points** and **40 purchasable series**. Earn one at
levels **5, 7, 10, 11, 13, 15, 17, 19, 23, 25, 27, 29, 31, 33, 35, 37,
41, 43, 47, 49, 51, 53, 55, 57, 59, 63, 65, 66, 68, 69, 71, 75, 77,
81, 83, 85, 89, 91, 95 and 99**. No second balance is shown. Existing MW2
purchases consume one grant each and are available immediately. If all twelve
were previously bought, 28 more purchases are possible by level 99.
Duplicate purchases are counted once. The server stores its receipts per
prestige. A rank reduction can temporarily suspend the most recent receipts.
The purchase dialog opens with **Cancel** focused.

Level 4 starter trios are UAV, Care Package and Predator Missile for Assault,
UAV, Ballistic Vests and SAM Turret for Support, and Sleight of Hand, Marathon
and Steady Aim for Specialist. Suggestions may use more advanced choices once
available. UAV uses the same unlock in both packages.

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
  Lightweight, Scavenger, SitRep, Ninja, Stopping Power, Commando, Recon
  and Marksman.
* **M.O.A.B.** requires a selected Support slot and 25 points, or 24 with
  Hardline. Objective credit counts and death preserves progress. After a
  ten-second warning it strikes opponents and applies the IW4x EMP. The mode
  still decides when play ends. The original MW2 Tactical Nuke and GTNW's
  objective detonation use their own code. An incoming native nuke takes priority.

There are 30 Assault and 16 Support entries, representing 45 distinct rewards.
The [effect comparison](Strike_sources.md) lists shared effects across titles.

| Assault | Unlock | Points | IW4x implementation |
| --- | ---: | ---: | --- |
| UAV | Level 4 | 3 | Native radar sweep |
| RC-XD | 1 point | 3 | Steer a small vehicle and detonate it near the target |
| Care Package | Level 4 | 4 | Native drop marker |
| Hunter Killer | 1 point | 4 | Launch one drone into open sky to seek a visible enemy |
| Predator Missile | Level 4 | 5 | Native guided missile |
| Sentry Gun | 1 point | 5 | Native sentry delivery |
| I.M.S. | 1 point | 5 | Four proximity charges, line-of-sight and warning delay |
| Napalm Strike | 1 point | 5 | Select a line of fire with the directional map cursor |
| Precision Airstrike | 1 point | 6 | Native directional strike |
| Hellstorm Missile | 1 point | 6 | Guide the missile or split it into six bomblets |
| Attack Helicopter | 1 point | 7 | Native patrol |
| Harrier Strike | 1 point | 7 | Native airstrike and hovering attack jet |
| Valkyrie Rockets | 1 point | 7 | Guide two ground-launched rockets in succession |
| Dragonfire | 1 point | 8 | Steer and strafe with an armed quadcopter |
| Death Machine | 1 point | 8 | Carry a 150-round rotary machine gun |
| Strafe Run | 1 point | 9 | Five Little Birds fly two passes |
| AH-6 Overwatch | 1 point | 9 | Little Bird protects the operator |
| Reaper | 1 point | 9 | Aim and steer up to twelve air-to-ground missiles |
| War Machine | 1 point | 9 | Carry a six-shot grenade launcher with one reload |
| Stealth Chopper | 1 point | 10 | Attack patrol without the regular radar marker |
| Assault Drone | 1 point | 10 | Steer a ground unit with a burst-limited gun |
| Chopper Gunner | 1 point | 11 | Native helicopter gunner seat |
| Attack Dogs | 1 point | 11 | A pack searches connected lanes and pursues visible opponents |
| AC-130 | 1 point | 12 | Native gunship |
| Pave Low | 1 point | 12 | Native armored helicopter |
| Gunship | 1 point | 13 | Pilot an armed helicopter with cannon and eight rockets |
| Juggernaut | 1 point | 15 | Delivered armor, M240, USP, slower movement |
| Osprey Gunner | 1 point | 17 | IW4x Chopper Gunner and up to four supply crates |
| Swarm | 1 point | 18 | A wave of twelve independently guided drones |
| Tactical Nuke | 1 point | 25 | Native countdown and match-ending strike |

| Support | Unlock | Points | IW4x implementation |
| --- | ---: | ---: | --- |
| UAV | Level 4 | 4 | Native radar sweep |
| Counter-UAV | 1 point | 5 | Native radar jammer |
| Ballistic Vests | Level 4 | 5 | One vest per friendly player per crate |
| Airdrop Trap | 1 point | 5 | Explodes after an opponent attempts to claim it |
| Guardian | 1 point | 7 | Directional heat and disorientation with line-of-sight checks |
| Emergency Airdrop | 1 point | 8 | Four native crates on one marker |
| SAM Turret | Level 4 | 8 | Launches Stingers at hostile aerial targets |
| Mortar Team | 1 point | 8 | Choose three points for three waves of indirect fire |
| Recon Drone | 1 point | 10 | Mark an exposed enemy and briefly disrupt the target |
| Advanced UAV | 1 point | 12 | Native UAV plus short-lived contacts with headings |
| Remote Sentry | 1 point | 12 | Aim and fire a stationary gun |
| Stealth Bomber | 1 point | 14 | Native stealth airstrike |
| EMP | 1 point | 18 | Native disruption |
| Escort Airdrop | 1 point | 18 | Guarded drop with up to five supply crates |
| Recon Juggernaut | 1 point | 18 | Delivered armor, riot shield, USP and local sweeps |
| M.O.A.B. | 1 point | 25 | Enemy blast and EMP without ending the match |

## Specialist

| Selectable at | Extra perks |
| ---: | --- |
| 4 | Sleight of Hand, Marathon, Lightweight, Steady Aim, Stopping Power, Commando |
| 13 | Scavenger |
| 25 | Cold-Blooded |
| 29 | Ninja |
| 37 | SitRep |
| 39 | Recon |
| 73 | Marksman |

Recon reports the last impact position of an enemy hit by qualifying
explosive splash for 3.5 seconds. The marker stays at that position as the
enemy moves. Marksman helps identify a distant player in the sights while
aiming. It checks a narrow angle, range, visibility and smoke. Cold-Blooded
counters both. Bots must still acquire the target. An eight-point Specialist
Bonus grants the remaining supported passives for the current life only.

## Controlling a reward

Use **Fire** to shoot, detonate the RC-XD or split a Hellstorm. Aim with
the normal look controls. Use **Forward / Back** for mobile devices and
**Left / Right** to strafe in the Dragonfire. The Gunship also has a rocket
trigger on the normal aim button. Aim down at terrain with the Reaper.
**Melee** exits remote control. The operator stays vulnerable. Destruction,
death, EMP, expiry and match end release control.

Napalm Strike uses the directional tactical map. Mortar Team asks for three
positions. Cancelling targeting preserves the unused reward. A Guardian
requires open, level ground and covers only its forward arc. Death Machine
and War Machine are issued temporarily. Their ammunition belongs to the
reward. The game removes the issued weapon when it runs dry. If the player
was still holding it, the previous weapon returns to hand.

These are IW4x implementations. Osprey Gunner uses the native Chopper Gunner
seat with additional supply drops. The armor kits adjust equipment,
protection and mobility. Standalone MW3 tiltrotor, heavy soldier, cockpit
and voice assets are absent. See [field assets](Field_assets.md) for the
custom models, mounted references, controller clips and sound coverage.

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

All eligible bots use a package when the mode allows streaks. The default draw
is 40% Support, 22% Specialist and 38% Assault. With perks disabled, that
Specialist share goes to Assault. These are probabilities. The occasional
high-skill nuke specialist can take Harrier Strike, Chopper Gunner or AC-130
and Tactical Nuke as an Assault set when level and server rules permit.
Bot selections respect level and high-end reward restrictions. If a random
choice blocks the third slot, a legal starter trio can complete the package.
Bots check threats and urgent objectives before using additional equipment or seeking cover.
Mobile drones can use the current waypoint graph. A visible enemy device can
be targeted without abandoning a critical objective.

| Server variable | Default | Effect |
| --- | ---: | --- |
| `bw_arsenal` | 1 | In-match menu and weapon overlays |
| `bw_arsenal_hints` | 0 | Show the optional shortcut reminder after spawning |
| `bw_weapon_profiles` | 1 | Register and issue the additional weapon profiles |
| `bw_save_classes` | 1 | Store private class choices, player packages, reward purchases and primary headshot counts on the server |
| `bots_weapon_profile_chance` | 32 | Percentage chance for an eligible class using a compatible platform |
| `bw_pointstreaks` | 1 | Enable package rules when the mode allows streaks |
| `bots_pointstreak_chance` | 100 | Percentage of regular bots drawn from the team mix. Remaining bots choose Assault. Initial weights are 50% Assault, 32% Support and 18% Specialist. Each additional bot favors less represented packages. Specialist requires perks. |
| `bots_loadout_iw4x` | 1 | Include the additional IW4x weapons in bot role pools |

Set startup variables before loading the map. Disable both menu and packages
and the additional role weapons to return to the previous loadout behavior.
Disabling a server feature limits what it accepts. The client-side lobby
is a static catalogue and cannot predict every server's restrictions.
For private installation, backups, rollback and test switches see the
[validation guide](../tools/validation/README.md).

## Manual actions and the next trigger pull

The bot records a pump, bolt or lever cycle when IW4 reports
`weapon_fired`. It waits for the current gun to complete its movement,
then leaves a short interval for grip recovery. That interval varies with
skill. The bot must still aim and decide to fire again. Repeated requests
during the stroke do not produce extra trigger edges, fresh peeks or longer
breaks from the scope. A silencer still suppresses the audible cue.

The original SPAS-12, Intervention, M40A3 and Model 1887 have their own
measured intervals. The eleven new manual actions use their individual
fire and rechamber timings even when they share the first token of the IW4
weapon name. Paired 1887s fire and cycle together. A pistol drawn after a
manually cycled gun gets its own raise time. Changing weapons discards the
previous action and any queued voluntary reload.

With rounds in reserve, the bot gives its next shot a chance to start
before topping up. Releasing the target still allows reloading. Empty
weapons keep the native reload path. These rules affect bot actions only.
Damage, magazine capacity, player input and weapon definitions are unchanged.

[Timing results](validation/bot_actions.json) include direct fire requests,
both hands in dual wield, two skill settings for sidearm changes, three
skill settings for repeated fire, and the separate release map check.
