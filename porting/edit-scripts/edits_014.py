import sys; sys.path.insert(0,'tools'); from sub import *
B='multipaper-server/src/minecraft/java/ca/spottedleaf/moonrise/patches/chunk_system/'
N=B+'scheduling/NewChunkHolder.java'
H=B+'scheduling/ChunkHolderManager.java'
R(N,'''    public final ChunkTaskScheduler scheduler;
''','''    public final ChunkTaskScheduler scheduler;

    public puregero.multipaper.@org.jspecify.annotations.Nullable ExternalServer externalOwner; // MultiPaper - Chunk owner
    public final java.util.Set<puregero.multipaper.ExternalServer> externalSubscribers = java.util.concurrent.ConcurrentHashMap.newKeySet(); // MultiPaper - Chunk subscribers
    public volatile boolean hasExternalLockRequest = false; // MultiPaper - Have we sent a request to lock this chunk?
    public final java.util.Set<puregero.multipaper.ExternalServer> externalEntitiesSubscribers = java.util.concurrent.ConcurrentHashMap.newKeySet(); // MultiPaper - Entities subscribers
''')
R(N,'''                this.pendingEntityChunk = result.left() == null ? EMPTY_ENTITY_CHUNK : result.left();
                if (result.right() != null) {''','''                this.pendingEntityChunk = result.left() == null ? EMPTY_ENTITY_CHUNK : result.left();
                puregero.multipaper.MultiPaper.runSync(() -> ((ca.spottedleaf.moonrise.patches.chunk_system.level.ChunkSystemServerLevel) this.world).moonrise$getChunkTaskScheduler().chunkHolderManager.getOrCreateEntityChunk(this.chunkX, this.chunkZ, false)); // MultiPaper - we can't leave entities cached in nbt. We need all entities accessible in case another server updates the entities in the chunk
                if (result.right() != null) {''')
R(N,'''    private ChunkAccess currentChunk;
''','''    private ChunkAccess currentChunk;

    // MultiPaper start - listen for loading of the current chunk
    private java.util.concurrent.CompletableFuture<ChunkAccess> onCurrentChunkLoaded;
    public java.util.concurrent.CompletableFuture<ChunkAccess> onCurrentChunkLoaded() {
        if (!this.hasGenerationTask()) {
            if (this.onCurrentChunkLoaded == null || (this.onCurrentChunkLoaded.isDone() && this.onCurrentChunkLoaded.getNow(null) != this.currentChunk)) {
                this.onCurrentChunkLoaded = java.util.concurrent.CompletableFuture.completedFuture(this.currentChunk);
            }
            return this.onCurrentChunkLoaded;
        }

        if (this.onCurrentChunkLoaded == null || this.onCurrentChunkLoaded.isDone()) {
            this.onCurrentChunkLoaded = new java.util.concurrent.CompletableFuture<>();
        }

        return this.onCurrentChunkLoaded;
    }
    // MultiPaper end - listen for loading of the current chunk
''')
R(N,'''    void unloadStage2(final UnloadState state) {
        this.unloadState = null;
        final ChunkAccess chunk = state.chunk();
        final ChunkEntitySlices entityChunk = state.entityChunk();
        final PoiChunk poiChunk = state.poiChunk();

        final boolean shouldLevelChunkNotSave = PlatformHooks.get().forceNoSave(chunk);
''','''    void unloadStage2(final UnloadState state) { this.unloadStage2(state, false); } // MultiPaper - add option to not save chunk
    void unloadStage2(final UnloadState state, final boolean doNotSaveChunk) { // MultiPaper - add option to not save chunk
        this.unloadState = null;
        final ChunkAccess chunk = state.chunk();
        final ChunkEntitySlices entityChunk = state.entityChunk();
        final PoiChunk poiChunk = state.poiChunk();

        final boolean shouldLevelChunkNotSave = doNotSaveChunk || PlatformHooks.get().forceNoSave(chunk); // MultiPaper - add option to not save chunk
''')
R(N,'''            if (chunk instanceof LevelChunk levelChunk) {
                this.world.unload(levelChunk);
            }

            this.asyncCompleteUnloadTask(MoonriseRegionFileIO.RegionFileType.CHUNK_DATA, chunkWrite[0]);''','''            if (chunk instanceof LevelChunk levelChunk) {
                this.world.unload(levelChunk);
            }

            puregero.multipaper.MultiPaperChunkHandler.onChunkUnload(this, chunk, entityChunk); // MultiPaper

            this.asyncCompleteUnloadTask(MoonriseRegionFileIO.RegionFileType.CHUNK_DATA, chunkWrite[0]);''')
