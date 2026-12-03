package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.game.ClientboundSetBorderCenterPacket;
import net.minecraft.network.protocol.game.ClientboundSetBorderLerpSizePacket;
import net.minecraft.network.protocol.game.ClientboundSetBorderSizePacket;
import net.minecraft.network.protocol.game.ClientboundSetBorderWarningDelayPacket;
import net.minecraft.network.protocol.game.ClientboundSetBorderWarningDistancePacket;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.Stopwatches;
import net.minecraft.world.level.border.WorldBorder;
import net.minecraft.world.level.storage.PrimaryLevelData;
import org.bukkit.craftbukkit.CraftWorld;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.config.MultiPaperConfiguration;

import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

/**
 * Weather, gamerules, difficulty, spawn, border, forced chunks and stopwatches are only broadcast when they change, and a starting server reads them from a level.dat
 * that can be some minutes old. So when two servers connect, the one that has run longer sends what it has to the other one.
 */
public class WorldStatePacket extends ExternalServerPacket {
    private static final long START = System.nanoTime();
    private static final long REQUEST = -1;

    private final long uptime;

    private WorldStatePacket(long uptime) {
        this.uptime = uptime;
    }

    public WorldStatePacket(FriendlyByteBuf in) {
        this(in.readLong());
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeLong(this.uptime);
    }

    /**
     * Only one of the two servers compares, so that they can't come to different results
     */
    public static void onConnect(ExternalServerConnection connection) {
        if (MultiPaperConfiguration.get().masterConnection.myName.compareTo(connection.externalServer.getName()) < 0) {
            runWhenStarted(() -> connection.send(new WorldStatePacket(System.nanoTime() - START)));
        }
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        boolean send = this.uptime == REQUEST || System.nanoTime() - START > this.uptime;
        runWhenStarted(() -> {
            if (send) {
                for (ServerLevel level : MinecraftServer.getServer().getAllLevels()) {
                    sendState(level, connection);
                }
                Stopwatches stopwatches = MinecraftServer.getServer().getStopwatches();
                for (Identifier id : stopwatches.ids()) {
                    connection.send(StopwatchPacket.create(stopwatches, id));
                }
            } else {
                connection.send(new WorldStatePacket(REQUEST));
            }
        });
    }

    /**
     * The servers connect before a starting server has its worlds
     */
    private static void runWhenStarted(Runnable runnable) {
        MultiPaper.runSync(() -> {
            if (MinecraftServer.getServer().getTickCount() > 0) {
                runnable.run();
            } else {
                CompletableFuture.delayedExecutor(50, TimeUnit.MILLISECONDS).execute(() -> runWhenStarted(runnable));
            }
        });
    }

    private static void sendState(ServerLevel level, ExternalServerConnection connection) {
        CraftWorld world = level.getWorld();
        for (String rule : world.getGameRules()) {
            connection.send(new GameRuleUpdatePacket(world, rule, world.getGameRuleValue(rule)));
        }
        connection.send(new DifficultyUpdatePacket(level));
        connection.send(new SpawnUpdatePacket(level));
        if (level.getLevelData() instanceof PrimaryLevelData levelData) {
            connection.send(new WeatherUpdatePacket(world.getName(), levelData));
        }

        WorldBorder border = level.getWorldBorder();
        connection.send(new SendUpdatePacket(level.uuid, new ClientboundSetBorderCenterPacket(border)));
        connection.send(new SendUpdatePacket(level.uuid, border.getLerpTime() > 0 ? new ClientboundSetBorderLerpSizePacket(border) : new ClientboundSetBorderSizePacket(border)));
        connection.send(new SendUpdatePacket(level.uuid, new ClientboundSetBorderWarningDelayPacket(border)));
        connection.send(new SendUpdatePacket(level.uuid, new ClientboundSetBorderWarningDistancePacket(border)));
        connection.send(new WorldBorderDamagePacket(border));
        connection.send(new ForcedChunksPacket(level));
    }
}
