package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.ChatType;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.FilterMask;
import net.minecraft.network.chat.LastSeenMessages;
import net.minecraft.network.chat.MessageSignature;
import net.minecraft.network.chat.PlayerChatMessage;
import net.minecraft.network.chat.SignedMessageBody;
import net.minecraft.network.chat.SignedMessageLink;
import net.minecraft.network.protocol.game.ClientboundDisguisedChatPacket;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;
import puregero.multipaper.util.PacketSerializer;

import java.util.UUID;

/**
 * A chat message for a player of the other server. The number of the message, the cache of recent signatures and the
 * messages that the client still has to acknowledge belong to the player's connection, so the packet for the client is
 * created by the server that has this connection.
 */
public class PlayerChatMessagePacket extends ExternalServerPacket {
    private final UUID uuid;
    private final PlayerChatMessage message;
    private final ChatType.Bound chatType;

    public PlayerChatMessagePacket(ServerPlayer player, PlayerChatMessage message, ChatType.Bound chatType) {
        this.uuid = player.getUUID();
        this.message = message;
        this.chatType = chatType;
    }

    public PlayerChatMessagePacket(FriendlyByteBuf in) {
        this.uuid = in.readUUID();
        SignedMessageLink link = new SignedMessageLink(in.readVarInt(), in.readUUID(), in.readUUID());
        MessageSignature signature = in.readNullable(MessageSignature::read);
        SignedMessageBody body = new SignedMessageBody(in.readUtf(), in.readInstant(), in.readLong(), new LastSeenMessages(in.readList(MessageSignature::read)));
        ClientboundDisguisedChatPacket unsigned = (ClientboundDisguisedChatPacket) PacketSerializer.readClientbound(in.readByteArray());
        this.message = new PlayerChatMessage(link, signature, body, in.readBoolean() ? unsigned.message() : null, FilterMask.read(in));
        this.chatType = unsigned.chatType();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeUUID(this.uuid);
        out.writeVarInt(this.message.link().index());
        out.writeUUID(this.message.link().sender());
        out.writeUUID(this.message.link().sessionId());
        out.writeNullable(this.message.signature(), MessageSignature::write);
        out.writeUtf(this.message.signedBody().content());
        out.writeInstant(this.message.signedBody().timeStamp());
        out.writeLong(this.message.signedBody().salt());
        out.writeCollection(this.message.signedBody().lastSeen().entries(), MessageSignature::write);
        // Carries the two parts that need the registries: the unsigned content and the chat type
        Component unsignedContent = this.message.unsignedContent();
        out.writeByteArray(PacketSerializer.writeClientbound(new ClientboundDisguisedChatPacket(unsignedContent == null ? Component.empty() : unsignedContent, this.chatType)));
        out.writeBoolean(unsignedContent != null);
        FilterMask.write(out, this.message.filterMask());
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        MultiPaper.runSync(() -> { // After the chat session of the sender, see SetPlayerChatStatePacket
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(this.uuid);
            if (player != null) {
                player.connection.sendPlayerChatMessage(this.message, this.chatType);
            }
        });
    }
}
