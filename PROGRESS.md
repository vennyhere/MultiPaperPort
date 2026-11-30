# Progress

Overall completion: 3%
Build status: Master PASS / Server not built yet
Feature parity: 0% verified (0/159 upstream patches ported)
Tests passed: 0/0

## Done
- 2026-11-30: Inspected upstream (150 server patches, 9 API patches, Master, protocol; ~25k patch lines).
- Backup branch `upstream-1.20.1-backup`; legacy patches moved to `legacy/patches-1.20.1/`.
- New build: paperweight-patcher 2.0.0-beta.19 fork of Purpur ver/1.21.11, Gradle 9.2.0, Java 21.
- Master + protocol compile on Java 21 (Netty 4.2.7, SnakeYAML 2.5).
- Extracted all 129 MultiPaper-owned source files (final 1.20.1 state) into `work/mp-own/`.

## Next steps (resume here)
1. `./gradlew applyAllServerPatches` must have produced `multipaper-server/src/minecraft`, `paper-server`, `purpur-server`.
2. Verify the unmodified base compiles (`./gradlew :multipaper-server:compileJava`).
3. Run `python tools/port_apply.py` to fuzz-apply legacy hunks; resolve rejects in `work/rejects/`.
4. Copy `work/mp-own/server/src/main/java/puregero` into `multipaper-server/src/main/java` and fix to 1.21.11 APIs.
5. Compile, fix, commit in generated repos, `rebuildAllServerPatches`.
