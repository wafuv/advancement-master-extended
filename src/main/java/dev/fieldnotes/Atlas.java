package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

import com.mojang.blaze3d.platform.cursor.CursorTypes;
import dev.fieldnotes.AtlasLayout.Control;
import java.util.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.*;
import net.minecraft.client.gui.screens.*;
import net.minecraft.client.input.*;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;

public class Atlas extends Screen {
  final VanillaTabs vanillaTabs = new VanillaTabs();

  boolean full() {
    return cat == -1 && !earned && query.isBlank();
  }

  boolean masked(int id) {
    return id >= VanillaTabs.BASE ? vanillaTabs.secrets.contains(id) : secret(id);
  }

  boolean complete(int id) {
    return id >= VanillaTabs.BASE ? vanillaTabs.done.contains(id) : B.done.get(id);
  }

  Entry entry(int id) {
    return id >= VanillaTabs.BASE ? vanillaTabs.entries.get(id) : B.entry(id);
  }

  String categoryName(int c) {
    return c < 0 ? "All" : c >= TABS ? vanillaTabs.tabs.get(c - TABS).name() : B.names[c];
  }

  int currentSlot() {
    return query.isBlank() ? cat + 1 : 0;
  }

  int tabCount() {
    return TABS + 1 + vanillaTabs.tabs.size();
  }

  int code(int pos) {
    return pos - 1;
  }

  static final int GOLD = 0xffffd56d, MUTED = 0xffbbb9b0, WHITE = -1, GREEN = 0xffa5e57b;
  static final int TOP = AtlasLayout.TOP, PANEL_Y = 42;
  AtlasLayout bounds;
  final Screen back;
  int cat = -1, firstVisibleTab, visibleTabs, bottom, age, seen = -1;
  EditBox search;
  String query = "";
  boolean earned;
  Results results;
  double zoom = 1, dx, dy, fit = 1;
  int hover = -1, chosen = -1;

  ArrayList<Node> nodes = new ArrayList<>();

  static class Node {
    Entry e;
    ArrayList<Node> kids = new ArrayList<>();
    double x, y;
    boolean group;
    String name;

    Node(Entry e) {
      this.e = e;
    }
  }

  public Atlas(Screen prev) {
    super(Component.literal("Advancements"));
    back = prev;
  }

  public void removed() {
    raster.dispose();
    super.removed();
  }

  public void onClose() {
    minecraft.gui.setScreen(back);
  }

  protected void init() {
    boolean restoring = results != null && bounds != null;
    boolean wasFitted = restoring && Math.abs(zoom - fit) < 1e-9;
    double oldZoom = zoom, centerX = -dx / zoom, centerY = ((bottom - TOP) * .5 - dy) / zoom;
    boolean focused = search != null && search.isFocused();
    vanillaTabs.load();
    if (cat >= TABS + vanillaTabs.tabs.size()) {
      cat = -1;
      restoring = false;
    }
    bounds = new AtlasLayout(width, height, tabCount());
    bottom = bounds.bottom;
    visibleTabs = bounds.columns;
    firstVisibleTab = bounds.firstTab(currentSlot(), tabCount());
    var field = bounds.search;
    search =
        new EditBox(
            font,
            field.x(),
            field.y(),
            field.width(),
            field.height(),
            Component.literal("Search all challenges"));
    search.setHint(Component.literal(field.width() < 106 ? "Search..." : "Search all tabs..."));
    search.setMaxLength(120);
    search.setValue(query);
    search.setResponder(
        value -> {
          if (query.isBlank() != value.isBlank()) {
            int slot = value.isBlank() ? cat + 1 : 0;
            firstVisibleTab = bounds.firstTab(slot, tabCount());
          }
          query = value;
          age = 4;
        });
    addRenderableWidget(search);
    if (focused) setFocused(search);
    if (B.ready) {
      refresh();
      if (restoring) {
        if (wasFitted) fitView();
        else {
          zoom = Math.clamp(oldZoom, Math.min(fit, .05), 8);
          center(centerX, centerY);
        }
      }
    }
  }

  public void tick() {
    if (B.ready && (results == null || age > 0 && --age == 0 || earned && seen != B.total))
      refresh();
  }

  // The unfiltered ordering and branch geometry depend only on the current mod tab.
  private record TabTree(
      int category,
      Results order,
      Crown shape,
      Map<Integer, List<Integer>> parents,
      Set<Integer> gold) {}

  private TabTree cachedTree;

  void refresh() {
    if (!B.ready) return;
    seen = B.total;
    boolean reuse = query.isBlank() && cachedTree != null && cachedTree.category == cat;
    results =
        reuse
            ? cachedTree.order
            : cat >= TABS && query.isBlank()
                ? new Results(vanillaTabs.tabs.get(cat - TABS).rows(), earned, vanillaTabs.done)
                : new Results(
                    query.isBlank() ? cat : -1, query, earned && !query.isBlank(), -1, -1);
    if (!query.isBlank() && !query.startsWith("#")) {
      var matches = new ArrayList<Integer>();
      String[] terms = norm(query.trim()).split("\\s+");
      for (var t : vanillaTabs.tabs)
        for (var e : t.rows())
          if ((!earned || complete(e.number()))
              && (!masked(e.number())
                  && Results.has(
                      norm(e.id() + " " + e.title() + " " + e.desc() + " " + t.name()), terms)))
            matches.add(e.number());
      results.include(matches);
    }
    layout(reuse);
  }

  static final int PITCH = 36;
  int cols, rows, treeCount, gridY, gridX;
  double worldW, worldH, homeX, homeY, treeCursor, treeDepth;
  final Raster raster = new Raster();
  boolean holding, dragged;
  double grabX, grabY, baseX, baseY;
  final Set<Node> required = new HashSet<>();

