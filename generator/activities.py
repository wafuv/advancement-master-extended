from .origins import resource_order
from .origins import advancements, asset, names, player, trig
from .registry import block_registry, item_registry
from .interactions import at, icon, items, label, ops, tools
from .milestones import (
    resources,
    functions,
    adv,
    blocks,
    bunch,
    field,
    fn,
    grant,
    hus,
    join,
    pred,
    put,
    story,
    tier,
)

prior = set(advancements)
info = {
    x[0]: x[1:]
    for x in [l.split("|") for l in asset("details.txt").read_text().splitlines()]
}
for k in advancements:
    if k.startswith("health/"):
        advancements[k]["display"]["icon"] = {
            "id": "minecraft:potion",
            "components": {
                "minecraft:potion_contents": {"potion": "minecraft:healing"}
            },
        }


def rank(x):
    if any(
        i in x
        for i in [
            "netherite",
            "elytra",
            "warden",
            "dragon_egg",
            "dragon_head",
            "wither_skeleton_skull",
            "ender_dragon",
            "ancient_debris",
            "silence_",
            "mace",
            "sonic_boom",
            "wither",
            "beacon",
            "enchanted_golden_apple",
            "heavy_core",
            "deep_dark",
            "end_highlands",
        ]
    ):
        return "challenge"
    if any(
        i in x
        for i in [
            "diamond",
            "sculk",
            "sponge",
            "shulker",
            "end_",
            "purpur",
            "nether",
            "obsidian",
            "trident",
            "emerald",
            "amethyst",
            "breeze",
            "blaze",
            "guardian",
            "evoker",
            "piglin_brute",
        ]
    ):
        return "goal"
    return "task"


def rows(cat, base, keys, verb, trigger, ic=icon):
    bunch(
        cat,
        base,
        [
            (x, label(x), verb + " " + label(x) + ".", ic(x), rank(x), trigger(x))
            for x in sorted(keys)
        ],
    )


def stats(t, x, n=1):
    return trig(
        "location",
        player=player(
            {
                "minecraft:type_specific/player": {
                    "stats": [
                        {
                            "type": "minecraft:" + t,
                            "stat": "minecraft:" + x,
                            "value": {"min": n},
                        }
                    ]
                }
            }
        ),
    )


def ent(x):
    return {
        "type": "minecraft:entity_properties",
        "entity": "this",
        "predicate": {"minecraft:entity_type": "minecraft:" + x},
    }


def mobicon(x):
    return (
        x + "_spawn_egg"
        if x + "_spawn_egg" in item_registry
        else "dragon_head"
        if x == "ender_dragon"
        else "nether_star"
    )


# Indexed ray samples at one-eighth block intervals.
sights = sorted(
    set(block_registry) - ops - set(["cave_air", "void_air", "end_gateway_unused"])
)
blocks("transparent", ["air", "cave_air", "void_air"])


def sight(l, r):
    k = f"sight/a{l}_{r}"
    if r - l <= 6:
        lines = [
            "execute if block ~ ~ ~ minecraft:"
            + x
            + " run return run "
            + grant("look/" + x)
            for x in sights[l:r]
        ]
    else:
        m = (l + r) // 2
        blocks(k, sights[l:m])
        lines = [
            "execute if block ~ ~ ~ #fieldnotes:"
            + k
            + " run return run function fieldnotes:"
            + sight(l, m),
            "function fieldnotes:" + sight(m, r),
        ]
    fn(k, lines)
    return k


