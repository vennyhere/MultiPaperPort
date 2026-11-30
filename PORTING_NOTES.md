# Porting notes (MultiPaper 1.20.1 -> 1.21.11)

## Build layout (new)
- paperweight-patcher **2.0.0-beta.19**, Gradle **9.2.0** wrapper, Java toolchain **21** (JDK 21 at
  `C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot`; set `JAVA_HOME` to it before running gradlew).
- MultiPaper is now a **fork of Purpur** `ver/1.21.11` (ref in `gradle.properties: purpurRef`), modelled on
  DivineMC's fork-of-Purpur layout:
  - `multipaper-server/build.gradle.kts.patch`  patch on `purpur-server/build.gradle.kts` (registers the
    `multipaper` fork, adds deps: protocol project, zstd-jni).
  - `multipaper-api/build.gradle.kts.patch`     patch on `purpur-api/build.gradle.kts`.
  - `multipaper-server/minecraft-patches/{sources,features}` MC source patches (per-file / feature).
  - `multipaper-server/paper-patches/{files,features}` patches on Paper/CraftBukkit sources.
  - `multipaper-server/purpur-patches/...` patches on Purpur's own sources.
  - `multipaper-api/paper-patches`, `multipaper-api/purpur-patches` API patches.
  - `multipaper-server/src/main/java/puregero/...` MultiPaper-owned classes (were "new file" hunks in the
    old patches; kept as plain sources now).
  - `build-data/multipaper.at` access transformers.
- Generated (git-ignored) dirs: `paper-api/ purpur-api/ paper-server/ purpur-server/ multipaper-server/src/minecraft`.
- Old upstream build: branch `upstream-1.20.1-backup`; old patches kept in `legacy/patches-1.20.1/`.
- `work/` (git-ignored): reference clones (Purpur 1.21.11, DivineMC) and `work/mp-own/` = the final
  1.20.1 state of every MultiPaper-owned file, extracted with `git apply --include=src/main/java/puregero/*`.

## Commands
```
$env:JAVA_HOME="C:\Program Files\Eclipse Adoptium\jdk-21.0.10.7-hotspot"
./gradlew applyAllPatches          # purpur + server patches
./gradlew :multipaper-master:shadowJar
./gradlew createMojmapPaperclipJar # server jar
./gradlew rebuildAllServerPatches  # after committing edits in the generated repos
```

## Key 1.20.1 -> 1.21.11 API changes affecting MultiPaper
(filled in as encountered)
- Paper chunk system replaced by Moonrise (`ca.spottedleaf.moonrise.*`): ChunkHolderManager, NewChunkHolder,
  RegionizedPlayerChunkLoader, MoonriseRegionFileIO replace the old io.papermc.paper.chunk.system.* classes.
- SnakeYAML 2.x: `new SafeConstructor(new LoaderOptions())`.
- Netty 4.2 in Master/protocol.

## Upstream hunks intentionally not ported (with reason)
- 0001 decompile fixes: not needed, 1.21.11 sources compile.
- 0005 keepSpawnLoaded=false: spawn chunks no longer exist in 1.21.9+.
- 0044 conduit target UUID: vanilla now stores an EntityReference (UUID) itself.
- 0036 horse armour equip sound on load: vanilla loads equipment without onEquipItem now.
- 0070 dispenser debug log: hardcoded coordinates for one upstream test world (debug-only).
- 0096 spawner-state only when spawning: perf-only; Paper's 1.21.11 spawning code needs the state for
  category filtering every tick, skipping it would risk NPEs. Revisit after tests.
- 0100 timings for inactive tracker: Paper removed Timings.
- 0139 anvil enchant order dupe: enchantments are an unordered data component now (no NBT order desync).
- Paper LOCALE_ATTRIBUTE guard in ServerPlayer (0027): attribute is no longer set from ServerPlayer.
- 0016 RegionFile.hasChunk/close hacks and ChunkMap "chunk status from disk": no local RegionFile objects
  are created any more because RegionFileStorage (moonrise$ read/write + read/write) redirects to the master.
