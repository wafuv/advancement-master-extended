import hashlib
import json
from collections import defaultdict
from .origins import advancements, asset, player, trig
from .interactions import items, label
from .milestones import resources, functions, adv, fn, grant, hus, neat, pred, tier
from .activities import ent, info, mobicon, rank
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
    sub,
)
from .counters import clock
from .equipment import userkey
from . import survival  # noqa: F401  (register preceding rules)
import re

early = set(advancements)
skip7 = "dragon_egg heavy_core trial_key ominous_trial_key structure_void chain_command_block light spawner barrier test_block suspicious_gravel suspicious_sand budding_amethyst petrified_oak_slab reinforced_deepslate bedrock end_portal_frame player_head frosted_ice command_block jigsaw farmland dirt_path vault trial_spawner".split()
priority = "diamond torch apple dirt stick stone cobblestone oak_planks oak_log bread wheat_seeds egg iron_ingot coal grass_block sand gravel redstone rotten_flesh poppy".split()
pool = [
    x
    for x in items
    if info[x][0] == "64"
    and x not in skip7
    and not any(
        w in x
        for w in [
            "map",
            "brittle_ice",
            "_template",
            "pottery_sherd",
            "_banner_pattern",
            "_head",
            "_skull",
            "_coral",
            "_ore",
            "_egg",
            "_sherd",
            "_test",
            "_disc",
            "enchanting_book",
        ]
    )
    and len(x) < 38
]
pool = sorted(
    pool,
    key=lambda x: (
        priority.index(x)
        if x in priority
        else 100 + int(hashlib.md5(x.encode()).hexdigest(), 16)
    ),
)[:1000]
assert len(pool) == 1000, len(pool)


def clean_label(s):
    return re.sub("[^a-zA-Z0-9 .,!?:+&()/-]", "", s.replace("'", "")).strip()


writing = defaultdict(list)
for ss7 in asset("library7.txt").read_text(encoding="utf8").splitlines():
    k, a, b = ss7.split("|")
    writing[k.strip()].append((clean_label(a), clean_label(b)))
acts = []


def action7(key, what, condition, icon="compass"):
    a, b = writing[key][0]
    acts.append([key, what, condition, icon, a, b])


for key, flag, desc in [
    ("sneak", "is_sneaking", "Sneak"),
    ("sprint", "is_sprinting", "Sprint"),
    ("swim", "is_swimming", "Swim"),
    ("burning", "is_on_fire", "Be on fire"),
    ("flying", "is_fall_flying", "Glide with elytra"),
]:
    pred("seven/" + key, {"minecraft:flags": {flag: True}})
    action7(key, desc, "if predicate fieldnotes:seven/" + key)
action7(
    "underwater",
    "Have your eyes in a water block",
    "anchored eyes positioned ^ ^ ^ if block ~ ~ ~ water",
    "kelp",
)
for x in ["overworld", "nether", "end"]:
    action7(
        x,
        "Be in the " + neat(x),
        "if dimension minecraft:" + ("" if x == "overworld" else "the_") + x,
    )
action7(
    "deep",
    "Reach Y -50 or lower",
    "if dimension overworld if score @s fn.yy7 matches ..-50",
    "deepslate",
)
action7("high", "Reach Y 300 or higher", "if score @s fn.yy7 matches 300..", "feather")
action7(
    "midnight",
    "Be in the Overworld around midnight",
    "if dimension overworld " + clock("seven/midnight", 17900, 18100),
    "clock",
)
action7(
    "thunder",
    "Be in an Overworld thunderstorm",
    "if dimension overworld if predicate fieldnotes:state/thunder",
    "lightning_rod",
)
for key, x in zip(
    "beacon slime honey tnt ice diamondblock hay soul_sand cactus".split(),
    "beacon slime_block honey_block tnt ice diamond_block hay_block soul_sand cactus".split(),
):
    action7(
        key,
        "Stand on " + label(x),
        "if predicate fieldnotes:ground if block ~ ~-0.1 ~ " + x,
        x,
    )
for x in "ancient_city fortress end_city stronghold monument mineshaft trial_chambers bastion_remnant".split():
    pred("seven/" + x, {"minecraft:location": {"structures": "minecraft:" + x}})
    action7(x, "Be inside " + neat(x), "if predicate fieldnotes:seven/" + x, "map")
