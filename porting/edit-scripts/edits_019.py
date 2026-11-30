import sys; sys.path.insert(0,'tools'); from sub import *
F='M:server/level/ServerLevel.java'
R(F,'''                    this.setDayTime(this.getDayTime() + event.getSkipAmount());''','''                    this.setDayTime(this.getDayTime() + event.getSkipAmount());
                    puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(new puregero.multipaper.externalserverprotocol.TimeUpdatePacket(this, true)); // MultiPaper''')
R(F,'''            this.entityTickList
                .forEach(
                    entity -> {
                        if (!entity.isRemoved()) {''','''            this.entityTickList
                .forEach(
                    entity -> {
                        if (!puregero.multipaper.MultiPaperEntitiesHandler.tickEntity(entity)) return; // MultiPaper - should we tick this entity?
                        if (!entity.isRemoved()) {''')
R(F,'''            return this.moonrise$getEntityLookup().addNewEntity(entity); // Paper - rewrite chunk system''','''            puregero.multipaper.MultiPaperEntitiesHandler.onEntitySpawn(entity); // MultiPaper
            return this.moonrise$getEntityLookup().addNewEntity(entity); // Paper - rewrite chunk system''')
R(F,'''        this.players.stream().filter(LivingEntity::isSleeping).collect(Collectors.toList()).forEach(player -> player.stopSleepInBed(false, false));''','''        this.players.stream().filter(puregero.multipaper.MultiPaper::isRealPlayer).filter(LivingEntity::isSleeping).collect(Collectors.toList()).forEach(player -> player.stopSleepInBed(false, false)); // MultiPaper - only wake up local players''')
R(F,'''            this.server.getPlayerList().broadcastAll(new net.minecraft.network.protocol.game.ClientboundSetDefaultSpawnPositionPacket(respawnData), this.dimension());''','''            if (!puregero.multipaper.externalserverprotocol.SpawnUpdatePacket.updatingSpawn) puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getWorld().getName(), new puregero.multipaper.externalserverprotocol.SpawnUpdatePacket(this)); // MultiPaper
            this.server.getPlayerList().broadcastAll(new net.minecraft.network.protocol.game.ClientboundSetDefaultSpawnPositionPacket(respawnData), this.dimension());''')
R(F,'''    public @Nullable Entity getEntityOrPart(int id) {''','''    // MultiPaper start
    public @Nullable Entity getEntityOrPart(java.util.UUID uuid) {
        Entity entity = this.getEntities().get(uuid);
        if (entity != null) {
            return entity;
        }

        for (Entity part : this.dragonParts.values()) {
            if (part.getUUID().equals(uuid)) {
                return part;
            }
        }
        return null;
    }
    // MultiPaper end

    public @Nullable Entity getEntityOrPart(int id) {''')
R(F,'''        if (isActive) { // Paper - EAR 2
        entity.tick();''','''        if (isActive) { // Paper - EAR 2
        this.inactiveTracker.track(entity); // MultiPaper
        entity.tick();''')
R(F,'''            if (isActive) {
            passengerEntity.rideTick();''','''            if (isActive) {
            this.inactiveTracker.track(passengerEntity); // MultiPaper
            passengerEntity.rideTick();''')
R(F,'''    private final LevelTicks<Block> blockTicks = new LevelTicks<>(this, this::isPositionTickingWithEntitiesLoaded); // MultiPaper - add level''','''    public final puregero.multipaper.MultiPaperInactiveTracker inactiveTracker = new puregero.multipaper.MultiPaperInactiveTracker(this); // MultiPaper
    private final LevelTicks<Block> blockTicks = new LevelTicks<>(this, this::isPositionTickingWithEntitiesLoaded); // MultiPaper - add level''')
