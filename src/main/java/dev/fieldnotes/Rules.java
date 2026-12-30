package dev.fieldnotes;

import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;

public final class Rules {
  private Rules() {}

  // Give each generated catalog a separate cache entry, including local builds.
  public static synchronized Path path() {
    try (var manifest = resource("/fieldnotes.sha256")) {
      String digest = new String(manifest.readAllBytes(), StandardCharsets.US_ASCII).trim();
      if (!digest.matches("[0-9a-f]{64}")) throw new IOException("Invalid rule manifest");
      Path folder = Files.createDirectories(Path.of(".fieldnotes"));
      Path file = folder.resolve("rules-" + digest + ".zip");
      var entry = Rules.class.getResource("/fieldnotes.rules");
      if (entry == null) throw new FileNotFoundException("Missing bundled rules");
      if (Files.isRegularFile(file)
          && Files.size(file) == entry.openConnection().getContentLengthLong()) return file;
      Path temp = Files.createTempFile(folder, "unpack", ".tmp");
      try (var in = resource("/fieldnotes.rules")) {
        Files.copy(in, temp, StandardCopyOption.REPLACE_EXISTING);
        Files.move(temp, file, StandardCopyOption.REPLACE_EXISTING);
      } finally {
        Files.deleteIfExists(temp);
      }
      return file;
    } catch (IOException error) {
      throw new UncheckedIOException("Cannot load the advancement data pack", error);
    }
  }

  private static InputStream resource(String path) throws IOException {
    InputStream stream = Rules.class.getResourceAsStream(path);
    if (stream == null) throw new FileNotFoundException(path);
    return stream;
  }
}
