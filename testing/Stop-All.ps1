# Gracefully stops the MultiPaper test environment in reverse start order (Velocity, Server2, Server1, Master).
# Only processes started by this environment are touched: they are found through the pid files in .run and
# verified by their jar name and -Dmultipaper.testenv marker before anything is sent to them.
param([string[]]$Only = @(), [int]$TimeoutSeconds = 120)

. "$PSScriptRoot\Env.ps1"

# Processes of this environment that a crashed supervisor or test left behind, recognised by our own marker
function Stop-Orphans([string]$Name) {
    $marker = "$(Get-ComponentMarker $Name) "
    Get-CimInstance Win32_Process -Filter "Name='java.exe'" | Where-Object { $_.CommandLine -and $_.CommandLine.Contains($marker) } | ForEach-Object {
        Write-Warning "terminating a leftover $Name process (pid $($_.ProcessId))"
        Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue # it may have ended in the meantime
    }
}

$order = [System.Collections.ArrayList]@($AllComponentOrder)
$order.Reverse()

foreach ($name in $order) {
    if ($Only.Count -gt 0 -and $Only -notcontains $name) { continue }
    $c = $Components[$name]
    $proc = Get-ComponentProcess $name
    if (-not $proc) {
        Write-Host "$name is not running"
        Remove-Item (Get-ComponentPidFile $name), (Get-CommandFile $name) -ErrorAction SilentlyContinue
        Stop-Orphans $name
        continue
    }

    Write-Host "Stopping $name (pid $($proc.Id)) with '$($c.StopCommand)'..."
    Send-ComponentCommand $name $c.StopCommand
    if ($proc.WaitForExit($TimeoutSeconds * 1000)) {
        Write-Host "$name stopped" -ForegroundColor Green
    } else {
        Write-Warning "$name did not stop within $TimeoutSeconds s, terminating pid $($proc.Id)"
        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    }

    # The supervisor exits on its own once java has exited
    $sup = Get-SupervisorProcess $name
    if ($sup -and -not $sup.WaitForExit(10000)) { Stop-Process -Id $sup.Id -Force -ErrorAction SilentlyContinue }
    Remove-Item (Get-CommandFile $name) -ErrorAction SilentlyContinue
    Stop-Orphans $name
}
