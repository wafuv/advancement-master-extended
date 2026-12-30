package dev.fieldnotes;

import java.util.*;

// Compact row geometry. Every occupied slot has a rank in the existing Results order.
final class Crown {
  static final int MAX_BANDS = 21;
  final int height, cols, seed;
  final Layer[] rows;

  static int hash(int x) {
    x ^= x >>> 16;
    x *= 0x7feb352d;
    x ^= x >>> 15;
    x *= 0x846ca68b;
    return x ^ (x >>> 16);
  }

  static final int[] masks = new int[256];

  static {
    for (int i = 0; i < masks.length; i++) {
      int h = hash(i + 51);
      masks[i] = 65535 ^ (1 << (1 + (h & 7))) ^ (1 << (9 + ((h >>> 8) & 7) % 6));
    }
  }

  static final class Layer {
    final int[] x = new int[MAX_BANDS], end = new int[MAX_BANDS], base = new int[MAX_BANDS + 1];
    int bands, first, limit, salt, shift;

    int mask(int block) {
      return masks[hash(salt + block) & 255];
    }

    int rank(int u) {
      return (u >> 4) * 14 + Integer.bitCount(mask(u >> 4) & ((1 << (u & 15)) - 1));
    }

    int select(int i) {
      return i / 14 * 16
          + Integer.numberOfTrailingZeros(Integer.expand(1 << (i % 14), mask(i / 14)));
    }

    void add(int start, int n) {
      if (n <= 0) return;
      x[bands] = start;
      end[bands] = start + select(n - 1) + 1;
      base[bands] = limit;
      limit += n;
      base[++bands] = limit;
    }

    int band(int u) {
      int lo = 0, hi = bands;
      while (lo < hi) {
        int j = (lo + hi) >>> 1;
        if (end[j] <= u) lo = j + 1;
        else hi = j;
      }
      return lo;
    }

    int before(int col) {
      int u = col - shift;
      if (u <= x[0]) return first;
      if (u >= end[bands - 1]) return limit;
      int b = band(u);
      return base[b] + (u <= x[b] ? 0 : rank(u - x[b]));
    }

    int index(int col) {
      int u = col - shift;
      if (u < x[0] || u >= end[bands - 1]) return -1;
      int b = band(u), v = u - x[b];
      if (v < 0 || ((mask(v >> 4) >> (v & 15)) & 1) == 0) return -1;
      return base[b] + rank(v);
    }

    int col(int i) {
      int b = 0;
      while (i >= base[b + 1]) b++;
      return x[b] + shift + select(i - base[b]);
    }

    int nearest(int col) {
      int i = before(col);
      if (i == first) return this.col(first);
      if (i >= limit) return this.col(limit - 1);
      int l = this.col(i - 1), r = this.col(i);
      return col - l < r - col ? l : r;
    }
  }

