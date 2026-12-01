package puregero.multipaper.util;

import com.google.gson.JsonElement;
import com.google.gson.JsonParser;
import com.mojang.serialization.JsonOps;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.ComponentSerialization;
import net.minecraft.server.MinecraftServer;

/**
 * Component JSON (de)serialisation. Component.Serializer was replaced by codecs which need the registry access.
 */
public final class ComponentJson {
    private ComponentJson() {
    }

    public static String toJson(Component component) {
        JsonElement json = ComponentSerialization.CODEC.encodeStart(MinecraftServer.getServer().registryAccess().createSerializationContext(JsonOps.INSTANCE), component).getOrThrow();
        return json.toString();
    }

    public static Component fromJson(String json) {
        return ComponentSerialization.CODEC.parse(MinecraftServer.getServer().registryAccess().createSerializationContext(JsonOps.INSTANCE), JsonParser.parseString(json)).getOrThrow();
    }
}
