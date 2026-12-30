package driver;

import dev.fieldnotes.Atlas;
import dev.fieldnotes.Book;
import net.minecraft.client.Minecraft;

public class ModCheck {
  public static void open(Minecraft mc) {
    if (!Book.B.done.get(Book.start(220)))
      throw new IllegalStateException("Apple not recorded by the client");
    mc.gui.setScreen(new Atlas(null));
  }
}
