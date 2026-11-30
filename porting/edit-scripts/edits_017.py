import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/MinecraftServer.java'
R(F,'''        if (io.papermc.paper.plugin.PluginInitializerManager.instance().pluginRemapper != null) io.papermc.paper.plugin.PluginInitializerManager.instance().pluginRemapper.shutdown(); // Paper - Plugin remapping
        this.getConnection().stop();
        this.isSaving = true;''','''        if (io.papermc.paper.plugin.PluginInitializerManager.instance().pluginRemapper != null) io.papermc.paper.plugin.PluginInitializerManager.instance().pluginRemapper.shutdown(); // Paper - Plugin remapping
        this.getConnection().stop();
        // MultiPaper start - release all our chunk locks so other servers can take over
        for (ServerLevel world : this.getAllLevels()) {
            final ca.spottedleaf.moonrise.common.list.ReferenceList<net.minecraft.world.level.chunk.LevelChunk> entityTickingChunks = ((ca.spottedleaf.moonrise.patches.chunk_system.level.ChunkSystemServerLevel) world).moonrise$getEntityTickingChunks();
            for (final net.minecraft.world.level.chunk.LevelChunk chunk : entityTickingChunks.toArray(new net.minecraft.world.level.chunk.LevelChunk[0])) {
                final ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder chunkHolder = chunk.moonrise$getChunkHolder();
                if (chunkHolder != null && chunkHolder.hasExternalLockRequest) {
                    puregero.multipaper.MultiPaper.unlockChunk(chunkHolder, chunk, chunkHolder.getEntityChunk());
                }
            }
        }
        // MultiPaper end - release all our chunk locks so other servers can take over
        this.isSaving = true;''')
R(F,'''        LOGGER.info("All RegionFile I/O tasks to complete");''','''        LOGGER.info("All RegionFile I/O tasks to complete");
        LOGGER.info("Flushing MultiPaper Master connection"); // MultiPaper
        puregero.multipaper.MultiPaper.flushMasterConnectionAsync().join(); // MultiPaper
        LOGGER.info("Closing MultiPaper File Syncer"); // MultiPaper
        puregero.multipaper.MultiPaperFileSyncer.onStop().join(); // MultiPaper''')
R(F,'''        LOGGER.info("Stopping server");
        Commands.COMMAND_SENDING_POOL.shutdownNow();''','''        // MultiPaper start - add a watchdog to the server stopping
        final Thread multiPaperShutdownThread = Thread.currentThread();
        Thread shutdownWatchdog = new Thread(() -> {
            long start = System.currentTimeMillis();
            int count = 0;
            while (true) {
                try {
                    Thread.sleep(10000);
                } catch (InterruptedException e) {
                    return;
                }
                LOGGER.error("The server has not stopped after {} seconds! Creating thread dump", (System.currentTimeMillis() - start) / 1000);
                if (multiPaperShutdownThread.isAlive()) {
                    LOGGER.error("{} Stack:", multiPaperShutdownThread.getName());
                    for (StackTraceElement element : io.papermc.paper.util.StacktraceDeobfuscator.INSTANCE.deobfuscateStacktrace(multiPaperShutdownThread.getStackTrace())) {
                        LOGGER.error("\\t{}", element);
                    }
                } else {
                    LOGGER.error("\\tThe shutdown thread isn't alive!!!");
                }

                if ((++count) % 6 == 0) {
                    LOGGER.error("All thread stacks:");
                    for (java.util.Map.Entry<Thread, StackTraceElement[]> entry : Thread.getAllStackTraces().entrySet()) {
                        LOGGER.error("\\t{} Stack:", entry.getKey().getName());
                        for (StackTraceElement element : io.papermc.paper.util.StacktraceDeobfuscator.INSTANCE.deobfuscateStacktrace(entry.getValue())) {
                            LOGGER.error("\\t\\t{}", element);
                        }
                    }
                }
            }
        }, "Stopping-Watchdog");
        shutdownWatchdog.setDaemon(true);
        shutdownWatchdog.start();
        // MultiPaper end - add a watchdog to the server stopping
        LOGGER.info("Stopping server");
        Commands.COMMAND_SENDING_POOL.shutdownNow();''')
R(F,'''        this.ticksUntilAutosave--;
        // Paper start - Incremental chunk and player saving''','''        puregero.multipaper.MultiPaper.tick(); // MultiPaper

        this.ticksUntilAutosave--;
        // Paper start - Incremental chunk and player saving''')
R(F,'''        this.smoothedTickTimeMillis = this.smoothedTickTimeMillis * 0.8F + (float)l / (float)TimeUtil.NANOSECONDS_PER_MILLISECOND * 0.19999999F;
        this.logTickMethodTime(nanos);''','''        this.smoothedTickTimeMillis = this.smoothedTickTimeMillis * 0.8F + (float)l / (float)TimeUtil.NANOSECONDS_PER_MILLISECOND * 0.19999999F;
        // MultiPaper start - report tick time to the master for load balancing
        if (this.tickCount % 20 == 0 || this.multiPaperLastTps < 0) this.multiPaperLastTps = this.getTPS()[0];
        puregero.multipaper.MultiPaper.sendTickTime(l, this.multiPaperLastTps);
        // MultiPaper end - report tick time to the master for load balancing
        this.logTickMethodTime(nanos);''')
R(F,'''    public boolean isIteratingOverLevels = false;''','''    private double multiPaperLastTps = -1; // MultiPaper
    public boolean isIteratingOverLevels = false;''')
R(F,'''            for (Player entityhuman : level.players()) {
                if (!(entityhuman instanceof ServerPlayer) || (!level.isForceTime()''','''            for (Player entityhuman : level.players()) {
                if (puregero.multipaper.MultiPaper.isExternalPlayer(entityhuman)) continue; // MultiPaper - Don't send the time to external players
                if (!(entityhuman instanceof ServerPlayer) || (!level.isForceTime()''')
R(F,'''        this.isIteratingOverLevels = true; // Paper - Throw exception on world create while being ticked
        for (ServerLevel serverLevel : this.getAllLevels()) {''','''        puregero.multipaper.MultiPaperExternalBlocksHandler.tick(); // MultiPaper

        this.isIteratingOverLevels = true; // Paper - Throw exception on world create while being ticked
        for (ServerLevel serverLevel : this.getAllLevels()) {''')
R(F,'''        this.isIteratingOverLevels = false; // Paper - Throw exception on world create while being ticked

        profilerFiller.popPush("connection");''','''        this.isIteratingOverLevels = false; // Paper - Throw exception on world create while being ticked

        puregero.multipaper.MultiPaperDirtyCraftPersistentDataContainer.tick(); // MultiPaper

        profilerFiller.popPush("connection");''')
