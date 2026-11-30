import sys; sys.path.insert(0,'tools'); from sub import *
F='M:world/entity/Entity.java'
MP='puregero.multipaper.'
R(F,'''    private int id = ENTITY_COUNTER.incrementAndGet();''','''    private int id = puregero.multipaper.MultiPaperEntityIdManager.next(); // MultiPaper - sync entity ids''')
R(F,'''    public boolean noPhysics;''','''    public boolean noPhysics;
    public boolean sendChangesThisTick = false; // MultiPaper
    public boolean isSyncing = false; // MultiPaper - add isSyncing
    public boolean isSavingVehicle = false; // MultiPaper - add isSavingVehicle
    public volatile boolean fake = false; // MultiPaper - Fake entity nms''')
R(F,'''    protected static final EntityDataAccessor<Pose> DATA_POSE = SynchedEntityData.defineId(Entity.class, EntityDataSerializers.POSE);''','''    public static final EntityDataAccessor<Pose> DATA_POSE = SynchedEntityData.defineId(Entity.class, EntityDataSerializers.POSE); // MultiPaper - make public''')
R(F,'''    @Override
    public boolean equals(Object other) {
        return other instanceof Entity && ((Entity)other).id == this.id;
    }

    @Override
    public int hashCode() {
        return this.id;
    }
''','''    // MultiPaper start - The Vanilla server never changes an entity's id from the randomly generated one, so we can use Java's built in equals and hashcode instead
    // The Vanilla client does actually use these methods, but the server does not
    // Since MultiPaper does change the entity's id, these can return true when the entities are not actually equal
    // @Override
    // public boolean equals(Object other) {
    //     return other instanceof Entity && ((Entity)other).id == this.id;
    // }
    //
    // @Override
    // public int hashCode() {
    //     return this.id;
    // }
    // MultiPaper end
''')
# 0024 - only apply inside-block effects for blocks on our server (or portals etc for real players)
R(F,'''                    atomicInteger.set(index);
                    BlockState blockState = this.level().getBlockState(pos);
                    if (blockState.isAir()) {''','''                    atomicInteger.set(index);
                    // MultiPaper start - Only check for blocks on our server (or portals)
                    final boolean multiPaperExternalChunk = puregero.multipaper.MultiPaper.isChunkExternal(this.level().getChunkIfLoaded(pos));
                    if (multiPaperExternalChunk || puregero.multipaper.MultiPaper.isExternalPlayer(this)) {
                        final BlockState multiPaperState = this.level().getBlockState(pos);
                        final Block multiPaperBlock = multiPaperState.getBlock();
                        final boolean tickOnLocalServer = this instanceof ServerPlayer && (multiPaperBlock instanceof net.minecraft.world.level.block.NetherPortalBlock || multiPaperBlock instanceof net.minecraft.world.level.block.EndPortalBlock || multiPaperBlock instanceof net.minecraft.world.level.block.PowderSnowBlock || multiPaperBlock instanceof net.minecraft.world.level.block.SweetBerryBushBlock || multiPaperBlock instanceof net.minecraft.world.level.block.WebBlock);
                        if (!(tickOnLocalServer && puregero.multipaper.MultiPaper.isRealPlayer(this)) && multiPaperExternalChunk) return true;
                        if (tickOnLocalServer && puregero.multipaper.MultiPaper.isExternalPlayer(this)) return true;
                    }
                    // MultiPaper end
                    BlockState blockState = this.level().getBlockState(pos);
                    if (blockState.isAir()) {''')
