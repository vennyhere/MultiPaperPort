import sys; sys.path.insert(0,'tools'); from sub import *
R('M:network/protocol/game/ClientboundBlockEntityDataPacket.java','''    public static ClientboundBlockEntityDataPacket create(BlockEntity blockEntity, BiFunction<BlockEntity, RegistryAccess, CompoundTag> dataGetter) {
        RegistryAccess registryAccess = blockEntity.getLevel().registryAccess();
        return new ClientboundBlockEntityDataPacket(blockEntity.getBlockPos(), blockEntity.getType(), blockEntity.sanitizeSentNbt(dataGetter.apply(blockEntity, registryAccess))); // Paper - Sanitize sent data
    }''','''    public static ClientboundBlockEntityDataPacket create(BlockEntity blockEntity, BiFunction<BlockEntity, RegistryAccess, CompoundTag> dataGetter) {
        return create(blockEntity, dataGetter, true); // MultiPaper - Sanitize sent data (Paper compatibility)
    }

    // MultiPaper start - Skip nbt sanitization when syncing between servers
    public static ClientboundBlockEntityDataPacket create(BlockEntity blockEntity, BiFunction<BlockEntity, RegistryAccess, CompoundTag> dataGetter, boolean sanitizeNbt) {
        RegistryAccess registryAccess = blockEntity.getLevel().registryAccess();
        CompoundTag tag = dataGetter.apply(blockEntity, registryAccess);
        return new ClientboundBlockEntityDataPacket(blockEntity.getBlockPos(), blockEntity.getType(), sanitizeNbt ? blockEntity.sanitizeSentNbt(tag) : tag); // Paper - Sanitize sent data
    }
    // MultiPaper end - Skip nbt sanitization when syncing between servers''')
R('M:server/level/ChunkHolder.java','ClientboundBlockEntityDataPacket.create(blockEntity, BlockEntity::saveWithFullMetadata, false)','ClientboundBlockEntityDataPacket.create(blockEntity, (be, registries) -> be.saveWithFullMetadata(registries), false)')
F='M:server/level/ServerChunkCache.java'
R(F,'''        for (ChunkHolder chunkHolder : this.chunkHoldersToBroadcast) {
            LevelChunk tickingChunk = chunkHolder.getChunkToSend(); // Paper - rewrite chunk system''','''        for (ChunkHolder chunkHolder : this.chunkHoldersToBroadcast) {
            LevelChunk tickingChunk = chunkHolder.moonrise$getRealChunkHolder().externalSubscribers.isEmpty() ? chunkHolder.getChunkToSend() : chunkHolder.moonrise$getFullChunk(); // Paper - rewrite chunk system // MultiPaper - other servers need changes even when the chunk isn't sendable to players''')
R(F,'''        for (int i = 0; i < size; ++i) {
            world.tickChunk(raw[i], randomTickSpeed);
''','''        for (int i = 0; i < size; ++i) {
            // MultiPaper start - Lock entity ticking chunks, and don't tick this chunk if we don't own it
            final ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder multiPaperHolder = raw[i].moonrise$getChunkHolder();
            if (multiPaperHolder != null && !multiPaperHolder.hasExternalLockRequest) puregero.multipaper.MultiPaper.lockChunk(multiPaperHolder);
            if (puregero.multipaper.MultiPaper.isChunkLocal(raw[i])) {
            // MultiPaper end
            world.tickChunk(raw[i], randomTickSpeed);
            } // MultiPaper
''')
R(F,'''    private void tickSpawningChunk(LevelChunk chunk, long timeInhabited, List<MobCategory> spawnCategories, NaturalSpawner.SpawnState spawnState) {
''','''    private void tickSpawningChunk(LevelChunk chunk, long timeInhabited, List<MobCategory> spawnCategories, NaturalSpawner.SpawnState spawnState) {
        if (!puregero.multipaper.MultiPaper.isChunkLocal(chunk)) return; // MultiPaper - Don't tick this chunk if we don't own it
''')