for x in "speed jump_boost regeneration poison invisibility night_vision slow_falling weakness glowing fire_resistance".split():
    pred("seven/" + x, {"minecraft:effects": {"minecraft:" + x: {}}})
    action7(x, "Have " + neat(x), "if predicate fieldnotes:seven/" + x, "potion")
for x in "zombie skeleton spider creeper enderman slime husk drowned blaze magma_cube witch phantom pillager vindicator cave_spider silverfish guardian bogged stray warden".split():
    action7(
        x if x != "slime" else "slimekill",
        "Get kill credit for " + neat(x),
        None,
        mobicon(x),
    )
assert len(acts) == 60
objective(
    "yy7 xx7 zz7 word7 test7 mask7 page7 bit7 comb7 grid7 words7 book7 quiet7 "
    + " ".join("a7" + str(i) for i in range(1, 61))
)
S = "storage fieldnotes:seven "


def store_result(key, obj):
    return (
        "execute store result "
        + S
        + key
        + " int 1 run scoreboard players get @s fn."
        + obj
    )


def call_function(path):
    return mc("seven/" + path) + " with storage fieldnotes:seven"


def pair_function(path, lines):
    fn("seven/" + path, lines)


def run_if(c, cmd):
    return "execute " + c + " run " + cmd


load7 = [
    "scoreboard objectives add fnnotes trigger",
    "scoreboard players set #k fn.grid7 1000",
    "scoreboard players set #w fn.grid7 30",
    "scoreboard players set #two fn.grid7 2",
    "data modify storage fieldnotes:catalog names set value {}",
]
resources["tags/item/pairs7"] = {"values": ["minecraft:" + x for x in pool]}
for i, x in enumerate(pool):
    load7 += [
        "scoreboard players set #i" + x + " fn.grid7 " + str(i),
        "data modify storage fieldnotes:catalog names."
        + x
        + " set value "
        + json.dumps(clean_label(label(x))),
    ]
for i in range(30):
    load7 += ["scoreboard players set #b" + str(i) + " fn.grid7 " + str(1 << i)]
functions["load"] += "\n".join(load7) + "\n"
valid7 = "if entity @s[gamemode=survival] if items entity @s weapon.mainhand #fieldnotes:pairs7 if items entity @s weapon.offhand #fieldnotes:pairs7"
pair_function(
    "prepare",
    userkey()
    + [
        store_result("who", "seq"),
        "data modify " + S + "a set string entity @s SelectedItem.id 10",
        "data modify " + S + "b set string entity @s equipment.offhand.id 10",
        call_function("index"),
    ],
)
pair_function(
    "index",
    [
        "$scoreboard players operation @s fn.comb7 = #i$(a) fn.grid7",
        "scoreboard players operation @s fn.comb7 *= #k fn.grid7",
        "$scoreboard players operation @s fn.comb7 += #i$(b) fn.grid7",
        op("page7", "comb7"),
        op("bit7", "comb7"),
        "scoreboard players operation @s fn.page7 /= #w fn.grid7",
        "scoreboard players operation @s fn.bit7 %= #w fn.grid7",
        store_result("page", "page7"),
        store_result("bit", "bit7"),
        "$data modify " + S + "main set from storage fieldnotes:catalog names.$(a)",
        "$data modify " + S + "off set from storage fieldnotes:catalog names.$(b)",
        call_function("mask"),
    ],
)
pair_function("mask", ["$scoreboard players operation @s fn.mask7 = #b$(bit) fn.grid7"])
pair_function(
    "read",
    [
        st("word7", 0),
        "$execute if score #p$(who).$(act).$(page) fn.words7 matches 1.. run scoreboard players operation @s fn.word7 = #p$(who).$(act).$(page) fn.words7",
        op("test7", "word7"),
        "scoreboard players operation @s fn.test7 /= @s fn.mask7",
        "scoreboard players operation @s fn.test7 %= #two fn.grid7",
    ],
)
pair_function(
    "record",
    [
        call_function("read"),
        "execute if score @s fn.test7 matches 1 run return 0",
        "scoreboard players operation @s fn.word7 += @s fn.mask7",
        "$scoreboard players operation #p$(who).$(act).$(page) fn.words7 = @s fn.word7",
        inc("book7"),
        "$scoreboard players add @s fn.a7$(act) 1",
        "$function fieldnotes:seven/win/$(act) with storage fieldnotes:seven",
        mc("seven/milestones"),
    ],
)


