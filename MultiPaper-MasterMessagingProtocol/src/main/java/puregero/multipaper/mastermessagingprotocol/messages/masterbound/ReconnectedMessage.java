package puregero.multipaper.mastermessagingprotocol.messages.masterbound;

import puregero.multipaper.mastermessagingprotocol.ExtendedByteBuf;

/**
 * Sent after a server has (re)connected and has told the master about all the chunks it has loaded and locked
 */
public class ReconnectedMessage extends MasterBoundMessage {

    public ReconnectedMessage() {
    }

    public ReconnectedMessage(ExtendedByteBuf byteBuf) {
    }

    @Override
    public void write(ExtendedByteBuf byteBuf) {
    }

    @Override
    public void handle(MasterBoundMessageHandler handler) {
        handler.handle(this);
    }
}