  double place(Node n, int depth) {
    n.y = depth * PITCH + 18;
    treeDepth = Math.max(treeDepth, n.y);
    if (n.kids.isEmpty()) {
      n.x = treeCursor;
      treeCursor += PITCH;
    } else {
      for (Node child : n.kids) place(child, depth + 1);
      n.x = (n.kids.getFirst().x + n.kids.getLast().x) / 2;
    }
    return n.x;
  }

  void trees() {
    nodes.clear();
    required.clear();
    treeCursor = 18;
    treeDepth = 0;
    if (!query.isBlank()) return;
    var branches = new LinkedHashMap<String, Node>();
    var finish = new LinkedHashMap<String, Node>();
    var other = new int[results.nativeCount];
    int count = 0;
    boolean external = cat >= TABS && results.nativeCount <= 512;
    for (int i = 0; i < results.nativeCount; i++) {
      int id = results.natives[i];
      Entry e = entry(id);
      String k = e.id();
      if (external || k.startsWith("classic/")) branches.put(k, new Node(e));
      else if (k.startsWith("finale/") || k.startsWith("horizon/") && k.endsWith("_border"))
        finish.put(k, new Node(e));
      else other[count++] = id;
    }
    if (!branches.isEmpty()) {
      var roots = new ArrayList<Node>();
      for (Node n : branches.values()) {
        Node parent = branches.get(n.e.parent());
        if (external && earned && parent == null) {
          var path = n.e.parent();
          var source = vanillaTabs.tabs.get(cat - TABS).rows();
          for (int d = 0; d < source.size() && !path.isEmpty() && parent == null; d++) {
            String up = "";
            for (var e : source)
              if (e.id().equals(path)) {
                up = e.parent();
                break;
              }
            path = up;
            parent = branches.get(path);
          }
        }
        if (parent == null) roots.add(n);
        else parent.kids.add(n);
      }
      for (Node n : roots) place(n, 0);
      nodes.addAll(branches.values());
    }
    if (finish.size() == 6) {
      if (!nodes.isEmpty()) treeCursor += PITCH;
      int pos = 0;
      for (String dim : List.of("overworld", "nether", "end")) {
        var n = finish.get("horizon/" + dim + "_border");
        n.x = treeCursor + PITCH * pos++;
        n.y = 18;
        n.kids.add(finish.get("finale/1"));
      }
      for (int i = 1; i <= 3; i++) {
        var n = finish.get("finale/" + i);
        n.x = treeCursor + PITCH;
        n.y = 18 + i * PITCH;
        if (i < 3) n.kids.add(finish.get("finale/" + (i + 1)));
      }
      required.addAll(finish.values());
      nodes.addAll(finish.values());
      treeDepth = Math.max(treeDepth, 18 + 3 * PITCH);
      treeCursor += 3 * PITCH;
    } else for (Node n : finish.values()) other[count++] = n.e.number();
    int i = 0;
    for (var n : nodes) results.natives[i++] = n.e.number();
    System.arraycopy(other, 0, results.natives, i, count);
  }

  Crown crown;
  final Map<Integer, List<Integer>> fixedParents = new HashMap<>();
  final Set<Integer> goldEdges = new HashSet<>();

  void weave() {
    int skip = nodes.size();
    crown = new Crown(results.count, cat);
    Survival order = new Survival(results);
    // Embed the classic and finale trees in the same rows as the generated neighbours.
    var locations = new IdentityHashMap<Node, Integer>();
    BitSet occupied = new BitSet();
    var placement = new ArrayList<>(nodes);
    placement.sort(Comparator.comparingInt(n -> required.contains(n) ? 0 : 1));
    for (Node n : placement) {
      int row = (int) n.y / PITCH + (required.contains(n) ? crown.height - 5 : 0);
      var layer = crown.rows[row];
      int count = layer.limit - layer.first;
      int pos = layer.first + Math.clamp((int) (n.x / (treeCursor - 18) * count), 0, count - 1);
      if (required.contains(n)) {
        int slot =
            count / 2
                + (n.e.id().endsWith("overworld_border")
                    ? 1
                    : n.e.id().endsWith("end_border") ? -1 : 0);
        pos = layer.limit - slot;
      }
      int i = pos;
      for (int d = 1; occupied.get(i); d++) {
        if (d >= count * 2) throw new IllegalStateException("No space in row " + row);
        i =
            layer.first
                + Math.floorMod(pos - layer.first + (d % 2 == 1 ? (d + 1) / 2 : -d / 2), count);
      }
      occupied.set(i);
      locations.put(n, i);
    }
    Set<Integer> pinned = new HashSet<>();
    for (Node n : nodes) {
      int pos = locations.get(n);
      pinned.add(n.e.number());
      order.place(n.e.number(), pos);
      for (Node k : n.kids) {
        int child = locations.get(k);
        fixedParents.computeIfAbsent(child, v -> new ArrayList<>()).add(pos);
        if (required.contains(n)) goldEdges.add(child);
      }
    }
    order.opening(occupied, pinned);
    nodes.clear();
    treeDepth = 0;
    treeCursor = 18;
  }

