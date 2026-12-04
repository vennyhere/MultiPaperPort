package puregero.multipaper.voicechat;

import net.minecraft.server.level.ServerPlayer;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.bukkit.plugin.Plugin;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.ExternalPlayer;

import java.io.IOException;
import java.io.InputStream;

/**
 * Lets players hear each other across servers if the Simple Voice Chat plugin is installed.
 *
 * This class doesn't know the plugin. {@link VoiceChatBridge} does, it's loaded by a class loader that can see the
 * plugin's classes, and only if the plugin is there.
 */
public final class VoiceChat {
    private static final Logger LOGGER = LogManager.getLogger(VoiceChat.class.getSimpleName());

    /** The state of a player is synced as player data, so servers that connect later get it as well */
    public static final String DATA_KEY = "multipaper:voicechat";

    private static volatile @Nullable Bridge bridge;

    private VoiceChat() {
    }

    public interface Bridge { // Everything the bridge uses must be public, for Java a class of another class loader is in another package
        void register();

        void updateState(ExternalPlayer player);

        void removeState(ExternalPlayer player);

        void receive(VoiceChatAudioPacket packet);
    }

    /** Has to run after the plugin has been enabled and before the first tick, that's when it loads its addons */
    public static void init() {
        Plugin plugin = Bukkit.getPluginManager().getPlugin("voicechat");
        if (plugin == null || !plugin.isEnabled()) return;

        try {
            Bridge bridge = (Bridge) new BridgeClassLoader(plugin.getClass().getClassLoader())
                    .loadClass(VoiceChat.class.getPackageName() + ".VoiceChatBridge").getDeclaredConstructor().newInstance();
            bridge.register();
            VoiceChat.bridge = bridge;
        } catch (Throwable throwable) {
            disable("Could not connect Simple Voice Chat " + plugin.getPluginMeta().getVersion() + " with the other servers", throwable);
        }
    }

    public static void onDataUpdate(ServerPlayer player, String key) {
        if (key.equals(DATA_KEY)) onExternalPlayerJoin(player);
    }

    public static void onExternalPlayerJoin(ServerPlayer player) {
        run(bridge -> {
            if (player instanceof ExternalPlayer externalPlayer) bridge.updateState(externalPlayer);
        });
    }

    public static void onPlayerDisconnect(ServerPlayer player) {
        run(bridge -> {
            if (player instanceof ExternalPlayer externalPlayer) bridge.removeState(externalPlayer);
        });
    }

    static void receive(VoiceChatAudioPacket packet) {
        run(bridge -> bridge.receive(packet));
    }

    private static void run(java.util.function.Consumer<Bridge> action) {
        Bridge bridge = VoiceChat.bridge;
        if (bridge == null) return;
        try {
            action.accept(bridge);
        } catch (LinkageError error) { // Another version of the plugin, it would fail for every packet
            disable("This version of Simple Voice Chat is not supported", error);
        }
    }

    private static void disable(String message, Throwable throwable) {
        bridge = null;
        LOGGER.error(message + ". Players only hear others on their own server.", throwable);
    }

    private static class BridgeClassLoader extends ClassLoader {
        BridgeClassLoader(ClassLoader parent) {
            super(parent);
        }

        @Override
        protected Class<?> loadClass(String name, boolean resolve) throws ClassNotFoundException {
            if (!name.startsWith(VoiceChat.class.getPackageName() + ".VoiceChatBridge")) return super.loadClass(name, resolve);

            synchronized (getClassLoadingLock(name)) {
                Class<?> loaded = findLoadedClass(name);
                if (loaded != null) return loaded;
                try (InputStream in = VoiceChat.class.getResourceAsStream(name.substring(name.lastIndexOf('.') + 1) + ".class")) {
                    if (in == null) throw new ClassNotFoundException(name);
                    byte[] bytes = in.readAllBytes();
                    return defineClass(name, bytes, 0, bytes.length);
                } catch (IOException e) {
                    throw new ClassNotFoundException(name, e);
                }
            }
        }
    }
}
