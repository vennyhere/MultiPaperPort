# Gracefully stops and then starts the whole MultiPaper test environment.
param([string[]]$Only = @())

& "$PSScriptRoot\Stop-All.ps1" -Only $Only
& "$PSScriptRoot\Start-All.ps1" -Only $Only
exit $LASTEXITCODE
