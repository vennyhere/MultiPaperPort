package puregero.multipaper.util;

import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import net.minecraft.core.RegistryAccess;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.ProtocolInfo;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.protocol.game.GameProtocols;
import net.minecraft.network.protocol.game.ServerGamePacketListener;
import net.minecraft.server.MinecraftServer;
import puregero.multipaper.externalserverprotocol.EntityUpdatePacket;

/**
 * Serialises vanilla game packets so they can be forwarded between MultiPaper servers.
 *
 * 1.20.1 MultiPaper used ConnectionProtocol packet ids + Packet#write(FriendlyByteBuf). Since 1.20.5 packets are
 * encoded through protocol-bound StreamCodecs, so we bind the game protocols to the server's registry access once
 * and reuse them. Item sanitisation (Paper anti-xray for items) is disabled while encoding because the receiving
 * server needs the real item data; see ItemObfuscationSession and EntityUpdatePacket.threadsWritingUpdatePackets.
 */
public final class PacketSerializer {

    private static volatile ProtocolInfo<ClientGamePacketListener> clientbound;
    private static volatile ProtocolInfo<ServerGamePacketListener> serverbound;

    private PacketSerializer() {
    }

    private static RegistryAccess registryAccess() {
        return MinecraftServer.getServer().registryAccess();
    }

    private static ProtocolInfo<ClientGamePacketListener> clientbound() {
        ProtocolInfo<ClientGamePacketListener> info = clientbound;
        if (info == null) {
            info = clientbound = GameProtocols.CLIENTBOUND_TEMPLATE.bind(RegistryFriendlyByteBuf.decorator(registryAccess()));
        }
        return info;
    }

    private static ProtocolInfo<ServerGamePacketListener> serverbound() {
        ProtocolInfo<ServerGamePacketListener> info = serverbound;
        if (info == null) {
            // Packets forwarded between servers have already been validated by the player's own server
            info = serverbound = GameProtocols.SERVERBOUND_TEMPLATE.bind(RegistryFriendlyByteBuf.decorator(registryAccess()), () -> true);
        }
        return info;
    }

    public static byte[] writeClientbound(Packet<?> packet) {
        ByteBuf buf = Unpooled.buffer();
        final long thread = Thread.currentThread().getId();
        final boolean added = EntityUpdatePacket.threadsWritingUpdatePackets.add(thread);
        try {
            //noinspection unchecked
            clientbound().codec().encode(buf, (Packet<? super ClientGamePacketListener>) packet);
            byte[] bytes = new byte[buf.readableBytes()];
            buf.readBytes(bytes);
            return bytes;
        } finally {
            if (added) EntityUpdatePacket.threadsWritingUpdatePackets.remove(thread);
            buf.release();
        }
    }

    public static Packet<? super ClientGamePacketListener> readClientbound(byte[] bytes) {
        ByteBuf buf = Unpooled.wrappedBuffer(bytes);
        try {
            return clientbound().codec().decode(buf);
        } finally {
            buf.release();
        }
    }

    public static byte[] writeServerbound(Packet<?> packet) {
        ByteBuf buf = Unpooled.buffer();
        try {
            //noinspection unchecked
            serverbound().codec().encode(buf, (Packet<? super ServerGamePacketListener>) packet);
            byte[] bytes = new byte[buf.readableBytes()];
            buf.readBytes(bytes);
            return bytes;
        } finally {
            buf.release();
        }
    }

    public static Packet<? super ServerGamePacketListener> readServerbound(byte[] bytes) {
        ByteBuf buf = Unpooled.wrappedBuffer(bytes);
        try {
            return serverbound().codec().decode(buf);
        } finally {
            buf.release();
        }
    }

    public static void writeClientbound(FriendlyByteBuf out, Packet<?> packet) {
        out.writeByteArray(writeClientbound(packet));
    }

    public static Packet<? super ClientGamePacketListener> readClientbound(FriendlyByteBuf in) {
        return readClientbound(in.readByteArray());
    }

    public static void writeServerbound(FriendlyByteBuf out, Packet<?> packet) {
        out.writeByteArray(writeServerbound(packet));
    }

    public static Packet<? super ServerGamePacketListener> readServerbound(FriendlyByteBuf in) {
        return readServerbound(in.readByteArray());
    }
}
