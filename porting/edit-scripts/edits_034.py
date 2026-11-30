import sys; sys.path.insert(0,'tools'); from sub import *
D='M:world/level/storage/DimensionDataStorage.java'
R(D,'''            Path dataFile = this.getDataFile(type.id());
            if (Files.exists(dataFile)) {
                CompoundTag tagFromDisk = this.readTagFromDisk(type.id(), type.dataFixType(), SharedConstants.getCurrentVersion().dataVersion().version());''','''            Path dataFile = this.getDataFile(type.id());
            if (puregero.multipaper.MultiPaper.useMasterRegionStorage() || Files.exists(dataFile)) { // MultiPaper - data files are stored on the master
                CompoundTag tagFromDisk = this.readTagFromDisk(type.id(), type.dataFixType(), SharedConstants.getCurrentVersion().dataVersion().version());
                if (!tagFromDisk.contains("data")) return null; // MultiPaper - no data on the master''')
R(D,'''    public CompoundTag readTagFromDisk(String filename, DataFixTypes dataFixType, int version) throws IOException {
        CompoundTag var8;
        try (
            InputStream inputStream = Files.newInputStream(this.getDataFile(filename));''','''    public CompoundTag readTagFromDisk(String filename, DataFixTypes dataFixType, int version) throws IOException {
        // MultiPaper start - data files are stored on the master
        final byte[] multiPaperData = puregero.multipaper.MultiPaper.useMasterRegionStorage() ? puregero.multipaper.MultiPaper.readData(this.getDataFile(filename).toString()) : null;
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage() && (multiPaperData == null || multiPaperData.length == 0)) {
            return new CompoundTag();
        }
        // MultiPaper end
        CompoundTag var8;
        try (
            InputStream inputStream = multiPaperData != null ? new java.io.ByteArrayInputStream(multiPaperData) : Files.newInputStream(this.getDataFile(filename)); // MultiPaper''')
R(D,'''    private void tryWrite(SavedDataType<?> type, CompoundTag tag) {
        Path dataFile = this.getDataFile(type.id());

        try {
            NbtIo.writeCompressed(tag, dataFile);''','''    private void tryWrite(SavedDataType<?> type, CompoundTag tag) {
        Path dataFile = this.getDataFile(type.id());

        try {
            // MultiPaper start - data files are stored on the master
            if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                puregero.multipaper.MultiPaper.writeData(dataFile.toString(), tag);
                return;
            }
            // MultiPaper end
            NbtIo.writeCompressed(tag, dataFile);''')
L='M:world/level/storage/LevelStorageSource.java'
R(L,'''    static CompoundTag readLevelDataTagRaw(Path levelPath) throws IOException {
        return NbtIo.readCompressed(levelPath, NbtAccounter.uncompressedQuota());
    }''','''    static CompoundTag readLevelDataTagRaw(Path levelPath) throws IOException {
        // MultiPaper start - level.dat is stored on the master
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            final CompoundTag tag = puregero.multipaper.MultiPaper.readLevel(levelPath.toAbsolutePath().getParent().getFileName().toString());
            if (tag == null) {
                throw new java.nio.file.NoSuchFileException(levelPath.toString(), null, "level.dat does not exist on the master");
            }
            return tag;
        }
        // MultiPaper end
        return NbtIo.readCompressed(levelPath, NbtAccounter.uncompressedQuota());
    }''')
R(L,'''        private void saveLevelData(CompoundTag tag) {
            Path path = this.levelDirectory.path();

            try {''','''        private void saveLevelData(CompoundTag tag) {
            Path path = this.levelDirectory.path();

            try {
                // MultiPaper start - level.dat is stored on the master
                if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                    puregero.multipaper.MultiPaper.writeLevel(path.toAbsolutePath().getFileName().toString(), tag);
                    return;
                }
                // MultiPaper end''')
R(L,'''        public boolean hasWorldData() {
            return Files.exists(this.levelDirectory.dataFile()) || Files.exists(this.levelDirectory.oldDataFile());''','''        public boolean hasWorldData() {
            // MultiPaper start - level.dat is stored on the master
            if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                try {
                    if (puregero.multipaper.MultiPaper.readLevel(this.levelDirectory.path().toAbsolutePath().getFileName().toString()) != null) return true;
                } catch (IOException e) {
                    throw new java.io.UncheckedIOException(e);
                }
                LevelStorageSource.LOGGER.info("A new level.dat is being generated for " + this.levelDirectory.path() + ", forcing it to save");
                puregero.multipaper.MultiPaper.levelDatNeedsSaving = true;
                return false;
            }
            // MultiPaper end
            return Files.exists(this.levelDirectory.dataFile()) || Files.exists(this.levelDirectory.oldDataFile());''')
P='M:world/level/storage/PlayerDataStorage.java'
R(P,'''            player.saveWithoutId(tagValueOutput);
            Path path = this.playerDir.toPath();''','''            player.saveWithoutId(tagValueOutput);
            // MultiPaper start - player data is stored on the master
            if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                puregero.multipaper.MultiPaper.writePlayer(this.playerDir.getAbsoluteFile().getParentFile().getName(), player.getStringUUID(), tagValueOutput.buildResult());
                return;
            }
            // MultiPaper end
            Path path = this.playerDir.toPath();''')
R(P,'''    private Optional<CompoundTag> load(NameAndId nameAndId, String suffix) {
''','''    private Optional<CompoundTag> load(NameAndId nameAndId, String suffix) {
        // MultiPaper start - player data is stored on the master
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            if (!".dat".equals(suffix)) return Optional.empty(); // the master keeps its own backups
            try {
                return Optional.ofNullable(puregero.multipaper.MultiPaper.readPlayer(this.playerDir.getAbsoluteFile().getParentFile().getName(), nameAndId.id().toString()));
            } catch (Exception e) {
                LOGGER.warn("Failed to load player data for {} from the master", nameAndId.name(), e);
                return Optional.empty();
            }
        }
        // MultiPaper end
''')
R(P,'''    private void backup(NameAndId nameAndId, String suffix) {
''','''    private void backup(NameAndId nameAndId, String suffix) {
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) return; // MultiPaper - no local files to back up
''')
W='M:world/level/storage/PrimaryLevelData.java'
R(W,'''        // CraftBukkit end
        this.thundering = thundering;
    }''','''        // CraftBukkit end
        this.thundering = thundering;
        puregero.multipaper.MultiPaperRainHandler.onWeatherChange(this, this.getLevelName()); // MultiPaper
    }''')
R(W,'''        // CraftBukkit end
        this.raining = isRaining;
    }''','''        // CraftBukkit end
        this.raining = isRaining;
        puregero.multipaper.MultiPaperRainHandler.onWeatherChange(this, this.getLevelName()); // MultiPaper
    }''')
