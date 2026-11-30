import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/level/ChunkHolder.java'
R(F,'''    private boolean hasChangedSections;
    private final @Nullable ShortSet[] changedBlocksPerSection;''','''    private boolean hasChangedSections;
    public boolean addChangesToPlayersOnly = false; // MultiPaper
    private boolean broadcastingToOtherServersOnly = false; // MultiPaper
    private boolean broadcastingToPlayersOnly = false; // MultiPaper
    private java.util.@Nullable Set<BlockPos> blocksToBroadcastToPlayers = null; // MultiPaper
    private final @Nullable ShortSet[] changedBlocksPerSection;''')
R(F,'''    public boolean blockChanged(BlockPos pos) {
        LevelChunk tickingChunk = this.playersSentChunkTo.size() == 0 ? null : this.getChunkToSend(); // Paper - rewrite chunk system
        if (tickingChunk == null) {''','''    public boolean blockChanged(BlockPos pos) {
        if (this.addChangesToPlayersOnly && !puregero.multipaper.MultiPaper.isChunkLocal(this.newChunkHolder)) { return this.broadcastBlockToPlayersLater(pos); } // MultiPaper
        // MultiPaper start - save block changes even if there's no players, as there might be servers to send them to
        LevelChunk tickingChunk = this.playersSentChunkTo.size() == 0 && this.newChunkHolder.externalSubscribers.isEmpty() ? null : this.moonrise$getFullChunk(); // Paper - rewrite chunk system
        // MultiPaper end - save block changes even if there's no players, as there might be servers to send them to
        if (tickingChunk == null) {''')
R(F,'''            set.add(SectionPos.sectionRelativePos(pos));
            return !flag;''','''            set.add(SectionPos.sectionRelativePos(pos));
            if (this.blocksToBroadcastToPlayers != null && !this.blocksToBroadcastToPlayers.isEmpty()) this.blocksToBroadcastToPlayers.remove(pos); // MultiPaper
            return !flag;''')
R(F,'''    public void broadcastChanges(LevelChunk chunk) {
        if (this.hasChangesToBroadcast()) {''','''    // MultiPaper start
    public void broadcastChangesToOtherServers(LevelChunk chunk) {
        if (this.newChunkHolder.externalSubscribers.isEmpty()) return; // No point running this if no one's listening
        this.broadcastingToOtherServersOnly = true;
        try {
            this.broadcastChanges(chunk);
        } finally {
            this.broadcastingToOtherServersOnly = false;
        }
    }

    private boolean broadcastBlockToPlayersLater(BlockPos blockPos) {
        if (this.blocksToBroadcastToPlayers == null) {
            this.blocksToBroadcastToPlayers = new it.unimi.dsi.fastutil.objects.ObjectLinkedOpenHashSet<>();
        }

        boolean wasEmpty = this.blocksToBroadcastToPlayers.isEmpty() && !this.hasChangedSections;
        this.blocksToBroadcastToPlayers.add(blockPos.immutable());
        return wasEmpty; // tells ServerChunkCache to queue this holder for broadcasting
    }

    public boolean hasBlocksToBroadcastToPlayers() {
        return this.blocksToBroadcastToPlayers != null && !this.blocksToBroadcastToPlayers.isEmpty();
    }
    // MultiPaper end

    public void broadcastChanges(LevelChunk chunk) {
        // MultiPaper start
        if (!this.broadcastingToOtherServersOnly && this.blocksToBroadcastToPlayers != null && !this.blocksToBroadcastToPlayers.isEmpty()) {
            // Send blocks to players that shouldn't be sent to other servers as they've already been sent to other servers
            this.broadcastingToPlayersOnly = true;
            try {
                final List<ServerPlayer> players = this.moonrise$getPlayers(false);
                for (BlockPos blockPos : this.blocksToBroadcastToPlayers) {
                    BlockState blockState = chunk.getLevel().getBlockState(blockPos);
                    this.broadcast(players, new ClientboundBlockUpdatePacket(blockPos, blockState));
                    this.broadcastBlockEntityIfNeeded(players, chunk.getLevel(), blockPos, blockState);
                }
            } finally {
                this.broadcastingToPlayersOnly = false;
            }
            this.blocksToBroadcastToPlayers.clear();
        }
        // MultiPaper end
        if (this.hasChangesToBroadcast()) {''')
R(F,'''            if (!broadcastingToOtherServersOnly) // MultiPaper
            if (this.hasChangedSections) {''','''            if (this.hasChangedSections) {''')
R(F,'''                        this.changedBlocksPerSection[i] = null;
                        if (!players.isEmpty()) {''','''                        this.changedBlocksPerSection[i] = null;
                        if (!players.isEmpty() || !this.newChunkHolder.externalSubscribers.isEmpty()) { // MultiPaper - send block changes even if there's no players, as there might be servers to send them to''')
R(F,'''                                BlockState blockState = level.getBlockState(blockPos);
                                this.broadcast(players, new ClientboundBlockUpdatePacket(blockPos, blockState));''','''                                BlockState blockState = level.getBlockState(blockPos);
                                if (this.broadcastingToOtherServersOnly) this.broadcastBlockToPlayersLater(blockPos); // MultiPaper
                                this.broadcast(players, new ClientboundBlockUpdatePacket(blockPos, blockState));''')
R(F,'''                                clientboundSectionBlocksUpdatePacket.runUpdates(
                                    (blockPos1, blockState1) -> this.broadcastBlockEntityIfNeeded(players, level, blockPos1, blockState1)
                                );''','''                                clientboundSectionBlocksUpdatePacket.runUpdates(
                                    (blockPos1, blockState1) -> {
                                        if (this.broadcastingToOtherServersOnly) this.broadcastBlockToPlayersLater(blockPos1); // MultiPaper
                                        this.broadcastBlockEntityIfNeeded(players, level, blockPos1, blockState1);
                                    }
                                );''')
R(F,'''            if(!broadcastingToPlayersOnly) MultiPaperChunkHandler.onBlockUpdate(newChunkHolder, ClientboundBlockEntityDataPacket.create(tileentity, BlockEntity::saveWithFullMetadata, false)); // MultiPaper - sync the full block with external servers''','''            if (!this.broadcastingToPlayersOnly) puregero.multipaper.MultiPaperChunkHandler.onBlockUpdate(this.newChunkHolder, ClientboundBlockEntityDataPacket.create(blockEntity, BlockEntity::saveWithFullMetadata, false)); // MultiPaper - sync the full block with external servers''')
R(F,'''    private void broadcast(List<ServerPlayer> players, Packet<?> packet) {
''','''    private void broadcast(List<ServerPlayer> players, Packet<?> packet) {
        // MultiPaper start - Sync blocks with external servers
        if (!this.broadcastingToPlayersOnly && !(packet instanceof ClientboundBlockEntityDataPacket)) { // We handle block entities separately
            puregero.multipaper.MultiPaperChunkHandler.onBlockUpdate(this.newChunkHolder, packet);
        }
        if (this.broadcastingToOtherServersOnly) return;
        // MultiPaper end
''')
