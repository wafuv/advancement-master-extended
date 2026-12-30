package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

import com.mojang.blaze3d.platform.NativeImage;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.item.ItemStackRenderState;
import net.minecraft.client.renderer.texture.*;
import net.minecraft.resources.Identifier;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemDisplayContext;

final class Raster {
  static final Identifier KEY = Identifier.fromNamespaceAndPath("fieldnotes", "canvas");

  static final class Image extends TextureProvider2d {
    final int[] pixels;
    final int w, h;

    Image(int[] px, int w, int h) {
      pixels = px;
      this.w = w;
      this.h = h;
    }

    public TextureContents prepareState(ResourceManager manager, Identifier key) {
      var out = new NativeImage(w, h, false);
      for (int y = 0, i = 0; y < h; y++)
        for (int x = 0; x < w; x++) out.setPixel(x, y, pixels[i++]);
      return new TextureContents(out, null);
    }
  }

  final HashMap<String, int[]> frames = new HashMap<>(), art = new HashMap<>();
  final RandomSource rng = RandomSource.create(101);

  int[] icon(Atlas a, int id) {
    String name =
        id >= N && id < TOTAL
            ? B.items[(id - N) % 1000][0]
            : id >= TOTAL ? a.entry(id).id() : a.entry(id).icon();
    int[] found = art.get(name);
    if (found != null) return found;
    int[] data = new int[256];
    art.put(name, data);
    var mc = Minecraft.getInstance();
    var state = new ItemStackRenderState();
    mc.getItemModelResolver()
        .updateForTopItem(state, a.stack(id), ItemDisplayContext.GUI, mc.level, mc.player, 0);
    var material = state.pickParticleMaterial(rng);
    if (material == null) return data;
    var sprite = material.sprite().contents();
    NativeImage src = ((ImageAccess) (Object) sprite).fieldnotes$image();
    for (int y = 0; y < 16; y++)
      for (int x = 0; x < 16; x++)
        data[y * 16 + x] = src.getPixel(x * sprite.width() / 16, y * sprite.height() / 16);
    return data;
  }

  int[] sample(Atlas a, int id) {
    String name = a.frame(id) + (a.complete(id) ? "_frame_obtained" : "_frame_unobtained");
    String item =
        a.masked(id)
            ? "?"
            : id >= N && id < TOTAL
                ? B.items[(id - N) % 1000][0]
                : id >= TOTAL ? a.entry(id).id() : a.entry(id).icon();
    String cache = name + item;
    var found = art.get(cache);
    if (found != null) return found;
    int[] f =
        frames
            .computeIfAbsent(
                name,
                k -> {
                  var path =
                      Identifier.withDefaultNamespace(
                          "textures/gui/sprites/advancements/" + k + ".png");
                  int[] raw = new int[36 * 36 + 1];
                  try (var stream = Minecraft.getInstance().getResourceManager().open(path);
                      var src = NativeImage.read(stream)) {
                    for (int y = 0; y < 26; y++)
                      for (int x = 0; x < 26; x++)
                        raw[(y + 5) * 36 + x + 5] =
                            src.getPixel(x * src.getWidth() / 26, y * src.getHeight() / 26);
                  } catch (Exception e) {
                    throw new IllegalStateException(e);
                  }
                  return raw;
                })
            .clone();
    if (!a.masked(id)) {
      int[] data = icon(a, id);
      for (int y = 0; y < 16; y++)
        for (int x = 0; x < 16; x++) {
          int color = data[y * 16 + x];
          if ((color >>> 24) > 100) f[(y + 10) * 36 + x + 10] = color;
        }
    } else
      for (int i = 0; i < 15; i++)
        if (i != 11 && i != 12) f[(10 + i) * 36 + (i < 3 ? 16 + i * 2 : i < 7 ? 20 : 18)] = -1;
    int r = 0, g = 0, b = 0, n = 0;
    for (int color : f)
      if ((color >>> 24) > 0) {
        r += color >> 16 & 255;
        g += color >> 8 & 255;
        b += color & 255;
        n++;
      }
    if (n > 0) f[1296] = (n * 255 / 1296 << 24) | (r / n << 16) | (g / n << 8) | b / n;
    art.put(cache, f);
    return f;
  }

