package puregero.multipaper;

import ca.spottedleaf.moonrise.patches.chunk_system.level.entity.ChunkEntitySlices;
import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.chunk.LevelChunk;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.externalserverprotocol.SendEntitiesPacket;

import java.util.List;

/**
 * Two running servers have lost each other for so long that the updates in between are gone. After they have found each other again,
 * both continue with the chunks and entities of the server that ticks them.
 */
public class MultiPaperResyncHandler {
    private static final Logger LOGGER = LogManager.getLogger(MultiPaperResyncHandler.class.getSimpleName());

    public static void resync(ExternalServer server) {
        String me = MultiPaper.getConnection().getMe().getName();
        int received = 0;
        int sent = 0;

        for (ServerLevel level : MinecraftServer.getServer().getAllLevels()) {
            for (NewChunkHolder holder : level.moonrise$getChunkTaskScheduler().chunkHolderManager.getChunkHolders()) {
                if (!(holder.getCurrentChunk() instanceof LevelChunk chunk)) {
                    continue;
                }

                ExternalServer owner = holder.externalOwner;
                if (owner == server) {
                    removeEntities(holder);
                    MultiPaperGeneratedChunkHandler.copyFrom(holder, server);
                    received++;
                } else if (owner == null && holder.externalSubscribers.contains(server) && me.compareTo(server.getName()) > 0) {
                    MultiPaperGeneratedChunkHandler.copyFrom(holder, server); // Nobody ticks it, both servers have to choose the same one
                    received++;
                }

                if (owner != null && owner.isMe() && holder.externalEntitiesSubscribers.contains(server) && holder.getEntityChunk() != null) {
                    server.getConnection().send(new SendEntitiesPacket(chunk));
                    sent++;
                }
            }
        }

        if (received + sent > 0) {
            LOGGER.info("Synchronizing " + (received + sent) + " chunks with " + server.getName() + " after a long interruption");
        }
    }

    /**
     * The other server sends the entities that still exist
     */
    private static void removeEntities(NewChunkHolder holder) {
        ChunkEntitySlices entities = holder.getEntityChunk();
        if (entities == null) {
            return;
        }

        for (Entity entity : List.copyOf(entities.getAllEntities())) {
            if (MultiPaperEntitiesHandler.shouldSyncEntity(entity) && !MultiPaper.isRealPlayer(MultiPaperEntitiesHandler.getControllingPassenger(entity.getRootVehicle()))) {
                entity.stopRiding();
                entity.ejectPassengers();
                entity.setRemoved(Entity.RemovalReason.UNLOADED_TO_CHUNK);
            }
        }
    }
}
