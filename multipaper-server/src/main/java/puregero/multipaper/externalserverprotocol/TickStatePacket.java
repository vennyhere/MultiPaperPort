package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.ServerTickRateManager;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

/**
 * /tick and the tick manager of the API: all servers tick the same world, so they have to do this together
 */
public class TickStatePacket extends ExternalServerPacket {
    public enum Type { STATE, STEP, SPRINT }

    private static int applying = 0; // Only used on the main thread

    private final Type type;
    private final float tickRate;
    private final boolean frozen;
    private final int ticks;

    private TickStatePacket(Type type, float tickRate, boolean frozen, int ticks) {
        this.type = type;
        this.tickRate = tickRate;
        this.frozen = frozen;
        this.ticks = ticks;
    }

    public TickStatePacket(FriendlyByteBuf in) {
        this.type = in.readEnum(Type.class);
        this.tickRate = in.readFloat();
        this.frozen = in.readBoolean();
        this.ticks = in.readVarInt();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeEnum(this.type);
        out.writeFloat(this.tickRate);
        out.writeBoolean(this.frozen);
        out.writeVarInt(this.ticks);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> runLocally(() -> {
            ServerTickRateManager manager = MinecraftServer.getServer().tickRateManager();
            switch (this.type) {
                case STATE -> {
                    if (this.frozen && manager.isSprinting()) manager.stopSprinting();
                    if (this.frozen && manager.isSteppingForward()) manager.stopStepping();
                    if (manager.tickrate() != this.tickRate) manager.setTickRate(this.tickRate);
                    if (manager.isFrozen() != this.frozen && !manager.isSprinting()) manager.setFrozen(this.frozen);
                }
                case STEP -> {
                    if (this.ticks > 0) {
                        manager.stepGameIfPaused(this.ticks);
                    } else {
                        manager.stopStepping();
                    }
                }
                case SPRINT -> {
                    if (this.ticks > 0) {
                        manager.requestGameToSprint(this.ticks, true);
                    } else {
                        manager.stopSprinting();
                    }
                }
            }
        }));
    }

    /**
     * Changes the tick manager without telling the other servers
     */
    public static void runLocally(Runnable runnable) {
        applying++;
        try {
            runnable.run();
        } finally {
            applying--;
        }
    }

    public static void onStateChange(ServerTickRateManager manager) {
        if (applying == 0 && MultiPaper.minecraftServer != null) {
            MultiPaper.broadcastPacketToExternalServers(new TickStatePacket(Type.STATE, manager.tickrate(), manager.isFrozen(), 0));
        }
    }

    public static void onStep(int ticks) {
        if (applying == 0) {
            MultiPaper.broadcastPacketToExternalServers(new TickStatePacket(Type.STEP, 0, false, ticks));
        }
    }

    public static void onSprint(int ticks) {
        if (applying == 0) {
            MultiPaper.broadcastPacketToExternalServers(new TickStatePacket(Type.SPRINT, 0, false, ticks));
        }
    }

    /**
     * A server that has just started has to join in
     */
    public static void onConnect(ExternalServerConnection connection) {
        ServerTickRateManager manager = MinecraftServer.getServer().tickRateManager();
        if (!manager.isSprinting() && (manager.isFrozen() || manager.tickrate() != 20.0F)) {
            connection.send(new TickStatePacket(Type.STATE, manager.tickrate(), manager.isFrozen(), 0));
        }
    }
}
