import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/level/ServerPlayer.java'
R(F,'''    private int containerCounter;
''','''    private int containerCounter;
    public puregero.multipaper.@Nullable ExternalServer openContainer; // MultiPaper
    public boolean destroyAndAckHandledByExternalServer = false; // MultiPaper
    public static final java.util.Map<java.util.UUID, Integer> persistentEntityIds = new java.util.concurrent.ConcurrentHashMap<>(); // MultiPaper - persistent entity ids for players across servers
''')
R(F,'''    private ServerPlayer.@Nullable RespawnConfig respawnConfig;''','''    public ServerPlayer.@Nullable RespawnConfig respawnConfig; // MultiPaper - make public''')
R(F,'''    public ServerPlayer(MinecraftServer server, ServerLevel level, GameProfile gameProfile, ClientInformation clientInformation) {
        super(level, gameProfile);
''','''    public ServerPlayer(MinecraftServer server, ServerLevel level, GameProfile gameProfile, ClientInformation clientInformation) {
        super(level, gameProfile);
        // MultiPaper start - persistent entity ids for players across servers
        if (puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.persistentPlayerEntityIds) {
            if (!(this instanceof puregero.multipaper.ExternalPlayer)) {
                Integer value = persistentEntityIds.get(gameProfile.id());
                if (value != null) {
                    this.setId(value);
                }
            }
            persistentEntityIds.put(gameProfile.id(), this.getId());
        }
        // MultiPaper end - persistent entity ids for players across servers
''')
R(F,'''        this.bukkitPickUpLoot = true;
        this.maxHealthCache = this.getMaxHealth();
        // CraftBukkit end
    }''','''        this.bukkitPickUpLoot = true;
        this.maxHealthCache = this.getMaxHealth();
        // CraftBukkit end
        this.getEnderChestInventory().addListener(new puregero.multipaper.MultiPaperEnderChestHandler(this)); // MultiPaper
    }''')
R(F,'''    public void take(Entity entity, int quantity) {
        super.take(entity, quantity);
        this.containerMenu.broadcastChanges();''','''    public void take(Entity entity, int quantity) {
        super.take(entity, quantity);
        if (!puregero.multipaper.MultiPaperEntitiesHandler.takingItem) this.containerMenu.broadcastChanges(); // MultiPaper''')
R(F,'''    public void resetSentInfo() {''','''    // MultiPaper start - sync xp
    public float lastExperienceProgress = 0;
    public int lastTotalExperience = 0;
    public int lastExperienceLevel = 0;
    public void syncExperience() {
        if (this.experienceProgress != this.lastExperienceProgress || this.totalExperience != this.lastTotalExperience || this.experienceLevel != this.lastExperienceLevel) {
            this.lastExperienceProgress = this.experienceProgress;
            this.lastTotalExperience = this.totalExperience;
            this.lastExperienceLevel = this.experienceLevel;
            puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this, new puregero.multipaper.externalserverprotocol.PlayerExperienceUpdatePacket(this, this.experienceProgress, this.totalExperience, this.experienceLevel));
        }
    }
    // MultiPaper end

    public void resetSentInfo() {''')
R(F,'''        this.keepLevel = false;
        this.setDeltaMovement(0, 0, 0); // CraftBukkit - SPIGOT-6948: Reset velocity on death''','''        this.keepLevel = false;
        // MultiPaper start - Syncing experience after reset
        if (puregero.multipaper.MultiPaper.isRealPlayer(this)) {
            // Force resync of local player experience onto other servers if it's non-zero
            this.lastExperienceProgress = 0;
            this.lastExperienceLevel = 0;
            this.lastTotalExperience = 0;
        } else {
            // Don't sync experience for external players
            this.lastExperienceProgress = this.experienceProgress;
            this.lastExperienceLevel = this.experienceLevel;
            this.lastTotalExperience = this.totalExperience;
        }
        // MultiPaper end - Syncing experience after reset
        this.setDeltaMovement(0, 0, 0); // CraftBukkit - SPIGOT-6948: Reset velocity on death''')
R(F,'''            this.connection.send(new ClientboundSetCameraPacket(this.camera));
            this.connection.resetPosition();
        }''','''            this.connection.send(new ClientboundSetCameraPacket(this.camera));
            this.connection.resetPosition();

            if (!puregero.multipaper.externalserverprotocol.PlayerSetCameraPacket.handlingSetCamera) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this, new puregero.multipaper.externalserverprotocol.PlayerSetCameraPacket(this, entityToSpectate)); // MultiPaper
        }''')
R(F,'''        this.respawnConfig = respawnConfig;
        return true;
        // Paper end - Add PlayerSetSpawnEvent''','''        this.respawnConfig = respawnConfig;
        puregero.multipaper.externalserverprotocol.PlayerSetRespawnPosition.broadcastRespawnPosition(this); // MultiPaper
        return true;
        // Paper end - Add PlayerSetSpawnEvent''')
R(F,'''this.level().getChunkSource().sendToTrackingPlayersAndSelf(this, new ClientboundAnimatePacket(target, ClientboundAnimatePacket.CRITICAL_HIT));''','''this.level().getChunkSource().sendToTrackingPlayersAndSelf(target, new ClientboundAnimatePacket(target, ClientboundAnimatePacket.CRITICAL_HIT)); // MultiPaper - send as the entity being critted''')
R(F,'''this.level().getChunkSource().sendToTrackingPlayersAndSelf(this, new ClientboundAnimatePacket(target, ClientboundAnimatePacket.MAGIC_CRITICAL_HIT));''','''this.level().getChunkSource().sendToTrackingPlayersAndSelf(target, new ClientboundAnimatePacket(target, ClientboundAnimatePacket.MAGIC_CRITICAL_HIT)); // MultiPaper - send as the entity being critted''')
R(F,'''            ValueOutput valueOutput = output.child("RootVehicle");
            valueOutput.store("Attach", UUIDUtil.CODEC, vehicle.getUUID());
            rootVehicle.save(valueOutput.child("Entity"));''','''            ValueOutput valueOutput = output.child("RootVehicle");
            valueOutput.store("Attach", UUIDUtil.CODEC, vehicle.getUUID());
            rootVehicle.isSavingVehicle = true; // MultiPaper
            try { // MultiPaper
            rootVehicle.save(valueOutput.child("Entity"));
            } finally { rootVehicle.isSavingVehicle = false; } // MultiPaper''')