scan7 = [mc("seven/prepare")]


def chat_message(parts):
    return "tellraw @s " + json.dumps(parts, ensure_ascii=False, separators=(",", ":"))


def score_text(o):
    return {"score": {"name": "@s", "objective": "fn." + o}, "color": "yellow"}


query7 = [
    "scoreboard players add @s fn.book7 0",
    chat_message(
        [
            "Advancement Master  ",
            score_text("book7"),
            " / 60,000,000 pairs  •  ",
            score_text("total"),
            " counted advancements",
        ]
    ),
]
for i, (key, what, test, ic, title, punch) in enumerate(acts, 1):
    setact = "data modify " + S + "act set value " + str(i)
    if test:
        scan7.append(
            run_if(test, sub("seven/act/" + key, [setact, call_function("record")]))
        )
    else:
        event(
            "seven/" + key,
            trig("player_killed_entity", entity=ent(key.replace("slimekill", "slime"))),
            [
                run_if(
                    valid7,
                    sub(
                        "seven/act/" + key,
                        [mc("seven/prepare"), setact, call_function("record")],
                    ),
                )
            ],
        )
    obj = "a7" + str(i)
    win = [
        "$"
        + run_if(
            "unless score @s fn.quiet7 matches 1",
            chat_message(
                [
                    "Advancement Master  ",
                    {
                        "text": "[" + title + " · $(main) + $(off)]",
                        "color": "green",
                        "hover_event": {
                            "action": "show_text",
                            "value": what
                            + " with $(main) in your main hand and $(off) in your offhand. "
                            + punch,
                        },
                    },
                    "  ",
                    score_text("book7"),
                ]
            ),
        )
    ]
    for n in [
        1,
        2,
        5,
        10,
        25,
        50,
        100,
        250,
        500,
        1000,
        2500,
        5000,
        10000,
        25000,
        50000,
        100000,
        250000,
        500000,
        1000000,
    ]:
        k = f"ledger/{key}/{n}"
        add_challenge(
            k,
            title + ("" if n == 1 else " × " + f"{n:,}"),
            what
            + f" with {n:,} distinct hand "
            + ("pair" if n == 1 else "pairs")
            + ". "
            + punch,
            ic,
            tier(n, 5, 100)
            if rank(key) == "task"
            else tier(n, 1, 10 if key != "warden" else 1),
            par=adv,
        )
        win.append(award(cond(obj, n), k))
    pair_function("win/" + str(i), win)
    query7.append(
        run_if(
            "if score @s fnnotes matches " + str(i),
            sub(
                "seven/query/" + str(i),
                [
                    setact,
                    "scoreboard players add @s fn." + obj + " 0",
                    chat_message([what + "  ", score_text(obj), " / 1,000,000"]),
                    run_if(valid7, mc("seven/status")),
                ],
            ),
        )
    )
pair_function(
    "status",
    [
        mc("seven/prepare"),
        call_function("read"),
        run_if(
            cond("test7", 1),
            chat_message({"text": "Current pair recorded", "color": "green"}),
        ),
        run_if(cond("test7", 0), chat_message("Current pair still available")),
    ],
)
pair_function("scan", scan7)
pair_function(
    "query",
    query7
    + [
        run_if(
            "if score @s fnnotes matches 100",
            sub(
                "seven/mute",
                [
                    "scoreboard players add @s fn.quiet7 1",
                    "scoreboard players operation @s fn.quiet7 %= #two fn.grid7",
                    run_if(cond("quiet7", 1), chat_message("Pair chat off")),
                    run_if(cond("quiet7", 0), chat_message("Pair chat on")),
                ],
            ),
        ),
        "scoreboard players set @s fnnotes 0",
    ],
)
mil7 = []
for n, t in [
    (1, "Both Hands on Deck"),
    (10, "A Show of Hands"),
    (100, "Very Busy Fingers"),
    (1000, "The Tutorial Is Over"),
    (10000, "Making a Dent"),
    (50000, "Getting Out of Hand"),
    (100000, "Consider Employment"),
    (500000, "Are You Still There?"),
    (1000000, "One in a Million"),
    (5000000, "The Other Four Million"),
    (10000000, "Ten Million Reasons to Stop"),
    (20000000, "One Third of the Way"),
    (30000000, "Halfway to Nowhere"),
    (40000000, "This Was Optional"),
    (50000000, "That Was the Original Plan"),
    (60000000, "The Final Participation Trophy"),
]:
    k = "records/" + str(n)
    add_challenge(
        k,
        t,
        f"Record {n:,} unique activity and hand combinations.",
        "writable_book",
        tier(n, 100, 1000),
        par=adv,
    )
    mil7.append(award(cond("book7", n), k))
