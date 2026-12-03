# Starts the MultiPaper test environment: Master, Server1, Server2, then Velocity.
# Each component runs hidden under Run-Component.ps1; logs are in <Component>\console.log and <Component>\logs.
param([string[]]$Only = @(), [int]$TimeoutSeconds = 240)

. "$PSScriptRoot\Env.ps1"
$ErrorActionPreference = 'Stop'

$shell = (Get-Command pwsh -ErrorAction SilentlyContinue).Source
if (-not $shell) { $shell = (Get-Command powershell).Source }

if (-not (Test-Path $Java)) { throw "Java 21 not found at $Java (set MULTIPAPER_JAVA)" }
New-Item -ItemType Directory -Force $RunDir, $ControlDir | Out-Null

$failed = @()
foreach ($name in $AllComponentOrder) {
    if ($Only.Count -gt 0) { if ($Only -notcontains $name) { continue } }
    elseif ($ComponentOrder -notcontains $name) { continue }
    $c = $Components[$name]

    if (Get-ComponentProcess $name) {
        Write-Host "$name is already running (pid $((Get-ComponentProcess $name).Id))"
        continue
    }
    if (Test-PortListening $c.Port) {
        Write-Warning "Port $($c.Port) for $name is in use by a process that is not part of this environment, not starting $name"
        $failed += $name
        continue
    }

    Write-Host "Starting $name on port $($c.Port)..."
    Start-Process -FilePath $shell -WindowStyle Hidden -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', (Join-Path $Root 'Run-Component.ps1'), '-Name', $name) | Out-Null

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    $ready = $false
    $seen = $false
    while ((Get-Date) -lt $deadline) {
        Start-Sleep -Seconds 1
        $proc = Get-ComponentProcess $name
        if ($proc) { $seen = $true }
        elseif ($seen) { break } # started then exited
        if ($proc -and (Test-PortListening $c.Port)) { $ready = $true; break }
    }

    if ($ready) {
        Write-Host "$name is up (pid $((Get-ComponentProcess $name).Id))" -ForegroundColor Green
    } else {
        Write-Warning "$name did not open port $($c.Port) within $TimeoutSeconds s, see $($c.Dir)\console.log"
        $failed += $name
    }
}

if ($failed.Count -gt 0) {
    Write-Warning "Failed to start: $($failed -join ', ')"
    exit 1
}
Write-Host "All components are running." -ForegroundColor Green
