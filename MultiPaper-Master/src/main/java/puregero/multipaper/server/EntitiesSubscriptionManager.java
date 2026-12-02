package puregero.multipaper.server;

import puregero.multipaper.mastermessagingprotocol.ChunkKey;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.AddEntitySubscriberMessage;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.RemoveEntitySubscriberMessage;
import puregero.multipaper.mastermessagingprotocol.messages.serverbound.EntitySubscribersSyncMessage;
import puregero.multipaper.server.util.EntitiesLock;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;

public class EntitiesSubscriptionManager {

    private static final Queue<List<ServerConnection>> objectPool = new LinkedList<>();

    private static final Map<ChunkKey, List<ServerConnection>> chunkSubscribers = new ConcurrentHashMap<>();
    private static final Map<ServerConnection, Set<ChunkKey>> subscribedChunks = new ConcurrentHashMap<>();

    // Inherited from the server's previous connection, but the server hasn't told us yet that it still has them
    private static final Map<ServerConnection, Set<ChunkKey>> unconfirmedSubscriptions = new ConcurrentHashMap<>();

    public static ServerConnection getSubscriber(String world, int cx, int cz) {
        ChunkKey key = new ChunkKey(world, cx, cz);
        synchronized (EntitiesLock.getEntitiesLock(key)) {
            List<ServerConnection> serverConnections = chunkSubscribers.get(key);
            if (serverConnections != null && !serverConnections.isEmpty()) {
                return serverConnections.get(0);
            }
        }

        return null;
    }

    public static void subscribe(ServerConnection serverConnection, String world, int cx, int cz) {
        ChunkKey key = new ChunkKey(world, cx, cz);
        synchronized (EntitiesLock.getEntitiesLock(key)) {
            List<ServerConnection> serverConnections = chunkSubscribers.computeIfAbsent(key, key2 -> {
                synchronized (objectPool) {
                    List<ServerConnection> list = objectPool.poll();
                    if (list != null) {
                        return list;
                    }
                }
                return new ArrayList<>();
            });

            confirm(serverConnection, key, unconfirmedSubscriptions);

            if (!serverConnections.isEmpty()) {
                List<ServerConnection> singletonList = Collections.singletonList(serverConnection);
                for (ServerConnection subscriber : serverConnections) {
                    if (subscriber != serverConnection) {
                        updateSubscriberAdd(singletonList, subscriber, world, cx, cz);
                    }
                }
            }

            if (!serverConnections.contains(serverConnection)) {
                updateSubscriberAdd(serverConnections, serverConnection, world, cx, cz);
                serverConnections.add(serverConnection);
                subscribedChunks.computeIfAbsent(serverConnection, k -> ConcurrentHashMap.newKeySet()).add(key);
            }
        }
    }

    public static void unsubscribe(ServerConnection serverConnection, String world, int cx, int cz) {
        unsubscribe(serverConnection, new ChunkKey(world, cx, cz));
    }

    public static void unsubscribe(ServerConnection serverConnection, ChunkKey key) {
        synchronized (EntitiesLock.getEntitiesLock(key)) {
            List<ServerConnection> serverConnections = chunkSubscribers.get(key);
            if (serverConnections != null) {
                if (serverConnections.remove(serverConnection)) {
                    updateSubscriberRemoved(serverConnections, serverConnection, key.world, key.x, key.z);
                }
                if (serverConnections.isEmpty()) {
                    chunkSubscribers.remove(key);
                    synchronized (objectPool) {
                        objectPool.add(serverConnections);
                    }
                }
            }

            Set<ChunkKey> chunks = subscribedChunks.get(serverConnection);
            if (chunks != null) {
                chunks.remove(key);
            }
        }
    }

    private static void updateSubscriberAdd(List<ServerConnection> serverConnections, ServerConnection serverConnection, String world, int cx, int cz) {
        String subscriber = serverConnection.getBungeeCordName();
        for (ServerConnection connection : serverConnections) {
            if (connection != serverConnection) {
                connection.send(new AddEntitySubscriberMessage(world, cx, cz, subscriber));
            }
        }
    }

    private static void updateSubscriberRemoved(List<ServerConnection> serverConnections, ServerConnection serverConnection, String world, int cx, int cz) {
        String unsubscriber = serverConnection.getBungeeCordName();
        if (serverConnections.stream().anyMatch(connection -> unsubscriber.equals(connection.getBungeeCordName()))) {
            return; // It's still subscribed through its new connection
        }
        for (ServerConnection connection : serverConnections) {
            connection.send(new RemoveEntitySubscriberMessage(world, cx, cz, unsubscriber));
        }
    }

    public static void syncSubscribers(ServerConnection serverConnection, String world, int cx, int cz) {
        ChunkKey key = new ChunkKey(world, cx, cz);
        synchronized (EntitiesLock.getEntitiesLock(key)) {
            if (!chunkSubscribers.containsKey(key) || !chunkSubscribers.get(key).contains(serverConnection)) {
                subscribe(serverConnection, world, cx, cz);
            }

            String[] subscribers = chunkSubscribers.get(key).stream().filter(subscriber -> subscriber != serverConnection).map(ServerConnection::getBungeeCordName).toArray(String[]::new);

            serverConnection.send(new EntitySubscribersSyncMessage(world, cx, cz, subscribers));
        }
    }

    public static void unsubscribeAll(ServerConnection serverConnection) {
        unconfirmedSubscriptions.remove(serverConnection);
        Set<ChunkKey> chunks = subscribedChunks.remove(serverConnection);
        if (chunks != null) {
            chunks.forEach(chunk -> unsubscribe(serverConnection, chunk));
        }
    }

    /**
     * A server has reconnected while it still had a connection open: the new connection inherits everything, so that the
     * chunks don't get a new owner because of a network problem. The server sends us everything it still has afterwards,
     * what remains is released in releaseUnconfirmed.
     */
    public static void transfer(ServerConnection from, ServerConnection to) {
        transfer(from, to, chunkSubscribers, subscribedChunks, unconfirmedSubscriptions);
    }

    private static void transfer(ServerConnection from, ServerConnection to, Map<ChunkKey, List<ServerConnection>> lists, Map<ServerConnection, Set<ChunkKey>> chunksByServer, Map<ServerConnection, Set<ChunkKey>> unconfirmed) {
        Set<ChunkKey> chunks = chunksByServer.remove(from);
        if (chunks == null) {
            return;
        }

        for (ChunkKey key : chunks) {
            synchronized (EntitiesLock.getEntitiesLock(key)) {
                List<ServerConnection> serverConnections = lists.get(key);
                int index = serverConnections == null ? -1 : serverConnections.indexOf(from);
                if (index >= 0) {
                    serverConnections.set(index, to);
                    chunksByServer.computeIfAbsent(to, k -> ConcurrentHashMap.newKeySet()).add(key);
                    unconfirmed.computeIfAbsent(to, k -> ConcurrentHashMap.newKeySet()).add(key);
                }
            }
        }
    }

    private static void confirm(ServerConnection serverConnection, ChunkKey key, Map<ServerConnection, Set<ChunkKey>> unconfirmed) {
        Set<ChunkKey> chunks = unconfirmed.get(serverConnection);
        if (chunks != null) {
            chunks.remove(key);
        }
    }

    public static void releaseUnconfirmed(ServerConnection serverConnection) {
        Set<ChunkKey> subscriptions = unconfirmedSubscriptions.remove(serverConnection);
        if (subscriptions != null) {
            subscriptions.forEach(key -> unsubscribe(serverConnection, key));
        }
    }
}
