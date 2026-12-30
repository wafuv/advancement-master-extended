package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

import java.io.*;
import java.util.*;

final class Survival {
  static final int[] scores = new int[420680], off = new int[1000], inverse = new int[1000];

  static {
    try (var in =
        new DataInputStream(
            new BufferedInputStream(Survival.class.getResourceAsStream("/ranks.bin")))) {
      for (int i = 0; i < scores.length; i++) scores[i] = in.readUnsignedShort();
    } catch (IOException ex) {
      throw new IllegalStateException(ex);
    }
    long[] keys = new long[1000];
    for (int k = 0; k < 1000; k++) keys[k] = key(scores[419680 + k], k);
    Arrays.sort(keys);
    for (int k = 0; k < 1000; k++) {
      off[k] = (int) keys[k];
      inverse[off[k]] = k;
    }
  }

  // ranks.bin ends with the original 40 station grids, then the 1,000 offhands.
  // Reuse the matching floor/prop difficulty of a similar legacy action.
  static int rowScore(int id) {
    int a = action(id);
    if (a < 100) return scores[N + (id - N) / 1000];
    int template = switch (cat(a)) {
      case 14 -> 70;
      case 16 -> 80;
      case 17 -> 85;
      default -> 60;
    };
    return scores[N + (start(template) - N + id - start(a)) / 1000];
  }

  static long key(int score, int id) {
    return ((long) score << 32) | (id & 0xffffffffL);
  }

  final int[] nativeIds, position = new int[N + (TOTAL - N) / 1000], chunks;
  final int initial;
  final Map<Integer, Integer> moved = new HashMap<>();
  final Results result;

  Survival(Results r) {
    result = r;
    int count = r.nativeCount;
    initial = count % 1000;
    long[] order = new long[count];
    for (int i = 0; i < count; i++) {
      int id = r.natives[i];
      order[i] = key(scores[id], id);
    }
    Arrays.sort(order);
    nativeIds = new int[count];
    for (int i = 0; i < count; i++) nativeIds[i] = (int) order[i];
    for (int i = 0; i < initial; i++) position[nativeIds[i]] = i;
    long[] mixed = new long[r.count / 1000];
    int at = 0;
    for (int j = initial; j < count; j += 1000) mixed[at++] = key(scores[nativeIds[j + 499]], j);
    for (var seg : r.segs) {
      int first = seg.first();
      mixed[at++] = key(rowScore(first) + 7 * 128, first);
    }
    Arrays.sort(mixed);
    chunks = new int[mixed.length];
    for (int i = 0; i < mixed.length; i++) {
      int p = initial + 1000 * i, base = chunks[i] = (int) mixed[i];
      if (base < N) {
        for (int j = 0; j < 1000; j++) position[nativeIds[base + j]] = p + j;
      } else position[N + (base - N) / 1000] = p;
    }
    r.swapped = new int[(r.count + 1023) / 1024][];
    r.ranked = this;
  }

  int get(int i) {
    if (i < initial) return nativeIds[i];
    int k = i - initial, b = chunks[k / 1000], j = k % 1000;
    return b < N ? nativeIds[b + j] : b + off[j];
  }

  int pos(int id) {
    Integer p = moved.get(id);
    if (p != null) return p;
    return id < N ? position[id] : position[N + (id - N) / 1000] + inverse[id % 1000];
  }

  void place(int id, int dst) {
    int src = pos(id), old = result.get(dst);
    if (src == dst) return;
    if (result.get(src) != id) throw new IllegalStateException("Order mismatch");
    result.put(src, old);
    result.put(dst, id);
    moved.put(old, src);
    moved.put(id, dst);
  }

  // Round-robin common icons in small difficulty windows. Limit repeated jokes/items.
  void opening(BitSet reserved, Set<Integer> pinned) {
    ArrayList<Integer> candidates = new ArrayList<>();
    for (int i = 0; i < Math.min(2600, nativeIds.length); i++)
      if (!pinned.contains(nativeIds[i])) candidates.add(nativeIds[i]);
    int runs = 0;
    for (int b : chunks)
      if (b >= N) {
        if (++runs > 135) break;
        for (int j = 0; j < 410; j++) candidates.add(b + off[j]);
      }
    var rng = new Random(421);
    long[] order = new long[candidates.size()];
    int k = 0;
    for (int id : candidates) {
      int score =
          id < N ? scores[id] : rowScore(id) + scores[419680 + id % 1000] / 3 + 1280;
      order[k++] = key(score + rng.nextInt(384), id);
    }
    Arrays.sort(order);
    Map<String, Integer> last = new HashMap<>();
    Set<Integer> seen = new HashSet<>();
    int dst = 0;
    for (int gap : new int[] {120, 48, 18, 6, 0}) {
      for (long v : order) {
        dst = reserved.nextClearBit(dst);
        if (dst >= 768) return;
        int id = (int) v;
        if (seen.contains(id)) continue;
        String icon = id < N ? B.nativeRows[id].icon() : B.items[id % 1000][0];
        if (dst - last.getOrDefault(icon, -100) < gap) continue;
        last.put(icon, dst);
        seen.add(id);
        place(id, dst++);
      }
    }
  }
}
