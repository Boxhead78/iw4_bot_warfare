# Combat reward checks

This record distinguishes receiving an item, calling it and observing its
effect. The first isolated LAN pass covered all 46 selectable reward
slots. Assault and Support have separate UAV entries. Specialist grants
perks and has its own point and reset checks. An activation alone does
not establish correct damage, presentation or balance.

* Every entry below was issued and activated at least once. Tests
  included controlled temporary awards to reach rare actions. For native
  streaks the audit checks the real hardpoint callback. For scripted streaks
  it checks the deployment event.
* **Earned** records a later reward during combat outside the scripted
  grant for that bot and item. **Used in combat** includes controlled
  grants if the AI subsequently selected the item while fighting.
  The two columns can refer to different rounds. A dash means no
  qualifying observation in this sample.
* Kill totals describe a particular trial. Frozen targets, compact maps
  and elevated skills can make those numbers very different from normal
  play. These observations cannot establish overall frequency.
* Server observations are separate from client reviews. Unless noted,
  map icons, perspective, animation, faction audio, countermeasures,
  interruptions and clean exit remain open for individual review.
  No recordings, profiles, test DLLs or extracted game files are included.

## Assault

| Reward | Points | Earned | Used in combat | Observation or specific follow-up |
| --- | ---: | --- | --- | --- |
| RC-XD | 3 | yes | yes | Forward movement, manual detonation at 63 units, enemy kill, return to the FAMAS and complete round replay on Rust. Obstacles and audio need review. |
| UAV | 3 | yes | yes | Native UAV call accepted. Check sweep, cancellation and blind targets. |
| Care Package | 4 | yes | yes | Native drop marker accepted. Check crate, theft and award. |
| Hunter Killer | 4 | yes | yes | One impact during bot combat. In a separate controlled trial its owner received an artillery kill. |
| I.M.S. | 5 | yes | yes | Equipment placed and sentry damage credited in a controlled trial. |
| Napalm Strike | 5 | yes | yes | Eleven impacts in a controlled trial and ten on Rust in bot combat. Verify persistent fire and attribution. |
| Predator Missile | 5 | yes | yes | Stock remote missile activated. Seven enemy kills in a staged attack. |
| Sentry Gun | 5 | yes | yes | Sentry delivery activated. Verify retrieval, placement and fire. |
| Hellstorm Missile | 6 | yes | yes | Direct fireball and six traced impacts reviewed on Carrier. See [guided trials](Guided.md). |
| Precision Airstrike | 6 | yes | yes | Six enemy artillery kills in the isolated airstrike trial. |
| Harrier Strike | 7 | yes | yes | Seven strike kills and five gun kills during the control run. |
| Attack Helicopter | 7 | yes | yes | Cannon kill and point credit confirmed. |
| Valkyrie Rockets | 7 | yes | yes | Two impacts and release on Matmata. Automatic second launch needs correction. |
| Death Machine | 8 | - | yes | Held fire consumed all 150 rounds. Enemy kill and original weapon return verified. |
| Dragonfire | 8 | - | yes | Forward flight, manual fire, one rifle target killed and safe return to the FAMAS. Also launched during a bot match. |
| AH-6 Overwatch | 9 | yes | yes | Six bursts, three cannon kills and departure. |
| Reaper | 9 | - | yes | Five confirmed kills within the active session on Carrier. |
| Strafe Run | 9 | - | - | Arrival and departure seen in server audit. Check strafing runs. |
| War Machine | 9 | - | yes | Six rounds plus six in reserve. Direct hit, splash kill, reload and return verified. |
| Assault Drone | 10 | - | yes | Moved over the ground and fired on command. Target at 164 units died. Release restored the original rifle. Check tracks and collision. |
| Stealth Chopper | 10 | - | - | Sixteen bursts, eight kills and departure. Review radar visibility. |
| Chopper Gunner | 11 | - | yes | Forty-eight mounted gun kills on Rust in a high-skill stress case. |
| Attack Dogs | 11 | - | yes | Ten bite events in a 16-bot match after a controlled grant. Check paths, counterplay, presentation and exit. |
| AC-130 | 12 | - | yes | One 105 mm and two kills each with 25 mm and 40 mm on Bog. |
| Pave Low | 12 | - | - | Sixteen aircraft gun kills. SAM encounter measured. |
| Gunship | 13 | - | - | Four rocket kills, operator release and departure. |
| Juggernaut | 15 | - | yes | Armor, weapon and health observed. Check world gear. |
| Osprey Gunner | 17 | - | yes | Three cargo awards and 30 turret kills on Rust. Review body and contact. |
| Swarm | 18 | - | yes | Twelve impacts in bot combat. Also twelve impacts and thirteen kills in a staged formation. |
| Tactical Nuke | 25 | - | - | Twelve deaths on a 6v6 server, both teams included, match ended. |

