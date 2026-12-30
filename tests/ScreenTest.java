package dev.fieldnotes;

import dev.fieldnotes.AtlasLayout.Box;
import java.util.ArrayList;
import java.util.List;

public final class ScreenTest {
  static void check(boolean pass, String message) {
    if (!pass) throw new AssertionError(message);
  }

  static void verify(int width, int height, int tabs) {
    AtlasLayout layout = new AtlasLayout(width, height, tabs);
    var boxes = new ArrayList<>(List.of(layout.progress, layout.search, layout.tree));
    boxes.addAll(layout.controls.values());
    for (int i = 0; i < layout.columns; i++) {
      int x = layout.left + i * layout.tabWidth;
      boxes.add(new Box(x, 2, layout.tabWidth, 40));
      check(layout.tab(x + layout.tabWidth / 2, 20) == i, "Wrong tab");
    }
    for (int i = 0; i < boxes.size(); i++) {
      Box a = boxes.get(i);
      check(
          a.x() >= 0 && a.y() >= 0 && a.x() + a.width() <= width && a.y() + a.height() <= height,
          "Clipped control");
      for (int j = 0; j < i; j++) {
        Box b = boxes.get(j);
        check(
            a.x() >= b.x() + b.width()
                || b.x() >= a.x() + a.width()
                || a.y() >= b.y() + b.height()
                || b.y() >= a.y() + a.height(),
            "Overlapping controls");
      }
    }
    for (int selected = 0; selected < tabs; selected++) {
      int first = layout.firstTab(selected, tabs);
      check(
          first <= selected
              && first + layout.columns > selected
              && first >= 0
              && first + layout.columns <= tabs,
          "Inaccessible tab");
    }
    for (var e : layout.controls.entrySet()) {
      Box b = e.getValue();
      check(layout.hit(b.x(), b.y()) == e.getKey(), "Missing button");
      check(layout.hit(b.x() + b.width(), b.y()) != e.getKey(), "Right edge leaks");
    }
    int top = 2;
    int offset = RaceRules.iconOffset(width);
    int center = RaceRules.barCenter(width);
    check(center - offset - 8 >= 40, "Tier icon overlaps clock");
    check(center + offset + 8 < width - 162, "HUD intersects toasts");
    check(RaceRules.barWidth(width) >= 50, "Bar too small");
    int cap = AtlasLayout.toastCapacity(height, top);
    check(top + cap * 34 <= height - 46, "Toasts cover hotbar");
    for (int i = 0; i < cap; i++) {
      double row = Cadence.fitRow(top + 34 * i - 33, top, i, cap, cap);
      check(row == top + 34 * i, "Cut off burst row");
      check(Cadence.fitRow(height, top, i, cap, cap) + 32 <= height - 46, "Resize clipped card");
    }
  }

  static void verifyRace() {
    var race = new RaceRules();
    long second = 1_000_000_000L;
    race.update(300 * second, false);
    check(race.seconds() == 3600, "Loading time counted");
    race.update(310 * second, true);
    race.update(600 * second, true);
    race.update(605 * second, false);
    check(race.seconds() == 3590, "Paused time counted");
    race.update(4195 * second - 1, false);
    check(race.seconds() == 1, "Race ended early");
    race.update(4195 * second, false);
    race.update(5000 * second, false);
    check(race.seconds() == 0 && race.remaining == 0, "Finish did not clamp");
    check(RaceRules.overallPercent(487).equals("<0.001%"), "Tiny award");
    check(RaceRules.overallPercent(0).equals("0%"), "Empty");
    check(RaceRules.overallPercent(1_234_567).equals("0.411%"), "Catalog fraction");
    check(RaceRules.overallPercent(RaceRules.TOTAL - 1).equals(">99.999%"), "Early completion");
    check(RaceRules.overallPercent(RaceRules.TOTAL).equals("100%"), "Maximum");
    check(
        RaceRules.Tier.earned(487).goal() == 500
            && RaceRules.Tier.earned(487).pixels(487, 1000) == 974,
        "Cumulative progress");
    check(RaceRules.Tier.DRAGON_EGG.threshold == RaceRules.TOTAL, "Missing final award");
    for (var tier : RaceRules.Tier.values()) {
      int score = tier.threshold;
      check(RaceRules.Tier.earned(score) == tier, "Wrong tier at threshold");
      if (tier.next() != null) {
        check(RaceRules.Tier.earned(tier.next().threshold - 1) == tier, "Tier granted early");
        check(
            tier.goal() == tier.next().threshold
                && tier.pixels(score, 182)
                    == (score == 0
                        ? 0
                        : Math.clamp(Math.round(182.0 * score / tier.goal()), 1, 181)),
            "Progress lost on promotion");
      } else check(tier.pixels(RaceRules.TOTAL, 182) == 182, "Maximum tier must be full");
    }
  }

