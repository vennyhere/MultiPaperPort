# Runs the MultiPaper 1.21.11 acceptance tests against this environment and writes a report.
#
#   .\Test-All.ps1                   full run (about 1.5 hours, 30 minutes of it are the soak test)
#   .\Test-All.ps1 -Quick            infrastructure and basic cross-server sync only
#   .\Test-All.ps1 -Stages wan,soak  only these stages (recovery is the last part of wan): sync, mechanics, features, issues, persistence, latency, wan, interruption, packs, voice, soak, options
#   .\Test-All.ps1 -SoakMinutes 120  longer soak
#   .\Test-All.ps1 -KeepTestData     don't restore the world/player data that existed before the run
#   .\Test-All.ps1 -ExistingWorlds   test with the current worlds instead of newly generated ones
#
# Stages: sync (chat, blocks, gamerules, lists), mechanics (combat, redstone, vehicles, portals, duplication, ...), features
# (the smaller features), issues (reported bugs), persistence (full restart), latency (50/100/150/200 ms one way with jitter on every link), wan
# (mechanics, crash recovery and link drops with NA/EU latency), soak (players acting at the border under NA/EU latency
# while links are dropped), packs (server resource packs), voice (Simple Voice Chat, with the plugins that are installed on
# the servers; they are switched off in all other stages), options (configuration options, the built-in proxy, the password and the Velocity plugin).
#
# Destructive tests are isolated: the Master's data (worlds, player data, json lists) and the servers' local world
# folders are backed up before the run and restored afterwards, and the tests only build in remote areas.
# Bots join through the offline-mode VelocityTest proxy on 25575 because they have no Mojang
# accounts; the online-mode Velocity on 25565 is left as configured.
param([switch]$Quick, [switch]$KeepTestData, [switch]$ExistingWorlds, [int[]]$Latencies = @(50, 100, 150, 200), [int]$SoakMinutes = 30,
    [int]$WanLatency = 50, [int]$WanJitter = 10,
    [string[]]$Stages = @('sync', 'mechanics', 'features', 'issues', 'persistence', 'latency', 'wan', 'interruption', 'packs', 'voice', 'soak', 'options'))
if ($Quick) { $Stages = @('sync') }

. "$PSScriptRoot\Env.ps1"
. "$PSScriptRoot\Start-Wan.ps1"
$ErrorActionPreference = 'Stop'

$harness = Join-Path $Root 'TestHarness'
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$resultsDir = Join-Path $harness "results\$stamp"
New-Item -ItemType Directory -Force $resultsDir | Out-Null
$results = [System.Collections.ArrayList]::new()
$testComponents = @('Master', 'Server1', 'Server2', 'Velocity', 'VelocityTest')

function Add-Result([string]$Id, [string]$Name, [bool]$Passed, [string]$Detail, [string]$Label = 'infrastructure') {
    $status = if ($Passed) { 'PASS' } else { 'FAIL' }
    [void]$results.Add([pscustomobject]@{ id = $Id; name = $Name; label = $Label; status = $status; ms = 0; detail = $Detail })
    $color = if ($Passed) { 'Green' } else { 'Red' }
    Write-Host ("{0} {1} {2} {3}" -f $status, $Id, $Name, $Detail) -ForegroundColor $color
}

function Invoke-Node([string]$Script, [string]$Label, [string[]]$Extra = @()) {
    $out = Join-Path $resultsDir ("{0:d3}-{1}.json" -f $results.Count, ($Label -replace '[^\w]+', '-'))
    Write-Host "-- $Label" -ForegroundColor Cyan
    Push-Location $harness
    try {
        & node $Script --out $out --label $Label @Extra 2>&1 | Tee-Object -FilePath (Join-Path $resultsDir 'node.log') -Append | Out-Host
    } finally {
        Pop-Location
    }
    if (Test-Path $out) {
        foreach ($r in (Get-Content $out -Raw | ConvertFrom-Json)) { [void]$results.Add($r) }
    } else {
        Add-Result 'crash' "$Script $Extra produced no results" $false 'see node.log' $Label
    }
}

function Set-VoiceChat([bool]$On) {
    foreach ($d in 'Server1', 'Server2', 'VelocityTest') {
        foreach ($f in Get-ChildItem (Join-Path $Root "$d\plugins") -File | Where-Object Name -like $(if ($On) { 'voicechat-*.jar.off' } else { 'voicechat-*.jar' })) {
            Rename-Item $f.FullName $(if ($On) { $f.Name -replace '\.off$', '' } else { "$($f.Name).off" })
        }
    }
}

