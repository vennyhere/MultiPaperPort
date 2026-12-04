package puregero.multipaper;

import net.kyori.adventure.resource.ResourcePackCallback;
import net.kyori.adventure.resource.ResourcePackStatus;
import net.minecraft.server.level.ServerPlayer;
import org.bukkit.event.player.PlayerResourcePackStatusEvent.Status;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * The client answers its own server, and keeps its resource packs when it switches to another one. So that the API gives the
 * same answers everywhere, the last answer is part of the player's data that all servers have: "pack status".
 */
public class MultiPaperResourcePackHandler {
    private static final String DATA_KEY = "multipaper:resource_pack";
    private static final String NO_PACK = "-";
    private static final long MAX_SWITCH_MS = 60_000;

    private record Switch(Status status, long time) {
    }

    private static final Map<UUID, Switch> switchingPlayers = new ConcurrentHashMap<>();

    public static void onResponse(ServerPlayer player, UUID pack, Status status) {
        player.getBukkitEntity().setData(DATA_KEY, pack + " " + status);
    }

    /** They're on another server and now log in to this one, while still having the packs that were sent from there */
    public static void onLogin(ServerPlayer externalPlayer) {
        switchingPlayers.values().removeIf(player -> System.currentTimeMillis() - player.time > MAX_SWITCH_MS);
        Status status = externalPlayer.connection.connection.resourcePackStatus;
        if (status != null) {
            switchingPlayers.put(externalPlayer.getUUID(), new Switch(status, System.currentTimeMillis()));
        }
    }

    public static void onJoin(ServerPlayer player) {
        Switch previous = switchingPlayers.remove(player.getUUID());
        if (player.connection.connection.resourcePackStatus == null && previous != null && System.currentTimeMillis() - previous.time <= MAX_SWITCH_MS) {
            player.connection.connection.resourcePackStatus = previous.status;
        }
        if (player.connection.connection.resourcePackStatus != null) {
            player.getBukkitEntity().data.put(DATA_KEY, NO_PACK + " " + player.connection.connection.resourcePackStatus); // Sent with the PlayerCreatePacket
        }
    }

    public static void onDataUpdate(ServerPlayer player, String key) {
        if (!DATA_KEY.equals(key) || !(player instanceof ExternalPlayer)) return;
        String data = player.getBukkitEntity().data.get(DATA_KEY);
        if (data == null) return;
        String pack = data.substring(0, data.indexOf(' '));
        Status status = Status.valueOf(data.substring(data.indexOf(' ') + 1));
        player.connection.connection.resourcePackStatus = status;
        if (pack.equals(NO_PACK)) return;

        // A plugin on this server has sent the pack
        UUID id = UUID.fromString(pack);
        ResourcePackStatus callbackStatus = ResourcePackStatus.valueOf(status.name());
        ResourcePackCallback callback = callbackStatus.intermediate() ? player.connection.packCallbacks.get(id) : player.connection.packCallbacks.remove(id);
        if (callback != null) callback.packEventReceived(id, callbackStatus, player.getBukkitEntity());
    }

    public static void onExternalPlayerJoin(ExternalPlayer player) {
        onDataUpdate(player, DATA_KEY);
    }
}
