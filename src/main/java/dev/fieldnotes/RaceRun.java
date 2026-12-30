package dev.fieldnotes;

import dev.fieldnotes.mixin.RaceProgress;
import java.util.Locale;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.storage.LevelResource;

public final class RaceRun {
  private static String requested;
  private static RaceRun current;
  private final Object connection;
  private final RaceRules clock = new RaceRules();
  private boolean started, finishing, resultsShown;
  private int lastSecond = -1, lastScore = -1;
  private String countdown = "60:00";
  private final RaceHud hud = new RaceHud();

  static void drawHud(GuiGraphicsExtractor g, Minecraft mc) {
    if (current == null || !current.started || mc.gui.hud.isHidden()) return;
    current.hud.draw(g, mc.font);
    if (current.resultsShown) return;
    var text = current.countdown;
    g.text(mc.font, text, 5, 5, current.lastSecond <= 60 ? 0xffff5555 : 0xffffffff);
  }

  private Integer result;

  public static int bossOffset() {
    return active() ? RaceRules.HUD_HEIGHT : 0;
  }

  private RaceRun(Object connection) {
    this.connection = connection;
  }

  static void request(String folder) {
    requested = folder;
  }

  static boolean active() {
    return current != null;
  }

  static void tick(Minecraft mc) {
    var server = mc.getSingleplayerServer();
    if (mc.gui.screen() instanceof TitleScreen || mc.gui.screen() instanceof Race) requested = null;
    if (current != null && (server == null || mc.getConnection() != current.connection))
      current = null;
    if (server == null || mc.player == null || mc.getConnection() == null) return;
    if (requested != null) {
      String folder = server.getWorldPath(LevelResource.ROOT).normalize().getFileName().toString();
      if (requested.equals(folder)) current = new RaceRun(mc.getConnection());
      requested = null;
    }
    if (current != null) current.advance(mc);
  }

  private void advance(Minecraft mc) {
    if (result != null) {
      if (mc.player.isDeadOrDying() || mc.gui.screen() != null) return;
      // The timed score stays fixed. Only the live HUD advances after Continue Playing.
      if (!resultsShown) {
        resultsShown = true;
        mc.gui.setScreen(new RaceResults(result, mc.player.getGameProfile().name()));
        return;
      }
      int liveScore = Math.max(result, Book.B.total);
      if (liveScore != lastScore) {
        hud.update(liveScore);
        lastScore = liveScore;
      }
      return;
    }
    if (finishing) return;
    if (!started) {
      if (mc.gui.screen() != null || !Book.B.ready) return;
      started = true;
    }
    clock.update(System.nanoTime(), mc.isPaused());
    int seconds = clock.seconds(), score = Book.B.total;
    if (seconds == lastSecond && score == lastScore) return;
    if (seconds != lastSecond)
      countdown = String.format(Locale.ROOT, "%02d:%02d", seconds / 60, seconds % 60);
    if (lastScore != score) hud.update(score);
    lastSecond = seconds;
    lastScore = score;
    finishing = seconds == 0;
    if (!finishing) return;
    var server = mc.getSingleplayerServer();
    var uuid = mc.player.getUUID();

    server.execute(
        () -> {
          ServerPlayer p = server.getPlayerList().getPlayer(uuid);
          if (p == null) {
            mc.execute(
                () -> {
                  finishing = false;
                  lastSecond = lastScore = -1;
                });
            return;
          }
          int points = finalScore(p);
          mc.execute(() -> result = points);
        });
  }

  // Snapshot the authoritative unlocks once, including the last partial client sync.
  private static int finalScore(ServerPlayer player) {
    var board = player.level().getScoreboard();
    int points = Live.score(board, player, "fn.book7") + Live.score(board, player, "fn.field8");
    var progress = ((RaceProgress) player.getAdvancements()).fieldnotes$progress();
    for (var e : progress.entrySet()) {
      var h = e.getKey();
      if (h.id().getNamespace().equals("fieldnotes")
          && e.getValue().isDone()
          && Book.B.lookup.containsKey(h.id().getPath())) points++;
    }
    return points;
  }
}
