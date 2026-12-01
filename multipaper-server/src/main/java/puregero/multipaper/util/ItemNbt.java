package puregero.multipaper.util;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.ItemStack;

/**
 * Item (de)serialisation for inter-server sync. Since 1.20.5 items are stored as data components which need the
 * registry access to be encoded, replacing the old ItemStack#save(CompoundTag)/ItemStack.of(CompoundTag).
 */
public final class ItemNbt {
    private ItemNbt() {
    }

    public static Tag save(ItemStack stack) {
        return ItemStack.OPTIONAL_CODEC.encodeStart(MinecraftServer.getServer().registryAccess().createSerializationContext(NbtOps.INSTANCE), stack).getOrThrow();
    }

    public static void save(ItemStack stack, CompoundTag into, String key) {
        into.put(key, save(stack));
    }

    public static ItemStack load(Tag tag) {
        if (tag == null) return ItemStack.EMPTY;
        return ItemStack.OPTIONAL_CODEC.parse(MinecraftServer.getServer().registryAccess().createSerializationContext(NbtOps.INSTANCE), tag).getOrThrow();
    }

    public static CompoundTag wrap(ItemStack stack) {
        CompoundTag tag = new CompoundTag();
        save(stack, tag, "Item");
        return tag;
    }

    public static ItemStack unwrap(CompoundTag tag) {
        return load(tag.get("Item"));
    }
}
