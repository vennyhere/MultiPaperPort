# Dev loop: like wan-test.ps1, but on newly generated worlds. Deletes the test servers' worlds!
Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object CommandLine -match 'tests.js|mechanics.js|soak.js|recovery.js' | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
& D:\Serversd\Servers\Stop-All.ps1 -TimeoutSeconds 30 | Out-Null
foreach ($d in 'Master', 'Server1', 'Server2') { foreach ($w in 'world', 'world_nether', 'world_the_end') { $p = "D:\Serversd\Servers\$d\$w"; if (Test-Path $p) { Remove-Item $p -Recurse -Force } } }
& D:\Serversd\Source\tools\wan-test.ps1 @args