# Restarts the servers with other options. Server logs are kept, they are scanned for errors at the end.
function Restart-Environment([string[]]$Names = $testComponents) {
    Save-Logs
    & (Join-Path $Root 'Stop-All.ps1') | Out-Host
    & (Join-Path $Root 'Start-All.ps1') -Only $Names | Out-Host
    [void](Wait-LogMatch 'Server2' 'Connected to external server server1' 60)
}

$script:logCount = 0
function Save-Logs {
    $script:logCount++
    foreach ($n in 'Master', 'Server1', 'Server2') {
        $f = Join-Path $Components[$n].Dir 'console.log'
        if (Test-Path $f) { Copy-Item $f (Join-Path $resultsDir ("{0:d2}-$n.log" -f $script:logCount)) }
    }
}

function Get-LogText([string]$Name) {
    $f = Join-Path $Components[$Name].Dir 'console.log'
    if (Test-Path $f) { Get-Content $f -Raw } else { '' }
}

function Wait-LogMatch([string]$Name, [string]$Pattern, [int]$TimeoutSeconds = 30) {
    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        if ((Get-LogText $Name) -match $Pattern) { return $true }
        Start-Sleep -Milliseconds 500
    }
    return $false
}

$dataItems = @(
    @{ Dir = 'Master'; Items = @('world', 'world_nether', 'world_the_end', 'ops.json', 'whitelist.json', 'banned-players.json', 'banned-ips.json', 'lastblock.txt') },
    @{ Dir = 'Server1'; Items = @('world', 'world_nether', 'world_the_end', 'usercache.json') },
    @{ Dir = 'Server2'; Items = @('world', 'world_nether', 'world_the_end', 'usercache.json') }
)

function Backup-TestData([string]$Target) {
    foreach ($d in $dataItems) {
        foreach ($item in $d.Items) {
            $src = Join-Path (Join-Path $Root $d.Dir) $item
            if (Test-Path $src) {
                $dst = Join-Path (Join-Path $Target $d.Dir) $item
                New-Item -ItemType Directory -Force (Split-Path $dst) | Out-Null
                Copy-Item $src $dst -Recurse -Force
            }
        }
    }
}

function Restore-TestData([string]$Source) {
    foreach ($d in $dataItems) {
        foreach ($item in $d.Items) {
            $dst = Join-Path (Join-Path $Root $d.Dir) $item
            $src = Join-Path (Join-Path $Source $d.Dir) $item
            if (Test-Path $dst) { Remove-Item $dst -Recurse -Force }
            if (Test-Path $src) { Copy-Item $src $dst -Recurse -Force }
        }
    }
}

# ---------------------------------------------------------------- preparation
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { throw 'Node.js is required for the bot tests' }
if (-not (Test-Path (Join-Path $harness 'node_modules\mineflayer'))) {
    Push-Location $harness; & npm install --no-audit --no-fund; Pop-Location
}

$wasRunning = @($ComponentOrder | Where-Object { Get-ComponentProcess $_ })
$configFiles = @('Server1\server.properties', 'Server2\server.properties', 'Server1\multipaper.yml', 'Server2\multipaper.yml', 'Server1\config\paper-global.yml', 'Server2\config\paper-global.yml', 'Server1\spigot.yml', 'Server2\spigot.yml', 'VelocityTest\velocity.toml')
$hashes = foreach ($j in 'Master\MultiPaper-Master-1.21.11.jar', 'Server1\MultiPaper-1.21.11.jar', 'Server2\MultiPaper-1.21.11.jar') { "$((Get-FileHash (Join-Path $Root $j)).Hash.ToLower())  $j" }
Write-Host '== Stopping the environment to back up its data' -ForegroundColor Cyan
& (Join-Path $Root 'Stop-All.ps1') | Out-Host
$backup = Join-Path $Root ".backups\before-test-$stamp"
Backup-TestData $backup
Write-Host "Data backed up to $backup"

