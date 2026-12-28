# Run against a staging installation with the same local game files as the server.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Launcher,
    [ValidateRange(1, 20000)][int]$Iterations = 500,
    [switch]$WithoutNukeMode
)
$ErrorActionPreference = 'Stop'
$entry = (Resolve-Path -LiteralPath $Launcher).Path
$folder = Split-Path -Parent $entry
$tracked = @('userraw\serverbots.cfg', 'mods\mp_bots\bots_names_raw.txt', 'mods\mp_bots\bots.txt',
    'userraw\bw_maps.csv', 'userraw\bw_settings.cfg', 'userraw\bw_rotation.cfg', 'userraw\bw_rotation.pool')
function Get-PreviewFingerprint {
    foreach ($rel in $tracked) {
        $path = Join-Path $folder $rel
        if (Test-Path -LiteralPath $path) { (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash }
        else { 'absent' }
    }
}

$prior = (Get-PreviewFingerprint) -join ','
$firstPlan = . $entry -Preview -DisableGtnw:$WithoutNukeMode
$pool = $eligible
if ($firstPlan.EligibleMaps -ne $pool.Count) { throw 'Preview count mismatch.' }
$knownPorts = @(Import-Csv -LiteralPath (Join-Path $folder 'userraw\bw_maps.csv') |
    Where-Object { $_.Kind -eq 'port' } | ForEach-Object { $_.Map })
$expected = @()
for ($i = 0; $i -lt $firstPlan.Entries.Count; $i++) {
    $priorIndex = ($i + $firstPlan.Entries.Count - 1) % $firstPlan.Entries.Count
    if ($firstPlan.Entries[$i].Map -in $knownPorts) {
        $expected += $firstPlan.Entries[$priorIndex].Map
    }
}
if ((@($firstPlan.BeforeUsermap | Sort-Object) -join ' ') -ne (@($expected | Sort-Object) -join ' ')) {
    throw 'Wrong usermap transitions in launcher preview.'
}
$edgeCases = @('mp_burn_ss', 'mp_shipment', 'mp_shipment_snow', 'mp_creek', 'mp_rust') |
    ForEach-Object { [pscustomobject]@{ Map = $_ } }
$marked = @(Get-UsermapPredecessor -Entries $edgeCases -Ports @{ mp_burn_ss=1; mp_shipment_snow=1; mp_creek=1 })
if (($marked -join ' ') -ne 'mp_shipment mp_shipment_snow mp_rust' -or
    @(Get-UsermapPredecessor -Entries $edgeCases -Ports @{}).Count) {
    throw 'Expected exact port matching, consecutive usermaps and wraparound.'
}
$covered = @{}
$opened = @{}
$maxLength = 0
$minPairs = [int]::MaxValue
for ($index = 0; $index -lt $Iterations; $index++) {
    $candidate = New-MapRotation -Eligible $pool -Map '' -Mode ''
    $parts = @()
    $distinct = @{}
    $lastMode = ''
    $byMode = @{}
    foreach ($pair in $candidate.Entries) {
        $mapId = $pair.Map
        $code = $pair.Mode
        if (!$pool.ContainsKey($mapId) -or $code -notin $pool[$mapId] -or
            ($WithoutNukeMode -and $code -eq 'gtnw')) {
            throw 'Unexpected pair in the default rotation.'
        }
        if ($distinct.ContainsKey($mapId)) { throw "Duplicate map $mapId." }
        if ($lastMode -eq $code -and $pool[$mapId].Count -gt 1) { throw 'Consecutive mode repeated.' }
        $parts += "gametype $code map $mapId"
        $distinct[$mapId] = $true
        $byMode[$code] = $true
        $covered[$mapId] = $true
        $lastMode = $code
    }
    $opened[$candidate.FirstMode] = $true
    if (($parts -join ' ') -cne $candidate.Rotation -or $distinct.Count -ne $pool.Count -or
        $candidate.FirstMap -ne $candidate.Entries[0].Map -or $candidate.FirstMode -ne $candidate.Entries[0].Mode) {
        throw 'Invalid pairing, first mode or rotation length.'
    }
    $maxLength = [Math]::Max($maxLength, $candidate.Rotation.Length)
    $minPairs = [Math]::Min($minPairs, $parts.Count)
}

$possible = @($pool.Values | ForEach-Object { $_ } | Sort-Object -Unique)
foreach ($key in $possible) {
    $start = New-MapRotation -Eligible $pool -Map '' -Mode $key
    if ($start.FirstMode -ne $key -or !$start.Rotation.StartsWith("gametype $key map ")) {
        throw "Failed to select opening mode $key."
    }
}
# Run the real planner and serializer with synthetic identifiers and
# deliberately restricted mode subsets. No fake map goes to IW4x.
foreach ($number in 150, 300, 1001) {
    $fixture = @{}
    $syntheticPorts = @{}
    for ($i = 0; $i -lt $number; ++$i) {
        $key = "mp_fixture_$i"
        $fixture[$key] = if ($i % 3) { @('dm', 'war', 'dom', 'sd') } else { 'ctf' }
        if ($i % 4) { $syntheticPorts[$key] = $true }
    }
    $id = [Guid]::NewGuid().ToString('N')
    $synthetic = New-MapRotation $fixture "mp_fixture_$($number - 1)" ''
    $rows = (New-MapPool $synthetic $syntheticPorts $id).TrimEnd() -split '\r?\n'
    if ($rows[0] -cne "BWP1 $id $number" -or $rows.Count -ne 1 + $number) { throw 'Synthetic map loss.' }
    $distinct = @{}
    foreach ($line in $rows[1..$number]) {
        $values = $line -split ' '
        $key = $values[0]
        if ($distinct.ContainsKey($key) -or !$fixture.ContainsKey($key) -or
            ($values[1] -eq 'port') -ne $syntheticPorts.ContainsKey($key) -or
            $values[2] -notin @($fixture[$key]) -or
            ($values[3..($values.Count - 1)] -join ' ') -cne ($fixture[$key] -join ' ')) {
            throw "Incorrect pool entry for $key."
        }
        $distinct[$key] = $true
    }
}
# Prefix collisions and missing pairs. Even a synthetic partial manifest must be safe.
$small = @{mp_shipment_long=@('war'); mp_shipment=@('sd'); mp_bloc=@('dm'); mp_bloc_sh=@('dom')}
$shortPlan = New-MapRotation -Eligible $small -Map 'mp_shipment' -Mode 'sd'
if ($shortPlan.Entries.Count -ne 4 -or $shortPlan.FirstMode -ne 'sd') { throw 'Prefix collision.' }
$rejected = $false
try { $null = New-MapRotation -Eligible $small -Map 'mp_shipment' -Mode 'war' }
catch { $rejected = $true }
if (!$rejected) { throw 'Invalid opening pair accepted.' }
if ($prior -ne ((Get-PreviewFingerprint) -join ',')) { throw 'Preview changed local files.' }
[pscustomobject]@{
    Runtime = $PSVersionTable.PSVersion.ToString()
    Trials = $Iterations
    Available = $pool.Count
    AvailableModes = $possible.Count
    Covered = $covered.Count
    OpeningModes = $opened.Count
    MinimumPairs = $minPairs
    MaximumLength = $maxLength
} | ConvertTo-Json -Compress
