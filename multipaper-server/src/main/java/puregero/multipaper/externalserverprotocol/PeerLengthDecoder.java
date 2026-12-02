package puregero.multipaper.externalserverprotocol;

import io.netty.buffer.ByteBuf;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.mastermessagingprotocol.MessageLengthDecoder;

public class PeerLengthDecoder extends MessageLengthDecoder {
    /**
     * Takes the bytes that have been received but not decoded yet
     */
    public @Nullable ByteBuf takeRemaining() {
        if (actualReadableBytes() == 0) {
            return null;
        }
        ByteBuf in = internalBuffer();
        ByteBuf remaining = in.copy();
        in.skipBytes(in.readableBytes());
        return remaining;
    }
}