  int[] slots[] = new int[2000][];
  final Map<Integer, int[]> nativeCache = new HashMap<>();

  int[] lookup(Atlas a, int id) {
    if (id >= N && id < TOTAL && !a.complete(id)) {
      int k = (id - N) % 1000 + (id < 60320000 ? 0 : 1000);
      if (slots[k] == null) slots[k] = sample(a, id);
      return slots[k];
    }
    var data = nativeCache.get(id);
    if (data == null) {
      data = sample(a, id);
      nativeCache.put(id, data);
    }
    return data;
  }

  int last = -1;
  double ox, oy, step;
  boolean valid = false, registered = false;

  void invalidate() {
    valid = false;
    nativeCache.clear();
  }

  void dispose() {
    if (registered) Minecraft.getInstance().getTextureManager().release(KEY);
    registered = false;
    invalidate();
  }

  // Average every covered cell into its screen pixel when several icons share a pixel.
  // Runs of offhand items repeat every 1,000 IDs, so sum them using a prefix table.
  final long[][] cycle = new long[2][1001];

  static long pack(int c) {
    return ((long) (c >> 16 & 255) << 42) | ((long) (c >> 8 & 255) << 21) | (c & 255);
  }

  long series(Atlas a, int id, int n) {
    if (n == 1) return pack(lookup(a, id)[1296]);
    int kind = id < 60320000 ? 0 : 1;
    long[] prefix = cycle[kind];
    if (prefix[1000] == 0) {
      int base = kind == 0 ? N : 60320000;
      for (int i = 0; i < 1000; i++) {
        int k = Survival.off[i];
        if (slots[kind * 1000 + k] == null) {
          int sampleId = base + k;
          while (a.complete(sampleId) && sampleId + 1000 < (kind == 0 ? 60320000 : TOTAL))
            sampleId += 1000;
          slots[kind * 1000 + k] = sample(a, sampleId);
        }
        prefix[i + 1] = prefix[i] + pack(slots[kind * 1000 + k][1296]);
      }
    }
    int k = Survival.inverse[id % 1000];
    long value = prefix[(k + n) % 1000] - prefix[k] + ((k + n) / 1000) * prefix[1000];
    for (int i = k; i < k + n; i++) {
      int j = id - id % 1000 + Survival.off[i];
      if (a.complete(j))
        value += pack(lookup(a, j)[1296]) - pack(slots[kind * 1000 + j % 1000][1296]);
    }
    return value;
  }

  void subpixel(Atlas a, int[] pixels, int w, int h, double sx, double sy, double p) {
    int[] boundary = new int[w + 1];
    for (int x = 0; x <= w; x++)
      boundary[x] = Math.clamp((int) Math.ceil((x - sx) / p - .5), 0, a.cols);
    int begin = a.treeCount, end = a.results.count;
    long[] sums = new long[w];
    int[] counts = new int[w];
    for (int y = 0; y < h; y++) {
      int r1 = Math.max(0, (int) Math.ceil((y - sy) / p - .5)),
          r2 = Math.min(a.rows, (int) Math.ceil((y + 1 - sy) / p - .5));
      if (r1 >= r2) continue;
      Arrays.fill(sums, 0);
      Arrays.fill(counts, 0);
      for (int r = r1; r < r2; r++) {
        int row = begin + r * a.cols;
        for (int x = 0; x < w; x++) {
          int first = a.boundary(boundary[x], r), limit = a.boundary(boundary[x + 1], r);
          if (first >= limit) continue;
          counts[x] += limit - first;
          int id = a.results.get(first);
          if (id >= N
              && id < TOTAL
              && a.results.ranked != null
              && a.results.plain(first, limit)
              && Survival.inverse[id % 1000] + limit - first <= 1000) {
            sums[x] += series(a, id, limit - first);
          } else
            for (int i = first; i < limit; i++) sums[x] += pack(lookup(a, a.results.get(i))[1296]);
        }
      }
      for (int x = 0; x < w; x++)
        if (counts[x] > 0) {
          long c = sums[x];
          int n = counts[x];
          pixels[y * w + x] =
              0x82000000
                  | (int) ((c >>> 42) / n) << 16
                  | (int) (((c >>> 21) & 2097151) / n) << 8
                  | (int) ((c & 2097151) / n);
        }
    }
  }