  // Keep unlocked rows in their original order, collapsing empty levels and long gaps.
  void filteredTree() {
    var order = results.ranked;
    int size = cat < 0 ? B.total : B.counts[cat];
    Results subset;
    int[] positions = null;
    // Sparse progress should cost one integer per unlock, even near the end of All.
    if (size <= Math.max(2048, results.count / 64)) {
      positions = new int[size];
      int next = 0;
      for (int id = B.done.nextSetBit(0); next < size && id >= 0; id = B.done.nextSetBit(id + 1))
        if (cat < 0 || category(id) == cat) positions[next++] = order.pos(id);
      Arrays.sort(positions);
      int[] ids = new int[size];
      for (int i = 0; i < size; i++) ids[i] = results.get(positions[i]);
      subset = new Results(ids);
    } else {
      BitSet selected = new BitSet(results.count);
      for (int id = B.done.nextSetBit(0); id >= 0; id = B.done.nextSetBit(id + 1))
        if (cat < 0 || category(id) == cat) selected.set(order.pos(id));
      subset = new Results(new int[0]);
      subset.count = size;
      subset.selected = selected.toLongArray();
      subset.fullOrder = results;
      subset.ranks = new int[subset.selected.length + 1];
      for (int i = 0; i < subset.selected.length; i++)
        subset.ranks[i + 1] = subset.ranks[i] + Long.bitCount(subset.selected[i]);
    }
    if (size > 2048) {
      crown = new Crown(size, cat);
      fixedParents.clear();
      goldEdges.clear();
      results = subset;
      return;
    }
    int row = 0, level = 0;
    var shown = new HashMap<Integer, Node>();
    var family = new IdentityHashMap<Node, Node>();
    List<Node> previous = List.of();
    int maxWidth = Math.clamp((int) Math.ceil(Math.sqrt(size * 1.55)), 4, 44);
    for (int cursor = 0; cursor < size; ) {
      int target = level == 0 ? 1 : Math.min(1 + level * 3, maxWidth - (level % 3));
      var batch = new ArrayList<Integer>();
      var depths = new HashMap<Integer, Integer>();
      while (cursor < size && batch.size() < target) {
        int i = positions[cursor];
        while (i >= crown.rows[row].limit) row++;
        if (!batch.isEmpty()
            && row != depths.get(batch.getLast())
            && (level < 3 || fixedParents.containsKey(i) || batch.size() * 4 >= target * 3)) break;
        batch.add(i);
        depths.put(i, row);
        cursor++;
      }
      // Preserve the horizontal order of different branches even when sparse levels collapse.
      batch.sort(
          Comparator.comparingDouble(
              idx -> {
                var line = crown.rows[depths.get(idx)];
                return (line.col(idx) - crown.cols * .5) / Math.max(1., line.limit - line.first);
              }));
      var current = new ArrayList<Node>();
      int width = batch.size();
      double prevX = -1e6;
      for (int j = 0; j < width; j++) {
        int idx = batch.get(j), depth = depths.get(idx);
        var layer = crown.rows[depth];
        int col = layer.col(idx);
        Node node = new Node(entry(results.get(idx)));
        double relative = (col - crown.cols * .5) / Math.max(1., layer.limit - layer.first);
        double ideal = (j - (width - 1) * .5) * 1.22 + Math.clamp(relative, -.5, .5) * 1.65;
        node.x = PITCH * Math.max(ideal, prevX + 1.02);
        prevX = node.x / PITCH;
        node.y = level * PITCH + 18;
        nodes.add(node);
        current.add(node);
        Node ancestor = null;
        int c = col;
        // Across large empty gaps, use the nearest visible branch below.
        // Explicit parent links are always checked independently.
        for (int r = depth; r > 0 && depth - r < 32; r--) {
          int here = crown.rows[r].index(c);
          var exact = here < 1024 || r >= crown.height - 5 ? fixedParents.get(here) : null;
          c = exact == null ? crown.parent(c, r) : crown.rows[r - 1].col(exact.getFirst());
          ancestor = shown.get(crown.rows[r - 1].index(c));
          if (ancestor != null) break;
        }
        if (!previous.isEmpty()) {
          Node best = null;
          double score = Double.MAX_VALUE;
          for (Node p : previous) {
            double d = Math.abs(p.x - node.x) / PITCH;
            if (p == ancestor) d -= 3;
            else if (ancestor != null && family.get(p) == family.get(ancestor)) d -= 1.3;
            if (d < score) {
              score = d;
              best = p;
            }
          }
          var fixed = fixedParents.get(idx);
          boolean connected = false;
          if (fixed != null)
            for (int parent : fixed) {
              Node p = shown.get(parent);
              if (p == null) continue;
              p.kids.add(node);
              connected = true;
              if (goldEdges.contains(idx)) required.add(p);
            }
          if (!connected) best.kids.add(node);
          family.put(node, level == 1 ? node : family.get(best));
        } else family.put(node, node);
      }
      for (int k = 0; k < width; k++) shown.put(batch.get(k), current.get(k));
      treeDepth = level * PITCH + 18;
      level++;
      previous = current;
    }

    double min = 0, max = 0;
    for (Node n : nodes) {
      min = Math.min(min, n.x);
      max = Math.max(max, n.x);
    }
    for (Node n : nodes) n.x += 18 - min;
    treeCursor = max - min + PITCH + 18;
    results = subset;
    crown = null;
    fixedParents.clear();
    goldEdges.clear();
  }

  int boundary(int col, int row) {
    return crown == null
        ? Math.min(results.count, treeCount + row * cols + col)
        : crown.rows[row].before(col);
  }

  interface Edge {
    void draw(int child, int parent, int row, boolean gold);
  }

