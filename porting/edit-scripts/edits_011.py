import sys; sys.path.insert(0,'tools'); from sub import *
# BlockEntity
F='M:world/level/block/entity/BlockEntity.java'
R(F,'''        this.persistentDataContainer = new org.bukkit.craftbukkit.persistence.CraftPersistentDataContainer(DATA_TYPE_REGISTRY); // Paper - always init
    }
''','''        this.persistentDataContainer = new org.bukkit.craftbukkit.persistence.CraftPersistentDataContainer(DATA_TYPE_REGISTRY); // Paper - always init
        this.minecraftKey = BlockEntityType.getKey(this.type); // MultiPaper
    }
''')
R(F,'''    public BlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState blockState) {''','''    public final net.minecraft.resources.@org.jspecify.annotations.Nullable Identifier minecraftKey; // MultiPaper

    public BlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState blockState) {''')
R(F,'''    protected static void setChanged(Level level, BlockPos pos, BlockState state) {
        level.blockEntityChanged(pos);''','''    protected static void setChanged(Level level, BlockPos pos, BlockState state) {
        if (level instanceof net.minecraft.server.level.ServerLevel serverLevel) serverLevel.getChunkSource().blockChanged(pos); // MultiPaper - sync block entity changes to other servers
        level.blockEntityChanged(pos);''')
R('M:world/level/block/entity/ComparatorBlockEntity.java','''    public void setOutputSignal(int output) {
        this.output = output;
    }''','''    public void setOutputSignal(int output) {
        this.output = output;
        this.setChanged(); // MultiPaper
    }''')
# ChunkAccess
R('M:world/level/chunk/ChunkAccess.java','    private volatile boolean unsaved;','    public volatile boolean unsaved; // MultiPaper - make public')
# LevelChunk
L='M:world/level/chunk/LevelChunk.java'
R(L,'''    private final LevelChunkTicks<Block> blockTicks;
    private final LevelChunkTicks<Fluid> fluidTicks;''','''    public net.minecraft.nbt.@Nullable ListTag entitiesToLoad; // MultiPaper
    public net.minecraft.nbt.@Nullable ListTag blockEntitiesToLoad; // MultiPaper
    public LevelChunkTicks<Block> blockTicks; // MultiPaper - make public and non-final
    public LevelChunkTicks<Fluid> fluidTicks; // MultiPaper - make public and non-final''')
R(L,'''        org.bukkit.Server server = this.level.getCraftServer();
        // Paper - rewrite chunk system
        if (server != null) {''','''        org.bukkit.Server server = this.level.getCraftServer();
        // Paper - rewrite chunk system
        puregero.multipaper.MultiPaperChunkHandler.onChunkLoad(this); // MultiPaper
        if (server != null) {''')
R(L,'''    public boolean isUnsaved() {
        // Paper start - rewrite chunk system
        final long gameTime''','''    public boolean isUnsaved() {
        if (puregero.multipaper.MultiPaper.isChunkExternal(this)) return false; // MultiPaper - only save if no one else owns it
        // Paper start - rewrite chunk system
        final long gameTime''')
# Moonrise hook: unlock when no longer entity ticking
R('multipaper-server/src/minecraft/java/ca/spottedleaf/moonrise/paper/util/BaseChunkSystemHooks.java','''        ((ChunkTickServerLevel)(ServerLevel)chunk.getLevel()).moonrise$removeChunkForPlayerTicking(chunk); // Moonrise - chunk tick iteration
    }''','''        ((ChunkTickServerLevel)(ServerLevel)chunk.getLevel()).moonrise$removeChunkForPlayerTicking(chunk); // Moonrise - chunk tick iteration
        // MultiPaper start - release our lock on the chunk once it's no longer entity ticking
        final ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = ((ca.spottedleaf.moonrise.patches.chunk_system.level.chunk.ChunkSystemChunkHolder)holder).moonrise$getRealChunkHolder();
        if (newChunkHolder.hasExternalLockRequest) puregero.multipaper.MultiPaper.unlockChunk(newChunkHolder, newChunkHolder.getCurrentChunk(), newChunkHolder.getEntityChunk());
        // MultiPaper end
    }''')
# ProtoChunk
R('M:world/level/chunk/ProtoChunk.java','''    private final ProtoChunkTicks<Block> blockTicks;
    private final ProtoChunkTicks<Fluid> fluidTicks;''','''    public ProtoChunkTicks<Block> blockTicks; // MultiPaper - make public and non-final
    public ProtoChunkTicks<Fluid> fluidTicks; // MultiPaper - make public and non-final''')
