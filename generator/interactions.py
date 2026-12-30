import json
from .origins import resource_order
from .origins import advancements, add, inv, names, player, trig, z
from .registry import block_registry, item_registry, recipes
import hashlib

ops = set(
    "air barrier light command_block command_block_minecart repeating_command_block chain_command_block structure_block structure_void jigsaw test_block test_instance_block petrified_oak_slab player_head player_wall_head knowledge_book debug_stick moving_piston".split()
)
noitem = ops | set(
    "bedrock suspicious_sand suspicious_gravel budding_amethyst chorus_plant spawner farmland reinforced_deepslate end_portal_frame dirt_path frogspawn trial_spawner vault".split()
)
items = [
    k
    for k in item_registry
    if k not in noitem
    and not k.endswith("_spawn_egg")
    and not k.startswith("infested_")
]
for k, d in advancements.items():
    if k in ["glass/root", "boat/root"]:
        d["display"].pop("background")
        d["parent"] = "minecraft:" + (
            "adventure/spyglass_at_parrot"
            if k == "glass/root"
            else "husbandry/ride_a_boat_with_a_goat"
        )
    if k.startswith("glass/") and k[6:] in names:
        i = k[6:] + "_spawn_egg"
        if i in item_registry:
            d["display"]["icon"]["id"] = "minecraft:" + i
for n in resource_order:
    if "/recipe/" not in n or not n.endswith(".json"):
        continue
    r = json.loads(z.read(n))
    if r["type"].split(":")[-1] in (
        "smithing_transform",
        "stonecutting",
        "blasting",
        "smelting",
        "smoking",
    ):
        recipes[r["result"]["id"].split(":")[-1]].append(n.split("/")[-1][:-5])
steps = [
    k
    for k, v in block_registry.items()
    if k not in ops and (v[1] == "true" or k == "powder_snow")
]


def icon(k):
    if k in item_registry:
        return k
    if k in block_registry and block_registry[k][0] != "air":
        return block_registry[k][0]
    if k.startswith("potted_"):
        return "flower_pot"
    if k.endswith("candle_cake"):
        return "cake"
    return dict(
        piston_head="piston",
        frosted_ice="ice",
        cave_vines_plant="glow_berries",
        repair_item="anvil",
    ).get(k, "grass_block")


def label(k):
    if k.startswith("music_disc_"):
        return "Music Disc - " + k[11:].replace("_", " ").title()
    if k in item_registry:
        return item_registry[k][0]
    return k.replace("_", " ").title().replace("Candle Cake", "Candle on Cake")


def at(k):
    return {
        "type": "minecraft:location_check",
        "predicate": {"block": {"blocks": "minecraft:" + k}},
    }


def touch(k):
    return trig("any_block_use", location=at(k))


use = [
    k
    for k, v in block_registry.items()
    if v[2] and k not in ops and k not in ("iron_door", "iron_trapdoor")
]
more = {}
for k in block_registry:
    if k in ops or k in use:
        continue
    if (
        k.startswith("waxed_")
        or (
            "copper" in k
            and k
            not in (
                "raw_copper_block",
                "copper_ore",
                "deepslate_copper_ore",
                "copper_torch",
                "copper_wall_torch",
            )
            and not k.endswith("_torch")
        )
        or k.endswith("lightning_rod")
    ):
        more[k] = "Treat the surface of"
    elif k.endswith(("_log", "_wood", "_stem", "_hyphae")) and not k.startswith(
        ("stripped_", "attached_", "melon_", "pumpkin_", "mushroom_", "big_dripleaf_")
    ):
        more[k] = "Strip"
    elif k in [
        "grass_block",
        "dirt",
        "podzol",
        "coarse_dirt",
        "rooted_dirt",
        "mycelium",
        "dirt_path",
    ]:
        more[k] = "Use a tool on"
    elif k.endswith("_pressure_plate") or k == "tripwire":
        more[k] = "Cross"
    elif k in ["suspicious_sand", "suspicious_gravel"]:
        more[k] = "Brush"
    elif k in [
        "wheat",
        "beetroots",
        "carrots",
        "potatoes",
        "melon_stem",
        "pumpkin_stem",
        "bamboo",
        "cocoa",
        "moss_block",
        "pale_moss_block",
        "grass_block",
        "torchflower_crop",
        "pitcher_crop",
        "glow_lichen",
        "kelp",
        "azalea",
        "flowering_azalea",
        "crimson_nylium",
        "warped_nylium",
        "netherrack",
    ] or k.endswith("_sapling"):
        more[k] = "Use Bone Meal on"
    elif k in ["rail", "powered_rail", "detector_rail", "activator_rail"]:
        more[k] = "Place a Minecart on"
    elif k in ["obsidian", "bedrock"]:
        more[k] = "Place an End Crystal on"
    elif k == "end_portal_frame":
        more[k] = "Insert an Eye of Ender into"
    elif k in [
        "carved_pumpkin",
        "melon",
        "hay_block",
        "bookshelf",
        "slime_block",
        "honey_block",
        "target",
        "soul_sand",
        "sand",
        "gravel",
        "snow_block",
        "iron_block",
        "gold_block",
        "diamond_block",
        "emerald_block",
        "stone",
        "cobblestone",
        "glass",
        "deepslate",
        "bricks",
        "blackstone",
        "netherrack",
        "end_stone",
    ]:
        continue
