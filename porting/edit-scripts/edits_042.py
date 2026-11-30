import sys; sys.path.insert(0,'tools'); from sub import *
A='paper-api/src/main/java/'
R(A+'org/bukkit/Bukkit.java','''    @NotNull
    public static Collection<? extends Player> getOnlinePlayers() {
        return server.getOnlinePlayers();
    }''','''    @NotNull
    public static Collection<? extends Player> getOnlinePlayers() {
        return server.getOnlinePlayers();
    }

    // MultiPaper start
    /**
     * Gets a view of all players connected to this server (excluding players on other MultiPaper servers).
     *
     * @return a view of the players on this server.
     */
    @NotNull
    public static Collection<? extends Player> getLocalOnlinePlayers() {
        return server.getLocalOnlinePlayers();
    }

    /**
     * Gets a view of all players connected to every MultiPaper server in the cluster that this server can see.
     *
     * @return a view of all players including players on other MultiPaper servers.
     */
    @NotNull
    public static Collection<? extends Player> getAllOnlinePlayers() {
        return server.getAllOnlinePlayers();
    }

    /**
     * Gets a multipaper notification manager.
     *
     * @return a multipaper notification manager
     */
    @NotNull
    public static MultiPaperNotificationManager getMultiPaperNotificationManager() {
        return server.getMultiPaperNotificationManager();
    }

    /**
     * Get the MultiPaper name of this server.
     *
     * @return the MultiPaper name of this server
     */
    @NotNull
    public static String getLocalServerName() {
        return server.getLocalServerName();
    }

    /**
     * Gets the multipaper key-value data storage. Accessing this data is
     * asynchronous. This storage medium is hosted on the Master instance.
     *
     * @return the multipaper data storage
     */
    @NotNull
    public static puregero.multipaper.MultiPaperDataStorage getMultiPaperDataStorage() {
        return server.getMultiPaperDataStorage();
    }
    // MultiPaper end''')
R(A+'org/bukkit/Server.java','''    public Collection<? extends Player> getOnlinePlayers();''','''    public Collection<? extends Player> getOnlinePlayers();

    // MultiPaper start
    /**
     * Gets a view of all players connected to this server (excluding players on other MultiPaper servers).
     *
     * @return a view of the players on this server.
     */
    @NotNull
    public Collection<? extends Player> getLocalOnlinePlayers();

    /**
     * Gets a view of all players connected to every MultiPaper server in the cluster that this server can see.
     *
     * @return a view of all players including players on other MultiPaper servers.
     */
    @NotNull
    public Collection<? extends Player> getAllOnlinePlayers();

    /**
     * Gets a multipaper notification manager.
     *
     * @return a multipaper notification manager
     */
    @NotNull
    public MultiPaperNotificationManager getMultiPaperNotificationManager();

    /**
     * Get the MultiPaper name of this server.
     *
     * @return the MultiPaper name of this server
     */
    @NotNull
    public String getLocalServerName();

    /**
     * Gets the multipaper key-value data storage. Accessing this data is
     * asynchronous. This storage medium is hosted on the Master instance.
     *
     * @return the multipaper data storage
     */
    @NotNull
    public puregero.multipaper.MultiPaperDataStorage getMultiPaperDataStorage();
    // MultiPaper end''')
R(A+'org/bukkit/Chunk.java','''    boolean isForceLoaded();''','''    boolean isForceLoaded();

    // MultiPaper start
    /**
     * Returns whether the chunk is running on an external server or not.
     *
     * @return True if the chunk is an external chunk, or false if the chunk
     * is running on this server or if it's unloaded.
     */
    boolean isExternalChunk();

    /**
     * Returns whether the chunk is running on this server or not.
     *
     * @return True if the chunk is a local chunk, or false if the chunk
     * is running on an external server or if it's unloaded.
     */
    boolean isLocalChunk();
    // MultiPaper end''')