pair_function("milestones", mil7)
pair_second_checks = [
    get(k + "7", f"data get entity @s Pos[{j}] 1")
    for j, k in enumerate(["xx", "yy", "zz"])
] + [run_if(valid7, mc("seven/scan"))]
functions["second6"] += (
    "scoreboard players enable @s fnnotes\nexecute if score @s fnnotes matches 1.. run function fieldnotes:seven/query\nexecute if entity @s[gamemode=survival] run function fieldnotes:seven/second\n"
)
pair_function("second", pair_second_checks)


jobs7 = """lumberjack mined oak_log oak_log
miner mined stone stone
geologist mined deepslate deepslate
farmer mined wheat wheat
rancher custom animals_bred wheat
fisherman custom fish_caught fishing_rod
blacksmith custom interact_with_anvil anvil
alchemist custom interact_with_brewingstand brewing_stand
librarian crafted book book
architect used bricks bricks
electrician crafted redstone_torch redstone_torch
engineer crafted piston piston
archaeologist crafted brush brush
cartographer crafted map map
merchant custom traded_with_villager emerald
exterminator killed spider spider_eye
beekeeper crafted beehive beehive
florist mined dandelion dandelion
chef crafted bread bread
pilot custom aviate_one_cm elytra
sailor custom boat_one_cm oak_boat
railway custom minecart_one_cm rail
fashion crafted leather_boots leather_boots
interior used flower_pot flower_pot
pyrotechnician crafted firework_rocket firework_rocket
necromancer killed skeleton bone
unemployed idle stilltime clock"""
custom7 = [
    "Breed animals",
    "Catch fish",
    "Interact with an anvil",
    "Interact with a brewing stand",
    "Trade with villagers",
]
for i, row in enumerate(jobs7.splitlines()):
    job, typ, x, ic = row.split()
    o = "work7" + str(i)
    if typ != "idle":
        functions["load"] += (
            f"scoreboard objectives add fn.{o} minecraft.{typ}:minecraft.{x}\n"
        )
    else:
        o = "stilltime"
    for j, (name, joke7) in enumerate(writing["job_" + job]):
        n = [5, 25, 100, 500, 2000][j]
        if typ == "idle":
            n = [1200, 6000, 24000, 72000, 144000][j]
            req = f"Stay still for {n // 1200} minutes"
        elif x.endswith("_cm"):
            n *= 10000
            req = (
                f"Travel {n // 100:,} blocks by "
                + dict(pilot="elytra", railway="minecart", sailor="boat")[job]
            )
        elif typ == "custom":
            req = custom7[0] + f" {n:,} times"
        else:
            req = (
                dict(used="Place", crafted="Craft", killed="Kill", mined="Break")[typ]
                + f" {n:,} × "
                + neat(x)
            )
        k = "career/" + job + "/" + str(j + 1)
        add_challenge(
            k,
            name,
            neat(job) + f" {j + 1}/5 • " + req + ". " + joke7,
            ic,
            tier(j, 2, 4),
            par=hus,
        )
        pair_second_checks.append(
            award(
                cond(o, str(n) + "..")
                + " if entity @s[advancements={fieldnotes:"
                + k
                + "=false}]",
                k,
            )
        )
    if typ == "custom" and not x.endswith("_cm"):
        custom7.pop(0)


def weird7(k, t, d, ic, when, f="challenge", sec=None):
    k = "oddity/" + k
    add_challenge(k, t, d, ic, f, when if isinstance(when, dict) else None, par=adv)
    if isinstance(when, str):
        (pair_second_checks if sec is None else sec).append(award(when, k))


def effect_condition(x):
    return "if predicate fieldnotes:seven/" + x


def held_item(slot, x):
    return "if items entity @s " + slot + " " + x


def near7(x, n):
    return f"if entity @e[type={x},distance=..{n},limit=1]"


def coordinate_check(x, y, z):
    return " ".join(
        cond(o, v) for o, v in zip(("xx7", "yy7", "zz7"), (x, y, z)) if v != None
    )