foreach ($f in $configFiles) { New-Item -ItemType Directory -Force (Split-Path (Join-Path $backup $f)) | Out-Null; Copy-Item (Join-Path $Root $f) (Join-Path $backup $f) }
function Restore-Config { foreach ($f in $configFiles) { Copy-Item (Join-Path $backup $f) (Join-Path $Root $f) -Force } }
function Clear-TestEnv {
    Remove-Item Env:\MULTIPAPER_TEST_JVM, Env:\MULTIPAPER_TEST_MASTER, Env:\MULTIPAPER_MASTER_PASSWORD -ErrorAction SilentlyContinue
    Restore-Config
}

function Remove-Worlds([string[]]$Names = @('world', 'world_nether', 'world_the_end')) {
    foreach ($d in 'Master', 'Server1', 'Server2') { foreach ($n in $Names) { $w = Join-Path (Join-Path $Root $d) $n; if (Test-Path $w) { Remove-Item $w -Recurse -Force } } }
}
if (-not $ExistingWorlds) { Remove-Worlds }
Set-VoiceChat $false

try {
    # ------------------------------------------------------------ infrastructure
    Write-Host '== Starting the environment' -ForegroundColor Cyan
    & (Join-Path $Root 'Start-All.ps1') -Only $testComponents | Out-Host

    foreach ($name in $AllComponentOrder) {
        $c = $Components[$name]
        $proc = Get-ComponentProcess $name
        Add-Result "I-$name" "$name is running and listening on $($c.Port)" ([bool]$proc -and (Test-PortListening $c.Port)) $(if ($proc) { "pid $($proc.Id)" } else { 'not running' })
    }

    $toml = Get-Content (Join-Path $Root 'Velocity\velocity.toml') -Raw
    Add-Result 'I-velocity-online' 'Velocity runs in online mode' ($toml -match '(?m)^online-mode\s*=\s*true') ''
    Add-Result 'I-velocity-modern' 'Velocity uses modern forwarding' ($toml -match '(?m)^player-info-forwarding-mode\s*=\s*"MODERN"') ''
    $secret = (Get-Content (Join-Path $Root 'Velocity\forwarding.secret') -Raw).Trim()
    foreach ($s in 'Server1', 'Server2') {
        $paper = Get-Content (Join-Path $Root "$s\config\paper-global.yml") -Raw
        $ok = $paper -match "velocity:\s*\r?\n\s*enabled: true" -and ($paper -match "secret:\s*['`"]?$([regex]::Escape($secret))['`"]?\s*(\r?\n|$)")
        Add-Result "I-$s-forwarding" "$s accepts Velocity modern forwarding with the shared secret" $ok ''
    }
    Add-Result 'I-master-registered' 'Master registered both servers' ((Wait-LogMatch 'Master' 'server1 \(127\.0\.0\.1:25566\) has started' 5) -and (Wait-LogMatch 'Master' 'server2 \(127\.0\.0\.1:25567\) has started' 5)) ''
    Add-Result 'I-peer-1to2' 'Server1 is connected to Server2' (Wait-LogMatch 'Server1' 'Connected to external server server2' 30) ''
    Add-Result 'I-peer-2to1' 'Server2 is connected to Server1' (Wait-LogMatch 'Server2' 'Connected to external server server1' 30) ''

    if ($Stages -contains 'sync') { Invoke-Node 'tests.js' 'sync' @('--phase', 'main') }
    if ($Stages -contains 'mechanics') { Invoke-Node 'mechanics.js' 'mechanics' }
    if ($Stages -contains 'features') { Invoke-Node 'mechanics.js' 'features' @('--suite', 'features') }
    # Not G409 (boss bar of the wither), G322 (monsters spawn around players of the other server) and G283 (chest of a ridden llama): open upstream issues
    if ($Stages -contains 'issues') { Invoke-Node 'mechanics.js' 'issues' @('--only', 'M00,G400,G398,G388,G205,G210,G284,G272,G412,G900,G901,G902,G903,G397') }

    if ($Stages -contains 'persistence') {
        if ($Stages -notcontains 'sync') { Invoke-Node 'tests.js' 'sync' @('--phase', 'main') }
        Restart-Environment
        Add-Result 'R-restart' 'Environment restarts cleanly' (@($AllComponentOrder | Where-Object { -not (Get-ComponentProcess $_) }).Count -eq 0) '' 'persistence'
        Invoke-Node 'tests.js' 'persistence' @('--phase', 'verify')
    }

    # ------------------------------------------------------------ simulated NA/EU network
    if (@($Stages | Where-Object { $_ -in 'latency', 'wan', 'recovery', 'interruption', 'packs', 'voice', 'soak' }).Count -gt 0) {
        Save-Logs
        if (-not $ExistingWorlds -and $Stages -contains 'wan') { # a new End, so that the dragon can be fought again
            & (Join-Path $Root 'Stop-All.ps1') | Out-Host
            Remove-Worlds 'world_the_end'
            & (Join-Path $Root 'Start-All.ps1') -Only Master, VelocityTest | Out-Host
        }
        Start-Wan $resultsDir
        $wan = @('--port', "$WanPlayerPort"); $control = @('--control', "$WanControl")
        Add-Result 'L-setup' 'All links go through the latency proxy' ((Wait-LogMatch 'Server1' 'Connected to /127\.0\.0\.1:35354' 30) -and (Wait-LogMatch 'Server2' 'Connected to /127\.0\.0\.1:35355' 30) -and (Wait-LogMatch 'Master' 'server1 \(127\.0\.0\.2:25566\) has started' 5)) '' 'latency'
        [void](Wait-LogMatch 'Server2' 'Connected to external server server1' 30)

        if ($Stages -contains 'latency') {
            foreach ($latency in $Latencies) {
                $jitter = [int]($latency / 5)
                Set-Wan $latency $jitter
                Invoke-Node 'tests.js' "latency $latency ms" ($wan + @('--phase', 'latency', '--latency', "$latency", '--jitter', "$jitter"))
            }
        }
        if ($Stages -contains 'wan') {
            Set-Wan $WanLatency $WanJitter
            Invoke-Node 'mechanics.js' "mechanics $WanLatency ms" $wan
            Invoke-Node 'mechanics.js' "features $WanLatency ms" ($wan + @('--suite', 'features'))
            Invoke-Node 'mechanics.js' "issues $WanLatency ms" ($wan + @('--only', 'M00,G398,G900,G901,G902,G903,G397'))
            Invoke-Node 'recovery.js' "recovery $WanLatency ms" ($wan + $control)

        }
        if ($Stages -contains 'recovery' -and $Stages -notcontains 'wan') { # only the recovery part of the wan stage
            Set-Wan $WanLatency $WanJitter
            Invoke-Node 'recovery.js' "recovery $WanLatency ms" ($wan + $control)
        }
        if ($Stages -contains 'interruption') {
            Set-Wan $WanLatency $WanJitter
            # Servers that give up on their connection after 3000 packets, to test what happens then
            Save-Logs
            $env:MULTIPAPER_TEST_JVM = '-Dmultipaper.peer.maxunconfirmedpackets=3000'
            & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2 | Out-Host; & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2 | Out-Host; Start-Sleep 5
            Invoke-Node 'recovery.js' "long interruption $WanLatency ms" ($wan + $control + @('--only', 'C00,C09'))
            Remove-Item Env:\MULTIPAPER_TEST_JVM
        }
        if ($Stages -contains 'packs') {
            Set-Wan $WanLatency $WanJitter
            $lag = @('--lag', "$($WanLatency * 2)")
            Invoke-Node 'packs.js' "resource packs $WanLatency ms" ($wan + $lag)
            foreach ($stage in 'same', 'different', 'required') {
                Save-Logs
                & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2 | Out-Host
                Push-Location $harness; & node packs.js --configure $stage; Pop-Location
                & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2 | Out-Host; Start-Sleep 5
                Invoke-Node 'packs.js' "resource packs $stage" ($wan + $lag + @('--stage', $stage))
            }
            Restore-Config
        }
        if ($Stages -contains 'voice') {
            Save-Logs
            & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2, VelocityTest | Out-Host
            Set-VoiceChat $true
            & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2, VelocityTest | Out-Host; Start-Sleep 5
            Set-Wan $WanLatency $WanJitter
            Invoke-Node 'voice.js' "voice chat $WanLatency ms" ($wan + $control + @('--lag', "$($WanLatency * 2)"))
            Save-Logs
            & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2, VelocityTest | Out-Host
            Set-VoiceChat $false
            & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2, VelocityTest | Out-Host; Start-Sleep 5
        }
        if ($Stages -contains 'soak') {
            if ($Stages -contains 'wan' -or $Stages -contains 'interruption') { Save-Logs; & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2 | Out-Host; & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2 | Out-Host; Start-Sleep 5 }
            Set-Wan $WanLatency $WanJitter
            Invoke-Node 'soak.js' "soak $SoakMinutes min $WanLatency ms" ($wan + $control + @('--minutes', "$SoakMinutes", '--drops', "$WanMasterPorts,$WanPeerPorts"))
        }
        Set-Wan 0 0
        Save-Logs
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Stop-Wan
        . "$PSScriptRoot\Env.ps1"
    }

    # ------------------------------------------------------------ world files
    if (@($Stages | Where-Object { $_ -ne 'options' }).Count -gt 0) {
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        $check = & python (Join-Path $harness 'check-world.py') (Join-Path $Root 'Master') 2>&1 | Out-String
        Add-Result 'W-integrity' 'Stored world: no corrupt chunks, no duplicated entities' ($LASTEXITCODE -eq 0) $check.Trim() 'world files'
    }

    # ------------------------------------------------------------ configuration options
    if ($Stages -contains 'options') {
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        $m = '-Dmultipaper.'; $o = "${m}optimizations."; $f = "${m}sync-settings.files."
        $env:MULTIPAPER_TEST_JVM = @("${m}sync-settings.sync-permissions=true", "${m}peer-connection.compression-threshold=256", "${m}peer-connection.consolidation-delay=2",
            "${o}max-footstep-packets-sent-per-player=1", "${o}ticks-per-inactive-entity-tracking=4", "${o}reduce-player-position-updates-in-unloaded-chunks=true", "${o}dont-save-just-for-lighting-updates=true",
            "${m}sync-settings.use-local-player-count-for-server-is-full-kick=true", "${f}files-to-sync-in-real-time=mptest/live;mptest/live2", "${f}files-to-sync-on-startup=mptest/start;mptest/start2",
            "${f}files-to-not-sync=mptest/live/secret;plugins/bStats", "${f}files-to-only-upload-on-server-stop=mptest/live/stop.txt;mptest/none", '-DcompressLoopbackConnections=true') -join ' '
        . "$PSScriptRoot\Env.ps1"
        Restart-Environment @('Master', 'Server1', 'Server2', 'VelocityTest')
        Invoke-Node 'options.js' 'options' @('--stage', 'sync')
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Clear-TestEnv

        $env:MULTIPAPER_TEST_JVM = "${m}master-connection.advertise-to-built-in-proxy=true -Dspigot.settings.bungeecord=true -Dpaper.global.proxies.velocity.enabled=false"
        $env:MULTIPAPER_TEST_MASTER = '127.0.0.1:25595'
        . "$PSScriptRoot\Env.ps1"
        Restart-Environment @('Master', 'Server1', 'Server2')
        Invoke-Node 'options.js' 'built-in proxy' @('--stage', 'builtin')
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Clear-TestEnv

        $env:MULTIPAPER_TEST_JVM = '-Dpaper.global.proxies.proxy-protocol=true -Dpaper.global.proxies.velocity.enabled=false'
        . "$PSScriptRoot\Env.ps1"
        Restart-Environment @('Master', 'Server1', 'Server2')
        Invoke-Node 'options.js' 'proxy protocol' @('--stage', 'haproxy')
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Clear-TestEnv

        $env:MULTIPAPER_MASTER_PASSWORD = 'correct-horse'
        $env:MULTIPAPER_TEST_JVM = "${m}master-connection.password=correct-horse"
        Restart-Environment @('Master', 'Server1', 'Server2', 'VelocityTest')
        Invoke-Node 'options.js' 'password' @('--stage', 'password')
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Clear-TestEnv

        # The Master as a plugin of the (test) Velocity proxy, with its own new world
        . "$PSScriptRoot\Env.ps1"
        $plugins = Join-Path $Root 'VelocityTest\plugins'
        $pluginConfig = Join-Path $plugins 'multipaper-velocity'
        New-Item -ItemType Directory -Force $pluginConfig | Out-Null
        Copy-Item (Join-Path $Root 'Master\MultiPaper-Master-1.21.11.jar') $plugins
        "port = $MasterPort`nbalance-nodes = false" | Set-Content (Join-Path $pluginConfig 'config.toml')
        $vtItems = @(Get-ChildItem (Join-Path $Root 'VelocityTest') | ForEach-Object Name)
        & (Join-Path $Root 'Start-All.ps1') -Only VelocityTest | Out-Host
        & (Join-Path $Root 'Start-All.ps1') -Only Server1, Server2 | Out-Host
        [void](Wait-LogMatch 'Server2' 'Connected to external server server1' 60)
        Invoke-Node 'options.js' 'Velocity plugin' @('--stage', 'plugin')
        Save-Logs
        & (Join-Path $Root 'Stop-All.ps1') -Only Server1, Server2 | Out-Host
        & (Join-Path $Root 'Stop-All.ps1') | Out-Host
        Remove-Item (Join-Path $plugins 'MultiPaper-Master-1.21.11.jar'), $pluginConfig -Recurse -Force
        Get-ChildItem (Join-Path $Root 'VelocityTest') | Where-Object { $vtItems -notcontains $_.Name } | Remove-Item -Recurse -Force
    }

    # ------------------------------------------------------------ server logs
    Save-Logs
    $bad = 'Exception|ERROR|Error handling|timed out|Timed out|Failed to|Could not|stopped responding|has not responded|[Dd]uplicate'
    $known = Get-Content (Join-Path $harness 'known-log-lines.txt') | Where-Object { $_ -and $_ -notlike '#*' }
    $lines = foreach ($l in Get-ChildItem $resultsDir -Filter '??-*.log') {
        $cutAt = [TimeSpan]::FromDays(-1)
        foreach ($line in Get-Content $l) {
            $time = if ($line -match '^\[(\d\d:\d\d:\d\d)') { [TimeSpan]$Matches[1] } else { $null }
            # Requests to a server that was killed, or whose link was cut on purpose, may time out
            if ($time -and $line -match 'Lost the connection to external server|Lost connection to /|has disconnected$') { $cutAt = $time }
            if ($line -cnotmatch $bad) { continue }
            if ($line -match 'Timed out reading' -and $time -and ($time - $cutAt).TotalSeconds -lt 200) { continue }
            if (-not ($known | Where-Object { $line -match $_ })) { "$($l.Name): $line" }
        }
    }
    $lines = @($lines | Select-Object -Unique)
    $lines | Set-Content (Join-Path $resultsDir 'log-problems.txt')
    Add-Result 'G-logs' 'No unexpected errors in the server and Master logs' ($lines.Count -eq 0) "$($lines.Count) lines$(if ($lines.Count) { ', first: ' + $lines[0] })" 'logs'
} finally {
    Stop-Wan
    Clear-TestEnv
    Write-Host '== Stopping the environment' -ForegroundColor Cyan
    & (Join-Path $Root 'Stop-All.ps1') | Out-Host
    Set-VoiceChat $true
    foreach ($d in 'Server1\mptest', 'Server2\mptest', 'Master\synced-server-files\mptest') { Remove-Item (Join-Path $Root $d) -Recurse -Force -ErrorAction SilentlyContinue }
    . "$PSScriptRoot\Env.ps1"
    if (-not $KeepTestData) {
        Restore-TestData $backup
        Write-Host "Restored the data from before the test run ($backup)"
    }
    if ($wasRunning.Count -gt 0) {
        & (Join-Path $Root 'Start-All.ps1') -Only $wasRunning | Out-Host
    }

    $results | ConvertTo-Json -Depth 4 | Set-Content (Join-Path $resultsDir 'results.json') -Encoding utf8
    $passed = @($results | Where-Object status -eq 'PASS').Count
    $total = $results.Count
    $lines = @("# Test-All results $stamp", '', "Passed: $passed/$total", '', 'Tested jars (sha256):', '') + @($hashes | ForEach-Object { "- ``$_``" }) + @('', '| Result | Id | Test | Group | Detail |', '|---|---|---|---|---|')
    foreach ($r in $results) { $lines += "| $($r.status) | $($r.id) | $($r.name) | $($r.label) | $(($r.detail -replace '\|', '/') -replace '\r?\n', ' ') |" }
    $lines | Set-Content (Join-Path $resultsDir 'summary.md') -Encoding utf8
    Write-Host ''
    Write-Host "Tests passed: $passed/$total   (report: $resultsDir\summary.md)" -ForegroundColor $(if ($passed -eq $total) { 'Green' } else { 'Yellow' })
}

if (@($results | Where-Object status -ne 'PASS').Count -gt 0) { exit 1 }
exit 0
