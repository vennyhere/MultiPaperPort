# Test results

Only tests that were actually executed are recorded here.

## Latest full run: 2026-12-01 19:34 (local), 61/61 checks passed
- Command: `D:\Serversd\Servers\Test-All.ps1`
- Report: `D:\Serversd\Servers\TestHarness\results\20261201-193445\summary.md`
- Server jar SHA-256 `f872f5e2bdd4880cdc279e454bd335a29ddc9c9622e0f0e94a183df73308edb6`
- Master jar SHA-256 `fe74bd1e630fc9133c7899da326ecb4060bf3b65c3ecf157527c7f64ff9a9b76`
- Both match `dist/` and the jars installed in the test servers.
- Server logs for the latency stage onwards had no watchdog or chunk-system errors.
- This is ONE clean full run. Earlier full runs, on earlier builds or test-tool versions, scored 41/51, 46/51,
  48/52, 60/61 and 58/61.

## Acceptance areas: 12 pass, 4 partial, 23 not tested (of 39)
A PASS means the basic behaviour was checked by the listed ids, not exhaustive coverage.

| Area | Status | Evidence / gap |
|---|---|---|
| Server startup | PASS | I-* |
| Master connections | PASS | I-master-registered |
| Velocity connections and authentication | PARTIAL | config checked; bots use the offline test proxy; real online-mode login never tested |
| Player connections and server transfers | PASS | P01, P02, S17 |
| Shared world consistency | PASS | S04, S05, R03 |
| Chunk synchronization | PASS | S04, S05, L-*-block |
| Chunk ownership transfers | NOT TESTED |  |
| Concurrent chunk access | NOT TESTED |  |
| Cross-server block changes | PASS | S04, S05, L-*-block |
| Block entity synchronization | NOT TESTED |  |
| Entity visibility | PASS | S03, S14 |
| Entity ownership transfers | NOT TESTED |  |
| Player handoff | PARTIAL | S17 covers /server switching only, not walking between owners |
| Entity handoff | NOT TESTED |  |
| PvP | NOT TESTED |  |
| Knockback | NOT TESTED |  |
| Mace combat | NOT TESTED |  |
| Projectiles | NOT TESTED |  |
| Ender pearls | NOT TESTED |  |
| Wind charges | NOT TESTED |  |
| Elytra | NOT TESTED |  |
| Inventory synchronization | PASS | S15, S17, R02 |
| Ender chest synchronization | NOT TESTED |  |
| Redstone | NOT TESTED |  |
| Mob synchronization | NOT TESTED | S14 uses a NoAI pig, visibility only |
| Vehicles | NOT TESTED |  |
| Dimension changes | NOT TESTED |  |
| Cross-server teleportation | NOT TESTED |  |
| Player disconnect and reconnect | PASS | R01, bots rejoin each phase |
| Graceful restarts | PASS | R-restart, R01-R03 |
| Unexpected backend crash | PASS | C-survivor, C-master, C-recover (liveness and rejoin) |
| Master disconnection and recovery | PARTIAL | link drop tested (D-*); Master process restart not tested |
| Chunk ownership recovery after crashes | NOT TESTED |  |
| Data loss prevention | PARTIAL | clean restart only |
| Item duplication prevention | NOT TESTED |  |
| World corruption prevention | NOT TESTED |  |
| Memory and performance | NOT TESTED |  |
| Extended stability | NOT TESTED |  |
| Latency 50/100/150/200 ms with jitter | PASS | L-* |

## Copy of the latest summary

Passed: 61/61

