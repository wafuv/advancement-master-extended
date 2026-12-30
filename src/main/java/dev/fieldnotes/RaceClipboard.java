package dev.fieldnotes;

import java.awt.image.BufferedImage;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.nio.ByteBuffer;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicLong;
import javax.imageio.ImageIO;
import org.lwjgl.BufferUtils;
import org.lwjgl.sdl.SDLClipboard;
import org.lwjgl.sdl.SDL_ClipboardCleanupCallback;
import org.lwjgl.sdl.SDL_ClipboardDataCallback;
import org.lwjgl.system.MemoryStack;
import org.lwjgl.system.MemoryUtil;

// SDL requests bytes lazily on some desktops. Keep each offer alive until SDL releases it.
final class RaceClipboard {
  record Card(ByteBuffer png, ByteBuffer bmp) {}

  private static final AtomicLong sequence = new AtomicLong();
  private static final ConcurrentHashMap<Long, Card> offers = new ConcurrentHashMap<>();
  private static final SDL_ClipboardCleanupCallback cleanup =
      SDL_ClipboardCleanupCallback.create(id -> offers.remove(id));
  private static final SDL_ClipboardDataCallback provide =
      SDL_ClipboardDataCallback.create(
          (id, mime, size) -> {
            Card card = offers.get(id);
            MemoryUtil.memPutAddress(size, 0);
            if (card == null || mime == 0) return 0L;
            ByteBuffer data =
                switch (MemoryUtil.memUTF8(mime)) {
                  case "image/png" -> card.png();
                  case "image/bmp" -> card.bmp();
                  default -> null;
                };
            if (data == null) return 0L;
            MemoryUtil.memPutAddress(size, data.remaining());
            return MemoryUtil.memAddress(data);
          });

  static Card encode(int width, int height, int[] pixels) throws IOException {
    var image = new BufferedImage(width, height, BufferedImage.TYPE_INT_RGB);
    image.setRGB(0, 0, width, height, pixels, 0, width);
    return new Card(bytes(image, "png"), bytes(image, "bmp"));
  }

  private static ByteBuffer bytes(BufferedImage image, String format) throws IOException {
    var out = new ByteArrayOutputStream();
    if (!ImageIO.write(image, format, out)) throw new IOException("Missing " + format + " encoder");
    return BufferUtils.createByteBuffer(out.size()).put(out.toByteArray()).flip();
  }

  static boolean copy(Card card) {
    long id = sequence.incrementAndGet();
    try (var stack = MemoryStack.stackPush()) {
      // The Windows SDL backend uses only the first recognized image type.
      // BMP maps to the standard system bitmap formats used by paste targets.
      boolean windows = org.lwjgl.system.Platform.get() == org.lwjgl.system.Platform.WINDOWS;
      var png = stack.UTF8("image/png");
      var bmp = stack.UTF8("image/bmp");
      var types = windows ? stack.pointers(bmp, png) : stack.pointers(png, bmp);
      offers.put(id, card);
      boolean accepted = false;
      try {
        accepted = SDLClipboard.SDL_SetClipboardData(provide, cleanup, id, types);
        return accepted;
      } finally {
        if (!accepted) offers.remove(id);
      }
    }
  }
}
