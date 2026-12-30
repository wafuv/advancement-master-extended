package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

import java.util.*;
import net.minecraft.advancements.*;
import net.minecraft.client.Minecraft;
import net.minecraft.world.item.ItemStack;

final class VanillaTabs {
  static final int BASE = Book.TOTAL;

  record Tab(
      String name, String key, String source, ItemStack icon, List<Entry> rows, int earned) {}

  final List<Tab> tabs = new ArrayList<>();
  final Map<Integer, ItemStack> icons = new HashMap<>();
  final Set<Integer> done = new HashSet<>();
  final Map<Integer, Entry> entries = new HashMap<>();

  static boolean external(AdvancementNode n) {
    return !n.holder().id().getNamespace().equals("fieldnotes");
  }

  static final List<String> order =
      List.of("story/root", "adventure/root", "husbandry/root", "nether/root", "end/root");

  static int rank(AdvancementNode n) {
    var id = n.holder().id();
    int i = order.indexOf(id.getPath());
    return id.getNamespace().equals("minecraft") && i >= 0 ? i : 5;
  }

  final Set<Integer> secrets = new HashSet<>();

  static String pretty(String raw) {
    if (raw.equals("advancements_plus") || raw.equals("mr_advancements_plus"))
      return "Advancements+";
    if (raw.equals("minecraft")) return "Minecraft";
    if (!raw.contains("_") && !raw.contains(":") && !raw.equals(raw.toLowerCase(Locale.ROOT)))
      return raw;
    StringJoiner join = new StringJoiner(" ");
    for (String word : raw.replaceFirst("^.*:", "").replaceAll("[_/.-]+", " ").split(" "))
      if (!word.isEmpty()) join.add(Character.toUpperCase(word.charAt(0)) + word.substring(1));
    return join.toString().replace("Advancements Plus", "Advancements+");
  }

  void load() {
    secrets.clear();
    tabs.clear();
    icons.clear();
    done.clear();
    entries.clear();
    var con = Minecraft.getInstance().getConnection();
    if (con == null) return;
    var client = con.getAdvancements();
    var progress = client.progress();
    var server = Minecraft.getInstance().getSingleplayerServer();
    var tree = server == null ? client.tree() : server.getAdvancements().tree();
    var earned = new HashSet<String>();
    progress.forEach(
        (holder, p) -> {
          if (p.isDone() && !holder.id().getNamespace().equals("fieldnotes"))
            earned.add(holder.id().toString());
        });
    var roots = new ArrayList<AdvancementNode>();
    for (var root : tree.roots()) if (external(root)) roots.add(root);
    roots.sort(
        Comparator.comparingInt(VanillaTabs::rank).thenComparing(n -> n.holder().id().toString()));
    for (var root : roots) {
      boolean stock = rank(root) < 5;
      var rootId = root.holder().id();
      String key = stock ? rootId.getPath().split("/")[0] : "stone";
      String source = stock ? "Vanilla" : pretty(rootId.getNamespace());
      var list = new ArrayList<AdvancementNode>();
      list.add(root);
      Set<AdvancementNode> completed = new HashSet<>(), visible = new HashSet<>();
      for (int i = 0; i < list.size(); i++) {
        var n = list.get(i);
        for (var child : n.children()) if (external(child)) list.add(child);
        if (n.advancement().display().isEmpty()) continue;
        if (earned.contains(n.holder().id().toString())) completed.add(n);
      }
      if (completed.isEmpty() && stock) continue;
      list.removeIf(n -> n.advancement().display().isEmpty());
      if (list.isEmpty()) continue;
      var rootDisplay = list.getFirst().advancement().display().get();
      String name = rootDisplay.title().getString();
      String path = rootId.getPath().split("/")[0];
      if (name.isBlank()
          || name.contains("_")
          || name.startsWith("advancements.")
          || rootDisplay.hidden() && !completed.contains(list.getFirst()))
        name = path.equals("root") ? source : pretty(path);
      List<Entry> rows = new ArrayList<>();
      list.sort(
          Comparator.comparingInt(
                  (AdvancementNode n) -> n == root ? 0 : completed.contains(n) ? 1 : 2)
              .thenComparing(n -> n.holder().id().toString()));
      for (var n : list) {
        var d = n.advancement().display().get();
        boolean unlocked = completed.contains(n);
        boolean secret = d.hidden() && !unlocked;
        var parent = n.parent();
        while (parent != null && parent.advancement().display().isEmpty()) parent = parent.parent();
        int id = BASE + entries.size();
        Entry e =
            new Entry(
                id,
                B.names.length + tabs.size(),
                name,
                n.holder().id().toString(),
                secret ? "???" : d.title().getString(),
                secret ? "" : d.description().getString(),
                d.type().name().toLowerCase(Locale.ROOT),
                "",
                parent == null ? "" : parent.holder().id().toString());
        rows.add(e);
        entries.put(id, e);
        if (secret) secrets.add(id);
        var stack = d.icon().create();
        icons.put(id, secret ? icon("book") : stack.isEmpty() ? icon("paper") : stack);
        if (unlocked) done.add(id);
      }

      if (!rows.isEmpty())
        tabs.add(
            new Tab(
                name,
                key,
                source,
                icons.get(rows.getFirst().number()),
                rows,
                (int) rows.stream().filter(e -> done.contains(e.number())).count()));
    }
  }
}
