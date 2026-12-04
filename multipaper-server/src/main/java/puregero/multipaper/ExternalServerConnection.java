package puregero.multipaper;

import io.netty.channel.Channel;
import io.netty.channel.ChannelFuture;
import io.netty.channel.ChannelFutureListener;
import io.netty.channel.ChannelInitializer;
import io.netty.channel.socket.SocketChannel;
import io.netty.handler.codec.compression.Zstd;
import io.netty.handler.codec.haproxy.*;
import io.netty.util.internal.SystemPropertyUtil;
import net.minecraft.network.*;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.handshake.ClientIntentionPacket;
import net.minecraft.server.dedicated.DedicatedServer;
import net.minecraft.server.level.ServerPlayer;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.config.MultiPaperConfiguration;
import puregero.multipaper.externalserverprotocol.*;
import puregero.multipaper.mastermessagingprotocol.MessageBootstrap;
import puregero.multipaper.mastermessagingprotocol.MessageLengthDecoder;
import puregero.multipaper.mastermessagingprotocol.MessageLengthEncoder;

import java.io.Closeable;
import java.io.DataInputStream;
import java.io.IOException;
import java.util.*;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.function.Consumer;

public class ExternalServerConnection extends ChannelInitializer<SocketChannel> implements Closeable {

    public double voiceDelay = Double.POSITIVE_INFINITY; // Only for VoiceChatAudioPacket, on the network thread
    private static final Logger LOGGER = LogManager.getLogger(ExternalServerConnection.class.getSimpleName());

    private static final long LINK_TIMEOUT_MS = 20_000;
    // If the master says that the other server is running, we keep waiting for it until there are too many packets
    private static final long RESUME_TIMEOUT_MS = Long.getLong("multipaper.peer.resumetimeout", 60_000);
    private static final int MAX_UNCONFIRMED_PACKETS = Integer.getInteger("multipaper.peer.maxunconfirmedpackets", 1_000_000);
    private static final String RESUME_PREFIX = "resume=";
    private static final Map<String, ExternalServerConnection> SESSIONS = new ConcurrentHashMap<>();

    private volatile Channel channel;

    // The connection outlives its channel: if the link between the servers is interrupted, packets are kept until a new
    // channel has been opened, and the packets that got lost are sent again. To the rest of the server it's just lag.
    private String sessionId;
    private int peerCompressionFlags;
    private @org.jspecify.annotations.Nullable String host; // Only known to the server that opened the connection, it's the one that reopens it
    private int port;
    private final Object sendLock = new Object();
    private final ArrayDeque<SequencedPacket> unconfirmed = new ArrayDeque<>(); // Written to the channel, but not yet confirmed by the other server
    private final ArrayDeque<SequencedPacket> waiting = new ArrayDeque<>(); // Waiting for the channel to become available
    private long confirmedPackets = 0; // Number of packets removed from unconfirmed
    private volatile boolean linkUp = false;
    private final Object receiveLock = new Object();
    private long receivedPackets = 0;
    private long lastAck = 0;
    private volatile boolean terminated = false;
    private volatile long linkLostAt = 0;
    private java.util.concurrent.ScheduledFuture<?> keepAliveTask;
    private final java.util.concurrent.atomic.AtomicBoolean resumeScheduled = new java.util.concurrent.atomic.AtomicBoolean();
    public long nanoTime = 0;
    public ExternalServer externalServer = null;
    public final CompletableFuture<Void> onConnect = new CompletableFuture<>();
    public HashSet<String> subscribedWorlds = new HashSet<>();
    private static final Queue<List<ExternalPlayer>> externalPlayerListPool = new LinkedList<>();
    private final HashMap<Packet<?>, List<ExternalPlayer>> packetsToSend = new LinkedHashMap<>();
    public final ConcurrentHashMap<ChunkKey, Consumer<DataInputStream>> chunkCallbacks = new ConcurrentHashMap<>();
    private final Set<CompletableFuture<DataInputStream>> pendingReads = ConcurrentHashMap.newKeySet();
    public long lastPacketSent = 0;
    public long lastPacketReceived = 0;
    public final ConcurrentHashMap<ChunkKey, Consumer<DataInputStream>> entitiesCallbacks = new ConcurrentHashMap<>();

    public ExternalServerConnection(String host, int port) {
        this();
        this.host = host;
        this.port = port;
    }

