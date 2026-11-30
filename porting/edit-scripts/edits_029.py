import sys; sys.path.insert(0,'tools'); from sub import *
B='M:world/entity/'
R(B+'TamableAnimal.java','''    private boolean canTeleportTo(BlockPos pos) {
''','''    private boolean canTeleportTo(BlockPos pos) {
        // MultiPaper start - load chunks at owner for pets who owner is external player.
        if (this.getOwner() instanceof puregero.multipaper.ExternalPlayer externalPlayer) {
            org.bukkit.craftbukkit.entity.CraftPlayer player = externalPlayer.getBukkitEntity();
            player.getWorld().getChunkAtAsync(player.getLocation());
        }
        // MultiPaper end
''')
R(B+'ai/goal/RandomStrollGoal.java','''            Vec3 position = this.getPosition();
            if (position == null) {''','''            Vec3 position = this.getPosition();
            if (position == null || !((net.minecraft.server.level.ServerLevel) this.mob.level()).isPositionEntityTicking(net.minecraft.core.BlockPos.containing(position))) { // MultiPaper - don't wander into non-ticking chunks''')
R(B+'ai/navigation/PathNavigation.java','    protected double speedModifier;','    public double speedModifier; // MultiPaper - make public')
R(B+'animal/squid/Squid.java','''                    if (this.isLocalInstanceAuthoritative()) {
                        this.setDeltaMovement(this.movementVector);''','''                    if (this.isLocalInstanceAuthoritative()) {
                        if (this.movementVector.lengthSqr() > 0 && this.level() instanceof net.minecraft.server.level.ServerLevel serverLevel && !serverLevel.isPositionEntityTicking(net.minecraft.core.BlockPos.containing(this.position().add(this.movementVector.scale(20))))) this.movementVector = Vec3.ZERO; // MultiPaper - don't allow squids to wander into non-ticking chunks
                        this.setDeltaMovement(this.movementVector);''')
R(B+'animal/equine/AbstractHorse.java','''    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        this.setEating(input.getBooleanOr("EatingHaystack", false));''','''    protected void readAdditionalSaveData(ValueInput input) {
        super.readAdditionalSaveData(input);
        this.inventory.clearContent(); // MultiPaper - reset inventory before loading data
        this.setEating(input.getBooleanOr("EatingHaystack", false));''')
P=B+'boss/enderdragon/EnderDragonPart.java'
R(P,'''    public EnderDragonPart(EnderDragon parentMob, String name, float width, float height) {
        super(parentMob.getType(), parentMob.level());
        this.size = EntityDimensions.scalable(width, height);
        this.refreshDimensions();
        this.parentMob = parentMob;
        this.name = name;
    }''','''    public EnderDragonPart(EnderDragon parentMob, String name, float width, float height, String uuidSuffix) { // MultiPaper - add unique suffix
        super(parentMob.getType(), parentMob.level());
        this.size = EntityDimensions.scalable(width, height);
        this.refreshDimensions();
        this.parentMob = parentMob;
        this.name = name;
        this.setUUID(deterministicUUID(parentMob.getUUID().toString(), uuidSuffix)); // MultiPaper
    }

    // MultiPaper start - deterministic part UUIDs/ids so parts can be identified across servers
    public void regenerateUUID(EnderDragon owner, String uuidSuffix, int id) {
        this.setId(id);
        this.setUUID(deterministicUUID(owner.getUUID().toString(), uuidSuffix));
    }

    private static java.util.UUID deterministicUUID(String str1, String str2) {
        try {
            java.security.MessageDigest digest = java.security.MessageDigest.getInstance("SHA-256");
            byte[] hash1 = digest.digest(str1.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            byte[] hash2 = digest.digest(str2.getBytes(java.nio.charset.StandardCharsets.UTF_8));
            byte[] combinedHash = new byte[hash1.length + hash2.length];
            System.arraycopy(hash1, 0, combinedHash, 0, hash1.length);
            System.arraycopy(hash2, 0, combinedHash, hash1.length, hash2.length);
            return java.util.UUID.nameUUIDFromBytes(combinedHash);
        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
    // MultiPaper end''')