  void links(int c0, int c1, int r0, int r1, Edge edge) {
    if (crown == null) return;
    for (int r = Math.max(1, r0); r < Math.min(rows, r1 + 1); r++) {
      var layer = crown.rows[r];
      var prev = crown.rows[r - 1];
      int margin = 64;
      int stop = layer.before(c1 + margin);
      for (int i = layer.before(c0 - margin); i < stop; i++) {
        int x = layer.col(i);
        var fixed = i < 1024 || r >= rows - 5 ? fixedParents.get(i) : null;
        if (fixed != null) {
          for (int p : fixed) edge.draw(x, prev.col(p), r, goldEdges.contains(i));
        } else {
          int p = crown.parent(x, r);
          if (Math.max(x, p) >= c0 - 1 && Math.min(x, p) <= c1 + 1) edge.draw(x, p, r, false);
          int h = Crown.hash(i + crown.seed);
          if ((h & 7) == 0) {
            int q = prev.nearest(x + (h < 0 ? -1 : 1));
            if (q != p && Math.abs(x - q) <= 2) edge.draw(x, q, r, false);
          }
        }
      }
    }
  }

  void branches(GuiGraphicsExtractor g, double x, double y, int c0, int c1, int r0, int r1) {
    if (crown == null) return;
    var m = g.pose();
    m.pushMatrix();
    m.translate((float) x, (float) y);
    m.scale((float) zoom, (float) zoom);
    for (int w = 2; w > 0; w--) {
      final int b = w;
      links(
          c0,
          c1,
          r0,
          r1,
          (child, parent, row, gold) -> {
            int u = child * PITCH + 18, v = row * PITCH, p = parent * PITCH + 18;
            int ink = b == 2 ? 0xff141414 : gold ? GOLD : 0xffe4e4e4;
            g.fill(p - b, v - 18, p + b, v + b, ink);
            g.fill(Math.min(u, p) - b, v - b, Math.max(u, p) + b, v + b, ink);
            g.fill(u - b, v, u + b, v + 18, ink);
          });
    }
    m.popMatrix();
  }

  void layout(boolean reuse) {
    holding = dragged = false;
    chosen = hover = -1;
    raster.invalidate();
    crown = null;
    fixedParents.clear();
    goldEdges.clear();
    if (reuse) {
      nodes.clear();
      required.clear();
      treeDepth = 0;
      treeCursor = 18;
      crown = cachedTree.shape;
      fixedParents.putAll(cachedTree.parents);
      goldEdges.addAll(cachedTree.gold);
    } else {
      trees();
      if (cat < TABS && query.isBlank()) {
        weave();
        cachedTree =
            new TabTree(cat, results, crown, Map.copyOf(fixedParents), Set.copyOf(goldEdges));
      }
    }
    if (earned && crown != null) filteredTree();
    treeCount = nodes.size();
    int n = results.count - treeCount;
    int viewportWidth = width - 24, viewportHeight = bottom - TOP - 4;
    cols = Math.max(1, (int) Math.ceil(Math.sqrt(n * 1.5)));
    if (n > 100000) cols = (cols + 99) / 100 * 100;
    if (n < 200) cols = Math.max(1, Math.min(n, Math.max(4, (width - 50) / PITCH)));
    rows = (n + cols - 1) / cols;
    if (crown != null) {
      cols = crown.cols;
      rows = crown.height;
    }
    double treeWidth = treeCount == 0 ? 0 : treeCursor - 18;
    gridY = treeCount == 0 ? 0 : (int) treeDepth + 18;

    worldW = Math.max(treeWidth, cols * PITCH);
    worldH = Math.max(PITCH, gridY + rows * PITCH);
    gridX = (int) (worldW - cols * PITCH) / 2;
    for (Node node : nodes) {
      node.x += (worldW - treeWidth) / 2;
    }
    fit = Math.min(1, Math.min((viewportWidth - 8) / worldW, (viewportHeight - 8) / worldH));
    zoom =
        treeCount > 0
            ? Math.clamp(
                Math.min(
                    (viewportWidth - 18) / Math.max(1, treeWidth), (viewportHeight - 12.) / gridY),
                .4,
                1)
            : 1;
    if (cat < TABS && treeCount > 0) zoom = Math.clamp((viewportWidth - 12.) / treeWidth, .42, 1);
    if (cat >= TABS && query.isBlank()) zoom = fit;
    if (earned && treeCount > 0) zoom = Math.max(.62, fit);
    if (crown != null) zoom = Math.clamp((viewportWidth - 12.) / (PITCH * 20), .42, 1);
    homeX = crown == null && treeCount == 0 ? 0 : worldW / 2;
    homeY = 0;
    center(homeX, homeY);
  }

  void center(double wx, double wy) {
    dx = -wx * zoom;
    dy = (bottom - TOP) * .5 - wy * zoom;
    constrain();
  }

  void constrain() {
    double hw = width * .5 - 14, vh = bottom - TOP - 8;
    dx = worldW * zoom <= hw * 2 ? -worldW * zoom / 2 : Math.clamp(dx, hw - worldW * zoom, -hw);
    dy = worldH * zoom <= vh ? 4 : Math.clamp(dy, vh + 4 - worldH * zoom, 4);
  }

  void fitView() {
    chosen = -1;
    zoom = fit;
    center(worldW / 2, worldH / 2);
  }

  void scale(double x, double y, double factor) {
    double next = Math.clamp(zoom * factor, Math.min(fit, .05), 8), f = next / zoom;
    dx = (x - width * .5) * (1 - f) + dx * f;
    dy = (y - TOP) * (1 - f) + dy * f;
    zoom = next;
    chosen = -1;
    constrain();
  }

  boolean canMove(int direction) {
    if (results.count == 0) return false;
    boolean wide = worldW * zoom > width - 28 + .01, tall = worldH * zoom > bottom - TOP - 8 + .01;
    double edge = width * .5 - 14;
    return direction < 0
        ? wide && dx < -edge - .01 || tall && dy < 3.99
        : wide && dx > edge - worldW * zoom + .01
            || tall && dy > bottom - TOP - 4 - worldH * zoom + .01;
  }