R(N,'''            final Completable<CompoundTag>[] entityWrite = new Completable[1];
            this.saveEntities(entityChunk, true, entityWrite);
''','''            final Completable<CompoundTag>[] entityWrite = new Completable[1];
            if (!doNotSaveChunk) // MultiPaper - add option to not save chunk
            this.saveEntities(entityChunk, true, entityWrite);
''')
R(N,'''            this.asyncCompleteUnloadTask(MoonriseRegionFileIO.RegionFileType.ENTITY_DATA, entityWrite[0]);
        }''','''            this.asyncCompleteUnloadTask(MoonriseRegionFileIO.RegionFileType.ENTITY_DATA, entityWrite[0]);
            puregero.multipaper.MultiPaperEntitiesHandler.onEntitiesUnload(this); // MultiPaper
        }''')
R(N,'''        this.lastChunkCompletion = completion;

        final ChunkStatus requestedGenStatus = this.requestedGenStatus;''','''        this.lastChunkCompletion = completion;
        puregero.multipaper.MultiPaper.getConnection().send(new puregero.multipaper.mastermessagingprotocol.messages.masterbound.SubscribeChunkMessage(this.world.getWorld().getName(), this.chunkX, this.chunkZ)); // MultiPaper - ensure we're subscribed to this chunk

        final ChunkStatus requestedGenStatus = this.requestedGenStatus;''')
R(N,'''            // reached final stage, so stop scheduling now
            this.setPriority(null);
            this.checkUnload();

            this.scheduleNeighbours(needsScheduling, scheduleList);
        }
    }''','''            // reached final stage, so stop scheduling now
            this.setPriority(null);
            this.checkUnload();

            this.scheduleNeighbours(needsScheduling, scheduleList);
        }

        // MultiPaper start - listen for loading of the current chunk
        final java.util.concurrent.CompletableFuture<ChunkAccess> multiPaperLoadFuture = this.onCurrentChunkLoaded;
        if (multiPaperLoadFuture != null && !multiPaperLoadFuture.isDone() && !this.hasGenerationTask()) {
            multiPaperLoadFuture.completeAsync(() -> this.currentChunk, this.world.getServer()::scheduleOnMain);
        }
        // MultiPaper end - listen for loading of the current chunk
    }''')
R(N,'''            final SerializableChunkData chunkData = SerializableChunkData.copyOf(this.world, chunk);
            PlatformHooks.get().chunkSyncSave(this.world, chunk, chunkData);''','''            if (unloading) puregero.multipaper.MultiPaper.willSaveChunk(this.world, this.chunkX, this.chunkZ); // MultiPaper
            final SerializableChunkData chunkData = SerializableChunkData.copyOf(this.world, chunk);
            PlatformHooks.get().chunkSyncSave(this.world, chunk, chunkData);''')
R(N,'''                final CompoundTag save = entities.save();
                if (save == null) {
                    // we have no entities to add to the existing chunk
                    return false;
                }
                final Completable<CompoundTag> mergeFrom''','''                final CompoundTag save = entities.save();
                if (save == null) {
                    // we have no entities to add to the existing chunk
                    return false;
                }
                // MultiPaper start - Process transient entity chunks on the master, it holds the authoritative copy
                if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                    save.putBoolean("multipaper.transient", true);
                    puregero.multipaper.MultiPaperEntitiesHandler.willWriteEntities(this);
                    MoonriseRegionFileIO.scheduleSave(this.world, this.chunkX, this.chunkZ, save, MoonriseRegionFileIO.RegionFileType.ENTITY_DATA);
                    this.lastEntitySaveNull = false;
                    if (entitySave != null) {
                        entitySave[0] = Completable.completed(save);
                    }
                    return true;
                }
                // MultiPaper end - Process transient entity chunks on the master
                final Completable<CompoundTag> mergeFrom''')
