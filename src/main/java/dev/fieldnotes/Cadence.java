package dev.fieldnotes;

final class Cadence {
  // Integrated speed for dq/dt = -(6 + 1.6q + .008q²).
  // Time integration keeps slow frames from building a catch-up debt.
  long last, clock = 1, dt;
  double fraction;
  boolean burst;
  static final long SLIDE = 600_000_000L;

  static class Card {
    long exit;
    boolean seen;
  }

  boolean leaving(Card card) {
    return card.exit != 0 && clock >= card.exit - SLIDE;
  }

  // Deadlines are ordered. Keep the exiting prefix in place while recycling rows below it.
  void recycle(java.util.Deque<? extends Card> cards, int capacity, int rolls) {
    while (!cards.isEmpty() && cards.peekFirst().exit != 0 && cards.peekFirst().exit <= clock)
      cards.removeFirst();
    int limit = Math.min(rolls, cards.size() - capacity);
    if (limit <= 0) return;
    var it = cards.iterator();
    for (int i = 0; i < capacity && limit > 0; i++) {
      Card card = it.next();
      if (leaving(card)) continue;
      if (!card.seen) break;
      it.remove();
      limit--;
    }
    if (limit > 0 || cards.size() <= capacity || !cards.peekFirst().seen) fraction = 0;
  }

  long stagger(long deadline, long previous) {
    return Math.max(deadline, previous + 90_000_000L);
  }

  static double speed(double waiting) {
    return 6 + waiting * (1.6 + .008 * waiting);
  }

  void pause() {
    last = 0;
  }

  void clear() {
    last = dt = 0;
    clock = 1;
    burst = false;
    fraction = 0;
  }

  int advance(long now, int size, int visible) {
    dt = last == 0 ? 0 : Math.clamp(now - last, 0L, 100_000_000L);
    last = now;
    clock += dt;
    int waiting = size - visible;
    if (waiting <= 0) {
      fraction = 0;
      burst = false;
      return 0;
    }
    burst = true;

    // Truncate only unrenderable work. Even at low FPS a very deep queue advances every frame.
    double rate = speed(waiting - fraction);
    double delta = rate * dt * 1e-9;
    fraction +=
        delta >= 2 * visible
            ? delta
            : speed(Math.max(0, waiting - fraction - delta * .5)) * dt * 1e-9;
    // Recycle only slots which were visible on the previous frame.
    int rolls = Math.min(Math.min(visible, waiting), (int) fraction);
    fraction -= rolls;
    if (rolls == waiting || rolls == visible) fraction = 0;
    return rolls;
  }

  // A resize or a returning burst can change the number of rows mid-animation.
  static double fitRow(double y, int top, int index, int count, int capacity) {
    return Math.clamp(y, top + 34 * index, top + 34 * (capacity - count + index));
  }

  int scroll(int waiting, int cap) {
    if (waiting <= 0 || cap == 1) return 0;
    return (int) (34 * fraction);
  }

  long deadline(boolean enter, double visibleMillis) {
    return clock + (enter ? SLIDE : 0) + Math.round(visibleMillis * 1_000_000) + SLIDE;
  }

  long visibleMillis(long started) {
    return Math.max(0, clock - started - SLIDE) / 1_000_000;
  }

  // Vanilla squares elapsed time on both the show and hide transitions.
  int horizontal(long started, long end, boolean enter) {
    double in = enter ? Math.clamp((clock - started) / (double) SLIDE, 0., 1.) : 1.;
    double out = end == 0 ? 0. : Math.clamp(1. - (end - clock) / (double) SLIDE, 0., 1.);
    return (int) Math.round(162 * Math.max(1. - in * in, out * out));
  }
}