  void moveSection(int d) {
    if (!canMove(d)) return;
    double edge = width * .5 - 14;
    if (worldW * zoom > edge * 2 && (d < 0 ? dx < -edge - .01 : dx > edge - worldW * zoom + .01))
      dx -= d * (width - 28);
    else {
      dy -= d * (bottom - TOP - 8);
      dx = d > 0 ? -edge : edge - worldW * zoom;
    }
    chosen = -1;
    constrain();
  }

  int gridId(int col, int row) {
    if (col < 0 || col >= cols || row < 0 || row >= rows) return -1;
    if (crown != null) {
      int i = crown.rows[row].index(col);
      return i < 0 ? -1 : results.get(i);
    }
    int index = treeCount + row * cols + col;
    return index >= results.count ? -1 : results.get(index);
  }

  String frame(int id) {
    return id >= N && id < VanillaTabs.BASE ? (id < 60320000 ? "task" : "goal") : entry(id).frame();
  }

  net.minecraft.world.item.ItemStack stack(int id) {
    if (id >= VanillaTabs.BASE) return vanillaTabs.icons.get(id);
    return icon(id < N ? entry(id).icon() : B.items[(id - N) % 1000][0]);
  }

  void renderIcon(GuiGraphicsExtractor g, int id, double x, double y, int mx, int my) {
    if (x < 10 - 14 * zoom
        || x > width - 10 + 14 * zoom
        || y < TOP - 14 * zoom
        || y > bottom + 14 * zoom) return;
    boolean hot =
        my >= TOP
            && my < bottom
            && mx >= 10
            && mx < width - 10
            && Math.abs(mx - x) < 14 * zoom
            && Math.abs(my - y) < 14 * zoom;
    if (hot && !dragged) hover = id;
    var pose = g.pose();
    pose.pushMatrix();
    pose.translate((float) x, (float) y);
    pose.scale((float) zoom, (float) zoom);
    if (id == hover || id == chosen) g.fill(-15, -15, 15, 15, GOLD);
    sprite(
        g,
        "advancements/" + frame(id) + "_frame_" + (complete(id) ? "obtained" : "unobtained"),
        -13,
        -13,
        26,
        26);
    if (masked(id)) g.centeredText(font, "?", 0, -4, WHITE);
    else g.item(stack(id), -8, -8);
    pose.popMatrix();
  }

  void drawGrid(GuiGraphicsExtractor g, int mx, int my) {
    hover = -1;
    if (results.count == 0) {
      g.centeredText(
          font,
          earned ? "Nothing earned here yet" : "No matches",
          width / 2,
          (TOP + bottom) / 2,
          MUTED);
      return;
    }
    double x0 = width * .5 + dx, y0 = TOP + dy;

    var mat = g.pose();
    mat.pushMatrix();
    mat.translate((float) x0, (float) y0);
    mat.scale((float) zoom, (float) zoom);
    for (int b = 2; b > 0; b--)
      for (Node n : nodes)
        for (Node c : n.kids) {
          if (y0 + (c.y + 2) * zoom < TOP
              || y0 + (n.y - 2) * zoom > bottom
              || x0 + (Math.max(n.x, c.x) + 2) * zoom < 10
              || x0 + (Math.min(n.x, c.x) - 2) * zoom > width - 10) continue;
          int x = (int) n.x, y = (int) n.y, u = (int) c.x, v = (int) c.y, mid = (y + v) / 2;
          int col = b == 2 ? 0xff151515 : required.contains(n) ? GOLD : 0xffdbdbdb;
          g.fill(x - b, y, x + b, mid + b, col);
          g.fill(Math.min(x, u) - b, mid - b, Math.max(x, u) + b, mid + b, col);
          g.fill(u - b, mid, u + b, v, col);
        }
    mat.popMatrix();
    for (var n : nodes) renderIcon(g, n.e.number(), x0 + n.x * zoom, y0 + n.y * zoom, mx, my);
    if (rows == 0) return;
    double x = x0 + gridX * zoom, y = y0 + gridY * zoom, p = PITCH * zoom;
    int c0 = Math.max(0, (int) ((10 - x) / p)), r0 = Math.max(0, (int) ((TOP - y) / p));
    int c1 = Math.min(cols, (int) Math.ceil((width - 10 - x) / p)),
        r1 = Math.min(rows, (int) Math.ceil((bottom - y) / p));
    if (c0 >= c1 || r0 >= r1) return;
    if ((c1 - c0) * (r1 - r0) > 4096) {
      raster.draw(this, g, x, y, p);
      if (!dragged && mx >= 10 && mx < width - 10 && my >= TOP && my < bottom)
        hover = gridId((int) Math.floor((mx - x) / p), (int) Math.floor((my - y) / p));
    } else {
      branches(g, x, y, c0, c1, r0, r1);
      for (int r = r0; r < r1; r++)
        for (int c = c0; c < c1; c++) {
          int id = gridId(c, r);
          if (id >= 0) renderIcon(g, id, x + (c + .5) * p, y + (r + .5) * p, mx, my);
        }
    }
  }

  void sprite(GuiGraphicsExtractor g, String id, int x, int y, int w, int h) {
    g.blitSprite(GuiPipeline.TEXTURED, Identifier.withDefaultNamespace(id), x, y, w, h);
  }

  boolean enabled(Control control) {
    return switch (control) {
      case PREVIOUS_TABS -> firstVisibleTab > 0;
      case NEXT_TABS -> firstVisibleTab + visibleTabs < tabCount();
      case PREVIOUS_REGION -> canMove(-1);
      case NEXT_REGION -> canMove(1);
      default -> true;
    };
  }

