import sys; sys.path.insert(0,'tools'); from sub import *
B='M:world/entity/'
R(B+'Leashable.java','''            if (entity.level() instanceof ServerLevel serverLevel) {
                if (dropItem) {
                    entity.forceDrops = true; // CraftBukkit
                    entity.spawnAtLocation(serverLevel, Items.LEAD);''','''            if (entity.level() instanceof ServerLevel serverLevel) {
                if (dropItem && puregero.multipaper.MultiPaper.isChunkLocal(serverLevel.getChunkIfLoaded(entity.blockPosition()))) { // MultiPaper - only drop leads on the local server
                    entity.forceDrops = true; // CraftBukkit
                    entity.spawnAtLocation(serverLevel, Items.LEAD);''')
R(B+'Leashable.java','''    private static <E extends Entity & Leashable> void restoreLeashFromSave(E entity, Leashable.LeashData leashData) {''','''    public static <E extends Entity & Leashable> void restoreLeashFromSave(E entity, Leashable.LeashData leashData) { // MultiPaper - make public''')
P=B+'projectile/Projectile.java'
R(P,'''        if (this instanceof net.minecraft.world.entity.projectile.throwableitemprojectile.ThrownEnderpearl && this.level().paperConfig().fixes.disableUnloadedChunkEnderpearlExploit && this.level().paperConfig().misc.legacyEnderPearlBehavior) { this.owner = null; }''','''        if (false && this instanceof net.minecraft.world.entity.projectile.throwableitemprojectile.ThrownEnderpearl && this.level().paperConfig().fixes.disableUnloadedChunkEnderpearlExploit && this.level().paperConfig().misc.legacyEnderPearlBehavior) { this.owner = null; } // MultiPaper - pearls must keep their owner when moving between servers''')
R(P,'''    public boolean hasBeenShot = false;''','''    public boolean hasBeenShot = false;
    private boolean hasHitEntity; // MultiPaper''')
R(P,'''    protected void onHit(HitResult result) {
        HitResult.Type type = result.getType();
        if (type == HitResult.Type.ENTITY) {
            EntityHitResult entityHitResult = (EntityHitResult)result;
            Entity entity = entityHitResult.getEntity();''','''    public void onHit0(HitResult hitResult) { this.onHit(hitResult); } // MultiPaper - expose onHit

    protected void onHit(HitResult result) {
        HitResult.Type type = result.getType();
        if (type == HitResult.Type.ENTITY) {
            EntityHitResult entityHitResult = (EntityHitResult)result;
            Entity entity = entityHitResult.getEntity();
            // MultiPaper start - handle entity hits on the entity's server
            if (this.hasHitEntity) {
                return; // Prevent infinite hits of the entity if an external server ignores the projectile hit packet
            }
            this.hasHitEntity = true;
            puregero.multipaper.ExternalServerConnection entityOwner = puregero.multipaper.MultiPaperEntityInteractHandler.getOwner(entity);
            if (entityOwner != null) {
                entityOwner.send(new puregero.multipaper.externalserverprotocol.ProjectileHitEntityPacket(this, entity, result.getLocation()));
                return;
            }
            // MultiPaper end''')
R(B+'projectile/arrow/AbstractArrow.java','''                if (this.getPierceLevel() > 0 && projectileDeflection == ProjectileDeflection.NONE) {
                    continue;
                }''','''                if (false && this.getPierceLevel() > 0 && projectileDeflection == ProjectileDeflection.NONE) { // MultiPaper - temporarily disable piercing to prevent crashes
                    continue;
                }''')
F=B+'projectile/FireworkRocketEntity.java'
R(F,'''        output.storeNullable("SpawningEntity", net.minecraft.core.UUIDUtil.CODEC, this.spawningEntity); // Paper
    }''','''        output.storeNullable("SpawningEntity", net.minecraft.core.UUIDUtil.CODEC, this.spawningEntity); // Paper
        if (this.attachedToEntity != null) output.store("AttachedToEntity", net.minecraft.core.UUIDUtil.CODEC, this.attachedToEntity.getUUID()); // MultiPaper
    }''')
R(F,'''        this.spawningEntity = input.read("SpawningEntity", net.minecraft.core.UUIDUtil.CODEC).orElse(null); // Paper
    }''','''        this.spawningEntity = input.read("SpawningEntity", net.minecraft.core.UUIDUtil.CODEC).orElse(null); // Paper
        // MultiPaper start
        input.read("AttachedToEntity", net.minecraft.core.UUIDUtil.CODEC).ifPresent(uuid -> {
            if (this.level() instanceof net.minecraft.server.level.ServerLevel serverLevel && serverLevel.getEntity(uuid) instanceof LivingEntity livingEntity) {
                this.attachedToEntity = livingEntity;
            }
        });
        // MultiPaper end
    }''')
R(B+'projectile/FishingHook.java','''    private void catchingFish(BlockPos pos) {
''','''    private void catchingFish(BlockPos pos) {
        if (!puregero.multipaper.MultiPaper.isChunkLocal(this.level().getChunkIfLoaded(this.blockPosition()))) return; // MultiPaper - Only catch fish on our own chunks
''')
E=B+'projectile/throwableitemprojectile/ThrownEnderpearl.java'
R(E,'''    public void tick() {
        if (this.level() instanceof ServerLevel serverLevel) {''','''    public void tick() {
        if (this.level() instanceof ServerLevel serverLevel && puregero.multipaper.MultiPaper.isChunkLocal(serverLevel, this.blockPosition())) { // MultiPaper - Fix ender pearls on external entities''')
R(B+'projectile/arrow/ThrownTrident.java','''    public void playerTouch(Player entity) {
        if (this.ownedBy(entity) || this.getOwner() == null) {''','''    public void playerTouch(Player entity) {
        if (!puregero.multipaper.MultiPaper.isChunkLocal(this.level().getChunkIfLoaded(this.blockPosition()))) return; // MultiPaper - ensure we're still ticking this entity
        if (this.ownedBy(entity) || this.getOwner() == null) {''')