# 0042 - manual water check
R(F,'''    public boolean isInWater() {
        return this.wasTouchingWater;
    }''','''    public boolean isInWater() {
        // MultiPaper start - Manually check if touching water for non-ticked entities
        if (puregero.multipaper.MultiPaper.isExternalPlayer(this) || (!puregero.multipaper.MultiPaper.isRealPlayer(this) && !puregero.multipaper.MultiPaper.isChunkLocal(this.level.getChunkIfLoaded(this.blockPosition())))) {
            AABB axisalignedbb = this.getBoundingBox().deflate(0.001D);
            int minBlockX = Mth.floor(axisalignedbb.minX);
            int maxBlockX = Mth.ceil(axisalignedbb.maxX);
            int minBlockY = Mth.floor(axisalignedbb.minY);
            int maxBlockY = Mth.ceil(axisalignedbb.maxY);
            int minBlockZ = Mth.floor(axisalignedbb.minZ);
            int maxBlockZ = Mth.ceil(axisalignedbb.maxZ);

            final int minSection = ca.spottedleaf.moonrise.common.util.WorldUtil.getMinSection(this.level);
            final int maxSection = ca.spottedleaf.moonrise.common.util.WorldUtil.getMaxSection(this.level);
            final int minBlock = minSection << 4;
            final int maxBlock = (maxSection << 4) | 15;

            if (minBlockY > maxBlock || maxBlockY < minBlock) {
                return false;
            }

            int minYIterate = Math.max(minBlock, minBlockY);
            int maxYIterate = Math.min(maxBlock, maxBlockY);

            for (int currChunkZ = minBlockZ >> 4; currChunkZ <= maxBlockZ >> 4; ++currChunkZ) {
                int minZ = currChunkZ == minBlockZ >> 4 ? minBlockZ & 15 : 0;
                int maxZ = currChunkZ == maxBlockZ >> 4 ? maxBlockZ & 15 : 16;

                for (int currChunkX = minBlockX >> 4; currChunkX <= maxBlockX >> 4; ++currChunkX) {
                    int minX = currChunkX == minBlockX >> 4 ? minBlockX & 15 : 0;
                    int maxX = currChunkX == maxBlockX >> 4 ? maxBlockX & 15 : 16;

                    net.minecraft.world.level.chunk.ChunkAccess chunk = this.level.getChunkIfLoadedImmediately(currChunkX, currChunkZ);
                    if (chunk == null) {
                        return false; // if we're touching an unloaded chunk then it's false
                    }

                    net.minecraft.world.level.chunk.LevelChunkSection[] sections = chunk.getSections();

                    for (int currY = minYIterate; currY < maxYIterate; ++currY) {
                        net.minecraft.world.level.chunk.LevelChunkSection section = sections[(currY >> 4) - minSection];

                        if (section == null || section.hasOnlyAir() || !section.maybeHas(state -> !state.getFluidState().isEmpty())) {
                            currY = (currY & ~(15)) + 15; // skip to the next section
                            continue;
                        }

                        net.minecraft.world.level.chunk.PalettedContainer<BlockState> blocks = section.states;

                        for (int currZ = minZ; currZ < maxZ; ++currZ) {
                            for (int currX = minX; currX < maxX; ++currX) {
                                int localBlockIndex = (currX) | (currZ << 4) | ((currY & 15) << 8);
                                if (blocks.get(localBlockIndex).getFluidState().is(FluidTags.WATER)) {
                                    return true;
                                }
                            }
                        }
                    }
                }
            }

            return false;
        }
        // MultiPaper end
        return this.wasTouchingWater;
    }''')
# 0027 - serialization while syncing
R(F,'''            if ((!this.persist && !forceSerialization) || encodeId == null) { // CraftBukkit - persist flag // Paper - Raw entity serialization API''','''            if ((!this.isSyncing && !this.persist && !forceSerialization) || encodeId == null) { // CraftBukkit - persist flag // Paper - Raw entity serialization API // MultiPaper - only use the persist flag if we're not syncing between servers''')
R(F,'''    public boolean save(ValueOutput output) {
        return !this.isPassenger() && this.saveAsPassenger(output);
    }''','''    public boolean save(ValueOutput output) {
        return (this.isSyncing || !this.isPassenger()) && this.saveAsPassenger(output); // MultiPaper - Save passengers when syncing
    }''')
R(F,'''        return (type.canSerialize() || includeNonSaveable) ? key.toString() : null; // Paper - Raw entity serialization API''','''        return (type.canSerialize() || includeNonSaveable || (this.isSyncing && !(this instanceof ServerPlayer))) ? key.toString() : null; // Paper - Raw entity serialization API // MultiPaper - add isSyncing''')
R(F,'''    public void saveWithoutId(ValueOutput output, boolean includeAll, boolean includeNonSaveable, boolean forceSerialization) {
        // Paper end - Raw entity serialization API
        // CraftBukkit end
        try {''','''    public void saveWithoutId(ValueOutput output, boolean includeAll, boolean includeNonSaveable, boolean forceSerialization) {
        // Paper end - Raw entity serialization API
        // CraftBukkit end
        try {
            // MultiPaper start
            if (this.isSyncing && puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.syncEntityIds) output.putInt("EntityId", this.getId());
            if (this.isSavingVehicle && puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.persistentVehicleEntityIdsSeconds > 0) {
                output.putInt("VehicleEntityId", this.getId());
                output.putLong("VehicleEntityIdExpireTime", System.currentTimeMillis());
            }
            // MultiPaper end''')