  void button(GuiGraphicsExtractor g, Control control, String label) {
    var box = bounds.controls.get(control);
    if (box == null) return;
    boolean active = enabled(control);
    String texture =
        !active
            ? "widget/button_disabled"
            : box.contains(g.mouseX(), g.mouseY()) ? "widget/button_highlighted" : "widget/button";
    sprite(g, texture, box.x(), box.y(), box.width(), box.height());
    g.centeredText(
        font,
        label,
        box.x() + box.width() / 2,
        box.y() + (box.height() - 8) / 2,
        active ? WHITE : 0xffa0a0a0);
  }

  String trim(String text, int pixels) {
    return font.width(text) <= pixels
        ? text
        : font.plainSubstrByWidth(text, Math.max(1, pixels - font.width("..."))) + "...";
  }

  int tabAt(double x, double y) {
    int col = bounds.tab(x, y);
    if (col < 0) return -2;
    int id = code(firstVisibleTab + col);
    return y < 6 && id != (query.isBlank() ? cat : -1) ? -2 : id;
  }

  void tip(GuiGraphicsExtractor g, String t, String d, int color) {
    List<net.minecraft.util.FormattedCharSequence> lines = new ArrayList<>();
    int lineWidth = bounds.tooltipWidth(g.mouseX());
    lines.addAll(font.split(Component.literal(t).withColor(color & 0xffffff), lineWidth));
    lines.addAll(font.split(Component.literal(d).withColor(0xdad8df), lineWidth));
    g.setTooltipForNextFrame(lines, g.mouseX(), g.mouseY());
  }

  void treePointer(GuiGraphicsExtractor g, int x, int y) {
    if (holding && dragged) {
      boolean horizontal = worldW * zoom > width - 28, vertical = worldH * zoom > bottom - TOP - 8;
      if (horizontal || vertical)
        g.requestCursor(
            horizontal
                ? (vertical ? CursorTypes.RESIZE_ALL : CursorTypes.RESIZE_EW)
                : CursorTypes.RESIZE_NS);
      return;
    }
    if (tabAt(x, y) >= -1) {
      g.requestCursor(CursorTypes.POINTING_HAND);
      return;
    }
    Control control = bounds.hit(x, y);
    if (control != null)
      g.requestCursor(enabled(control) ? CursorTypes.POINTING_HAND : CursorTypes.NOT_ALLOWED);
  }

