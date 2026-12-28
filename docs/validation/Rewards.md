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
| RC-XD | 3 | yes | yes | Remote session returned control. Collision and blast still need client review. |
| UAV | 3 | yes | yes | Native UAV call accepted. Check sweep, cancellation and blind targets. |
| Care Package | 4 | yes | yes | Native drop marker accepted. Check crate, theft and award. |
| Hunter Killer | 4 | yes | yes | Impact and artillery kill by its owner in a controlled trial. |
| I.M.S. | 5 | yes | yes | Equipment placed and sentry damage credited in a controlled trial. |
| Napalm Strike | 5 | yes | - | Eleven strike impacts logged. Verify persistent fire and attribution. |
| Predator Missile | 5 | - | - | Stock remote missile activated. Seven enemy kills in a staged attack. |
| Sentry Gun | 5 | - | - | Sentry delivery activated. Verify retrieval, placement and fire. |
| Hellstorm Missile | 6 | - | yes | Direct fireball and six traced impacts reviewed on Carrier. See [guided trials](Guided.md). |
| Precision Airstrike | 6 | yes | yes | Six enemy artillery kills in the isolated airstrike trial. |
| Harrier Strike | 7 | yes | yes | Seven strike kills and five gun kills during the control run. |
| Attack Helicopter | 7 | - | - | Cannon kill and point credit confirmed. |
| Valkyrie Rockets | 7 | yes | yes | Remote session, impact and release confirmed. |
| Death Machine | 8 | - | yes | Held fire consumed all 150 rounds. Enemy kill and original weapon return verified. |
| Dragonfire | 8 | - | yes | Started and released under live fire. Verify guns and targets. |
| AH-6 Overwatch | 9 | yes | yes | Six bursts, three cannon kills and departure. |
| Reaper | 9 | - | yes | Five confirmed kills within the active session on Carrier. |
| Strafe Run | 9 | - | - | Arrival and departure seen in server audit. Check strafing runs. |
| War Machine | 9 | - | yes | Six rounds plus six in reserve. Direct hit, splash kill, reload and return verified. |
| Assault Drone | 10 | - | - | Remote start and return. Test tracks, obstacles, weapon and damage. |
| Stealth Chopper | 10 | - | - | Sixteen bursts, eight kills and departure. Review radar visibility. |
| Chopper Gunner | 11 | - | yes | Forty-eight mounted gun kills on Rust in a high-skill stress case. |
| Attack Dogs | 11 | - | - | Four pack members dispatched. Validate route, bite, counterplay and exit. |
| AC-130 | 12 | - | yes | One 105 mm and two kills each with 25 mm and 40 mm on Bog. |
| Pave Low | 12 | - | - | Sixteen aircraft gun kills. SAM encounter measured. |
| Gunship | 13 | - | - | Four rocket kills, operator release and departure. |
| Juggernaut | 15 | - | yes | Armor, weapon and health observed. Check world gear. |
| Osprey Gunner | 17 | - | yes | Three cargo awards and 30 turret kills on Rust. Review body and contact. |
| Swarm | 18 | - | - | Twelve impacts and thirteen enemy kills in a staged formation. |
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
| Mortar Team | 8 | yes | yes | Nine impacts recorded for a single call. |
| SAM Turret | 8 | yes | yes | Two intercepts and two tracked takedowns in the anti-air fixture. |
| Recon Drone | 10 | yes | yes | Remote session released. Confirm tag visibility and expiry. |
| Advanced UAV | 12 | - | - | Activated. Check enemy headings, visibility and countermeasures. |
| Remote Sentry | 12 | yes | yes | Remote sentry gun kill and control restored. |
| Stealth Bomber | 14 | - | - | Five credited stealth bomb kills in the controlled attack. |
| EMP | 18 | - | - | Stock call accepted. Verify electronics, recovery and HUD. |
| Escort Airdrop | 18 | - | - | Five deliveries, gunfire, kill and departure recorded. |
| Recon Juggernaut | 18 | - | yes | Recon suit, shield and health verified. Review outward appearance. |
| M.O.A.B. | 25 | - | - | Six enemy deaths in a 6v6 trial. Owner and allies survived and play continued. |
