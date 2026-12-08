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
- The 10 patches that are not needed any more are listed with their reasons in FEATURE_PARITY.md (status OBSOLETE).
- 0100 timings for the inactive tracker: Paper removed Timings.
- Paper LOCALE_ATTRIBUTE guard in ServerPlayer (0027): the attribute is no longer set from ServerPlayer.
- 0016 RegionFile.hasChunk/close hacks and ChunkMap "chunk status from disk": no local RegionFile objects
  are created any more because RegionFileStorage (moonrise$ read/write + read/write) redirects to the master.
- 0097 Starlight save marks: light updates mark chunks through `ChunkHolder.sectionLightChanged`, the hook is there now.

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

## Changes compared with upstream (bugs found by the tests, 2026-12-01/02)
These work differently from upstream on purpose. Upstream has the same weaknesses on 1.20.1 unless noted.
- **Chunks generated by two servers at once.** Upstream removes its half generated chunk holder when another server has a
  full chunk (`unloadChunkNowNoSave`). Moonrise crashes on that ("Missing chunkholder when required"). `NewChunkHolder.multiPaperReload`
  now drops the chunk inside its holder and loads it again, and waits until no neighbour is being generated from it.
  If both servers finish the same chunk, `MultiPaperGeneratedChunkHandler` lets one of them change its chunk into the version of
  the other (the server whose name sorts first wins) and removes its own animals. `WorldGenRegion.ensureCanWrite` protects
  finished neighbours from late features.
- **Waiting for each other's chunks.** A server that cannot send a chunk within 1 second says so (upstream: 15 seconds). When both
  servers wait for the same chunk, one answers immediately. This removed stalls of 15 seconds in new terrain.
- **Entity requests.** `RequestEntitiesPacket` answers at once from data that is still being loaded, or says it has none. Before that,
  hundreds of requests per minute ran into a timeout and fell back to the Master. Subscriptions that were never cancelled are cleaned
  up in `onChunkHolderRemoved`.
- **Peer connection.** `ExternalServerConnection` is a session that survives a lost TCP connection: packets are numbered and
  confirmed (`LinkAckPacket`), and after reconnecting (`resume=<session>` in the handshake, `LinkResumePacket`) the missing ones are
  sent again. Upstream never reconnects until a server restarts.
- **Master connection.** Network threads never wait for the Master any more, this could deadlock the reconnect. When a server reconnects
  before the Master has noticed the lost connection, the new connection takes over its locks and subscriptions
  (`ServerConnection.takeOver`, `ReconnectedMessage`). Players are registered again after a Master restart.
- **Compression between servers.** Bytes that arrive together with `SetCompressionPacket` are decompressed as well (upstream waits
  100 ms and hopes), and `PacketConsolidationHandler` releases its buffers.
- **Inventories.** When two servers change the same slot at once, the merged result is sent back to the other server.
- **Items and experience orbs.** A server ignores updates from other servers for items it owns. Old updates could undo a merge. Only the owner merges an item or orb, or lets a hopper or mob take it. Otherwise two servers could merge two items into each other at the same time, and both were lost. Upstream only had this rule for orbs in `CraftEventFactory`.
- **Pistons.** `PistonMoveBlockStartPacket`/`EndPacket` keep the moved blocks when the ownership changes during the move.
  The head that a piston puts where another server's block was stays: the other server's "there's air now" arrives later and used to
  remove it (`shouldKeepHead`).
- **Raids** that another server stops (difficulty, game rule) also remove their boss bar from the players.
- **Switching servers.** The Master is told that a player left only after all their data is stored, and the next server waits for that
  (`MultiPaper.waitForPlayerConnect`) before it loads them.
- **Chat** for a player of another server is sent as a `PlayerChatMessagePacket`; the player's own server numbers and packs it. Since 1.21.5
  clients disconnect when the numbers have a gap. This replaces upstream's `AddPendingMessagePacket`.
- **Entity data** that returns to its default is sent to players as well, and another server cannot change sprinting, sneaking, swimming
  and gliding of a player.
- **Projectiles** that hit a player or mob of another server are handled by the server where they fly. Upstream forwards the hit but
  still runs the rest of `onHit`, so potions, wind charges and fireballs went off on both servers. Only arrows and tridents are forwarded.
- **Arrows and tridents** hitting an entity of another server wait until that server has answered (`ProjectileHitResultPacket`). Upstream
  let them fly on through the target. The hit is sent after the full entity if the arrow has just crossed the border.
- **Piercing** works again. Upstream disabled it because of an endless loop: the second hit of an arrow returned without remembering
  the entity. The pierced entities are sent along when an arrow changes servers.
- **Positions of entities between servers** are absolute (`ClientboundEntityPositionSyncPacket`). Relative moves were added to a copy that
  had been moved in the meantime, which put it several blocks off for up to 20 seconds.
- **Projectiles, items, orbs, TNT and falling blocks of another server** are sent to players when an update arrives, not again every 10 or
  20 ticks. The old position made arrows jump back by up to a second of flight (`isMovedByOtherServer`).

- **`/tick`** and the tick manager of the API apply to all servers (`TickStatePacket`). A server that starts later joins in. Every server
  runs its own sprint.
- **State of the world**: weather, gamerules, difficulty, spawn and border are only broadcast when they change, and a starting server reads
  them from a `level.dat` that can be some minutes old. When two servers connect, the one that has run longer now sends them to the other
  one (`WorldStatePacket`). Forced chunks (`/forceload`) and stopwatches are sent as well, upstream never synced them.
