package puregero.multipaper.externalserverprotocol;

import io.netty.channel.ChannelOutboundHandlerAdapter;
import io.netty.handler.codec.compression.Zstd;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientboundSetPlayerTeamPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.ServerScoreboard;
import net.minecraft.world.scores.Objective;
import net.minecraft.world.scores.PlayerTeam;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.World;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.config.MultiPaperConfiguration;
import puregero.multipaper.mastermessagingprotocol.MessageLengthEncoder;

import java.net.InetSocketAddress;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.TimeUnit;

public class HelloPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(HelloPacket.class.getSimpleName());

    private final String bungeecordName;
    private final long nanoTime;
    private final int supportedCompressionFlags;
    private final String sessionId;

    public HelloPacket(String bungeecordName, int supportedCompressionFlags, String sessionId) {
        this(bungeecordName, System.nanoTime(), supportedCompressionFlags, sessionId);
    }

    public HelloPacket(String bungeecordName, long nanoTime, int supportedCompressionFlags, String sessionId) {
        this.bungeecordName = bungeecordName;
        this.nanoTime = nanoTime;
        this.supportedCompressionFlags = supportedCompressionFlags;
        this.sessionId = sessionId;
    }

    public HelloPacket(FriendlyByteBuf in) {
        bungeecordName = in.readUtf();
        nanoTime = in.readLong();
        supportedCompressionFlags = in.readVarInt();
        sessionId = in.readUtf();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUtf(bungeecordName);
        out.writeLong(nanoTime);
        out.writeVarInt(supportedCompressionFlags);
        out.writeUtf(sessionId);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        if (bungeecordName.equals(MultiPaperConfiguration.get().masterConnection.myName)) {
            LOGGER.error("Connected to myself at " + connection.getChannel().remoteAddress() + " instead of another server. Either that server also has the name " + bungeecordName
                    + ", or the address it has given to the Master leads here. Set server-ip in its server.properties, or -Dserver.address, to an address where this server can reach it");
            connection.terminate();
            return;
        }

        connection.externalServer = MultiPaper.getConnection().getOrCreateServer(bungeecordName);
        connection.setSession(sessionId, supportedCompressionFlags);

        ExternalServerConnection previousConnection = connection.externalServer.getConnection();
        if (previousConnection == null || previousConnection.nanoTime < nanoTime) {
            LOGGER.info("Connected to external server " + bungeecordName);
            if (previousConnection != null && previousConnection != connection) {
                previousConnection.terminate(); // The other server has restarted
            }
            initCompression(connection, supportedCompressionFlags, () -> connection.onConnect.complete(null));
            connection.externalServer.setConnection(connection);
            onConnect(connection, previousConnection != null);
        } else if (previousConnection.nanoTime == nanoTime) {
            // How lucky do you have to be for nano time to be the same?
            LOGGER.info("A new connection to external server " + bungeecordName + " had the same nano time as a previous connection, resending with a new nano time...");
            HelloPacket helloPacket = new HelloPacket(MultiPaperConfiguration.get().masterConnection.myName, connection.getSupportedCompressionFlags(), sessionId);
            if (helloPacket.nanoTime == nanoTime) {
                // Oh, nano time is broken, that's why
                throw new RuntimeException("System.nanoTime() does not work. (Returned " + helloPacket.nanoTime + ")");
            }
            connection.getChannel().writeAndFlush(helloPacket);
        } else {
            LOGGER.info("A new connection to external server " + bungeecordName + " failed as a previous connection had a newer nano time.");
        }
    }

    public static void initCompression(ExternalServerConnection connection, int supportedCompressionFlags, Runnable onReady) {
        int compressionType = 0;
        ChannelOutboundHandlerAdapter compressionHandler = null;

        if (MultiPaperConfiguration.get().peerConnection.compressionThreshold > 0 && (Boolean.getBoolean("compressLoopbackConnections") || !(connection.getChannel().remoteAddress() instanceof InetSocketAddress address && address.getAddress().isLoopbackAddress()))) {
            if ((supportedCompressionFlags & SetCompressionPacket.ZSTD_COMPRESSION) == SetCompressionPacket.ZSTD_COMPRESSION && Zstd.isAvailable()) {
                compressionType = SetCompressionPacket.ZSTD_COMPRESSION;
                compressionHandler = SetCompressionPacket.createZstdCompressionEncoder();
            } else if ((supportedCompressionFlags & SetCompressionPacket.ZLIB_COMPRESSION) == SetCompressionPacket.ZLIB_COMPRESSION) {
                compressionType = SetCompressionPacket.ZLIB_COMPRESSION;
                compressionHandler = SetCompressionPacket.createZlibCompressionEncoder();
            }
        }

        if (compressionHandler != null) {
            LOGGER.info("Using compression " + compressionHandler.getClass().getSimpleName() + " with " + connection.externalServer.getName());
            ChannelOutboundHandlerAdapter finalCompressionHandler = compressionHandler;
            connection.getChannel().writeAndFlush(new SetCompressionPacket(compressionType)).addListener(future -> {
                if (MultiPaperConfiguration.get().peerConnection.consolidationDelay > 0) {
                    connection.getChannel().pipeline().addFirst("consolidator", new PacketConsolidationHandler());
                }

                connection.getChannel().pipeline()
                        .addFirst("compresser", finalCompressionHandler)
                        .addFirst("prepender", new MessageLengthEncoder());

                // Wait for the other side to initiate the compression
                CompletableFuture.delayedExecutor(100, TimeUnit.MILLISECONDS).execute(onReady);
            });
        } else {
            onReady.run();
        }
    }

    private void onConnect(ExternalServerConnection connection, boolean reconnected) {
        if (connection.nanoTime != nanoTime) {
            connection.nanoTime = nanoTime;
            connection.sendControl(new HelloPacket(MultiPaperConfiguration.get().masterConnection.myName, nanoTime, connection.getSupportedCompressionFlags(), sessionId));
        }

        MultiPaper.runSync(() -> {
            for (World world : Bukkit.getWorlds()) {
                connection.send(new SubscribeToWorldPacket(world.getName()));
            }
            TickStatePacket.onConnect(connection);
            WorldStatePacket.onConnect(connection);
            if (reconnected) {
                puregero.multipaper.MultiPaperResyncHandler.resync(connection.externalServer);
            }
        });

        if (MultiPaperConfiguration.get().syncSettings.syncScoreboards) {
            MultiPaper.runSync(() -> {
                // Only send scoreboards if we haven't just loaded
                if (MinecraftServer.getServer().getTickCount() > 5) {
                    sendScoreboard(MinecraftServer.getServer().getScoreboard(), connection);
                }
            });
        }
    }

    private void sendScoreboard(ServerScoreboard scoreboard, ExternalServerConnection connection) {
        String scoreboardId = null;

        Set<Objective> set = new HashSet<>();

        for (PlayerTeam scoreboardteam : scoreboard.getPlayerTeams()) {
            connection.send(new ScoreboardUpdatePacket(scoreboardId, ClientboundSetPlayerTeamPacket.createAddOrModifyPacket(scoreboardteam, true)));
        }

        for (net.minecraft.world.scores.DisplaySlot displaySlot : net.minecraft.world.scores.DisplaySlot.values()) {
            Objective scoreboardobjective = scoreboard.getDisplayObjective(displaySlot);

            if (scoreboardobjective != null && !set.contains(scoreboardobjective)) {
                List<Packet<?>> list = scoreboard.getStartTrackingPackets(scoreboardobjective);

                for (Packet<?> value : list) {
                    connection.send(new ScoreboardUpdatePacket(scoreboardId, scoreboardobjective.getCriteria(), value));
                }

                set.add(scoreboardobjective);
            }
        }
    }
}
