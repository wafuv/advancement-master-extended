package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(Options.class)
abstract class Bindings {
  @Unique
  private static int defaultKey(int index) {
    return switch (index) {
      case 0 -> com.mojang.blaze3d.platform.InputConstants.KEY_PAGEUP;
      case 1 -> com.mojang.blaze3d.platform.InputConstants.KEY_PAGEDOWN;
      default -> com.mojang.blaze3d.platform.InputConstants.UNKNOWN.getValue();
    };
  }

  @Shadow @Final @Mutable public KeyMapping[] keyMappings;

  @Inject(method = "load", at = @At("HEAD"))
  private void fn$keys(CallbackInfo ci) {
    if (Atlas.keys == null) {
      String[] names = {"previous", "next", "in", "out", "fit", "reset", "search", "filter"};
      Atlas.keys = new KeyMapping[names.length];
      for (int i = 0; i < names.length; i++)
        Atlas.keys[i] =
            new KeyMapping("key.fieldnotes." + names[i], defaultKey(i), KeyMapping.Category.MISC);
    }
    if (!java.util.Arrays.asList(keyMappings).contains(Atlas.keys[0])) {
      int n = keyMappings.length;
      keyMappings = java.util.Arrays.copyOf(keyMappings, n + Atlas.keys.length);
      System.arraycopy(Atlas.keys, 0, keyMappings, n, Atlas.keys.length);
    }
  }
}
