# Local strike announcements

The server transmits a single non-positional cue for each eligible recipient.
The matching client resolves the cue using the listener's team and local audio
language. Stock streaks keep their own dialogue. No speech file is transmitted
to the server or packaged in the script IWD.

## Integration

Use the repository's private IW4x r5562 source build, pinned to
`269806c267a97e4cf45728ab478a4d39e63f0f44`. Run the usual
`tools/iw4x_inventory.py` preparation first, including its clean checkout
check. Apply `tools/radio_client.py` once after that step and before compiling
the private x64 client. The second step accepts only the expected upstream
`src/Components/Modules/AssetHandler.cpp`. If it has already been modified,
review the change against the shared build first. Preserve any other asset
handlers. The local radio bindings use the project's zlib dependency.

Use the following commands in PowerShell with the private source tree, clean
base IWD, new output file and input archives supplied by the integrator.

```powershell
py -3 -B tools/radio_client.py $clientSource
py -3 -B tools/build.py $outputIwd --base $baseIwd
py -3 -B tools/radio_bank.py verify $germanArchive --locale de
py -3 -B tools/radio_bank.py verify $englishArchive --locale en
py -3 -B -m unittest discover -s tools/validation -p test_radio_bank.py
py -3 -B -m unittest discover -s tools/validation -p test_strikes.py
```

Coordinate the updated private client and the matching `mods/mp_bots`
scripts on both ends. Include both timing tables in the server build. A
stock client does not resolve these new aliases. A compatible private client
is required for audible playback. The server requires no audio archive.
Keep the existing production `mod.ff` build and spatial sound banks separate.
The old `bw_radio_*` entries remain in the legacy asset manifest for build
compatibility. The new event path never plays them.

Only after testing and authorization, unpack the verified local archive for
the active audio language into the **client root**. The resulting paths are
`userraw/sound/bw_dispatch/de/<recording>.wav` and
`userraw/sound/bw_dispatch/en/<recording>.wav`. Both locales may coexist. Start
the client from its own game directory and restart it after changing files.
A missing, invalid or unsupported local language is silent. There is no
fallback language. Resolved samples and silence are cached by locale and
event for the life of the process. Do not mount another copy of this path
through a competing asset provider.

No audio, derived material, game binaries, private packages or instrumentation
belong in this repository. Do not deploy the isolated lab DLL or test script
archives. Rebuild the deployment artifacts from the approved integrated source.

## Routing

| Recorded group | Listener prefixes | Files per locale |
| --- | --- | ---: |
| MW2 | us, ns, uk, ab, pg, ru | 138 |
| MW2 on IW3 maps | iw3_us, iw3_ab, iw3_uk, iw3_ru | Reuse the MW2 files |
| MW3 on IW5 maps | iw5_us, iw5_uk, iw5_ru, iw5_ic, iw5_pc, iw5_af, iw5_fr | 330 |

Each locale routes 1,118 events to 468 local recordings. The recorded
voices come from the original listening factions. There is no generated
speech. When no exact call exists, use a related stock category or a
generic call from that same speaker. Each bank contains 416 complete
stock recordings, 39 single excerpts and 13 edited warnings. Some names,
including the exact reward type, are only provided by the HUD. The
function `radio_bank.recording()` declares every permitted reuse. Keep
the team, language and event separate even for generic warnings.

Each faction has 30 ready, 30 friendly and 26 hostile cues per locale. IMS, Stealth Chopper, Airdrop Trap and Ballistic Vests have no hostile
cue. Only the owner hears readiness. The accepted use path selects the
friendly or hostile line for each live human listener. In free-for-all the
owner is the only friendly listener. The Osprey carries an explicit marker
on its temporary native gunner slot, including during queue restoration.
Native Chopper Gunner rewards retain native dialogue.

`bw_call_<role>_1mc_<event>_<reward>` selects the stream. The local mix
profile comes from the same listening team's native `achieve_apache`,
`use_apache` or `enemy_apache` alias, including channel 35, pitch,
speaker routing, mixer group, flags and gain. This also applies to IW3
listeners who reuse MW2 recordings. English and German map to the active
IW4x language enum. Some unmodified IW5 dialogue in a German IW4x client
is English. The separate German IW5 bank covers only the new events.

## Timing and maintenance

The server waits for the longer of the two translations per event, rounded
up from sample counts. The local client plays its own clip to EOF. Start
deadlines discard stale pending calls. One pending line per listener is
retained, with priority for urgent warnings. Native dialogue and queued
objectives take precedence at the next free slot. Team, life and round
transitions invalidate calls. The table `tools/radio_native.csv` extends the
stock three-second guard for known longer local variants.

The private input directory must contain exactly the indexed mono, signed
16-bit PCM WAV files at 22,050 Hz in `de` and `en`. Use a new private
directory outside the repository for each output. The commands below rebuild
an index for review and package a bank matching the **checked-in** index.

```powershell
py -3 -B tools/radio_bank.py index $privateInputs --output $candidateIndex
py -3 -B tools/radio_bank.py pack $privateInputs --locale de --output $newGermanArchive
py -3 -B tools/radio_bank.py pack $privateInputs --locale en --output $newEnglishArchive
```

Review recording provenance, pronunciation, event and language before accepting
a new index. Frame counts and CRC32 detect accidental file mismatches. They
cannot determine the words spoken or authenticate the source. When changing a
recording, rebuild the index, both timing tables, the private client and the
affected archives together. When changing a mounted voice pack or team zone,
check the extended native timings and all variants against the new assets.

In an isolated session verify both map sides, different languages on one
server, free-for-all, aborted and confirmed activations, hidden streaks, both
orders of the gunner stack, competing objective dialogue, death, spectating,
reconnecting and a map transition. Check mixer traces and process recordings
independently. Listen to quiet comparisons and combat at identical settings.
Use a pointer-free test build on a restricted noninteractive desktop. Keep
the normal client, profiles and installed game data untouched during tests.
