package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.Stopwatch;
import net.minecraft.world.Stopwatches;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

/**
 * A stopwatch (/stopwatch) was created, restarted or removed
 */
public class StopwatchPacket extends ExternalServerPacket {
    private static final long REMOVED = -1;
    private static boolean updatingStopwatch = false;

    private final Identifier id;
    private final long elapsed;

    private StopwatchPacket(Identifier id, long elapsed) {
        this.id = id;
        this.elapsed = elapsed;
    }

    public StopwatchPacket(FriendlyByteBuf in) {
        this(in.readIdentifier(), in.readLong());
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeIdentifier(this.id);
        out.writeLong(this.elapsed);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            Stopwatches stopwatches = MinecraftServer.getServer().getStopwatches();
            updatingStopwatch = true;
            try {
                stopwatches.remove(this.id);
                if (this.elapsed != REMOVED) {
                    stopwatches.add(this.id, new Stopwatch(Stopwatches.currentTime(), this.elapsed));
                }
            } finally {
                updatingStopwatch = false;
            }
        });
    }

    public static void onChange(Stopwatches stopwatches, Identifier id) {
        if (!updatingStopwatch) {
            MultiPaper.broadcastPacketToExternalServers(create(stopwatches, id));
        }
    }

    public static StopwatchPacket create(Stopwatches stopwatches, Identifier id) {
        Stopwatch stopwatch = stopwatches.get(id);
        return new StopwatchPacket(id, stopwatch == null ? REMOVED : stopwatch.elapsedMilliseconds(Stopwatches.currentTime()));
    }
}
