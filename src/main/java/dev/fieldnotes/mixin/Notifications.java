package dev.fieldnotes.mixin;

import dev.fieldnotes.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.*;
import net.minecraft.client.multiplayer.ClientAdvancements;
import net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(ClientAdvancements.class)
abstract class Notifications {
  @Inject(method = "update", at = @At("TAIL"))
  private void fn$update(ClientboundUpdateAdvancementsPacket packet, CallbackInfo ci) {
    Live.receive(packet);
  }
}
