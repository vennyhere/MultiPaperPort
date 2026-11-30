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