    private ExternalServerConnection() {
        onConnect.thenRun(() -> {
            linkUp();
            keepAliveTask = MessageBootstrap.getEventLoopGroup().scheduleAtFixedRate(this::keepAlive, 1, 1, TimeUnit.SECONDS);
        });
    }

    /**
     * Another server has connected to us
     */
    public static void accept(Channel channel, String hostName) {
        for (String part : hostName.split("\00")) {
            if (part.startsWith(RESUME_PREFIX)) {
                ExternalServerConnection connection = SESSIONS.get(part.substring(RESUME_PREFIX.length()));
                if (connection != null && !connection.terminated) {
                    connection.resumeOn(channel);
                } else {
                    ExternalServerConnection unknown = new ExternalServerConnection();
                    unknown.terminated = true;
                    unknown.channel = channel;
                    unknown.setupPipeline().thenRun(() -> channel.writeAndFlush(new LinkResumePacket(-1)).addListener(ChannelFutureListener.CLOSE));
                }
                return;
            }
        }

        ExternalServerConnection connection = new ExternalServerConnection();
        connection.channel = channel;
        connection.nanoTime = System.nanoTime();
        String sessionId = UUID.randomUUID().toString();
        connection.setupPipeline().thenRun(() -> connection.sendControl(new HelloPacket(MultiPaperConfiguration.get().masterConnection.myName, connection.nanoTime, connection.getSupportedCompressionFlags(), sessionId)));
    }

    public void setSession(String sessionId, int peerCompressionFlags) {
        this.sessionId = sessionId;
        this.peerCompressionFlags = peerCompressionFlags;
        SESSIONS.put(sessionId, this);
    }

    public int getSupportedCompressionFlags() {
        int supportedCompressionFlags = SetCompressionPacket.ZLIB_COMPRESSION;
        if (Zstd.isAvailable()) {
            supportedCompressionFlags |= SetCompressionPacket.ZSTD_COMPRESSION;
        }
        return supportedCompressionFlags;
    }

    @Override
    public void initChannel(SocketChannel channel) {
        this.channel = channel;
    }

    public void sendMinecraftHandshake(String address, String secret, int port) {
        sendMinecraftHandshake(channel, address, secret, port, this::setupPipeline);
    }

    private static void sendMinecraftHandshake(Channel channel, String address, String secret, int port, Runnable onSent) {
        // MultiPaper start - Add support for Proxy Protocol
        if (io.papermc.paper.configuration.GlobalConfiguration.get() == null) {
            // Paper config hasn't been loaded yet, try again 100ms later
            CompletableFuture.delayedExecutor(100, TimeUnit.MILLISECONDS).execute(() -> sendMinecraftHandshake(channel, address, secret, port, onSent));
            return;
        }

        ChannelFuture future2 = channel.newSucceededFuture();

        if (io.papermc.paper.configuration.GlobalConfiguration.get().proxies.proxyProtocol) {
            channel.pipeline().addLast("haproxy-encoder", HAProxyMessageEncoder.INSTANCE);
            future2 = channel.writeAndFlush(new HAProxyMessage(HAProxyProtocolVersion.V2, HAProxyCommand.LOCAL, HAProxyProxiedProtocol.UNKNOWN, null, null, 0, 0));
        }

        future2.addListener(future1 -> {
        // MultiPaper end

        // Since 1.20.5 packets are encoded by protocol-bound codecs, encode the handshake ourselves and send it length prefixed
        channel.pipeline().addLast("prepender", new MessageLengthEncoder());
        io.netty.buffer.ByteBuf handshake = io.netty.buffer.Unpooled.buffer();
        net.minecraft.network.protocol.handshake.HandshakeProtocols.SERVERBOUND.codec().encode(handshake,
                new ClientIntentionPacket(net.minecraft.SharedConstants.getCurrentVersion().protocolVersion(), address + "\00" + secret, port, net.minecraft.network.protocol.handshake.ClientIntent.STATUS));
        channel.writeAndFlush(handshake)
                .addListener(future -> {
                    if (future.isSuccess()) {
                        onSent.run();
                    } else if (future.cause() instanceof java.nio.channels.ClosedChannelException) {
                        LOGGER.debug("The connection to an external server was closed during the handshake");
                    } else if (future.cause() != null) {
                        future.cause().printStackTrace();
                    }
                });

        }); // MultiPaper - Add support for Proxy Protocol
    }

