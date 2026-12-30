package dev.fieldnotes;

import java.net.URI;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.ConfirmLinkScreen;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.network.chat.Component;

final class RaceShare extends Screen {
  private final RaceResults results;
  private final String text;
  private final String filename;
  private boolean copied;

  RaceShare(RaceResults results, String text, String filename, boolean copied) {
    super(Component.literal("Share Race Results"));
    this.results = results;
    this.text = text;
    this.copied = copied;
    this.filename = filename;
  }

  private void button(String label, int y, Button.OnPress action) {
    addRenderableWidget(
        Button.builder(Component.literal(label), action)
            .bounds(width / 2 - 100, y, 200, 20)
            .build());
  }

  private void compose(String endpoint) {
    String encoded = URLEncoder.encode(text, StandardCharsets.UTF_8).replace("+", "%20");
    URI link = URI.create(endpoint + encoded);
    minecraft.gui.setScreen(
        new ConfirmLinkScreen(
            approved -> {
              if (approved) com.mojang.blaze3d.Blaze3D.openUri(link);
              minecraft.gui.setScreen(this);
            },
            Component.literal("Open " + link.getHost() + "?"),
            Component.literal("Review your draft and paste the screenshot."),
            link,
            Component.translatable("gui.cancel"),
            true));
  }

  @Override
  protected void init() {
    int y = height / 2 - 26;
    button("Share on X", y, b -> compose("https://twitter.com/intent/tweet?text="));
    button("Share on Bluesky", y + 22, b -> compose("https://bsky.app/intent/compose?text="));
    button("Share on Reddit", y + 44, b -> compose("https://www.reddit.com/submit?title="));
    button(
        "Copy Screenshot",
        y + 66,
        b -> {
          copied = results.copyCard();
          b.setMessage(Component.literal(copied ? "Copied!" : "Retry Copy"));
        });
    if (filename != null)
      button(
          "Open Screenshots Folder",
          y + 88,
          b ->
              com.mojang.blaze3d.Blaze3D.openUri(
                  new java.io.File(minecraft.gameDirectory, "screenshots").toURI()));
    button("Back", y + (filename == null ? 92 : 112), b -> onClose());
  }

  @Override
  public void onClose() {
    minecraft.gui.setScreen(results);
  }

  @Override
  public void extractRenderState(GuiGraphicsExtractor g) {
    super.extractRenderState(g);
    int x = width / 2, y = height / 2;
    g.centeredText(font, title, x, y - 110, 0xffffdd55);
    var lines = font.split(Component.literal(text), Math.min(width - 32, 270));
    int top = y - 77 - lines.size() * 6;
    for (var line : lines) {
      g.centeredText(font, line, x, top, -1);
      top += 12;
    }
    String paste =
        net.minecraft.util.Util.getPlatform() == net.minecraft.util.Util.OS.OSX
            ? "Cmd+V"
            : "Ctrl+V";
    g.centeredText(
        font,
        copied
            ? "Screenshot copied! Paste with " + paste + "."
            : "Copy failed. Go back and save the screenshot.",
        x,
        y - 43,
        copied ? 0xff80ff80 : 0xffff8888);
  }
}
