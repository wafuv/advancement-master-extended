package dev.fieldnotes;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

final class Flavor {
  static final String[] groups = {
    "Slabs",
    "Stairs",
    "Walls & fences",
    "Doors & switches",
    "Wood & leaves",
    "Glass & lights",
    "Color & cloth",
    "Metals & gems",
    "Stone & earth",
    "Nature",
    "Supplies",
    "Utilities"
  };
  static final int K = groups.length;
  static final int[] kinds = new int[1000], progress = new int[Book.ACTIONS * K];
  static final int[][] pools = new int[K][];
  static final String[] titles = new String[Book.ACTIONS], quips = new String[Book.ACTIONS];

  static int kind(String x) {
    if (x.endsWith("_slab")) return 0;
    if (x.endsWith("_stairs")) return 1;
    if (x.matches(".*(wall|fence|gate|bars)$")) return 2;
    if (x.matches(".*(door|button|plate|lever|rail)$")) return 3;
    if (x.matches(".*(wood|planks|leaves|log|sapling|roots|hyphae|stem|shelf|bamboo|mosaic)$"))
      return 4;
    if (x.matches(
        ".*(glass|pane|torch|lantern|candle|froglight|glowstone|lamp|light|bulb|end_rod)$"))
      return 5;
    if (x.matches(".*(dye|concrete|terracotta|carpet|powder|wool|bed|banner)$")) return 6;
    if (x.matches(
        ".*(gold|iron|copper|emerald|lapis|quartz|diamond|amethyst|netherite|ingot|ore$).*"))
      return 7;
    if (x.matches(
        ".*(stone|bricks?|basalt|granite|tuff|slate|dirt|sand|mud|gravel|clay|obsidian|andesite|diorite|prismarine|moss|soil|debris|dripstone|bedrock|netherrack).*"))
      return 8;
    if (x.matches(
        ".*(grass|flower|tulip|mushroom|seeds|fern|daisy|lily|vine|fungus|nylium|bush|shrub|lichen|leaves|sprout|orchid|petals|blossom|ice|snow|wart|kelp|sculk|cinnabar|sulfur|calcite|soulshale|podzol|propagule|cactus|moss|dripleaf|dandelion|poppy|allium|plant|bluet|litter|purpur).*"))
      return 9;
    if (x.matches(
        ".*(chest|furnace|table|rod|stand|hopper|piston|dispenser|dropper|anvil|barrel|fletching|clock|campfire|frame|rail|observer|comparator|repeater|scaffolding|cauldron|cutter|lectern|jukebox|crafter|smoker|bell|conduit|loom|beacon|grindstone|pot$|hook|anchor|compass|lever|lead|bucket|name_tag|bookshelf|target|sensor|bed|beehive|books?|respawn|redstone|torch|boat|minecart|map|painting|brewing|firework|bottle|arrow|bedrock|cobweb|disc).*"))
      return 11;
    return 10;
  }

  record Story(String title, String joke) {}

  static final List<List<Story>> stories = new ArrayList<>();
  static final BitSet specialRows = new BitSet();
  static final Map<Integer, Story> special = new HashMap<>();
  static String[] aliases = new String[1000], aside = new String[1000];

  static int phase(int a, int j, int n) {
    return Math.floorMod(a * 7919 + j * 17 + (j / 7) * 13 + (j / 31) * 7, n);
  }

  static boolean pun(int a, int j, int k) {
    return aliases[k] != null && Math.floorMod(j * 73 + a * 19 + k * 17, 7) < 4;
  }

  static Story story(int id, int a, int j, int k) {
    Story exact = special.get(id);
    if (exact != null) return exact;
    var list = stories.get(a);
    return list.get((k + phase(a, j, list.size())) % list.size());
  }

  static void load(Book b) throws IOException {
    for (int a = 0; a < Book.ACTIONS; a++) {
      stories.add(new ArrayList<>());
      titles[a] = "";
    }
    try (var r =
        new BufferedReader(
            new InputStreamReader(
                Flavor.class.getResourceAsStream("/jokes.txt"), StandardCharsets.UTF_8))) {
      for (String line; (line = r.readLine()) != null; ) {
        String[] row = line.split("[|]");
        int a = Integer.parseInt(row[0]);
        Story story = new Story(row[1], row[2]);
        if (a >= Book.N) {
          special.put(a, story);
          specialRows.set(a / 1000);
          continue;
        }
        stories.get(a).add(story);
        titles[a] += story.title + " " + story.joke + " ";
      }
    }
    for (int i = 100; i < Book.ACTIONS; i++) {
      titles[i] = b.act[i][1];
      stories.get(i).add(new Story(titles[i] + " · ~ / ^", ""));
    }
    for (int i = 0; i < Book.ACTIONS; i++)
      if (stories.get(i).isEmpty()) throw new IOException("Missing action " + i);
    Map<String, String[]> parts = new HashMap<>();
    try (var r =
        new BufferedReader(
            new InputStreamReader(
                Flavor.class.getResourceAsStream("/props.txt"), StandardCharsets.UTF_8))) {
      for (String line; (line = r.readLine()) != null; ) {
        if (line.isBlank()) continue;
        String[] p = line.split("[|]");
        parts.put(p[0], p);
      }
    }
    for (int i = 0; i < 1000; i++) {
      String key = b.items[i][0],
          label = b.items[i][1],
          tail = key.substring(key.lastIndexOf('_') + 1);
      boolean exact = parts.containsKey(key);
      var row = parts.get(exact ? key : tail);
      if (row == null) continue;
      aliases[i] =
          exact
              ? row[1]
              : label.startsWith("Block of ")
                  ? label.substring(9) + " " + row[1]
                  : label.contains(" ")
                      ? label.substring(0, label.lastIndexOf(' ') + 1) + row[1]
                      : label + " " + row[1];
      aside[i] = row[2];
    }
    for (int i = 0; i < 1000; i++) kinds[i] = kind(b.items[i][0]);
    for (int i = 0; i < K; i++) {
      int k = i;
      pools[i] = java.util.stream.IntStream.range(0, 1000).filter(n -> kinds[n] == k).toArray();
    }
  }
}
