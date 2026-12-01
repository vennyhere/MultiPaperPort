package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.event.player.PlayerRespawnEvent;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

/**
 * Asks the server that owns the player's connection to respawn them.
 *
 * Since 1.21 the respawn location is calculated inside PlayerList#respawn (ServerPlayer#findRespawnPositionAndUseSpawnBlock),
 * so instead of forwarding a precalculated location we forward the respawn arguments and let the player's own server
 * run the whole respawn (including the PlayerRespawnEvent).
 */
public class PlayerRespawnPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(PlayerRespawnPacket.class.getSimpleName());

    private final UUID uuid;
    private final boolean keepInventory;
    private final Entity.RemovalReason reason;
    private final PlayerRespawnEvent.RespawnReason respawnReason;

    public PlayerRespawnPacket(ServerPlayer player, boolean keepInventory, Entity.RemovalReason reason, PlayerRespawnEvent.RespawnReason respawnReason) {
        this.uuid = player.getUUID();
        this.keepInventory = keepInventory;
        this.reason = reason;
        this.respawnReason = respawnReason;
    }

    public PlayerRespawnPacket(FriendlyByteBuf in) {
        uuid = in.readUUID();
        keepInventory = in.readBoolean();
        reason = in.readEnum(Entity.RemovalReason.class);
        respawnReason = in.readEnum(PlayerRespawnEvent.RespawnReason.class);
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(uuid);
        out.writeBoolean(keepInventory);
        out.writeEnum(reason);
        out.writeEnum(respawnReason);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);

            if (player == null) {
                LOGGER.warn("Tried to respawn a non-existent player with uuid " + uuid);
                return;
            }

            MinecraftServer.getServer().getPlayerList().respawn(player, keepInventory, reason, respawnReason);
        });
    }
}
