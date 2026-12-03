package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.RemoteChatSession;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.ProfilePublicKey;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.UUID;

public class SetPlayerChatStatePacket extends ExternalServerPacket {

    private static final Logger LOGGER = LogManager.getLogger(SetPlayerChatStatePacket.class.getSimpleName());

    private UUID uuid;
    private RemoteChatSession.Data chatSession;

    public SetPlayerChatStatePacket(UUID uuid, RemoteChatSession chatSession) {
        this.uuid = uuid;
        this.chatSession = chatSession.asData();
    }

    public SetPlayerChatStatePacket(FriendlyByteBuf in) {
        this.uuid = in.readUUID();
        this.chatSession = in.readNullable(RemoteChatSession.Data::read);
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(this.uuid);
        out.writeNullable(chatSession, RemoteChatSession.Data::write);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> { // The player may be created by the previous packet, which happens on the main thread
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(this.uuid);
            if (player != null) {
                player.setChatSession(new RemoteChatSession(
                        this.chatSession.sessionId(),
                        new ProfilePublicKey(this.chatSession.profilePublicKey())
                ));
                // Players of this server need the key to verify the player's messages
                net.minecraft.network.protocol.game.ClientboundPlayerInfoUpdatePacket update = new net.minecraft.network.protocol.game.ClientboundPlayerInfoUpdatePacket(java.util.EnumSet.of(net.minecraft.network.protocol.game.ClientboundPlayerInfoUpdatePacket.Action.INITIALIZE_CHAT), java.util.List.of(player));
                for (ServerPlayer other : MinecraftServer.getServer().getPlayerList().players) {
                    if (MultiPaper.isRealPlayer(other)) other.connection.send(update);
                }
            } else {
                LOGGER.warn("Could not find player for SetPlayerChatStatePacket " + this.uuid + ": " + player);
            }
        });
    }
}