    private CompletableFuture<Void> setupPipeline() {
        final Channel channel = this.channel;
        final CompletableFuture<Void> ready = new CompletableFuture<>();

        // Let's yeet minecraft's networking out of here
        while (channel.pipeline().last() != null) {
            channel.pipeline().removeLast();
        }

        // And add our own
        if (!Boolean.getBoolean("Paper.disableFlushConsolidate")) channel.pipeline().addFirst(new io.netty.handler.flush.FlushConsolidationHandler());

        com.velocitypowered.natives.compression.VelocityCompressor compressor = com.velocitypowered.natives.util.Natives.compress.get().create(-1);
        channel.pipeline()
                .addLast("packetsplitter", new PeerLengthDecoder())
                .addLast("decoder", new ExternalServerPacketDecoder())
                .addLast("packetprepender", new MessageLengthEncoder())
                .addLast("encoder", new ExternalServerPacketEncoder())
                .addLast("packet_handler", new ExternalServerPacketHandler(this));

        // Minecraft stops reading after the terminal handshake packet until the next protocol is configured
        // (ProtocolSwapHandler, since 1.20.5), resume reading for our own protocol
        channel.config().setAutoRead(true);

        // And put it onto our own event loop
        if (MessageBootstrap.getEventLoopGroup() != channel.eventLoop().parent()) {
            if (SystemPropertyUtil.getBoolean("multipaper.netty.useOwnEventLoop", true)) {
                final io.netty.channel.EventLoop originalEventLoop = channel.eventLoop();
                channel.deregister().addListener((ChannelFutureListener) future -> {
                    MessageBootstrap.getEventLoopGroup().register(future.channel()).addListener((ChannelFutureListener) registered -> {
                        if (registered.isSuccess()) {
                            ready.complete(null);
                        } else {
                            // Netty 4.2 refuses to move a channel between incompatible IO handlers; stay on Minecraft's event loop
                            LOGGER.warn("Could not move the connection with {} to MultiPaper's event loop, staying on Minecraft's: {}", registered.channel().remoteAddress(), String.valueOf(registered.cause()));
                            originalEventLoop.register(registered.channel()).addListener((ChannelFutureListener) reRegistered -> {
                                if (reRegistered.isSuccess()) {
                                    ready.complete(null);
                                } else {
                                    LOGGER.error("Could not re-register the connection with " + reRegistered.channel().remoteAddress(), reRegistered.cause());
                                    reRegistered.channel().close();
                                }
                            });
                        }
                    });
                });
            } else {
                LOGGER.info("Using Minecraft's event loop");
                ready.complete(null);
            }
        } else {
            ready.complete(null);
        }

        return ready;
    }

    public Channel getChannel() {
        return channel;
    }

    @Override
    public void close() {
        terminate();
    }

    /**
     * Whether packets sent to this connection will arrive. This stays true during a short network interruption.
     */
    public boolean isOpen() {
        return !terminated && channel != null && (channel.isOpen() || linkLostAt != 0);
    }

    public boolean isLinkUp() {
        return linkUp;
    }

    /**
     * A chunk or its entities have been requested from the other server. If it's gone it never answers, the read has to
     * be tried again then: the master knows who has the chunk now
     */
    public void addPendingRead(CompletableFuture<DataInputStream> read) {
        pendingReads.add(read);
        read.whenComplete((in, throwable) -> pendingReads.remove(read));
        if (terminated) {
            read.completeExceptionally(new ServerGoneException());
        }
    }

    public static class ServerGoneException extends RuntimeException {
        public ServerGoneException() {
            super("The server that had the chunk is gone");
        }
    }

    public void send(ExternalServerPacket packet) {
        synchronized (sendLock) {
            if (terminated) {
                return; // The players and chunks of the other server are being cleaned up
            }

            SequencedPacket sequencedPacket = new SequencedPacket(packet);
            if (linkUp) {
                unconfirmed.add(sequencedPacket);
                write(sequencedPacket, true);
            } else {
                waiting.add(sequencedPacket);
            }

            if (unconfirmed.size() + waiting.size() > MAX_UNCONFIRMED_PACKETS) {
                LOGGER.error("Too many packets are waiting to be sent to " + externalServer.getName() + ", closing the connection");
                CompletableFuture.runAsync(this::terminate);
            }
        }
    }

