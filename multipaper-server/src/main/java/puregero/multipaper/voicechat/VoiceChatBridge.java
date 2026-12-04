package puregero.multipaper.voicechat;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import de.maxhenkel.voicechat.Voicechat;
import de.maxhenkel.voicechat.api.BukkitVoicechatService;
import de.maxhenkel.voicechat.api.Group;
import de.maxhenkel.voicechat.api.VoicechatConnection;
import de.maxhenkel.voicechat.api.VoicechatPlugin;
import de.maxhenkel.voicechat.api.VoicechatServerApi;
import de.maxhenkel.voicechat.api.audiolistener.PlayerAudioListener;
import de.maxhenkel.voicechat.api.events.EventRegistration;
import de.maxhenkel.voicechat.api.events.PlayerConnectedEvent;
import de.maxhenkel.voicechat.api.events.PlayerStateChangedEvent;
import de.maxhenkel.voicechat.api.events.VoicechatServerStartedEvent;
import de.maxhenkel.voicechat.api.packets.EntitySoundPacket;
import de.maxhenkel.voicechat.api.packets.LocationalSoundPacket;
import de.maxhenkel.voicechat.api.packets.SoundPacket;
import de.maxhenkel.voicechat.voice.common.PlayerState;
import de.maxhenkel.voicechat.voice.server.PlayerStateManager;
import de.maxhenkel.voicechat.voice.server.ServerGroupManager;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;
import org.bukkit.Bukkit;
import org.jspecify.annotations.Nullable;
import puregero.multipaper.ExternalPlayer;
import puregero.multipaper.ExternalServerConnection;
import puregero.multipaper.MultiPaper;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

/**
 * An addon of Simple Voice Chat. To the plugin, players of other servers are players without the mod: they have a voice
 * state (so they get icons and can be in groups) but no connection. The plugin of the speaker's server decides who hears
 * something, with all its rules for distances, groups and spectators. An audio listener takes what it wants to send to an
 * external player, and the plugin of that player's own server sends it to them.
 *
 * The plugin's API can't give a state to a player who never had one and doesn't tell the password of a group, only these
 * two things use the plugin's own classes.
 */
public class VoiceChatBridge implements VoicechatPlugin, VoiceChat.Bridge {
    private static final Logger LOGGER = LogManager.getLogger("VoiceChat");
    private static final long KEEP_GROUP_MS = 30_000;

    private record LastGroup(de.maxhenkel.voicechat.voice.server.Group group, long leftAt) {
    }

    private volatile @Nullable VoicechatServerApi api;
    private final Map<UUID, PlayerAudioListener> listeners = new ConcurrentHashMap<>();
    private final Map<ExternalServerConnection, VoiceChatAudioPacket> lastPackets = new ConcurrentHashMap<>();
    private final Map<UUID, LastGroup> lastGroups = new ConcurrentHashMap<>();

    @Override
    public void register() {
        BukkitVoicechatService service = Bukkit.getServicesManager().load(BukkitVoicechatService.class);
        if (service == null) throw new IllegalStateException("The plugin didn't register its API");
        service.registerPlugin(this);
    }

    @Override
    public String getPluginId() {
        return "multipaper";
    }

    @Override
    public void registerEvents(EventRegistration registration) {
        registration.registerEvent(VoicechatServerStartedEvent.class, event -> {
            api = event.getVoicechat();
            LOGGER.info("Players can hear each other across servers");
            try {
                // With this the plugin only looks at the players it saw joining. It's made for Folia, here the world's players are right
                Voicechat.SERVER_CONFIG.threadedServerSupport.set(false);
            } catch (NoSuchFieldError ignored) { // Older versions always look at the world's players
            }
            MultiPaper.runSync(() -> {
                for (ServerPlayer player : MinecraftServer.getServer().getPlayerList().players) {
                    if (player instanceof ExternalPlayer externalPlayer) updateState(externalPlayer);
                }
            });
        });
        registration.registerEvent(PlayerStateChangedEvent.class, event -> publishState(event.getPlayerUuid()));
        registration.registerEvent(PlayerConnectedEvent.class, event -> restoreGroup(event.getConnection().getPlayer().getUuid()));
    }

    private static PlayerStateManager states() {
        return Voicechat.SERVER.getServer().getPlayerStateManager();
    }