- **Weather** packets only go to the players of the own server. Upstream sent the rain level of every server to every player, so it jumped.
- **World spawn**: 1.21.9+ remembers in which world players without a bed respawn. Setting the spawn of a world on another server also moved
  players there, `SpawnUpdatePacket` now carries that world separately. Spawns set by plugins are synced too.
- **World border**: since 1.21.11 it is one of the world's data files. A server dropped its border object when another one had saved the
  file, and the new object was neither synced nor saved. Only maps are read again now (`DimensionDataStorage.multiPaperRemoveFromCache`).
  Loading the border no longer counts as a change, and the damage and its buffer are synced (`WorldBorderDamagePacket`).
- **Advancements and statistics**: revoking an advancement and setting a statistic to a fixed value are sent as well, upstream only sends
  grants and increases.
- **`Entity.setVelocity`** on an entity of another server is sent to that server (`AddDeltaMovementPacket` with `set`).
- **Long interruptions between servers.** A server keeps the packets for as long as the Master sees the other one running, up to a million
  (`multipaper.peer.maxunconfirmedpackets`). Without the Master it gives up after 60 seconds (`multipaper.peer.resumetimeout`, milliseconds).
  Then the side that had opened the connection tries a new one every 5 seconds, and `MultiPaperResyncHandler` continues with the chunks and
  entities of the owner. If nobody owns a chunk, the server whose name comes first decides.
- **Long Master outages.** While the server waits, `MultiPaperConnection.pauseWatchdog` keeps the spigot watchdog quiet and pings the players,
  whose clients and proxies would time out after 30 seconds.
- **Master password** (optional). `HelloMessage` carries an HMAC of the server's name and id. The Master ignores everything before a correct one.

- **Signs** use the chunk of the sign, not of the player, to find the server that must handle the edit.
- **Points of interest**: whether a section is part of a village is updated when another server's villager claims a job site.
- **File sync** compares paths with forward slashes, it never matched a directory on Windows.
- **Static "I'm applying an update" flags** are reset in `finally` blocks, an exception could switch off syncing for good.
- **Master**: the proxy address is optional (`[address:]port`), concurrent maps for subscriptions.
- Two servers without a connection to each other took over each other's chunks when a contraption ran across the border, although their
  copy was outdated: changes made in the meantime were lost. A server now only takes over chunks of servers it is connected to (C09).
- Chunk reads that were waiting for a server that crashed are tried again as soon as it is known to be gone, not after 20 seconds. They
  blocked other chunks, so the main thread of the remaining server could stand still for that long.
- Removing a lead on one server left invalid leash data on the others, which made saving the animal fail there. Boats, which can be leashed
  since 1.21.6, threw an exception instead of being synced (F12).
- An item that crossed a chunk border and was merged into another one in the same tick was sent as an empty entity.
- A position for an entity that has not arrived yet is tried again a tick later. It is ignored now if the entity has arrived in the meantime and
  belongs to this server or is a projectile: it is older than the entity, and put tridents and arrows back after they had hit a player.
- A block that a command or plugin changed twice in the chunk of another server could lose the second change: the owner sends the first one back,
  and it replaced the second one before that had been sent. Unsent changes of the same block are sent first now (F45).
- **Damage that an entity changes itself** (ender dragon, rolled-up armadillo) is changed by its owner only. `HurtEntityPacket` carries the
  original damage and the part of the dragon that was hit, otherwise the dragon took 2.5 instead of 6 damage from the other server.
- Placing a block in another server's chunk was forwarded by the network thread, before the main thread had handled the change of the held
  item that came right before it. Scrolling and clicking at once used the old item there. It is now forwarded by the main thread, after the
  changes of the inventory (F10).
- With latency, a player could land before the other server had answered a mace attack, and took the fall damage that the smash cancels.
  The player's own server now cancels it when it forwards the attack (M08).
- The event based IO ignored it when the priority of a chunk was raised later. After a teleport the main thread waited for the chunk the
  player stands in until hundreds of others had been read, with 100 ms to the Master for more than 10 seconds (`MultiPaperIO.raisePriority`).

- **End gateways (#405)** in chunks of another server did nothing: the player's own server has to use them, like the other portals (G397).
- **Passengers of a boat that a player of another server steers (#398)** couldn't get out. The tracker only sent what the server of the driver
  knew about them, so nobody heard that they were sneaking. A player is now always updated by their own server. Getting in or out by a command or
  plugin is sent to the owner of the vehicle as well (G398).
- The speed of fireballs, wither skulls and wind charges is sent in a bundle, which can't be encoded. The parts are sent instead (G900).
- **Containers at the border (#205)**: a new owner of a chunk waits for the last changes of the previous one (`ChunkHandoverPacket`), and a server that only
  changed the block state of a container of another server doesn't send its old contents (G205).
- A teleport to chunks that still have to load didn't reach the other servers until they had loaded.
- **Simple Voice Chat** (`voicechat/`): the server of the speaker decides who hears them and sends the sound to the servers of the listeners,
  groups and states are synced as player data. Nothing is loaded when the plugin isn't installed.
- **Resource packs** (`MultiPaperResourcePackHandler`): what the client has answered is kept in the player data, and the same pack isn't sent again.

Upstream issues that are still open: the boss bar of a wither only follows the hits of one server (#409), monsters don't spawn around a
player in chunks of another server (#322), and the chest of a llama can't be opened while riding it (#283). `issues.js` has a test for each, they fail.

## Test tools
See `D:\Serversd\Servers\README.md`. `tools/audit.py` (symbol coverage of upstream hunks), `tools/parity.py` (generates
FEATURE_PARITY.md and TEST_RESULTS.md), `tools/wan-test.ps1` and `tools/fresh-test.ps1` (rebuild and run single suites),
`tools/ledger.py` (follow every item during a soak with `--ledger`).
