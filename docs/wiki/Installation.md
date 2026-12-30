# Installation

[Player wiki](Home.md) / Installation

Use **Minecraft Java Edition 26.4.1**. Start a new singleplayer Survival save. If you experiment with an existing save, make a backup first.

## Mod

1. Start a 26.4.1 instance with **one** compatible loader. The same JAR carries Fabric, Forge and NeoForge metadata.
2. Close Minecraft. Place the downloaded mod JAR in that instance’s `mods` folder. Remove older copies from the folder.
3. Launch the instance. Look for **Advancement Race** on the title screen. For a normal untimed game, use **Singleplayer** instead.
4. Once in the world, press **L** to open the tree.

## Vanilla data pack

1. Download `300-Million-Advancements-Datapack-26.4.1.zip`. Keep it zipped.
2. Choose **Singleplayer → Create New World → Data Packs**. Drag the ZIP into the window and enable it.
3. Choose **Done**, wait for validation and create the Survival world. Look for the first advancement messages.

## Troubleshooting

| Symptom | What to check |
|---|---|
| No custom tree or race button | These belong to the mod. Verify the selected game instance and loader. |
| The pack does not appear | Use the release ZIP. GitHub’s source archive contains the generator and cannot load as a pack. |
| The same rules appear twice | Check for a standalone pack alongside the mod. Restore your backup before changing editions. |
| Loading takes longer than usual | The game processes hundreds of thousands of rules. Try an isolated instance first. |
| No scorecard at zero | Close any open inventory or respawn. [See race rules](Advancement-Race.md). |

For a bug report, include the edition, game and loader versions, a short reproduction and your GUI scale for layout issues. Remove personal details from logs and screenshots.
