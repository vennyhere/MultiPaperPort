package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import puregero.multipaper.ExternalServerConnection;

/**
 * Tells the other server how many packets we've received, so that it can forget them. Also serves as a keep-alive.
 */
public class LinkAckPacket extends ExternalServerPacket {
    private final long received;

    public LinkAckPacket(long received) {
        this.received = received;
    }

    public LinkAckPacket(FriendlyByteBuf in) {
        this.received = in.readVarLong();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeVarLong(received);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        connection.onAck(received);
    }
}