use += list(more)


def stepping(k):
    return trig(
        "location", player=player({"minecraft:stepping_on": {"block": {"blocks": k}}})
    )


def family(k):
    for s in [
        "_hanging_sign",
        "_stained_glass_pane",
        "_stained_glass",
        "_glazed_terracotta",
        "_concrete_powder",
        "_shulker_box",
        "_spawn_egg",
        "_concrete_stairs",
        "_concrete_slab",
        "_wool_stairs",
        "_wool_slab",
        "_pressure_plate",
        "_fence_gate",
        "_candle_cake",
        "_wall_banner",
        "_wall_sign",
        "_coral_fan",
        "_smithing_template",
        "_pottery_sherd",
        "_horse_armor",
        "_on_a_stick",
    ]:
        if k.endswith(s):
            return s[1:]
    return k.split("_")[-1]


def h(k, n):
    return int(hashlib.md5(k.encode()).hexdigest()[:6], 16) % n


def flavor(k, phrases):
    return phrases[h(k, len(phrases))]


def desc(k, verb, phrases):
    return verb + " " + label(k) + ". " + flavor(k, phrases.split("|"))


def node(path, parent, t, d, i, c, f="task"):
    add(path, "temp", t, d, i, c, f)
    advancements[path]["parent"] = parent
    return "fieldnotes:" + path


def batch(cat, keys, parent, fn, priority):
    anchor = "minecraft:" + parent
    keys = sorted(
        keys, key=lambda k: (priority.index(k) if k in priority else 999, family(k), k)
    )
    for j, k in enumerate(keys):
        # Seven-wide clusters keep the default viewport near the trunk.
        r = j % 43
        if r == 0:
            a = "minecraft:" + parent
        elif (r - 1) % 6 == 0:
            a = anchor
        t, d, c = fn(k)
        a = node(cat + "/" + k, a, t, d, icon(k), c)
        if r == 0:
            anchor = a


def obtain(k):
    t = {
        "dirt": "Dirt Cheap",
        "stone": "A Rolling Stone",
        "apple": "One a Day",
        "egg": "The Plot Thickens",
        "bucket": "Bucket List",
        "bone": "A Bone to Pick",
        "stick": "Stick With Me",
        "cobblestone": "A Rocky Start",
        "diamond": "A Cut Above",
        "paper": "Paper Trail",
        "spyglass": "Long Time No See",
        "clock": "About Time",
        "slime_ball": "A Sticky Situation",
        "oak_log": "Log In",
        "iron_ingot": "Iron in the Fire",
        "potato": "Small Potatoes",
        "saddle": "Back in the Saddle",
        "nether_star": "Star Struck",
        "elytra": "Carry-On Luggage",
    }.get(k)
    return (
        t
        or flavor(
            k,
            [
                "Found It! ",
                "Mine Now! ",
                "In the Bag! ",
                "A Fine Find! ",
                "Keep This! ",
            ],
        )
        + label(k),
        desc(
            k,
            "Obtain",
            "Finders keepers.|It might come in handy.|Room for one more?|Best put that somewhere safe.|One for the collection.|No receipt required.",
        ),
        inv(k),
    )