  void draw(Atlas a, GuiGraphicsExtractor g, double x, double y, double pitch) {
    var mc = Minecraft.getInstance();
    int scale = mc.getWindow().getGuiScale();
    int w = (g.guiWidth() - 20) * scale, h = (a.bottom - Atlas.TOP) * scale;
    if (!valid || x != ox || y != oy || step != pitch || last != B.total) {
      if (last != B.total) nativeCache.clear();
      ox = x;
      oy = y;
      step = pitch;
      last = B.total;
      int[] pixels = new int[w * h];
      double p = pitch * scale;
      if (p < 1) subpixel(a, pixels, w, h, (x - 10) * scale, (y - Atlas.TOP) * scale, p);
      else {
        if (a.crown != null && p >= 3) {
          double sx = (x - 10) * scale, sy = (y - Atlas.TOP) * scale;
          a.links(
              Math.max(0, (int) (-sx / p)),
              Math.min(a.cols, 1 + (int) ((w - sx) / p)),
              Math.max(0, (int) (-sy / p)),
              Math.min(a.rows, 1 + (int) ((h - sy) / p)),
              (child, parent, row, gold) -> {
                int u = (int) Math.floor(sx + (child + .5) * p),
                    v = (int) Math.floor(sy + row * p),
                    t = (int) Math.floor(sx + (parent + .5) * p);
                int color = gold ? 0xff66d5ff : 0xcce4e4e4;
                if (v >= 0 && v < h)
                  Arrays.fill(
                      pixels,
                      v * w + Math.clamp(Math.min(t, u), 0, w),
                      v * w + Math.clamp(Math.max(t, u) + 1, 0, w),
                      color);
                if (t >= 0 && t < w)
                  for (int j = Math.max(0, v - (int) (p / 2)); j < Math.min(h, v); j++)
                    pixels[j * w + t] = color;
                if (u >= 0 && u < w)
                  for (int j = Math.max(0, v); j < Math.min(h, v + (int) (p / 2) + 1); j++)
                    pixels[j * w + u] = color;
              });
        }
        int[] columns = new int[w], local = new int[w];
        for (int i = 0; i < w; i++) {
          double u = (i + .5 + (10 - x) * scale) / p;
          columns[i] = (int) Math.floor(u);
          local[i] = (int) ((u - columns[i]) * 36);
        }
        for (int j = 0; j < h; j++) {
          double v = (j + .5 + (Atlas.TOP - y) * scale) / p;
          int row = (int) Math.floor(v);
          if (row < 0 || row >= a.rows) continue;
          int ry = (int) ((v - row) * 36) * 36, old = -1;
          int[] src = null;
          for (int i = 0; i < w; i++) {
            int c = columns[i];
            if (c < 0 || c >= a.cols) continue;
            if (c != old) {
              int id = a.gridId(c, row);
              src = id < 0 ? null : lookup(a, id);
              old = c;
            }
            if (src != null) {
              int pixel = src[p <= 1.5 ? 1296 : ry + local[i]];
              if (pixel != 0) pixels[j * w + i] = pixel;
            }
          }
        }
      }
      var tm = mc.getTextureManager();
      if (registered) tm.release(KEY);
      tm.registerProvider(KEY, new Image(pixels, w, h));
      valid = registered = true;
    }
    g.blit(GuiPipeline.TEXTURED, KEY, 10, Atlas.TOP, 0f, 0f, w / scale, h / scale, w, h, w, h);
  }
}
