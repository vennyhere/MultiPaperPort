package puregero.multipaper.externalserverprotocol;

import it.unimi.dsi.fastutil.longs.LongOpenHashSet;
import it.unimi.dsi.fastutil.longs.LongSet;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import org.bukkit.Bukkit;
import org.bukkit.World;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

/**
 * The chunks that are always loaded (/forceload) are the same on all servers. Every server saves the whole list, so otherwise the last
 * one that saves would remove the chunks of the others.
 */
public class ForcedChunksPacket extends ExternalServerPacket {
    private enum Type {
        ADD, REMOVE, ALL
    }

    private final String world;
    private final Type type;
    private final long[] chunks;

    private ForcedChunksPacket(ServerLevel level, Type type, long... chunks) {
        this.world = level.getWorld().getName();
        this.type = type;
        this.chunks = chunks;
    }

    public ForcedChunksPacket(ServerLevel level) {
        this(level, Type.ALL, level.getForceLoadedChunks().toLongArray());
    }

    public ForcedChunksPacket(FriendlyByteBuf in) {
        this.world = in.readUtf();
        this.type = in.readEnum(Type.class);
        this.chunks = in.readLongArray();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(this.world);
        out.writeEnum(this.type);
        out.writeLongArray(this.chunks);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            World bukkitWorld = Bukkit.getWorld(this.world);
            if (bukkitWorld == null) {
                return;
            }

            // Only the ticket: it loads the chunk in the background. Waiting for it here could block both servers
            ServerLevel level = ((CraftWorld) bukkitWorld).getHandle();
            if (this.type == Type.ALL) {
                LongSet chunks = new LongOpenHashSet(this.chunks);
                for (long chunk : level.getForceLoadedChunks().toLongArray()) {
                    if (!chunks.contains(chunk)) {
                        level.getChunkSource().updateChunkForced(new ChunkPos(chunk), false);
                    }
                }
            }
            for (long chunk : this.chunks) {
                level.getChunkSource().updateChunkForced(new ChunkPos(chunk), this.type != Type.REMOVE);
            }
        });
    }

    public static void onChange(ServerLevel level, int chunkX, int chunkZ, boolean add) {
        MultiPaper.broadcastPacketToExternalServers(new ForcedChunksPacket(level, add ? Type.ADD : Type.REMOVE, ChunkPos.asLong(chunkX, chunkZ)));
    }
}
