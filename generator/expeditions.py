from collections import defaultdict
import json
from .origins import z
from .origins import advancements, asset, trig
from .registry import block_registry, recipes
from .extensions import EXTRA
from .interactions import items, label
from .milestones import functions, adv, fn, neat, tier
from .activities import ent, mobicon
from .inventory import (
    add_challenge,
    award,
    cond,
    event,
    get,
    inc,
    mc,
    objective,
    op,
    st,
)
from .equipment import userkey
from .pairs import (
    S,
    acts,
    call_function,
    clean_label,
    coordinate_check,
    run_if,
    effect_condition,
    held_item,
    chat_message,
    pool,
    store_result,
    score_text,
)
from . import batches  # noqa: F401  (register preceding rules)

before8 = set(advancements)
floors = "stone cobblestone moss_block oak_planks bricks deepslate glass quartz_block obsidian redstone_block lapis_block gold_block emerald_block diamond_block iron_block copper_block amethyst_block glowstone sea_lantern end_stone purpur_block crying_obsidian prismarine nether_bricks blackstone basalt hay_block bone_block dried_kelp_block slime_block packed_ice".split()
props = "crafting_table furnace smoker blast_furnace barrel chest ender_chest bookshelf chiseled_bookshelf lectern loom cartography_table smithing_table fletching_table anvil stonecutter enchanting_table grindstone composter cauldron dispenser dropper observer hopper note_block jukebox target crafter beacon lodestone respawn_anchor beehive".split()
missions = []


def add_mission(k, what, ic, tr):
    missions.append((k, what, ic, tr))


for x in "piston beacon anvil ender_chest observer enchanting_table rail jukebox hopper fire_charge".split():
    assert "data/minecraft/recipe/" + x + ".json" in z.namelist()
    add_mission(
        "craft_" + x,
        "Craft " + label(x),
        x,
        trig("recipe_crafted", recipes=["minecraft:" + x]),
    )
for x in "zombie skeleton creeper blaze enderman guardian witch phantom warden wither".split():
    add_mission(
        "kill_" + x,
        "Get kill credit for " + neat(x),
        mobicon(x),
        trig("player_killed_entity", entity=ent(x)),
    )
for x in "pig cow chicken sheep bee".split():
    add_mission(
        "breed_" + x,
        "Breed " + neat(x),
        mobicon(x),
        trig("bred_animals", parent=ent(x)),
    )
for x in "golden_apple pufferfish rabbit_stew honey_bottle pumpkin_pie".split():
    v = "drink" if x == "honey_bottle" else "eat"
    add_mission(
        v + "_" + x,
        v.title() + " " + label(x),
        x,
        trig("consume_item", item={"items": x}),
    )
add_mission("trade", "Trade with a villager", "emerald", trig("villager_trade"))
add_mission(
    "enchant", "Enchant an item at a table", "enchanted_book", trig("enchanted_item")
)
add_mission(
    "cure_villager",
    "Finish curing a zombie villager",
    "golden_apple",
    trig("cured_zombie_villager"),
)
for x in ["wolf", "cat"]:
    add_mission(
        "tame_" + x, "Tame " + neat(x), mobicon(x), trig("tame_animal", entity=ent(x))
    )
for x in ["cod", "salmon"]:
    add_mission(
        "catch_" + x,
        "Reel in " + neat(x),
        x,
        trig("fishing_rod_hooked", item={"items": x}),
    )
add_mission(
    "use_totem", "Survive using a totem", "totem_of_undying", trig("used_totem")
)
add_mission("shoot_crossbow", "Fire a crossbow", "crossbow", trig("shot_crossbow"))
add_mission("fill_bucket", "Fill a bucket", "bucket", trig("filled_bucket"))
assert len(missions) == 40 and len(floors) == 31 and len(props) == 32
assert all(x in items and x in block_registry for x in floors + props)
mission_text = defaultdict(list)
for row in asset("library8.txt").read_text(encoding="utf8").splitlines():
    k, t, d = row.split("|")
    mission_text[k.strip()].append((clean_label(t), clean_label(d)))


def station_label(x):
    return mission_text[x][0][0]


def unique8(xx):
    assert len({station_label(x).casefold() for x in xx}) == len(xx), [
        (x, station_label(x)) for x in xx
    ]


