package puregero.multipaper.externalserverprotocol;

import io.netty.buffer.ByteBuf;
import io.netty.buffer.Unpooled;
import net.minecraft.network.FriendlyByteBuf;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.jspecify.annotations.Nullable;

/**
 * A packet that is kept until the other server has confirmed that it received it. It's encoded once, when it's first
 * written, as packets may not be encoded a second time (some are backed by a buffer that gets read).
 */
public final class SequencedPacket {
    private static final Logger LOGGER = LogManager.getLogger(SequencedPacket.class.getSimpleName());

    private @Nullable ExternalServerPacket packet;
    private byte @Nullable [] bytes;

    public SequencedPacket(ExternalServerPacket packet) {
        this.packet = packet;
    }

    public synchronized byte[] getBytes() {
        if (bytes == null) {
            ByteBuf buf = Unpooled.buffer();
            try {
                ExternalServerPacketEncoder.encode(packet, buf);
            } catch (Throwable throwable) {
                // Something has to be sent in its place, as both servers count the packets
                LOGGER.error("Could not encode " + packet, throwable);
                buf.clear();
                ExternalServerPacketEncoder.encode(new SkippedPacket(), buf);
            }
            bytes = new byte[buf.readableBytes()];
            buf.readBytes(bytes);
            buf.release();
            packet = null;
        }
        return bytes;
    }
}
