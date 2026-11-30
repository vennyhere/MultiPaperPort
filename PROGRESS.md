# Progress

Overall completion: 22%
Build status: Master PASS / Server FAIL (hook porting in progress, owned classes not yet adapted)
Feature parity: 0% verified (server hooks for all 150 patches hand-ported; owned classes, API patches and compile pending)
Tests passed: 0/0

## Done (2026-11-30)
- Upstream analysed: 150 server patches, 9 API patches, Master, protocol (~25k patch lines).
- Backup branch `upstream-1.20.1-backup`; working branch `ver/1.21.11`; legacy patches in `legacy/patches-1.20.1/`.
- Build: paperweight-patcher 2.0.0-beta.19 fork of Purpur ver/1.21.11 (f57bd865), Gradle 9.2.0, Java 21.
- Master + protocol compile (Netty 4.2.7, SnakeYAML 2.5). Jar: MultiPaper-Master/build/libs/multipaper-master-2.12.3-all.jar
- MultiPaper-owned classes (129 files) staged in `multipaper-server/src/main/java/puregero` and `multipaper-api/src/main/java/puregero` (still 1.20.1 APIs).
- Hooks hand-ported (see porting/files-done.txt, persisted as patches in multipaper-server/minecraft-patches + paper-patches):
  chunk system on Moonrise (master-backed RegionFileStorage, event-based IO in MoonriseRegionFileIO, NewChunkHolder
  ownership fields, unloadChunkNowNoSave, transient entities on master, main-thread managedBlock while waiting on master),
  ChunkHolder block sync, ServerChunkCache ownership/locking, LevelTicks tick freezing (ScheduledTick record->class),
  chunk load/unload callbacks, SerializableChunkData (entitiesToLoad/blockEntitiesToLoad, shouldSave, writeForMultiPaper),
  ChunkMap tracker sync, ServerEntity, ServerLevel, ServerPlayer, Entity, ServerGamePacketListenerImpl, PlayerList,
  login registration with master (now in PrepareSpawnTask + Connection), MinecraftServer tick/stop hooks, configs,
  commands, branding, WorldBorder, BlockEntity, pistons partially.

## IMPORTANT workflow notes (read before touching anything)
- NEVER run `applyAllPatches`/`applyAllServerPatches` with uncommitted edits in the generated repos
  (`multipaper-server/src/minecraft/java`, `paper-server`, `purpur-server`): it discards them.
- After editing generated repos: squash into the "multipaper ... File Patches" commit
  (`git reset --soft <file-tag-commit> && git commit --amend --no-edit`, or `./gradlew fixupMinecraftSourcePatches`),
  then `./gradlew rebuildAllServerFilePatches` and commit the main repo.
- Edit scripts used for each step are in `porting/edit-scripts/edits_*.py` (helper `tools/sub.py`, R(path, old, new)).
- `python tools/hunks_for.py <path-substring>` prints every legacy hunk for a target file.

## Next steps (resume here)
1. DONE 2026-11-30: all 141 hooked upstream files processed (porting/files-done.txt, 125 patch files saved).
2. Adapt owned classes (`multipaper-server/src/main/java/puregero`) to 1.21.11 + items in `porting/owned-todo.md`.
3. `./gradlew :multipaper-server:compileJava`, fix errors; then API patches (legacy api/*.patch -> multipaper-api/paper-patches).
4. `./gradlew createMojmapPaperclipJar`, copy jars to dist/, set up D:\Serversd\Servers, run tests.
5. Write a coverage checker: every '+' line with 'MultiPaper' in legacy hunks must map to code in the new tree.

## State at end of session 1 (2026-11-30)
- All server hooks ported (uncompiled). API hunks applied to paper-api (generated repo, committed, NOT yet rebuilt into patches:
  run `./gradlew rebuildPaperApiFilePatches` after squashing into the "multipaper paperApi File Patches" commit).
- `:multipaper-api:compileJava` has 1 error left: paper-api Player.java ~line 621 "cannot find symbol" (likely missing import, e.g. @NotNull/@Nullable in the MultiPaper block).
- Next: fix that, compile server, adapt owned classes per porting/owned-todo.md.