for k, t, x, y, z in [
    ("origin", "Ground Zero", 0, None, 0),
    ("nice", "Nice", 69, 69, 69),
    ("answer", "The Answer", 42, 42, 42),
    ("notfound", "Not Found", 404, None, 404),
    ("binary", "Binary Options", 1024, None, 1024),
    ("pi", "A Slice of Pi", 314, 15, 926),
    ("leet", "Hacker Voice", 1337, 13, 37),
    ("blaze", "Area Code 666", 666, 66, 666),
]:
    weird7(
        k,
        t,
        "Reach "
        + ", ".join(f"{a} {v}" for a, v in zip("XYZ", [x, y, z]) if v != None)
        + ".",
        "compass",
        coordinate_check(x, y, z),
        "goal" if y == None else "challenge",
    )
weird7(
    "equal",
    "Perfectly Balanced",
    "Have identical X, Y and Z block coordinates.",
    "comparator",
    "if score @s fn.xx7 = @s fn.yy7 if score @s fn.yy7 = @s fn.zz7",
)
weird7(
    "million",
    "Middle of Nowhere",
    "Reach at least a million blocks from the Overworld origin.",
    "map",
    "if dimension overworld positioned 0 ~ 0 if entity @s[distance=1000000..]",
)
weird7(
    "edge",
    "Flat Earth Society",
    "Reach Overworld X 29,999,980 or beyond.",
    "glass",
    "if dimension overworld " + cond("xx7", "29999980.."),
)
objective("oldx7 nearby7 timer7 wing7 peace7 diet7 life7")
weird7(
    "date",
    "International Date Line",
    "Cross from negative X to nonnegative X between midnight samples in the Overworld.",
    "clock",
    "if dimension overworld "
    + effect_condition("midnight")
    + " "
    + cond("oldx7", "..-1")
    + " "
    + cond("xx7", "0.."),
)
pair_second_checks.extend(
    [
        "scoreboard players reset @s fn.oldx7",
        run_if(
            "if dimension overworld " + effect_condition("midnight"), op("oldx7", "xx7")
        ),
    ]
)
pred("seven/baby", {"minecraft:flags": {"is_baby": True}})
for x, n, t in [
    ("warden", 3, "Wrong Neighborhood"),
    ("villager", 10, "The Council"),
    ("chicken", 10, "Family Reunion"),
    ("zombie", 20, "The Walking Dead"),
    ("creeper", 5, "Undercover"),
    ("bee", 16, "Board of Directors"),
    ("iron_golem", 6, "Private Security"),
    ("cat", 12, "Local Catastrophe"),
]:
    opt = ",predicate=fieldnotes:seven/baby" if x == "chicken" else ""
    pre = held_item("armor.head", "creeper_head") + " " if x == "creeper" else ""
    pair_second_checks.append(
        get("nearby7", f"execute if entity @e[type={x},distance=..12,limit={n}{opt}]")
    )
    weird7(
        "crowd_" + x,
        t,
        ("Wear a creeper head with " if pre else "Have ")
        + str(n)
        + " × "
        + ("baby " if opt else "")
        + neat(x)
        + " within 12 blocks.",
        mobicon(x),
        pre + cond("nearby7", n),
    )
