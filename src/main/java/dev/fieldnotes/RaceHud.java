package dev.fieldnotes;

import static dev.fieldnotes.RaceRules.*;

import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.GuiPipeline;
import net.minecraft.resources.Identifier;

final class RaceHud {
  private Tier tier;
  private int score;
  private String total, percent;
  private Identifier background, fill;

  void update(int score) {
    this.score = score;

    Tier rank = Tier.earned(score);
    total = number(score) + " / " + number(rank.goal());
    percent = overallPercent(score);
    if (rank == tier) return;
    tier = rank;
    String color =
        switch (rank.item) {
          case "copper_ingot", "copper_block" -> "red";
          case "stone", "iron_ingot", "iron_block", "nether_star" -> "white";
          case "oak_log", "gold_ingot", "gold_block" -> "yellow";
          case "diamond", "diamond_block", "beacon" -> "blue";
          case "emerald", "emerald_block" -> "green";
          default -> "purple";
        };
    background = Identifier.withDefaultNamespace("boss_bar/" + color + "_background");
    fill = Identifier.withDefaultNamespace("boss_bar/" + color + "_progress");
  }

  void draw(GuiGraphicsExtractor g, Font font) {
    if (tier == null) return;
    int w = g.guiWidth(), x = barCenter(w), width = barWidth(w), left = x - width / 2;
    int room = w - 166 - 40;
    int countX = Math.min(x, w - 166 - Math.min(room, font.width(total)) / 2);
    if (font.width(total) > room) {
      var pose = g.pose();
      pose.pushMatrix();
      pose.translate(countX, 3);
      float scale = (room - 2f) / font.width(total);
      pose.scale(scale, scale);
      g.centeredText(font, total, 0, 0, -1);
      pose.popMatrix();
    } else g.centeredText(font, total, countX, 3, -1);
    g.blitSprite(GuiPipeline.TEXTURED, background, left, 13, width, 5);
    int pixels = tier.pixels(score, width);
    if (pixels > 0) {
      g.blitSprite(GuiPipeline.TEXTURED, fill, width, 5, 0, 0, left, 13, pixels, 5);
    }
    g.centeredText(font, percent, x, 22, 0xffdddddd);
    int offset = iconOffset(w);
    Tier target = tier.next() == null ? tier : tier.next();
    boolean stacked = font.width(total) > width;
    int half = stacked ? 2 : font.width(percent) / 2 + 5;
    int y = stacked ? 13 : 4;
    badge(g, font, x - offset, tier, true, 3, x - half, y);
    badge(g, font, x + offset, target, target == tier, x + half, w - 166, y);
  }

  private static void badge(
      GuiGraphicsExtractor g,
      Font font,
      int x,
      Tier rank,
      boolean earned,
      int left,
      int right,
      int y) {
    g.fakeItem(Book.icon(rank.item), x - 8, y);
    String name = rank.name;
    if (font.width(name) > right - left)
      name = rank == Tier.DRAGON_EGG ? "Max" : name.substring(name.lastIndexOf(' ') + 1);
    int start =
        Math.clamp(x - font.width(name) / 2, left, Math.max(left, right - font.width(name)));
    g.text(font, name, start, y + 18, earned ? 0xffffffff : 0xffcccccc);
  }
}
