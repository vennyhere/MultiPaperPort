package puregero.multipaper.voicechat;

import net.minecraft.network.FriendlyByteBuf;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.externalserverprotocol.ExternalServerPacket;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * 20 ms of compressed audio for players of the other server. Old audio is worthless, so it's neither kept nor sent again
 * when the connection between the servers is interrupted.
 */
public class VoiceChatAudioPacket extends ExternalServerPacket {
    public enum Type { STATIC, ENTITY, LOCATION }

    private static final int MAX_AUDIO_LENGTH = 4096;
    private static final int MAX_LATE_MS = 500;

    public final Type type;
    public final List<UUID> receivers;
    public final UUID channel;
    public final @Nullable UUID sender;
    public final byte[] audio;
    public final long sequenceNumber;
    public final @Nullable String category;
    public final float distance;
    public final boolean whispering;
    public final double x;
    public final double y;
    public final double z;
    private final long sentAt;
    private boolean written;

    public VoiceChatAudioPacket(Type type, UUID receiver, UUID channel, @Nullable UUID sender, byte[] audio, long sequenceNumber, @Nullable String category, float distance, boolean whispering, double x, double y, double z) {
        this.type = type;
        this.receivers = new ArrayList<>(List.of(receiver));
        this.channel = channel;
        this.sender = sender;
        this.audio = audio;
        this.sequenceNumber = sequenceNumber;
        this.category = category;
        this.distance = distance;
        this.whispering = whispering;
        this.x = x;
        this.y = y;
        this.z = z;
        this.sentAt = System.currentTimeMillis();
    }

    public VoiceChatAudioPacket(FriendlyByteBuf in) {
        type = in.readEnum(Type.class);
        receivers = in.readList(buf -> buf.readUUID());
        channel = in.readUUID();
        sender = in.readNullable(buf -> buf.readUUID());
        audio = in.readByteArray(MAX_AUDIO_LENGTH);
        sequenceNumber = in.readVarLong();
        category = in.readNullable(FriendlyByteBuf::readUtf);
        distance = in.readFloat();
        whispering = in.readBoolean();
        x = in.readDouble();
        y = in.readDouble();
        z = in.readDouble();
        sentAt = in.readLong();
    }

    /**
     * The plugin hands us the same audio once for every player who hears it. Add them to one packet for as long as it's
     * waiting for the network thread.
     */
    public synchronized boolean addReceiver(VoiceChatAudioPacket other) {
        if (written || audio != other.audio || type != other.type || sequenceNumber != other.sequenceNumber || !channel.equals(other.channel)
                || distance != other.distance || x != other.x || y != other.y || z != other.z) {
            return false;
        }
        receivers.addAll(other.receivers);
        return true;
    }

    @Override
    public synchronized void write(FriendlyByteBuf out) {
        written = true;
        out.writeEnum(type);
        out.writeCollection(receivers, (buf, uuid) -> buf.writeUUID(uuid));
        out.writeUUID(channel);
        out.writeNullable(sender, (buf, uuid) -> buf.writeUUID(uuid));
        out.writeByteArray(audio);
        out.writeVarLong(sequenceNumber);
        out.writeNullable(category, FriendlyByteBuf::writeUtf);
        out.writeFloat(distance);
        out.writeBoolean(whispering);
        out.writeDouble(x);
        out.writeDouble(y);
        out.writeDouble(z);
        out.writeLong(sentAt);
    }

    @Override
    public void handle(ExternalServerConnection connection) {
        if (!isLate(connection)) VoiceChat.receive(this);
    }

    /**
     * When the connection was stuck, seconds of audio arrive at once. Players would hear all of it with a delay. The clocks of
     * the servers may differ, so compare with the usual difference: the smallest one, slowly following the connection.
     */
    private boolean isLate(ExternalServerConnection connection) {
        double delay = System.currentTimeMillis() - sentAt;
        if (Math.abs(delay - connection.voiceDelay) > 60_000) connection.voiceDelay = delay; // First packet, or a clock was set
        connection.voiceDelay = Math.min(delay, connection.voiceDelay + 1);
        return delay - connection.voiceDelay > MAX_LATE_MS;
    }
}