rootSight = sight(0, len(sights))
fn(
    "ray",
    [
        "execute unless block ~ ~ ~ #fieldnotes:transparent run return run function fieldnotes:"
        + rootSight,
        "scoreboard players remove @s fn.ray 1",
        "execute if score @s fn.ray matches 1.. positioned ^ ^ ^0.125 run function fieldnotes:ray",
    ],
)
fn(
    "scan",
    [
        "scoreboard players set @s fn.ray 48",
        "execute anchored eyes positioned ^ ^ ^0.05 anchored feet run function fieldnotes:ray",
    ],
)
rows(
    "look",
    adv,
    sights,
    "Aim within six blocks at the block space occupied by",
    lambda x: None,
)
mineable = [
    x
    for x in sights
    if x
    not in "water lava fire soul_fire bedrock end_portal end_gateway nether_portal end_portal_frame reinforced_deepslate trial_spawner vault bubble_column powder_snow piston_head frosted_ice".split()
    and not x.startswith("potted_")
]
mineable += ["reinforced_deepslate", "trial_spawner", "vault"]
rows("mine", story, mineable, "Mine", lambda x: stats("mined", x))
placeable = {info[x][2] for x in items if info[x][2] != "-"} | {
    x
    for x in sights
    if ("_wall_" in x or x.startswith("wall_")) and block_registry[x][0] in items
}
rows("place", story, placeable, "Place", lambda x: trig("placed_block", location=at(x)))
for c, v in [("dropped", "Drop"), ("picked_up", "Pick up a dropped stack of")]:
    rows(c, story, items, v, lambda x: stats(c, x))
rows(
    "used",
    story,
    [
        x
        for x in items
        if info[x][2] != "-"
        or x in tools
        or x.endswith(("_boat", "_raft", "_minecart", "_bucket"))
        or x
        in "snowball egg ender_pearl ender_eye experience_bottle wind_charge firework_rocket painting item_frame glow_item_frame armor_stand lead name_tag fire_charge spyglass goat_horn".split()
    ],
    "Record a use in Statistics for",
    lambda x: stats("used", x),
)
for x in tools:
    mx = int(item_registry[x][1])
    bunch(
        "wear/" + x,
        "fieldnotes:gear/" + x,
        [
            (
                str(n),
                label(x) + " " + str(n),
                f"Change the durability of {label(x)} to {n} of {mx}.",
                x,
                "challenge"
                if n == 1
                else "goal"
                if n == 0 or n in (2, 3, 5, 10)
                else "task",
                trig("item_durability_changed", item={"items": x}, durability=n),
            )
            for n in range(mx - 1, -1, -1)
            if not (x == "elytra" and n == 0)
        ],
    )
for x in items:
    if info[x][1] != "true" or x.endswith("_bucket"):
        continue
    bunch(
        "food/" + x,
        hus,
        [
            (
                str(n),
                label(x) + " " + str(n),
                f"Eat {label(x)} starting at {n}/20 hunger.",
                x,
                "challenge"
                if n == 0 or rank(x) == "challenge"
                else "goal"
                if n < 4
                else "task",
                trig(
                    "consume_item",
                    item={"items": x},
                    player=player({"minecraft:nbt": "{foodLevel:" + str(n) + "}"}),
                ),
            )
            for n in range(
                21
                if x
                in [
                    "golden_apple",
                    "enchanted_golden_apple",
                    "chorus_fruit",
                    "honey_bottle",
                ]
                else 20
            )
        ],
    )
for x in "dirt grass_block oak_log oak_planks cobblestone stone cobbled_deepslate granite gravel sand glass wheat wheat_seeds apple bread potato carrot rotten_flesh bone string egg stick torch coal flint iron_ingot copper_ingot gold_ingot lapis_lazuli redstone emerald diamond obsidian ender_pearl paper leather brick gunpowder arrow snowball feather sugar_cane netherrack slime_ball bamboo oak_sapling dried_kelp kelp melon_slice pumpkin sandstone".split():
    bunch(
        "count/" + x,
        field("collect/" + x),
        [
            (
                str(n),
                str(n) + " " + label(x),
                f"Have a stack of exactly {n} × {label(x)}.",
                x,
                tier(n, 32, 64) if x in ["diamond", "emerald", "obsidian"] else "task",
                trig("inventory_changed", items=[{"items": x, "count": n}]),
            )
            for n in range(2, int(info[x][0]) + 1)
        ],
    )
