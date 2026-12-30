package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

import java.util.*;
import net.minecraft.advancements.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.*;
import net.minecraft.client.gui.components.toasts.*;
import net.minecraft.client.gui.screens.PauseScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundUpdateAdvancementsPacket;
import net.minecraft.resources.Identifier;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.scores.*;

public class Live {
  static java.time.Instant lobby = java.time.Instant.now();
  static Object session;
  static int ticks, previous = -1;
  static boolean pending;
  static final ArrayList<String> waiting = new ArrayList<>();

  static class Pop extends Cadence.Card {
    long time;
    boolean enter;
    double y = Double.NaN;
    AdvancementToast toast;
    final int id;
    Entry entry;

    Pop(AdvancementToast t, int n) {
      toast = t;
      id = n;
    }

    // Only construct display data for queued entries when they actually reach the screen.
    AdvancementToast notification() {
      if (toast != null) return toast;
      Entry e = entry();
      var type =
          switch (e.frame()) {
            case "goal" -> AdvancementType.GOAL;
            case "challenge" -> AdvancementType.CHALLENGE;
            default -> AdvancementType.TASK;
          };
      var display =
          new DisplayInfo(
              ItemStackTemplate.fromStack(icon(e.icon())),
              Component.literal(e.title()),
              Component.literal(e.desc()),
              Optional.empty(),
              type,
              true,
              false,
              false);
      var advancement =
          new Advancement(
              Optional.empty(),
              Optional.of(display),
              AdvancementRewards.EMPTY,
              Map.of(),
              AdvancementRequirements.EMPTY,
              false,
              Optional.empty());
      var key = Identifier.fromNamespaceAndPath("fieldnotes", "popup/" + id);
      toast = new AdvancementToast(new AdvancementHolder(key, advancement));
      return toast;
    }

    Entry entry() {
      if (entry == null) entry = B.entry(id);
      return entry;
    }
  }

  static final Deque<Pop> messages = new ArrayDeque<>();
  static final Deque<Pop> active = new ArrayDeque<>();
  static final Cadence cadence = new Cadence();
  static boolean showPending;

  static void sound(AdvancementToast t) {
    showPending = true;
    if (t != null && t.getSoundEvent() != null)
      Minecraft.getInstance().getSoundManager().play(SimpleSoundInstance.forUI(t.getSoundEvent()));
  }

  public static void show(AdvancementToast t) {
    active.add(new Pop(t, -1));
  }

  static void reset() {
    showPending = false;
    B.reset();
    waiting.clear();
    active.clear();
    messages.clear();
    cadence.clear();
    ticks = 0;
    previous = -1;
    pending = false;
  }

  public static void receive(ClientboundUpdateAdvancementsPacket packet) {
    var mc = Minecraft.getInstance();
    var c = mc.getConnection();
    if (c != session) {
      reset();
      session = c;
    }
    if (packet.shouldReset() || !packet.showAdvancements()) {
      for (var pos : packet.added()) {
        var h = pos.advancement();
        if (!h.id().getNamespace().equals("fieldnotes")) continue;
        var progress = packet.progress().get(h.id());
        if (progress != null
            && progress.isDone()
            && progress.getFirstProgressDate() != null
            && !progress.getFirstProgressDate().isBefore(lobby)
            && h.value().display().isPresent()) show(new AdvancementToast(h));
      }
    }
    packet
        .progress()
        .forEach(
            (id, p) -> {
              if (id.getNamespace().equals("fieldnotes") && p.isDone()) {
                if (B.ready) {
                  var n = B.lookup.get(id.getPath());
                  if (n != null) B.gain(n);
                } else waiting.add(id.getPath());
              }
            });
  }

  static int score(Scoreboard b, ScoreHolder p, String id) {
    var o = b.getObjective(id);
    if (o == null) return 0;
    var v = b.getPlayerScoreInfo(p, o);
    return v == null ? 0 : v.value();
  }

  static void sync(Minecraft mc) {
    var server = mc.getSingleplayerServer();
    if (server == null || mc.player == null || pending) return;
    var uuid = mc.player.getUUID();
    var token = session;
    int old = previous;
    pending = true;
    server.execute(
        () -> {
          var p = server.getPlayerList().getPlayer(uuid);
          if (p == null) {
            mc.execute(() -> pending = false);
            return;
          }
          var b = server.getScoreboard();
          int number = score(b, p, "fn.seq"),
              amount = score(b, p, "fn.book7") + score(b, p, "fn.field8");
          boolean quiet = score(b, p, "fn.quiet7") == 1;
          var pages = new HashMap<Integer, Integer>();
          if (number > 0 && old != amount && amount > 0) {
            String prefix = "#p" + number + ".";
            for (var holder : b.getTrackedPlayers()) {
              String s = holder.getScoreboardName();
              if (!s.startsWith(prefix)) continue;
              int dot = s.indexOf('.', prefix.length());
              if (dot < 0) continue;
              try {
                int a = Integer.parseInt(s.substring(prefix.length(), dot)),
                    page = Integer.parseInt(s.substring(dot + 1));
                if (a >= 1 && a <= 60) a--;
                else if (a >= 101 && a <= ACTIONS + 40) a -= 41;
                else continue;
                if (page >= 0 && page * 30L < volume(a))
                  pages.put(start(a) + page * 30, score(b, holder, "fn.words7"));
              } catch (NumberFormatException ignored) {
              }
            }
          }
          mc.execute(
              () -> {
                if (token != session) return;
                pending = false;
                for (var pair : pages.entrySet())
                  for (int bits = pair.getValue(); bits > 0; bits &= bits - 1) {
                    int id = pair.getKey() + Integer.numberOfTrailingZeros(bits);
                    if (!B.done.get(id)) {
                      B.gain(id);
                      if (old >= 0) {
                        Pop event = new Pop(null, id);
                        active.addLast(event);
                        if (!quiet) messages.addLast(event);
                      }
                    }
                  }
                previous = amount;
              });
        });
  }

