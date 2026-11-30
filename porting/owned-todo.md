# Additions needed in MultiPaper-owned classes (from hook porting)
- MultiPaper.useMasterRegionStorage(): boolean (true when master storage active)
- MultiPaperIO.loadDataAsync(ServerLevel,int,int,MoonriseRegionFileIO.RegionFileType,BiConsumer<CompoundTag,Throwable>,boolean,ca.spottedleaf.concurrentutil.util.Priority) returning ca.spottedleaf.concurrentutil.executor.Cancellable
- ChunkHolder: MultiPaperChunkHandler calls broadcastChangesToOtherServers; blockChanged returns boolean now
- NewChunkHolder (moonrise) fields externalOwner/externalSubscribers/hasExternalLockRequest
- puregero imports: io.papermc.paper.chunk.system.* -> ca.spottedleaf.moonrise.patches.chunk_system.*
- MultiPaper.sendPlayerConnect(UUID) / sendPlayerDisconnect(UUID) overloads (login now registers in PrepareSpawnTask, before ServerPlayer exists)
- PlayerRespawnPacket(ServerPlayer, boolean keepInventory, Entity.RemovalReason, PlayerRespawnEvent.RespawnReason) - new respawn signature
- ServerPlayer.respawnConfig (record) replaces respawnDimension/Position/Forced/Angle for PlayerSetRespawnPosition
- MultiPaperInactiveTracker: use moonrise tracker (EntityTrackerEntity.moonrise$getTrackedEntity, moonrise$tick(nearbyPlayers)), no timings
- Entity serialization is ValueOutput/ValueInput now (TagValueOutput.createWithContext / TagValueInput.create)
- HurtEntityPacket(LivingEntity, DamageSource, float) (CraftEventFactory.entityDamage/blockDamage statics no longer exist)
- Inventory sync redesign for 1.21.11 (armor/offhand live in EntityEquipment now):
  * new interface puregero.multipaper.MultiPaperItemListener { boolean markDirty(); } (ItemStack.listeningComponent type)
  * NonNullListFilter implements MultiPaperItemListener (only Inventory.items uses it now, name "items")
  * new class puregero.multipaper.EquipmentFilter(Player, EntityEquipment) implements MultiPaperItemListener with onSet(EquipmentSlot, ItemStack)
    (sets stack.listeningComponent, marks slot dirty); MultiPaperInventoryHandler/PlayerInventoryUpdatePacket must sync "equipment" by EquipmentSlot
- Mob.restoreLeashFromSave -> Leashable.restoreLeashFromSave(entity, leashData) (static, public)
- Raids: Raid has no id/level; use raid.idOrNegativeOne / Raids.multiPaperGetId(raid); update via Raid.MAP_CODEC + raid.multiPaperCopyFrom(other)
  RaidUpdatePacket.broadcastUpdate(Raid) and RaidJoinPacket.broadcastJoin(Raider, Raid) must find the level themselves (raider.level() / search worlds)
- ChunkHolder access from LevelChunk: chunk.moonrise$getChunkHolder().vanillaChunkHolder (was chunk.playerChunk); NewChunkHolder.vanillaChunkHolder
- PersistentEntitySectionManager is unused by Moonrise: port "send pre-existing entities to subscribers on entity chunk load" into the Moonrise entity-load path if needed (MultiPaperEntitiesHandler)
- MultiPaper.readData/writeData: normalise path separators to '/' (Windows servers + Linux master)
- PlayerCreatePacket: stats json via ServerStatsCounter.toJsonString(); advancements via PlayerAdvancements.generateJson()
- GameRuleUpdatePacket.onGameRuleChange(org.bukkit.World, org.bukkit.GameRule<?>, String serializedValue) (gamerules rewritten in 1.21.11)
- MultiPaperConfigurationLoader: InnerClassFieldDiscoverer moved to io.papermc.paper.configuration.mapping with a static factory (see InnerClassFieldDiscoverer#... line ~85)
- RequestChunkPacket: LightQueue.getChunkFuture gone; with Moonrise/Starlight a FULL chunk is already lit (lighting is a generation step), so the light future can be completed immediately for full chunks
- QueuedChangesMapLong2Object.isQueuedToRemove: unused, not ported
