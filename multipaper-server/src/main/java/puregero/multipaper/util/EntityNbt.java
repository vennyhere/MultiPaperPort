package puregero.multipaper.util;

import com.mojang.logging.LogUtils;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.util.ProblemReporter;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Leashable;
import net.minecraft.world.level.storage.TagValueInput;
import net.minecraft.world.level.storage.TagValueOutput;
import org.slf4j.Logger;

/**
 * Entity NBT helpers. Since 1.21.6 entities are saved through ValueOutput/ValueInput instead of CompoundTags.
 */
public final class EntityNbt {
    private static final Logger LOGGER = LogUtils.getLogger();

    private EntityNbt() {
    }

    /**
     * Equivalent of the old Entity#save(CompoundTag): includes the id, returns an empty tag if the entity shouldn't be saved
     */
    public static CompoundTag save(Entity entity) {
        try (ProblemReporter.ScopedCollector reporter = new ProblemReporter.ScopedCollector(entity.problemPath(), LOGGER)) {
            TagValueOutput output = TagValueOutput.createWithContext(reporter, entity.registryAccess());
            entity.save(output);
            return output.buildResult();
        }
    }

    /**
     * Equivalent of the old Entity#saveWithoutId(CompoundTag)
     */
    public static CompoundTag saveWithoutId(Entity entity) {
        try (ProblemReporter.ScopedCollector reporter = new ProblemReporter.ScopedCollector(entity.problemPath(), LOGGER)) {
            TagValueOutput output = TagValueOutput.createWithContext(reporter, entity.registryAccess());
            entity.saveWithoutId(output);
            return output.buildResult();
        }
    }

    public static void load(Entity entity, CompoundTag tag) {
        try (ProblemReporter.ScopedCollector reporter = new ProblemReporter.ScopedCollector(entity.problemPath(), LOGGER)) {
            entity.load(TagValueInput.create(reporter, entity.registryAccess(), tag));
        }
    }

    /**
     * Replacement for Mob#restoreLeashFromSave, leashes are now restored from the Leashable leash data
     */
    public static void restoreLeash(Entity entity) {
        if (entity instanceof Leashable leashable && leashable.getLeashData() != null) {
            Leashable.restoreLeashFromSave((Entity & Leashable) entity, leashable.getLeashData());
        }
    }
}
