package dev.fieldnotes;

import java.util.EnumMap;
import java.util.Map;

/** Logical GUI pixels. Minecraft has already applied the window's scaling factor. */
final class AtlasLayout {
  enum Control {
    PREVIOUS_TABS,
    NEXT_TABS,
    CLOSE,
    EARNED,
    ZOOM_OUT,
    FIT,
    ZOOM_IN,
    RESET,
    PREVIOUS_REGION,
    NEXT_REGION
  }

  record Box(int x, int y, int width, int height) {
    boolean contains(double mx, double my) {
      return mx >= x && mx < x + width && my >= y && my < y + height;
    }
  }

  final Map<Control, Box> controls = new EnumMap<>(Control.class);
  final int columns, tabWidth, left, bottom;
  final Box search, tree, progress;
  static final int TOP = 95;

  AtlasLayout(int width, int height, int tabs) {
    // Let long names breathe on wider screens. Leave space on both sides for paging.
    int available = Math.max(1, width - 46);
    columns = Math.clamp(available / 56, 1, tabs);
    tabWidth = Math.clamp(available / columns, 1, 64);
    left = (width - tabWidth * columns) / 2;
    bottom = Math.max(TOP + 18, height - 28);
    tree = new Box(10, TOP, Math.max(1, width - 20), bottom - TOP);
    progress = new Box(98, 48, Math.max(1, width - 146), 15);
    search = new Box(15, 69, Math.max(1, width - 204), 18);
    if (columns < tabs) {
      controls.put(Control.PREVIOUS_TABS, new Box(3, 15, 16, 21));
      controls.put(Control.NEXT_TABS, new Box(width - 19, 15, 16, 21));
    }
    controls.put(Control.CLOSE, new Box(width - 36, 47, 20, 18));
    controls.put(Control.EARNED, new Box(width - 181, 69, 54, 18));
    controls.put(Control.ZOOM_OUT, new Box(width - 126, 69, 19, 18));
    controls.put(Control.FIT, new Box(width - 105, 69, 41, 18));
    controls.put(Control.ZOOM_IN, new Box(width - 62, 69, 17, 18));
    controls.put(Control.RESET, new Box(width - 43, 69, 32, 18));
    controls.put(Control.PREVIOUS_REGION, new Box(11, bottom + 3, 19, 16));
    controls.put(Control.NEXT_REGION, new Box(width - 30, bottom + 3, 19, 16));
  }

  Control hit(double x, double y) {
    for (var e : controls.entrySet()) if (e.getValue().contains(x, y)) return e.getKey();
    return null;
  }

  int tab(double x, double y) {
    if (y < 2 || y >= 42 || x < left || x >= left + columns * tabWidth) return -1;
    return (int) (x - left) / tabWidth;
  }

  int tooltipWidth(int mouseX) {
    int width = tree.width() + 20;
    return Math.min(275, Math.max(mouseX, width - mouseX) - 24);
  }

  int firstTab(int selected, int count) {
    return Math.clamp(selected / columns * columns, 0, count - columns);
  }

  static int toastCapacity(int height, int top) {
    return Math.max(1, (height - top - 46) / 34);
  }
}