pred("seven/wither", {"minecraft:effects": {"minecraft:wither": {}}})
for k, t, d, ic, c in [
    (
        "double",
        "Double Jeopardy",
        "Have Poison and Wither together.",
        "wither_rose",
        effect_condition("poison") + " " + effect_condition("wither"),
    ),
    (
        "invis",
        "False Advertising",
        "Be invisible with all four armor slots occupied.",
        "iron_chestplate",
        effect_condition("invisibility")
        + " "
        + " ".join(
            held_item("armor." + x, "*") for x in ["feet", "legs", "chest", "head"]
        ),
    ),
    (
        "training",
        "Personal Trainer",
        "Sprint with Speed and Jump Boost.",
        "rabbit_foot",
        effect_condition("sprint")
        + " "
        + effect_condition("speed")
        + " "
        + effect_condition("jump_boost"),
    ),
    (
        "storm",
        "Wrong Place, Wrong Time",
        "Be within 12 blocks of a Warden during an Overworld thunderstorm.",
        "echo_shard",
        "if dimension overworld if predicate fieldnotes:state/thunder "
        + near7("warden", 12),
    ),
    (
        "identity",
        "Identity Theft",
        "Wear a zombie head within three blocks of a zombie.",
        "zombie_head",
        held_item("armor.head", "zombie_head") + " " + near7("zombie", 3),
    ),
    (
        "shields",
        "Unnecessary Precautions",
        "Fill your entire hotbar with shields.",
        "shield",
        " ".join(held_item("hotbar." + str(i), "shield") for i in range(9)),
    ),
    (
        "chicks",
        "Very Small Army",
        "Have seven chickens within 12 blocks while inside a stronghold.",
        "egg",
        effect_condition("stronghold") + " " + cond("nearby7", 7),
    ),
    (
        "portable",
        "Portable Sunrise",
        "Hold a sunflower in each hand in the End.",
        "sunflower",
        "if dimension the_end "
        + held_item("weapon.mainhand", "sunflower")
        + " "
        + held_item("weapon.offhand", "sunflower"),
    ),
    (
        "formal",
        "Formal Apology",
        "Wear a carved pumpkin near an Enderman in the End.",
        "carved_pumpkin",
        "if dimension the_end "
        + held_item("armor.head", "carved_pumpkin")
        + " "
        + near7("enderman", 3),
    ),
    (
        "safety",
        "Occupational Hazard",
        "Stand on TNT while burning.",
        "tnt",
        effect_condition("burning")
        + " if predicate fieldnotes:ground if block ~ ~-0.1 ~ tnt",
    ),
]:
    if k == "chicks":
        pair_second_checks.append(
            get("nearby7", "execute if entity @e[type=chicken,distance=..12,limit=7]")
        )
    weird7(k, t, d, ic, c)


def eat7(x, p):
    return trig("consume_item", item={"items": x}, player=player(p))


weird7(
    "peak",
    "Peak Cuisine",
    "Eat dried kelp at Y 319 or higher.",
    "dried_kelp",
    eat7("dried_kelp", {"minecraft:location": {"position": {"y": {"min": 319}}}}),
)
weird7(
    "apple",
    "Last Supper",
    "Eat an enchanted golden apple at exactly half a heart.",
    "enchanted_golden_apple",
    eat7("enchanted_golden_apple", {"minecraft:nbt": "{Health:1.0f}"}),
)
weird7(
    "water",
    "Diet Water",
    "Drink a bottle of water with your feet in a water block.",
    "glass_bottle",
    trig(
        "consume_item",
        item={
            "items": "potion",
            "components": {"minecraft:potion_contents": {"potion": "minecraft:water"}},
        },
        player=player({"minecraft:location": {"block": {"blocks": "water"}}}),
    ),
)
weird7(
    "farmer",
    "Dress for the Job",
    "Trade with a farmer with a netherite hoe in your main hand.",
    "netherite_hoe",
    trig(
        "villager_trade",
        villager=player(
            {"minecraft:nbt": '{VillagerData:{profession:"minecraft:farmer"}}'}
        ),
        player=player(
            {"minecraft:equipment": {"mainhand": {"items": "netherite_hoe"}}}
        ),
    ),
)
weird7(
    "cactus",
    "Natural Selection",
    "Die to a cactus wearing full netherite.",
    "cactus",
    trig(
        "entity_killed_player",
        killing_blow={"tags": [{"id": "minecraft:cactus", "expected": True}]},
        player=player(
            {
                "minecraft:equipment": {
                    k: {"items": "netherite_" + x}
                    for k, x in zip(
                        ["head", "chest", "legs", "feet"],
                        ["helmet", "chestplate", "leggings", "boots"],
                    )
                }
            }
        ),
    ),
)
weird7(
    "debt",
    "Financial Crisis",
    "Die carrying a full stack of emerald blocks.",
    "emerald_block",
    trig(
        "entity_killed_player",
        player=player(
            {"minecraft:nbt": '{Inventory:[{id:"minecraft:emerald_block",count:64}]}'}
        ),
    ),
)
weird7(
    "cure",
    "Customer Service",
    "Finish curing a zombie villager while inside a mineshaft.",
    "golden_apple",
    trig(
        "cured_zombie_villager",
        player=player({"minecraft:location": {"structures": "minecraft:mineshaft"}}),
    ),
)
pair_function("second", pair_second_checks)


