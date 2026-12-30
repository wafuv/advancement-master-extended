package dev.fieldnotes;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.*;

public class Book {
  // IDs below this boundary are saved advancement rows. The rest are decoded on demand.
  public static final int N = 320000;
  public static final int ACTIONS = 302;
  public static final int TOTAL = N + 60 * 1000000 + (ACTIONS - 60) * 992000;

  public record Entry(
      int number,
      int cat,
      String group,
      String id,
      String title,
      String desc,
      String frame,
      String icon,
      String parent) {}

  public static final int TABS = 20;
  private static final int[] ORIGINAL_TABS = {
    0, 0, 0, 2, 0, 0, 1, 1, 1, 1, 1, 2, 2, 3, 3, 3, 2, 3, 3, 5, 5, 2, 4, 4, 4, 4, 5, 5, 5, 4, 6, 6,
    6, 7, 7, 6, 7, 7, 7, 6, 8, 8, 9, 9, 10, 10, 8, 8, 10, 10, 11, 9, 11, 11, 9, 11, 10, 8, 9, 11,
    12, 13, 13, 13, 12, 13, 12, 13, 12, 12, 14, 14, 14, 14, 14, 15, 15, 15, 15, 15, 16, 16, 16, 16,
    16, 17, 17, 17, 17, 17, 18, 18, 18, 18, 18, 19, 19, 19, 19, 19
  };
  private static final int[] MAP = Arrays.copyOf(ORIGINAL_TABS, ACTIONS);
  static final int[] LEGACY = {13, 13, 1, 0, 2, 16, 14, 13, 3, 18, 12, 19, 18, 19, 7, 5, 15};
  public final int[] originals = new int[TABS];
  public static final Book B = new Book();

  /** Trigger async catalog loading when the title screen opens. */
  public static void initialize() {}

  public String[] names = new String[TABS], icons = new String[TABS];
  public int[] sizes = new int[TABS], counts = new int[TABS];
  public Entry[] nativeRows = new Entry[N];
  public String[] keys = new String[N];
  public Map<String, Integer> lookup = new HashMap<>(460000);
  public String[][] act = new String[ACTIONS][],
      floor = new String[31][],
      prop = new String[32][],
      items = new String[1000][];
  public String[] itemkeys = new String[1000];
  public BitSet done = new BitSet();
  public int total;
  public volatile boolean ready;
  public volatile String error;

  public static String norm(String s) {
    return s.toLowerCase(Locale.ROOT).replace('_', ' ');
  }

  public static String num(int n) {
    return String.format(Locale.US, "%,d", n);
  }

  static String[] read(BufferedReader in) throws IOException {
    return in.readLine().split("\\t", -1);
  }

  private Book() {
    CompletableFuture.runAsync(
        () -> {
          try (var in =
              new BufferedReader(
                  new InputStreamReader(
                      Book.class.getResourceAsStream("/notes.tsv"), StandardCharsets.UTF_8))) {
            String[] oldNames = new String[17];
            for (int j = 0; j < 17; j++) oldNames[j] = read(in)[0];
            names =
                new String[] {
                  "Movement",
                  "Worlds",
                  "Hazards",
                  "Footing",
                  "Ruins",
                  "Trails",
                  "Boosts",
                  "Effects",
                  "Undead",
                  "Ambush",
                  "Beasts",
                  "Raids",
                  "Machines",
                  "Workshop",
                  "Bounties",
                  "Titans",
                  "Breeding",
                  "Feasts",
                  "Village",
                  "Gear"
                };
            icons =
                new String[] {
                  "feather",
                  "compass",
                  "tnt",
                  "slime_block",
                  "ender_eye",
                  "map",
                  "golden_carrot",
                  "potion",
                  "rotten_flesh",
                  "spider_eye",
                  "blaze_rod",
                  "crossbow",
                  "piston",
                  "crafting_table",
                  "iron_sword",
                  "nether_star",
                  "wheat",
                  "pumpkin_pie",
                  "emerald",
                  "fishing_rod"
                };
            for (int j = 0; j < ACTIONS; j++) {
              act[j] = read(in);
              if (j >= ORIGINAL_TABS.length) MAP[j] = Integer.parseInt(act[j][2]);
              sizes[cat(j)] += volume(j);
            }
            for (int j = 0; j < 31; j++) floor[j] = read(in);
            for (int j = 0; j < 32; j++) prop[j] = read(in);
            for (int j = 0; j < 1000; j++) {
              items[j] = read(in);
              itemkeys[j] = norm(items[j][1]);
            }
            Flavor.load(this);
            for (int j = 0; j < N; j++) {
              String[] a = read(in);
              int old = Integer.parseInt(a[0]), c = LEGACY[old];
              sizes[c]++;
              originals[c]++;
              nativeRows[j] =
                  new Entry(j, c, a[1], a[2], a[3].replace(" · ", " — "), a[4], a[5], a[6], a[7]);
              lookup.put(a[2], j);
              keys[j] =
                  norm(
                      names[c]
                          + " "
                          + oldNames[old]
                          + " "
                          + a[3]
                          + " "
                          + a[1]
                          + " "
                          + a[2]
                          + " "
                          + a[4]);
            }
            if (Arrays.stream(sizes).sum() != TOTAL) throw new IOException("Index mismatch");
            ready = true;
          } catch (Throwable t) {
            error = t.toString();
            t.printStackTrace();
          }
        });
  }