R(F,'''                for (Entity entity : this.getPassengers()) {
                    ValueOutput valueOutput = valueOutputList.addChild();
                    if (!entity.saveAsPassenger(valueOutput, includeAll, includeNonSaveable, forceSerialization)) { // CraftBukkit - pass on includeAll // Paper - Raw entity serialization API
                        valueOutputList.discardLast();
                    }
                }''','''                for (Entity entity : this.getPassengers()) {
                    ValueOutput valueOutput = valueOutputList.addChild();
                    // MultiPaper start
                    final boolean wasSyncing = entity.isSyncing, wasSavingVehicle = entity.isSavingVehicle;
                    if (this.isSyncing) entity.isSyncing = true;
                    if (this.isSavingVehicle) entity.isSavingVehicle = true;
                    try {
                    // MultiPaper end
                    if (!entity.saveAsPassenger(valueOutput, includeAll, includeNonSaveable, forceSerialization)) { // CraftBukkit - pass on includeAll // Paper - Raw entity serialization API
                        valueOutputList.discardLast();
                    }
                    } finally { entity.isSyncing = wasSyncing; entity.isSavingVehicle = wasSavingVehicle; } // MultiPaper
                }''')
R(F,'''    public void load(ValueInput input) {
        try {
            Vec3 vec3 = input.read("Pos", Vec3.CODEC).orElse(Vec3.ZERO);''','''    public void load(ValueInput input) {
        try {
            // MultiPaper start
            if (!(this instanceof ServerPlayer) && puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.syncEntityIds) {
                input.getInt("EntityId").ifPresent(entityId -> {
                    if (this.getId() != entityId) {
                        if (this.level != null && this.level.getEntity(entityId) != null) {
                            LOGGER.warn("Failed to sync entity id " + entityId + " for " + this + ". This entity id is already mapped to: " + this.level.getEntity(entityId));
                        } else {
                            this.setId(entityId);
                        }
                    }
                });
            }
            if (!(this instanceof ServerPlayer)) {
                final java.util.Optional<Integer> vehicleEntityId = input.getInt("VehicleEntityId");
                final java.util.Optional<Long> vehicleEntityIdExpireTime = input.getLong("VehicleEntityIdExpireTime");
                if (vehicleEntityId.isPresent() && vehicleEntityIdExpireTime.isPresent() && vehicleEntityIdExpireTime.get() > System.currentTimeMillis() - puregero.multipaper.config.MultiPaperConfiguration.get().syncSettings.persistentVehicleEntityIdsSeconds * 1000L) {
                    final int entityId = vehicleEntityId.get();
                    if (this.getId() != entityId) {
                        if (this.level != null && this.level.getEntity(entityId) != null) {
                            LOGGER.warn("Failed to persist vehicle entity id " + entityId + " for " + this + ". This entity id is already mapped to: " + this.level.getEntity(entityId));
                        } else {
                            this.setId(entityId);
                        }
                    }
                }
            }
            // MultiPaper end
            Vec3 vec3 = input.read("Pos", Vec3.CODEC).orElse(Vec3.ZERO);''')
R(F,'''            input.read("UUID", UUIDUtil.CODEC).ifPresent(uuid -> {
                this.uuid = uuid;
                this.stringUUID = this.uuid.toString();
            });''','''            input.read("UUID", UUIDUtil.CODEC).ifPresent(uuid -> {
                this.uuid = uuid;
                this.stringUUID = this.uuid.toString();
            });
            if (this instanceof net.minecraft.world.entity.boss.enderdragon.EnderDragon enderDragon) enderDragon.regenerateUUIDs(); // MultiPaper''')