def make(k):
    t = {
        "crafting_table": "Table for One",
        "stick": "Stick to the Plan",
        "oak_planks": "Board Meeting",
        "bread": "On a Roll",
        "cake": "A Piece of Cake",
        "chest": "Box Clever",
        "boat": "Shipshape",
        "oak_boat": "Oar Else",
        "torch": "A Bright Idea",
        "iron_pickaxe": "Pick of the Bunch",
        "wooden_sword": "En Garde!",
        "diamond_sword": "Cutting Edge",
        "bow": "Take a Bow",
        "shield": "Cover Story",
        "ladder": "Moving Up",
        "spyglass": "A Closer Look",
        "repair_item": "Two Wrongs Make a Right",
    }.get(k)
    d = {
        "written_book": "Copy a signed Book at a crafting grid.",
        "filled_map": "Copy or expand a Map at a crafting grid.",
        "repair_item": "Combine two worn tools of the same kind in a crafting grid.",
    }.get(
        k,
        desc(
            k,
            "Make",
            "Take the finished result yourself.|Fresh off the line.|Made by hand.|No assembly left.|Mind the offcuts.|No warranty included.",
        ),
    )
    return (
        t
        or flavor(k, ["Made It! ", "Handmade! ", "Freshly Made! ", "My Own Work! "])
        + label(k),
        d,
        trig("recipe_crafted", recipes=["minecraft:" + x for x in recipes[k]]),
    )


def walk(k):
    t = {
        "grass_block": "Touch Grass",
        "stone": "Stepping Stone",
        "dirt": "Down to Earth",
        "bedrock": "Rock Bottom",
        "sand": "A Day at the Beach",
        "ice": "On Thin Ice",
        "cactus": "Barefoot Would Be Worse",
        "magma_block": "Hot Foot",
        "farmland": "Watch Your Step",
        "crafting_table": "Table Dancing",
        "chest": "Standing on My Savings",
        "diamond_block": "High Society",
        "oak_planks": "Boardwalk",
        "powder_snow": "Cold Feet, Warm Boots",
        "slime_block": "Spring in Your Step",
        "lily_pad": "A Leap of Faith",
        "honey_block": "Sticky Soles",
        "soul_sand": "Sole Searching",
    }.get(k)
    return (
        t
        or flavor(k, ["On Top of ", "Underfoot! ", "Footprints on ", "One Step on "])
        + label(k),
        (
            "Stand on Powder Snow in Leather Boots."
            if k == "powder_snow"
            else desc(
                k,
                "Stand on",
                "Stay for a second.|Give it a moment.|Let the dust settle.|Hold still for a second.|Take in the view.",
            )
        ),
        stepping(k),
    )


def interact(k):
    t = {
        "crafting_table": "Open for Business",
        "chest": "What’s in the Box?",
        "lever": "Pull Yourself Together",
        "bell": "Saved by the Bell",
        "furnace": "Through the Fire Door",
        "anvil": "Heavy Industry",
        "oak_door": "Knock, Knock",
        "stone_button": "A Pressing Matter",
        "barrel": "Barrel of Fun",
        "jukebox": "Play It Again",
        "loom": "Room to Loom",
        "lectern": "Public Speaking",
        "enchanting_table": "Required Reading",
        "hopper": "Hop to It",
        "note_block": "Sound Check",
        "redstone_wire": "Connect the Dots",
        "brewing_stand": "Happy Hour",
        "grindstone": "Back to the Grind",
        "flower_pot": "A Pot of Your Own",
    }.get(k)
    d = more.get(k, "Interact with") + " " + label(k) + "."
    c = touch(k)
    if more.get(k) == "Cross":
        c = trig("enter_block", blocks=[k])
    return t or "Hands On! " + label(k), d, c