  public static int cat(int a) {
    return MAP[a];
  }

  public static int volume(int a) {
    return a < 60 ? 1000000 : 992000;
  }

  public static int start(int a) {
    return N + Math.min(60, a) * 1000000 + Math.max(0, a - 60) * 992000;
  }

  public static int action(int n) {
    return n < N + 60000000 ? (n - N) / 1000000 : 60 + (n - N - 60000000) / 992000;
  }

  public static int category(int n) {
    return n < N ? B.nativeRows[n].cat : cat(action(n));
  }

  public void reset() {
    done.clear();
    Arrays.fill(Flavor.progress, 0);
    Arrays.fill(counts, 0);
    total = 0;
  }

  public void gain(int id) {
    if (!done.get(id)) {
      done.set(id);
      counts[category(id)]++;
      if (id >= N) Flavor.progress[action(id) * Flavor.K + Flavor.kinds[id % 1000]]++;
      total++;
    }
  }

  public String branch(int a, int j) {
    return a < 60 ? items[j][1] : floor[j / 32][1] + " " + prop[j % 32][1];
  }

  public Entry entry(int id) {
    if (id < N) return nativeRows[id];
    int a = action(id), index = id - start(a), j = index / 1000, k = index % 1000;
    String x = items[k][1], base = branch(a, j);
    String goal =
        act[a][0].replace("Get kill credit for ", "Defeat ").replace("Be inside ", "Enter ");
    if (goal.startsWith("Defeat ")) {
      String mob = goal.substring(7);
      goal =
          "Defeat "
              + (mob.equals("Wither") ? "the " : "AEIOU".indexOf(mob.charAt(0)) >= 0 ? "an " : "a ")
              + mob;
    }
    var story = Flavor.story(id, a, j, k);
    boolean pun = Flavor.pun(a, j, k) && !Flavor.special.containsKey(id);
    String title = story.title().replace("~", base).replace("^", pun ? Flavor.aliases[k] : x);
    String desc =
        story.joke()
            + (pun ? " " + Flavor.aside[k] : "")
            + (story.joke().isEmpty() && !pun ? "" : "\n")
            + goal
            + ".\n"
            + (a < 60
                ? "Main hand: " + base
                : "Stand on "
                    + floor[j / 32][0]
                    + ".\nPlace "
                    + prop[j % 32][0]
                    + " one block east at foot level.")
            + "\nOffhand: "
            + x;
    return new Entry(
        id,
        cat(a),
        act[a][1],
        "#" + (id + 1),
        title,
        desc,
        a < 60 ? "task" : "goal",
        items[k][0],
        a < 60 ? "ledger/" : "station/");
  }

  public static final Map<String, ItemStack> cache = new HashMap<>();

  public static ItemStack icon(String id) {
    return cache.computeIfAbsent(
        id,
        x ->
            BuiltInRegistries.ITEM
                .getValue(Identifier.withDefaultNamespace(x))
                .getDefaultInstance());
  }

  public static boolean secret(int n) {
    if (n >= N || B.done.get(n)) return false;
    String k = B.nativeRows[n].id();
    return k.startsWith("finale/")
        || k.startsWith("horizon/") && (k.endsWith("_corner") || k.endsWith("flight_10000"));
  }

  public static class Results {
    Results(List<Entry> rows, boolean earned, Set<Integer> done) {
      natives = new int[rows.size()];
      for (var e : rows) if (!earned || done.contains(e.number())) natives[count++] = e.number();
      nativeCount = count;
    }

    public int[] matches = new int[0];

    public void include(List<Integer> ext) {
      matches = ext.stream().mapToInt(i -> i).toArray();
      count += matches.length;
    }

    public int[] natives;