  public void extractRenderState(GuiGraphicsExtractor g) {
    int mx = g.mouseX(), my = g.mouseY();
    g.fill(0, 0, width, height, 0x99000000);
    if (!B.ready) {
      g.centeredText(
          font,
          B.error == null ? "Indexing advancements..." : B.error,
          width / 2,
          height / 2,
          GOLD);
      return;
    }
    if (results == null) refresh();
    panel(g, 4, PANEL_Y, width - 8, height - PANEL_Y - 4);
    g.enableScissor(10, TOP, width - 10, bottom);
    String tile =
        switch (query.isBlank() ? cat : -1) {
          case 0, 1, 4, 5, 9, 11, 14, 19 -> "adventure";
          case 16, 17, 18 -> "husbandry";
          case 2, 8, 10 -> "nether";
          case 6, 7, 15 -> "end";
          default -> "stone";
        };
    if (cat >= TABS && query.isBlank()) {
      String key = vanillaTabs.tabs.get(cat - TABS).key();
      tile = key.equals("story") ? "stone" : key;
    }
    var bg =
        Identifier.withDefaultNamespace("textures/gui/advancements/backgrounds/" + tile + ".png");
    for (int y = TOP + Math.floorMod((int) dy, 32) - 32; y < bottom; y += 32)
      for (int x = Math.floorMod((int) dx, 32) - 32; x < width; x += 32)
        g.blit(GuiPipeline.TEXTURED, bg, x, y, 0f, 0f, 32, 32, 32, 32);
    g.fill(0, TOP, width, bottom, 0x82000000);
    drawGrid(g, mx, my);
    g.disableScissor();
    int dark = 0xff303030;
    g.text(font, "Advancements", 14, 51, dark, false);
    int bx = bounds.progress.x(), bw = bounds.progress.width();
    g.fill(bx - 1, 48, bx + bw + 1, 63, WHITE);
    g.fill(bx - 1, 48, bx + bw, 62, 0xff393939);
    g.fill(bx, 49, bx + bw, 62, 0xff181818);
    g.fill(bx + 1, 50, bx + bw - 1, 61, 0xff383838);
    if (B.total > 0)
      g.fill(bx + 1, 49, bx + 1 + Math.max(1, (int) ((bw - 2.0) * B.total / TOTAL)), 61, 0xff54992a);
    String stat = String.format(Locale.US, "%.6f%%", 100.0 * B.total / TOTAL);
    String detail = num(B.total) + " / " + num(TOTAL) + "   " + stat;
    g.centeredText(font, font.width(detail) <= bw - 8 ? detail : stat, bx + bw / 2, 51, WHITE);
    if (my >= 48 && my < 63 && mx >= bx && mx < bx + bw)
      tip(
          g,
          num(B.total) + " / " + num(TOTAL),
          "Mod catalog progress. Other tabs are tracked separately.",
          GOLD);
    button(g, Control.CLOSE, "X");
    button(g, Control.PREVIOUS_TABS, "<");
    button(g, Control.NEXT_TABS, ">");
    for (int i = 0; i < visibleTabs; i++) {
      int c = code(firstVisibleTab + i), x = bounds.left + bounds.tabWidth * i;
      boolean sel = query.isBlank() ? cat == c : c == -1;
      var v = c >= TABS ? vanillaTabs.tabs.get(c - TABS) : null;
      int got = v != null ? v.earned() : c < 0 ? B.total : B.counts[c],
          all = v != null ? v.rows().size() : c < 0 ? TOTAL : B.sizes[c];
      boolean over = tabAt(mx, my) == c;
      int ty = sel ? 2 : 6;
      drawTabFrame(g, x, ty, sel, over);
      int cy = ty + 6;
      g.item(
          v != null ? v.icon() : icon(c < 0 ? "book" : B.icons[c]),
          x + bounds.tabWidth / 2 - 8,
          cy);
      meter(g, x + bounds.tabWidth - 12, cy, got, all, over);
      String label =
          trim(v != null ? v.name() : categoryName(c), (int) ((bounds.tabWidth - 8) * 1.25));
      float stretch = Math.min(1f, (bounds.tabWidth - 8f) / Math.max(1, font.width(label)));
      var lm = g.pose();
      lm.pushMatrix();
      lm.translate(x + bounds.tabWidth / 2, 0);
      lm.scale(stretch, 1f);
      if (sel) g.text(font, label, -font.width(label) / 2, ty + 26, dark, false);
      else g.centeredText(font, label, 0, ty + 25, WHITE);
      lm.popMatrix();
      if (over)
        tip(
            g,
            (v != null ? v.source() + " - " : "") + categoryName(c),
            num(got) + " / " + num(all) + (v != null ? " entries complete" : " completed"),
            GOLD);
    }
    var filter = bounds.controls.get(Control.EARNED);
    var hovered = bounds.hit(mx, my);
    sprite(
        g,
        "widget/checkbox"
            + (earned ? "_selected" : "")
            + (hovered == Control.EARNED ? "_highlighted" : ""),
        filter.x(),
        filter.y() + 2,
        14,
        14);
    g.text(font, "Earned", filter.x() + 17, filter.y() + 5, dark, false);
    button(g, Control.ZOOM_OUT, "-");
    button(g, Control.FIT, "Fit");
    button(g, Control.ZOOM_IN, "+");
    button(g, Control.RESET, "100%");
    if (hovered == Control.EARNED)
      tip(
          g,
          "Filter",
          earned ? "Click to include incomplete entries." : "Show only completed entries.",
          GOLD);
    if (hovered == Control.FIT)
      tip(g, "Fit view", "See the complete selection. Scroll to zoom.", GOLD);
    if (hovered == Control.RESET) tip(g, "Reset view", "Center the tree at 100% zoom.", GOLD);
    g.fill(10, TOP - 2, width - 10, TOP, 0xff373737);
    g.fill(10, bottom, width - 10, bottom + 1, -1);
    g.fill(8, TOP - 2, 10, bottom, 0xff373737);
    g.fill(width - 10, TOP - 2, width - 8, bottom, -1);
    button(g, Control.PREVIOUS_REGION, "<");
    button(g, Control.NEXT_REGION, ">");
    String heading = !query.isBlank() ? "Search" : categoryName(cat);
    String pct =
        zoom < .01 ? String.format(Locale.US, "%.3f%%", zoom * 100) : Math.round(zoom * 100) + "%";
    String total = num(results.count);
    int space = width - 82 - font.width(pct);
    String msg = heading + " (" + total + ")";
    if (font.width(msg) > space) msg = total;
    if (font.width(msg) <= space) g.text(font, msg, 35, bottom + 7, dark, false);
    g.text(font, pct, width - 35 - font.width(pct), bottom + 7, dark, false);
    super.extractRenderState(g);
    treePointer(g, mx, my);
    int selected = hover >= 0 ? hover : chosen;
    if (selected >= 0 && my >= TOP && my < bottom) {
      Entry e = entry(selected);
      boolean ok = complete(selected);
      if (masked(selected))
        tip(g, "???", "Secret challenge. Unlock it to reveal its name and goal.", 0xffd190ff);
      else
        tip(
            g,
            e.title(),
            e.desc() + (ok ? "\nCompleted" : ""),
            ok ? GREEN : e.frame().equals("challenge") ? 0xffd190ff : GOLD);
    }
  }

  void drawTabFrame(GuiGraphicsExtractor g, int x, int ty, boolean selected, boolean over) {
    // Match the panel's two-pixel outline. Only the face crosses its highlight.
    int r = x + bounds.tabWidth, end = selected ? PANEL_Y + 2 : PANEL_Y;
    int face = selected ? 0xffc6c6c6 : over ? 0xffaaaaaa : 0xff898989;
    g.fill(x + 2, ty, r - 2, end, 0xff000000);
    g.fill(x, ty + 2, r, end, 0xff000000);
    g.fill(x + 2, ty + 2, r - 2, end, 0xff555555);
    g.fill(x + 2, ty + 2, r - 4, end, selected ? WHITE : 0xffc4c4c4);
    g.fill(x + 4, ty + 4, r - 4, selected ? PANEL_Y + 4 : end, face);
    if (selected) g.fill(r - 4, end, r - 3, end + 1, 0xff555555);
  }

  void panel(GuiGraphicsExtractor g, int x, int y, int w, int h) {
    g.fill(x + 2, y, x + w - 2, y + h, 0xff000000);
    g.fill(x, y + 2, x + w, y + h - 2, 0xff000000);
    g.fill(x + 2, y + 2, x + w - 2, y + h - 2, 0xff555555);
    g.fill(x + 2, y + 2, x + w - 4, y + h - 4, WHITE);
    g.fill(x + 4, y + 4, x + w - 4, y + h - 4, 0xffc6c6c6);
  }

