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

## Owned-class redesigns for 1.21.11 (session 2, 2026-12-01)
- **Inventory sync**: armor/offhand moved from `Inventory` lists into `EntityEquipment` (1.21.5). `EquipmentFilter`
  (hooked into `EntityEquipment.set`) exposes them as the old `armor` (feet, legs, chest, head) and `offhand`
  components via `NonNullListFilter.ofView`, so the inter-server protocol keeps the 1.20 slot layout.
  `MultiPaperItemListener` replaces the old `NonNullListFilter` reference stored on `ItemStack`.
- **Items/entities/effects/raids/tick lists** are serialised with codecs (`ItemStack.OPTIONAL_CODEC`,
  `MobEffectInstance.CODEC`, `Raid.MAP_CODEC`, `SavedTick` codecs) and `TagValueOutput`/`TagValueInput`
  (`util/ItemNbt`, `util/EntityNbt`) because `save(CompoundTag)`/`load(CompoundTag)` no longer exist.
- **Packets** between servers use the bound game protocol codecs (`util/PacketSerializer`), replacing
  `ConnectionProtocol` ids + `Packet#write`. `PlayerActionPacket` accepts common serverbound packets
  (client information moved to the common protocol).
- **Peer handshake**: the `ClientIntentionPacket` is encoded with `HandshakeProtocols.SERVERBOUND`; the receiving
  side must re-enable `autoRead` because `ProtocolSwapHandler` pauses reading after the terminal handshake packet.
- **Damage**: CraftBukkit's static `entityDamage`/`blockDamage` were replaced by `DamageSource#eventEntityDamager`/
  `eventBlockDamager`; `HurtEntityPacket` carries those, `DamageSourceSerializer` carries `knownCause`,
  critical, scissors and stonecutter (sweep/melting/poison are now known causes). Damage is applied through
  `hurtServer`.
- **Respawn**: `PlayerRespawnPacket` now forwards the respawn arguments and the owning server runs
  `PlayerList#respawn` itself (the respawn position is computed inside respawn since 1.21).
- **Raids** no longer know their level; `Raid.multiPaperLevel` is set when the raid ticks or is created.
- **Scheduling**: Paper removed `CraftScheduler#scheduleInternalTask` and `MCUtil.scheduleTask`;
  `MultiPaperScheduler` runs delayed tasks at the end of each tick from `MultiPaper.tick()`.
- **Light**: the old Starlight `lightQueue.getChunkFuture` is replaced by
  `ServerLightQueue#multiPaperGetChunkFuture` (hook in Moonrise's `StarLightInterface`).
- **Chunk transfer**: `SerializableChunkData.copyOf(level, chunk).write()` / `parse(...).read(...)` replace
  `ChunkSerializer`; an `ImposterProtoChunk` is unwrapped before serialising.
- **External block updates** use `UPDATE_SKIP_ON_PLACE | UPDATE_SKIP_BLOCK_ENTITY_SIDEEFFECTS` (old
  `setBlockState(pos, state, false, false)`): the owning server already ran the side effects.
- **Tracker**: `MultiPaperInactiveTracker` drives Moonrise's `moonrise$tick(nearbyPlayers)`; Moonrise's tracker tick
  skips entities without chunk data (external players standing in chunks this server hasn't loaded).
- **Scoreboards**: besides the upstream `broadcastAll` hook, objectives/scores that are not displayed are synced too
  (vanilla only sends packets for displayed objectives, which left new objectives unsynced).
- `MinecraftServer` is no longer touched from netty threads before bootstrap (`MultiPaper.minecraftServer`), and
  MultiPaper's commands are registered after the plugin manager exists.
- The fletching table check in `BlockBehaviour` was dropped: 1.21.11 has no `FletchingTableBlock` and the table has
  no menu.
