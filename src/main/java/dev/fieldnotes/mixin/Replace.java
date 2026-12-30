package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import net.minecraft.client.gui.screens.advancements.AdvancementsScreen;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(Gui.class)
abstract class Replace {
  @ModifyVariable(method = "setScreen", at = @At("HEAD"), argsOnly = true)
  private Screen fn$replace(Screen s) {
    if (s instanceof AdvancementsScreen && !(Minecraft.getInstance().gui.screen() instanceof Atlas))
      return new Atlas(Minecraft.getInstance().gui.screen());
    return s;
  }
}
