import sys; sys.path.insert(0,'tools'); from sub import *
W='M:world/level/border/WorldBorder.java'
R(W,'''    public WorldBorder(WorldBorder.Settings settings) {
        this.settings = settings;
    }''','''    public WorldBorder(WorldBorder.Settings settings) {
        this.settings = settings;
        this.listeners.add(new puregero.multipaper.MultiPaperWorldBorderHandler()); // MultiPaper - Add our own world border listener
    }''')
R(W,'''    public void applySettings(net.minecraft.world.level.border.WorldBorder.Settings settings) {
        this.setCenter(settings.centerX(), settings.centerZ());''','''    public void applySettings(net.minecraft.world.level.border.WorldBorder.Settings settings) {
        puregero.multipaper.MultiPaperWorldBorderHandler.updatingWorldBorder = true; // MultiPaper
        try { // MultiPaper
        this.setCenter(settings.centerX(), settings.centerZ());''')
R(W,'''        } else {
            this.setSize(settings.size());
        }
    }
    // Paper end - add back applySettings''','''        } else {
            this.setSize(settings.size());
        }
        } finally { puregero.multipaper.MultiPaperWorldBorderHandler.updatingWorldBorder = false; } // MultiPaper
    }
    // Paper end - add back applySettings''')
E='M:world/level/chunk/storage/EntityStorage.java'
R(E,'''                if (entitiesTag.isEmpty()) {
                    this.emptyChunks.add(pos.toLong());
                    return emptyChunk(pos);''','''                if (entitiesTag.isEmpty()) {
                    // this.emptyChunks.add(pos.toLong()); // MultiPaper - don't cache empty chunks, another server may write to them
                    return emptyChunk(pos);''')
R(E,'''            if (this.emptyChunks.add(pos.toLong())) {
                this.reportSaveFailureIfPresent(this.simpleRegionStorage.write(pos, IOWorker.STORE_EMPTY), pos);
            }''','''            if (this.emptyChunks.add(pos.toLong())) {
                this.reportSaveFailureIfPresent(this.simpleRegionStorage.write(pos, IOWorker.STORE_EMPTY), pos);
            }
            this.emptyChunks.remove(pos.toLong()); // MultiPaper - don't cache empty chunks, another server may write to them''')