# Passenger events
R(F,'''                    org.bukkit.event.vehicle.VehicleEnterEvent event = new org.bukkit.event.vehicle.VehicleEnterEvent((org.bukkit.entity.Vehicle) entity.getBukkitEntity(), this.getBukkitEntity());''','''                    org.bukkit.event.vehicle.VehicleEnterEvent event = new org.bukkit.event.vehicle.VehicleEnterEvent((org.bukkit.entity.Vehicle) entity.getBukkitEntity(), this.getBukkitEntity());
                    if (puregero.multipaper.MultiPaperEntitiesHandler.modifyingPassengers) event = null; // MultiPaper - don't call VehicleEnterEvent if we're syncing the passengers from another server''') if False else None
import re
fp=path(F); s=open(fp,encoding='utf-8',newline='').read()
n=0
for ev in ['org.bukkit.event.vehicle.VehicleEnterEvent event','org.bukkit.event.entity.EntityMountEvent event','org.bukkit.event.vehicle.VehicleExitEvent event','org.bukkit.event.entity.EntityDismountEvent event']:
    i=s.index(ev)
    j=s.index('if (this.valid) {', i)
    if j-i>1500: raise SystemExit('valid check too far for '+ev)
    s=s[:j]+'if (this.valid && !puregero.multipaper.MultiPaperEntitiesHandler.modifyingPassengers) { // MultiPaper - don\'t call this event if we\'re syncing the passengers from another server'+s[j+len('if (this.valid) {'):]
    n+=1
open(fp,'w',encoding='utf-8',newline='').write(s); print('events patched',n)
R(F,'''                    entity.getIndirectPassengersStream()
                        .filter(entity2 -> entity2 instanceof ServerPlayer)
                        .forEach(entity2 -> CriteriaTriggers.START_RIDING_TRIGGER.trigger((ServerPlayer)entity2));
                }

                return true;''','''                    entity.getIndirectPassengersStream()
                        .filter(entity2 -> entity2 instanceof ServerPlayer)
                        .forEach(entity2 -> CriteriaTriggers.START_RIDING_TRIGGER.trigger((ServerPlayer)entity2));
                }

                // MultiPaper start - inform the player's server that they are now riding an entity and hand them the entity's data
                Entity multiPaperRootVehicle = this.getRootVehicle();
                if (puregero.multipaper.MultiPaperEntitiesHandler.getControllingPassenger(multiPaperRootVehicle) == this && puregero.multipaper.MultiPaper.isChunkLocal(this.level.getChunkIfLoaded(multiPaperRootVehicle.blockPosition())) && this instanceof puregero.multipaper.ExternalPlayer player) {
                    puregero.multipaper.externalserverprotocol.EntityUpdateWithDependenciesPacket.sendVehicleAndPassengersPacketsRecursivelyToServers(multiPaperRootVehicle, List.of(player.externalServerConnection.externalServer));
                }
                // MultiPaper end
                return true;''')
R(F,'''        if (this.vehicle != null) {
            Entity entity = this.vehicle;
            this.vehicle = null;
            if (!entity.removePassenger(this, suppressCancellation)) this.vehicle = entity; // CraftBukkit // Paper - Force entity dismount during teleportation''','''        if (this.vehicle != null) {
            boolean wasControllingPassenger = puregero.multipaper.MultiPaperEntitiesHandler.getControllingPassenger(this.vehicle) == this; // MultiPaper
            Entity entity = this.vehicle;
            this.vehicle = null;
            if (!entity.removePassenger(this, suppressCancellation)) this.vehicle = entity; // CraftBukkit // Paper - Force entity dismount during teleportation
            // MultiPaper start - inform other servers that the player is no longer riding the entity and hand them the entity's data
            if (this.vehicle == null && puregero.multipaper.MultiPaper.isRealPlayer(this) && wasControllingPassenger && !puregero.multipaper.externalserverprotocol.EntityRemovePacket.removedEntities.containsKey(entity.getRootVehicle().getUUID())) {
                ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(entity);
                // Any server might now be controlling this vehicle
                java.util.Set<puregero.multipaper.ExternalServer> servers = new java.util.LinkedHashSet<>(newChunkHolder == null ? java.util.Collections.emptyList() : newChunkHolder.externalEntitiesSubscribers);

                if (puregero.multipaper.MultiPaperEntitiesHandler.getControllingPassenger(entity.getRootVehicle()) instanceof puregero.multipaper.ExternalPlayer newController) {
                    // Make sure we send the vehicle to the new controlling passenger, even if they don't have the chunk loaded
                    servers.add(newController.externalServerConnection.externalServer);
                }

                this.closeInventoriesRecursive(entity.getRootVehicle()); // Close any open inventories on the vehicle
                puregero.multipaper.externalserverprotocol.EntityUpdateWithDependenciesPacket.sendVehicleAndPassengersPacketsRecursivelyToServers(entity.getRootVehicle(), servers);
            }
            // MultiPaper end''')