    Results(int[] ids) {
      natives = ids;
      count = nativeCount = ids.length;
    }

    public int count, nativeCount;

    record Segment(int offset, int first, int[] tail) {}

    public ArrayList<Segment> segs = new ArrayList<>();
    static final int[] ALL = java.util.stream.IntStream.range(0, 1000).toArray();
    boolean wholeRuns;
    // Only blocks involved in a swap need extra storage. Counts and saved IDs never change.
    int[][] swapped;

    boolean plain(int first, int limit) {
      return swapped == null
          || (first >> 10) == ((limit - 1) >> 10) && swapped[first >> 10] == null;
    }

    void put(int i, int id) {
      int page = i >> 10;
      if (swapped[page] == null) {
        int[] ids = new int[1024];
        for (int j = 0; j < 1024 && page * 1024 + j < count; j++) ids[j] = get(page * 1024 + j);
        swapped[page] = ids;
      }
      swapped[page][i & 1023] = id;
    }

    Survival ranked;
    Results fullOrder;
    long[] selected;
    int[] ranks;

    public int get(int i) {
      if (fullOrder != null) {
        int lo = 0, hi = selected.length;
        while (lo + 1 < hi) {
          int mid = (lo + hi) >>> 1;
          if (ranks[mid] <= i) lo = mid;
          else hi = mid;
        }
        return fullOrder.get(
            lo * 64 + Long.numberOfTrailingZeros(Long.expand(1L << (i - ranks[lo]), selected[lo])));
      }
      if (swapped != null && swapped[i >> 10] != null) return swapped[i >> 10][i & 1023];
      if (ranked != null) return ranked.get(i);
      if (i < matches.length) return matches[i];
      i -= matches.length;
      if (i < nativeCount) return natives[i];
      if (wholeRuns) return segs.get((i - nativeCount) / 1000).first + (i - nativeCount) % 1000;
      int l = 0, h = segs.size();
      while (l + 1 < h) {
        int mid = (l + h) / 2;
        if (segs.get(mid).offset <= i) l = mid;
        else h = mid;
      }
      Segment s = segs.get(l);
      return s.first + s.tail[i - s.offset];
    }

    static boolean has(String key, String[] words) {
      for (String w : words) if (!key.contains(w)) return false;
      return true;
    }

    public Results(int c, String query, boolean earned, int family) {
      this(c, query, earned, family, -1);
    }

