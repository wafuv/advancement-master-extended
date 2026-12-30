from itertools import product
from .inventory import tick_checks
from .origins import names, trig
from .interactions import icon, label, steps, tools
from .milestones import (
    resources,
    functions,
    adv,
    fn,
    grant,
    hus,
    lookup,
    neat,
    pred,
    story,
    tier,
)
from .activities import biomes, ent, mobicon, rank, sights
from .inventory import (
    add_challenge,
    award,
    cond,
    copyid,
    dynamic,
    get,
    inc,
    mc,
    number,
    objective,
    op,
    second_checks,
    interval_checks,
    st,
    sub,
    withdata,
)
from .counters import files, vanilla


def perf(s):
    return "execute " + s


objective("seconds boots oldboots lastshoe posIdle stilltime numhits lastslot seq")
tick_checks += [
    inc("seconds"),
    "execute if score @s fn.seconds matches 20.. run function fieldnotes:second6",
]
second_checks.append(st("seconds", 0))


# The first sample resets the stillness timer. Player position is compared at full NBT precision.
def userkey():
    return [
        "execute unless score @s fn.seq matches 1.. run scoreboard players add #players fn.seq 1",
        "execute unless score @s fn.seq matches 1.. run scoreboard players operation @s fn.seq = #players fn.seq",
        "execute store result storage fieldnotes:live who int 1 run scoreboard players get @s fn.seq",
    ]


fn(
    "still6",
    [
        "$execute store success score @s fn.posIdle run data modify storage fieldnotes:people p$(who) set from entity @s Pos"
    ],
)
tick_checks[:0] = userkey() + [
    withdata("still6"),
    "execute if score @s fn.posIdle matches 1 run " + st("stilltime", 0),
    "execute if score @s fn.posIdle matches 0 run " + inc("stilltime"),
]
for n in [1, 3, 5, 10, 15, 30, 45, 60, 120, 300, 600, 1200, 1800, 3600]:
    add_challenge(
        "idle/" + str(n),
        str(n) + "s Still",
        f"Keep your exact position unchanged for {n} seconds of game time.",
        "clock",
        tier(n, 60, 600),
        cat="time",
        par=adv,
    )
    tick_checks.append(award(cond("stilltime", 20 * n), "idle/" + str(n)))
# ground index and boots sampled together
shoes = [
    "bare",
    "leather",
    "copper",
    "chainmail",
    "iron",
    "golden",
    "diamond",
    "netherite",
]
shoes6 = [
    st("boots", -1),
    "execute unless items entity @s armor.feet * run " + st("boots", 0),
]
for i, m in enumerate(shoes):
    ic = m + "_boots" if i else "rabbit_foot"
    if i:
        shoes6.append(
            f"execute if items entity @s armor.feet {ic} run " + st("boots", i)
        )
    for b in steps:
        if b == "powder_snow" and m != "leather":
            continue
        add_challenge(
            "shoe/" + m + "/" + b,
            neat(m) + " · " + label(b),
            "Stand on "
            + label(b)
            + (" in " + label(ic) + "." if i else " with an empty boots slot."),
            ic,
            rank(b) if i != 7 else "goal",
            cat="boots",
            par=adv,
        )
    fn(
        "shoe/" + m,
        [
            mc(lookup),
            "$PLACE".replace(
                "$PLACE",
                "function fieldnotes:shoe/" + m + "_grant with storage fieldnotes:tmp",
            ),
        ],
    )
    fn("shoe/" + m + "_grant", ["$" + grant("shoe/" + m + "/$(block)")])
shoes6 += (
    [
        "execute unless score @s fn.b = @s fn.lastshoe run scoreboard players reset @s fn.oldboots"
    ]
    + [
        f"execute if score @s fn.boots matches {i} unless score @s fn.boots = @s fn.oldboots run function fieldnotes:shoe/{m}"
        for i, m in enumerate(shoes)
    ]
    + [op("lastshoe", "b"), op("oldboots", "boots")]
)
functions["ground"] += (
    "execute if score @s fn.b matches 0.. run " + sub("shoes", shoes6) + "\n"
)
# Armor combinations via a four-digit base ten index.
slots6 = ["head", "chest", "legs", "feet"]
sufs = ["helmet", "chestplate", "leggings", "boots"]
mats = [shoes[1:] + ["turtle"]] + [shoes[1:]] * 3
objective("combo lastcombo piece fitted")
outfit = [st("combo", 0), st("fitted", 0)]
for j, (slot, suf, opts) in enumerate(zip(slots6, sufs, mats)):
    for num, m in enumerate(opts, 1):
        outfit += [
            "execute if items entity @s armor."
            + slot
            + " "
            + m
            + "_"
            + suf
            + " run "
            + inc("combo", num * 10 ** (3 - j))
        ]
    outfit.append(
        "execute if items entity @s armor." + slot + " * run " + inc("fitted")
    )
