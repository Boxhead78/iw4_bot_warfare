# Multiplayer weapon coverage

[Every reference weapon, menu selection and unlock level](validation/weapon_coverage.csv)
is listed once per game. The unit is a primary or secondary selection in the
original multiplayer class editor. Counts include shields, launchers, special
weapons and the Peacekeeper DLC. Equipment slots, perks, cosmetic variants,
empty-slot melee, campaign and Zombies weapons are outside the count.

| Original game | Selections | Mounted | Authored | Optional | Related | Open |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Call of Duty 4](https://www.supercheats.com/guides/call-of-duty-4/multiplayer.shtml) | 26 | 13 | 13 | 0 | 0 | 0 |
| [Black Ops](https://www.videogamesblogger.com/2010/11/09/call-of-duty-black-ops-weapons-guide-xbox-360-ps3-pc-wii.htm) | 42 | 8 | 29 | 5 | 0 | 0 |
| [Black Ops II](https://www.supercheats.com/guides/call-of-duty-black-ops-2/multiplayer-weapons-and-equipment) with [specials](https://gamesbeat.com/call-of-duty-black-ops-ii-multiplayer-unlock-guide/) and [Revolution](https://store.steampowered.com/app/219097/Call_of_Duty_Black_Ops_II__Revolution/) | 39 | 2 | 32 | 5 | 0 | 0 |
| [Modern Warfare 3 (2011)](https://www.cheapassgamer.com/threads/call-of-duty-modern-warfare-3-july-elite-dlc-out-now-terminal-free-for-everyone.260737/page-13) | 50 | 20 | 27 | 3 | 0 | 0 |
| **Total** | **157** | **43** | **101** | **13** | **0** | **0** |

The hand sets described here are the base IW4 configuration. The complete
[private handling build](Field_assets.md#transferred-actions-and-multiplayer-sound)
retargets actions from supplied material for 39 MW1 and BO1 profiles and
53 MW3 and BO2 profiles. See [the per-weapon checks](validation/weapon_transfer.csv)
for the actions, sound coverage and limitations of the latter group.

The platform names below identify the base hand animations and challenge
thresholds. See [independent weapon challenges](Arsenal.md#independent-weapon-challenges)
for the progress rules. For example, MP44 kills advance the MP44 record.
The FAL record stays unchanged.

**Mounted** means a corresponding weapon is already available through IW4x.
**Authored** means a new set of local and world models with its own artwork
and handling. The M1911 uses the USP set. The G3 and MP44 use the FAL set.
The G36C uses the M4A1 set in both of its reference groups.
The Skorpion uses the MP5K set and occupies one SMG slot across MW1,
Black Ops and MW3. MW3 classifies it as a machine pistol. The Black Ops II
Skorpion EVO is a separate weapon.
The M60E4 uses the RPD set and the M249 SAW uses the M240 set.
The M60E4 is shared by MW1 and MW3. Black Ops has a separate M60 entry.
The W1200, Stakeout and Remington 870 MCS use the SPAS-12 set. The R700
uses M40A3 hands, a fixed scope and Intervention attachment thresholds.
The L96A1 and L118A use the Intervention set with a detachable magazine.
The [additional SMGs](Arsenal.md#additional-smgs) use Mini-Uzi, MP5K,
P90 and TAR-21 hand animations. Their silhouettes, sights and magazines
are separate from the mounted weapons. The Chicom CQB uses MP5K
thresholds. Each of the twelve weapons has one Expert record.
The [additional sidearms](Arsenal.md#additional-handguns-and-machine-pistols)
use the USP, M9, .44 Magnum, M93 Raffica and G18 sets. The Five-seven
serves both Black Ops II and MW3. All twelve occupy a secondary slot
without camouflage. The MP412 uses a swing-out cylinder.
The [additional assault rifles](Arsenal.md#additional-assault-rifles)
use six hand sets. Each has its own body, sights and Expert record.
The G11 has a top magazine and the AN-94 uses a reduced initial kick
at a constant rate of fire.
The [eight additional sniper rifles](Arsenal.md#additional-sniper-rifles)
use four hand sets, independent magazines and a mounted scope overlay.
The [eleven light machine guns](Arsenal.md#light-machine-guns) use five
belt feeds and six detachable magazines.
The [seven additional shotguns](Arsenal.md#additional-shotguns) include
three shell-fed bullpups, an over/under and three removable magazines.
The MP5 uses one full-size model for MW1 and MW3. The MP9, SCAR-L
and 30-round SCAR-H also have separate geometry. The MP9 uses the TMP
set. Both additional SCAR variants use the SCAR-H set.

**Optional** entries need a matching private package on both client and
server. The public source alone offers none of those 13 designs.
**Related** means a different member of the family is playable. **Open**
means the selection is absent even with the package. This inventory tracks
selection coverage. Review of the art, audio, handling and animation remains
separate.

The table counts a weapon again when it appears in another game. The
four reference groups cover 133 distinct base options across 159 positions.
The private package adds 11 unlocks and two alternate designs for 144
weapon choices and 146 class identifiers in total. The
[editor](Arsenal.md) puts choices in their regular weapon categories and
avoids repeating an existing weapon once per title. Multiple options can
refer to the same entry in the table. The MW1 group also includes the RPG-7,
which originally occupied a perk slot, and the BO2 group includes the M93
Raffica. The Raffica does not fill the B23R entry.
Both additional rows use `extra` and an empty reference in the CSV. They
are excluded from the 157 reference selections above.

The level columns give the configured **IW4x** weapon thresholds. A weapon with
level 1 still requires a usable class slot to edit. Each weapon keeps its
challenge requirements, compatible attachments and perk restrictions. An
empty option has no announced unlock. The level test submits each weapon
before its threshold where possible, at the threshold and after a rank reset.

## Optional launchers, special weapons and shield

* **Black Ops** adds the M72 LAW, China Lake, Ballistic Knife, Strela-3 and
  single-shot Crossbow.
* **Black Ops II** adds the Assault Shield, Repeating Crossbow and FHJ-18 AA.
* **MW3** adds the SMAW, M320 GLM and XM25. The XM25 range control uses
  the existing Use input while aiming.

The extra shield has its own model, class card and collision geometry.
The MW2 Riot Shield remains available. Without the package the original
category still equips that shield directly. The repeating and single-shot
crossbows have different capacities and separate progress.

SMAW and Ballistic Knife each occupy one row in the regular weapon list.
Selecting the row equips the weapon immediately. With the full package,
a fresh selection uses the MW3 SMAW or the Black Ops II Ballistic Knife.
The first available body is used if a package omits the preferred one.
A saved class keeps its equipped body on inspection and reselection.
Both bodies of a weapon share one unlock level and one challenge record.
Their distinct identifiers still resolve to their own art and handling.
Neither the selector nor the pickup name includes a game title.

The M14 in MW1 and Black Ops shares one level 39 selection. The MW1 M21
at level 61, the mounted M21 EBR at 72 and the MW3 MK14 at 92 are separate
weapons. The MP7 uses one selection for both BO2 and MW3.
The Uzi, M4 Carbine and M16 now have separate selections. The Commando,
FAMAS Auto, AUG, Vector K10, FAL OSW, MTAR and ACR 6.8 use independent
geometry while keeping saved class keys. The FAL OSW uses the automatic
setup. Class availability does not establish a visual match.

## Adding assets

A complete addition needs a usable view model, a world model, correct hands
and attachment tags, matching reload and sight animations, materials, audio
and HUD art. Keep locally supplied game content out of the public tree.
Record the source and permitted use for any third-party pack. Check both IW4x
builds for asset availability, menu presentation, recoil and timing, rank and
challenge behavior, bot selection, and remote clients across a map change.
The [test guide](../tools/validation/README.md) lists the available probes.
