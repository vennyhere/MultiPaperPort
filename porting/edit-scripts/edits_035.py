import sys; sys.path.insert(0,'tools'); from sub import *
P='M:world/entity/ai/village/poi/PoiManager.java'
R(P,'''    public @Nullable PoiRecord add(BlockPos pos, Holder<PoiType> type) {
        return this.getOrCreate(SectionPos.asLong(pos)).add(pos, type);
    }

    public void remove(BlockPos pos) {
        this.getOrLoad(SectionPos.asLong(pos)).ifPresent(section -> section.remove(pos));
    }''','''    public @Nullable PoiRecord add(BlockPos pos, Holder<PoiType> type) {
        final PoiRecord record = this.getOrCreate(SectionPos.asLong(pos)).add(pos, type); // MultiPaper
        puregero.multipaper.externalserverprotocol.SetPoiPacket.broadcastUpdate(this.world, pos); // MultiPaper
        return record; // MultiPaper
    }

    public void remove(BlockPos pos) {
        this.getOrLoad(SectionPos.asLong(pos)).ifPresent(section -> section.remove(pos));
        puregero.multipaper.externalserverprotocol.SetPoiPacket.broadcastUpdate(this.world, pos); // MultiPaper
    }''')
R(P,'''            .map(poiRecord -> {
                poiRecord.acquireTicket();
                return poiRecord.getPos();
            });''','''            .map(poiRecord -> {
                poiRecord.acquireTicket();
                puregero.multipaper.externalserverprotocol.SetPoiPacket.broadcastUpdate(this.world, poiRecord.getPos()); // MultiPaper
                return poiRecord.getPos();
            });''')
R(P,'''    public boolean release(BlockPos pos) {
        return this.getOrLoad(SectionPos.asLong(pos))
            .map(poiSection -> poiSection.release(pos))
            .orElseThrow(() -> Util.pauseInIde(new IllegalStateException("POI never registered at " + pos)));
    }''','''    public boolean release(BlockPos pos) {
        final boolean result = this.getOrLoad(SectionPos.asLong(pos)) // MultiPaper - add temp "result" variable
            .map(poiSection -> poiSection.release(pos))
            .orElseThrow(() -> Util.pauseInIde(new IllegalStateException("POI never registered at " + pos)));
        puregero.multipaper.externalserverprotocol.SetPoiPacket.broadcastUpdate(this.world, pos); // MultiPaper
        return result; // MultiPaper
    }''')
R(P,'''    public void setDirty(long sectionPos) { // Paper - public
''','''    public void setDirty(long sectionPos) { // Paper - public
        if (!puregero.multipaper.externalserverprotocol.SetPoiPacket.shouldSavePoi()) return; // MultiPaper - don't save if modified by another server
''')
R(P,'''    protected PoiSection getOrCreate(final long pos) {''','''    public PoiSection getOrCreate(final long pos) { // MultiPaper - make public''')
R('M:world/entity/ai/village/poi/PoiRecord.java','''    protected boolean acquireTicket() {''','''    // MultiPaper start
    public void setFreeTickets(int freeTickets) {
        this.freeTickets = freeTickets;
    }
    // MultiPaper end

    protected boolean acquireTicket() {''')
R('M:world/entity/ai/village/poi/PoiSection.java','''    private Optional<PoiRecord> getPoiRecord(BlockPos pos) {''','''    public Optional<PoiRecord> getPoiRecord(BlockPos pos) { // MultiPaper - make public''')
R('M:world/level/chunk/storage/SectionStorage.java','''    protected R getOrCreate(long sectionKey) {''','''    public R getOrCreate(long sectionKey) { // MultiPaper - make public''')
R('M:world/level/levelgen/PhantomSpawner.java','''                                                .south(-10 + randomSource.nextInt(21));
                                            BlockState blockState = level.getBlockState(blockPos1);''','''                                                .south(-10 + randomSource.nextInt(21));
                                            if (!level.hasChunkAt(blockPos1)) continue; // MultiPaper - don't load chunks when spawning phantoms
                                            BlockState blockState = level.getBlockState(blockPos1);''')
