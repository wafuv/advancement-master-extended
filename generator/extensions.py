"""Append-only station actions. Each row also identifies its Atlas tab."""
GROUPS = [
    ("craft", 12, """
        sticky_piston lever repeater comparator redstone_torch
        redstone_lamp dispenser dropper note_block target
        detector_rail powered_rail activator_rail minecart chest_minecart
        hopper_minecart furnace_minecart tnt_minecart tnt daylight_detector
        stone_button oak_button stone_pressure_plate oak_pressure_plate tripwire_hook
        heavy_weighted_pressure_plate light_weighted_pressure_plate iron_door iron_trapdoor crafter
    """),
    ("craft", 13, """
        crafting_table furnace blast_furnace smoker barrel
        chest loom cartography_table smithing_table fletching_table
        grindstone stonecutter composter lectern bookshelf
        chiseled_bookshelf brewing_stand cauldron beehive respawn_anchor
        campfire soul_campfire lantern soul_lantern torch
        soul_torch ladder scaffolding flower_pot painting
        item_frame glow_item_frame armor_stand glass_pane iron_chain
        oak_door oak_trapdoor oak_fence oak_fence_gate oak_sign
        oak_slab oak_stairs oak_boat oak_chest_boat stick
        stone_bricks polished_andesite polished_diorite polished_granite bricks
    """),
    ("craft", 19, """
        wooden_pickaxe stone_pickaxe iron_pickaxe golden_pickaxe diamond_pickaxe
        wooden_axe stone_axe iron_axe golden_axe diamond_axe
        wooden_sword stone_sword iron_sword golden_sword diamond_sword
        wooden_shovel stone_shovel iron_shovel golden_shovel diamond_shovel
        wooden_hoe stone_hoe iron_hoe golden_hoe diamond_hoe
        bow crossbow shield fishing_rod shears
        flint_and_steel bucket compass clock spyglass
        iron_helmet iron_chestplate iron_leggings iron_boots turtle_helmet
    """),
    ("eat", 17, """
        apple bread carrot potato baked_potato
        poisonous_potato beetroot beetroot_soup mushroom_stew melon_slice
        sweet_berries glow_berries chorus_fruit golden_carrot dried_kelp
        beef cooked_beef porkchop cooked_porkchop chicken
        cooked_chicken mutton cooked_mutton rabbit cooked_rabbit
        cod cooked_cod salmon cooked_salmon cookie
    """),
    ("kill", 14, """
        husk drowned zombie_villager zombified_piglin stray
        bogged wither_skeleton spider cave_spider silverfish
        endermite slime magma_cube ghast piglin
        hoglin zoglin pillager vindicator evoker
        vex ravager breeze shulker elder_guardian
        bat squid glow_squid cod salmon
        tropical_fish pufferfish chicken rabbit pig
        cow sheep mooshroom goat polar_bear
    """),
    ("breed", 16, """
        rabbit mooshroom goat horse donkey llama
        wolf cat fox panda turtle axolotl
    """),
]
EXTRA = [(verb, tab, key) for verb, tab, keys in GROUPS for key in keys.split()]
assert len(EXTRA) == len(set(EXTRA)) == 202
