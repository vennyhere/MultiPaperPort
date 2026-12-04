# Supervisor for one component of the test environment. Started hidden by Start-All.ps1.
# Runs the java process with a redirected stdin so Stop-All.ps1 can send it a console command
# (stop / shutdown) for a graceful shutdown that runs the server's save and shutdown hooks.
param([Parameter(Mandatory = $true)][string]$Name)

. "$PSScriptRoot\Env.ps1"

$c = $Components[$Name]
if (-not $c) { throw "Unknown component $Name" }

New-Item -ItemType Directory -Force $RunDir, $ControlDir | Out-Null
$cmdFile = Get-CommandFile $Name
Remove-Item $cmdFile -ErrorAction SilentlyContinue

$quote = { param($a) if ($a -match '[\s"]') { '"' + ($a -replace '"', '\"') + '"' } else { $a } }
$argList = @($c.JvmArgs) + @((Get-ComponentMarker $Name), '-jar', $c.Jar) + @($c.AppArgs)
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $Java
$psi.Arguments = ($argList | ForEach-Object { & $quote $_ }) -join ' '
$psi.WorkingDirectory = $c.Dir
$psi.UseShellExecute = $false
$psi.CreateNoWindow = $true
$psi.RedirectStandardInput = $true
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true

$consoleLog = Join-Path $c.Dir 'console.log'
$proc = [System.Diagnostics.Process]::Start($psi)
Set-Content -Path (Get-ComponentPidFile $Name) -Value $proc.Id -Encoding ascii

# Windows 11 moves hidden processes to the slow efficiency cores of newer Intel processors while somebody uses the PC. Turn that off.
try {
    Add-Type -Namespace MultiPaper -Name Power -MemberDefinition @'
[StructLayout(LayoutKind.Sequential)] public struct State { public uint Version, ControlMask, StateMask; }
[DllImport("kernel32.dll", SetLastError = true)] public static extern bool SetProcessInformation(IntPtr process, int infoClass, ref State state, int size);
public static bool DisableThrottling(IntPtr process) { State s = new State { Version = 1, ControlMask = 1, StateMask = 0 }; return SetProcessInformation(process, 4, ref s, 12); }
'@
    if (-not [MultiPaper.Power]::DisableThrottling($proc.Handle)) { Write-Warning 'could not turn off power throttling' }
} catch { } # not supported by this Windows version
Set-Content -Path (Get-SupervisorPidFile $Name) -Value $PID -Encoding ascii

# Copy stdout/stderr to console.log without blocking the command loop
$writer = [System.IO.StreamWriter]::new($consoleLog, $false, [System.Text.UTF8Encoding]::new($false))
$writer.AutoFlush = $true
$sync = [System.IO.TextWriter]::Synchronized($writer)
$outTask = $proc.StandardOutput.ReadLineAsync()
$errTask = $proc.StandardError.ReadLineAsync()

try {
    while ($true) {
        $busy = $false
        while ($outTask -ne $null -and $outTask.IsCompleted) {
            $line = $outTask.Result
            if ($line -eq $null) { $outTask = $null; break }
            $sync.WriteLine($line); $busy = $true
            $outTask = $proc.StandardOutput.ReadLineAsync()
        }
        while ($errTask -ne $null -and $errTask.IsCompleted) {
            $line = $errTask.Result
            if ($line -eq $null) { $errTask = $null; break }
            $sync.WriteLine($line); $busy = $true
            $errTask = $proc.StandardError.ReadLineAsync()
        }
        if ($proc.HasExited -and $outTask -eq $null -and $errTask -eq $null) { break }
        if (Test-Path $cmdFile) {
            # Move the file away before reading it, a command that is added in between would be lost otherwise
            $taken = "$cmdFile.taken"
            try { [System.IO.File]::Move($cmdFile, $taken, $true) } catch { Start-Sleep -Milliseconds 20; continue } # it's being written
            # Whoever opened it before the move may still write to it, so wait until nobody has it open
            $commands = $null
            while ($commands -eq $null) {
                try {
                    $stream = [System.IO.File]::Open($taken, 'Open', 'Read', 'None')
                    $reader = [System.IO.StreamReader]::new($stream)
                    $commands = @($reader.ReadToEnd() -split "?
")
                    $reader.Dispose()
                } catch { Start-Sleep -Milliseconds 5 }
            }
            Remove-Item $taken -ErrorAction SilentlyContinue
            foreach ($command in $commands) {
                if ($command.Trim().Length -gt 0 -and -not $proc.HasExited) {
                    $sync.WriteLine("[supervisor] > $command")
                    $proc.StandardInput.WriteLine($command)
                    $proc.StandardInput.Flush()
                }
            }
        }
        if (-not $busy) { Start-Sleep -Milliseconds 200 }
    }
    $sync.WriteLine("[supervisor] $Name exited with code $($proc.ExitCode)")
} finally {
    $sync.Dispose()
    Remove-Item (Get-ComponentPidFile $Name), (Get-SupervisorPidFile $Name) -ErrorAction SilentlyContinue
}
