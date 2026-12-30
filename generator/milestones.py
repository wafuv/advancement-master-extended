import collections
import json
from .origins import resource_order
from .origins import advancements, asset, player, trig, z
from .registry import recipes
from .interactions import flavor, icon, items, label, node, steps, tools
from itertools import chain

oldkeys = list(advancements)
resources = {}
functions = {}
copy = {
    k: (t, d)
    for k, t, d in [
        s.split("|")
        for s in asset("milestones.txt").read_text(encoding="utf8").splitlines()[1:]
    ]
}


def fn(k, lines):
    functions[k] = "\n".join(lines) + "\n"


def pred(k, p):
    resources["predicate/" + k] = player(p)


def blocks(k, x):
    resources["tags/block/" + k] = {"values": ["minecraft:" + b for b in x]}


def field(k):
    return "fieldnotes:" + k


def stamp(k, title, detail):
    if k not in copy:
        return title, detail
    t, j = copy[k]
    return t, detail + " " + j


def tier(n, g, c):
    return "challenge" if n >= c else "goal" if n >= g else "task"


def put(path, parent, title, d, icon, frame="task", criteria=None, special=""):
    t, d = stamp(special, title, d)
    return node(path, parent, t, d, icon, criteria or trig("impossible"), frame)


def bunch(prefix, base, rows):
    anchor = base
    # Spread branches horizontally without making the native viewport start in a long empty row.
    for j, (key, title, detail, ic, f, c) in enumerate(rows):
        if j % 43 == 0:
            prev = base
        elif (j % 43 - 1) % 6 == 0:
            prev = anchor
        prev = put(prefix + "/" + key, prev, title, detail, ic, f, c)
        if j % 43 == 0:
            anchor = prev


story = "minecraft:story/root"
adv = "minecraft:adventure/root"
hus = "minecraft:husbandry/root"
for k, v in advancements.items():
    section, x = k.split("/", 1)
    f = v["display"]["frame"]
    if (
        section == "glass"
        and x in "warden wither elder_guardian piglin_brute".split()
        or section == "boat"
        and x
        in "shulker endermite evoker vex piglin_brute guardian blaze ghast wither_skeleton zoglin hoglin ravager breeze enderman".split()
    ):
        f = "challenge"
    elif (
        section in ["glass", "boat"]
        and x
        in "creaking frostbite sniffer allay happy_ghast phantom zombie_nautilus camel_husk skeleton_horse zombie_horse mooshroom guardian shulker drowned armadillo magma_cube parched witch vex blaze evoker bogged enderman endermite wither_skeleton breeze".split()
    ):
        f = "goal"
    elif section in ["make", "collect", "use", "walk", "gear", "extras"]:
        if (
            x
            in "elytra dragon_egg heavy_core enchanted_golden_apple nether_star beacon mace dragon_head wither_skeleton_skull sponge ancient_debris reinforced_deepslate trial_spawner vault dragon_wall_head silence_armor_trim_smithing_template heart_of_the_sea end_portal_frame bedrock conduit respawn_anchor".split()
            or "netherite" in x
            or x.startswith("infested_")
        ):
            f = "challenge"
        elif any(
            a in x
            for a in [
                "diamond",
                "emerald",
                "sherd",
                "disc_",
                "template",
                "shulker",
                "end_stone",
                "purpur",
                "amethyst",
                "obsidian",
                "prismarine",
                "trident",
                "nautilus",
                "totem",
                "sculk",
                "wither",
                "crying",
                "blaze",
                "turtle_egg",
                "enchanting",
                "golden_apple",
                "ghast",
                "ender_",
                "budding",
                "chorus",
                "dragon",
                "trial_key",
            ]
        ):
            f = "goal"
    v["display"]["frame"] = f
join = put(
    "attendance/join",
    story,
    "Participation Trophy",
    "Join a world with Advancement Master installed.",
    "oak_sapling",
    special="join",
)
timings = [
    (1, "second"),
    (5, "five"),
    (10, "ten"),
    (30, "thirty"),
    (60, "minute"),
    (120, ""),
    (300, ""),
    (600, ""),
    (900, ""),
    (1200, ""),
    (1800, ""),
    (3600, "hour"),
    (7200, ""),
    (14400, ""),
    (28800, ""),
    (43200, ""),
    (86400, "day"),
    (172800, ""),
    (259200, ""),
    (604800, "week"),
]