  public static void main(String[] args) {
    verifyRace();
    Cadence queue = new Cadence();
    long start = queue.clock, end = queue.deadline(true, 5000);
    check(end - start == 6_200_000_000L, "Vanilla duration");
    check(queue.deadline(false, 5000) - start == 5_600_000_000L, "Burst tail dwell");
    check(queue.deadline(true, 10000) - start == 11_200_000_000L, "Accessibility setting");
    queue.clock = start + 300_000_000L;
    check(queue.horizontal(start, end, true) == 122 && queue.visibleMillis(start) == 0, "Slide in");
    queue.clock = end - 300_000_000L;
    check(
        queue.horizontal(start, end, true) == 41 && queue.visibleMillis(start) == 5300,
        "Slide out");
    long frozen = queue.clock;
    queue.pause();
    queue.advance(100_000_000_000L, 2, 2);
    check(queue.clock == frozen, "Menu consumed notification time");
    check(queue.advance(100_050_000_000L, 1000, 8) == 8, "Burst slowed down");
    var cards = new java.util.ArrayDeque<Cadence.Card>();
    for (int i = 0; i < 1000; i++) cards.add(new Cadence.Card());
    var first = cards.peekFirst();
    first.exit = queue.clock + Cadence.SLIDE / 2;
    int before = queue.horizontal(start, first.exit, false);
    cards.stream().limit(8).forEach(card -> card.seen = true);
    queue.recycle(cards, 8, 8);
    check(
        cards.size() == 993 && cards.peekFirst() == first && queue.leaving(first),
        "Burst interrupted exit");
    queue.clock += 100_000_000L;
    check(queue.horizontal(start, first.exit, false) > before, "Reversed slide");
    queue.clock = first.exit;
    queue.recycle(cards, 8, 0);
    check(cards.size() == 992 && !cards.contains(first), "Expired popup returned");
    check(queue.stagger(end, end) > end, "Simultaneous exits");
    int count = 0;
    for (int w = 320; w <= 7680; w += 13)
      for (int h : new int[] {240, 360, 480, 720, 900, 1080, 1440, 2160, 4320}) {
        for (int scale = 1; scale <= Math.min(w / 320, h / 240); scale++) {
          verify(Math.ceilDiv(w, scale), Math.ceilDiv(h, scale), 26);
          count++;
        }
      }
    for (int w = 300; w <= 2560; w++)
      for (int tabs : new int[] {21, 22, 25, 60, 141}) {
        verify(w, 240, tabs);
        count++;
      }
    for (int category = -1; category < 20; category++) {
      for (int n : new int[] {2049, 2103, 4097, 10627, 100000, 1500000}) {
        Crown tree = new Crown(n, category);
        check(tree.rows[tree.height - 1].limit == n, "Lost entries in tree");
      }
    }
    Crown all = new Crown(300384000, -1);
    check(all.rows[all.height - 1].limit == 300384000, "Full catalog was truncated");
    System.out.println(
        count + " layouts checked, including portrait, ultrawide and high-DPI scales");
  }
}
