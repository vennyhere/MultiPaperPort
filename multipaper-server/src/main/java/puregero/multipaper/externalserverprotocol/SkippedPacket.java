package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import puregero.multipaper.ExternalServerConnection;

/**
 * Takes the place of a packet that couldn't be encoded or decoded, as both servers count the packets they send each other.
 */
public class SkippedPacket extends ExternalServerPacket {
    public SkippedPacket() {
    }

    public SkippedPacket(FriendlyByteBuf in) {
    }

    @Override
    public void write(FriendlyByteBuf out) {
    }

    @Override
    public void handle(ExternalServerConnection connection) {
    }
}
