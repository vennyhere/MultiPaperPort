# Progress

Overall completion: 60% (plain average of: build 100, patches ported 100, patches verified 9, acceptance areas passed 31)
Build status: PASS
Feature parity: 9% verified by tests (14/148); 148/148 ported and compiling, not yet audited hunk by hunk
Tests passed: 61/61 automated checks (12 of 39 acceptance areas pass, 4 partial, 23 not tested)

## State (2026-12-01)
- Server, API and Master compile. Jars in `dist/` are the builds used in the 61/61 run.
- Test environment in `D:\Serversd\Servers` (see its README.md).
- Rebuild and redeploy: stop the servers, then `bash tools/rebuild-jar.sh` (or `tools\cycle.ps1`).

## Fixed by testing (runtime bugs the compile did not show)
Early bootstrap from a netty thread; command registration order; peer handshake read stall; external player
connections without a netty channel; tracker crash in unloaded chunks; ender chest NPE; position sync packet;
ImposterProtoChunk serialisation; undisplayed scoreboard sync; two deadlocks between servers; chunk generation
crash (cause inferred from the crash report: forced chunk unload during generation; not seen since the fix);
stale blocks shown to players.

## Known open items
- Many entity chunk requests time out and fall back to the Master ("sent us an empty entities",
  "Timed out reading ... entities"; about 250 warnings per server in the 16:06 run). Tests pass, but it costs
  latency; one 200 ms test took 6.3 s to deliver an item. Investigate first.
- Deferred forced chunk unload needs ownership-transfer stress tests.
- One bot join failed with ECONNRESET right after the test proxy started (not diagnosed).
- The player list header is sent before the play login packet.

## IMPORTANT workflow notes (read before touching anything)
- NEVER run `applyAllPatches`/`applyAllServerPatches` with uncommitted edits in the generated repos
  (`multipaper-server/src/minecraft/java`, `paper-server`, `purpur-server`): it discards them.
- After editing generated repos: squash into the "multipaper ... File Patches" commit
  (`git reset --soft <file-tag-commit> && git commit --amend --no-edit`, or `./gradlew fixupMinecraftSourcePatches`),
  then `./gradlew rebuildAllServerFilePatches` and commit the main repo.
- Edit scripts used for each step are in `porting/edit-scripts/edits_*.py` (helper `tools/sub.py`, R(path, old, new)).
- `python tools/hunks_for.py <path-substring>` prints every legacy hunk for a target file.

## Next steps (resume here)
1. Investigate the entity request timeouts above.
2. Add tests for the NOT TESTED / PARTIAL areas in TEST_RESULTS.md (ownership and handoff, PvP/knockback,
   projectiles and pearls, block entities, ender chest, redstone, vehicles, dimensions, Master restart,
   duplication, soak and memory).
3. Write the coverage checker: every '+' MultiPaper line in `legacy/patches-1.20.1` maps to the new tree.
4. Check a real online-mode login through Velocity (needs a Minecraft account).
