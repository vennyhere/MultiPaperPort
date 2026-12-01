package puregero.multipaper;

/**
 * Notified when an ItemStack held in a synced player inventory is modified in place.
 */
public interface MultiPaperItemListener {
    /**
     * @return true if the modification should be recorded (ie it isn't caused by an incoming sync)
     */
    boolean markDirty();
}