D=B+'boss/enderdragon/EnderDragon.java'
for (n,w,h,s) in [('head','1.0F','1.0F','head'),('neck','3.0F','3.0F','neck'),('body','5.0F','3.0F','body'),('tail1','2.0F','2.0F','tail1'),('tail2','2.0F','2.0F','tail2'),('tail3','2.0F','2.0F','tail3'),('wing1','4.0F','2.0F','wing1'),('wing2','4.0F','2.0F','wing2')]:
    nm = 'tail' if n.startswith('tail') else ('wing' if n.startswith('wing') else n)
    R(D,f'''        this.{n} = new EnderDragonPart(this, "{nm}", {w}, {h});''',f'''        this.{n} = new EnderDragonPart(this, "{nm}", {w}, {h}, "{s}"); // MultiPaper - unique identifier''')
R(D,'''                setYawPitch(rider.getYRot() - 180F, rider.xRotO * 0.5F);
            }
        };
        // Purpur end - Ridables
    }''','''                setYawPitch(rider.getYRot() - 180F, rider.xRotO * 0.5F);
            }
        };
        // Purpur end - Ridables
        // MultiPaper start - reserve consecutive entity ids for the dragon and its 8 parts so they match across servers
        final int DRAGON_ENTITY_COUNT = 9;
        this.setId(puregero.multipaper.MultiPaperEntityIdManager.next(DRAGON_ENTITY_COUNT)[0]);
        this.regenerateUUIDs();
        // MultiPaper end
    }

    // MultiPaper start
    public void regenerateUUIDs() {
        this.head.regenerateUUID(this, "head", this.getId() + 1);
        this.neck.regenerateUUID(this, "neck", this.getId() + 2);
        this.body.regenerateUUID(this, "body", this.getId() + 3);
        this.tail1.regenerateUUID(this, "tail1", this.getId() + 4);
        this.tail2.regenerateUUID(this, "tail2", this.getId() + 5);
        this.tail3.regenerateUUID(this, "tail3", this.getId() + 6);
        this.wing1.regenerateUUID(this, "wing1", this.getId() + 7);
        this.wing2.regenerateUUID(this, "wing2", this.getId() + 8);
    }
    // MultiPaper end''')
R(B+'npc/villager/AbstractVillager.java','''    public MerchantOffers getOffers() {
        if (this.level() instanceof ServerLevel serverLevel) {
            if (this.offers == null) {''','''    public MerchantOffers getOffers() {
        if (this.level() instanceof ServerLevel serverLevel) {
            if (this.offers == null) {
                if (!ca.spottedleaf.moonrise.common.util.TickThread.isTickThread()) return new MerchantOffers(); // MultiPaper - don't calculate trade offers async''')
M=B+'vehicle/minecart/AbstractMinecart.java'
R(M,'''            this.fallDistance *= 0.5;
        }

        this.firstTick = false;
    }''','''            this.fallDistance *= 0.5;
        }

        this.firstTick = false;

        this.getPushedByExternalPlayers(); // MultiPaper
    }

    // MultiPaper start - external players aren't ticked here, so let them push minecarts
    public void getPushedByExternalPlayers() {
        List<Entity> list = this.level().getEntities(this, this.getBoundingBox(), net.minecraft.world.entity.EntitySelector.pushableBy(this));

        for (Entity entity : list) {
            if (puregero.multipaper.MultiPaper.isExternalPlayer(entity)) {
                this.push(entity);
            }
        }
    }
    // MultiPaper end''')
L=B+'LightningBolt.java'
R(L,'''    protected void readAdditionalSaveData(ValueInput input) {
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
    }''','''    protected void readAdditionalSaveData(ValueInput input) {
        // MultiPaper start - save lightning bolt data
        this.visualOnly = input.getBooleanOr("VisualOnly", false);
        this.seed = input.getLongOr("Seed", this.seed);
        this.flashes = input.getIntOr("Flashes", this.flashes);
        this.life = input.getIntOr("Life", this.life);
        this.setSilent(input.getBooleanOr("IsSilent", this.isSilent()));
        input.read("Cause", net.minecraft.core.UUIDUtil.CODEC).ifPresent(uuid -> {
            if (this.level() instanceof ServerLevel serverLevel) this.cause = serverLevel.getServer().getPlayerList().getPlayer(uuid);
        });
        // MultiPaper end
    }

    @Override
    protected void addAdditionalSaveData(ValueOutput output) {
        // MultiPaper start - save lightning bolt data
        output.putBoolean("VisualOnly", this.visualOnly);
        output.putLong("Seed", this.seed);
        output.putInt("Flashes", this.flashes);
        output.putInt("Life", this.life);
        output.putBoolean("IsSilent", this.isSilent());
        if (this.cause != null) output.store("Cause", net.minecraft.core.UUIDUtil.CODEC, this.cause.getUUID());
        // MultiPaper end
    }''')
