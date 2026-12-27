# Progression in mp_bots

Both IW4x installations use the same local progression tables. Load the mod
when editing classes in the lobby. XP stays in the normal profile for that mod.
The installer does not convert or reset saves. Prestige remains optional.

| XP | Level | Next step |
| ---: | ---: | --- |
| 2,434,700 | 70 | Earn 81,300 XP to reach 71 |
| 2,516,000 | 71 | The previous full bar now starts this level |
| 5,526,200 | 100 | Earn 126,300 XP to fill the final bar |
| 5,652,500 | 100 | Prestige is available below prestige 10 |

All 70 original minimum XP thresholds are unchanged. Each new bar needs
1,500 XP more than the previous one. The 21 regular ranks now have four or
five grades each, with Commander reserved for level 100. Existing XP can
therefore show a different rank name and insignia. The ten prestige tiers
still use their own insignia.

## Weapons

The twelve original starters remain available. Create a Class still opens
at level 4. Every even level from 6 through 100 unlocks another base weapon
or handling variant. In between, level 9 adds the M1911 .45 at 23,600 XP.
Level 15 adds the L118A at 73,700 XP. Level 21 adds the G36C at 159,500 XP.
Level 23 adds the Stakeout at 196,100 XP. Level 39 adds the Skorpion at
641,900 XP. Level 45 adds the G3 at 886,700 XP. Level 47 adds the Remington 870 MCS
at 977,900 XP and level 55 the L96A1 at 1,395,200 XP. The M60E4 unlocks
at level 61 with 1,770,500 XP. Level 67 adds the W1200 at 2,199,800 XP.
The M249 SAW follows at level 79 with 3,220,400 XP. Level 87 adds the R700
at 4,020,800 XP. Level 97 adds the MP44 at 5,156,300 XP.
A variant always follows its base weapon. The shield
stays available through the normal class rules.

The [twelve additional SMGs](Arsenal.md#additional-smgs) unlock between
11 and 93. Some levels also award a killstreak point. Getting a weapon
does not spend that point. Each of the twelve has an independent set of
headshot challenges.

The [additional sidearms](Arsenal.md#additional-handguns-and-machine-pistols)
unlock between levels 5 and 85. The first is the ASP at 6,200 XP and the
last is the Executioner at 3,811,700 XP. They use the normal secondary
slot with fixed finishes.

The [additional assault rifles](Arsenal.md#additional-assault-rifles)
start with the M27 at level 7 and end with the G11 at level 99.
The SWAT-556 shares level 53 with the B23R. Each has a separate unlock
notice. Earning either weapon leaves the level's killstreak point intact.

The [eight additional sniper rifles](Arsenal.md#additional-sniper-rifles)
share levels with other weapon categories. They span levels 12 to 96.
Each uses its own headshot counter.

The [eleven light machine guns](Arsenal.md#light-machine-guns) span levels
8 to 94, each with a separate headshot record.

The later schedule can temporarily lock an existing weapon. Weapon-specific
rank gates on attachments and challenges follow the weapon. Challenge progress,
camouflage, perks and prestige challenges keep their existing conditions. The AK-47 Classic becomes available at level 98
and the MW2 AK-47 at 100.

The full [schedule](../tools/career.py) lists the technical identifiers in
release order. The [coverage table](validation/weapon_coverage.csv) maps
the requested game rosters to available choices.

## Killstreak unlocks

Each prestige has one [package balance](Arsenal.md#scoring-and-rewards).
There are 40 grants from level 5 through 99. A purchase costs one point
and applies to all custom classes. The server counts the union of earlier
MW2 purchases and valid package receipts, once per distinct reward. Starter
rewards are free. The local MW2 unlock flags and old token fields remain
intact. The menu presents a single spendable balance. Specialist perks
unlock by level. The score for earning a reward in a match is independent
of these purchases.

## Building locally

Build the shared package with `tools/build.py <output>/bw_arsenal.iwd --menu --iw4x <game-directory>`.
The builder reads the local weapon settings from IW4x and refuses mismatched
or unrecognized schedules. Keep the generated package with the installation.
The repository only contains the generator, tests and original progression rules.

## Verification

The isolated r5510 and r5550 dedicated runs each checked 100 rank rows,
both ends of each XP interval, the cap, ten prestige levels and 66 weapon
references in the earlier test. The [SMG tests](validation/smg.json)
checked 78 choices. The [sidearm tests](validation/sidearms.json) cover
90 choices. The [rifle tests](validation/assault_rifles.json) cover
121 choices on both builds. The 70 original minimum XP values matched the reference run.
The r5550 LAN client checked XP, level, AK-47 Classic, AK-47, Peacekeeper and
the Barracks prestige condition at 2,515,999 / 2,516,000 / 5,526,199 /
5,526,200 / 5,652,500 / 5,652,499 XP. All six sets passed. These were local
tests of a synthetic profile in the game client. Server-side eligibility uses
the server's XP at connection and its subsequent game awards.

On reopening the test game at 5,652,500 XP, the native Barracks panel showed
Commander 100, zero XP remaining and an enabled Prestige Mode. The first
confirmation dialog opened. No prestige reset was performed.
At 5,652,499 XP the same panel showed one XP remaining and a disabled
Prestige Mode.