    private static ServerGroupManager groups() {
        return Voicechat.SERVER.getServer().getGroupManager();
    }

    /** Tell the other servers about the state of one of our players */
    private void publishState(UUID uuid) {
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);
            if (player == null || player instanceof ExternalPlayer || api == null) return;
            PlayerState state = states().getState(uuid);
            if (state == null) return;

            JsonObject json = new JsonObject();
            json.addProperty("disabled", state.isDisabled());
            json.addProperty("disconnected", state.isDisconnected());
            de.maxhenkel.voicechat.voice.server.Group group = state.hasGroup() ? groups().getGroup(state.getGroup()) : null;
            if (group != null) {
                JsonObject groupJson = new JsonObject();
                groupJson.addProperty("id", group.getId().toString());
                groupJson.addProperty("name", group.getName());
                groupJson.addProperty("password", group.getPassword());
                groupJson.addProperty("hidden", group.isHidden());
                groupJson.addProperty("type", group.isOpen() ? "open" : group.isIsolated() ? "isolated" : "normal");
                json.add("group", groupJson);
            }

            String data = json.toString();
            if (!data.equals(player.getBukkitEntity().getData(VoiceChat.DATA_KEY))) {
                player.getBukkitEntity().setData(VoiceChat.DATA_KEY, data);
            }
        });
    }

    @Override
    public void updateState(ExternalPlayer player) {
        VoicechatServerApi api = this.api;
        if (api == null) return; // Not started yet, it looks for the external players then
        UUID uuid = player.getUUID();

        listeners.computeIfAbsent(uuid, key -> {
            PlayerAudioListener listener = api.playerAudioListenerBuilder().setPlayer(uuid).setPacketListener(packet -> forward(uuid, packet)).build();
            api.registerAudioListener(listener);
            return listener;
        });

        String data = player.getBukkitEntity().getData(VoiceChat.DATA_KEY);
        JsonObject json = data == null ? new JsonObject() : JsonParser.parseString(data).getAsJsonObject();
        UUID group = json.has("group") ? getOrCreateGroup(json.getAsJsonObject("group")) : null;

        PlayerState state = states().getState(uuid);
        if (state == null) {
            states().setGroup(player.getBukkitEntity(), group); // Creates it
            state = states().getState(uuid);
        }
        state.setDisabled(json.has("disabled") && json.get("disabled").getAsBoolean());
        state.setDisconnected(!json.has("disconnected") || json.get("disconnected").getAsBoolean());
        state.setGroup(group);
        states().broadcastState(player.getBukkitEntity(), state);
        groups().cleanupGroups();
    }

    private static UUID getOrCreateGroup(JsonObject json) {
        UUID id = UUID.fromString(json.get("id").getAsString());
        if (groups().getGroup(id) == null) {
            Group.Type type = switch (json.get("type").getAsString()) {
                case "open" -> Group.Type.OPEN;
                case "isolated" -> Group.Type.ISOLATED;
                default -> Group.Type.NORMAL;
            };
            // Never persistent: it's a copy that disappears once nobody is in it any more
            groups().addGroup(new de.maxhenkel.voicechat.voice.server.Group(id, json.get("name").getAsString(),
                    json.get("password").isJsonNull() ? null : json.get("password").getAsString(), false, json.get("hidden").getAsBoolean(), type), null);
        }
        return id;
    }

    @Override
    public void removeState(ExternalPlayer player) {
        VoicechatServerApi api = this.api;
        if (api == null) return;
        UUID uuid = player.getUUID();

        PlayerAudioListener listener = listeners.remove(uuid);
        if (listener != null) api.unregisterAudioListener(listener);

        PlayerState state = states().getState(uuid);
        if (state == null) return;
        lastGroups.values().removeIf(last -> System.currentTimeMillis() - last.leftAt > KEEP_GROUP_MS);
        if (state.hasGroup() && groups().getGroup(state.getGroup()) != null) {
            lastGroups.put(uuid, new LastGroup(groups().getGroup(state.getGroup()), System.currentTimeMillis()));
        }
        states().getStates().remove(state);
        states().broadcastRemoveState(player.getBukkitEntity());
        groups().cleanupGroups();
    }

    /** Players who switch to this server stay in their group */
    private void restoreGroup(UUID uuid) {
        LastGroup last = lastGroups.remove(uuid);
        if (last == null || System.currentTimeMillis() - last.leftAt > KEEP_GROUP_MS) return;
        MultiPaper.runSync(() -> {
            ServerPlayer player = MinecraftServer.getServer().getPlayerList().getPlayer(uuid);
            PlayerState state = states().getState(uuid);
            if (player == null || player instanceof ExternalPlayer || state == null || state.hasGroup()) return;
            if (groups().getGroup(last.group.getId()) == null) {
                groups().addGroup(last.group, player.getBukkitEntity());
            } else {
                groups().joinGroup(groups().getGroup(last.group.getId()), player.getBukkitEntity(), last.group.getPassword());
            }
        });
    }

    /** The plugin wants to send this to a player of another server */
    private void forward(UUID receiver, SoundPacket packet) {
        if (!(MinecraftServer.getServer().getPlayerList().getPlayer(receiver) instanceof ExternalPlayer player)) return;
        PlayerState state = states().getState(receiver);
        if (state == null || state.isDisabled() || state.isDisconnected()) return;

        VoiceChatAudioPacket.Type type = VoiceChatAudioPacket.Type.STATIC;
        UUID sender = packet.getSender();
        float distance = 0;
        boolean whispering = false;
        double x = 0, y = 0, z = 0;
        if (packet instanceof EntitySoundPacket entityPacket) {
            type = VoiceChatAudioPacket.Type.ENTITY;
            sender = entityPacket.getEntityUuid();
            distance = entityPacket.getDistance();
            whispering = entityPacket.isWhispering();
        } else if (packet instanceof LocationalSoundPacket locationPacket) {
            type = VoiceChatAudioPacket.Type.LOCATION;
            distance = locationPacket.getDistance();
            x = locationPacket.getPosition().getX();
            y = locationPacket.getPosition().getY();
            z = locationPacket.getPosition().getZ();
        }

        ExternalServerConnection connection = player.externalServerConnection;
        VoiceChatAudioPacket audioPacket = new VoiceChatAudioPacket(type, receiver, packet.getChannelId(), sender, packet.getOpusEncodedData(),
                packet.getSequenceNumber(), packet.getCategory(), distance, whispering, x, y, z);
        VoiceChatAudioPacket lastPacket = lastPackets.get(connection);
        if (lastPacket != null && lastPacket.addReceiver(audioPacket)) return;
        if (connection.sendUnreliable(audioPacket)) {
            lastPackets.put(connection, audioPacket);
        } else {
            lastPackets.remove(connection);
        }
    }

    /** A player of another server is heard by some of ours */
    @Override
    public void receive(VoiceChatAudioPacket packet) {
        VoicechatServerApi api = this.api;
        if (api == null) return;

        for (UUID receiver : packet.receivers) {
            // Only to our own players, otherwise it would be sent back
            if (MinecraftServer.getServer().getPlayerList().getPlayer(receiver) instanceof ExternalPlayer) continue;
            VoicechatConnection connection = api.getConnectionOf(receiver);
            if (connection == null) continue;

            switch (packet.type) {
                case STATIC -> api.sendStaticSoundPacketTo(connection, api.createPacket().staticSoundPacketBuilder()
                        .channelId(packet.channel).sender(packet.sender).opusEncodedData(packet.audio).sequenceNumber(packet.sequenceNumber).category(packet.category).build());
                case ENTITY -> api.sendEntitySoundPacketTo(connection, api.createPacket().entitySoundPacketBuilder()
                        .channelId(packet.channel).sender(packet.sender).opusEncodedData(packet.audio).sequenceNumber(packet.sequenceNumber).category(packet.category)
                        .entityUuid(packet.sender).distance(packet.distance).whispering(packet.whispering).build());
                case LOCATION -> api.sendLocationalSoundPacketTo(connection, api.createPacket().locationalSoundPacketBuilder()
                        .channelId(packet.channel).sender(packet.sender).opusEncodedData(packet.audio).sequenceNumber(packet.sequenceNumber).category(packet.category)
                        .position(api.createPosition(packet.x, packet.y, packet.z)).distance(packet.distance).build());
            }
        }
    }
}