    public void sendControl(ExternalServerPacket packet) {
        synchronized (sendLock) {
            write(packet, true);
        }
    }

    /**
     * For packets that are useless when they're late: dropped if the other server can't be reached right now
     */
    public boolean sendUnreliable(ExternalServerPacket packet) {
        synchronized (sendLock) {
            if (!linkUp) return false;
            write(packet, true);
            return true;
        }
    }

    // Always go through the event loop's queue, so that packets are written in the order they were added to unconfirmed
    private void write(Object packet, boolean flush) {
        final Channel channel = this.channel;
        lastPacketSent = System.currentTimeMillis();
        channel.eventLoop().execute(() -> {
            if (flush) {
                channel.writeAndFlush(packet);
            } else {
                channel.write(packet);
            }
        });
    }

    private void linkUp() {
        synchronized (sendLock) {
            if (terminated) return;
            linkUp = true;
            linkLostAt = 0;
            for (SequencedPacket packet : waiting) {
                unconfirmed.add(packet);
                write(packet, false);
            }
            waiting.clear();
            channel.eventLoop().execute(channel::flush);
        }
    }

    public void receive(Channel from, ExternalServerPacket packet) {
        synchronized (receiveLock) {
            if (from != channel) return; // Arrived on a channel that has been replaced, it will be sent again

            lastPacketReceived = System.currentTimeMillis();
            boolean control = ExternalServerPacketEncoder.isControl(packet);
            if (!control) {
                receivedPackets++;
                if (receivedPackets - lastAck >= 256) {
                    lastAck = receivedPackets;
                    sendControl(new LinkAckPacket(receivedPackets));
                }
            }

            try {
                packet.handle(this);
            } catch (Throwable throwable) {
                LOGGER.error("Error handling " + packet.getClass().getSimpleName() + " from " + (externalServer == null ? "an external server" : externalServer.getName()), throwable);
            }
        }
    }

    public void onAck(long received) {
        synchronized (sendLock) {
            while (confirmedPackets < received && unconfirmed.poll() != null) {
                confirmedPackets++;
            }
        }
    }

    private void keepAlive() {
        if (terminated || !linkUp) return;

        // Servers pause while the master is down, and won't reply to us in the meantime
        if (System.currentTimeMillis() - lastPacketReceived > LINK_TIMEOUT_MS && MultiPaper.getConnection().isActiveFor(LINK_TIMEOUT_MS)) {
            LOGGER.warn("Haven't received anything from " + externalServer.getName() + " for " + LINK_TIMEOUT_MS / 1000 + " seconds, reconnecting...");
            channel.close();
            return;
        }

        synchronized (receiveLock) {
            lastAck = receivedPackets;
            sendControl(new LinkAckPacket(receivedPackets));
        }
    }

    public void onChannelClosed(Channel closedChannel) {
        synchronized (sendLock) {
            if (terminated || closedChannel != channel) return;
            linkUp = false;

            if (!onConnect.isDone() || externalServer.getConnection() != this || isStopping()) {
                terminate();
                return;
            }

            if (linkLostAt == 0) {
                LOGGER.warn("Lost the connection to external server " + externalServer.getName() + ", trying to resume it...");
                linkLostAt = System.currentTimeMillis();
            }
        }

        scheduleResume();
    }

    private static boolean isStopping() {
        return MultiPaper.minecraftServer == null || MultiPaper.minecraftServer.hasStopped() || !MultiPaper.minecraftServer.isRunning();
    }

    private void scheduleResume() {
        if (!resumeScheduled.compareAndSet(false, true)) return;

        CompletableFuture.delayedExecutor(500, TimeUnit.MILLISECONDS).execute(() -> {
            resumeScheduled.set(false);
            final long lostAt = linkLostAt;
            if (terminated || linkUp || lostAt == 0) return;

            long lostFor = System.currentTimeMillis() - lostAt;
            // The master tells us every second which servers are alive, unless we've lost the master as well
            boolean peerIsDead = lostFor > 6000 && !externalServer.isAlive() && MultiPaper.getConnection().isActiveFor(10_000);
            if ((lostFor > RESUME_TIMEOUT_MS && !(externalServer.isAlive() && MultiPaper.getConnection().isActiveFor(10_000))) || peerIsDead || isStopping()) {
                terminate();
            } else if (host != null && !channel.isOpen()) {
                tryToResume();
            } else {
                if (channel.isOpen() && System.currentTimeMillis() - lastPacketReceived > LINK_TIMEOUT_MS) {
                    channel.close(); // It never replied, try again
                }
                scheduleResume(); // The other server will reconnect to us, or we're waiting for its reply
            }
        });
    }

