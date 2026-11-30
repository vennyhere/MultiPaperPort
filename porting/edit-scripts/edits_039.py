import sys; sys.path.insert(0,'tools'); from sub import *
M='M:'
R(M+'network/syncher/SynchedEntityData.java','''    public List<SynchedEntityData.DataValue<?>> packAll() {''','''    // MultiPaper start - Non-nullable list of every value
    public List<SynchedEntityData.DataValue<?>> getAll() {
        List<SynchedEntityData.DataValue<?>> list = new java.util.ArrayList<>();
        for (DataItem<?> dataItem : this.itemsById) {
            if (dataItem != null) list.add(dataItem.value());
        }
        return list;
    }

    public <T> SynchedEntityData.DataItem<T> multiPaperGetItem(EntityDataAccessor<T> key) {
        return (SynchedEntityData.DataItem<T>) this.itemsById[key.id()];
    }
    // MultiPaper end

    public List<SynchedEntityData.DataValue<?>> packAll() {''')
R(M+'world/damagesource/DamageSources.java','''    private final Registry<DamageType> damageTypes;''','''    private final Registry<DamageType> damageTypes;

    // MultiPaper start
    public net.minecraft.core.Holder<DamageType> getDamageType(net.minecraft.resources.ResourceKey<DamageType> key) {
        return this.damageTypes.getOrThrow(key);
    }
    // MultiPaper end''')
R(M+'world/effect/MobEffectInstance.java','''    public boolean isShorterDurationThan(MobEffectInstance other) {
        return''','''    public boolean isShorterDurationThan(MobEffectInstance other) {
        if (true) return other.isInfiniteDuration() || (!this.isInfiniteDuration() && this.duration <= other.duration); // MultiPaper - Override the effect even if they're the same duration
        return''')
R('C:event/CraftEventFactory.java','''            level.getGameRules().set(rule, value, level);
            return new GameRuleSetResult<>(value, false);''','''            level.getGameRules().set(rule, value, level);
            puregero.multipaper.externalserverprotocol.GameRuleUpdatePacket.onGameRuleChange(event.getWorld(), event.getGameRule(), rule.serialize(value)); // MultiPaper
            return new GameRuleSetResult<>(value, false);''')
I=M+'network/protocol/game/ServerboundInteractPacket.java'
R(I,'''    private ServerboundInteractPacket(int entityId, boolean usingSecondaryAction, ServerboundInteractPacket.Action action) {''','''    public final ServerboundInteractPacket.Action getAction() { return this.action; } // MultiPaper - add accessor

    public ServerboundInteractPacket(int entityId, boolean usingSecondaryAction, ServerboundInteractPacket.Action action) { // MultiPaper - make public''')
R(M+'util/thread/BlockableEventLoop.java','''        try {
            while (!isDone.getAsBoolean()) {
                if (!this.pollTask()) {
                    this.waitForTasks();
                }
            }
        } finally {
            this.blockingCount--;
        }''','''        try {
            // MultiPaper start - run all the queued tasks before the next tick
            while (!isDone.getAsBoolean()) {
                if (!this.pollTask()) {
                    this.waitForTasks();
                }
            }
            while (this.pollTask()); // drain anything queued while we were waiting
            // MultiPaper end
        } finally {
            this.blockingCount--;
        }''')