batch("collect", items, "story/root", obtain, ["dirt", "oak_log", "stick", "apple"])
batch(
    "make",
    list(recipes),
    "story/root",
    make,
    ["oak_planks", "stick", "crafting_table", "wooden_pickaxe"],
)
batch(
    "walk",
    steps,
    "adventure/root",
    walk,
    ["grass_block", "dirt", "stone", "oak_planks"],
)
batch(
    "use",
    use,
    "husbandry/root",
    interact,
    ["crafting_table", "chest", "furnace", "lever"],
)
tools = [k for k in items if int(item_registry[k][1]) > 0 and k != "wolf_armor"]
batch(
    "gear",
    tools,
    "story/upgrade_tools",
    lambda k: (
        "Breaking In " + label(k),
        "Wear down " + label(k) + " by using it.",
        trig("item_durability_changed", item={"items": k}, delta={"max": -1}),
    ),
    ["wooden_pickaxe", "stone_pickaxe", "iron_pickaxe"],
)
for k, title, detail, ic in [
    ("drop", "Butterfingers", "Drop an item from your inventory.", "feather"),
    (
        "talked_to_villager",
        "Window Shopping",
        "Open a Villager trade screen.",
        "emerald",
    ),
    (
        "traded_with_villager",
        "Deal or No Deal",
        "Finish a trade with a Villager.",
        "emerald_block",
    ),
    ("play_record", "On the Record", "Play a Music Disc.", "jukebox"),
    (
        "pot_flower",
        "Putting Down Roots",
        "Plant something in a Flower Pot.",
        "flower_pot",
    ),
    ("tune_noteblock", "Fine Tuning", "Tune a Note Block.", "note_block"),
    ("clean_banner", "A Clean Slate", "Wash a pattern off a Banner.", "white_banner"),
    (
        "clean_armor",
        "Laundry Day",
        "Wash dyed armor in a Cauldron.",
        "leather_chestplate",
    ),
    ("bell_ring", "For Whom the Bell Tolls", "Ring a Bell.", "bell"),
]:
    node(
        "actions/" + k,
        "minecraft:husbandry/root",
        title,
        detail,
        ic,
        trig(
            "location",
            player=player(
                {
                    "minecraft:type_specific/player": {
                        "stats": [
                            {"type": "minecraft:custom", "stat": k, "value": {"min": 1}}
                        ]
                    }
                }
            ),
        ),
    )
for k, verb in more.items():
    specific = {
        "Use Bone Meal on": "bone_meal",
        "Strip": "#minecraft:axes",
        "Brush": "brush",
        "Insert an Eye of Ender into": "ender_eye",
        "Place an End Crystal on": "end_crystal",
        "Place a Minecart on": [
            "minecart",
            "hopper_minecart",
            "chest_minecart",
            "tnt_minecart",
            "furnace_minecart",
        ],
    }.get(verb)
    if specific:
        advancements["use/" + k]["criteria"] = trig(
            "any_block_use",
            location={
                "type": "minecraft:all_of",
                "terms": [
                    at(k),
                    {"type": "minecraft:match_tool", "predicate": {"items": specific}},
                ],
            },
        )
for k, t, d, i, c, base in [
    (
        "nine",
        "Nine Lives",
        "Have items in nine inventory slots at once.",
        "bundle",
        trig("inventory_changed", slots={"occupied": {"min": 9}}),
        "story/root",
    ),
    (
        "stack",
        "Stack Overflow",
        "Collect a stack of 64 identical items.",
        "chest",
        trig("inventory_changed", items=[{"count": {"min": 64}}]),
        "story/root",
    ),
    (
        "name",
        "Name Recognition",
        "Use a Name Tag on a mob.",
        "name_tag",
        trig("player_interacted_with_entity", item={"items": "name_tag"}),
        "husbandry/root",
    ),
    (
        "fish",
        "Hook, Line and Sinker",
        "Reel in a catch with a Fishing Rod.",
        "fishing_rod",
        trig("fishing_rod_hooked"),
        "husbandry/root",
    ),
    (
        "scope",
        "Tunnel Vision",
        "Use a Spyglass. Any view will do.",
        "spyglass",
        trig("using_item", item={"items": "spyglass"}),
        "adventure/spyglass_at_parrot",
    ),
    (
        "brush",
        "Dust to Dust",
        "Use a Brush on a block.",
        "brush",
        trig("using_item", item={"items": "brush"}),
        "adventure/root",
    ),
]:
    node("actions/" + k, "minecraft:" + base, t, d, i, c)
