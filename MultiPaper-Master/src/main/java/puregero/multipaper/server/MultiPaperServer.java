package puregero.multipaper.server;

import io.netty.channel.ChannelFuture;
import puregero.multipaper.mastermessagingprotocol.MessageBootstrap;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.MasterBoundMessage;
import puregero.multipaper.mastermessagingprotocol.messages.masterbound.MasterBoundProtocol;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.ServerBoundMessage;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.ServerBoundProtocol;
import puregero.multipaper.server.proxy.ProxyServer;
import puregero.multipaper.server.util.LogToFile;

import puregero.multipaper.mastermessagingprotocol.messages.masterbound.HelloMessage;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.lang.management.ManagementFactory;
import java.lang.management.ThreadInfo;
import java.util.UUID;
import java.util.concurrent.ForkJoinPool;
import java.util.concurrent.TimeUnit;

public class MultiPaperServer extends MessageBootstrap<MasterBoundMessage, ServerBoundMessage> {
    public static final int DEFAULT_PORT = 35353;
    public static final String SECRET = UUID.randomUUID().toString();

    private static final String PASSWORD_FILE = "master-password.txt";
    private static String password = "";

    /**
     * Servers have to know this password to connect. Without one, everybody who can reach the port has access to the worlds.
     */
    public static void setPassword(String password) {
        MultiPaperServer.password = password == null ? "" : password.trim();
    }

    private static String findPassword() {
        String password = System.getProperty("multipaper.master.password", System.getenv("MULTIPAPER_MASTER_PASSWORD"));
        if (password == null && Files.isRegularFile(Path.of(PASSWORD_FILE))) {
            try {
                password = Files.readString(Path.of(PASSWORD_FILE));
            } catch (IOException e) {
                System.err.println("Could not read " + PASSWORD_FILE + ": " + e);
                System.exit(1); // Never start without the password that somebody wanted
            }
        }
        return password;
    }

    static boolean isCorrectPassword(HelloMessage message) {
        return password.isEmpty() || MessageDigest.isEqual(
                HelloMessage.createProof(password, message.name, message.serverUuid).getBytes(StandardCharsets.UTF_8),
                message.proof.getBytes(StandardCharsets.UTF_8));
    }

    public static void main(String[] args) throws InterruptedException {
        DAEMON = false;

        String address = null;
        int port = DEFAULT_PORT;

        if ("true".equalsIgnoreCase(System.getProperty("logging.enabled", "true"))) {
            LogToFile.init(); // TODO Use log4j instead
        }

        if (args.length > 0) {
            if (args[0].contains(":")) {
                address = args[0].substring(0, args[0].indexOf(':'));
                args[0] = args[0].substring(args[0].indexOf(':') + 1);
            }
            try {
                port = Integer.parseInt(args[0]);
            } catch (NumberFormatException e) {
                System.err.println("Usage: java -jar MultiPaperServer.jar <[address:]port> [[address:]proxy port]");
                System.exit(1);
            }
        }

        if (args.length > 1) {
            try {
                setupGracefulShutdown();
                String proxyAddress = "0.0.0.0";
                if (args[1].contains(":")) {
                    proxyAddress = args[1].substring(0, args[1].indexOf(':'));
                    args[1] = args[1].substring(args[1].indexOf(':') + 1);
                }
                ProxyServer.openServer(proxyAddress, Integer.parseInt(args[1]));
            } catch (NumberFormatException e) {
                System.err.println("Usage: java -jar MultiPaperServer.jar <[address:]port> [[address:]proxy port]");
                System.exit(1);
            }
        }

        setPassword(findPassword());
        new MultiPaperServer(address, port);

        if (new CommandLineInput().run()) {
            System.exit(0);
        }
    }

    private static void awaitAsyncTasks() {
        System.out.println("Waiting for async tasks...");
        if (!ForkJoinPool.commonPool().awaitQuiescence(10, TimeUnit.SECONDS)) {
            System.out.println("Some tasks are taking a long time to complete.");
            System.out.println("Thread list:");
            ThreadInfo[] threads = ManagementFactory.getThreadMXBean().dumpAllThreads(true, true);
            for (ThreadInfo thread : threads) {
                System.out.println(thread);
            }

            ForkJoinPool.commonPool().awaitQuiescence(1, TimeUnit.HOURS);
        }
    }

    public MultiPaperServer(int port) {
        this(null, port);
    }

    public MultiPaperServer(String address, int port) {
        super(new MasterBoundProtocol(), new ServerBoundProtocol(), channel -> channel.pipeline().addLast(new ServerConnection(channel)));

        ChannelFuture future;
        if (address == null) {
            future = this.listenOn(port);
        } else {
            future = this.listenOn(address, port);
        }

        future.addListener(f -> {
            if (f.cause() != null) {
                f.cause().printStackTrace();
            } else {
                System.out.println("[MultiPaperMaster] Listening on " + (address == null ? "0.0.0.0" : address) + ":" + port + (password.isEmpty() ? "" : " (with a password)"));
                if (password.isEmpty() && !((InetSocketAddress) ((ChannelFuture) f).channel().localAddress()).getAddress().isLoopbackAddress()) {
                    System.out.println("[MultiPaperMaster] WARNING: There is no password. Everybody who can reach this port can read and change your worlds, see DEPLOYMENT.md");
                }
            }
        });
    }

    private static void setupGracefulShutdown() {
        var shutdownListener = new Thread(() -> {
            System.out.println("Exiting safely...");

            awaitAsyncTasks();

            System.out.println("Shutting down event loop...");
            try {
                eventLoopGroup.shutdownGracefully().await();
            } catch (InterruptedException e) {
                throw new RuntimeException("Error while waiting event loop group shutdown", e);
            }

            awaitAsyncTasks();
        });
        Runtime.getRuntime().addShutdownHook(shutdownListener);
    }
}
