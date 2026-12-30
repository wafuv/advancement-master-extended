package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(Minecraft.class)
abstract class ClientTick {
  @Inject(method = "tick", at = @At("TAIL"))
  private void fn$tick(CallbackInfo ci) {
    Live.tick();
  }
}
