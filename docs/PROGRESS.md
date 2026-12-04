# Progress (2026-12-04)

Overall completion: 100% of the 44 acceptance areas pass
Build status: PASS
Feature parity: 100% ported (149 patches ported, 10 not needed on 1.21.11); 112 of the 149 (75%) verified by tests, 37 compared with upstream by hand only
Tests passed: 239/239 in one complete run on the final jars

The runs before it each found rare bugs, which are fixed: 245/248 (chunks changed their owner while servers were cut off), 230/233
(placing a block right after an item change, fall damage of smash attacks, slow chunks after a teleport), 231/233 (dropped items at the border
could be merged by two servers at once and were lost), 251/252 (a mistake in the test C09). Runs that were stopped at a bug found the rest: a trident
that flew on after a hit, too little damage to the ender dragon from the other server (F18), block changes lost when made twice quickly (C07, now F45).

Completed:
- Server, API and Master ported to 1.21.11
- Bugs found by the tests fixed, see "Changes compared with upstream" in PORTING_NOTES.md
- Test environment with scripts in `D:\Serversd\Servers`, deployment instructions and limitations in DEPLOYMENT.md

- 2026-12-03: login with a real Minecraft account through the online-mode Velocity proxy, and `/server` to server2 and back

Remaining: nothing known

Blockers: none

Not tested: Minecraft clients of real players in different regions (the latency was simulated), more than 4 players at once,
more than 2 servers, soak runs longer than 30 minutes (20 minutes on the final jars), Linux, BungeeCord, Bedrock players through Floodgate, third party plugins.

## Working on the source
- Rebuild and redeploy: stop the test servers, then `bash tools/rebuild-jar.sh`. Run single suites with `tools/wan-test.ps1`.
- NEVER run `applyAllPatches` with uncommitted edits in the generated repos (`multipaper-server/src/minecraft/java`,
  `paper-server`, `purpur-server`): it discards them. `tools/rebuild-jar.sh` turns the edits into patch files first.
- Generate FEATURE_PARITY.md and TEST_RESULTS.md with `python tools/parity.py <results dir> [<earlier results dir> ...]`.
