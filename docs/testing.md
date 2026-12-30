# Testing and save compatibility

Run `python build.py test --force` before releasing. A normal test run reuses unchanged catalogs. Tests run locally without launching the game.

## Minecraft client test

The [Minecraft smoke test](../.github/workflows/smoke.yml) takes a successful **Build and verify** run ID while its artifact is available. Select **both** to start a separate Minecraft Java 26.4.1 singleplayer world for each edition. The job logs include the SHA-256 hashes of the files under test.

The test driver equips a diamond in the offhand and places the player on stone with a crafting table one block east. It holds the use key to eat an apple twice. The server must report 0, 1 and 1 for the apple station. The mod test also checks the exact progress bit and opens the Atlas screen.

Both tests use Fabric Loader 0.20.1 to run the driver. The ZIP test loads the standalone pack without the Extended mod.

The [release client workflow](../.github/workflows/clients.yml) downloads the JAR and ZIP from GitHub Releases and verifies their SHA-256 hashes. It uses external mouse and keyboard input to create disposable Survival worlds. Forge 68.0.4 and NeoForge 26.4.1.7-beta load the JAR. Vanilla runs without a loader and reads the ZIP from the save’s `datapacks` directory. Commands are enabled in the test saves to prepare the station.

[The release client tests](https://github.com/wafuv/advancement-master-extended/actions/runs/52836825363) verified that the apple station score went from 0 to 1, stayed at 1 on repeat and remained at 1 after the world was closed and reopened on Forge, NeoForge and vanilla.

These checks cover one station setup. Sound, the timed race and the vanilla pack selection menu still need manual review.

## Keep existing saves readable

The 300,384,000 unlocks consist of 320,000 displayed base entries, 60 × 1,000 × 1,000 pairs and 242 × 31 × 32 × 1,000 combinations. Another 311 advancement files handle internal events. The game does not load a separate JSON file for every combination.

The display index uses row positions as IDs. Preserve the order in `generator/data/order.tsv` and the registry and family tables. Treat `ranks.bin` as ordered binary data. Reordering existing entries requires a save migration. The generator registers rules as modules load, so review changes to import order.

Both packs share rule definitions. The mod applies display and parent overrides from `display.jsonl` and function text from `messages/`. Edit the inputs and regenerate. Avoid editing files in `build/`.

## Release checks

- [ScreenTest](../tests/ScreenTest.java) exercises scaled dimensions, tab paging, control bounds, hit testing and category totals.
- [DistributionTests](../tests/test_build.py) checks the packaged manifests, Mixin classes, bundled data hash, index, catalog counts and differences between editions.
- For changes that should preserve content, compare each archive entry’s path and CRC against the previous release and compare the display index row by row. Check both the standalone ZIP and the nested `fieldnotes.rules`.

## In-game review

Use a fresh Survival world with only the mod installed. Repeat on each supported loader before publishing. Check small logical windows (640 × 480 at scale 2), portrait, ultrawide, 1080p at scale 1 and Auto, and 4K at scale 8.

1. Page to the first and last tabs. Check disabled arrows, tab seams and labels.
2. Pan and zoom, resize, then check the same area of the tree. Try Fit and 100%.
3. Select a later category, search for oak, then clear the query. Check the selected tab, tooltips near the edges and the Earned filter.
4. Check the race menu at small sizes. Start a race and verify the first world load includes the full catalog. Check the timer during a burst of unlocks. Pause and resume. At the finish compare the score with the catalog, save a screenshot, then continue playing. Reopening the save should not restart the clock.
5. Reload the world and check saved progress. Test the standalone pack in a separate world.

## Advancement Race sharing

At the results screen, open Share. Check that automatic and manual screenshot copies paste cleanly into an image editor. Verify that X, Bluesky and Reddit request confirmation and Cancel returns to the sharing menu. Check that Save Screenshot captures the card without controls and the Share menu identifies the saved PNG. Do not publish a score during testing.
