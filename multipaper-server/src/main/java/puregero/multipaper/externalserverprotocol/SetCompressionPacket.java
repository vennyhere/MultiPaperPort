package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.mastermessagingprotocol.MessageLengthDecoder;

public class SetCompressionPacket extends ExternalServerPacket {

    public static final int ZLIB_COMPRESSION = 1;
    public static final int ZSTD_COMPRESSION = 2;

    private final int compressionType;

    public SetCompressionPacket(int compressionType) {
        this.compressionType = compressionType;
    }

    public SetCompressionPacket(FriendlyByteBuf in) {
        compressionType = in.readVarInt();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeVarInt(compressionType);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        final io.netty.channel.Channel channel = connection.getChannel();

        // Everything after this packet is compressed, including bytes that arrived together with it and are already past
        // the place where the decompresser is added. Send those through the whole pipeline again.
        final io.netty.buffer.ByteBuf remaining = channel.pipeline().get(PeerLengthDecoder.class).takeRemaining();

        channel.pipeline()
                .addFirst("decompresser", switch (compressionType) {
                    case ZLIB_COMPRESSION -> createZlibCompressionDecoder();
                    case ZSTD_COMPRESSION -> createZstdCompressionDecoder();
                    default -> throw new IllegalArgumentException("Unknown compression type of " + compressionType);
                })
                .addFirst("splitter", new MessageLengthDecoder());

        if (remaining != null) {
            channel.config().setAutoRead(false); // Nothing else may be read before the remaining bytes have been handled
            channel.eventLoop().execute(() -> {
                channel.pipeline().fireChannelRead(remaining);
                channel.pipeline().fireChannelReadComplete();
                channel.config().setAutoRead(true);
            });
        }
    }

    public static ZlibCompressionDecoder createZlibCompressionDecoder() {
        return new ZlibCompressionDecoder(com.velocitypowered.natives.util.Natives.compress.get().create(-1));
    }

    public static ZlibCompressionEncoder createZlibCompressionEncoder() {
        return new ZlibCompressionEncoder(com.velocitypowered.natives.util.Natives.compress.get().create(-1));
    }

    public static ZstdCompressionDecoder createZstdCompressionDecoder() {
        return new ZstdCompressionDecoder();
    }

    public static ZstdCompressionEncoder createZstdCompressionEncoder() {
        return new ZstdCompressionEncoder();
    }
}
