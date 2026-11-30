import sys; sys.path.insert(0,'tools'); from sub import *
F='M:world/level/chunk/storage/RegionFileStorage.java'
WD='ca.spottedleaf.moonrise.patches.chunk_system.io.MoonriseRegionFileIO.RegionDataController.WriteData'
RD='ca.spottedleaf.moonrise.patches.chunk_system.io.MoonriseRegionFileIO.RegionDataController.ReadData'
R(F,f'''    public final {WD} moonrise$startWrite(
        final int chunkX, final int chunkZ, final CompoundTag compound
    ) throws IOException {{
''',f'''    public final {WD} moonrise$startWrite(
        final int chunkX, final int chunkZ, final CompoundTag compound
    ) throws IOException {{
        // MultiPaper start - region files are stored on the master server
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {{
            final ChunkPos multiPaperPos = new ChunkPos(chunkX, chunkZ);
            return new {WD}(
                compound, compound == null ? {WD}.WriteResult.DELETE : {WD}.WriteResult.WRITE,
                null, (final RegionFile ignored) -> puregero.multipaper.MultiPaper.writeRegionFileNBT(this.folder.toFile(), multiPaperPos, compound)
            );
        }}
        // MultiPaper end - region files are stored on the master server
''')
R(F,f'''        final ChunkPos pos = new ChunkPos(chunkX, chunkZ);
        if (writeData.result() == {WD}.WriteResult.DELETE) {{''',f'''        final ChunkPos pos = new ChunkPos(chunkX, chunkZ);
        // MultiPaper start - region files are stored on the master server
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {{
            if (writeData.write() != null) {{
                writeData.write().run(null);
            }} else {{
                puregero.multipaper.MultiPaper.writeRegionFileNBT(this.folder.toFile(), pos, null);
            }}
            return;
        }}
        // MultiPaper end - region files are stored on the master server
        if (writeData.result() == {WD}.WriteResult.DELETE) {{''')
R(F,f'''    public final {RD} moonrise$readData(
        final int chunkX, final int chunkZ
    ) throws IOException {{
''',f'''    public final {RD} moonrise$readData(
        final int chunkX, final int chunkZ
    ) throws IOException {{
        // MultiPaper start - region files are stored on the master server
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {{
            final CompoundTag multiPaperData = puregero.multipaper.MultiPaper.readRegionFileNBT(this.folder.toFile(), new ChunkPos(chunkX, chunkZ));
            return new {RD}(
                multiPaperData == null ? {RD}.ReadResult.NO_DATA : {RD}.ReadResult.SYNC_READ, null, multiPaperData, 0
            );
        }}
        // MultiPaper end - region files are stored on the master server
''')
R(F,'''    public @Nullable CompoundTag read(ChunkPos chunkPos) throws IOException {
''','''    public @Nullable CompoundTag read(ChunkPos chunkPos) throws IOException {
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) return puregero.multipaper.MultiPaper.readRegionFileNBT(this.folder.toFile(), chunkPos); // MultiPaper
''')
R(F,'''    public void write(ChunkPos chunkPos, @Nullable CompoundTag chunkData) throws IOException { // Paper - rewrite chunk system - public
''','''    public void write(ChunkPos chunkPos, @Nullable CompoundTag chunkData) throws IOException { // Paper - rewrite chunk system - public
        // MultiPaper start
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            puregero.multipaper.MultiPaper.writeRegionFileNBT(this.folder.toFile(), chunkPos, chunkData);
            return;
        }
        // MultiPaper end
''')
IO='ca/spottedleaf/moonrise/patches/chunk_system/io/MoonriseRegionFileIO.java'
R('multipaper-server/src/minecraft/java/'+IO,'''                                            final boolean intendingToBlock, final Priority priority) {
        final RegionDataController taskController = getControllerFor(world, type);

        final ImmediateCallbackCompletion callbackInfo = new ImmediateCallbackCompletion();
''','''                                            final boolean intendingToBlock, final Priority priority) {
        final RegionDataController taskController = getControllerFor(world, type);

        // MultiPaper start - event based io: request the data from the master without blocking an IO thread,
        // unless there is an in-progress task (e.g. a pending write) that must be honoured first
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage() && puregero.multipaper.config.MultiPaperConfiguration.get().optimizations.useEventBasedIo
            && taskController.chunkTasks.get(CoordinateUtils.getChunkKey(chunkX, chunkZ)) == null) {
            return puregero.multipaper.MultiPaperIO.loadDataAsync(world, chunkX, chunkZ, type, onComplete, intendingToBlock, priority);
        }
        // MultiPaper end - event based io

        final ImmediateCallbackCompletion callbackInfo = new ImmediateCallbackCompletion();
''')
R('multipaper-server/src/minecraft/java/'+IO,'''        private final ConcurrentLong2ReferenceChainedHashTable<ChunkIOTask> chunkTasks''','''        public final ConcurrentLong2ReferenceChainedHashTable<ChunkIOTask> chunkTasks // MultiPaper - public''')
