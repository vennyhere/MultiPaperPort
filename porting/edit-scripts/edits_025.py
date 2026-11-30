import sys; sys.path.insert(0,'tools'); from sub import *
R('P:io/papermc/paper/util/sanitizer/ItemObfuscationSession.java','''    public static ItemObfuscationSession start(final ObfuscationLevel level) {
        final ItemObfuscationSession sanitizer = THREAD_LOCAL_SESSION.get();
        sanitizer.switchContext(new ObfuscationContext(sanitizer, null, null, level));''','''    public static ItemObfuscationSession start(ObfuscationLevel level) { // MultiPaper - not final
        if (puregero.multipaper.externalserverprotocol.EntityUpdatePacket.threadsWritingUpdatePackets.contains(Thread.currentThread().getId())) level = ObfuscationLevel.NONE; // MultiPaper - don't sanitize items when we're sending internal packets
        final ItemObfuscationSession sanitizer = THREAD_LOCAL_SESSION.get();
        sanitizer.switchContext(new ObfuscationContext(sanitizer, null, null, level));''')
L='M:world/entity/LivingEntity.java'
R(L,'''    protected void onEffectAdded(MobEffectInstance effectInstance, @Nullable Entity entity) {
        if (!this.level().isClientSide()) {
            this.effectsDirty = true;
            effectInstance.getEffect().value().addAttributeModifiers(this.getAttributes(), effectInstance.getAmplifier());
            this.sendEffectToPassengers(effectInstance);
        }
    }''','''    protected void onEffectAdded(MobEffectInstance effectInstance, @Nullable Entity entity) {
        if (!this.level().isClientSide()) {
            this.effectsDirty = true;
            if (!puregero.multipaper.MultiPaper.isExternalPlayer(this)) { // MultiPaper - external players get their attributes from their own server
            effectInstance.getEffect().value().addAttributeModifiers(this.getAttributes(), effectInstance.getAmplifier());
            this.sendEffectToPassengers(effectInstance);
            } // MultiPaper
        }
        puregero.multipaper.MultiPaperEffectsHandler.onEffectAdd(this, effectInstance); // MultiPaper
    }''')
R(L,'''            if (forced) {
                MobEffect mobEffect = effectInstance.getEffect().value();''','''            if (forced && !puregero.multipaper.MultiPaper.isExternalPlayer(this)) { // MultiPaper
                MobEffect mobEffect = effectInstance.getEffect().value();''')
R(L,'''            this.sendEffectToPassengers(effectInstance);
        }
    }

    protected void onEffectsRemoved(Collection<MobEffectInstance> effects) {
        if (!this.level().isClientSide()) {
            this.effectsDirty = true;

            for (MobEffectInstance mobEffectInstance : effects) {
                mobEffectInstance.getEffect().value().removeAttributeModifiers(this.getAttributes());''','''            this.sendEffectToPassengers(effectInstance);
        }
        puregero.multipaper.MultiPaperEffectsHandler.onEffectAdd(this, effectInstance); // MultiPaper
    }

    protected void onEffectsRemoved(Collection<MobEffectInstance> effects) {
        for (MobEffectInstance mobEffectInstance : effects) puregero.multipaper.MultiPaperEffectsHandler.onEffectRemove(this, mobEffectInstance); // MultiPaper
        if (!this.level().isClientSide()) {
            this.effectsDirty = true;

            for (MobEffectInstance mobEffectInstance : effects) {
                if (!puregero.multipaper.MultiPaper.isExternalPlayer(this)) // MultiPaper
                mobEffectInstance.getEffect().value().removeAttributeModifiers(this.getAttributes());''')
R(L,'''    protected void tickDeath() {''','''    // MultiPaper start
    public void tickDeathIfDead() {
        if (this.isDeadOrDying() && this.level() instanceof ServerLevel serverLevel && serverLevel.shouldTickDeath(this)) {
            this.tickDeath();
        }
    }
    // MultiPaper end

    protected void tickDeath() {''')
R(L,'''    public boolean hurtServer(ServerLevel level, DamageSource damageSource, float amount) {
        if (this.isInvulnerableTo(level, damageSource)) {''','''    public boolean hurtServer(ServerLevel level, DamageSource damageSource, float amount) {
        // MultiPaper start - hurt entities owned by another server on that server
        puregero.multipaper.ExternalServerConnection owner = puregero.multipaper.MultiPaperEntityInteractHandler.getOwner(this);
        if (owner != null) {
            owner.send(new puregero.multipaper.externalserverprotocol.HurtEntityPacket(this, damageSource, amount));
            return false;
        }
        // MultiPaper end
        if (this.isInvulnerableTo(level, damageSource)) {''')
P='M:world/entity/player/Player.java'
R(P,'''        this.attackStrengthTicker++;
        this.itemSwapTicker++;
        ItemStack mainHandItem = this.getMainHandItem();
        if (!ItemStack.matches(this.lastItemInMainHand, mainHandItem)) {
            if (!ItemStack.isSameItem(this.lastItemInMainHand, mainHandItem)) {
                this.resetAttackStrengthTicker(); // Paper - diff on change (detectEquipmentUpdates override)
            }

            this.lastItemInMainHand = mainHandItem.copy();
        }''','''        this.tickAttackStrength(); // MultiPaper
        this.itemSwapTicker++;
        this.tickAttackStrengthAfter(); // MultiPaper''')
R(P,'''    private void touch(Entity entity) {
''','''    // MultiPaper start - split so the attack strength of external players can be ticked separately
    public void tickAttackStrength() {
        this.attackStrengthTicker++;
    }

    public void tickAttackStrengthAfter() {
        ItemStack mainHandItem = this.getMainHandItem();
        if (this.lastItemInMainHand != mainHandItem && !ItemStack.matches(this.lastItemInMainHand, mainHandItem)) { // MultiPaper - don't compare items if they're the same item
            if (!ItemStack.isSameItem(this.lastItemInMainHand, mainHandItem)) {
                this.resetAttackStrengthTicker(); // Paper - diff on change (detectEquipmentUpdates override)
            }

            this.lastItemInMainHand = mainHandItem.copy();
        }
    }
    // MultiPaper end

    private void touch(Entity entity) {
        if (puregero.multipaper.MultiPaperEntityInteractHandler.touchEntity(this, entity)) return; // MultiPaper
''')
R(P,'''    public void resetAttackStrengthTicker() {
''','''    public void resetAttackStrengthTicker() {
        puregero.multipaper.externalserverprotocol.PlayerResetAttackStrengthPacket.broadcastResetAttackStrength(this); // MultiPaper
''')
