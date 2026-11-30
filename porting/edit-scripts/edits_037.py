import sys; sys.path.insert(0,'tools'); from sub import *
A='M:server/PlayerAdvancements.java'
R(A,'''    private void load(ServerAdvancementManager manager) {
        if (Files.isRegularFile(this.playerSavePath)) {
            try (Reader bufferedReader = Files.newBufferedReader(this.playerSavePath, StandardCharsets.UTF_8)) {''','''    // MultiPaper start - advancements are stored on the master
    private String multiPaperWorldName() {
        return this.playerSavePath.toAbsolutePath().getParent().getParent().getFileName().toString();
    }

    public JsonElement generateJson() {
        return this.codec.encodeStart(JsonOps.INSTANCE, this.asData()).getOrThrow();
    }
    // MultiPaper end

    private void load(ServerAdvancementManager manager) {
        // MultiPaper start - advancements are stored on the master
        String multiPaperJson = null;
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            multiPaperJson = puregero.multipaper.ExternalPlayer.loadedAdvancements.remove(this.player.getUUID());
            if (multiPaperJson == null) multiPaperJson = puregero.multipaper.MultiPaper.readAdvancements(this.multiPaperWorldName(), this.player.getStringUUID());
        }
        if ((multiPaperJson != null && !multiPaperJson.isEmpty()) || (!puregero.multipaper.MultiPaper.useMasterRegionStorage() && Files.isRegularFile(this.playerSavePath))) {
            try (Reader bufferedReader = multiPaperJson != null && !multiPaperJson.isEmpty() ? new java.io.StringReader(multiPaperJson) : Files.newBufferedReader(this.playerSavePath, StandardCharsets.UTF_8)) {
        // MultiPaper end''')
R(A,'''        JsonElement jsonElement = this.codec.encodeStart(JsonOps.INSTANCE, this.asData()).getOrThrow();

        try {
            FileUtil.createDirectoriesSafe(this.playerSavePath.getParent());''','''        JsonElement jsonElement = this.generateJson(); // MultiPaper

        try {
            // MultiPaper start - advancements are stored on the master
            if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
                puregero.multipaper.MultiPaper.writeAdvancements(this.multiPaperWorldName(), this.player.getStringUUID(), GSON.toJson(jsonElement));
                return;
            }
            // MultiPaper end
            FileUtil.createDirectoriesSafe(this.playerSavePath.getParent());''')
R(A,'''            this.unregisterListeners(advancement);
            this.progressChanged.add(advancement);
            flag = true;
            if (!isDone && orStartProgress.isDone()) {''','''            puregero.multipaper.externalserverprotocol.AdvancementGrantProgressPacket.onAdvancementGrantProgress(this.player, advancement, criterionKey); // MultiPaper
            this.unregisterListeners(advancement);
            this.progressChanged.add(advancement);
            flag = true;
            if (!isDone && orStartProgress.isDone() && puregero.multipaper.MultiPaper.isRealPlayer(this.player)) { // MultiPaper - only broadcast advancement message for our players''')
S='M:stats/ServerStatsCounter.java'
R(S,'''    public ServerStatsCounter(MinecraftServer server, Path file) {
        this.file = file;
        if (Files.isRegularFile(file)) {
            try (Reader bufferedReader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {''','''    public ServerStatsCounter(MinecraftServer server, Path file) {
        this.file = file;
        // MultiPaper start - stats are stored on the master
        String multiPaperJson = null;
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            final String uuid = file.getFileName().toString().split("\\\\.")[0];
            try {
                multiPaperJson = puregero.multipaper.ExternalPlayer.loadedStats.remove(java.util.UUID.fromString(uuid));
            } catch (IllegalArgumentException e) {
                LOGGER.warn("Invalid UUID was passed, possibly a plugin doing weird stuff, you can safely ignore this if you are using such plugins: {}", e.getMessage());
            }
            if (multiPaperJson == null) multiPaperJson = puregero.multipaper.MultiPaper.readStats(this.multiPaperWorldName(), uuid);
        }
        if ((multiPaperJson != null && !multiPaperJson.isEmpty()) || (!puregero.multipaper.MultiPaper.useMasterRegionStorage() && Files.isRegularFile(file))) {
            try (Reader bufferedReader = multiPaperJson != null && !multiPaperJson.isEmpty() ? new java.io.StringReader(multiPaperJson) : Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
        // MultiPaper end''')
R(S,'''    public void save() {
        if (org.spigotmc.SpigotConfig.disableStatSaving) return; // Spigot
        try {''','''    // MultiPaper start
    private String multiPaperWorldName() {
        return this.file.toAbsolutePath().getParent().getParent().getFileName().toString();
    }

    public String toJsonString() {
        return GSON.toJson(this.toJson());
    }
    // MultiPaper end

    public void save() {
        if (org.spigotmc.SpigotConfig.disableStatSaving) return; // Spigot
        // MultiPaper start - stats are stored on the master
        if (puregero.multipaper.MultiPaper.useMasterRegionStorage()) {
            puregero.multipaper.MultiPaper.writeStats(this.multiPaperWorldName(), this.file.getFileName().toString().split("\\\\.")[0], this.toJsonString());
            return;
        }
        // MultiPaper end
        try {''')
R('M:stats/StatsCounter.java','''        this.setValue(player, stat, i);''','''        puregero.multipaper.MultiPaperStatHandler.onStatIncrease(player, stat, amount); // MultiPaper
        this.setValue(player, stat, i);''')
R('M:stats/ServerRecipeBook.java','''    public boolean contains(ResourceKey<Recipe<?>> recipe) {
        return this.known.contains(recipe);''','''    public boolean contains(ResourceKey<Recipe<?>> recipe) {
        if (recipe != null) return true; // MultiPaper - who cares if they use a recipe that they don't have, no point trying to sync this between servers
        return this.known.contains(recipe);''')