# Keep the original 40 actions and their native milestones at their saved IDs.
for verb, tab, x in EXTRA:
    k = verb + "_" + x
    assert k not in mission_text
    if verb == "craft":
        assert recipes[x], x
        trigger = trig("recipe_crafted", recipes=["minecraft:" + r for r in recipes[x]])
        what = "Craft " + label(x)
    elif verb == "eat":
        assert x in items
        trigger = trig("consume_item", item={"items": x})
        what = "Eat " + label(x)
    elif verb == "kill":
        trigger = trig("player_killed_entity", entity=ent(x))
        what = "Get kill credit for " + neat(x)
    else:
        assert verb == "breed"
        trigger = trig("bred_animals", parent=ent(x))
        what = "Breed " + neat(x)
    mission_text[k].append((what.replace("Get kill credit for ", "Defeat "), ""))
    add_mission(k, what, x, trigger)

unique8(floors)
unique8(props)
unique8([w[0] for w in missions])
objective(
    "peek8 field8 floor8 prop8 edge8 side8 end8 "
    + " ".join("w8" + str(i) for i in range(101, 101 + len(missions)))
)


def set8(k, v):
    return "data modify " + S + k + " set value " + json.dumps(v)


def station_function(k, lines):
    fn("eight/" + k, lines)
    return mc("eight/" + k)


def with8(k):
    return mc("eight/" + k) + " with storage fieldnotes:seven"


def state8(xs, axis, offset):
    lines = [st(axis + "8", -1)]
    for i, x in enumerate(xs):
        lines.append(
            run_if(
                "if block " + offset + " " + x,
                station_function(
                    axis + "/" + x,
                    [
                        st(axis + "8", i),
                        set8(axis, station_label(x)),
                        set8(axis + "name", label(x)),
                    ],
                ),
            )
        )
    return lines


functions["load"] += "scoreboard players set #32 fn.grid7 32\n"
station_function(
    "setup",
    state8(floors, "floor", "~ ~-0.1 ~")
    + state8(props, "prop", "~1 ~ ~")
    + [
        "execute unless score @s fn.floor8 matches 0..30 run return 0",
        "execute unless score @s fn.prop8 matches 0..31 run return 0",
    ]
    + userkey()
    + [
        store_result("who", "seq"),
        "data modify " + S + "b set string entity @s equipment.offhand.id 10",
        with8("index"),
    ],
)
station_function(
    "index",
    [
        op("comb7", "floor8"),
        "scoreboard players operation @s fn.comb7 *= #32 fn.grid7",
        "scoreboard players operation @s fn.comb7 += @s fn.prop8",
        "scoreboard players operation @s fn.comb7 *= #k fn.grid7",
        "$scoreboard players operation @s fn.comb7 += #i$(b) fn.grid7",
    ]
    + functions["seven/index"].splitlines()[3:9]
    + [
        "$data modify " + S + "off set from storage fieldnotes:catalog names.$(b)",
        call_function("mask"),
        with8("resolve"),
    ],
)
station_function(
    "resolve",
    [
        call_function("read"),
        "execute if score @s fn.peek8 matches 1 run return run function fieldnotes:eight/status",
        "execute if score @s fn.test7 matches 1 run return 0",
        "scoreboard players operation @s fn.word7 += @s fn.mask7",
        "$scoreboard players operation #p$(who).$(act).$(page) fn.words7 = @s fn.word7",
        inc("field8"),
        "$scoreboard players add @s fn.w8$(act) 1",
        "$function fieldnotes:eight/win/$(act) with storage fieldnotes:seven",
    ],
)
station_function(
    "status",
    [
        run_if(cond("test7", 1), chat_message("Current setup recorded")),
        run_if(cond("test7", 0), chat_message("Current setup still available")),
    ],
)


def special8(k, t, d, ic, c, lines):
    add_challenge(k, t, d, ic, "challenge", par=adv)
    lines.append(award(c, k))


def dim8(x):
    return "if dimension minecraft:" + ("" if x == "overworld" else "the_") + x


def prop8(x):
    return "if block ~ ~-0.1 ~ " + x


def coordinate8():
    return [
        get(k + "7", f"data get entity @s Pos[{j}] 1")
        for j, k in enumerate(["xx", "yy", "zz"])
    ]


