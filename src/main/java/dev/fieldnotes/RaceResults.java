package dev.fieldnotes;

import static dev.fieldnotes.RaceRules.*;

import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.PlayerSkinWidget;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

public final class RaceResults extends Screen {
  private final int score;
  private final Tier tier;
  private final String player;
  private boolean saveRequested, rendered;

  private enum Action {
    SAVE,
    COPY,
    SHARE
  }

  private Action action;
  private RaceClipboard.Card card;
  private boolean saving;
  private Button saveButton, shareButton, copyButton;
  private String filename;
  private Component notice = Component.empty();

  public RaceResults(int points, String name) {
    super(Component.literal("Advancement Race Complete!"));
    score = points;
    tier = Tier.earned(score);
    player = name;
  }

  @Override
  protected void init() {
    int x = width / 2, y = height / 2;
    var skin = new PlayerSkinWidget(64, 98, minecraft.getEntityModels(), minecraft.player::getSkin);
    skin.setPosition(x - 130, y - 78);
    addRenderableWidget(skin);
    shareButton =
        addRenderableWidget(
            Button.builder(Component.literal("Share..."), b -> capture(Action.SHARE))
                .bounds(x - 139, y + 45, 70, 20)
                .tooltip(
                    net.minecraft.client.gui.components.Tooltip.create(
                        Component.literal("Copies the screenshot and opens sharing options.")))
                .build());
    saveButton =
        addRenderableWidget(
            Button.builder(Component.literal("Save Screenshot"), b -> capture(Action.SAVE))
                .bounds(x - 65, y + 45, 100, 20)
                .build());
    copyButton =
        addRenderableWidget(
            Button.builder(Component.literal("Copy Screenshot"), b -> capture(Action.COPY))
                .bounds(x + 39, y + 45, 100, 20)
                .build());
    copyButton.active = saveButton.active = shareButton.active = !saving;
    addRenderableWidget(
        Button.builder(Component.literal("Continue Playing"), b -> onClose())
            .bounds(x - 139, y + 69, 278, 20)
            .build());
    layoutCard();
  }

  private String shareText() {
    return "I hit "
        + tier.name
        + " with "
        + number(score)
        + " advancements in 60 minutes of Minecraft Survival! #AdvancementRace";
  }

  private void capture(Action requested) {
    if (saving) return;
    action = requested;
    card = null;
    notice = Component.empty();
    rendered = false;
    saving = saveRequested = true;
    layoutCard();
  }

  private void layoutCard() {
    for (var child : children()) {
      if (child instanceof Button button) button.setVisible(!saveRequested);
      if (child instanceof PlayerSkinWidget skin) skin.setY(height / 2 - (saveRequested ? 46 : 78));
    }
  }

  @Override
  public void tick() {
    // Wait for a rendered frame without any controls before capturing the card.
    if (!saveRequested || !rendered) return;
    saveRequested = false;
    layoutCard();
    copyButton.active = saveButton.active = shareButton.active = false;
    var mc = minecraft;
    if (action != Action.SAVE) {
      Screenshot.takeScreenshot(
          mc.gameRenderer.mainRenderTarget(),
          image -> {
            net.minecraft.util.Util.ioPool()
                .execute(
                    () -> {
                      RaceClipboard.Card encoded = null;
                      try (image) {
                        encoded =
                            RaceClipboard.encode(
                                image.getWidth(), image.getHeight(), image.getPixels());
                      } catch (java.io.IOException | RuntimeException | LinkageError error) {
                        com.mojang.logging.LogUtils.getLogger()
                            .warn("Could not prepare race screenshot", error);
                      }
                      var ready = encoded;
                      mc.execute(() -> finishCopy(ready));
                    });
          });
      return;
    }
    Screenshot.grab(
        mc.gameDirectory,
        mc.gameRenderer.mainRenderTarget(),
        message ->
            mc.execute(
                () -> {
                  notice = message;
                  saving = false;
                  copyButton.active = saveButton.active = shareButton.active = true;
                  if (message.getContents()
                          instanceof net.minecraft.network.chat.contents.TranslatableContents t
                      && t.getKey().equals("screenshot.success")
                      && t.getArgs()[0] instanceof Component file) filename = file.getString();
                }));
  }

  private void finishCopy(RaceClipboard.Card ready) {
    saving = false;
    copyButton.active = saveButton.active = shareButton.active = true;
    if (minecraft.gui.screen() != this) return;
    card = ready;
    boolean copied = copyCard();
    if (action == Action.SHARE)
      minecraft.gui.setScreen(new RaceShare(this, shareText(), filename, copied));
  }

  boolean copyCard() {
    boolean success = false;
    try {
      success = card != null && RaceClipboard.copy(card);
    } catch (RuntimeException | LinkageError error) {
      com.mojang.logging.LogUtils.getLogger().warn("Could not copy race screenshot", error);
    }
    notice =
        Component.literal(
            success ? "Screenshot copied!" : "Could not copy. Use Save Screenshot instead.");
    return success;
  }

  @Override
  public void onClose() {
    minecraft.gui.setScreen(null);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g) {
    super.extractRenderState(g);
    rendered = true;
    int x = width / 2, y = height / 2 + (saveRequested ? 32 : 0), c = x + 34;
    g.centeredText(font, title, x, y - 101, 0xffffdd55);
    g.centeredText(font, player + " earned", c, y - 78, -1);
    g.centeredText(font, number(score) + " advancements", c, y - 62, 0xff80ff80);
    g.centeredText(font, "in 60 minutes of Survival", c, y - 50, 0xffcccccc);
    g.blitSprite(
        GuiPipeline.TEXTURED,
        Identifier.withDefaultNamespace("advancements/challenge_frame_obtained"),
        c - 13,
        y - 35,
        26,
        26);
    g.fakeItem(Book.icon(tier.item), c - 8, y - 30);
    g.centeredText(font, tier.name, c, y - 5, 0xffffdd55);
    int filled = tier.pixels(score, 182);
    g.blitSprite(
        GuiPipeline.TEXTURED,
        Identifier.withDefaultNamespace("boss_bar/green_background"),
        c - 91,
        y + 10,
        182,
        5);
    if (filled > 0)
      g.blitSprite(
          GuiPipeline.TEXTURED,
          Identifier.withDefaultNamespace("boss_bar/green_progress"),
          182,
          5,
          0,
          0,
          c - 91,
          y + 10,
          filled,
          5);
    Tier next = tier.next();
    String goal =
        next == null
            ? "Highest tier reached!"
            : number(next.threshold - score) + " to " + next.name;
    g.centeredText(font, goal, c, y + 22, -1);
    g.centeredText(
        font, font.plainSubstrByWidth(notice.getString(), width - 16), x, y + 96, 0xffcccccc);
  }
}