bunch(
    "slots",
    story,
    [
        (
            str(n),
            "Slot " + str(n),
            f"Have {n} occupied inventory slots, including equipment.",
            "chest",
            tier(n, 36, 41),
            trig("inventory_changed", slots={"occupied": n}),
        )
        for n in range(1, 42)
    ],
)
biomes = [
    k.split("/")[-1][:-5]
    for k in resource_order
    if k.startswith("data/minecraft/worldgen/biome/")
    and k.endswith(".json")
    and not k.endswith("/the_void.json")
]
rows(
    "biome",
    adv,
    biomes,
    "Visit",
    lambda x: trig(
        "location", player=player({"minecraft:location": {"biomes": "minecraft:" + x}})
    ),
    lambda x: "compass",
)
for cat, verb, tr in [
    ("hit", "Hit", "player_hurt_entity"),
    ("kill", "Defeat", "player_killed_entity"),
]:
    rows(
        cat,
        adv,
        [x for x in names if x != "creaking"],
        "During Survival, " + verb.lower(),
        lambda x: trig(tr, entity=ent(x)),
        mobicon,
    )
for cat, verb in [
    ("near", "Get within three blocks of"),
    ("watch", "Look directly at"),
]:
    rows(
        cat,
        adv,
        names,
        verb,
        lambda x: (
            trig(
                "location",
                player=player(
                    {
                        "minecraft:type_specific/player": {
                            "looking_at": {"minecraft:entity_type": "minecraft:" + x}
                        }
                    }
                ),
            )
            if cat == "watch"
            else None
        ),
        mobicon,
    )
functions["scan"] += "".join(
    "execute if entity @e[type=minecraft:"
    + x
    + ",distance=..3,limit=1] run "
    + grant("near/" + x)
    + "\n"
    for x in names
)
damages = [
    k.split("/")[-1][:-5]
    for k in resource_order
    if k.startswith("data/minecraft/damage_type/")
    and k.endswith(".json")
    and k.split("/")[-1][:-5]
    not in "generic generic_kill player_attack dry_out mace_smash outside_border unattributed_fireball thorns".split()
]
for x in damages:
    src = {"tags": [{"id": "minecraft:" + x, "expected": True}]}
    put(
        "hurt/" + x,
        adv,
        label(x),
        "Take damage from " + label(x) + ".",
        "shield",
        rank(x),
        trig("entity_hurt_player", damage={"type": src, "taken": {"min": 0.01}}),
    )
    if x not in ["ender_pearl", "thrown", "wind_charge", "mob_attack_no_aggro", "spit"]:
        put(
            "death/" + x,
            field("hurt/" + x),
            "Fatal " + label(x),
            "Die from " + label(x) + ".",
            "skeleton_skull",
            "challenge"
            if rank(x) == "challenge"
            or x in ["starve", "lightning_bolt", "falling_anvil", "dragon_breath"]
            else "goal",
            trig("entity_killed_player", killing_blow=src),
        )
bunch(
    "fall",
    adv,
    [
        (
            str(n),
            str(n) + " blocks",
            f"Fall at least {n} blocks in one drop.",
            "feather",
            tier(n, 20, 100),
            trig("fall_from_height", distance={"y": {"min": n}}),
        )
        for n in range(1, 385)
    ],
)
functions["load"] += "scoreboard objectives add fn.ray dummy\n"
functions["player"] += (
    "execute if score @s fn.play matches 1 run function fieldnotes:scan\n"
)


# One-offs and compound challenges
def joke(k, t, d, i, c=None, hard=False):
    return put("joke/" + k, adv, t, d, i, "challenge" if hard else "task", c)


def check(k, t, d, i, cond, hard=False):
    joke(k, t, d, i, None, hard)
    return "execute " + cond + " run " + grant("joke/" + k)


def own(x, n=1):
    return trig("inventory_changed", items=[{"items": x, "count": {"min": n}}])


def statset(t, xs):
    return {x: stats(t, x)["do"] for x in xs}


def anyof(k, t, d, i, criteria):
    joke(k, t, d, i, criteria)
    advancements["joke/" + k]["requirements"] = [list(criteria)]


