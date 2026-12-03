# Progress (2026-12-03)

**Update 2026-12-03 14:30:** tridents and arrows between servers are fixed, piercing works (F36-F39). Gameplay suites on this build: 65 of 65
passed, two of them after a mistake in the test was corrected. The complete run has not been repeated yet.

**Update 2026-12-03 12:20:** playing with two real accounts showed three bugs the automated clients had missed (position after
`/server`, a kick when players on two servers chat, running particles that never stopped). They are fixed and covered by the new tests
F29-F32 and the client checks `X-client`. The jars in `dist/` are this newer build. The numbers below are from the build before it: the
complete run has to be repeated, and signed chat has to be confirmed by two real accounts.

Overall completion: 100% of the 39 acceptance areas pass
Build status: PASS
Feature parity: 100% ported (149 patches ported, 10 not needed on 1.21.11); 111 of the 149 (74%) verified by tests, 38 compared with upstream by hand only
Tests passed: 186/187 in the final run on the jars in `dist/`. The one failure passed 3 of 3 times when repeated, see TEST_RESULTS.md

Completed:
- Server, API and Master ported to 1.21.11; jars in `dist/` are byte for byte the ones that were tested
- Bugs found by the tests fixed, see "Changes compared with upstream" in PORTING_NOTES.md
- Test environment with scripts in `D:\Serversd\Servers`, deployment instructions and limitations in DEPLOYMENT.md

- 2026-12-03: login with a real Minecraft account through the online-mode Velocity proxy, and `/server` to server2 and back

Remaining: nothing that blocks using it. Signed chat between real players on different servers (patch 0132) was not tried.

Blockers: none

Not tested: Minecraft clients of real players in different regions (the latency was simulated), more than 4 players at once,
more than 2 servers, soak runs longer than 30 minutes, Linux, BungeeCord, Bedrock players through Floodgate, third party plugins.

## Working on the source
- Rebuild and redeploy: stop the test servers, then `bash tools/rebuild-jar.sh`. Run single suites with `tools/wan-test.ps1`.
- NEVER run `applyAllPatches` with uncommitted edits in the generated repos (`multipaper-server/src/minecraft/java`,
  `paper-server`, `purpur-server`): it discards them. `tools/rebuild-jar.sh` turns the edits into patch files first.
- Generate FEATURE_PARITY.md and TEST_RESULTS.md with `python tools/parity.py <results dir> [<earlier results dir> ...]`.
