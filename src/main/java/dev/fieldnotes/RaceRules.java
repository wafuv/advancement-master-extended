package dev.fieldnotes;

import java.time.Duration;
import java.util.Locale;

final class RaceRules {
  static final long DURATION = Duration.ofHours(1).toNanos();

  static final int TOTAL = Book.TOTAL;

  static final int HUD_HEIGHT = 41;

  static int barWidth(int width) {
    return Math.min(182, (width - 250) / 2 * 2);
  }

  static int iconOffset(int width) {
    return barWidth(width) / 2 + 12;
  }

  // Keep the full 160px notification column clear, even at the largest GUI scale.
  static int barCenter(int width) {
    int offset = iconOffset(width);
    return Math.clamp(width / 2, 50 + offset, width - 166 - offset - 10);
  }

  static String overallPercent(int score) {
    if (score <= 0) return "0%";
    if (score >= TOTAL) return "100%";
    if (score * 100_000L < TOTAL) return "<0.001%";
    long units = (score * 100_000L + TOTAL / 2) / TOTAL;
    if (units >= 100_000) return ">99.999%";
    return java.math.BigDecimal.valueOf(units, 3).stripTrailingZeros().toPlainString() + "%";
  }

  enum Tier {
    WOOD_I("Wood I", "oak_log", 0),
    WOOD_II("Wood II", "oak_log", 50),
    WOOD_III("Wood III", "oak_log", 100),
    STONE_I("Stone I", "stone", 150),
    STONE_II("Stone II", "stone", 200),
    STONE_III("Stone III", "stone", 250),
    COPPER_I("Copper I", "copper_ingot", 350),
    COPPER_II("Copper II", "copper_ingot", 500),
    COPPER_III("Copper III", "copper_ingot", 750),
    IRON_I("Iron I", "iron_ingot", 1_000),
    IRON_II("Iron II", "iron_ingot", 1_500),
    IRON_III("Iron III", "iron_ingot", 2_000),
    GOLD_I("Gold I", "gold_ingot", 2_500),
    GOLD_II("Gold II", "gold_ingot", 3_000),
    GOLD_III("Gold III", "gold_ingot", 4_000),
    DIAMOND_I("Diamond I", "diamond", 5_000),
    DIAMOND_II("Diamond II", "diamond", 6_500),
    DIAMOND_III("Diamond III", "diamond", 8_000),
    EMERALD_I("Emerald I", "emerald", 10_000),
    EMERALD_II("Emerald II", "emerald", 12_500),
    EMERALD_III("Emerald III", "emerald", 15_000),
    NETHERITE_I("Netherite I", "netherite_ingot", 20_000),
    NETHERITE_II("Netherite II", "netherite_ingot", 30_000),
    NETHERITE_III("Netherite III", "netherite_ingot", 40_000),
    COPPER_BLOCK_I("Copper Block I", "copper_block", 50_000),
    COPPER_BLOCK_II("Copper Block II", "copper_block", 75_000),
    COPPER_BLOCK_III("Copper Block III", "copper_block", 100_000),
    IRON_BLOCK_I("Iron Block I", "iron_block", 150_000),
    IRON_BLOCK_II("Iron Block II", "iron_block", 200_000),
    IRON_BLOCK_III("Iron Block III", "iron_block", 300_000),
    GOLD_BLOCK_I("Gold Block I", "gold_block", 400_000),
    GOLD_BLOCK_II("Gold Block II", "gold_block", 500_000),
    GOLD_BLOCK_III("Gold Block III", "gold_block", 750_000),
    DIAMOND_BLOCK_I("Diamond Block I", "diamond_block", 1_000_000),
    DIAMOND_BLOCK_II("Diamond Block II", "diamond_block", 1_500_000),
    DIAMOND_BLOCK_III("Diamond Block III", "diamond_block", 2_000_000),
    EMERALD_BLOCK_I("Emerald Block I", "emerald_block", 3_000_000),
    EMERALD_BLOCK_II("Emerald Block II", "emerald_block", 4_000_000),
    EMERALD_BLOCK_III("Emerald Block III", "emerald_block", 5_000_000),
    NETHERITE_BLOCK_I("Netherite Block I", "netherite_block", 7_500_000),
    NETHERITE_BLOCK_II("Netherite Block II", "netherite_block", 10_000_000),
    NETHERITE_BLOCK_III("Netherite Block III", "netherite_block", 15_000_000),
    BEACON_I("Beacon I", "beacon", 20_000_000),
    BEACON_II("Beacon II", "beacon", 30_000_000),
    BEACON_III("Beacon III", "beacon", 40_000_000),
    NETHER_STAR_I("Nether Star I", "nether_star", 50_000_000),
    NETHER_STAR_II("Nether Star II", "nether_star", 65_000_000),
    NETHER_STAR_III("Nether Star III", "nether_star", 80_000_000),
    DRAGON_EGG("Dragon Egg", "dragon_egg", TOTAL);
    final String name, item;
    final int threshold;

    Tier(String name, String item, int threshold) {
      this.name = name;
      this.item = item;
      this.threshold = threshold;
    }

    static Tier earned(int score) {
      Tier best = WOOD_I;
      for (Tier t : values()) if (score >= t.threshold) best = t;
      return best;
    }

    Tier next() {
      return this == DRAGON_EGG ? null : values()[ordinal() + 1];
    }

    int goal() {
      Tier target = next();
      return target == null ? TOTAL : target.threshold;
    }

    int pixels(int score, int width) {
      if (score >= goal()) return width;
      if (score <= 0) return 0;
      return Math.clamp(Math.round(score * (double) width / goal()), 1, width - 1);
    }
  }

  static String number(int n) {
    return String.format(Locale.ROOT, "%,d", n);
  }

  long remaining = DURATION;
  private long last;
  private boolean running;

  void update(long now, boolean paused) {
    if (running) remaining = Math.max(0, remaining - Math.max(0, now - last));
    last = now;
    running = !paused;
  }

  int seconds() {
    return (int) Math.ceilDiv(remaining, 1_000_000_000L);
  }
}
