package puregero.multipaper.mastermessagingprotocol.messages.masterbound;

import puregero.multipaper.mastermessagingprotocol.ExtendedByteBuf;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.HexFormat;
import java.util.UUID;

public class HelloMessage extends MasterBoundMessage {

    public final String name;
    public final UUID serverUuid;
    public final String proof;

    public HelloMessage(String name, UUID serverUuid, String proof) {
        this.proof = proof;
        this.name = name;
        this.serverUuid = serverUuid;
    }

    public HelloMessage(ExtendedByteBuf byteBuf) {
        name = byteBuf.readString();
        serverUuid = byteBuf.readUUID();
        proof = byteBuf.readString();
    }

    @Override
    public void write(ExtendedByteBuf byteBuf) {
        byteBuf.writeString(name);
        byteBuf.writeUUID(serverUuid);
        byteBuf.writeString(proof);
    }

    /**
     * Shows that we know the password without sending it. It doesn't protect against somebody who can read the traffic between
     * the servers, that needs a VPN or another encrypted network.
     */
    public static String createProof(String password, String name, UUID serverUuid) {
        if (password == null || password.isEmpty()) {
            return "";
        }

        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(password.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(("multipaper-master:" + serverUuid + ":" + name).getBytes(StandardCharsets.UTF_8)));
        } catch (GeneralSecurityException e) {
            throw new IllegalStateException(e);
        }
    }

    @Override
    public void handle(MasterBoundMessageHandler handler) {
        handler.handle(this);
    }
}
