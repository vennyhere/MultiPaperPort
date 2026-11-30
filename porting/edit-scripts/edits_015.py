import sys; sys.path.insert(0,'tools'); from sub import *
B='multipaper-server/src/minecraft/java/ca/spottedleaf/moonrise/patches/chunk_system/'
E=B+'level/entity/EntityLookup.java'
R(E,'''    public boolean hasEntity(final UUID uuid) {''','''    // MultiPaper start
    public Entity getEntityIgnoringAccessible(final UUID uuid) {
        return uuid == null ? null : this.entityByUUID.get(uuid);
    }

    public boolean isChunkLoaded(final net.minecraft.world.level.ChunkPos chunkPos) {
        return this.getChunk(chunkPos.x, chunkPos.z) != null;
    }
    // MultiPaper end

    public boolean hasEntity(final UUID uuid) {''')
R(E,'''        final ChunkEntitySlices slices = this.getOrCreateChunk(sectionX, sectionZ);
        if (!slices.addEntity(entity, sectionY)) {''','''        final ChunkEntitySlices slices = entity instanceof puregero.multipaper.ExternalPlayer ? this.getChunk(sectionX, sectionZ) : this.getOrCreateChunk(sectionX, sectionZ); // MultiPaper - don't create the chunk for external players
        if (slices != null && !slices.addEntity(entity, sectionY)) { // MultiPaper - don't create the chunk for external players''')
R(E,'''            LOGGER.warn("Cannot remove entity " + entity + " from null entity slices (" + sectionX + "," + sectionZ + ")");''','''            if (!(entity instanceof puregero.multipaper.ExternalPlayer)) // MultiPaper - external players don't create entity chunks
            LOGGER.warn("Cannot remove entity " + entity + " from null entity slices (" + sectionX + "," + sectionZ + ")");''')
R(E,'''                LOGGER.warn("Failed to remove entity " + entity + " from entity slices (" + sectionX + "," + sectionZ + ")");''','''                if (!(entity instanceof puregero.multipaper.ExternalPlayer)) // MultiPaper - external players don't create entity chunks
                LOGGER.warn("Failed to remove entity " + entity + " from entity slices (" + sectionX + "," + sectionZ + ")");''')
R(E,'''        final ChunkEntitySlices slices = this.getOrCreateChunk(newSectionX, newSectionZ);
''','''        final ChunkEntitySlices slices = entity instanceof puregero.multipaper.ExternalPlayer ? this.getChunk(newSectionX, newSectionZ) : this.getOrCreateChunk(newSectionX, newSectionZ); // MultiPaper - don't create the chunk for external players
''')
R(E,'''        if (!old.removeEntity(entity, sectionY)) {''','''        if (old != null && !old.removeEntity(entity, sectionY) && !(entity instanceof puregero.multipaper.ExternalPlayer)) { // MultiPaper - external players don't create entity chunks''')
R(E,'''        if (!slices.addEntity(entity, newSectionY)) {''','''        if (slices != null && !slices.addEntity(entity, newSectionY)) { // MultiPaper - external players don't create entity chunks''')
P=B+'player/RegionizedPlayerChunkLoader.java'
R(P,'''            if (distance != -1 && (distance < (2 + 1) || distance > (MoonriseConstants.MAX_VIEW_DISTANCE + 1))) {''','''            if (distance != -1 && (distance < (1 + 1) || distance > (MoonriseConstants.MAX_VIEW_DISTANCE + 1))) { // MultiPaper - minimum view distance can actually be 1''')
S=B+'level/entity/ChunkEntitySlices.java'
R(S,'''    private final EntityList entities = new EntityList();''','''    public final EntityList entities = new EntityList(); // MultiPaper - make public''')
R(S,'''                    for (final Entity passenger : entity.getIndirectPassengers()) {
                        PlatformHooks.get().unloadEntity(passenger);
                    }
                }
            }
        }
''','''                    for (final Entity passenger : entity.getIndirectPassengers()) {
                        PlatformHooks.get().unloadEntity(passenger);
                    }
                }
            }
            // MultiPaper start - clear external player vehicles
            if (puregero.multipaper.MultiPaperEntitiesHandler.getControllingPassenger(entity) != null) {
                final java.util.Queue<Entity> toRemove = new java.util.ArrayDeque<>();
                Entity toRemoveEntity = entity.getRootVehicle();
                do {
                    toRemove.addAll(toRemoveEntity.getPassengers());
                    toRemoveEntity.ejectPassengers();
                    if (!(toRemoveEntity instanceof net.minecraft.server.level.ServerPlayer)) {
                        toRemoveEntity.setRemoved(Entity.RemovalReason.UNLOADED_TO_CHUNK);
                    }
                } while ((toRemoveEntity = toRemove.poll()) != null);
            }
            // MultiPaper end
            // MultiPaper start - remove external players anyway so that this chunk can be unloaded
            if (entity instanceof puregero.multipaper.ExternalPlayer) {
                this.removeEntity(entity, ((ChunkSystemEntity) entity).moonrise$getSectionY());
            }
            // MultiPaper end
        }
''')
