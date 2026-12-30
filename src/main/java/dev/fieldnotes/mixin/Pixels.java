package dev.fieldnotes.mixin;

@org.spongepowered.asm.mixin.Mixin(net.minecraft.client.renderer.texture.SpriteContents.class)
public interface Pixels extends dev.fieldnotes.ImageAccess {
  @org.spongepowered.asm.mixin.gen.Accessor("originalImage")
  com.mojang.blaze3d.platform.NativeImage fieldnotes$image();
}