joke(
    "money",
    "Financial Independence",
    "Obtain one emerald. Retire immediately.",
    "emerald",
    own("emerald"),
)
joke(
    "rich",
    "Generational Wealth",
    "Hold two emeralds in one stack. Hire an accountant.",
    "emerald_block",
    own("emerald", 2),
)
joke(
    "optimize",
    "Premature Optimization",
    "Craft a second crafting table. Now they can collaborate.",
    "crafting_table",
    stats("crafted", "crafting_table", 2),
)
anyof(
    "leaves",
    "Deforestation",
    "Break a leaf block. Think of the paperwork.",
    "oak_leaves",
    statset("mined", [x for x in mineable if x.endswith("_leaves")]),
)
anyof(
    "sapling",
    "Reforestation",
    "Plant a sapling. The forest accepts your apology.",
    "oak_sapling",
    {
        x: trig("placed_block", location=at(x))["do"]
        for x in "spruce_sapling poplar_sapling oak_sapling pale_oak_sapling jungle_sapling acacia_sapling dark_oak_sapling cherry_sapling birch_sapling".split()
        if x in placeable
    },
)
joke(
    "balance",
    "A Balanced Diet",
    "Eat while perched on a fence. Chew carefully.",
    "bread",
    trig(
        "consume_item",
        item={
            "items": [
                x for x in items if info[x][1] == "true" and not x.endswith("_bucket")
            ]
        },
        player=player(
            {"minecraft:stepping_on": {"block": {"blocks": "#minecraft:fences"}}}
        ),
    ),
)
joke(
    "floor",
    "The Floor Is Made of Floor",
    "Look straight down. The rumors were true.",
    "stone",
)
joke(
    "sky",
    "Things Are Looking Up",
    "Look straight up. Keep your mouth closed.",
    "feather",
)
joke(
    "object",
    "Object Permanence",
    "Look at a crafting table and then look away. It lives on.",
    "crafting_table",
)
joke(
    "labor",
    "Manual Labor",
    "Finish mining stone with an empty main hand. Union dues waived.",
    "stone",
)
joke(
    "plumbing",
    "Indoor Plumbing",
    "Empty a water bucket under a low solid roof. Some assembly required.",
    "water_bucket",
)
joke(
    "consequence",
    "The Consequences of My Actions",
    "Take fall damage within five seconds of jumping. Gravity remembers.",
    "leather_boots",
)
joke(
    "sun",
    "Biblically Accurate Minecraft",
    "Look up into clear open daylight near noon. Squint.",
    "sunflower",
)
joke(
    "turn",
    "Character Development",
    "Face north, then turn to face south. A complete reversal.",
    "compass",
)
joke(
    "tax",
    "Tax Evasion",
    "Get close to a wandering trader, then leave the area.",
    "emerald",
)
joke(
    "social",
    "Social Distancing",
    "Sprint away after getting within three blocks of a zombie.",
    "rotten_flesh",
)
joke(
    "industry",
    "The Industrial Revolution",
    "Stand between two lit furnaces, one on each side.",
    "furnace",
)
joke(
    "wage",
    "Minimum Wage",
    "Earn your first XP point. Benefits pending.",
    "experience_bottle",
)
joke(
    "unemployed",
    "Unemployment",
    "Spend ten seconds next to a crafting table without opening one.",
    "crafting_table",
)
advancements["attendance/join"]["display"].update(
    title="Participation Trophy", description="Exist. We checked twice."
)
blocks("tables", ["crafting_table"])
resources["predicate/noon"] = {
    "type": "minecraft:time_check",
    "clock": "minecraft:overworld",
    "value": {"min": 5600, "max": 6400},
    "period": 24000,
}
resources["predicate/clear"] = {"type": "minecraft:weather_check", "raining": False}
resources["predicate/sky"] = {
    "type": "minecraft:location_check",
    "predicate": {"can_see_sky": True},
}
resources["tags/damage_type/fall"] = {"values": ["minecraft:fall"]}
triggered = {
    "minedstone": "minecraft.mined:minecraft.stone",
    "bucket": "minecraft.used:minecraft.water_bucket",
    "table": "minecraft.custom:minecraft.interact_with_crafting_table",
    "taken": "minecraft.custom:minecraft.damage_taken",
}
for o in "cycle stared jumpclock north job trader zombie wait still".split() + list(
    triggered
):
    functions["load"] += (
        "scoreboard objectives add fn." + o + " " + triggered.get(o, "dummy") + "\n"
    )

# Mark a crafting table hit, then compare the next scan.
for k, v in list(functions.items()):
    if k.startswith("sight/") and " minecraft:crafting_table " in v:
        functions[k] = (
            "execute if block ~ ~ ~ minecraft:crafting_table run scoreboard players set @s fn.stared 1\n"
            + v
        )
