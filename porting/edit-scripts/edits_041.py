import sys; sys.path.insert(0,'tools'); from sub import *
C='C:'
R(C+'block/CraftBlock.java','''    public int getBlockPower() {''','''    // MultiPaper start
    @Override
    public boolean isInExternalChunk() {
        return this.world instanceof net.minecraft.server.level.ServerLevel serverLevel && puregero.multipaper.MultiPaper.isChunkExternal(serverLevel, this.position);
    }

    @Override
    public boolean isInLocalChunk() {
        return !(this.world instanceof net.minecraft.server.level.ServerLevel serverLevel) || puregero.multipaper.MultiPaper.isChunkLocal(serverLevel, this.position);
    }
    // MultiPaper end

    @Override
    public int getBlockPower() {''')
E=C+'entity/CraftEntity.java'
R(E,'''    private final CraftPersistentDataContainer persistentDataContainer = new CraftPersistentDataContainer(CraftEntity.DATA_TYPE_REGISTRY);''','''    private final CraftPersistentDataContainer persistentDataContainer = new puregero.multipaper.MultiPaperDirtyCraftPersistentDataContainer(this, CraftEntity.DATA_TYPE_REGISTRY); // MultiPaper - sync persistent data container''')
R(E,'''    public int getEntityId() {''','''    // MultiPaper start
    @Override
    public boolean isInExternalChunk() {
        return puregero.multipaper.MultiPaper.isChunkExternal(this.entity.level().getChunkIfLoaded(this.entity.blockPosition()));
    }

    @Override
    public boolean isInLocalChunk() {
        return puregero.multipaper.MultiPaper.isChunkLocal(this.entity.level().getChunkIfLoaded(this.entity.blockPosition()));
    }

    @Override
    public void setFake() {
        this.getHandle().setFake();
    }

    @Override
    public boolean isFake() {
        return this.getHandle().isFake();
    }
    // MultiPaper end

    @Override
    public int getEntityId() {''')
R(E,'''        return this.entity.teleport(new TeleportTransition(
            ((CraftWorld) location.getWorld()).getHandle(),''','''        // MultiPaper start - teleport external entities on their server too
        ca.spottedleaf.moonrise.patches.chunk_system.scheduling.NewChunkHolder newChunkHolder = puregero.multipaper.MultiPaper.getChunkHolder(entity);
        if (newChunkHolder != null && newChunkHolder.externalOwner != null && !newChunkHolder.externalOwner.isMe()) {
            newChunkHolder.externalOwner.getConnection().send(new puregero.multipaper.externalserverprotocol.EntityTeleportPacket(entity, location.getX(), location.getY(), location.getZ(), location.getYaw(), location.getPitch()));
        }
        // MultiPaper end
        return this.entity.teleport(new TeleportTransition(
            ((CraftWorld) location.getWorld()).getHandle(),''')
H=C+'entity/CraftHumanEntity.java'
R(H,'''    protected final PermissibleBase perm = new PermissibleBase(this);''','''    public final PermissibleBase perm = new PermissibleBase(this); // MultiPaper - make public''')
R(H,'''    public void setSaturation(float value) {
        this.getHandle().getFoodData().saturationLevel = value;''','''    public void setSaturation(float value) {
        this.getHandle().getFoodData().setSaturation(value); // MultiPaper - sync hunger''')
R(H,'''    public void setFoodLevel(int value) {
        this.getHandle().getFoodData().foodLevel = value;''','''    public void setFoodLevel(int value) {
        this.getHandle().getFoodData().setFoodLevel(value); // MultiPaper - sync hunger''')
R(H,'''    public boolean hasPermission(String name) {
        return this.perm.hasPermission(name);''','''    public boolean hasPermission(String name) {
        return this.perm.hasPermission(name) || (this instanceof CraftPlayer player && Boolean.parseBoolean(player.getData("permission." + name))); // MultiPaper''')
R(H,'''    public boolean hasPermission(Permission perm) {
        return this.perm.hasPermission(perm);''','''    public boolean hasPermission(Permission perm) {
        return this.perm.hasPermission(perm) || (this instanceof CraftPlayer player && Boolean.parseBoolean(player.getData("permission." + perm.getName()))); // MultiPaper''')
P=C+'entity/CraftPlayer.java'
R(P,'''    private boolean hasPlayedBefore = false;''','''    private boolean hasPlayedBefore = false;
    public final java.util.concurrent.ConcurrentHashMap<String, String> data = new java.util.concurrent.ConcurrentHashMap<>(); // MultiPaper
    public final java.util.concurrent.ConcurrentHashMap<String, String> persistentData = new java.util.concurrent.ConcurrentHashMap<>(); // MultiPaper''')
