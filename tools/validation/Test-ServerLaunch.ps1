# Exercise the launcher without a real game process, game files or network access.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Scratch)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$dir = Join-Path (Resolve-Path -LiteralPath $Scratch).Path ('server-window-' + [Guid]::NewGuid().ToString('N'))
$starts = [System.Collections.Generic.List[object]]::new()
$existing = $false
$earlyExit = $false

function Get-Process {
    [CmdletBinding()]
    param([string]$Name)
    if ($Name -ne 'iw4x') { throw 'Unexpected process request' }
    [pscustomobject]@{ Id = 22; Path = 'another\iw4x.exe' }
    if ($existing) { [pscustomobject]@{ Id = 33; Path = (Join-Path $dir 'iw4x.exe') } }
}

function Start-Process {
    param($FilePath, $WorkingDirectory, $ArgumentList, $WindowStyle, [switch]$PassThru)
    if ($WorkingDirectory -ne $dir -or $FilePath -ne (Join-Path $dir 'iw4x.exe') -or !$PassThru -or
        $ArgumentList -notcontains '-dedicated' -or $ArgumentList -notcontains '-console') {
        throw 'Unexpected server arguments'
    }
    $fake = [pscustomobject]@{ Id = 44; Style = $WindowStyle; ExitCode = 5; Exit = $earlyExit }
    $fake | Add-Member -MemberType ScriptMethod -Name WaitForExit -Value { return $this.Exit }
    $starts.Add($fake)
    return $fake
}

function Read-Host { return }
function Confirm-LaunchError {
    param([scriptblock]$Run, [string]$Message)
    try { & $Run }
    catch {
        if ($_.Exception.Message -like $Message) { return }
        throw
    }
    throw "Expected $Message"
}

$folders = 'userraw', 'zone', 'mods', 'mods\mp_bots', 'mods\mp_bots\scriptdata', 'mods\mp_bots\scriptdata\waypoints'
$fixtures = 'zone\mp_rust.ff', 'iw4x.exe', 'iw4x.dll', 'userraw\server.cfg', 'userraw\bw_settings.cfg',
    'mods\mp_bots\z_svr_bots.iwd', 'mods\mp_bots\bots_names_raw.txt', 'mods\mp_bots\scriptdata\waypoints\mp_rust_wp.csv'
[void](New-Item -ItemType Directory -Path $dir)
try {
    foreach ($rel in $folders) {
        [void][IO.Directory]::CreateDirectory((Join-Path $dir $rel))
    }
    $launch = Join-Path $dir 'Start-Server.ps1'
    Copy-Item -LiteralPath (Join-Path $PSScriptRoot '..\..\server\Start-Server.ps1') -Destination $launch
    foreach ($rel in $fixtures) {
        [IO.File]::WriteAllText((Join-Path $dir $rel), 'Test')
    }
    [IO.File]::WriteAllLines((Join-Path $dir 'DedicatedServerBots.bat'), [string[]]@(
        'set GamePort=29923', 'set LANMode=1', 'set ModFolderName=mods/mp_bots', 'set ServerFilename=server.cfg'))
    [IO.File]::WriteAllLines((Join-Path $dir 'userraw\bw_maps.csv'), [string[]]@('Map,Kind,Modes', 'mp_rust,stock,war'))
    if ((& $launch -Preview).FirstMap -ne 'mp_rust' -or $starts.Count) { throw 'Preview changed' }
    Confirm-LaunchError { & $launch -PassThru } '*map pool module*'
    if ($starts.Count -or (Test-Path -LiteralPath (Join-Path $dir 'userraw\bw_rotation.cfg'))) {
        throw 'An incompatible module changed the session.'
    }
    [IO.File]::WriteAllText((Join-Path $dir 'iw4x.dll'), 'userraw/bw_rotation.pool bwl_pool')
    & $launch
    if ($starts.Count -ne 1 -or $starts[0].Style -ne 'Normal') { throw 'Missing console' }
    if ((& $launch -PassThru).Style -ne 'Hidden') { throw 'Unattended startup changed' }
    if ((& $launch -PassThru -ShowConsole).Style -ne 'Normal') { throw 'Explicit console missing' }
    $existing = $true
    $rotation = Join-Path $dir 'userraw\bw_rotation.cfg'
    $poolPath = Join-Path $dir 'userraw\bw_rotation.pool'
    $plan = [IO.File]::ReadAllLines($poolPath)
    if ([IO.File]::ReadAllLines($rotation) -cnotcontains 'set party_enable "0"' -or
        $plan.Count -ne 2 -or $plan[1] -cne 'mp_rust stock war war' -or
        $plan[0] -cnotmatch '^BWP1 ([0-9a-f]{32}) 1$' -or
        [IO.File]::ReadAllLines($rotation) -cnotcontains ('set bwl_pool "' + $Matches[1] + '"')) {
        throw 'Session header mismatch'
    }
    $previous = (Get-FileHash -LiteralPath $poolPath).Hash
    [IO.File]::WriteAllText($rotation, 'Keep')
    $message = (& $launch 6>&1) -join ' '
    if ($message -notmatch 'PID 33' -or $message -notmatch 'connect 127\.0\.0\.1:29923') { throw 'Missing status' }
    Confirm-LaunchError { & $launch -PassThru } '*already active*'
    Confirm-LaunchError { & $launch -ShowConsole -PassThru } '*already active*'
    if ($starts.Count -ne 3 -or [IO.File]::ReadAllText($rotation) -ne 'Keep') { throw 'Duplicate launch' }
    if ((Get-FileHash -LiteralPath $poolPath).Hash -ne $previous) { throw 'Replaced active pool' }
    $existing = $false
    $earlyExit = $true
    Confirm-LaunchError { & $launch 6>$null } '*exited during startup*'
    Confirm-LaunchError { & $launch -Preview -FirstMap mp_missing } '*unavailable*'
    Write-Output 'Launcher checks passed.'
}
finally {
    # Remove only the named fixtures and generated outputs. Fail on any extra files.
    foreach ($rel in ($fixtures + @('DedicatedServerBots.bat', 'Start-Server.ps1', 'userraw\bw_maps.csv',
        'userraw\bw_rotation.cfg', 'userraw\bw_rotation.pool', 'mods\mp_bots\bots.txt'))) {
        [IO.File]::Delete((Join-Path $dir $rel))
    }
    for ($i = $folders.Count - 1; $i -ge 0; $i--) {
        $path = Join-Path $dir $folders[$i]
        if ([IO.Directory]::Exists($path)) { [IO.Directory]::Delete($path) }
    }
    [IO.Directory]::Delete($dir)
}
