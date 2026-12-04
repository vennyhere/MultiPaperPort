package puregero.multipaper.externalserverprotocol;

import ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.world.Container;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.chunk.LevelChunk;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.entity.HumanEntity;
import org.bukkit.event.inventory.InventoryCloseEvent;
import puregero.multipaper.ExternalServer;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.ArrayList;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/**
 * Sent by the previous owner of a chunk after its last changes. The new owner doesn't tick the chunk before that: both servers would
 * change the same container, and the older content that arrives later would duplicate or delete items.
 */
public class ChunkHandoverPacket extends ExternalServerPacket {
    private final String world;
    private final int cx;
    private final int cz;

    private ChunkHandoverPacket(NewChunkHolder holder) {
        this.world = holder.world.getWorld().getName();
        this.cx = holder.chunkX;
        this.cz = holder.chunkZ;
    }

    public ChunkHandoverPacket(FriendlyByteBuf in) {
        this.world = in.readUtf();
        this.cx = in.readInt();
        this.cz = in.readInt();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(this.world);
        out.writeInt(this.cx);
        out.writeInt(this.cz);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> { // After the changes that came before this packet
            NewChunkHolder holder = MultiPaper.getChunkHolder(this.world, this.cx, this.cz);
            if (holder != null && holder.multiPaperHandover != null) {
                holder.multiPaperHandover.complete(null);
            }
        });
    }

    /**
     * Has to be called before the chunk is requested from the master
     */
    public static void expect(NewChunkHolder holder) {
        if (MultiPaper.isChunkExternal(holder) && holder.externalOwner.getConnection() != null && holder.externalOwner.getConnection().isLinkUp()
                && (holder.multiPaperHandover == null || holder.multiPaperHandover.isDone())) {
            // The other server may have crashed, or lost the chunk to a third one in the meantime
            holder.multiPaperHandover = new CompletableFuture<Void>().completeOnTimeout(null, 5, TimeUnit.SECONDS);
        }
    }

    public static void handOver(NewChunkHolder holder, ExternalServer to, int change) {
        boolean stillTheirs = holder.multiPaperOwnerChanges.get() == change; // The owner may have changed again
        if (stillTheirs && MultiPaper.isChunkLocal(holder) && holder.getCurrentChunk() instanceof LevelChunk chunk) {
            for (BlockEntity blockEntity : chunk.getBlockEntities().values()) {
                if (blockEntity instanceof Container container) {
                    for (HumanEntity viewer : new ArrayList<>(container.getViewers())) {
                        if (viewer instanceof CraftPlayer craftPlayer) {
                            craftPlayer.closeInventory(InventoryCloseEvent.Reason.UNLOADED);
                        }
                    }
                }
            }
            holder.vanillaChunkHolder.broadcastChangesToOtherServers(chunk);
            if (to.getConnection() != null) {
                to.getConnection().send(new SendEntitiesPacket(chunk));
                to.getConnection().send(new SendTickListPacket(chunk));
            }
            chunk.blockTicks.removeIf(tick -> true);
            chunk.fluidTicks.removeIf(tick -> true);
        }
        if (stillTheirs) {
            holder.externalOwner = to;
        }
        if (to.getConnection() != null) {
            to.getConnection().send(new ChunkHandoverPacket(holder));
        }
    }
}
