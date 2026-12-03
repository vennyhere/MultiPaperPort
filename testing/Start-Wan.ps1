# Dot-source helper for the tests: runs the servers with simulated NA/EU latency on every network link.
#   Master <-> Server1 (35354), Master <-> Server2 (35355), Server1 <-> Server2 (127.0.0.2:25566, 127.0.0.3:25567)
#   and players <-> proxy (25585). The servers announce 127.0.0.2 and 127.0.0.3 (server.address) to each other.
$WanControl = 35399
$WanPlayerPort = 25585
$WanMasterPorts = '35354,35355'
$WanPeerPorts = '25566,25567'

function Set-Wan([int]$Latency, [int]$Jitter) { Invoke-RestMethod "http://127.0.0.1:$WanControl/set?latency=$Latency&jitter=$Jitter" | Out-Null }

function Start-Wan([string]$LogDir) {
    & "$PSScriptRoot\Stop-All.ps1" -Only Server1, Server2 | Out-Host
    $routes = @("127.0.0.1:35354:127.0.0.1:$MasterPort", "127.0.0.1:35355:127.0.0.1:$MasterPort",
        "127.0.0.2:${Server1Port}:127.0.0.1:$Server1Port", "127.0.0.3:${Server2Port}:127.0.0.1:$Server2Port", "127.0.0.1:${WanPlayerPort}:127.0.0.1:$VelocityTestPort")
    $script:WanProcess = Start-Process -FilePath (Get-Command node).Source -WorkingDirectory (Join-Path $PSScriptRoot 'TestHarness') -WindowStyle Hidden -PassThru `
        -ArgumentList (@('latency-proxy.js', $WanControl) + $routes) -RedirectStandardOutput (Join-Path $LogDir 'latency-proxy.log') -RedirectStandardError (Join-Path $LogDir 'latency-proxy.err')
    Start-Sleep -Seconds 2
    $env:MULTIPAPER_MASTER_ADDRESS_SERVER1 = '127.0.0.1:35354'
    $env:MULTIPAPER_MASTER_ADDRESS_SERVER2 = '127.0.0.1:35355'
    $env:MULTIPAPER_PEER_ADDRESS_SERVER1 = '127.0.0.2'
    $env:MULTIPAPER_PEER_ADDRESS_SERVER2 = '127.0.0.3'
    & "$PSScriptRoot\Start-All.ps1" -Only Server1, Server2 | Out-Host
}

function Stop-Wan {
    Remove-Item Env:\MULTIPAPER_MASTER_ADDRESS_SERVER1, Env:\MULTIPAPER_MASTER_ADDRESS_SERVER2, Env:\MULTIPAPER_PEER_ADDRESS_SERVER1, Env:\MULTIPAPER_PEER_ADDRESS_SERVER2 -ErrorAction SilentlyContinue
    if ($script:WanProcess) { Stop-Process -Id $script:WanProcess.Id -Force -ErrorAction SilentlyContinue; $script:WanProcess = $null }
}
