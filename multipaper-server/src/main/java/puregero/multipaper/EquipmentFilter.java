package puregero.multipaper;

import net.minecraft.world.entity.EntityEquipment;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

import java.util.AbstractList;

/**
 * Since 1.21.5 a player's armor and offhand are stored in EntityEquipment instead of Inventory lists. This exposes
 * them as the "armor" (feet, legs, chest, head) and "offhand" components that MultiPaper syncs between servers,
 * keeping the 1.20 slot layout so the sync protocol is unchanged.
 */
public class EquipmentFilter {
    public static final EquipmentSlot[] ARMOR_SLOTS = {EquipmentSlot.FEET, EquipmentSlot.LEGS, EquipmentSlot.CHEST, EquipmentSlot.HEAD};
    public static final EquipmentSlot[] OFFHAND_SLOTS = {EquipmentSlot.OFFHAND};

    public final NonNullListFilter<ItemStack> armor;
    public final NonNullListFilter<ItemStack> offhand;

    public EquipmentFilter(Player player, EntityEquipment equipment) {
        this.armor = NonNullListFilter.ofView(new EquipmentView(equipment, ARMOR_SLOTS), player, "armor");
        this.offhand = NonNullListFilter.ofView(new EquipmentView(equipment, OFFHAND_SLOTS), player, "offhand");
    }

    /**
     * Called by EntityEquipment#set before the item is stored
     */
    public void onSet(EquipmentSlot slot, ItemStack stack) {
        for (int i = 0; i < ARMOR_SLOTS.length; i++) {
            if (ARMOR_SLOTS[i] == slot) {
                stack.listeningComponent = armor;
                armor.markDirty(i);
                return;
            }
        }
        if (slot == EquipmentSlot.OFFHAND) {
            stack.listeningComponent = offhand;
            offhand.markDirty(0);
        }
    }

    private static class EquipmentView extends AbstractList<ItemStack> {
        private final EntityEquipment equipment;
        private final EquipmentSlot[] slots;

        private EquipmentView(EntityEquipment equipment, EquipmentSlot[] slots) {
            this.equipment = equipment;
            this.slots = slots;
        }

        @Override
        public ItemStack get(int index) {
            return equipment.get(slots[index]);
        }

        @Override
        public ItemStack set(int index, ItemStack element) {
            return equipment.set(slots[index], element);
        }

        @Override
        public int size() {
            return slots.length;
        }
    }
}
