import sys; sys.path.insert(0,'tools'); from sub import *
L='M:world/level/chunk/LevelChunk.java'
R(L,'''                if (flag && blockState.hasBlockEntity() && !state.shouldChangedStateKeepBlockEntity(blockState)) {
                    if (!this.level.isClientSide() && flag2) {''','''                if (flag && blockState.hasBlockEntity() && !state.shouldChangedStateKeepBlockEntity(blockState)) {
                    if (!this.level.isClientSide() && flag2 && puregero.multipaper.MultiPaperChunkHandler.blockUpdateChunk == null) { // MultiPaper - don't run removal side effects (eg dropping contents) when applying another server's block update''')
R(L,'''                    && ((flags & Block.UPDATE_NEIGHBORS) != 0 || flag1)) {
                    blockState.affectNeighborsAfterRemoval(serverLevel, pos, flag1);''','''                    && ((flags & Block.UPDATE_NEIGHBORS) != 0 || flag1)
                    && puregero.multipaper.MultiPaperChunkHandler.blockUpdateChunk == null) { // MultiPaper - only run removal side effects when we're not applying another server's block update
                    blockState.affectNeighborsAfterRemoval(serverLevel, pos, flag1);''')
R(L,'''    public void setLoaded(boolean loaded) {
        this.loaded = loaded;
    }''','''    // MultiPaper start - temporary debug logs for checking if a chunk can be loaded twice
    private boolean hasBeenLoadedBefore = false;
    public void setLoaded(boolean loaded) {
        if (loaded) {
            if (this.hasBeenLoadedBefore) {
                LOGGER.warn("Loading a chunk that's already been loaded " + this.level.getWorld().getName() + "," + this.chunkPos.x + "," + this.chunkPos.z, new Exception());
            }
            this.hasBeenLoadedBefore = true;
        }
        this.loaded = loaded;
    }
    // MultiPaper end - temporary debug logs for checking if a chunk can be loaded twice''')
R(L,'''        if (this.loadedTicketLevel) { LOGGER.error("Double calling chunk load!", new Throwable()); } // Paper''','''        if (this.loadedTicketLevel) { LOGGER.error("Double calling chunk load!", new Throwable()); } // Paper
        this.mustNotSave = false; // MultiPaper - Reset mustNotSave on chunk load''')
R(L,'''    public void removeBlockEntity(BlockPos pos) {
        if (this.isInLevel()) {''','''    public void removeBlockEntity(BlockPos pos) {
        // MultiPaper start - allow removing a block entity on unloaded block entities
        if (this.blockEntitiesToLoad != null) {
            this.blockEntitiesToLoad.removeIf(tag -> tag instanceof net.minecraft.nbt.CompoundTag compoundTag && pos.equals(BlockEntity.getPosFromTag(this.chunkPos, compoundTag)));
        }
        // MultiPaper end
        if (this.isInLevel()) {''')
R('M:world/level/Level.java','''            if ((flags & Block.UPDATE_CLIENTS) != 0 && (!this.isClientSide() || (flags & Block.UPDATE_INVISIBLE) == 0) && (this.isClientSide() || chunkAt == null''','''            if (((flags & Block.UPDATE_CLIENTS) != 0 || true) && (!this.isClientSide() || (flags & Block.UPDATE_INVISIBLE) == 0) && (this.isClientSide() || chunkAt == null''') # MultiPaper - send all block updates (comment below)
R('M:world/level/Level.java','''// allow chunk to be null here as chunk.isReady() is false when we send our notification during block placement // Paper - rewrite chunk system - change from ticking to full
                this.sendBlockUpdated(pos, blockState, state, flags);''','''// allow chunk to be null here as chunk.isReady() is false when we send our notification during block placement // Paper - rewrite chunk system - change from ticking to full // MultiPaper - send all block updates so other servers stay in sync (fixes hoppers and pistons)
                this.sendBlockUpdated(pos, blockState, state, flags);''')
R('M:world/level/block/entity/BlockEntity.java','''    static boolean ignoreBlockEntityUpdates; // Paper - Perf: Optimize Hoppers''','''    public static boolean ignoreBlockEntityUpdates; // Paper - Perf: Optimize Hoppers // MultiPaper - set public''')
R('M:server/level/ChunkHolder.java','''        if (tickingChunk == null) {
            return false;
        } else {
            boolean flag = this.hasChangedSections;''','''        if (tickingChunk == null) {
            return false;
        } else {
            if (!puregero.multipaper.config.MultiPaperConfiguration.get().optimizations.dontSaveJustForLightingUpdates) tickingChunk.markUnsaved(); // MultiPaper
            boolean flag = this.hasChangedSections;''')
