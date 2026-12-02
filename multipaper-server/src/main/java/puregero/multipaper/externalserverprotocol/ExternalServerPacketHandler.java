package puregero.multipaper.externalserverprotocol;

import io.netty.channel.ChannelHandlerContext;
import io.netty.channel.SimpleChannelInboundHandler;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import puregero.multipaper.ExternalServerConnection;

import java.net.SocketException;

public class ExternalServerPacketHandler extends SimpleChannelInboundHandler<ExternalServerPacket> {
    private static final Logger LOGGER = LogManager.getLogger(ExternalServerPacketHandler.class.getSimpleName());
    private final ExternalServerConnection connection;

    public ExternalServerPacketHandler(ExternalServerConnection connection) {
        this.connection = connection;
    }

    @Override
    protected void channelRead0(ChannelHandlerContext ctx, ExternalServerPacket msg) {
        connection.receive(ctx.channel(), msg);
    }

    @Override
    public void exceptionCaught(ChannelHandlerContext ctx, Throwable throwable) {
        if (throwable instanceof SocketException || throwable instanceof java.io.IOException) {
            if (connection.externalServer != null) {
                LOGGER.info("Connection to external server " + connection.externalServer.getName() + " failed: " + throwable.getMessage());
            }
            ctx.close();
        } else {
            LOGGER.error("Error in the connection to " + (connection.externalServer == null ? "an external server" : connection.externalServer.getName()), throwable);
        }
    }

    @Override
    public void channelInactive(ChannelHandlerContext ctx) {
        connection.onChannelClosed(ctx.channel());
    }
}
