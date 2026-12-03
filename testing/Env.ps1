# Shared settings for the MultiPaper 1.21.11 test environment.
# Dot-source this file: . "$PSScriptRoot\Env.ps1"

$Root = $PSScriptRoot
$ControlDir = Join-Path $Root '.control'
$RunDir = Join-Path $Root '.run'

# Java 21 is required by Minecraft 1.21.11. Override with $env:MULTIPAPER_JAVA if needed.
$Java = if ($env:MULTIPAPER_JAVA) { $env:MULTIPAPER_JAVA } else { 'C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot\bin\java.exe' }

$MasterPort = 35353
$Server1Port = 25566
$Server2Port = 25567
$VelocityPort = 25565
# Offline-mode proxy used only by Test-All.ps1 so that automated bot clients can join (they have no Mojang account)
$VelocityTestPort = 25575

# The servers normally connect straight to the Master. The tests point them at a latency-simulating proxy with these.
$MasterAddress1 = if ($env:MULTIPAPER_MASTER_ADDRESS_SERVER1) { $env:MULTIPAPER_MASTER_ADDRESS_SERVER1 } else { "127.0.0.1:$MasterPort" }
$MasterAddress2 = if ($env:MULTIPAPER_MASTER_ADDRESS_SERVER2) { $env:MULTIPAPER_MASTER_ADDRESS_SERVER2 } else { "127.0.0.1:$MasterPort" }

# Address the other servers use to reach this one (server.address), also only changed by the tests
$PeerAddress1 = if ($env:MULTIPAPER_PEER_ADDRESS_SERVER1) { $env:MULTIPAPER_PEER_ADDRESS_SERVER1 } else { '127.0.0.1' }
$PeerAddress2 = if ($env:MULTIPAPER_PEER_ADDRESS_SERVER2) { $env:MULTIPAPER_PEER_ADDRESS_SERVER2 } else { '127.0.0.1' }

# Extra JVM arguments for both servers and extra arguments for the Master, only used by the tests (configuration options)
$ExtraServerArgs = if ($env:MULTIPAPER_TEST_JVM) { $env:MULTIPAPER_TEST_JVM -split ' ' } else { @() }
$ExtraMasterArgs = if ($env:MULTIPAPER_TEST_MASTER) { $env:MULTIPAPER_TEST_MASTER -split ' ' } else { @() }

# Start order of the environment. Stop order is the reverse.
$ComponentOrder = @('Master', 'Server1', 'Server2', 'Velocity')
# Everything that Stop-All.ps1 may stop, including test-only components
$AllComponentOrder = @('Master', 'Server1', 'Server2', 'Velocity', 'VelocityTest')

$Components = [ordered]@{
    Master   = @{
        Dir         = Join-Path $Root 'Master'
        Jar         = 'MultiPaper-Master-1.21.11.jar'
        JvmArgs     = @('-Xms256M', '-Xmx1G')
        AppArgs     = @("127.0.0.1:$MasterPort") + $ExtraMasterArgs
        Port        = $MasterPort
        StopCommand = 'shutdown'
    }
    Server1  = @{
        Dir         = Join-Path $Root 'Server1'
        Jar         = 'MultiPaper-1.21.11.jar'
        JvmArgs     = @('-Xms1G', '-Xmx2G', '-XX:-OmitStackTraceInFastThrow', '-Dmultipaper.master-connection.my-name=server1', "-Dmultipaper.master-connection.master-address=$MasterAddress1", "-Dserver.address=$PeerAddress1") + $ExtraServerArgs
        AppArgs     = @('--nogui')
        Port        = $Server1Port
        StopCommand = 'stop'
    }
    Server2  = @{
        Dir         = Join-Path $Root 'Server2'
        Jar         = 'MultiPaper-1.21.11.jar'
        JvmArgs     = @('-Xms1G', '-Xmx2G', '-XX:-OmitStackTraceInFastThrow', '-Dmultipaper.master-connection.my-name=server2', "-Dmultipaper.master-connection.master-address=$MasterAddress2", "-Dserver.address=$PeerAddress2") + $ExtraServerArgs
        AppArgs     = @('--nogui')
        Port        = $Server2Port
        StopCommand = 'stop'
    }
    Velocity = @{
        Dir         = Join-Path $Root 'Velocity'
        Jar         = 'velocity.jar'
        JvmArgs     = @('-Xms256M', '-Xmx512M')
        AppArgs     = @()
        Port        = $VelocityPort
        StopCommand = 'shutdown'
    }
    VelocityTest = @{
        Dir         = Join-Path $Root 'VelocityTest'
        Jar         = 'velocity.jar'
        JvmArgs     = @('-Xms128M', '-Xmx384M')
        AppArgs     = @()
        Port        = $VelocityTestPort
        StopCommand = 'shutdown'
    }
}

function Get-ComponentPidFile([string]$Name) { Join-Path $RunDir "$Name.java.pid" }
# Every java process started by this environment carries this system property, so we can recognise our own processes
function Get-ComponentMarker([string]$Name) { "-Dmultipaper.testenv=$Name@$($Root.Replace('\', '/'))" }
function Get-SupervisorPidFile([string]$Name) { Join-Path $RunDir "$Name.supervisor.pid" }
function Get-CommandFile([string]$Name) { Join-Path $ControlDir "$Name.cmd" }

# Returns the java process of a component, but only if it is really ours: the pid must come from our pid file,
# be a java.exe and its command line must reference this environment's jar inside the component's directory
# (via the working directory) -- other java processes on this machine are never touched.
function Get-ComponentProcess([string]$Name) {
    $pidFile = Get-ComponentPidFile $Name
    if (-not (Test-Path $pidFile)) { return $null }
    $procId = [int](Get-Content $pidFile -Raw).Trim()
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$procId" -ErrorAction SilentlyContinue
    if (-not $proc) { return $null }
    $c = $Components[$Name]
    if ($proc.Name -ne 'java.exe' -or $proc.CommandLine -notlike "*$($c.Jar)*" -or $proc.CommandLine -notlike "*$(Get-ComponentMarker $Name)*") { return $null }
    return Get-Process -Id $procId -ErrorAction SilentlyContinue
}

function Get-SupervisorProcess([string]$Name) {
    $pidFile = Get-SupervisorPidFile $Name
    if (-not (Test-Path $pidFile)) { return $null }
    $procId = [int](Get-Content $pidFile -Raw).Trim()
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId=$procId" -ErrorAction SilentlyContinue
    if (-not $proc -or $proc.CommandLine -notlike "*Run-Component.ps1*-Name $Name*") { return $null }
    return Get-Process -Id $procId -ErrorAction SilentlyContinue
}

function Test-PortListening([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try {
        $task = $client.ConnectAsync('127.0.0.1', $Port)
        return $task.Wait(1000) -and $client.Connected
    } catch {
        return $false
    } finally {
        $client.Dispose()
    }
}

function Send-ComponentCommand([string]$Name, [string]$Command) {
    New-Item -ItemType Directory -Force $ControlDir | Out-Null
    Add-Content -Path (Get-CommandFile $Name) -Value $Command -Encoding utf8
}