functions["scan"] = (
    "execute if score @s fn.stared matches 1 run scoreboard players set @s fn.stared 2\n"
    + functions["scan"]
    + "execute if score @s fn.stared matches 2 run "
    + grant("joke/object")
    + "\nexecute if score @s fn.stared matches 2 run scoreboard players reset @s fn.stared\n"
)
fast = [
    "execute if score @s fn.j matches 1.. run scoreboard players set @s fn.jumpclock 100",
    "execute if score @s fn.jumpclock matches 1.. run scoreboard players remove @s fn.jumpclock 1",
    "execute if score @s fn.minedstone matches 1.. unless items entity @s weapon.mainhand * run "
    + grant("joke/labor"),
    "execute if score @s fn.minedstone matches 1.. run scoreboard players set @s fn.minedstone 0",
]
for n in range(2, 7):
    fast.append(
        "execute if score @s fn.bucket matches 1.. unless block ~ ~"
        + str(n)
        + " ~ #fieldnotes:transparent run "
        + grant("joke/plumbing")
    )
fast += [
    "execute if score @s fn.bucket matches 1.. run scoreboard players set @s fn.bucket 0",
    "execute if score @s fn.fast > @s fn.wasfast if score @s fn.zombie matches 1 unless entity @e[type=zombie,distance=..10] run "
    + grant("joke/social"),
]
# Reset the fall event immediately after dispatch to allow future attempts.
advancements["joke/consequence"]["criteria"] = trig(
    "entity_hurt_player",
    damage={
        "type": {"tags": [{"id": "minecraft:fall", "expected": True}]},
        "taken": {"min": 0.01},
    },
    player={
        "type": "minecraft:entity_scores",
        "entity": "this",
        "scores": {"fn.jumpclock": {"min": 1}},
    },
)
slow = [
    "function fieldnotes:scan",
    "scoreboard players set @s fn.cycle 0",
    "execute if entity @s[x_rotation=89..90] run " + grant("joke/floor"),
    "execute if entity @s[x_rotation=-90..-89] run " + grant("joke/sky"),
    "execute if dimension minecraft:overworld if entity @s[x_rotation=-90..-75] if predicate fieldnotes:sky if predicate fieldnotes:clear if predicate fieldnotes:noon run "
    + grant("joke/sun"),
    "execute if entity @s[y_rotation=165..-165] run scoreboard players set @s fn.north 1",
    "execute if score @s fn.north matches 1 if entity @s[y_rotation=-15..15] run "
    + grant("joke/turn"),
    "execute if entity @e[type=wandering_trader,distance=..3,limit=1] run scoreboard players set @s fn.trader 1",
    "execute if score @s fn.trader matches 1 unless entity @e[type=wandering_trader,distance=..12] run "
    + grant("joke/tax"),
    "execute if entity @e[type=zombie,distance=..3,limit=1] run scoreboard players set @s fn.zombie 1",
    "execute if entity @s[level=1..] run " + grant("joke/wage"),
    "execute store result score @s fn.wait run experience query @s points",
    "execute if score @s fn.wait matches 1.. run " + grant("joke/wage"),
    "scoreboard players set @s fn.still 0",
]
for a, b in [("~1 ~ ~", "~-1 ~ ~"), ("~ ~ ~1", "~ ~ ~-1")]:
    slow.append(
        f"execute if block {a} furnace[lit=true] if block {b} furnace[lit=true] run "
        + grant("joke/industry")
    )
    for p in [a, b]:
        slow.append(
            "execute if block "
            + p
            + " crafting_table run scoreboard players set @s fn.still 1"
        )
