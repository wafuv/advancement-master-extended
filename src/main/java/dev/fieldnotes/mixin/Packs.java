package dev.fieldnotes.mixin;

import java.util.*;
import net.minecraft.network.chat.Component;
import net.minecraft.server.packs.*;
import net.minecraft.server.packs.repository.*;
import org.spongepowered.asm.mixin.*;
import org.spongepowered.asm.mixin.injection.*;
import org.spongepowered.asm.mixin.injection.callback.*;

@Mixin(PackRepository.class)
abstract class Packs {
  @Shadow @Final private Set<RepositorySource> sources;

  // A new world builds its initial data from server packs before a save folder exists.
  @Inject(method = "discoverAvailable", at = @At("RETURN"), cancellable = true)
  private void fn$add(CallbackInfoReturnable<Map<String, Pack>> ci) {
    var packs = ci.getReturnValue();
    if (sources.stream().noneMatch(ServerPacksSource.class::isInstance)
        || packs.containsKey("file/300-Million-Advancements-Datapack-26.4.1.zip")
        || packs.containsKey("file/100-Million-Advancements-Datapack-26.4.1.zip")
        || packs.containsKey("file/Field-Notes-26.4.1.zip")
        || packs.containsKey("fieldnotes:survival")) return;
    var loc =
        new PackLocationInfo(
            "fieldnotes:survival",
            Component.literal("Advancement Master • Survival"),
            PackSource.BUILT_IN,
            Optional.empty());
    Pack p =
        Pack.readMetaAndCreate(
            loc,
            new FilePackResources.FileResourcesSupplier(dev.fieldnotes.Rules.path()),
            PackType.SERVER_DATA,
            new PackSelectionConfig(true, Pack.Position.TOP, true));
    if (p != null) {
      var result = new TreeMap<>(packs);
      result.put(p.getId(), p);
      ci.setReturnValue(Collections.unmodifiableMap(result));
    }
  }
}