## Support

| Reward | Points | Earned | Used in combat | Observation or specific follow-up |
| --- | ---: | --- | --- | --- |
| UAV | 4 | yes | yes | Support UAV called through its own slot. Verify team radar. |
| Counter-UAV | 5 | yes | yes | Stock call accepted. Confirm hostile-only interference. |
| Airdrop Trap | 5 | yes | yes | Deployed in combat. Check enemy pickup, blast and friendly handling. |
| Ballistic Vests | 5 | yes | yes | Pickup and extra protection observed. Test multiple teammates. |
| Guardian | 7 | yes | yes | Deployment in combat. Check aim cone, obstruction and damage. |
| Emergency Airdrop | 8 | yes | yes | Four separate deliveries and four landings verified. |
| Mortar Team | 8 | yes | yes | Nine impacts from one call in both a controlled run and a bot match. |
| SAM Turret | 8 | yes | yes | Two intercepts and two tracked takedowns in the anti-air fixture. |
| Recon Drone | 10 | yes | yes | The pilot received a red confirmation on a successful tag. Cold-Blooded prevented the same hit. An independent bot marked one target. Review the map display. |
| Advanced UAV | 12 | - | - | Activated. Check enemy headings, visibility and countermeasures. |
| Remote Sentry | 12 | yes | yes | Fixed gun achieved a manual kill. Also called via the selected reward entry with a UAV already queued. Rifle restored on exit. |
| Stealth Bomber | 14 | yes | yes | Five credited stealth bomb kills in the controlled attack. |
| EMP | 18 | - | - | Stock call accepted. Verify electronics, recovery and HUD. |
| Escort Airdrop | 18 | - | - | Five deliveries, gunfire, kill and departure recorded. |
| Recon Juggernaut | 18 | - | yes | Recon suit, shield and health verified. Review outward appearance. |
| M.O.A.B. | 25 | - | - | Six enemy deaths in a 6v6 trial. Owner and allies survived and play continued. |

## Bot-selected rewards

Six short Team Deathmatch checks used 16 bots each, moving and fighting,
with no equipment grants. Each pair used the same map, game-time limit
and speed setting. The two samples had different players, ranks and
match outcomes. They show actual choices and usage, not a population
estimate. No reward costs, bot scores or player selections were changed.

| Team mix | Map | Assault | Support | Specialist | Opponent kills | Issued | Used | Perk events |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous | Rust | 6 | 5 | 5 | 112 | 12 | 11 | 16 |
| Previous | Matmata | 5 | 6 | 5 | 110 | 13 | 13 | 11 |
| Previous | Carrier | 2 | 8 | 6 | 94 | 6 | 5 | 18 |
| Revised | Rust | 6 | 4 | 3 | 138 | 13 | 12 | 6 |
| Revised | Matmata | 7 | 7 | 2 | 96 | 7 | 7 | 9 |
| Revised | Carrier | 7 | 5 | 4 | 83 | 8 | 8 | 4 |

Three rank-one players on the revised Rust run had no package. The
first Rust trial ended 14.3 seconds after a bot earned Remote Sentry.
That bot sought cover, followed a drop and had a target in all seven
samples. A Carrier bot earned a vest four seconds before the end and
entered a killcam. The remaining unused reward on the revised Rust run
was a supply drop. Its owner used a Predator and entered three killcams.
All other recorded tickets had a matching action by the same slot.

One bot on Matmata earned Hunter Killer and Valkyrie. The first drone
locked and hit. The pilot recorded two rocket impacts and returned from
the remote session. The current automatic second launch needs a separate
launcher and reload review.
