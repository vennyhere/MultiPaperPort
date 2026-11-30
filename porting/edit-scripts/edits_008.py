import sys; sys.path.insert(0,'tools'); from sub import *
F='M:world/ticks/LevelTicks.java'
R(F,'''    public LevelTicks(LongPredicate tickCheck) {
        this.tickCheck = tickCheck;
    }''','''    public net.minecraft.server.level.@org.jspecify.annotations.Nullable ServerLevel level; // MultiPaper - add level

    public LevelTicks(LongPredicate tickCheck) {
        this.tickCheck = tickCheck;
    }

    // MultiPaper start - add level
    public LevelTicks(net.minecraft.server.level.ServerLevel level, LongPredicate tickCheck) {
        this(tickCheck);
        this.level = level;
    }
    // MultiPaper end - add level''')
R(F,'''                } else if (levelChunkTicks.count() > 0 && !MultiPaper.isChunkLocal(level.chunkTaskScheduler.chunkHolderManager.getChunkHolder(l))) {
                    levelChunkTicks.getAll().forEach(tick -> tick.triggerTick++);''','''                } else if (this.level != null && levelChunkTicks.count() > 0 && !puregero.multipaper.MultiPaper.isChunkLocal(this.level.moonrise$getChunkTaskScheduler().chunkHolderManager.getChunkHolder(longKey))) {
                    levelChunkTicks.getAll().forEach(tick -> tick.triggerTick++); // Freeze ticks in chunks we don't own''')
R('M:server/level/ServerLevel.java','''    private final LevelTicks<Block> blockTicks = new LevelTicks<>(this::isPositionTickingWithEntitiesLoaded);
    private final LevelTicks<Fluid> fluidTicks = new LevelTicks<>(this::isPositionTickingWithEntitiesLoaded);''','''    private final LevelTicks<Block> blockTicks = new LevelTicks<>(this, this::isPositionTickingWithEntitiesLoaded); // MultiPaper - add level
    private final LevelTicks<Fluid> fluidTicks = new LevelTicks<>(this, this::isPositionTickingWithEntitiesLoaded); // MultiPaper - add level''')
S='M:world/ticks/ScheduledTick.java'
R(S,'''public record ScheduledTick<T>(T type, BlockPos pos, long triggerTick, TickPriority priority, long subTickOrder) {''','''// MultiPaper start - transform ScheduledTick from a record into a class so ticks can be frozen in chunks owned by other servers
public final class ScheduledTick<T> {
    private final T type; public T type() { return this.type; }
    private final BlockPos pos; public BlockPos pos() { return this.pos; }
    public long triggerTick; public long triggerTick() { return this.triggerTick; }
    private final TickPriority priority; public TickPriority priority() { return this.priority; }
    private final long subTickOrder; public long subTickOrder() { return this.subTickOrder; }

    @Override
    public boolean equals(Object o) {
        return this == o || o instanceof ScheduledTick<?> that && this.triggerTick == that.triggerTick && this.subTickOrder == that.subTickOrder
            && java.util.Objects.equals(this.type, that.type) && java.util.Objects.equals(this.pos, that.pos) && this.priority == that.priority;
    }

    @Override
    public int hashCode() {
        return java.util.Objects.hash(this.type, this.pos, this.triggerTick, this.priority, this.subTickOrder);
    }

    @Override
    public String toString() {
        return "ScheduledTick[type=" + this.type + ", pos=" + this.pos + ", triggerTick=" + this.triggerTick + ", priority=" + this.priority + ", subTickOrder=" + this.subTickOrder + "]";
    }
// MultiPaper end''')