R(A+'org/bukkit/World.java','''    public boolean isChunkLoaded(int x, int z);''','''    public boolean isChunkLoaded(int x, int z);

    // MultiPaper start
    /**
     * Returns whether the chunk is running on an external server or not.
     *
     * @param x X-coordinate of the chunk
     * @param z Z-coordinate of the chunk
     * @return True if the chunk is an external chunk, or false if the chunk
     * is running on this server or if it's unloaded.
     */
    public boolean isChunkExternal(int x, int z);

    /**
     * Returns whether the chunk is running on this server or not.
     *
     * @param x X-coordinate of the chunk
     * @param z Z-coordinate of the chunk
     * @return True if the chunk is a local chunk, or false if the chunk
     * is running on an external server or if it's unloaded.
     */
    public boolean isChunkLocal(int x, int z);
    // MultiPaper end''')
R(A+'org/bukkit/Location.java','''    public boolean isWorldLoaded() {''','''    // MultiPaper start
    /**
     * Returns whether the chunk is running on an external server or not.
     *
     * @return True if the chunk is an external chunk, or false if the chunk
     * is running on this server or if it's unloaded.
     */
    public boolean isChunkExternal() {
        return this.getWorld().isChunkExternal(locToBlock(this.x) >> 4, locToBlock(this.z) >> 4);
    }

    /**
     * Returns whether the chunk is running on this server or not.
     *
     * @return True if the chunk is a local chunk, or false if the chunk
     * is running on an external server or if it's unloaded.
     */
    public boolean isChunkLocal() {
        return this.getWorld().isChunkLocal(locToBlock(this.x) >> 4, locToBlock(this.z) >> 4);
    }
    // MultiPaper end

    public boolean isWorldLoaded() {''')
R(A+'org/bukkit/block/Block.java','''    int getBlockPower();''','''    int getBlockPower();

    // MultiPaper start
    /**
     * Returns whether the block is in a chunk that's running on an external
     * server or not.
     *
     * @return True if the block is in an external chunk, or false if the chunk
     * is running on this server or if it's unloaded.
     */
    boolean isInExternalChunk();

    /**
     * Returns whether the block is in a chunk that's running on this server
     * or not.
     *
     * @return True if the block is in a local chunk, or false if the chunk
     * is running on an external server or if it's unloaded.
     */
    boolean isInLocalChunk();
    // MultiPaper end''')
R(A+'org/bukkit/entity/Entity.java','''    public int getEntityId();''','''    public int getEntityId();

    // MultiPaper start
    /**
     * Returns whether the entity is in a chunk that's running on an external
     * server or not.
     *
     * @return True if the entity is in an external chunk.
     */
    public boolean isInExternalChunk();

    /**
     * Returns whether the entity is in a chunk that's running on this server
     * or not.
     *
     * @return True if the entity is in a local chunk.
     */
    public boolean isInLocalChunk();

    /**
     * Sets the entity as fake entity
     * <p>
     * once set external players can't interact or see this entity.
     * <p>
     * Warning: once set this can't be changed.
     *
     * @throws IllegalStateException when online player is passed
     */
    void setFake();

    /**
     * returns whatever the entity is a fake entity
     *
     * @return true if this entity is fake
     */
    boolean isFake();
    // MultiPaper end''')
