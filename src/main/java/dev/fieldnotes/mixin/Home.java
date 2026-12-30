package dev.fieldnotes.mixin;

import dev.fieldnotes.Race;
import net.minecraft.client.gui.components.*;
import net.minecraft.client.gui.screens.*;
import net.minecraft.network.chat.Component;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(TitleScreen.class)
abstract class Home extends Screen {
  protected Home(Component title) {
    super(title);
  }

  @Inject(method = "init", at = @At("TAIL"))
  private void fn$home(CallbackInfo ci) {
    if (minecraft.isDemo()) return;
    int top = height / 4 + 48;
    int pitch = height < 260 ? 22 : 24;
    int start = Math.min(top - 10, height - 44 - 5 * pitch);
    // Keep the loader's Mods and Realms buttons together on the third row.
    for (var child : children()) {
      if (child instanceof AbstractWidget w
          && w.getHeight() == 20
          && Math.abs(w.getX() + w.getWidth() / 2 - width / 2) <= 120) {
        int dy = w.getY() - top;
        if (dy >= 0 && dy <= 96 && dy % 24 == 0) {
          int row = dy / 24;
          w.setY(start + (row >= 3 ? row + 1 : row) * pitch);
        }
      }
    }
    addRenderableWidget(
        Button.builder(
                Component.literal("Advancement Race"), b -> minecraft.gui.setScreen(new Race(this)))
            .bounds(width / 2 - 100, start + pitch * 3, 200, 20)
            .build());
  }
}