# LevelAccessor: scheduled tick hooks
LA='M:world/level/LevelAccessor.java'
import re
fp=path(LA); s=open(fp,encoding='utf-8').read()
idx=s.rfind('}')
hook='''
    // MultiPaper start - mark chunks dirty and take control of external chunks when ticks are scheduled
    private void multiPaperOnScheduleTick(BlockPos pos) {
        if (this.getChunkIfLoadedImmediately(pos.getX() >> 4, pos.getZ() >> 4) instanceof net.minecraft.world.level.chunk.LevelChunk levelChunk) levelChunk.markUnsaved();
        puregero.multipaper.MultiPaperExternalBlocksHandler.onBlockScheduled(this.getMinecraftWorld(), pos);
    }

    @Override
    default void scheduleTick(BlockPos pos, net.minecraft.world.level.block.Block block, int delay, net.minecraft.world.ticks.TickPriority priority) {
        this.multiPaperOnScheduleTick(pos);
        ScheduledTickAccess.super.scheduleTick(pos, block, delay, priority);
    }

    @Override
    default void scheduleTick(BlockPos pos, net.minecraft.world.level.block.Block block, int delay) {
        this.multiPaperOnScheduleTick(pos);
        ScheduledTickAccess.super.scheduleTick(pos, block, delay);
    }

    @Override
    default void scheduleTick(BlockPos pos, net.minecraft.world.level.material.Fluid fluid, int delay, net.minecraft.world.ticks.TickPriority priority) {
        this.multiPaperOnScheduleTick(pos);
        ScheduledTickAccess.super.scheduleTick(pos, fluid, delay, priority);
    }

    @Override
    default void scheduleTick(BlockPos pos, net.minecraft.world.level.material.Fluid fluid, int delay) {
        this.multiPaperOnScheduleTick(pos);
        ScheduledTickAccess.super.scheduleTick(pos, fluid, delay);
    }
    // MultiPaper end
'''
s=s[:idx]+hook+s[idx:]
open(fp,'w',encoding='utf-8').write(s)
# ChunkMap
C='M:server/level/ChunkMap.java'
R(C,'''    private boolean skipPlayer(ServerPlayer player) {
        return player.isSpectator()''','''    private boolean skipPlayer(ServerPlayer player) {
        if (puregero.multipaper.MultiPaper.isExternalPlayer(player)) return true; // MultiPaper - skip external players
        return player.isSpectator()''')
R(C,'''        public void sendToTrackingPlayers(Packet<? super ClientGamePacketListener> packet) {
            for (ServerPlayerConnection serverPlayerConnection : this.seenBy) {
                serverPlayerConnection.send(packet);
            }
        }''','''        public void sendToTrackingPlayers(Packet<? super ClientGamePacketListener> packet) {
            // MultiPaper start - Are we ticking this entity? If so, sync the update to other servers
            final Entity controllingPassenger = puregero.multipaper.MultiPaperEntitiesHandler.getControllingPassenger(this.entity);
            final ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(this.entity);
            if (!puregero.multipaper.MultiPaper.isExternalPlayer(controllingPassenger)
                && (puregero.multipaper.MultiPaper.isRealPlayer(controllingPassenger) || puregero.multipaper.MultiPaper.isChunkLocal(newChunkHolder))) {
                puregero.multipaper.MultiPaperEntitiesHandler.onEntityUpdate(this.entity, packet, newChunkHolder);
            }
            // MultiPaper end
            for (ServerPlayerConnection serverPlayerConnection : this.seenBy) {
                if (puregero.multipaper.MultiPaper.isExternalPlayer(serverPlayerConnection.getPlayer())) continue; // MultiPaper - only send to local players
                serverPlayerConnection.send(packet);
            }
        }''')
R(C,'''        public void updatePlayer(ServerPlayer player) {
            org.spigotmc.AsyncCatcher.catchOp("player tracker update"); // Spigot
            if (player != this.entity) {''','''        public void updatePlayer(ServerPlayer player) {
            org.spigotmc.AsyncCatcher.catchOp("player tracker update"); // Spigot
            if (player != this.entity && puregero.multipaper.MultiPaper.isRealPlayer(player)) { // MultiPaper - don't track for external players''')
R(C,'''    private void newTrackerTick() {
''','''    private void newTrackerTick() {
        if (this.level.inactiveTracker.tick()) return; // MultiPaper - inactive tracker
''')