R(A+'org/bukkit/entity/Player.java','''    default @Nullable Location getRespawnLocation() {''','''    // MultiPaper start
    /**
     * Returns whether the player is on an external server or not.
     *
     * @return True if the player is on an external server.
     */
    public boolean isExternalPlayer();

    /**
     * Returns whether the player is on this server or not.
     *
     * @return True if the player is on this server.
     */
    public boolean isLocalPlayer();

    /**
     * Returns cross-server data that is stored under the specified key. Note
     * that all plugins share the same set of keys. This data is
     * non-persistent, it will be lost when the player disconnects.
     *
     * @param key The key the data is stored under.
     * @return The data stored under the key, or null if the key isn't set.
     */
    @Nullable
    public String getData(String key);

    /**
     * Store cross-server data under the specified key. Note that all plugins
     * share the same set of keys. This data is non-persistent, it will be
     * lost when the player disconnects.
     *
     * @param key The key to store the data under.
     * @param value The data to store under the key.
     */
    public void setData(String key, String value);

    /**
     * Returns cross-server data that is stored under the specified key. Note
     * that all plugins share the same set of keys. This data is persistent,
     * it will be saved even if the player disconnects. This persistent data is
     * saved onto the player's .dat file.
     *
     * @param key The key the data is stored under.
     * @return The data stored under the key, or null if the key isn't set.
     */
    @Nullable
    public String getPersistentData(String key);

    /**
     * Store cross-server data under the specified key. Note that all plugins
     * share the same set of keys. This data is persistent, it will be saved
     * even if the player disconnects. This persistent data is saved onto the
     * player's .dat file.
     *
     * @param key The key to store the data under.
     * @param value The data to store under the key.
     */
    public void setPersistentData(String key, String value);

    /**
     * Says a message (or runs a command) on other server excluding this one.
     *
     * @param msg chat message to say
     */
    public void chatOnOtherServers(@NotNull String msg);

    /**
     * Get the bungeecord name of the server that this player is on.
     *
     * @return The bungeecord name of the server the player is on for external
     *         players, or null for local players.
     */
    @Nullable
    public String getExternalServerName();
    // MultiPaper end

    default @Nullable Location getRespawnLocation() {''')
P=A+'org/bukkit/permissions/PermissibleBase.java'
R(P,'''    private final Map<String, PermissionAttachmentInfo> permissions = new HashMap<String, PermissionAttachmentInfo>();''','''    private final Map<String, PermissionAttachmentInfo> permissions = new HashMap<String, PermissionAttachmentInfo>();
    public volatile boolean dirty = false; // MultiPaper - mark permissions as dirty when modified''')
fp=path(P); s=open(fp,encoding='utf-8',newline='').read()
i=s.index('public synchronized void recalculatePermissions()')
j=s.index('\n    }\n', i)
s=s[:j]+'\n\n        this.dirty = true; // MultiPaper'+s[j:]
open(fp,'w',encoding='utf-8',newline='').write(s)
R(A+'org/bukkit/plugin/java/JavaPluginLoader.java','''        final File parentFile = this.server.getPluginsFolder(); // Paper''','''        final File parentFile = file.getParentFile(); // Paper // MultiPaper - revert to using a plugin jar's parent file for storing data (supports --add-plugin-dir)''')
R(A+'com/destroystokyo/paper/Title.java','''        send(Bukkit.getOnlinePlayers());''','''        send(Bukkit.getAllOnlinePlayers()); // MultiPaper''')
R(A+'com/destroystokyo/paper/event/server/PaperServerListPingEvent.java','''        return Bukkit.getOnlinePlayers().toArray();''','''        return Bukkit.getAllOnlinePlayers().toArray(); // MultiPaper''')
R(A+'org/bukkit/command/Command.java','''        for (Player player : sender.getServer().getOnlinePlayers()) {''','''        for (Player player : sender.getServer().getAllOnlinePlayers()) { // MultiPaper''')
R(A+'org/bukkit/event/player/PlayerChatEvent.java','''        this.recipients = new HashSet<>(player.getServer().getOnlinePlayers());''','''        this.recipients = new HashSet<>(player.getServer().getAllOnlinePlayers()); // MultiPaper''')
fp=path(A+'org/bukkit/event/player/PlayerCommandPreprocessEvent.java'); s=open(fp,encoding='utf-8',newline='').read()
assert s.count('player.getServer().getOnlinePlayers()')==1
s=s.replace('player.getServer().getOnlinePlayers()','player.getServer().getAllOnlinePlayers() /* MultiPaper */')
open(fp,'w',encoding='utf-8',newline='').write(s)
# fix opening a player's inventory (convertSlot in CraftAbstractInventoryView)
R('C:inventory/CraftAbstractInventoryView.java','''        int numInTop = this.getTopInventory().getSize();
        // Index from the top inventory as having slots from [0,size]''','''        int numInTop = this.getTopInventory().getSize();
        // MultiPaper start - Fix opening a player's inventory
        if (this.getType() == InventoryType.PLAYER) {
            numInTop = numInTop / 9 * 9;
        }
        // MultiPaper end
        // Index from the top inventory as having slots from [0,size]''')