mission_conditions = [
    ("inside a mineshaft", effect_condition("mineshaft")),
    ("inside an ancient city", effect_condition("ancient_city")),
    ("at Y 300 or higher", cond("yy7", "300..")),
    ("inside an End city", effect_condition("end_city")),
    ("inside trial chambers", effect_condition("trial_chambers")),
    ("in a stronghold", effect_condition("stronghold")),
    ("in a Nether fortress", effect_condition("fortress")),
    ("in a bastion", effect_condition("bastion_remnant")),
    ("below Y -50", cond("yy7", "..-51")),
    ("inside an ocean monument", effect_condition("monument")),
    ("wearing a zombie head", held_item("armor.head", "zombie_head")),
    ("wearing a skeleton skull", held_item("armor.head", "skeleton_skull")),
    ("wearing a creeper head", held_item("armor.head", "creeper_head")),
    ("with a snowball in your main hand", held_item("weapon.mainhand", "snowball")),
    (
        "wearing a carved pumpkin in the End",
        dim8("end") + " " + held_item("armor.head", "carved_pumpkin"),
    ),
    ("while invisible", effect_condition("invisibility")),
    ("while poisoned", effect_condition("poison")),
    ("above Y 250", cond("yy7", "251..")),
    ("while glowing", effect_condition("glowing")),
    ("inside a stronghold", effect_condition("stronghold")),
    ("inside a bastion", effect_condition("bastion_remnant")),
    ("in the End", dim8("end")),
    ("inside a Nether fortress", effect_condition("fortress")),
    ("below Y -40", cond("yy7", "..-41")),
    ("on a honey block", prop8("honey_block")),
    ("with Wither", effect_condition("wither")),
    ("in an ocean monument", effect_condition("monument")),
    ("in the Nether", dim8("nether")),
    ("in an ancient city", effect_condition("ancient_city")),
    (
        "wearing a carved pumpkin at midnight",
        held_item("armor.head", "carved_pumpkin") + " " + effect_condition("midnight"),
    ),
    ("inside an End city", effect_condition("end_city")),
    ("in an ancient city", effect_condition("ancient_city")),
    ("in the Nether", dim8("nether")),
    ("on a bone block", prop8("bone_block")),
    ("at Y 150 or higher", cond("yy7", "150..")),
    ("in the End", dim8("end")),
    (
        "on packed ice at midnight",
        prop8("packed_ice") + " " + effect_condition("midnight"),
    ),
    ("inside trial chambers", effect_condition("trial_chambers")),
    (
        "in an ancient city while glowing",
        effect_condition("ancient_city") + " " + effect_condition("glowing"),
    ),
    ("inside a Nether fortress", effect_condition("fortress")),
]
assert len(mission_conditions) == 40
check8 = "if predicate fieldnotes:ground if items entity @s weapon.offhand #fieldnotes:pairs7"
dims8 = ["overworld", "nether", "end"]
query8 = [
    "scoreboard players add @s fn.field8 0",
    chat_message(["Field stations  ", score_text("field8"), " / 240,064,000"]),
]
for i, (k, what, ic, tr) in enumerate(missions, 101):
    obj = "w8" + str(i)
    base, joke = mission_text[k][0]
    lines = []
    if i <= 140:
        t, b = mission_text[k][1]
        extra, c = mission_conditions[i - 101]
        lines = coordinate8()
        special8("mission/" + k, t, what + " " + extra + ". " + b, ic, c, lines)
    if k == "kill_wither":
        lines.append(
            award(
                "if entity @s[advancements={fieldnotes:finale/2=true}] "
                + dim8("overworld")
                + " "
                + coordinate_check(0, None, 0)
                + " if predicate fieldnotes:ground",
                "finale/3",
            )
        )
    if i in [101, 102, 103, 104, 108]:
        for dim in dims8:
            for n, prefix in [
                (1000, "Outpost"),
                (10000, "Frontier"),
                (100000, "Exile"),
            ]:
                special8(
                    f"expedition/{dim}/{k}/{n}",
                    prefix + " · " + neat(dim) + " · " + base,
                    what
                    + f" in the {neat(dim)} at least {n:,} blocks from X 0, Z 0. "
                    + joke,
                    ic,
                    dim8(dim) + f" positioned 0 ~ 0 if entity @s[distance={n}..]",
                    lines,
                )

    def start8(peek):
        return [st("peek8", peek), set8("act", i), mc("eight/setup")]

    lines.append(run_if(check8, station_function("do/" + k, start8(0))))
    event(
        "station/" + k,
        tr,
        [
            "execute if entity @s[gamemode=survival] at @s run "
            + station_function("task/" + k, lines)
        ],
    )
    title = base + " · $(floor) $(prop) / $(off)"
    hover = (
        what
        + " on $(floorname) with $(propname) one block east at foot level and $(off) in your offhand. "
        + joke
    )
    wins = [
        "$"
        + run_if(
            "unless score @s fn.quiet7 matches 1",
            chat_message(
                [
                    "Advancement Master  ",
                    {
                        "text": "[" + title + "]",
                        "color": "aqua",
                        "hover_event": {"action": "show_text", "value": hover},
                    },
                    "  ",
                    score_text("field8"),
                ]
            ),
        )
    ]
    for n, suffix in [] if i > 140 else [
        (1, ""),
        (10, " · Regular"),
        (1000, " · Specialist"),
        (10000, " · Grandmaster"),
    ]:
        key = f"station/{k}/{n}"
        add_challenge(
            key,
            base + suffix,
            what + f" at {n:,} distinct field station setups. " + joke,
            ic,
            tier(n, 1, 10) if k not in ["kill_warden", "kill_wither"] else "challenge",
            par=adv,
        )
        wins.append(award(cond(obj, n), key))
    station_function("win/" + str(i), wins)
    query8.append(
        run_if(
            "if score @s fnnotes matches " + str(i),
            station_function(
                "query/" + k,
                [
                    "scoreboard players add @s fn." + obj + " 0",
                    chat_message([what + "  ", score_text(obj), " / 992,000"]),
                    run_if(check8, station_function("peek/" + k, start8(1))),
                ],
            ),
        )
    )