| Result | Id | Test | Group | Detail |
|---|---|---|---|---|
| PASS | I-Master | Master is running and listening on 35353 | infrastructure | pid 28588 |
| PASS | I-Server1 | Server1 is running and listening on 25566 | infrastructure | pid 28708 |
| PASS | I-Server2 | Server2 is running and listening on 25567 | infrastructure | pid 24000 |
| PASS | I-Velocity | Velocity is running and listening on 25565 | infrastructure | pid 26716 |
| PASS | I-VelocityTest | VelocityTest is running and listening on 25575 | infrastructure | pid 29304 |
| PASS | I-velocity-online | Velocity runs in online mode | infrastructure |  |
| PASS | I-velocity-modern | Velocity uses modern forwarding | infrastructure |  |
| PASS | I-Server1-forwarding | Server1 accepts Velocity modern forwarding with the shared secret | infrastructure |  |
| PASS | I-Server2-forwarding | Server2 accepts Velocity modern forwarding with the shared secret | infrastructure |  |
| PASS | I-master-registered | Master registered both servers | infrastructure |  |
| PASS | I-peer-1to2 | Server1 is connected to Server2 | infrastructure |  |
| PASS | I-peer-2to1 | Server2 is connected to Server1 | infrastructure |  |
| PASS | P01 | Bot joins server1 through the proxy | main | spawned at (20000, 87, 20000) |
| PASS | P02 | Bot joins server2 through the proxy | main | spawned at (20020, 91, 20000) |
| PASS | S01 | Player list shows players from the other server | main | both tab lists contain both players |
| PASS | S02 | Chat is delivered across servers | main | chat from server1 reached server2 |
| PASS | S03 | Players on different servers see each other | main | A sees B at (20020, 94, 20000) |
| PASS | S04 | Block change on server1 is visible on server2 | main | gold_block visible to server2 player |
| PASS | S05 | Block change on server2 is visible on server1 | main | diamond_block visible to server1 player |
| PASS | S06 | Time is synced | main | server2 daytime 1243 |
| PASS | S07 | Weather is synced | main | rain visible on server2 |
| PASS | S08 | Gamerules are synced | main | fire_spread_radius_around_player synced |
| PASS | S09 | Op list is synced | main | server2 reports Notch already op |
| PASS | S10 | Whitelist is synced | main | whitelist entry visible on server2 |
| PASS | S11 | Ban list is synced | main | ban visible on server2 |
| PASS | S12 | Scoreboards are synced | main | objective and score visible on server2 |
| PASS | S13 | World border is synced | main | border 1000000 on server2 |
| PASS | S14 | Entities spawned on one server are visible on the other | main | pig seen by server2 player at (20004, 150, 20004) |
| PASS | S15 | Item given by the other server reaches the player (inventory sync) | main | emeralds now 15 |
| PASS | S16 | Damage from the other server reaches the player | main | health 20 -> 16 |
| PASS | S17 | Inventory survives switching servers | main | 35 diamonds after switching to server2 |
| PASS | R-restart | Environment restarts cleanly | persistence |  |
| PASS | R01 | Player rejoins after a full restart | verify | spawned |
| PASS | R02 | Inventory persisted across restart | verify | 35 diamonds |
| PASS | R03 | Blocks persisted across restart | verify | gold_block and diamond_block still there |
| PASS | L-setup | Servers connect to the Master through the latency proxy | latency |  |
| PASS | L-50ms+-10-join | Join both servers with 50ms+-10 | latency 50 ms | both spawned |
| PASS | L-50ms+-10-chat | Cross-server chat with 50ms+-10 | latency 50 ms | delivered in 222 ms |
| PASS | L-50ms+-10-block | Cross-server block sync with 50ms+-10 | latency 50 ms | redstone_block visible on server2 after 628 ms |
| PASS | L-50ms+-10-give | Cross-server inventory update with 50ms+-10 | latency 50 ms | arrived after 416 ms |
| PASS | L-100ms+-20-join | Join both servers with 100ms+-20 | latency 100 ms | both spawned |
| PASS | L-100ms+-20-chat | Cross-server chat with 100ms+-20 | latency 100 ms | delivered in 282 ms |
| PASS | L-100ms+-20-block | Cross-server block sync with 100ms+-20 | latency 100 ms | redstone_block visible on server2 after 404 ms |
| PASS | L-100ms+-20-give | Cross-server inventory update with 100ms+-20 | latency 100 ms | arrived after 419 ms |
| PASS | L-150ms+-30-join | Join both servers with 150ms+-30 | latency 150 ms | both spawned |
| PASS | L-150ms+-30-chat | Cross-server chat with 150ms+-30 | latency 150 ms | delivered in 358 ms |
| PASS | L-150ms+-30-block | Cross-server block sync with 150ms+-30 | latency 150 ms | emerald_block visible on server2 after 539 ms |
| PASS | L-150ms+-30-give | Cross-server inventory update with 150ms+-30 | latency 150 ms | arrived after 416 ms |
| PASS | L-200ms+-40-join | Join both servers with 200ms+-40 | latency 200 ms | both spawned |
| PASS | L-200ms+-40-chat | Cross-server chat with 200ms+-40 | latency 200 ms | delivered in 468 ms |
| PASS | L-200ms+-40-block | Cross-server block sync with 200ms+-40 | latency 200 ms | lapis_block visible on server2 after 608 ms |
| PASS | L-200ms+-40-give | Cross-server inventory update with 200ms+-40 | latency 200 ms | arrived after 419 ms |
| PASS | D-reconnect | Both servers reconnect to the Master after the link drops | disconnect | dropped 4 sockets |
| PASS | D-alive | Both servers stay up during the master link drop | disconnect |  |
| PASS | D01 | Servers keep accepting players after master link drop | master link drop | both spawned |
| PASS | D02 | Cross-server chat works after master link drop | master link drop | delivered |
| PASS | C-survivor | Server1 keeps running when Server2 crashes | crash |  |
| PASS | C-master | Master keeps running when Server2 crashes | crash |  |
| PASS | C-recover | Server2 starts again and reconnects to Server1 after the crash | crash |  |
| PASS | D01 | Servers keep accepting players after master link drop | after server crash | both spawned |
| PASS | D02 | Cross-server chat works after master link drop | after server crash | delivered |
