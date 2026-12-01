package puregero.multipaper;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import puregero.multipaper.config.MultiPaperConfiguration;

import java.util.Iterator;
import java.util.LinkedList;
import java.util.Queue;

public class MultiPaperInactiveTracker {
    private final ServerLevel level;
    private final Queue<Entity> entitiesToSendChangesThisTick = new LinkedList<>();

    public MultiPaperInactiveTracker(ServerLevel level) {
        this.level = level;
    }

    public void track(Entity entity) {
        if (MultiPaperConfiguration.get().optimizations.ticksPerInactiveEntityTracking > 1 && !entity.sendChangesThisTick && entity.moonrise$getTrackedEntity() != null) {
            entity.sendChangesThisTick = true;
            entitiesToSendChangesThisTick.add(entity);
        }
    }

    public boolean tick() {
        int tickCount = level.getServer().getTickCount();
        if (MultiPaperConfiguration.get().optimizations.ticksPerInactiveEntityTracking > 1 && tickCount % MultiPaperConfiguration.get().optimizations.ticksPerInactiveEntityTracking != 0) {
            {
                Iterator<Entity> iterator = entitiesToSendChangesThisTick.iterator();
                while (iterator.hasNext()) {
                    Entity entity = iterator.next();

                    net.minecraft.server.level.ChunkMap.TrackedEntity tracker = entity.moonrise$getTrackedEntity();
                    ca.spottedleaf.moonrise.patches.chunk_system.level.chunk.ChunkData chunkData = ((ca.spottedleaf.moonrise.patches.chunk_system.entity.ChunkSystemEntity) entity).moonrise$getChunkData();
                    if (tracker == null || chunkData == null) {
                        entity.sendChangesThisTick = false;
                        iterator.remove();
                        continue;
                    }

                    if (tickCount - tracker.serverEntity.lastChangesSent >= tracker.serverEntity.updateInterval) {
                        tracker.serverEntity.lastChangesSent = tickCount;
                        // Moonrise updates the tracked players from the nearby players of the entity's chunk
                        ((ca.spottedleaf.moonrise.patches.entity_tracker.EntityTrackerTrackedEntity) tracker).moonrise$tick(chunkData.nearbyPlayers);
                        tracker.serverEntity.sendChanges();
                        entity.sendChangesThisTick = false;
                        iterator.remove();
                    }
                }
            }
            return true;
        }

        return false;
    }
}