functions["seven/query"] = functions["seven/query"].replace(
    "scoreboard players set @s fnnotes 0",
    "\n".join(query8) + "\nscoreboard players set @s fnnotes 0",
)
functions["seven/mute"] = functions["seven/mute"].replace(
    "Pair chat", "Pair and station chat"
)
edge8 = [st("edge8", 0)]
for o in ["xx7", "zz7"]:
    for bounds in ["29999980..29999983", "-29999984..-29999981"]:
        edge8.append(run_if(cond(o, bounds), inc("edge8")))
for dim in dims8:
    for code, d, c in [
        (
            "origin",
            "Hold a compass in your main hand at X 0, Z 0",
            coordinate_check(0, None, 0)
            + " "
            + held_item("weapon.mainhand", "compass"),
        ),
        (
            "border",
            "Reach the last four blocks inside any default border",
            cond("edge8", "1.."),
        ),
        (
            "corner",
            "Reach the last four blocks on both axes at a default border corner",
            cond("edge8", "2"),
        ),
    ]:
        key = dim + "_" + code
        t, b = mission_text[key][0]
        special8(
            "horizon/" + key,
            t,
            d + " in the " + neat(dim) + ". " + b,
            "compass",
            dim8(dim) + " " + c,
            edge8,
        )
glide = (
    dim8("overworld")
    + " "
    + effect_condition("flying")
    + " "
    + held_item("armor.chest", "elytra")
)
for n in [320, 512, 1000, 2048, 4096, 8192, 10000]:
    key = "flight_" + str(n)
    t, b = mission_text[key][0]
    special8(
        "horizon/" + key,
        t,
        f"Glide at or above Y {n:,} in the Overworld. " + b,
        "elytra",
        glide + " " + cond("yy7", str(n) + ".."),
        edge8,
    )
for i, (key, d, ic) in enumerate(
    [
        (
            "all_three_borders",
            "Reach any default border in each of the three dimensions.",
            "lodestone",
        ),
        (
            "after_borders_fly_12000",
            "After all three borders, glide at Y 12,000 or higher in the Overworld.",
            "elytra",
        ),
        (
            "final_kill_wither_at_origin",
            "After the flight, get Wither kill credit while grounded at Overworld X 0, Z 0.",
            "nether_star",
        ),
    ],
    1,
):
    t, b = mission_text[key][0]
    add_challenge("finale/" + str(i), t, d + " " + b, ic, "challenge", par=adv)
    if i > 1:
        advancements["finale/" + str(i)]["parent"] = "fieldnotes:finale/" + str(i - 1)
edge8.extend(
    [
        award(
            "if entity @s[advancements={"
            + ",".join("fieldnotes:horizon/" + dim + "_border=true" for dim in dims8)
            + ",fieldnotes:finale/1=false}]",
            "finale/1",
        ),
        award(
            "if entity @s[advancements={fieldnotes:finale/1=true,fieldnotes:finale/2=false}] "
            + glide
            + " "
            + cond("yy7", "12000.."),
            "finale/2",
        ),
    ]
)
functions["seven/second"] += station_function("edge", edge8) + "\n"
new8 = [k for k in advancements if k not in before8 and "display" in advancements[k]]
assert len(new8) == 264, len(new8)
if __debug__:
    assert sum("display" in v for v in advancements.values()) == 320000
    assert (
        len(acts) * len(pool) ** 2
        + len(missions) * len(floors) * len(props) * len(pool)
        + 320000
        == 300384000
    )
