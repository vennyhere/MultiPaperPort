package puregero.multipaper.externalserverprotocol;

import net.minecraft.nbt.NbtOps;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import org.jspecify.annotations.Nullable;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

public class PlayerSetRespawnPosition extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(PlayerSetRespawnPosition.class.getSimpleName());
    private static boolean settingRespawnPosition = false;

    private final UUID uuid;
    private final ServerPlayer.@Nullable RespawnConfig respawnConfig;

    public PlayerSetRespawnPosition(ServerPlayer player) {
        this.uuid = player.getUUID();
        this.respawnConfig = player.getRespawnConfig();
    }

    public PlayerSetRespawnPosition(FriendlyByteBuf in) {
        uuid = in.readUUID();
        // Since 1.21.9 the respawn dimension, position, angles and forced flag are a single RespawnConfig
        respawnConfig = in.readNullable(buf -> ServerPlayer.RespawnConfig.CODEC.parse(NbtOps.INSTANCE, ((FriendlyByteBuf) buf).readNbt()).getOrThrow());
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(uuid);
        out.writeNullable(respawnConfig, (buf, config) -> ((FriendlyByteBuf) buf).writeNbt(ServerPlayer.RespawnConfig.CODEC.encodeStart(NbtOps.INSTANCE, config).getOrThrow()));
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);

            if (player == null) {
                LOGGER.warn("Tried to set a respawn position on a non-existent player with uuid " + uuid);
                return;
            }

            settingRespawnPosition = true;
            try {
                player.setRespawnPosition(respawnConfig, false);
            } finally {
                settingRespawnPosition = false;
            }
        });
    }

    public static void broadcastRespawnPosition(ServerPlayer player) {
        if (!settingRespawnPosition) {
            MultiPaper.broadcastPacketToExternalServers(player, new PlayerSetRespawnPosition(player));
        }
    }
}
