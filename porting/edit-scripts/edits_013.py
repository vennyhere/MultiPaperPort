import sys; sys.path.insert(0,'tools'); from sub import *
S='M:world/level/chunk/storage/SerializableChunkData.java'
R(S,'''                postLoadChunk(level, this.entities, this.blockEntities),
                BlendingData.unpack(this.blendingData)
            );''','''                postLoadChunk(level, this.entities, this.blockEntities),
                BlendingData.unpack(this.blendingData)
            );
            // MultiPaper start - Keep copy of entities and block entities until they're loaded
            final net.minecraft.nbt.ListTag multiPaperEntities = new net.minecraft.nbt.ListTag();
            multiPaperEntities.addAll(this.entities);
            final net.minecraft.nbt.ListTag multiPaperBlockEntities = new net.minecraft.nbt.ListTag();
            multiPaperBlockEntities.addAll(this.blockEntities);
            ((LevelChunk) chunkAccess).entitiesToLoad = multiPaperEntities;
            ((LevelChunk) chunkAccess).blockEntitiesToLoad = multiPaperBlockEntities;
            // MultiPaper end - Keep copy of entities and block entities until they're loaded''')
R(S,'''        for (int i = 0; i < this.postProcessingSections.length; i++) {
            ShortList list = this.postProcessingSections[i];
            if (list != null) {
                chunkAccess.addPackedPostProcess(list, i);
            }
        }
''','''        for (int i = 0; i < this.postProcessingSections.length; i++) {
            ShortList list = this.postProcessingSections[i];
            if (list != null) {
                chunkAccess.addPackedPostProcess(list, i);
            }
        }

        chunkAccess.unsaved = false; // MultiPaper - No point saving something that we just loaded
''')
R(S,'''    private static LevelChunk.@Nullable PostLoadProcessor postLoadChunk(ServerLevel level, List<CompoundTag> entities, List<CompoundTag> blockEntities) {
        return entities.isEmpty() && blockEntities.isEmpty()
            ? null
            : chunk -> {''','''    private static LevelChunk.@Nullable PostLoadProcessor postLoadChunk(ServerLevel level, List<CompoundTag> entitiesOriginal, List<CompoundTag> blockEntitiesOriginal) {
        return chunk -> { // MultiPaper - always run, the entity/block entity lists may be modified by other servers before this chunk is loaded
                // MultiPaper start - Keep copy of entities and block entities until they're loaded
                final List<CompoundTag> entities = chunk.entitiesToLoad != null ? chunk.entitiesToLoad.stream().map(tag -> (CompoundTag) tag).toList() : entitiesOriginal;
                final List<CompoundTag> blockEntities = chunk.blockEntitiesToLoad != null ? chunk.blockEntitiesToLoad.stream().map(tag -> (CompoundTag) tag).toList() : blockEntitiesOriginal;
                chunk.entitiesToLoad = null;
                chunk.blockEntitiesToLoad = null;
                // MultiPaper end - Keep copy of entities and block entities until they're loaded''')
R(S,'''    public CompoundTag write() {''','''    // MultiPaper start - serialize a chunk to send to another server
    public static CompoundTag writeForMultiPaper(ServerLevel level, ChunkAccess chunk) {
        final boolean shouldSave = chunk.unsaved;
        final CompoundTag tag = copyOf(level, chunk).write();
        if (shouldSave) tag.putBoolean("shouldSave", true);
        return tag;
    }
    // MultiPaper end - serialize a chunk to send to another server

    public CompoundTag write() {''')
R('M:world/level/portal/PortalForcer.java','''this.level.getChunk(pos.getX() >> 4, pos.getZ() >> 4, net.minecraft.world.level.chunk.status.ChunkStatus.EMPTY);''','''this.level.getChunk(pos.getX() >> 4, pos.getZ() >> 4, net.minecraft.world.level.chunk.status.ChunkStatus.FULL); // MultiPaper - For some reason empty was resetting the chunks nearby the portal''')