  public static void tick() {
    var mc = Minecraft.getInstance();
    if (mc.getConnection() == null && session != null) {
      reset();
      session = null;
    }
    if (mc.gui.screen() instanceof net.minecraft.client.gui.screens.TitleScreen) {
      lobby = java.time.Instant.now();
      Book.initialize();
    }
    RaceRun.tick(mc);
    if (mc.player == null || !B.ready) return;
    // Play the shared sound at most once per client tick, independently of refresh rate.
    if (showPending && !paused(mc)) {
      showPending = false;
      Toast.Visibility.SHOW.playSound(mc.getSoundManager());
    }
    // A large scoreboard sync should not lay out an entire burst of chat in one tick.
    int batch = Math.max(8, (messages.size() + 9) / 10);
    for (int i = 0; i < batch && !messages.isEmpty(); i++) {
      var pop = messages.removeFirst();
      var entry = pop.entry();
      mc.player.sendSystemMessage(
          net.minecraft.network.chat.Component.literal("[" + entry.title() + "]")
              .withStyle(
                  style ->
                      style
                          .withColor(pop.id < 60320000 ? 0x55ff55 : 0x55ffff)
                          .withHoverEvent(
                              new net.minecraft.network.chat.HoverEvent.ShowText(
                                  net.minecraft.network.chat.Component.literal(entry.desc())))));
    }
    if (!waiting.isEmpty()) {
      for (String k : waiting) {
        var n = B.lookup.get(k);
        if (n != null) B.gain(n);
      }
      waiting.clear();
    }
    if (ticks++ % 6 == 0) sync(mc);
  }

  private static boolean paused(Minecraft mc) {
    var screen = mc.gui.screen();
    return mc.isPaused()
        || mc.gui.isPausing()
        || screen instanceof PauseScreen
        || screen instanceof OptionsScreen
        || screen instanceof RaceResults
        || screen instanceof RaceShare;
  }

  public static void draw(GuiGraphicsExtractor g) {
    var mc = Minecraft.getInstance();
    if (mc.player == null) return;
    if (paused(mc)) {
      cadence.pause();
      return;
    }
    if (mc.gui.screen() == null) RaceRun.drawHud(g, mc);
    int w = g.guiWidth(), h = g.guiHeight();
    boolean race = RaceRun.active();
    int top = 2;
    int cap = AtlasLayout.toastCapacity(h, top);
    if (active.isEmpty()) {
      cadence.clear();
      return;
    }
    int rolls = cadence.advance(System.nanoTime(), active.size(), Math.min(active.size(), cap));
    cadence.recycle(active, cap, rolls);
    if (active.isEmpty()) {
      cadence.clear();
      return;
    }
    long now = cadence.clock;
    long previousExit = 0;
    int waiting = active.size() - cap;
    // During a race, advance bursts by whole rows so a card never slides behind the HUD.
    int scroll = race ? 0 : cadence.scroll(waiting, cap);
    int n = Math.min(active.size(), cap);
    var visible = active.iterator();
    double settle = 1 - Math.exp(-cadence.dt / 43000000.);
    double bottom = -68;
    for (int i = 0; i < n; i++) {
      Pop pop = visible.next();
      if (pop.time == 0) {
        pop.time = now;
        pop.enter = waiting <= 0 && !cadence.burst;
        sound(pop.toast);
      }
      if (waiting > 0 && !cadence.leaving(pop)) {
        pop.exit = 0;
        pop.enter = false;
      } else if (pop.exit == 0) {
        // Start the full reading interval once the fast queue has drained.
        pop.exit =
            cadence.deadline(
                pop.enter,
                AdvancementToast.DISPLAY_TIME
                    * mc.gui.toastManager().getNotificationDisplayTimeMultiplier());
      }
      if (pop.exit != 0) {
        pop.exit = cadence.stagger(pop.exit, previousExit);
        previousExit = pop.exit;
      }
      double target = top + i * 34 - scroll;
      if (waiting > 0 || Double.isNaN(pop.y) || pop.y < target || target + 1 > pop.y)
        pop.y = target;
      else pop.y += (target - pop.y) * settle;
      pop.y = Math.max(bottom + 34, pop.y);
      if (race) pop.y = Cadence.fitRow(pop.y, top, i, n, cap);
      bottom = pop.y;
      int slide = cadence.horizontal(pop.time, pop.exit, pop.enter);
      if (slide == 0 && pop.y >= top - 1) pop.seen = true;
      var m = g.pose();
      m.pushMatrix();
      m.translate(w - 162 + slide, (int) Math.round(pop.y));
      // Skip the header phase for rapid bursts so long titles are visible immediately.
      long age = pop.enter ? cadence.visibleMillis(pop.time) : 1900L;
      pop.notification().extractRenderState(g, mc.font, age);
      m.popMatrix();
    }
  }
}
