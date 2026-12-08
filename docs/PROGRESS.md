# Progress (2026-12-08)

Overall completion: 100% of the 44 acceptance areas pass
Build status: PASS
Feature parity: 100% ported (149 patches ported, 10 not needed on 1.21.11); 112 of the 149 (75%) verified by tests, 37 compared with upstream by hand only
Tests passed: on the jars of 2026-12-04 (server 0f0b15a1, Master 17f1ae3e), 217/219 in the complete run `20261204-222409`, which stopped when the
latency proxy stopped (the 2 failures are from that). The stages after it ran on the same jars in `20261208-114010` (84/85, 10 minutes of soak; V05 checked
too early, the test waits now) and `20261208-121929` (voice chat, 33/33). Before that, 239/239 on beta 3.

The runs before it each found rare bugs, which are fixed: 245/248 (chunks changed their owner while servers were cut off), 230/233
(placing a block right after an item change, fall damage of smash attacks, slow chunks after a teleport), 231/233 (dropped items at the border
could be merged by two servers at once and were lost), 251/252 (a mistake in the test C09). Runs that were stopped at a bug found the rest: a trident
that flew on after a hit, too little damage to the ender dragon from the other server (F18), block changes lost when made twice quickly (C07, now F45).

Completed:
- Server, API and Master ported to 1.21.11
- Bugs found by the tests fixed, see "Changes compared with upstream" in PORTING_NOTES.md
- Test environment with scripts in `D:\Serversd\Servers`, deployment instructions and limitations in DEPLOYMENT.md

- 2026-12-03: login with a real Minecraft account through the online-mode Velocity proxy, and `/server` to server2 and back

Remaining: the upstream issues #409, #322 and #283 (see PORTING_NOTES.md). The user dropped the WAN optimizations and the rest of the bug backlog on 2026-12-04.

Blockers: none

Not tested: Minecraft clients of real players in different regions (the latency was simulated), more than 4 players at once,
more than 2 servers, soak runs longer than 30 minutes (20 minutes on the final jars), Linux, BungeeCord, Bedrock players through Floodgate, third party plugins.

## Working on the source
- Rebuild and redeploy: stop the test servers, then `bash tools/rebuild-jar.sh`. Run single suites with `tools/wan-test.ps1`.
- NEVER run `applyAllPatches` with uncommitted edits in the generated repos (`multipaper-server/src/minecraft/java`,
  `paper-server`, `purpur-server`): it discards them. `tools/rebuild-jar.sh` turns the edits into patch files first.
- Generate FEATURE_PARITY.md and TEST_RESULTS.md with `python tools/parity.py <results dir> [<earlier results dir> ...]`.
