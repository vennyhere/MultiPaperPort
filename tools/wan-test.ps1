# Dev loop: rebuild (unless -NoBuild), start the servers with simulated latency and run harness scripts against them.
#   wan-test.ps1 'recovery.js --port 25585 --control 35399' 'soak.js ...'
[CmdletBinding(PositionalBinding = $false)]
param([switch]$NoBuild, [string]$Jvm, [int]$Latency = 30, [int]$Jitter = 5, [string]$Log = 'D:\Serversd\Source\logs', [Parameter(ValueFromRemainingArguments)][string[]]$Scripts)
Remove-Item Env:\MULTIPAPER_* -ErrorAction SilentlyContinue
$all = 'Master', 'Server1', 'Server2', 'VelocityTest'
if ($Jvm) { $env:MULTIPAPER_TEST_JVM = $Jvm }
& D:\Serversd\Servers\Stop-All.ps1 -Only $all | Out-Null
Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object CommandLine -like '*latency-proxy.js*35399*' | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
& 'C:\Program Files\Git\bin\bash.exe' D:\Serversd\Servers\TestHarness\plugin\build.sh
if ($NoBuild) { & D:\Serversd\Servers\Start-All.ps1 -Only $all } else { & D:\Serversd\Source\tools\cycle.ps1 -Only $all; if ($LASTEXITCODE) { exit 1 } }
. D:\Serversd\Servers\Env.ps1
. D:\Serversd\Servers\Start-Wan.ps1
Start-Wan $Log | Out-Null
Set-Wan $Latency $Jitter
Start-Sleep 5
Set-Location D:\Serversd\Servers\TestHarness
foreach ($s in $Scripts) { Write-Host "== $s"; & node ($s -split ' ') }
