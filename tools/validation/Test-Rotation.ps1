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
    'userraw\bw_maps.csv', 'userraw\bw_settings.cfg', 'userraw\bw_rotation.cfg')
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
$covered = @{}
$opened = @{}
$maxLength = 0
$minPairs = 1000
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
    if (($parts -join ' ') -cne $candidate.Rotation -or $candidate.Rotation.Length -gt 800 -or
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
