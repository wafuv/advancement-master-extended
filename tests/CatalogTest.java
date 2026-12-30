package dev.fieldnotes;

import static dev.fieldnotes.Book.*;

public class CatalogTest {
  static void check(boolean valid, String message) {
    if (!valid) throw new AssertionError(message);
  }

  public static void main(String[] args) throws Exception {
    long deadline = System.nanoTime() + 120_000_000_000L;
    while (!B.ready && B.error == null && System.nanoTime() < deadline) Thread.sleep(20);
    check(B.ready, "Index load failed: " + B.error);
    check(start(100) == 100_000_000 && start(ACTIONS) == 300_384_000, "ID boundaries");
    Results all = new Results(-1, "", false, -1);
    check(all.count == TOTAL, "Incomplete catalog");
    Survival order = new Survival(all);
    for (int a = 0; a < ACTIONS; a++) {
      for (int id : new int[] {start(a), start(a + 1) - 1}) {
        check(action(id) == a && all.get(order.pos(id)) == id, "Incorrect ID " + id);
        check(!B.entry(id).title().isBlank(), "Missing title " + id);
      }
    }
    check(B.entry(start(100)).desc().contains("Craft Sticky Piston"), "First new station");
    check(B.entry(TOTAL - 1).desc().contains("Axolotl"), "Last station");
    B.gain(TOTAL - 1);
    B.gain(TOTAL - 1);
    check(B.total == 1 && B.counts[16] == 1, "Duplicate progress");
    Results last = new Results(-1, "#" + TOTAL, true, -1);
    check(last.count == 1 && last.get(0) == TOTAL - 1, "Final ID search");
    check(new Results(-1, "#" + (TOTAL + 1), false, -1).count == 0, "Outside catalog");
    System.out.println("Verified " + TOTAL + " entries and " + ACTIONS + " action ranges");
  }
}
