package puregero.multipaper.externalserverprotocol;

import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import net.minecraft.network.ConnectionProtocol;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.game.ServerGamePacketListener;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

public class PlayerActionPacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(PlayerActionPacket.class.getSimpleName());

    private final UUID uuid;
    private final Packet<? super ServerGamePacketListener> action;

    public PlayerActionPacket(ServerPlayer player, Packet<? super ServerGamePacketListener> action) {
        this.uuid = player.getUUID();
        this.action = action;
    }

    public PlayerActionPacket(FriendlyByteBuf in) {
        uuid = in.readUUID();

        action = (Packet<? super ServerGamePacketListener>) puregero.multipaper.util.PacketSerializer.readServerbound(in.readByteArray());
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(uuid);

        out.writeByteArray(puregero.multipaper.util.PacketSerializer.writeServerbound(action));
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);

            if (player == null) {
                LOGGER.warn("Tried to run an action on a non-existent player with uuid " + uuid);
                return;
            }

            action.handle(player.connection);
        });
    }
}