  void meter(GuiGraphicsExtractor g, int x, int y, int got, int all, boolean over) {
    g.fill(x, y, x + 6, y + 17, over ? WHITE : 0xff282828);
    g.fill(x + 1, y + 1, x + 5, y + 16, 0xff494949);
    for (int j = 0; j < 5; j++) g.fill(x + 1, y + 1 + 3 * j, x + 5, y + 3 + 3 * j, 0xff202020);
    if (got <= 0) return;
    int n = Math.clamp((int) Math.ceil(15. * got / Math.max(1, all)), 1, 15);
    g.fill(x + 1, y + 16 - n, x + 5, y + 16, 0xff439409);
    g.fill(x + 1, y + 16 - n, x + 3, y + 16, 0xff86e51d);
    for (int j = 0; j < n; j += 3) g.fill(x + 1, y + 15 - j, x + 5, y + 16 - j, 0xff326302);
    g.fill(x + 1, y + 16 - n, x + 5, y + 17 - n, 0xffcaff68);
  }

  public boolean mouseScrolled(double x, double y, double h, double v) {
    if (y >= 2 && y < 43)
      firstVisibleTab =
          Math.clamp(firstVisibleTab - (int) Math.signum(v) * 4, 0, tabCount() - visibleTabs);
    else if (y >= TOP && y < bottom) scale(x, y, Math.pow(zoom < .25 ? 1.32 : 1.18, v));
    return true;
  }

  public boolean mouseDragged(MouseButtonEvent e, double x, double y) {
    if (!holding) return super.mouseDragged(e, x, y);
    double sx = e.x() - grabX, sy = e.y() - grabY;
    if (!dragged && sx * sx + sy * sy < 4) return true;
    dragged = true;
    dx = baseX + sx;
    dy = baseY + sy;
    constrain();
    return true;
  }

  public boolean mouseReleased(MouseButtonEvent e) {
    if (!holding) return super.mouseReleased(e);
    if (!dragged && Math.hypot(e.x() - grabX, e.y() - grabY) < 2) {
      if (zoom < .25) {
        double wx = (grabX - width * .5 - dx) / zoom, wy = (grabY - TOP - dy) / zoom;
        zoom = Math.min(1, zoom * 4);
        center(wx, wy);
      } else chosen = hover;
    }
    holding = false;
    dragged = false;
    return true;
  }

  public boolean mouseClicked(MouseButtonEvent e, boolean twice) {
    if (shortcut(minecraft.options.keyAdvancements.matchesMouse(e), k -> k.matchesMouse(e)))
      return true;
    if (super.mouseClicked(e, twice)) return true;
    if (results == null) return false;
    setFocused(null);
    double x = e.x(), y = e.y();
    if (bounds.tree.contains(x, y)) {
      if (e.isRightMouse()) {
        scale(x, y, .67);
        return true;
      }
      if (e.isLeftMouse()) {
        holding = true;
        dragged = false;
        grabX = x;
        grabY = y;
        baseX = dx;
        baseY = dy;
        chosen = -1;
        return true;
      }
    }
    var control = bounds.hit(x, y);
    if (control != null) {
      if (enabled(control))
        switch (control) {
          case CLOSE -> onClose();
          case EARNED -> {
            earned = !earned;
            refresh();
          }
          case PREVIOUS_REGION, NEXT_REGION ->
              moveSection(control == Control.PREVIOUS_REGION ? -1 : 1);
          case PREVIOUS_TABS, NEXT_TABS ->
              firstVisibleTab =
                  Math.clamp(
                      firstVisibleTab
                          + (control == Control.PREVIOUS_TABS ? -visibleTabs : visibleTabs),
                      0,
                      tabCount() - visibleTabs);
          case FIT -> fitView();
          case ZOOM_OUT -> scale(width / 2, (bottom + TOP) / 2, .75);
          case ZOOM_IN -> scale(width / 2, (bottom + TOP) / 2, 4. / 3.);
          case RESET -> scale(width / 2., (bottom + TOP) / 2., 1 / zoom);
        }
      return true;
    }
    int tab = tabAt(x, y);
    if (tab < -1) return false;
    cat = tab;
    search.setValue("");
    query = "";
    age = 0;
    refresh();
    return true;
  }

  public boolean keyPressed(KeyEvent e) {
    if (e.key() == com.mojang.blaze3d.platform.InputConstants.KEY_ESCAPE) {
      onClose();
      return true;
    }
    if (!search.isFocused()
        && shortcut(minecraft.options.keyAdvancements.matches(e), k -> k.matches(e))) return true;
    return super.keyPressed(e);
  }

  boolean shortcut(
      boolean close, java.util.function.Predicate<net.minecraft.client.KeyMapping> hit) {
    if (close) {
      onClose();
      return true;
    }
    if (results == null || keys == null) return false;
    for (int i = 0; i < keys.length; i++)
      if (hit.test(keys[i])) {
        switch (i) {
          case 0, 1 -> moveSection(i == 0 ? -1 : 1);
          case 2 -> scale(width / 2, (bottom + TOP) / 2, 1.3333);
          case 3 -> scale(width / 2, (bottom + TOP) / 2, .75);
          case 4 -> {
            fitView();
          }
          case 5 -> {
            scale(width / 2., (bottom + TOP) / 2., 1 / zoom);
          }
          case 6 -> setFocused(search);
          case 7 -> {
            earned = !earned;
            refresh();
          }
        }
        return true;
      }
    return false;
  }

  public static net.minecraft.client.KeyMapping[] keys;
}
