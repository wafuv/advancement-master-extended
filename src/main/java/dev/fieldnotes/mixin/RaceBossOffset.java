package dev.fieldnotes.mixin;

import dev.fieldnotes.RaceRun;
import net.minecraft.client.gui.components.BossHealthOverlay;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.Constant;
import org.spongepowered.asm.mixin.injection.ModifyConstant;

@Mixin(BossHealthOverlay.class)
abstract class RaceBossOffset {
  @ModifyConstant(
      method = "extractRenderState",
      constant = @Constant(intValue = 12, ordinal = 0),
      require = 0)
  private int fn$bossStart(int top) {
    return top + RaceRun.bossOffset();
  }
}
