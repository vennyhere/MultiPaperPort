package puregero.multipaper.externalserverprotocol;

import io.netty.buffer.ByteBuf;
import io.netty.channel.ChannelHandlerContext;
import io.netty.handler.codec.MessageToByteEncoder;
import net.minecraft.network.FriendlyByteBuf;

/**
 * Encodes SequencedPackets, and the control packets that manage the connection itself.
 */
public class ExternalServerPacketEncoder extends MessageToByteEncoder<Object> {
    @Override
    public boolean acceptOutboundMessage(Object msg) {
        return msg instanceof SequencedPacket || msg instanceof ExternalServerPacket;
    }

    @Override
    protected void encode(ChannelHandlerContext ctx, Object msg, ByteBuf out) {
        if (msg instanceof SequencedPacket sequencedPacket) {
            out.writeBytes(sequencedPacket.getBytes());
        } else {
            encode((ExternalServerPacket) msg, out);
        }
    }

    public static void encode(ExternalServerPacket packet, ByteBuf out) {
        FriendlyByteBuf byteBuf = new FriendlyByteBuf(out);
        byteBuf.writeVarInt(ExternalServerPacketSerializer.getPacketId(packet));
        packet.write(byteBuf);
    }

    /**
     * Packets that manage the connection itself and audio, these aren't counted nor sent again after a reconnect
     */
    public static boolean isControl(ExternalServerPacket packet) {
        return packet instanceof HelloPacket || packet instanceof SetCompressionPacket || packet instanceof LinkAckPacket || packet instanceof LinkResumePacket || packet instanceof puregero.multipaper.voicechat.VoiceChatAudioPacket;
    }
}
