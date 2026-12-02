# Dev loop: stop the test servers, rebuild + deploy the server jar, start the servers again.
param([string[]]$Only = @('Master', 'Server1', 'Server2', 'VelocityTest'))
& D:\Serversd\Servers\Stop-All.ps1 -Only $Only | Out-Null
& 'C:\Program Files\Git\bin\bash.exe' -lc 'cd /d/Serversd/Source && bash tools/rebuild-jar.sh 2>&1 | tail -1'
if ($LASTEXITCODE -ne 0) { Write-Warning 'rebuild failed'; exit 1 }
& D:\Serversd\Servers\Start-All.ps1 -Only $Only
