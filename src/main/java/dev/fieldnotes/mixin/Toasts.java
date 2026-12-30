package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ToastManager.class)
abstract class Toasts {
  @Inject(method = "addToast", at = @At("HEAD"), cancellable = true)
  private void fn$add(Toast t, CallbackInfo ci) {
    if (t instanceof AdvancementToast a) {
      Live.show(a);
      ci.cancel();
    }
  }

  @Inject(method = "extractRenderState", at = @At("TAIL"))
  private void fn$render(GuiGraphicsExtractor g, CallbackInfo ci) {
    Live.draw(g);
  }
}