R(N,'''            MoonriseRegionFileIO.scheduleSave(this.world, this.chunkX, this.chunkZ, save, MoonriseRegionFileIO.RegionFileType.ENTITY_DATA);
            this.lastEntitySaveNull = save == null;
            if (entitySave != null) {
                entitySave[0] = Completable.completed(save);
            }''','''            puregero.multipaper.MultiPaperEntitiesHandler.willWriteEntities(this); // MultiPaper
            MoonriseRegionFileIO.scheduleSave(this.world, this.chunkX, this.chunkZ, save, MoonriseRegionFileIO.RegionFileType.ENTITY_DATA);
            this.lastEntitySaveNull = save == null;
            if (entitySave != null) {
                entitySave[0] = Completable.completed(save);
            }''')
R(N,'''                     if (loaded) {
                        if (holder.setNeighbourFullLoaded(-dx, -dz)) {''','''                     if (loaded) {
                        if (holder == null) LOGGER.warn("Holder for ({},{}) is null while updating full status for ({},{})", dx + this.chunkX, dz + this.chunkZ, this.chunkX, this.chunkZ); // MultiPaper
                        if (holder.setNeighbourFullLoaded(-dx, -dz)) {''') if False else None
# ChunkHolderManager
R(H,'''    private void removeChunkHolder(final NewChunkHolder holder) {''','''    // MultiPaper start - unload a chunk immediately without saving it (used when another server has taken ownership and sent newer data)
    public void unloadChunkNowNoSave(final NewChunkHolder chunkHolder) {
        TickThread.ensureTickThread("Cannot unload chunks off-main");

        if (BLOCK_TICKET_UPDATES.get() == Boolean.TRUE) {
            throw new IllegalStateException("Cannot unload chunks recursively");
        }
        if (this.ticketLockArea.isHeldByCurrentThread(chunkHolder.chunkX, chunkHolder.chunkZ)) {
            throw new IllegalStateException("Cannot hold ticket update lock while calling processUnloads");
        }
        if (this.taskScheduler.schedulingLockArea.isHeldByCurrentThread(chunkHolder.chunkX, chunkHolder.chunkZ)) {
            throw new IllegalStateException("Cannot hold scheduling lock while calling processUnloads");
        }

        NewChunkHolder.UnloadState state;

        ReentrantAreaLock.Node ticketLock = this.ticketLockArea.lock(chunkHolder.chunkX, chunkHolder.chunkZ);
        try {
            final ReentrantAreaLock.Node schedulingLock = this.taskScheduler.schedulingLockArea.lock(chunkHolder.chunkX, chunkHolder.chunkZ);
            try {
                if (this.chunkHolders.get(CoordinateUtils.getChunkKey(chunkHolder.chunkX, chunkHolder.chunkZ)) != chunkHolder) {
                    return; // already removed
                }
                chunkHolder.removeFromUnloadQueue();
                state = chunkHolder.unloadStage1();
                if (state == null) {
                    // can unload immediately
                    this.removeChunkHolder(chunkHolder);
                    return;
                }
            } finally {
                this.taskScheduler.schedulingLockArea.unlock(schedulingLock);
            }
        } finally {
            this.ticketLockArea.unlock(ticketLock);
        }

        final Boolean before = this.blockTicketUpdates();
        try {
            chunkHolder.unloadStage2(state, true);
        } finally {
            this.unblockTicketUpdates(before);
        }

        ticketLock = this.ticketLockArea.lock(chunkHolder.chunkX, chunkHolder.chunkZ);
        try {
            final ReentrantAreaLock.Node schedulingLock = this.taskScheduler.schedulingLockArea.lock(chunkHolder.chunkX, chunkHolder.chunkZ);
            try {
                if (chunkHolder.unloadStage3()) {
                    this.removeChunkHolder(chunkHolder);
                } else {
                    // add cooldown so the next unload check is not immediately next tick
                    this.addTicketAtLevel(UNLOAD_COOLDOWN, CoordinateUtils.getChunkKey(chunkHolder.chunkX, chunkHolder.chunkZ), MAX_TICKET_LEVEL, null, false);
                }
            } finally {
                this.taskScheduler.schedulingLockArea.unlock(schedulingLock);
            }
        } finally {
            this.ticketLockArea.unlock(ticketLock);
        }
    }
    // MultiPaper end

    private void removeChunkHolder(final NewChunkHolder holder) {''')