    private void tryToResume() {
        io.netty.bootstrap.Bootstrap bootstrap = new io.netty.bootstrap.Bootstrap();
        bootstrap.option(io.netty.channel.ChannelOption.SO_KEEPALIVE, true);
        bootstrap.option(io.netty.channel.ChannelOption.CONNECT_TIMEOUT_MILLIS, 5000);
        bootstrap.group(MessageBootstrap.getEventLoopGroup());
        bootstrap.channel(channel.getClass().asSubclass(Channel.class));
        bootstrap.handler(new ChannelInitializer<SocketChannel>() {
            @Override
            protected void initChannel(SocketChannel channel) {
            }
        });
        bootstrap.connect(host, port).addListener((ChannelFutureListener) future -> {
            if (future.isSuccess()) {
                sendMinecraftHandshake(future.channel(), host + "\00" + RESUME_PREFIX + sessionId, MultiPaper.getConnection().secret, port, () -> resumeOn(future.channel()));
                scheduleResume();
            } else if (future.cause() instanceof java.net.ConnectException && !(future.cause() instanceof io.netty.channel.ConnectTimeoutException) && !externalServer.isAlive()) {
                terminate(); // Nothing is listening on its port, the other server isn't running any more
            } else {
                scheduleResume();
            }
        });
    }

    private void resumeOn(Channel newChannel) {
        final Channel oldChannel;
        synchronized (receiveLock) {
            synchronized (sendLock) {
                if (terminated) {
                    newChannel.close();
                    return;
                }
                oldChannel = channel;
                linkUp = false;
                if (linkLostAt == 0) linkLostAt = System.currentTimeMillis(); // The other server noticed it before we did
                channel = newChannel;
                lastPacketReceived = System.currentTimeMillis();
            }
        }
        oldChannel.close();
        setupPipeline().thenRun(() -> {
            if (host == null) { // Like with the HelloPacket, the server that accepted the connection goes first, as it has to replace Minecraft's networking before it can receive anything
                sendResume();
            }
        });
    }

    private void sendResume() {
        synchronized (receiveLock) {
            lastAck = receivedPackets;
            sendControl(new LinkResumePacket(receivedPackets));
        }
    }

    public void onResume(long receivedByPeer) {
        if (receivedByPeer < 0) {
            terminate(); // The other server has given up on this connection
            return;
        }

        if (host != null) {
            sendResume();
        }

        HelloPacket.initCompression(this, peerCompressionFlags, () -> {
            synchronized (sendLock) {
                onAck(receivedByPeer);
                LOGGER.info("Resumed the connection to external server " + externalServer.getName() + " after " + (System.currentTimeMillis() - linkLostAt) + "ms, sending " + (unconfirmed.size() + waiting.size()) + " missed packets");
                for (SequencedPacket packet : unconfirmed) {
                    write(packet, false);
                }
                linkUp();
            }
        });
    }

    /**
     * This server is stopping, tell the other servers that they don't have to wait for us to come back
     */
    public static void closeAll() {
        List<CompletableFuture<Void>> futures = new ArrayList<>();
        for (ExternalServerConnection connection : List.copyOf(SESSIONS.values())) {
            synchronized (connection.sendLock) {
                if (!connection.linkUp) continue;
                CompletableFuture<Void> future = new CompletableFuture<>();
                futures.add(future);
                final Channel channel = connection.channel;
                channel.eventLoop().execute(() -> channel.writeAndFlush(new LinkResumePacket(-1)).addListener(written -> future.complete(null)));
            }
        }
        CompletableFuture.allOf(futures.toArray(CompletableFuture[]::new)).completeOnTimeout(null, 2, TimeUnit.SECONDS).join();
    }

