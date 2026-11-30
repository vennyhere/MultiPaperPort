import sys; sys.path.insert(0,'tools'); from sub import *
R('M:commands/synchronization/ArgumentTypeInfos.java','BY_CLASS.put(BanListGameProfileArgument.class','BY_CLASS.put(puregero.multipaper.BanListGameProfileArgument.class')
R('M:server/network/ServerConnectionListener.java','    private final java.util.Queue<Connection> pending =','    public final java.util.Queue<Connection> pending = // MultiPaper - make public\n       ')
R('M:server/network/ServerConnectionListener.java','.option(ChannelOption.AUTO_READ, false) // CraftBukkit','.option(ChannelOption.AUTO_READ, true) // CraftBukkit // MultiPaper - set auto read to true')
R('M:network/FriendlyByteBuf.java','''    public @Nullable CompoundTag readNbt() {
        return readNbt(this);
    }''','''    public long maxNbtSize = 2097152L; // MultiPaper

    public @Nullable CompoundTag readNbt() {
        // MultiPaper start - configurable max nbt size
        if (this.maxNbtSize != 2097152L) {
            Tag nbt = readNbt(this, NbtAccounter.create(this.maxNbtSize));
            if (nbt != null && !(nbt instanceof CompoundTag)) {
                throw new DecoderException("Not a compound tag: " + nbt);
            }
            return (CompoundTag) nbt;
        }
        // MultiPaper end - configurable max nbt size
        return readNbt(this);
    }''')
R('P:com/destroystokyo/paper/Metrics.java','new Metrics("Purpur", ','new Metrics("MultiPaper", ')