slow += [
    "execute if score @s fn.still matches 1 run scoreboard players add @s fn.job 1",
    "execute if score @s fn.still matches 0 run scoreboard players set @s fn.job 0",
    "execute if score @s fn.table matches 1.. run scoreboard players set @s fn.job 0",
    "scoreboard players set @s fn.table 0",
    "execute if score @s fn.job matches 26.. run " + grant("joke/unemployed"),
]
for k, t, d, i, cond in [
    (
        "roof",
        "The Upstairs Tourist",
        "Stand on the Nether roof in a carved pumpkin at half a heart.",
        "carved_pumpkin",
        "if dimension minecraft:the_nether if score @s fn.y matches 128.. if score @s fn.hp matches 1 if items entity @s armor.head carved_pumpkin",
    ),
    (
        "void",
        "Frequent Faller",
        "Glide below Y 0 in the End with an Elytra and a totem in your offhand.",
        "elytra",
        "if dimension minecraft:the_end if score @s fn.y matches ..-1 if items entity @s armor.chest elytra if items entity @s weapon.offhand totem_of_undying if predicate fieldnotes:flying",
    ),
    (
        "accountant",
        "Audit at Rock Bottom",
        "Carry exactly 37 dirt in your main hand at Overworld Y -59 with 30 levels and no armor.",
        "dirt",
        'if dimension minecraft:overworld if score @s fn.y matches -59 if score @s fn.xp matches 30.. if score @s fn.armor matches 0 if entity @s[nbt={SelectedItem:{id:"minecraft:dirt",count:37}}]',
    ),
    (
        "lunch",
        "A Light Snack",
        "Hold a cake within six blocks of a Warden with no armor and at most two food points.",
        "cake",
        "if entity @e[type=warden,distance=..6] if score @s fn.armor matches 0 if score @s fn.food matches ..2 if items entity @s weapon.mainhand cake",
    ),
    (
        "summit",
        "Room With a View",
        "Stand at Overworld Y 319 in full armor points with a spyglass and a flower in your offhand.",
        "spyglass",
        "if dimension minecraft:overworld if score @s fn.y matches 319 if score @s fn.armor matches 20 if items entity @s weapon.mainhand spyglass if items entity @s weapon.offhand #minecraft:flowers",
    ),
    (
        "egg",
        "Eggs Benedict",
        "Carry the dragon egg in the Nether with a fried chicken dinner in your offhand.",
        "dragon_egg",
        "if dimension minecraft:the_nether if items entity @s weapon.mainhand dragon_egg if items entity @s weapon.offhand cooked_chicken",
    ),
]:
    slow.append(check(k, t, d, i, cond, True))
for x in [
    "warden",
    "ender_dragon",
    "wither",
    "elder_guardian",
    "ravager",
    "blaze",
    "ghast",
    "creeper",
    "evoker",
    "phantom",
    "piglin_brute",
    "breeze",
    "shulker",
    "witch",
    "iron_golem",
    "enderman",
    "wither_skeleton",
    "skeleton",
    "zombie",
    "spider",
]:
    for item in [
        "wooden_hoe",
        "dandelion",
        "cod",
        "stick",
        "snowball",
        "poisonous_potato",
    ]:
        put(
            "duel/" + x + "/" + item,
            field("kill/" + x),
            label(x) + " vs " + label(item),
            f"Defeat {label(x)} while holding {label(item)} in your main hand.",
            item,
            "challenge",
            trig(
                "player_killed_entity",
                entity=ent(x),
                player=player({"minecraft:equipment": {"mainhand": {"items": item}}}),
            ),
        )
pred("flying", {"minecraft:flags": {"is_flying": True}})
fn("slow", slow)
functions["player"] = (
    "\n".join(fast)
    + "\n"
    + functions["player"].replace(
        "execute if score @s fn.play matches 1 run function fieldnotes:scan",
        "scoreboard players add @s fn.cycle 1\nexecute if score @s fn.cycle matches 8.. run function fieldnotes:slow",
    )
)
for n in range(28000, len(advancements), 1000):
    put(
        "meta/n" + str(n),
        join,
        "Counting Toasts " + str(n),
        f"Earn {n:,} Advancement Master advancements excluding counting milestones.",
        "enchanted_book",
        "challenge",
    )
    functions["meta"] += (
        f"execute if score @s fn.total matches {n}.. unless entity @s[advancements={{fieldnotes:meta/n{n}=true}}] run "
        + grant("meta/n" + str(n))
        + "\n"
    )
for k in set(advancements) - prior:
    if not k.startswith("meta/"):
        advancements[k]["rewards"] = {"function": field("count")}
