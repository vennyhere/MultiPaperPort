# MultiPaper 1.21.11 test environment

These are the scripts and tests that were used for the port, without the servers. They were written for one Windows PC, with this
folder as `D:\Serversd\Servers` next to the source in `D:\Serversd\Source`. To use them, create the directories below with their jars
and configuration, run `npm ci` in `TestHarness`, and change the Java path in `Env.ps1` if needed.

| Component | Directory | Port (localhost) | Jar |
|---|---|---|---|
| Master | `Master` | 35353 | `MultiPaper-Master-1.21.11.jar` |
| Server1 | `Server1` | 25566 | `MultiPaper-1.21.11.jar` (`my-name: server1`) |
| Server2 | `Server2` | 25567 | `MultiPaper-1.21.11.jar` (`my-name: server2`) |
| Velocity | `Velocity` | 25565 | Velocity 3.5.1 (build 615), online mode, modern forwarding |
| VelocityTest | `VelocityTest` | 25575 | test-only proxy in offline mode, for the automated clients |

Connect a Minecraft 1.21.11 client to `localhost:25565`.

The jars are copies of `D:\Serversd\Source\dist`. Velocity's `forwarding.secret` is shared with both servers through
`config/paper-global.yml` (`proxies.velocity`). The backends run `online-mode=false` (required behind Velocity) and
`enforce-secure-profile=false` so that the offline test clients can chat. Real players are authenticated by Velocity.

## Scripts (PowerShell)

```powershell
.\Start-All.ps1                     # Master, Server1, Server2, Velocity (waits until each port is open)
.\Stop-All.ps1                      # graceful stop in reverse order
.\Restart-All.ps1
.\Test-All.ps1                      # all acceptance tests, report in TestHarness\results\<timestamp>\summary.md
.\Test-All.ps1 -Quick               # infrastructure and basic sync only
.\Test-All.ps1 -Stages wan,soak -SoakMinutes 120
```

`-Only Server1,Server2` limits Start/Stop/Restart to some components.

Each component runs hidden under `Run-Component.ps1`, which keeps the java process's stdin open so that the scripts can
send console commands (`.control\<Name>.cmd`). Console output is in `<Component>\console.log`, pid files in `.run`.
The scripts only touch processes they started: a java process must have the marker
`-Dmultipaper.testenv=<Name>@D:/Serversd/Servers` on its command line.

`Test-All.ps1` backs up the Master data and the servers' local world folders to `.backups\before-test-<timestamp>`, tests on
newly generated worlds and restores the backup afterwards, unless `-KeepTestData` is given.

## Test tools (TestHarness)

| File | Purpose |
|---|---|
| `tests.js` | basic sync, persistence after a restart, latency |
| `mechanics.js` | gameplay across the border between two servers (M00-M25), `--suite features` runs `features.js` (F01-F42) |
| `recovery.js` | Master restart and crash, server crash, lost link between servers, long interruptions (C00-C09) |
| `soak.js` | players fight, drop, trade and walk at the border while links are dropped; counts every item (K00-K03) |
| `options.js` | configuration options, built-in proxy, Master as Velocity plugin (O, B and V tests) |
| `latency-proxy.js`, `..\Start-Wan.ps1` | delay, jitter and disconnects on every link |
| `check-world.py` | checks every stored chunk and looks for duplicated entities |
| `plugin\` | probe plugin, so that the tests can ask each server what it sees |