  Crown(int n, int cat) {
    seed = hash(137 + cat);
    // Preserve the original All view and compact filtered layouts.
    boolean fan = cat >= 0 && n >= 100000;
    int style = fan ? cat % 5 : 0;
    int bands = fan ? 13 + 2 * ((cat / 5 + style * 3) % 5) : 13;
    int middle = bands / 2;
    height = (int) Math.sqrt(n * .99);
    rows = new Layer[height];
    double phase = (seed & 1023) * .00614;
    double[] spine = new double[height], extent = new double[height];
    double[][] weight = new double[height][bands];
    double sum = 0;
    int[] lead = {1, 5, 10, 13, 15, 16, 17, 17, 18, 19, 21, 20, 22, 23, 23, 25};
    int fixed = Arrays.stream(lead).sum();
    for (int r = lead.length; r < height; r++) {
      double t = (double) r / height;
      double spread = Math.pow(Math.min(1, t / .69), .84);
      double wave =
          .06 * Math.sin(19 * t + phase)
              + .034 * Math.sin(53 * t)
              + .015 * Math.sin(149 * t + phase)
              + .006 * Math.sin(349 * t);
      extent[r] = spread * (1 + wave);
      spine[r] = spread * (.036 * Math.sin(t * 11 + phase) + .014 * Math.sin(t * 47));
      // The upper half keeps the old continuous trunk. Separate the outer twigs
      // first, then let the tips fork, taper and drift independently.
      double low = Math.clamp((t - .48) / .30, 0, 1);
      low = low * low * (3 - 2 * low);
      if (fan) {
        extent[r] = spread * (1 + wave * (.45 + .36 * low));
        spine[r] *= .52 + .28 * low;
      }
      for (int b = 0; b < bands; b++) {
        double q = (b - middle) * 6. / middle;
        double tip = b == 6 ? 1.04 : .93 - .029 * Math.abs(q) + .085 * Math.sin(2.52 * b + phase);
        double taper = Math.clamp((tip - t) / .172, 0, 1);
        double split = Math.clamp((t - .12) / .42, 0, 1);
        double fill =
            1
                - split
                    * (.085
                        + .065 * Math.sin(32 * t + b * 2.8)
                        + .043 * Math.cos(78 * t + phase + b));
        if (fan) {
          double reach = Math.abs(q) / 6.;
          double offset = (hash(seed + b * 479) & 255) / 255. - .5;
          double ripple = Math.sin((1.45 + style * .26) * b + phase);
          tip =
              b == middle
                  ? 1.04
                  : Math.min(.987, .954 - .155 * reach + .056 * ripple + .086 * offset);
          taper = Math.clamp((tip - t) / (.146 + .012 * style), 0, 1);
          double splitAt = .55 - .095 * reach + .045 * Math.sin(b + phase);
          double fork = Math.clamp((t - splitAt) / .23, 0, 1);
          double spacing =
              switch (style) {
                case 0 -> .22 + .13 * Math.sin(22 * t + phase + b * 1.8);
                case 1 -> (b % 2 == 0 ? .11 : .36) + .06 * Math.cos(34 * t + b);
                case 2 -> .26 + .14 * Math.cos(29 * t + phase + b * .72);
                case 3 -> (b % 3 == 0 ? .41 : .15) + .075 * Math.sin(39 * t + b * .4);
                default -> .24 + .12 * Math.sin(42 * t + b + phase);
              };
          fill = 1 - .038 * split - fork * spacing;
        }
        weight[r][b] = extent[r] * fill * Math.pow(taper, .6) / bands;
        sum += weight[r][b];
      }
    }
    double scale = (n - fixed) / sum, carry = 0;
    // Ease into the full slope without a sudden shelf at the end of the starter rows.
    for (int r = lead.length; r < height * .12; r++) {
      double f =
          1
              - Math.exp(-(r - lead.length) / 85.)
                  * Math.clamp((height * .12 - r) / (height * .06), 0, 1);
      double ratio = f + (1 - f) * 26 / (scale * extent[r]);
      spine[r] *= ratio;
      for (int b = 0; b < bands; b++) {
        sum += weight[r][b] * (ratio - 1);
        weight[r][b] *= ratio;
      }
    }
    scale = (n - fixed) / sum;
    int pos = 0, rad = 0;
    for (int r = 0; r < height; r++) {
      Layer a = rows[r] = new Layer();
      a.salt = hash(seed + r);
      a.first = a.limit = pos;
      if (r < lead.length) {
        a.add(0, lead[r]);
        a.shift = -a.end[0] / 2;
      } else {
        double w = scale * extent[r] * 16 / 14;
        int center = (int) Math.round(spine[r] * scale);
        if ((double) r / height < .12) {
          for (double v : weight[r]) carry += v * scale;
          int k = (int) carry;
          carry -= k;
          a.add(0, k);
          a.shift = center - a.end[0] / 2;
        } else {
          for (int b = 0; b < bands; b++) {
            carry += weight[r][b] * scale;
            int k = (int) carry;
            carry -= k;
            if (r == height - 1 && b >= middle) k = n - a.limit;
            if (k == 0) continue;
            int left =
                center
                    + (int) Math.round(w * ((b - middle) / (double) bands))
                    - a.select(k - 1) / 2;
            if (fan) {
              double f = Math.clamp(((double) r / height - .53) * 4, 0, 1);
              double sway = Math.sin((14 + style * 4) * (double) r / height + phase + b * .77);
              left += (int) Math.round(f * w / bands * .20 * sway);
            }
            if (a.bands > 0) left = Math.max(left, a.end[a.bands - 1]);
            a.add(left, k);
          }
        }
      }
      if (a.bands == 0) throw new IllegalStateException("Empty tree row " + r);
      pos = a.limit;
      rad = Math.max(rad, Math.max(a.end[a.bands - 1] + a.shift, -a.x[0] - a.shift));
    }
    cols = rad * 2;
    for (Layer a : rows) a.shift += rad;
    if (pos != n) throw new IllegalStateException("Tree size " + pos);
  }

  // Neighbouring children can share a spur. A second link occasionally joins two spurs.
  int parent(int col, int row) {
    int h = hash(seed + row * 12347), x = col + (h & 3), size = 2 + ((h >>> 8) & 1);
    int anchor = x - x % size + size / 2 - (h & 3);
    int t = hash(h + anchor);
    int target = (t & 7) < 3 ? col : anchor + ((t >>> 5) % 3) - 1;
    return rows[row - 1].nearest(target);
  }
}