R(F,'''    public void ejectPassengers() {''','''    // MultiPaper start - allow for removing passengers when unloading an external chunk
    public void forceEjectPassengers() {
        for (Entity passenger : this.passengers) {
            passenger.vehicle = null;
        }
        this.passengers = ImmutableList.of();
    }

    // close inventories when an entity changes servers
    private void closeInventoriesRecursive(Entity entity) {
        if (entity instanceof net.minecraft.world.Container container) {
            java.util.List<org.bukkit.entity.HumanEntity> viewers = container.getViewers();
            if (!viewers.isEmpty()) {
                for (org.bukkit.entity.HumanEntity viewer : new ArrayList<>(viewers)) {
                    if (viewer instanceof org.bukkit.craftbukkit.entity.CraftPlayer craftPlayer) {
                        craftPlayer.closeInventory(org.bukkit.event.inventory.InventoryCloseEvent.Reason.UNLOADED);
                    }
                }
            }
        }

        for (Entity passenger : entity.getPassengers()) {
            this.closeInventoriesRecursive(passenger);
        }
    }
    // MultiPaper end

    public void ejectPassengers() {''')
R(F,'''            passenger.boardingCooldown = 60;''','''            // MultiPaper start - Fix Ikea V1 dupe
            if (passenger instanceof ServerPlayer player) {
                player.closeContainer();
            }
            // MultiPaper end
            passenger.boardingCooldown = 60;''')
R(F,'''    private Stream<Entity> getIndirectPassengersStream() {''','''    public Stream<Entity> getIndirectPassengersStream() { // MultiPaper - Make public''')
R(F,'''    public void addDeltaMovement(Vec3 addend) {
''','''    public void addDeltaMovement(Vec3 addend) {
        puregero.multipaper.externalserverprotocol.AddDeltaMovementPacket.broadcast(this, addend); // MultiPaper
''')
R(F,'''        final boolean alreadyRemoved = this.removalReason != null; // Paper - Folia schedulers''','''        final boolean alreadyRemoved = this.removalReason != null; // Paper - Folia schedulers
        puregero.multipaper.MultiPaperEntitiesHandler.onEntityRemove(this, removalReason); // MultiPaper
        puregero.multipaper.externalserverprotocol.EntityRemovePacket.setEntityRemoved(this.getUUID(), removalReason); // MultiPaper''')
R(F,'''            Entity entityx = this.getType().create(newLevel, EntitySpawnReason.DIMENSION_TRAVEL);''','''            // MultiPaper start - Load chunk fully for portals
            final BlockPos multiPaperPos = BlockPos.containing(teleportTransition.position());
            newLevel.getChunkSource().addTicketWithRadius(net.minecraft.server.level.TicketType.PORTAL, new ChunkPos(multiPaperPos), 1);
            newLevel.getChunkAt(multiPaperPos);
            // MultiPaper end - Load chunk fully for portals
            Entity entityx = this.getType().create(newLevel, EntitySpawnReason.DIMENSION_TRAVEL);''')
fp=path(F); s=open(fp,encoding='utf-8',newline='').read(); i=s.rstrip().rfind('}')
s=s[:i]+'''    // MultiPaper start - Fake entity nms
    public boolean isFake() {
        return this.fake;
    }

    public void setFake() {
        // we need to make sure that actual players are not set fake
        if (this instanceof ServerPlayer serverPlayer && serverPlayer.level().getServer().getPlayerList().players.contains(serverPlayer)) {
            throw new IllegalStateException("Online player cannot be set as fake entity");
        }
        this.fake = true;
    }
    // MultiPaper end
'''+s[i:]
open(fp,'w',encoding='utf-8',newline='').write(s)