R(P,'''        if (getHandle().connection == null) return null;
        return getHandle().connection.connection.virtualHost;
    }''','''        if (getHandle().connection == null) return null;
        return getHandle().connection.connection.virtualHost;
    }

    // MultiPaper start - players are always ticked on their own server
    @Override
    public boolean isInExternalChunk() {
        return false;
    }

    @Override
    public boolean isInLocalChunk() {
        return false;
    }
    // MultiPaper end''')
fp=path(P); s=open(fp,encoding='utf-8',newline='').read()
a='''                player.connection.send(new ClientboundPlayerInfoUpdatePacket(ClientboundPlayerInfoUpdatePacket.Action.UPDATE_DISPLAY_NAME, getHandle()));
            }
        }
    }'''
b='''                player.connection.send(new ClientboundPlayerInfoUpdatePacket(ClientboundPlayerInfoUpdatePacket.Action.UPDATE_DISPLAY_NAME, this.getHandle()));
            }
        }
    }'''
assert s.count(a)==1 and s.count(b)==1
s=s.replace(a, a[:-6]+'''    puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getHandle(), new puregero.multipaper.externalserverprotocol.PlayerListNameUpdatePacket(this.getHandle())); // MultiPaper
    }''')
s=s.replace(b, b[:-6]+'''    puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getHandle(), new puregero.multipaper.externalserverprotocol.PlayerListNameUpdatePacket(this.getHandle())); // MultiPaper
    }''')
open(fp,'w',encoding='utf-8',newline='').write(s)
R(P,'''    public void saveData() {
''','''    public void saveData() {
        if (puregero.multipaper.MultiPaper.isExternalPlayer(this.getHandle())) return; // MultiPaper
''')
R(P,'''    public Location getBedLocation() {''','''    // MultiPaper start
    @Override
    public boolean isExternalPlayer() {
        return puregero.multipaper.MultiPaper.isExternalPlayer(this);
    }

    @Override
    public boolean isLocalPlayer() {
        return puregero.multipaper.MultiPaper.isRealPlayer(this);
    }

    @Override
    public String getData(String key) {
        return this.data.get(key);
    }

    @Override
    public void setData(String key, String value) {
        if (value != null) {
            this.data.put(key, value);
        } else {
            this.data.remove(key);
        }
        puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getHandle(), new puregero.multipaper.externalserverprotocol.PlayerDataUpdatePacket(this, false, key, value));
    }

    @Override
    public String getPersistentData(String key) {
        return this.persistentData.get(key);
    }

    @Override
    public void setPersistentData(String key, String value) {
        if (value != null) {
            this.persistentData.put(key, value);
        } else {
            this.persistentData.remove(key);
        }
        puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getHandle(), new puregero.multipaper.externalserverprotocol.PlayerDataUpdatePacket(this, true, key, value));
    }

    @Override
    public void chatOnOtherServers(String msg) {
        puregero.multipaper.MultiPaper.broadcastPacketToExternalServers(this.getHandle(), new puregero.multipaper.externalserverprotocol.PlayerSayChatPacket(this.getHandle(), msg));
    }

    @Override
    public String getExternalServerName() {
        return this.getHandle() instanceof puregero.multipaper.ExternalPlayer externalPlayer ? externalPlayer.externalServerConnection.externalServer.getName() : null;
    }
    // MultiPaper end

    @Override
    public Location getBedLocation() {''')
R(P,'''            handle.keepLevel = data.getBooleanOr("keepLevel", false);
        });
    }''','''            handle.keepLevel = data.getBooleanOr("keepLevel", false);
        });
        // MultiPaper start - store persistent data
        input.read("MultiPaperPersistentData", net.minecraft.nbt.CompoundTag.CODEC).ifPresent(tag -> {
            for (String key : tag.keySet()) {
                tag.getString(key).ifPresent(value -> this.persistentData.put(key, value));
            }
        });
        // MultiPaper end
    }''')
R(P,'''        paper.putLong("LastSeen", System.currentTimeMillis());
        // Paper end
    }''','''        paper.putLong("LastSeen", System.currentTimeMillis());
        // Paper end

        // MultiPaper start - store persistent data
        net.minecraft.nbt.CompoundTag multipaperPersistentData = new net.minecraft.nbt.CompoundTag();
        this.persistentData.forEach(multipaperPersistentData::putString);
        output.store("MultiPaperPersistentData", net.minecraft.nbt.CompoundTag.CODEC, multipaperPersistentData);
        // MultiPaper end
    }''')
R(C+'map/CraftMapCanvas.java','''            mapView.worldMap.setColorsDirty(x, y);''','''            this.mapView.worldMap.setColor(x, y, color); // MultiPaper - save this map
            mapView.worldMap.setColorsDirty(x, y);''') or None
