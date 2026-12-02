package puregero.multipaper.externalserverprotocol;

import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.game.ClientboundTeleportEntityPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.CraftWorld;
import org.bukkit.craftbukkit.scheduler.CraftScheduler;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.config.MultiPaperConfiguration;

import java.util.ConcurrentModificationException;
import java.util.concurrent.CompletableFuture;

public class RequestEntitiesPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(RequestEntitiesPacket.class.getSimpleName());

    private final String world;
    private final int cx;
    private final int cz;

    public RequestEntitiesPacket(String world, int cx, int cz) {
        this.world = world;
        this.cx = cx;
        this.cz = cz;
    }

    public RequestEntitiesPacket(FriendlyByteBuf in) {
        world = in.readUtf();
        cx = in.readInt();
        cz = in.readInt();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(world);
        out.writeInt(cx);
        out.writeInt(cz);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        sendChunkLater(connection, world, cx, cz, 0);
    }

    private void sendChunkLater(ExternalServerConnection connection, String world, int cx, int cz, int depth) {
        ServerLevel level = ((CraftWorld) Bukkit.getWorld(world)).getHandle();
        NewChunkHolder chunkHolder = level.moonrise$getChunkTaskScheduler().chunkHolderManager.getChunkHolder(ChunkPos.asLong(cx, cz));
        NewChunkHolder.MultiPaperEntityState state = chunkHolder == null ? null : chunkHolder.multiPaperGetEntityState();
        if (state == null || state.loaded() == null) {
            if (state != null && state.pending() != null) {
                // Read from the master but not added to the world yet, so this is still the latest copy. Adding it needs
                // our main thread, which may be blocked waiting for the requester, so don't wait for that.
                CompoundTag entities = state.pending();
                if (entities.isEmpty()) {
                    entities = new CompoundTag();
                    entities.put("Entities", new ListTag());
                }
                connection.send(new SendEntitiesPacket(world, cx, cz, entities));
                return;
            }

            // If they're loading here we'll have them soon, unless we're waiting on the requester for them. Otherwise
            // we don't have them at all, and the master's copy is the latest one.
            boolean waitForLoad = state != null && state.loading() && !connection.entitiesCallbacks.containsKey(new puregero.multipaper.ChunkKey(world, cx, cz));
            if (!waitForLoad || depth >= 200 || Bukkit.isStopping()) {
                if (waitForLoad) {
                    LOGGER.warn(connection.externalServer.getName() + " is requesting entities " + world + "," + cx + "," + cz + " but we timed out waiting for them to load.");
                }
                connection.send(new SendEntitiesPacket(world, cx, cz, null));
                return;
            }
            // Retry without depending on server ticks: our main thread may itself be blocked on a sync chunk load that
            // is waiting for the requester, so a tick-based retry would deadlock both servers.
            java.util.concurrent.CompletableFuture.delayedExecutor(50, java.util.concurrent.TimeUnit.MILLISECONDS)
                    .execute(() -> sendChunkLater(connection, world, cx, cz, depth + 1));
        } else {
            try {
                connection.send(new SendEntitiesPacket(level.getWorld().getName(), cx, cz, SendEntitiesPacket.getEntities(level, new ChunkPos(cx, cz), player -> {
                    if (MultiPaperConfiguration.get().optimizations.reducePlayerPositionUpdatesInUnloadedChunks) {
                        // This player is now in a loaded chunk, ensure its position is up to date
                        connection.send(new EntityUpdatePacket(player, puregero.multipaper.util.EntityPackets.teleport(player)));
                    }
                })));
            } catch (ConcurrentModificationException e) {
                LOGGER.warn("Got ConcurrentModificationException while sending entities, sending it in main thread instead");
                MultiPaper.runSync(() -> sendChunkLater(connection, world, cx, cz, depth));
            }
        }
    }
}
