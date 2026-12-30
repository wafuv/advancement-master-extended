package dev.fieldnotes;

import dev.fieldnotes.mixin.CreateRaceWorld;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.worldselection.*;
import net.minecraft.network.chat.Component;

public class Race extends Screen {
  private final Screen back;

  public Race(Screen parent) {
    super(Component.literal("Advancement Race"));
    back = parent;
  }

  @Override
  protected void init() {
    int x = width / 2, y = height / 2;
    addRenderableWidget(
        Button.builder(Component.literal("Start Race"), b -> start())
            .bounds(x - 100, y + 6, 200, 20)
            .build());
    addRenderableWidget(
        Button.builder(Component.translatable("gui.back"), b -> onClose())
            .bounds(x - 100, y + 30, 200, 20)
            .build());
  }

  private void start() {
    CreateWorldScreen.openFresh(minecraft, () -> minecraft.gui.setScreen(this));
    if (minecraft.gui.screen() instanceof CreateWorldScreen create) {
      var state = create.getUiState();
      state.setName("Advancement Race");
      state.setGameMode(WorldCreationUiState.SelectedGameMode.SURVIVAL);
      state.setAllowCommands(false);
      RaceRun.request(state.getTargetFolder());
      ((CreateRaceWorld) create).fieldnotes$create();
    }
  }

  @Override
  public void onClose() {
    minecraft.gui.setScreen(back);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g) {
    super.extractRenderState(g);
    int x = width / 2, y = height / 2;
    g.centeredText(font, title, x, y - 52, 0xffffdd55);
    g.centeredText(font, "Earn as many advancements as you can", x, y - 30, -1);
    g.centeredText(font, "in 60 minutes of Survival.", x, y - 18, -1);
  }
}