# Running streaks can always be restarted.
pair_checks = [
    inc("life7"),
    inc("diet7"),
    inc("peace7"),
    "execute if score @s fn.timer7 matches 1.. run scoreboard players remove @s fn.timer7 1",
]
meats = "beef cooked_beef porkchop cooked_porkchop chicken cooked_chicken rabbit cooked_rabbit mutton cooked_mutton cod cooked_cod salmon cooked_salmon tropical_fish pufferfish rotten_flesh rabbit_stew spider_eye".split()
event("diet7", trig("consume_item", item={"items": meats}), [st("diet7", 0)])
event("peace7", trig("player_killed_entity"), [st("peace7", 0)])
event("save7", trig("used_totem"), [st("timer7", 100)])
weird7(
    "timing",
    "Unfortunate Timing",
    "Die within 100 Survival ticks after using a totem.",
    "totem_of_undying",
    None,
)
event(
    "rip7",
    trig("entity_killed_player"),
    [award(cond("timer7", "1.."), "oddity/timing"), st("timer7", 0), st("life7", 0)],
)
for o, t, d, ic in [
    ("life7", "Still Here", "a death", "totem_of_undying"),
    (
        "diet7",
        "Vegetarian",
        "eating meat, fish, rabbit stew, rotten flesh or spider eyes",
        "carrot",
    ),
    ("peace7", "Live and Let Live", "getting kill credit", "poppy"),
]:
    for n in [1, 2, 3, 5, 7, 10, 14, 20, 30, 50, 64, 75, 100, 150, 200, 365, 500, 1000]:
        k = "oath/" + o + "/" + str(n)
        add_challenge(
            k,
            t + " · " + str(n) + "d",
            f"Play {n * 20:,} consecutive Survival minutes without {d}. Sleeping adds no skipped time.",
            "carrot" if o == "diet7" else ic,
            tier(n, 3, 30),
            par=hus,
        )
        pair_checks.append(award(cond(o, n * 24000), k))
