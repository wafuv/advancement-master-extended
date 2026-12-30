package smoke;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.gui.screens.worldselection.CreateWorldScreen;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.block.Blocks;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(Minecraft.class)
abstract class Probe {
  private int stage, ticks;
  private String lastScreen;

  @Inject(method = "tick", at = @At("TAIL"))
  private void smokeTick(CallbackInfo ci) throws Exception {
    Minecraft mc = Minecraft.getInstance();
    var screen = mc.gui.screen();
    String name = screen == null ? "game" : screen.getClass().getSimpleName();
    if (!name.equals(lastScreen)) {
      System.out.println("PROBE screen " + name);
      lastScreen = name;
    }
    if (stage == 0 && screen instanceof TitleScreen && ++ticks > 60) {
      stage++;
      CreateWorldScreen.openFresh(mc, () -> mc.gui.setScreen(screen));
    } else if (stage == 1 && screen instanceof CreateWorldScreen world) {
      stage++;
      ticks = 0;
      var method = CreateWorldScreen.class.getDeclaredMethod("onCreate");
      method.setAccessible(true);
      method.invoke(world);
    } else if (stage == 2 && mc.player != null && screen == null) {
      var server = mc.getSingleplayerServer();
      var uuid = mc.player.getUUID();
      int t = ++ticks;
      if (Boolean.getBoolean("record") && t < 80) {
        mc.player.setYRot(-t * 0.9f);
        mc.player.setXRot(8);
      } else if (Boolean.getBoolean("record") && t >= 255) {
        float f = Math.min(1f, (t - 255) / 35f);
        mc.player.setXRot(8 + 43 * f);
        mc.player.setYRot(-71 - 19 * f);
      }
      if (t == 90 || t == 190) mc.options.keyUse.setDown(true);
      if (t == 142 || t == 242) mc.options.keyUse.setDown(false);
      if (t == 80 || t == 180 || t == 280) {
        server.execute(() -> {
          var p = server.getPlayerList().getPlayer(uuid);
          var board = server.getScoreboard();
          var objective = board.getObjective("fn.w8261");
          if (objective == null) throw new IllegalStateException("Missing apple objective");
          var score = board.getPlayerScoreInfo(p, objective);
          int count = score == null ? 0 : score.value();
          System.out.println("PROBE apple station count " + count + " at " + t);
          System.out.println("PROBE player=" + p.position() + " grounded=" + p.onGround()
              + " main=" + p.getMainHandItem() + " off=" + p.getOffhandItem()
              + " food=" + p.getFoodData().getFoodLevel()
              + " floor=" + p.level().getBlockState(p.blockPosition().below())
              + " east=" + p.level().getBlockState(p.blockPosition().east()));
          if (t == 280) return;
          var pos = p.blockPosition();
          p.level().setBlockAndUpdate(pos.below(), Blocks.STONE.defaultBlockState());
          p.level().setBlockAndUpdate(pos.east(), Blocks.CRAFTING_TABLE.defaultBlockState());
          p.setItemInHand(InteractionHand.OFF_HAND, Items.DIAMOND.getDefaultInstance());
          p.setItemInHand(InteractionHand.MAIN_HAND, Items.APPLE.getDefaultInstance());
          p.getFoodData().setFoodLevel(8);
          p.teleportTo(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
        });
      }
      if (t == 300) {
        stage++;
        if (Boolean.getBoolean("testMod")) {
          driver.ModCheck.open(mc);
        }
      }
    } else if (stage == 3 && Boolean.getBoolean("record") && ticks < 480) {
      if (++ticks >= 325 && ticks <= 435) screen.mouseScrolled(360, 260, 0, -.34);
    } else if (stage == 3 && ++ticks > 380) {
      System.out.println("PROBE completed");
      mc.stop();
      stage++;
    }
  }
}