for parts in product(*mats):
    code = "".join(str(opts.index(m) + 1) for opts, m in zip(mats, parts))
    add_challenge(
        "outfit/" + code,
        "/".join(p[:2].upper() for p in parts),
        "Equip " + ", ".join(label(m + "_" + suf) for suf, m in zip(sufs, parts)) + ".",
        parts[0] + "_helmet",
        "challenge" if parts.count("netherite") >= 3 else "goal",
        cat="outfit",
        par=story,
    )
outfit += [
    "execute if score @s fn.fitted matches 4 unless score @s fn.combo = @s fn.lastcombo run "
    + number("combo", "outfit"),
    op("lastcombo", "combo"),
]
interval_checks.append(sub("dress", outfit))
dual = [
    "torch",
    "shield",
    "totem_of_undying",
    "spyglass",
    "clock",
    "compass",
    "bread",
    "diamond",
    "dirt",
    "poppy",
    "stick",
    "ender_pearl",
    "water_bucket",
    "map",
    "arrow",
    "flint_and_steel",
    "goat_horn",
    "carrot",
    "cooked_beef",
    "fishing_rod",
    "snowball",
    "golden_apple",
    "firework_rocket",
    "trident",
    "mace",
    "bow",
    "crossbow",
    "shears",
    "brush",
    "book",
    "bone",
    "egg",
] + [
    x
    for x in tools
    if x.endswith(("_axe", "_pickaxe", "_sword", "_hoe", "_shovel", "_spear"))
]
resources["tags/item/dual"] = {"values": dual}
for x, y in product(dual, repeat=2):
    add_challenge(
        "dual/" + x + "/" + y,
        label(x) + " + " + label(y),
        "Hold " + label(x) + " in your main hand and " + label(y) + " in your offhand.",
        x,
        rank(x + y),
        cat="offhand",
    )
interval_checks.append(
    "execute if items entity @s weapon.mainhand #fieldnotes:dual if items entity @s weapon.offhand #fieldnotes:dual run "
    + sub(
        "hands",
        [
            copyid("entity @s SelectedItem.id"),
            "data modify storage fieldnotes:live off set string entity @s equipment.offhand.id 10",
            dynamic("both", "dual/$(item)/$(off)"),
        ],
    )
)
# Actual biome and exact elevation.
for b in biomes:
    low, high = (
        (-64, 319)
        if b
        not in "nether_wastes warped_forest soul_sand_valley basalt_deltas crimson_forest the_end end_highlands small_end_islands end_midlands end_barrens".split()
        else (0, 255)
    )
    # Sample actual biome on crossing a height, including vertical cave biomes. Requirements use only naturally encountered pairs.
    for y in range(low, high + 1):
        if b in ("deep_dark", "lush_caves", "dripstone_caves") and y > 64:
            continue
        if b == "deep_dark" and y > 0:
            continue
        add_challenge(
            f"survey/{b}/{y}",
            neat(b) + " Y " + str(y),
            f"Have your feet at Y {y} in {neat(b)}.",
            "compass",
            rank(b) if y < 250 else "goal",
            cat="map",
            par=adv,
        )
    interval_checks.append(
        f"execute if score @s fn.y matches {low}..{high} if biome ~ ~ ~ minecraft:{b} run "
        + sub(
            "survey/" + b,
            [
                "execute store result storage fieldnotes:live yy int 1 run scoreboard players get @s fn.y",
                dynamic("survey/" + b, "survey/" + b + "/$(yy)"),
            ],
        )
    )


# Check block two above feet and all six face-adjacent ores.
def ceiling(l, r):
    key = f"above/{l}_{r}"
    if r - l <= 6:
        lines = [
            "execute if block ~ ~ ~ " + x + " run return run " + grant("above/" + x)
            for x in sights[l:r]
        ]
    else:
        mid = (l + r) // 2
        tg = f"sight/a{l}_{r}"
        lines = [
            "execute if block ~ ~ ~ #fieldnotes:"
            + tg
            + " run return run function fieldnotes:"
            + ceiling(l, mid),
            mc(ceiling(mid, r)),
        ]
    fn(key, lines)
    return key


for x in sights:
    add_challenge(
        "above/" + x,
        label(x),
        "Have " + label(x) + " exactly two blocks above your feet.",
        icon(x),
        rank(x),
        cat="map",
        par=adv,
    )
interval_checks.append(
    "execute positioned ~ ~2 ~ unless block ~ ~ ~ #fieldnotes:transparent run "
    + mc(ceiling(0, len(sights)))
)
for x in [x for x in sights if x.endswith("_ore") or x == "ancient_debris"]:
    add_challenge(
        "ore/" + x,
        label(x),
        "Stand with your feet in a block space sharing a face with " + label(x) + ".",
        icon(x),
        rank(x),
        cat="map",
        par=adv,
    )
    for a in ["~1 ~ ~", "~-1 ~ ~", "~ ~1 ~", "~ ~-1 ~", "~ ~ ~1", "~ ~ ~-1"]:
        interval_checks.append(award("if block " + a + " " + x, "ore/" + x))