    /**
     * Give up on this connection and remove the other server's players
     */
    public void terminate() {
        synchronized (sendLock) {
            if (terminated) return;
            terminated = true;
            linkUp = false;
            unconfirmed.clear();
            waiting.clear();
        }

        nanoTime = 0;
        if (sessionId != null) SESSIONS.remove(sessionId, this);
        if (keepAliveTask != null) keepAliveTask.cancel(false);
        pendingReads.forEach(read -> read.completeExceptionally(new ServerGoneException()));
        if (channel != null) channel.close();
        if (externalServer != null) {
            LOGGER.info("External server " + externalServer.getName() + " has disconnected");
            scheduleNewConnection();
        }

        MultiPaper.runSync(() -> {
            for (ServerPlayer player : List.copyOf(DedicatedServer.getServer().getPlayerList().players)) {
                if (player instanceof ExternalPlayer externalPlayer && externalPlayer.externalServerConnection == this) {
                    player.connection.disconnect(net.minecraft.network.chat.Component.literal("External server disconnected"), io.papermc.paper.connection.DisconnectionReason.UNKNOWN);
                }
            }
        });
    }

    /**
     * If the other server is still running, we've only lost sight of each other: start again with a new connection
     */
    private void scheduleNewConnection() {
        if (host == null) return; // The server that has opened the connection does this

        CompletableFuture.delayedExecutor(5, TimeUnit.SECONDS).execute(() -> {
            if (isStopping() || externalServer.getConnection() != this) return; // There's a new connection
            if (externalServer.getLastAlive() < System.currentTimeMillis() - 8000 && MultiPaper.getConnection().isActiveFor(10_000)) {
                return; // It has stopped. If it starts again, it'll connect to us
            }

            if (externalServer.isAlive() && MultiPaper.getConnection().isActiveFor(5000)) {
                LOGGER.info("External server " + externalServer.getName() + " is still running, connecting again...");
                MultiPaper.getConnection().connectToExternalServer(host, port);
            }
            scheduleNewConnection();
        });
    }

    public void tick() {
        // Send the packets after each vanilla tick
        synchronized (packetsToSend) {
            packetsToSend.forEach((packet, players) -> {
                send(new SendPacketPacket(players, packet));
                players.clear();
                externalPlayerListPool.add(players);
            });
            packetsToSend.clear();
        }
    }

    public void sendPacket(ExternalPlayer player, Packet<?> packet) {
        // Combine all the players that the packet's being sent to together
        // so that the packet only needs to be sent to the external server
        // just once, not duplicated for each player
        synchronized (packetsToSend) {
            List<ExternalPlayer> players = packetsToSend.computeIfAbsent(packet, key -> {
                List<ExternalPlayer> list = externalPlayerListPool.poll();
                if (list == null) {
                    list = new ArrayList<>();
                }
                return list;
            });
            if (players.contains(player)) {
                // Duplicate packet with the same message, flush the old one to maintain sending order
                tick();
                sendPacket(player, packet);
                return;
            }
            players.add(player);
        }
    }

    public void requestChunk(String world, int cx, int cz, Consumer<DataInputStream> callback) {
        if (callback != null) {
            if (chunkCallbacks.put(new ChunkKey(world, cx, cz), callback) != null) {
                LOGGER.warn("A chunk callback already existed for " + world + ", " + cx + ", " + cz + " (new request is to " + externalServer.getName() + ")");
                LOGGER.warn("Stats for " + externalServer.getName() + ": last packet sent=" + (System.currentTimeMillis() - lastPacketSent) + "ms ago; last packet received=" + (System.currentTimeMillis() - lastPacketReceived) + "ms ago");
            }
        }

        RequestChunkPacket.blocker = externalServer;
        send(new RequestChunkPacket(world, cx, cz));
    }

    public void requestEntities(String world, int cx, int cz, Consumer<DataInputStream> callback) {
        if (callback != null) {
            if (entitiesCallbacks.put(new ChunkKey(world, cx, cz), callback) != null) {
                LOGGER.warn("An entities callback already existed for " + world + ", " + cx + ", " + cz + " (new request is to " + externalServer.getName() + ")");
                LOGGER.warn("Stats for " + externalServer.getName() + ": last packet sent=" + (System.currentTimeMillis() - lastPacketSent) + "ms ago; last packet received=" + (System.currentTimeMillis() - lastPacketReceived) + "ms ago");
            }
        }

        send(new RequestEntitiesPacket(world, cx, cz));
    }
}
