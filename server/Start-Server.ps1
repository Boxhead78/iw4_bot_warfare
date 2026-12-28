# Windows PowerShell 5.1 and PowerShell 7. Start in the dedicated server directory.
[CmdletBinding()]
param(
    [switch]$Preview,
    [switch]$PassThru,
    [switch]$DisableGtnw,
    [string]$FirstMap,
    [string]$FirstMode,
    [switch]$ShowConsole
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot

# A script launched from Explorer otherwise disappears together with its message.
# Never wait for input from a preview, a process owner or a redirected terminal.
function Wait-LaunchMessage {
    if ($PassThru -or $Preview -or $Host.Name -ne 'ConsoleHost' -or
        ![Environment]::UserInteractive -or [Console]::IsInputRedirected -or
        [Environment]::GetCommandLineArgs() -match '^-(?:noni|noninteractive)$') { return }
    try { [void](Read-Host 'Press Enter to close this message') }
    catch { } # Input may be disabled even in a console host.
}

trap {
    if (!$PassThru -and !$Preview) {
        Write-Host "IW4x could not start. $($_.Exception.Message)" -ForegroundColor Red
        Wait-LaunchMessage
    }
    break
}

function Read-LaunchSetting {
    param([string]$Name, [string]$Pattern)
    $found = @($batch | Where-Object { $_ -match "^\s*set\s+$Name\s*=" })
    if ($found.Count -ne 1) { throw "Expected one setting for $Name in the local launcher." }
    $value = ($found[0] -split '=', 2)[1].Trim().Trim('"')
    if ($value -cnotmatch $Pattern) { throw "Invalid value for $Name in the local launcher." }
    return $value
}

function Test-PlayableMap {
    param($Entry)
    $id = $Entry.Map
    if (![IO.File]::Exists((Join-Path $mod "scriptdata\waypoints\$($id)_wp.csv"))) { return $false }
    if ($Entry.Kind -eq 'stock') { return $localZones.ContainsKey($id) }
    $path = Join-Path $root "usermaps\$id"
    foreach ($suffix in '.ff', '_load.ff', '.iwd', '.arena') {
        $file = [IO.FileInfo](Join-Path $path ($id + $suffix))
        if (!$file.Exists -or !$file.Length) { return $false }
    }
    return $true
}

function New-MapRotation {
    param([hashtable]$Eligible, [string]$Map, [string]$Mode)
    $counts = @{}
    $last = ''
    $rotation = [System.Collections.Generic.List[string]]::new()
    $entries = [System.Collections.Generic.List[object]]::new()
    $order = @($Eligible.Keys | Get-Random -Count $Eligible.Count)
    if ($Map -or $Mode) {
        $starter = @($order | Where-Object {
            (!$Map -or $_ -eq $Map) -and (!$Mode -or $Eligible[$_] -contains $Mode)
        })
        if (!$starter.Count) { throw 'The requested opening map or mode is unavailable.' }
        $order = @($starter[0]) + @($order | Where-Object { $_ -ne $starter[0] })
    }

    foreach ($id in $order) {
        $choices = @($Eligible[$id])
        if ($entries.Count -eq 0 -and $Mode) {
            $choices = @($Mode.ToLowerInvariant())
        }
        elseif ($choices.Count -gt 1) {
            $choices = @($choices | Where-Object { $_ -ne $last })
        }
        $minimum = [int]::MaxValue
        $candidates = @()
        foreach ($g in $choices) {
            $count = [int]$counts[$g]
            if ($count -lt $minimum) {
                $candidates = @()
                $minimum = $count
            }
            if ($count -eq $minimum) { $candidates += $g }
        }
        $selected = $candidates[(Get-Random -Minimum 0 -Maximum $candidates.Count)]
        $rotation.Add("gametype $selected map $id")
        $counts[$selected] = $minimum + 1
        $last = $selected
        $entries.Add([pscustomobject]@{ Map = $id; Mode = $selected; Modes = @($Eligible[$id]) })
    }
    if (!$entries.Count) { throw 'No playable map and mode found.' }
    return [pscustomobject]@{
        Rotation = $rotation -join ' '
        Entries = $entries.ToArray()
        EligibleMaps = $Eligible.Count
        FirstMap = $entries[0].Map
        FirstMode = $entries[0].Mode
    }
}

# Keep each map's complete mode allowlist outside the dvar and command buffers.
# The engine rejects incomplete files, stale sessions and unchecked identifiers.
function New-MapPool {
    param([object]$Plan, [hashtable]$Ports, [string]$Ticket)
    $poolRows = [System.Collections.Generic.List[string]]::new()
    if ($Plan.Entries.Count -ne $Plan.EligibleMaps) { throw 'Incomplete map pool.' }
    $poolRows.Add("BWP1 $Ticket $($Plan.Entries.Count)")
    foreach ($pair in $Plan.Entries) {
        $kind = if ($Ports.ContainsKey($pair.Map)) { 'port' } else { 'stock' }
        $poolRows.Add("$($pair.Map) $kind $($pair.Mode) $($pair.Modes -join ' ')")
    }
    return ($poolRows -join [Environment]::NewLine) + [Environment]::NewLine
}

function Write-LocalFile {
    param([string]$Path, [string]$Value, [Text.Encoding]$Encoding)
    $temp = $Path + '.' + [Guid]::NewGuid().ToString('N') + '.tmp'
    try {
        [IO.File]::WriteAllText($temp, $Value, $Encoding)
        if ([IO.File]::Exists($Path)) {
            if ((Get-Item -LiteralPath $Path -Force).Attributes -band [IO.FileAttributes]::ReparsePoint) {
                throw "Refusing to replace a link at $Path"
            }
            # Windows PowerShell otherwise coerces null into an invalid empty backup path.
            [IO.File]::Replace($temp, $Path, [NullString]::Value)
        }
        else { [IO.File]::Move($temp, $Path) }
    }
    finally {
        if ([IO.File]::Exists($temp)) { [IO.File]::Delete($temp) }
    }
}

# Include the wrap from the last entry back to the first. In IW4x sv_nextMap
# can be empty if the next rotation token names a gametype rather than a map.
function Get-UsermapPredecessor {
    param([object[]]$Entries, [hashtable]$Ports)
    for ($i = 0; $i -lt $Entries.Count; $i++) {
        $next = $Entries[($i + 1) % $Entries.Count]
        if ($Ports.ContainsKey($next.Map)) { $Entries[$i].Map }
    }
}

# Treat the original BAT as settings, never execute text parsed from it.
$batch = Get-Content -LiteralPath (Join-Path $root 'DedicatedServerBots.bat')
$gamePort = Read-LaunchSetting 'GamePort' '^[0-9]{1,5}$'
if ([int]$gamePort -lt 1 -or [int]$gamePort -gt 65535) { throw 'Invalid server port.' }
$lan = Read-LaunchSetting 'LANMode' '^[01]$'
$modName = Read-LaunchSetting 'ModFolderName' '^mods[/\\][a-zA-Z0-9_-]+$'
$config = Read-LaunchSetting 'ServerFilename' '^[a-zA-Z0-9_-]+\.cfg$'
$mod = Join-Path $root $modName
$iw4x = Join-Path $root 'iw4x.exe'
$raw = Join-Path $root 'userraw'
$rotationFile = Join-Path $raw 'bw_rotation.cfg'
$poolFile = Join-Path $raw 'bw_rotation.pool'
$sourceNames = Join-Path $mod 'bots_names_raw.txt'
foreach ($file in $iw4x, (Join-Path $raw $config), (Join-Path $raw 'bw_settings.cfg'),
    (Join-Path $mod 'z_svr_bots.iwd'), $sourceNames) {
    if (![IO.File]::Exists($file)) { throw "Missing server file $file" }
}

$modes = @('war', 'dm', 'dom', 'koth', 'sab', 'sd', 'dd', 'arena', 'oneflag', 'ctf', 'gtnw')
$eligible = @{}
$ports = @{}
$seen = @{}
$localZones = @{}
Get-ChildItem -LiteralPath (Join-Path $root 'zone') -Recurse -File -Filter 'mp_*.ff' |
    ForEach-Object { $localZones[$_.BaseName] = $true }
foreach ($row in Import-Csv -LiteralPath (Join-Path $raw 'bw_maps.csv')) {
    if ($row.Map -cnotmatch '^mp_[a-z0-9_]{1,37}$' -or $seen.ContainsKey($row.Map) -or
        $row.Kind -cnotin @('stock', 'port')) {
        throw 'Invalid or duplicate map identifier in bw_maps.csv.'
    }
    $seen[$row.Map] = $true
    $allowed = @($row.Modes.Trim() -split '\s+' | Select-Object -Unique)
    foreach ($g in $allowed) {
        if ($g -cnotin $modes) { throw "Invalid mode for $($row.Map)." }
    }
    if ($DisableGtnw) { $allowed = @($allowed | Where-Object { $_ -ne 'gtnw' }) }
    if ($allowed.Count -and (Test-PlayableMap $row)) {
        $eligible[$row.Map] = $allowed
        if ($row.Kind -eq 'port') { $ports[$row.Map] = $true }
    }
    else { Write-Warning "Skipping unavailable map $($row.Map)." }
}
$plan = New-MapRotation $eligible $FirstMap $FirstMode
$beforePort = @(Get-UsermapPredecessor -Entries $plan.Entries -Ports $ports)
Add-Member -InputObject $plan -NotePropertyName BeforeUsermap -NotePropertyValue $beforePort
if ($Preview) { return $plan }
foreach ($running in Get-Process -Name 'iw4x' -ErrorAction SilentlyContinue) {
    if ($running.Path -ne $iw4x) { continue }
    # Automation must never gain ownership of an existing server.
    if ($PassThru) { throw 'A server is already active in this installation.' }
    Write-Host "IW4x is already running (PID $($running.Id)). No second server was started."
    Write-Host "Local connection on the configured port: connect 127.0.0.1:$gamePort"
    Wait-LaunchMessage
    return
}

# Older engines ignore bwl_pool and would start with an empty rotation.
# Test the two feature identifiers before replacing any session files.
$module = Join-Path $root 'iw4x.dll'
if (![IO.File]::Exists($module)) { throw 'Missing IW4x server module.' }
$features = [Text.Encoding]::ASCII.GetString([IO.File]::ReadAllBytes($module))
if (!$features.Contains('userraw/bw_rotation.pool') -or !$features.Contains('bwl_pool')) {
    throw 'Install the matching IW4x map pool module on the server and client before starting.'
}
$features = $null

# Keep the original random half-sized list and byte encoding, without duplicates.
$encoding = [Text.Encoding]::GetEncoding(28591)
$lines = @([IO.File]::ReadAllLines($sourceNames, $encoding) | Where-Object { $_.Trim() })
$names = @($lines | Sort-Object -Unique)
if (!$names.Count) { throw 'No bot names available.' }
$size = [Math]::Min([int][Math]::Ceiling($lines.Count / 2.0), $names.Count)
$picks = @($names | Get-Random -Count $size)
$ticket = [Guid]::NewGuid().ToString('N')
$poolText = New-MapPool $plan $ports $ticket
$runtime = @(
    '// Generated by Start-Server.ps1 for this session.'
    'set party_enable "0"'
    'set sv_randomMapRotation "0"'
    'set sv_mapRotationCurrent ""'
    'set bots_before_usermap ""'
    'set sv_maprotation ""'
    'set bwl_plan ""'
    'set bwl_pick ""'
    ('set bwl_pool "' + $ticket + '"')
)
Write-LocalFile $poolFile $poolText ([Text.Encoding]::ASCII)
Write-LocalFile $rotationFile (($runtime -join [Environment]::NewLine) + [Environment]::NewLine) ([Text.Encoding]::ASCII)
Write-LocalFile (Join-Path $mod 'bots.txt') (($picks -join [Environment]::NewLine) + [Environment]::NewLine) $encoding
# Both variables must agree before the FIRST map_rotate. Later maps carry their own mode.
$argsList = @('-dedicated', '-console', '+set', 'fs_game', $modName, '+set', 'sv_lanonly', $lan,
    '+set', 'net_port', $gamePort, '+exec', $config, '+exec', 'bw_settings.cfg',
    '+exec', 'bw_rotation.cfg', '+set', 'ui_gametype', $plan.FirstMode,
    '+set', 'g_gametype', $plan.FirstMode, '+map_rotate')
Write-Host "Starting $($plan.FirstMap) in $($plan.FirstMode), $($plan.Entries.Count) maps in the rotation pool."
$style = if ($PassThru -and !$ShowConsole) { 'Hidden' } else { 'Normal' }
$instance = Start-Process -FilePath $iw4x -WorkingDirectory $root -ArgumentList $argsList -WindowStyle $style -PassThru
if ($PassThru) { return $instance }
if ($instance.WaitForExit(3000)) {
    throw "IW4x exited during startup (code $($instance.ExitCode)). Check the server log in $mod."
}