def units(s):
    for v, u in [(86400, "day"), (3600, "hour"), (60, "minute"), (1, "second")]:
        if s % v == 0:
            return str(s // v) + " " + u + ("s" if s != v else "")


prev = join
for j, (s, c) in enumerate(timings):
    put(
        "attendance/t" + str(s),
        join if j % 5 == 0 else prev,
        "Present for " + units(s),
        "Play for " + units(s) + " in this world with Advancement Master.",
        "clock",
        tier(s, 3600, 86400),
        special=c,
    )
    prev = field("attendance/t" + str(s))
for k, i, mx, base in [
    ("health", "red_dye", 20, story),
    ("hunger", "cooked_beef", 20, hus),
    ("armor", "iron_chestplate", 20, "minecraft:story/obtain_armor"),
    ("xp", "experience_bottle", 1000, story),
]:
    rows = []
    for n in range(1 if k == "health" else 0, mx + 1):
        f = {
            "health": tier(21 - n, 17, 20),
            "hunger": tier(20 - n, 17, 20),
            "armor": tier(n, 15, 20),
            "xp": tier(n, 30, 100),
        }[k]
        a = {
            "health": (
                "Vital Signs",
                "Have "
                + str(n / 2).rstrip("0").rstrip(".")
                + " hearts of health, rounded up to the nearest half heart.",
            ),
            "hunger": ("Food for Thought", f"Have {n} out of 20 food points."),
            "armor": ("Dress Code", f"Have exactly {n} armor points."),
            "xp": ("Level Headed", f"Reach experience level {n} or higher."),
        }[k]
        t, d = stamp(k + str(n), a[0] + " " + str(n), a[1])
        rows.append((str(n), t, d, i, f, None))
    bunch(k, base, rows)
dims = [
    ("ow", "overworld", -64, 319, adv, "grass_block", "Overworld"),
    ("nether", "the_nether", 0, 255, "minecraft:nether/root", "netherrack", "Nether"),
    ("end", "the_end", 0, 255, "minecraft:end/root", "end_stone", "End"),
]
for k, dim, lo, hi, parent, ic, name in dims:
    rows = []
    for y in range(lo, hi + 1):
        special = {
            ("ow", 0): "ow0",
            ("ow", -8): "owdeep",
            ("ow", -60): "owbed",
            ("nether", 128): "netherroof",
            ("nether", 0): "nether0",
            ("end", 0): "end0",
        }.get((k, y), "")
        f = "task"
        if k == "ow":
            f = (
                "challenge"
                if y <= -61 or y == 319
                else "goal"
                if y in [0, -8, -60, -59, 256] or y >= 300
                else "task"
            )
        elif k == "nether":
            f = (
                "challenge"
                if y in [0, 1, 127, 128, 255]
                else "goal"
                if y < 6 or y >= 120
                else "task"
            )
        else:
            f = (
                "challenge"
                if y <= 2 or y == 255
                else "goal"
                if y < 30 or y > 155
                else "task"
            )
        t, d = stamp(special, name + " Y " + str(y), f"Reach Y {y} in the {name}.")
        rows.append(
            (str(y), t, d, "deepslate" if k == "ow" and y <= 0 else ic, f, None)
        )
    bunch("altitude/" + k, parent, rows)
    put(
        "altitude/" + k + "/void",
        parent,
        "Into the Void",
        f"Get below Y {lo} in the {name}.",
        "bedrock" if k != "end" else "ender_pearl",
        "challenge",
        special=k + "void",
    )
    put(
        "altitude/" + k + "/sky",
        parent,
        "Over the " + name,
        f"Rise above Y {hi} in the {name}.",
        "elytra",
        "challenge" if k != "ow" else "goal",
    )
moves = {
    "walk": ("walk_one_cm", "leather_boots"),
    "sprint": ("sprint_one_cm", "sugar"),
    "sneak": ("crouch_one_cm", "rabbit_foot"),
    "jump": ("jump", "slime_ball"),
    "swim": ("swim_one_cm", "salmon"),
    "climb": ("climb_one_cm", "ladder"),
    "fall": ("fall_one_cm", "feather"),
    "boat": ("boat_one_cm", "oak_boat"),
    "fly": ("aviate_one_cm", "elytra"),
    "horse": ("horse_one_cm", "saddle"),
    "minecart": ("minecart_one_cm", "rail"),
    "dive": ("walk_under_water_one_cm", "turtle_helmet"),
    "strider": ("strider_one_cm", "warped_fungus_on_a_stick"),
    "pig": ("pig_one_cm", "carrot_on_a_stick"),
    "ghast": ("happy_ghast_one_cm", "white_harness"),
    "nautilus": ("nautilus_one_cm", "nautilus_shell"),
}
verbs = [
    "Walk",
    "Sprint",
    "Sneak",
    "Jump",
    "Swim",
    "Climb",
    "Fall",
    "Row a boat",
    "Glide with Elytra",
    "Ride a horse",
    "Ride a minecart",
    "Walk underwater",
    "Ride a Strider",
    "Ride a Pig",
    "Ride a Happy Ghast",
    "Ride a Nautilus",
]


def stat(key, n=1):
    return trig(
        "location",
        player=player(
            {
                "minecraft:type_specific/player": {
                    "stats": [
                        {"type": "minecraft:custom", "stat": key, "value": {"min": n}}
                    ]
                }
            }
        ),
    )


for (k, (s, ic)), verb in zip(moves.items(), verbs):
    prev = adv
    for j, n in enumerate(
        [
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
        ]
    ):
        amt = n if k == "jump" else n * 100
        unit = (
            ("time" if n == 1 else "times")
            if k == "jump"
            else ("block" if n == 1 else "blocks")
        )
        prev = put(
            f"move/{k}/{n}",
            adv if j % 6 == 0 else prev,
            verb + " " + str(n),
            f"{verb} {n:,} {unit} in total.",
            ic,
            tier(n, 500, 10000),
            stat(s, amt),
            k if j == 0 else "",
        )
for k, verb, puns in [
    (
        "jump",
        "Jump from",
        ["Springboard", "Launch Pad", "Clear for Takeoff", "Hop off"],
    ),
    ("sneak", "Sneak across", ["Tiptoe on", "Quiet on", "Sneaking Past", "Hush Now"]),
    (
        "sprint",
        "Sprint across",
        ["Dash across", "Fast Track", "Speed Trial", "Running on"],
    ),
    ("land", "Land on", ["Touchdown", "Coming in Hot", "Back on", "Soft Landing?"]),
]:
    rows = []
    for b in steps:
        title = flavor(b + k, puns) + " • " + label(b)
        rows.append(
            (
                b,
                title,
                verb + " " + label(b) + ".",
                icon(b),
                advancements["walk/" + b]["display"]["frame"],
                None,
            )
        )
    bunch(
        "feet/" + k,
        field("move/" + k + "/1") if k != "land" else field("move/fall/1"),
        rows,
    )
for key, title, ic in [
    ("open_chest", "A Peek Inside", "chest"),
    ("open_enderchest", "Personal Space", "ender_chest"),
    ("open_shulker_box", "Unpacking Day", "shulker_box"),
    ("open_barrel", "Bottom of the Barrel", "barrel"),
    ("inspect_hopper", "Going Down", "hopper"),
    ("inspect_dispenser", "Point Away from Face", "dispenser"),
    ("inspect_dropper", "Drop Me a Line", "dropper"),
    ("interact_with_crafting_table", "Taking the Bench", "crafting_table"),
    ("interact_with_furnace", "Furnace Inspection", "furnace"),
    ("interact_with_loom", "Thread Count", "loom"),
    ("interact_with_anvil", "Order in the Court", "anvil"),
    ("interact_with_grindstone", "To the Grindstone", "grindstone"),
    ("interact_with_stonecutter", "Mind Your Fingers", "stonecutter"),
    ("interact_with_smithing_table", "Smith Happens", "smithing_table"),
    ("interact_with_cartography_table", "You Are Here", "cartography_table"),
    ("interact_with_smoker", "Smoke Signals", "smoker"),
    ("interact_with_blast_furnace", "Having a Blast", "blast_furnace"),
    ("interact_with_brewingstand", "Bar Service", "brewing_stand"),
    ("interact_with_beacon", "Beam Me Up", "beacon"),
    ("interact_with_lectern", "Book Club", "lectern"),
    ("sleep_in_bed", "Calling It a Day", "red_bed"),
    ("eat_cake_slice", "Just One Slice", "cake"),
    ("clean_shulker_box", "Shell Wash", "shulker_box"),
    ("fill_cauldron", "Fill It Up", "cauldron"),
    ("use_cauldron", "Taking a Dip", "cauldron"),
    ("fish_caught", "Reel Deal", "cod"),
    ("animals_bred", "Family Planning", "wheat"),
]:
    put(
        "everyday/" + key,
        hus,
        title,
        {
            "sleep_in_bed": "Sleep in a bed.",
            "eat_cake_slice": "Eat a slice of cake.",
            "clean_shulker_box": "Wash a dyed Shulker Box.",
            "fill_cauldron": "Fill a Cauldron.",
            "use_cauldron": "Use the contents of a Cauldron.",
            "fish_caught": "Catch a fish.",
            "animals_bred": "Breed animals.",
        }.get(key, "Use the " + label(ic) + " interface."),
        ic,
        criteria=stat(key),
    )
advancements["move/boat/1"]["display"]["title"] = "Row Model"
R = {
    n[22:-5]: json.loads(z.read(n))
    for n in resource_order
    if n.startswith("data/minecraft/recipe/") and n.endswith(".json")
}


def tag(t):
    if type(t) == list:
        return sorted(set(chain.from_iterable(map(tag, t))))
    if not t.startswith("#"):
        return [t.split(":")[-1]]
    return tag(
        json.loads(z.read("data/minecraft/tags/item/" + t.split(":")[-1] + ".json"))[
            "values"
        ]
    )


def neat(k):
    return k.replace("_", " ").title()


def rc(k, ing=()):
    kw = {"recipes": ["minecraft:" + k]}
    if ing:
        kw["ingredients"] = [{"items": x} if type(x) == str else x for x in ing]
    return trig("recipe_crafted", **kw)


route = []
var = []
trims = []
pots = set()
covered = set()
for k, d in R.items():
    rt = d["type"].split(":")[-1]
    if rt == "brewing":
        po = (
            d["output"]
            .get("components", {})
            .get("minecraft:potion_contents", {})
            .get("potion")
        )
        if po:
            pots.add(po.split(":")[-1])
        continue
    if rt == "campfire_cooking":
        continue
    covered.add(k)
    item = (
        d.get("result", {})
        .get("id", "filled_map" if k.startswith("map_") else "repair_item")
        .split(":")[-1]
    )
    if rt == "smithing_trim":
        pattern = d["pattern"].split(":")[-1]
        route.append(
            (
                k,
                neat(pattern) + " Tailoring",
                f"Apply the {neat(pattern)} armor trim.",
                pattern + "_armor_trim_smithing_template",
                "goal",
                rc(k),
            )
        )
        for mat in tag(d["addition"]):
            for armor in tag(d["base"]):
                title = neat(pattern) + " • " + label(mat) + " • " + label(armor)
                trims.append(
                    (
                        pattern + "/" + mat + "/" + armor,
                        title,
                        "Apply the "
                        + neat(pattern)
                        + " trim to "
                        + label(armor)
                        + " using "
                        + label(mat)
                        + ".",
                        armor,
                        "challenge"
                        if "netherite" in (mat + " " + armor) or pattern == "silence"
                        else "goal",
                        rc(k, [armor, mat]),
                    )
                )
        continue
    assert k in recipes[item], k
    f = advancements["make/" + item]["display"]["frame"]
    if len(recipes[item]) > 1:
        kind = {
            "stonecutting": "Stonecut",
            "smelting": "Smelt",
            "blasting": "Blast",
            "smoking": "Smoke",
            "smithing_transform": "Upgrade",
        }.get(rt, "Craft")
        title = neat(k).replace(" From Stonecutting", "").replace(" Stonecutting", "")
        route.append(
            (
                k,
                kind + " • " + title,
                kind + " " + label(item) + " using the " + neat(k) + " recipe.",
                icon(item),
                f,
                rc(k),
            )
        )
    inputs = list(d.get("key", {}).values()) + d.get("ingredients", [])
    if rt == "crafting_transmute":
        inputs.append(d["input"])
    if rt == "crafting_dye" or rt in [
        "crafting_special_firework_star",
        "crafting_special_firework_star_fade",
    ]:
        inputs.append(d["dye"])
    if rt == "crafting_decorated_pot":
        inputs.append(d["back"])
    if rt == "crafting_special_shielddecoration":
        inputs.append(d["banner"])
    if rt == "crafting_special_repairitem":
        inputs.append(tools + ["wolf_armor"])
    if rt in ["stonecutting", "blasting", "smelting", "smoking"]:
        inputs = []  # furnace output has no ingredient slots
    seen = set()
    for ing in inputs:
        opts = tag(ing)
        if len(opts) < 2:
            continue
        for x in opts:
            if x in seen or x not in items or x == item and rt == "crafting_transmute":
                continue
            seen.add(x)
            var.append(
                (
                    k + "/" + x,
                    neat(k) + " • " + label(x),
                    "Use " + label(x) + " in the " + neat(k) + " recipe.",
                    x,
                    f,
                    rc(k, [x]),
                )
            )
from itertools import combinations_with_replacement
from math import comb

mix = []
for k, d in R.items():
    if d["type"] == "minecraft:crafting_shaped":
        groups = [(tag(t), "".join(d["pattern"]).count(c)) for c, t in d["key"].items()]
    elif d["type"] == "minecraft:crafting_shapeless":
        groups = collections.Counter(tuple(tag(t)) for t in d["ingredients"]).items()
    else:
        continue
    for choices, n in groups:
        if min(len(choices), n) < 2 or comb(len(choices) + n - 1, n) > 500:
            continue
        for seq, parts in enumerate(combinations_with_replacement(choices, n), 1):
            if len(set(parts)) < 2 or not set(parts) <= set(items):
                continue
            key = k + "/" + "_".join(map(str, map(choices.index, parts)))
            detail = ", ".join(
                str(v) + " x " + label(x) for x, v in collections.Counter(parts).items()
            )
            result = d["result"]["id"].split(":")[-1]
            mix.append(
                (
                    key,
                    "Mix and Match • " + label(result) + " #" + str(seq),
                    "Craft " + label(result) + " with " + detail + ".",
                    result,
                    "task",
                    rc(k, parts),
                )
            )
bunch("mix", story, mix)
d = R["firework_star"]
for t in list(d["shapes"].values()) + [d["trail"], d["twinkle"]]:
    for x in tag(t):
        if x in items and x != "player_head":
            var.append(
                (
                    "firework_star/" + x,
                    "Seeing Stars * " + label(x),
                    "Make a Firework Star with " + label(x) + ".",
                    x,
                    "challenge" if x.endswith(("_head", "_skull")) else "task",
                    rc("firework_star", [x]),
                )
            )
for po in sorted(pots):
    if po in ["water", "mundane", "thick", "awkward"]:
        continue
    var.append(
        (
            "tipped_arrow/" + po,
            neat(po) + " on Point",
            "Craft Tipped Arrows with a Lingering Potion of " + neat(po) + ".",
            "tipped_arrow",
            "goal",
            rc(
                "tipped_arrow",
                [
                    {
                        "items": "lingering_potion",
                        "components": {
                            "minecraft:potion_contents": {"potion": "minecraft:" + po}
                        },
                    }
                ],
            ),
        )
    )
for k, base, rows in [
    ("recipe", story, route),
    ("material", story, var),
    ("trim", "minecraft:adventure/trim_with_any_armor_pattern", trims),
]:
    if k == "trim":
        base = "minecraft:story/shiny_gear"
    bunch(k, base, rows)
for po in sorted(pots - {"water"}):
    put(
        "brewing/" + po,
        "minecraft:nether/brew_potion",
        "Bottled " + neat(po),
        "Take a " + neat(po) + " potion out of a Brewing Stand.",
        "potion",
        "goal" if po.startswith(("long_", "strong_")) else "task",
        trig("brewed_potion", potion={"potions": "minecraft:" + po}),
    )
# A visible tally, with no recursive scoring of the milestone rewards.
meta = [
    1,
    2,
    3,
    5,
    10,
    15,
    20,
    25,
    30,
    40,
    50,
    64,
    75,
    100,
    125,
    150,
    200,
    250,
    300,
    400,
    500,
    600,
    750,
    900,
    1000,
    1250,
    1500,
    1750,
    2000,
    2500,
    3000,
    3500,
    4000,
    4500,
    5000,
    6000,
    7000,
    8000,
    9000,
    10000,
    11000,
    12000,
    13000,
    14000,
    15000,
    16000,
    17000,
    18000,
    19000,
    20000,
    21000,
    22000,
    23000,
    24000,
    25000,
    26000,
    27000,
]
meta = [n for n in meta if n <= len(advancements)]
for j, n in enumerate(meta):
    prev = put(
        "meta/n" + str(n),
        join if j % 6 == 0 else prev,
        "Counting Toasts • " + str(n),
        f"Earn {n:,} Advancement Master advancements, excluding counting milestones.",
        "book" if n < 100 else "enchanted_book",
        tier(n, 100, 1000),
        special="meta" + str(n),
    )
for k, v in advancements.items():
    if not k.startswith("meta/"):
        v["rewards"] = {"function": field("count")}


def grant(k):
    return "advancement grant @s only fieldnotes:" + k


obj = "total ver play y lasty dim lastdim hp oldhp food oldfood armor oldarmor xp high b g prev j fast slow wasfast wasslow lastfast lastslow lastland lastjump prevtotal".split()
stats = {"j": "jump", "fast": "sprint_one_cm", "slow": "crouch_one_cm"}
fn(
    "load",
    [
        "scoreboard objectives add fn."
        + x
        + " "
        + ("minecraft.custom:minecraft." + stats[x] if x in stats else "dummy")
        for x in obj
    ],
)
fn("count", ["scoreboard players add @s fn.total 1"])
fn("tick", ["execute as @a at @s run function fieldnotes:player"])
fn(
    "migrate",
    [
        f"execute if entity @s[advancements={{fieldnotes:{x}=true}}] run scoreboard players add @s fn.total 1"
        for x in oldkeys
    ],
)
fn(
    "init",
    [
        "scoreboard players set @s fn.ver 1",
        "scoreboard players set @s fn.total 0",
        "execute if entity @s[advancements={fieldnotes:classic/inventory=true}] run function fieldnotes:migrate",
        "scoreboard players set @s fn.high -1",
        "scoreboard players set @s fn.play 0",
        "scoreboard players set @s fn.prev 2",
        grant("attendance/join"),
    ],
)
fn(
    "meta",
    ["scoreboard players operation @s fn.prevtotal = @s fn.total"]
    + [
        f"execute if score @s fn.total matches {n}.. unless entity @s[advancements={{fieldnotes:meta/n{n}=true}}] run "
        + grant("meta/n" + str(n))
        for n in meta
    ],
)


# Each macro only accepts a clamped integer written by the calling function.
def numerical(k):
    fn("give/" + k, ["$" + grant(k + "/$(v)")])


def value(k, s):
    numerical(k)
    fn(
        "check/" + k,
        [
            "execute store result storage fieldnotes:tmp v int 1 run scoreboard players get @s fn."
            + s,
            "function fieldnotes:give/" + k + " with storage fieldnotes:tmp",
        ],
    )


for k, s in [("health", "hp"), ("hunger", "food"), ("armor", "armor"), ("xp", "high")]:
    value(k, s)
ycmd = [
    "scoreboard players operation @s fn.lasty = @s fn.y",
    "scoreboard players operation @s fn.lastdim = @s fn.dim",
]
for j, (k, dim, lo, hi, *_) in enumerate(dims):
    path = "altitude/" + k
    value(path, "y")
    test = f"execute if score @s fn.dim matches {j} if score @s fn.y matches "
    ycmd.extend(
        [
            test + f"{lo}..{hi} run function fieldnotes:check/" + path,
            test + f"..{lo - 1} run " + grant(path + "/void"),
            test + f"{hi + 1}.. run " + grant(path + "/sky"),
        ]
    )
fn("altitude", ycmd)
fn("xp", ["scoreboard players add @s fn.high 1", "function fieldnotes:check/xp"])
pred("ground", {"minecraft:flags": {"is_on_ground": True}})


# Search the supporting block by tag. The saved index survives the first airborne tick.
def tree(lo, hi):
    key = f"foot/s{lo}_{hi}"
    lines = []
    if hi - lo <= 7:
        for x in range(lo, hi):
            b = steps[x]
            pred(
                "step/" + b,
                {"minecraft:stepping_on": {"block": {"blocks": "minecraft:" + b}}},
            )
            lines.append(
                f"execute if predicate fieldnotes:step/{b} run return run scoreboard players set @s fn.b {x}"
            )
    else:
        m = (lo + hi) // 2
        tagname = f"foot/b{lo}_{m}"
        blocks(tagname, steps[lo:m])
        pred(
            tagname,
            {"minecraft:stepping_on": {"block": {"blocks": "#fieldnotes:" + tagname}}},
        )
        lines = [
            f"execute if predicate fieldnotes:{tagname} run return run function fieldnotes:"
            + tree(lo, m),
            "function fieldnotes:" + tree(m, hi),
        ]
    fn(key, lines)
    return key


def resolve(lo, hi):
    key = f"index/s{lo}_{hi}"
    if hi - lo <= 8:
        lines = [
            f'execute if score @s fn.b matches {x} run return run data modify storage fieldnotes:tmp block set value "{steps[x]}"'
            for x in range(lo, hi)
        ]
    else:
        m = (lo + hi) // 2
        lines = [
            f"execute if score @s fn.b matches ..{m - 1} run return run function fieldnotes:"
            + resolve(lo, m),
            "function fieldnotes:" + resolve(m, hi),
        ]
    fn(key, lines)
    return key


search = tree(0, len(steps))
lookup = resolve(0, len(steps))
for k in ("jump", "land", "sprint", "sneak"):
    fn(
        "do/" + k,
        [
            "function fieldnotes:" + lookup,
            "function fieldnotes:give/" + k + " with storage fieldnotes:tmp",
        ],
    )
    fn("give/" + k, ["$" + grant("feet/" + k + "/$(block)")])
fn(
    "ground",
    [
        "scoreboard players set @s fn.b -1",
        "function fieldnotes:" + search,
        "execute if score @s fn.b matches 0.. if score @s fn.prev matches 0 run function fieldnotes:do/land",
        "execute if score @s fn.b matches 0.. if score @s fn.fast matches 1.. unless score @s fn.fast = @s fn.wasfast unless score @s fn.b = @s fn.lastfast run function fieldnotes:do/sprint",
        "execute if score @s fn.b matches 0.. if score @s fn.slow matches 1.. unless score @s fn.slow = @s fn.wasslow unless score @s fn.b = @s fn.lastslow run function fieldnotes:do/sneak",
    ],
)
for k, q in [("sneak", "slow"), ("sprint", "fast")]:
    functions["do/" + k] += (
        "scoreboard players operation @s fn.last" + q + " = @s fn.b\n"
    )
tick = (
    [
        "execute unless score @s fn.ver matches 1 run function fieldnotes:init",
        "scoreboard players add @s fn.play 1",
    ]
    + [
        f"execute if score @s fn.play matches {20 * s} run "
        + grant("attendance/t" + str(s))
        for s, _ in timings
    ]
    + [
        "execute store result score @s fn.y run data get entity @s Pos[1] 1",
        "scoreboard players set @s fn.dim -1",
    ]
    + [
        f"execute if dimension minecraft:{d[1]} run scoreboard players set @s fn.dim {j}"
        for j, d in enumerate(dims)
    ]
    + [
        "execute unless score @s fn.dim = @s fn.lastdim run function fieldnotes:altitude",
        "execute unless score @s fn.y = @s fn.lasty run function fieldnotes:altitude",
        "execute store result score @s fn.hp run data get entity @s Health -1",
        "scoreboard players set #minus fn.hp -1",
        "scoreboard players operation @s fn.hp *= #minus fn.hp",
        "execute store result score @s fn.food run data get entity @s foodLevel",
        "execute store result score @s fn.armor run attribute @s minecraft:armor get",
        "execute store result score @s fn.xp run experience query @s levels",
        "execute if score @s fn.high matches ..999 if score @s fn.xp > @s fn.high run function fieldnotes:xp",
    ]
)
for k, s, start in [("health", "hp", 1), ("armor", "armor", 0), ("hunger", "food", 0)]:
    tick.extend(
        [
            f"execute if score @s fn.{s} matches {start}..20 unless score @s fn.{s} = @s fn.old{s} run function fieldnotes:check/{k}",
            f"scoreboard players operation @s fn.old{s} = @s fn.{s}",
        ]
    )
tick.extend(
    [
        "execute if score @s fn.j matches 1.. if score @s fn.prev matches 1 if score @s fn.b matches 0.. run function fieldnotes:do/jump",
        "execute if score @s fn.j matches 1.. run scoreboard players set @s fn.j 0",
        "execute store success score @s fn.g run execute if predicate fieldnotes:ground",
        "execute if score @s fn.g matches 1 run function fieldnotes:ground",
        "scoreboard players operation @s fn.prev = @s fn.g",
        "execute if score @s fn.fast matches 1.. run scoreboard players operation @s fn.wasfast = @s fn.fast",
        "execute if score @s fn.slow matches 1.. run scoreboard players operation @s fn.wasslow = @s fn.slow",
        "execute unless score @s fn.total = @s fn.prevtotal run function fieldnotes:meta",
    ]
)
fn("player", tick)