functions["six"] = functions["six"].replace(
    "scoreboard players operation @s fn.prevwalk = @s fn.walk",
    "execute if entity @s[gamemode=survival] if items entity @s armor.chest elytra if score @s fn.delta matches 1.. run scoreboard players operation @s fn.wing7 += @s fn.delta\nscoreboard players operation @s fn.prevwalk = @s fn.walk",
)
assert "wing7" in functions["six"]
weird7(
    "longway",
    "The Long Way Home",
    "Walk 10,000 blocks with elytra equipped.",
    "elytra",
    cond("wing7", "1000000.."),
)
weird7(
    "bolt",
    "Biblically Accurate Weather",
    "Channel lightning into three or more victims with one trident throw.",
    "trident",
    trig(
        "channeled_lightning",
        victims=[ent(x) for x in ["zombie", "skeleton", "creeper"]],
    ),
)
advancements["oddity/bolt"]["display"]["description"] = (
    "Channel lightning into a zombie, skeleton and creeper with one strike."
)
weird7(
    "pig",
    "Gold Rush Hour",
    "Wear gold boots while riding a pig inside a bastion.",
    "golden_boots",
    trig(
        "location",
        player=player(
            {
                "minecraft:vehicle": {"minecraft:entity_type": "minecraft:pig"},
                "minecraft:location": {"structures": "minecraft:bastion_remnant"},
                "minecraft:equipment": {"feet": {"items": "golden_boots"}},
            }
        ),
    ),
)
weird7(
    "carrot",
    "The Last Carrot",
    "Breed pigs while inside an End city.",
    "carrot",
    trig(
        "bred_animals",
        parent=ent("pig"),
        player=player({"minecraft:location": {"structures": "minecraft:end_city"}}),
    ),
)
weird7(
    "pick",
    "Frosted Breakfast",
    "Eat pumpkin pie on blue ice during the first thousand ticks of the day.",
    "pumpkin_pie",
    trig(
        "consume_item",
        item={"items": "pumpkin_pie"},
        player={
            "type": "minecraft:all_of",
            "terms": [
                player({"minecraft:stepping_on": {"block": {"blocks": "blue_ice"}}}),
                resources["predicate/hour/6"],
            ],
        },
    ),
)
# Ordered events with a real tick deadline.
objective("time7")
pair_checks.append(inc("time7"))
chains7 = [
    ("Three Course Meal", "apple bread cooked_beef", "eat", 600),
    ("Everything Is Soup", "mushroom_stew rabbit_stew beetroot_soup", "eat", 1200),
    ("Bad Decisions", "rotten_flesh spider_eye honey_bottle", "eat", 600),
    ("Gold Standard", "golden_carrot golden_apple enchanted_golden_apple", "eat", 1200),
    (
        "The Very Hungry Miner",
        "dried_kelp carrot baked_potato pumpkin_pie cookie",
        "eat",
        1800,
    ),
    ("Surf and Turf", "cooked_cod cooked_beef cooked_salmon", "eat", 600),
    ("Recovering Optimist", "pufferfish milk_bucket golden_apple", "eat", 400),
    ("Breakfast of Champions", "bread milk_bucket apple", "eat", 600),
    ("Undead Reckoning", "zombie skeleton husk drowned", "kill", 2400),
    ("Housekeeping", "spider silverfish cave_spider", "kill", 3600),
    ("Hot and Cold", "blaze stray", "kill", 6000),
    ("The Graveyard Shift", "zombie skeleton creeper spider", "kill", 1200),
    ("Controlled Demolition", "creeper creeper creeper", "kill", 200),
    ("Going Green", "slime zombie creeper", "kill", 1200),
    ("Bad Company", "pillager vindicator evoker", "kill", 3600),
    ("Two Kinds of Jelly", "slime magma_cube", "kill", 4800),
    ("Three Little Pigs", "pig pig pig", "kill", 200),
    ("Need a Bigger Boat", "cod salmon guardian", "kill", 2400),
    ("Management Meeting", "warden wither", "kill", 6000),
]
routes = defaultdict(list)
for i, (t, seq, kind, limit) in enumerate(chains7):
    parts = seq.split()
    o = "stage7" + str(i)
    timer = "until7" + str(i)
    objective(o + " " + timer)
    k = "sequence/" + str(i)
    add_challenge(
        k,
        t,
        ("Consume" if kind == "eat" else "Kill")
        + " in order within "
        + str(limit // 20)
        + " seconds of play. "
        + " → ".join(neat(x) for x in parts)
        + ". Other events are allowed.",
        parts[0] if kind == "eat" else mobicon(parts[0]),
        "challenge",
        par=adv,
    )
    for j in reversed(range(len(parts))):
        x = parts[j]
        if j == 0:
            lines = [op(timer, "time7"), inc(timer, limit), st(o, 1)]
        elif j == len(parts) - 1:
            lines = [grant(k), st(o, 0)]
        else:
            lines = [st(o, j + 1)]
        c = (
            cond(o, j) + " if score @s fn.time7 <= @s fn." + timer
            if j
            else "unless score @s fn." + o + " matches 1.."
        )
        if not j:
            routes[kind, x].append(
                run_if("if score @s fn.time7 > @s fn." + timer, st(o, 0))
            )
        routes[kind, x].append(run_if(c, sub(f"seven/seq/{i}/{j}", lines)))
for (kind, x), lines in routes.items():
    event(
        "chain7/" + kind + "/" + x,
        trig("consume_item", item={"items": x})
        if kind == "eat"
        else trig("player_killed_entity", entity=ent(x)),
        [
            run_if(
                "if entity @s[gamemode=survival]",
                sub("seven/chain/" + kind + "/" + x, lines),
            )
        ],
    )
# Land on specific surfaces, constrained to fall heights survivable on every surface with a totem.
for x in "slime_block honey_block hay_block bedrock tnt obsidian ice blue_ice packed_ice diamond_block emerald_block netherite_block sponge scaffolding soul_sand magma_block target crafting_table note_block redstone_block grass_block oak_planks dirt sand gravel white_wool moss_block netherrack end_stone pumpkin melon dried_kelp_block bookshelf glass glowstone sea_lantern".split():
    for n in [5, 10, 15, 20, 23, 30, 42, 50, 64, 80, 100, 128, 150, 200, 250, 300]:
        if x == "scaffolding":
            continue
        k = f"impact/{x}/{n}"
        add_challenge(
            k,
            label(x) + " · " + str(n) + "m",
            f"Land on {label(x)} after a drop of at least {n} blocks.",
            x,
            tier(n, 15, 30),
            trig(
                "fall_from_height",
                distance={"y": {"min": n}},
                player=player({"minecraft:stepping_on": {"block": {"blocks": x}}}),
            ),
            cat="map",
            par=adv,
        )
functions["player"] += (
    "execute if entity @s[gamemode=survival] run function fieldnotes:seven/fast\n"
)
pair_function("fast", pair_checks)
pair_function("second", pair_second_checks)
