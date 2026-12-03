# Progress (2026-12-03)

Overall completion: 97% (38 of the 39 acceptance areas pass, the last one needs a person with a Minecraft account)
Build status: PASS
Feature parity: 100% ported (149 patches ported, 10 not needed on 1.21.11); 111 of the 149 (74%) verified by tests, 38 compared with upstream by hand only
Tests passed: 186/187 in the final run on the jars in `dist/`. The one failure passed 3 of 3 times when repeated, see TEST_RESULTS.md

Completed:
- Server, API and Master ported to 1.21.11; jars in `dist/` are byte for byte the ones that were tested
- Bugs found by the tests fixed, see "Changes compared with upstream" in PORTING_NOTES.md
- Test environment with scripts in `D:\Serversd\Servers`, deployment instructions and limitations in DEPLOYMENT.md

Remaining:
- A login with a real Minecraft account through the online-mode Velocity proxy (Minecraft 1.21.11 client, `localhost:25565`).
  This also covers chat signing (patch 0132), which the automated clients cannot do.

Blockers: none

Not tested: Minecraft clients of real players in different regions (the latency was simulated), more than 4 players at once,
more than 2 servers, soak runs longer than 30 minutes, Linux, BungeeCord, Bedrock players through Floodgate, third party plugins.

## Working on the source
- Rebuild and redeploy: stop the test servers, then `bash tools/rebuild-jar.sh`. Run single suites with `tools/wan-test.ps1`.
- NEVER run `applyAllPatches` with uncommitted edits in the generated repos (`multipaper-server/src/minecraft/java`,
  `paper-server`, `purpur-server`): it discards them. `tools/rebuild-jar.sh` turns the edits into patch files first.
- Generate FEATURE_PARITY.md and TEST_RESULTS.md with `python tools/parity.py <results dir> [<earlier results dir> ...]`.
