package puregero.multipaper.externalserverprotocol;

import net.minecraft.network.FriendlyByteBuf;
import puregero.multipaper.ExternalServerConnection;

/**
 * Sent by both servers after the connection between them was lost and has been opened again. Contains the number of
 * packets we've received, so the other server can send the ones we've missed, or -1 if we don't know the connection
 * or if this server is stopping.
 */
public class LinkResumePacket extends ExternalServerPacket {
    private final long received;

    public LinkResumePacket(long received) {
        this.received = received;
    }

    public LinkResumePacket(FriendlyByteBuf in) {
        this.received = in.readLong();
    }

    @Override
    public void write(FriendlyByteBuf out) {
        out.writeLong(received);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        connection.onResume(received);
    }
}
