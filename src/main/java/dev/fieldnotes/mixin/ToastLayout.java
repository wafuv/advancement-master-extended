package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(AdvancementToast.class)
abstract class ToastLayout {
  @Unique private java.util.List<net.minecraft.util.FormattedCharSequence> fn$lines;

  @Redirect(
      method = "extractRenderState",
      at =
          @At(
              value = "INVOKE",
              target =
                  "Lnet/minecraft/client/gui/Font;split(Lnet/minecraft/network/chat/FormattedText;I)Ljava/util/List;"),
      require = 0)
  private java.util.List<net.minecraft.util.FormattedCharSequence> fn$wrap(
      Font f, net.minecraft.network.chat.FormattedText title, int width) {
    if (fn$lines == null) fn$lines = f.split(title, width);
    return fn$lines;
  }
}
