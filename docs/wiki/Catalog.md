# How 300,384,000 unlocks fit in one world

[Player wiki](Home.md) / Catalog

The first 320,000 entries use individual advancements. Try looking at a cow through a spyglass, then taking one for a boat ride. The remaining entries combine actions, items and blocks. Each combination has its own progress bit.

| Family | Calculation | Total |
|---|---|---:|
| Base entries | 320,000 | 320,000 |
| Hand pairs | 60 actions × 1,000 main-hand choices × 1,000 offhand choices | 60,000,000 |
| Stations | 242 actions × 31 floors × 32 neighboring blocks × 1,000 offhand choices | 240,064,000 |

**Pairs.** Read the tooltip from top to bottom. Equip the main-hand item, put the second item in your offhand and perform the action. Swapping hands changes the pairing.

**Stations.** Stand on the specified floor. Place the requested block one block east at foot level and equip the offhand item. East means positive X, regardless of which way you face. Perform the requested action in that position.

The extension adds 120 crafting actions, 30 foods, 40 mob kills and 12 breeding actions. The original IDs through #100000000 stay unchanged. Try searching for `#100000001` to see the first sticky piston setup. In either edition, use `/trigger fnnotes set 141` to check your current setup for that recipe. The new actions run through 342 in [catalog order](../../generator/extensions.py).

<details>
<summary>Finale spoilers</summary>

1. Reach a default world border in each dimension.
2. After all three, glide at or above Y 12,000 in the Overworld.
3. Get credit for killing a Wither while grounded at Overworld X 0, Z 0.

</details>

## Under the hood

The generator also writes 311 internal event advancements. These never add to the displayed total. The mod reconstructs combination titles and icons from the same ordered data the generator uses. Changing that order can change what an old save’s bits mean. Read [save compatibility](../testing.md) before editing the catalog.