# Exact encounter radii, species and unique groups.
for x in names:
    sel = "@e[type=" + x + ",distance=.."
    for radius in [1, 5, 10, 25]:
        k = "distance/" + x + "/" + str(radius)
        add_challenge(
            k,
            neat(x) + " " + str(radius),
            f"Get within {radius} blocks of {neat(x)}, measured between positions.",
            mobicon(x),
            rank(x),
            cat="mob",
            par=adv,
        )
        second_checks.append(award("if entity " + sel + str(radius) + ",limit=1]", k))
    if x != "ender_dragon":
        checks = [get("numhits", "execute if entity " + sel + "25]")]
        for n in [2, 3, 5, 10]:
            k = f"crowd/{x}/{n}"
            add_challenge(
                k,
                str(n) + " × " + neat(x),
                f"Have at least {n} mobs of type {neat(x)} within 25 blocks.",
                mobicon(x),
                tier(n, 3, 10),
                cat="mob",
                par=adv,
            )
            checks.append(award(cond("numhits", str(n) + ".."), k))
        second_checks.append(
            "execute if entity " + sel + "25,limit=1] run " + sub("crowd/" + x, checks)
        )
for x, v in vanilla("husbandry/bred_all_animals").items():
    x = x.split(":")[-1]
    add_challenge(
        "breed/" + x,
        neat(x),
        "Breed " + neat(x) + ".",
        mobicon(x),
        rank(x),
        {"pair": v},
        cat="mob",
        par=hus,
    )
for x in "armadillo axolotl bee camel cat chicken cow donkey fox goat hoglin horse llama mooshroom mule nautilus ocelot panda pig piglin polar_bear rabbit sheep sniffer strider turtle villager wolf zombie zombie_villager zombified_piglin drowned husk zoglin dolphin squid glow_squid".split():
    k = "young/" + x
    pred(k, {"minecraft:flags": {"is_baby": True}})
    add_challenge(
        k,
        "Baby " + neat(x),
        "Get within five blocks of a baby " + neat(x) + ".",
        mobicon(x),
        rank(x),
        cat="mob",
        par=hus,
    )
    second_checks.append(
        award(
            "if entity @e[type="
            + x
            + ",distance=..5,predicate=fieldnotes:"
            + k
            + ",limit=1]",
            k,
        )
    )
for x in "cat chicken cow frog pig wolf zombie_nautilus".split():
    for v in files(x + "_variant"):
        k = "variant/" + x + "/" + v
        add_challenge(
            k,
            neat(v) + " " + neat(x),
            "Get within five blocks of the " + neat(v) + " variant of " + neat(x) + ".",
            mobicon(x),
            rank(x),
            cat="mob",
            par=hus,
        )
        second_checks.append(
            award(
                "if entity @e[type="
                + x
                + ',distance=..5,nbt={variant:"minecraft:'
                + v
                + '"},limit=1]',
                k,
            )
        )
for i, color in enumerate(
    "white orange magenta light_blue yellow lime pink gray light_gray cyan purple blue brown green red black".split()
):
    k = "wool/" + color
    add_challenge(
        k,
        neat(color) + " Sheep",
        "Get within five blocks of a " + neat(color) + " sheep.",
        color + "_wool",
        cat="mob",
        par=hus,
    )
    second_checks.append(
        award(
            "if entity @e[type=sheep,distance=..5,nbt={Color:" + str(i) + "b},limit=1]",
            k,
        )
    )
for trade in "armorer butcher cartographer cleric farmer fisherman fletcher leatherworker librarian mason nitwit none shepherd toolsmith weaponsmith".split():
    for kind in "desert jungle plains savanna snow swamp taiga".split():
        k = "village/" + trade + "/" + kind
        add_challenge(
            k,
            neat(kind) + " " + neat(trade),
            "Get within five blocks of a "
            + neat(kind)
            + " villager with profession "
            + neat(trade)
            + ".",
            "emerald",
            rank(kind),
            cat="mob",
            par=adv,
        )
        second_checks.append(
            award(
                'if entity @e[type=villager,distance=..5,nbt={VillagerData:{profession:"minecraft:'
                + trade
                + '",type:"minecraft:'
                + kind
                + '"}},limit=1]',
                k,
            )
        )
for x in "bee blaze bogged breeze camel_husk cave_spider creaking creeper dolphin drowned elder_guardian ender_dragon enderman endermite evoker fox ghast goat guardian hoglin husk iron_golem llama magma_cube panda parched phantom piglin piglin_brute pillager polar_bear pufferfish ravager shulker silverfish skeleton slime spider stray trader_llama vex vindicator warden witch wither wither_skeleton wolf zoglin zombie zombie_nautilus zombie_villager zombified_piglin".split():
    for cat in ["attacked", "slain"]:
        c = (
            trig(
                "entity_hurt_player",
                damage={
                    "source_entity": {"minecraft:entity_type": "minecraft:" + x},
                    "taken": {"min": 0.01},
                },
            )
            if cat == "attacked"
            else trig("entity_killed_player", entity=ent(x))
        )
        add_challenge(
            cat + "/" + x,
            neat(x),
            ("Take damage from " if cat == "attacked" else "Be killed by ")
            + neat(x)
            + ".",
            mobicon(x),
            rank(x) if cat == "attacked" else "goal",
            c,
            cat="combat",
            par=adv,
        )