    public Results(int c, String query, boolean earned, int family, int kind) {
      natives = new int[N + Flavor.special.size()];
      String q = norm(query.trim());
      wholeRuns = q.isEmpty() && !earned && kind < 0;
      if (q.startsWith("#"))
        try {
          int id = Integer.parseInt(q.substring(1)) - 1;
          if (id >= 0 && id < TOTAL && (!earned || B.done.get(id))) {
            natives[0] = id;
            nativeCount = count = 1;
          }
          return;
        } catch (Exception e) {
        }
      String[] words = q.split("[^\\p{L}\\p{N}]+");
      if (c < 0 && q.length() >= 8 && q.indexOf(' ') > 0) {
        for (var kv : Flavor.special.entrySet()) {
          var story = kv.getValue();
          if (norm(story.title()).equals(q)
              || norm(story.joke()).equals(q)
              || norm(story.joke()).equals(q + ".")) {
            if (!earned || B.done.get(kv.getKey())) {
              natives[0] = kv.getKey();
              nativeCount = count = 1;
            }
            return;
          }
        }
        for (int a = 0; a < ACTIONS; a++) {
          var list = Flavor.stories.get(a);
          for (int ix = 0; ix < list.size(); ix++) {
            var joke = norm(list.get(ix).joke());
            if (!joke.equals(q) && !joke.equals(q + ".")) continue;
            for (int j = 0; j < volume(a) / 1000; j++) {
              int first = start(a) + j * 1000;
              int[] found = new int[1000 / list.size() + 1];
              int size = 0;
              for (int k = Math.floorMod(ix - Flavor.phase(a, j, list.size()), list.size());
                  k < 1000;
                  k += list.size()) {
                if (!Flavor.special.containsKey(first + k) && (!earned || B.done.get(first + k)))
                  found[size++] = k;
              }
              if (size > 0) {
                segs.add(new Segment(count, first, Arrays.copyOf(found, size)));
                count += size;
              }
            }
            return;
          }
        }
      }
      if (family < 0)
        for (int i = 0; i < N; i++)
          if ((c < 0 || B.nativeRows[i].cat == c)
              && (!earned || B.done.get(i))
              && (q.isEmpty() || (!secret(i) && has(B.keys[i], words)))) natives[count++] = i;
      if (c == 1 && q.isEmpty() && !earned) {
        int[] sorted = new int[count];
        int idx = 0;
        for (int pass = 0; pass < 2; pass++)
          for (int j = 0; j < count; j++) {
            int id = natives[j];
            String key = B.nativeRows[id].id();
            if ((key.startsWith("finale/") || key.startsWith("horizon/")) == (pass == 0))
              sorted[idx++] = id;
          }
        System.arraycopy(sorted, 0, natives, 0, count);
      }
      if (!q.isEmpty())
        for (int id : Flavor.special.keySet()) {
          if (earned && !B.done.get(id)) continue;
          Entry e = B.entry(id);
          if (has(
              norm(
                  e.title
                      + " "
                      + e.desc
                      + " "
                      + B.names[e.cat]
                      + " "
                      + String.join(" ", B.act[action(id)])),
              words)) natives[count++] = id;
        }
      nativeCount = count;
      if (family == -2) return;
      String[] expanded = B.itemkeys.clone();
      if (!q.isEmpty())
        for (int k = 0; k < 1000; k++)
          if (Flavor.aliases[k] != null)
            expanded[k] += " " + norm(Flavor.aliases[k] + " " + Flavor.aside[k]);
      Map<String, int[]> memo = new HashMap<>();
      for (int a = 0; a < ACTIONS; a++) {
        if ((c != -1 && cat(a) != c) || (family >= 0 && a != family)) continue;
        String base =
            norm(
                B.act[a][0]
                        .replace("Get kill credit for ", "Defeat ")
                        .replace("Be inside ", "Enter ")
                    + " "
                    + String.join(" ", B.act[a])
                    + " "
                    + B.names[cat(a)]);
        var options = Flavor.stories.get(a);
        String[] fragments = new String[options.size()];
        for (int i = 0; i < fragments.length; i++)
          fragments[i] = norm(options.get(i).title() + " " + options.get(i).joke());
        for (int j = 0; j < volume(a) / 1000; j++) {
          int first = start(a) + j * 1000;
          if (earned) {
            int n = B.done.nextSetBit(first);
            if (n < 0 || n >= first + 1000) continue;
          }
          int[] indices = kind < 0 ? ALL : Flavor.pools[kind];
          if (!q.isEmpty()) {
            String b =
                base
                    + " "
                    + norm(
                        B.branch(a, j)
                            + (a >= 60 ? " " + B.floor[j / 32][0] + " " + B.prop[j % 32][0] : ""));
            StringBuilder need = new StringBuilder();
            for (String w : words) if (!b.contains(w)) need.append(w).append(' ');
            if (need.length() != 0) {
              String[] rem = need.toString().split(" ");
              int phase = Flavor.phase(a, j, fragments.length);
              boolean matters = false;
              for (String w : rem) for (String f : fragments) if (f.contains(w)) matters = true;
              if (matters)
                indices =
                    memo.computeIfAbsent(
                        a + "#" + phase + "#" + need,
                        s ->
                            Arrays.stream(ALL)
                                .filter(
                                    k -> {
                                      String phrase = fragments[(phase + k) % fragments.length];
                                      for (String w : rem)
                                        if (!phrase.contains(w) && !expanded[k].contains(w))
                                          return false;
                                      return true;
                                    })
                                .toArray());
              else
                indices =
                    memo.computeIfAbsent(
                        need.toString(),
                        s -> Arrays.stream(ALL).filter(k -> has(expanded[k], rem)).toArray());
            }
            if (need.length() > 0 && indices.length > 0) {
              int act = a, branch = j, rot = Flavor.phase(a, j, fragments.length);
              String[] req = need.toString().split(" ");
              indices =
                  Arrays.stream(indices)
                      .filter(
                          k -> {
                            if (Flavor.pun(act, branch, k)) return true;
                            for (String w : req)
                              if (!B.itemkeys[k].contains(w)
                                  && !fragments[(rot + k) % fragments.length].contains(w))
                                return false;
                            return true;
                          })
                      .toArray();
            }
            if (Flavor.specialRows.get(first / 1000))
              indices =
                  Arrays.stream(indices)
                      .filter(k -> !Flavor.special.containsKey(first + k))
                      .toArray();
          }
          if (earned) indices = Arrays.stream(indices).filter(k -> B.done.get(first + k)).toArray();
          if (indices.length > 0) {
            segs.add(new Segment(count, first, indices));
            count += indices.length;
          }
        }
      }
    }
  }
}
