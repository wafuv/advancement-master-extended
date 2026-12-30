from .inventory import interval_checks, tick_checks
from .origins import advancements, names, player, trig
from .interactions import items, label, tools
from .milestones import (
    resources,
    functions,
    adv,
    fn,
    grant,
    hus,
    join,
    neat,
    pots,
    story,
    tier,
)
from .activities import ent, mobicon, rank, stats
from .inventory import (
    add_challenge,
    award,
    changed,
    cond,
    copyid,
    dynamic,
    event,
    get,
    inc,
    objective,
    op,
    second_checks,
    st,
    sub,
    withdata,
)
from .counters import fc, files, funny
from .equipment import userkey


# Exact item events and container state.
def stat6(k, t, x):
    return stats(t, x)


funny(
    "poor",
    "Poor Financial Decisions",
    "Drop a diamond. It was weighing you down.",
    "diamond",
    stats("dropped", "diamond"),
)
funny(
    "remorse",
    "Buyer's Remorse",
    "In solo play, pick up a diamond thrown by yourself.",
    "diamond",
)
objective("online")
event(
    "recover",
    trig(
        "thrown_item_picked_up_by_player",
        item={"items": "diamond"},
        entity=ent("player"),
    ),
    [get("online", "execute if entity @a"), award(cond("online", 1), "silly/remorse")],
)
funny(
    "office",
    "Work From Home",
    "Sleep in a bed directly beside a crafting table.",
    "red_bed",
)
objective("sleep")
bedcheck = [get("sleep", "data get entity @s SleepTimer")]
for x, z0 in [(0, 1), (1, 0), (-1, 0), (0, -1)]:
    bedcheck.append(
        award(
            cond("sleep", "1..")
            + f" if block ~ ~ ~ #minecraft:beds if block ~{x} ~ ~{z0} crafting_table",
            "silly/office",
        )
    )
interval_checks.extend(bedcheck)
funny(
    "commute",
    "Public Transportation",
    "Share a boat with a villager. Exact change only.",
    "oak_boat",
    trig(
        "location",
        player=player(
            {
                "minecraft:vehicle": {
                    "minecraft:entity_type": "#minecraft:boat",
                    "minecraft:passenger": {
                        "minecraft:entity_type": "minecraft:villager"
                    },
                }
            }
        ),
    ),
)
fc(
    "mask",
    "Witness Protection",
    "Wear a carved pumpkin. Nobody suspects a vegetable.",
    "if items entity @s armor.head carved_pumpkin",
    "carved_pumpkin",
)
fc(
    "supply",
    "Supply Chain Issues",
    "Have a stick and no planks in your inventory or offhand.",
    "if items entity @s container.* stick unless items entity @s container.* #minecraft:planks unless items entity @s weapon.offhand #minecraft:planks",
    "stick",
)
funny(
    "returns",
    "Diminishing Returns",
    "Craft a third crafting table. Two more and you have a meeting.",
    "crafting_table",
    stats("crafted", "crafting_table", 3),
)
funny(
    "again",
    "Congratulations Again",
    "Earn another Advancement Master advancement. We can keep doing this.",
    "book",
)
funny(
    "significance",
    "Statistically Significant",
    "Earn 1,000 non-counting Advancement Master advancements.",
    "enchanted_book",
    f="challenge",
)
funny(
    "addiction",
    "Achievement Addiction",
    "Earn 100 non-counting Advancement Master advancements in a rolling 1,200 game ticks.",
    "clock",
    f="challenge",
)
for n in [2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 90]:
    add_challenge(
        "rush/" + str(n),
        str(n) + " Toasts",
        f"Earn {n} non-counting Advancement Master advancements within 1,200 game ticks.",
        "clock",
        tier(n, 25, 60),
        cat="time",
    )
objective("ago")
burst = [
    "$execute unless data storage fieldnotes:people t$(who) run data modify storage fieldnotes:people t$(who) set value []",
    "execute store result storage fieldnotes:live now int 1 run scoreboard players get @s fn.play",
    "$data modify storage fieldnotes:people t$(who) append from storage fieldnotes:live now",
    "$execute if data storage fieldnotes:people t$(who)[100] run data remove storage fieldnotes:people t$(who)[0]",
]
for n in [2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 60, 75, 90, 100]:
    burst.extend(
        [
            st("ago", -2000),
            f"$execute if data storage fieldnotes:people t$(who)[-{n}] store result score @s fn.ago run data get storage fieldnotes:people t$(who)[-{n}]",
            "scoreboard players operation @s fn.ago -= @s fn.play",
            award(
                cond("ago", "-1199..0"),
                "rush/" + str(n) if n < 100 else "silly/addiction",
            ),
        ]
    )
fn("burst", burst)
for k in list(advancements):
    if k.startswith("rush/") or k in [
        "silly/addiction",
        "silly/again",
        "silly/significance",
    ]:
        advancements[k].pop("rewards", None)
functions["count"] += (
    "\n".join(
        userkey() + ["execute if score @s fn.play matches 0.. run " + withdata("burst")]
    )
    + "\n"
)
functions["meta"] += (
    award(cond("total", "2.."), "silly/again")
    + "\n"
    + award(cond("total", "1000.."), "silly/significance")
    + "\n"
)
# Sequential events in one tick may change hands. Use the source visible to that trigger.
objective("away prevwalk prevsleep walk sleepage delta")
functions["load"] += (
    "scoreboard objectives add fn.walk minecraft.custom:minecraft.walk_one_cm\nscoreboard objectives add fn.sleepage minecraft.custom:minecraft.time_since_rest\n"
)
# Use a distinct name for the native walking statistic.
functions["load"] = (
    functions["load"]
    .replace("scoreboard objectives add fn.walk dummy\n", "")
    .replace("scoreboard objectives add fn.sleepage dummy\n", "")
)
tick_checks.extend(
    [
        "execute if score @s fn.sleepage < @s fn.prevsleep run " + st("away", 0),
        "execute if score @s fn.walk matches 1.. run " + op("delta", "walk"),
        "execute if score @s fn.prevwalk matches 0.. run scoreboard players operation @s fn.delta -= @s fn.prevwalk",
        "execute if score @s fn.delta matches 1.. if score @s fn.sleepage matches 1.. run scoreboard players operation @s fn.away += @s fn.delta",
        op("prevwalk", "walk"),
        op("prevsleep", "sleepage"),
        st("delta", 0),
    ]
)
fc(
    "unsupervised",
    "Unsupervised",
    "Walk 1,000 blocks without sleeping, tracked from installation.",
    "if score @s fn.away matches 100000..",
    "leather_boots",
    tick_checks,
)
# Same player and same tick. NBT comparisons do not use nearest-player attribution.
objective("equal")


def drop6(mode):
    fn(
        "wild/" + mode,
        [
            "data modify storage fieldnotes:live source set from entity @s Thrower",
            copyid("entity @s Item.id"),
            "execute as @a run function fieldnotes:owner/" + mode,
        ],
    )
    fn(
        "owner/" + mode,
        [
            "data modify storage fieldnotes:live test set from storage fieldnotes:live source",
            "execute store success score @s fn.equal run data modify storage fieldnotes:live test set from entity @s UUID",
            "execute if score @s fn.equal matches 0 run "
            + dynamic("drop/" + mode, "toss/" + mode + "/$(item)"),
        ],
    )


for li in ["water", "lava"]:
    drop6(li)
    for dim6 in ["overworld", "the_nether", "the_end"]:
        functions["tick"] += (
            "execute in minecraft:"
            + dim6
            + " as @e[type=item] at @s if block ~ ~ ~ "
            + li
            + " if data entity @s Thrower run function fieldnotes:wild/"
            + li
            + "\n"
        )
# Data for an item in an actual frame or held container. No inferred placement credit.
for x in items:
    for li in ["water", "lava"]:
        add_challenge(
            "toss/" + li + "/" + x,
            neat(li) + " " + label(x),
            "Have a dropped " + label(x) + " with your thrower UUID in " + li + ".",
            x,
            rank(x),
            cat="swim",
            par=adv,
        )
    add_challenge(
        "frame/" + x,
        label(x),
        "Stand within four blocks of an item frame displaying " + label(x) + ".",
        x,
        rank(x),
        cat="display",
    )
    if not x.endswith("shulker_box"):
        add_challenge(
            "boxed/" + x,
            label(x),
            "Hold a shulker box containing " + label(x) + " in your main hand.",
            x,
            rank(x),
            cat="container",
        )
    for box in ["chest", "barrel"]:
        add_challenge(
            "store/" + box + "/" + x,
            neat(box) + " · " + label(x),
            "Stand on a " + box + " containing " + label(x) + ".",
            x,
            rank(x),
            cat="container",
        )
    for typ in ["named", "enchanted"] if x in tools else ["named"]:
        add_challenge(
            typ + "/" + x,
            label(x),
            "Hold "
            + label(x)
            + " with "
            + ("a custom name" if typ == "named" else "an enchantment")
            + " in your main hand.",
            x,
            rank(x),
            cat="select",
        )
for box in ["chest", "barrel", "boxed"]:
    path = "store/" + box if box != "boxed" else "boxed"
    source = (
        "block ~ ~-1 ~ Items"
        if box != "boxed"
        else 'entity @s SelectedItem.components."minecraft:container"'
    )
    check = (
        "if block ~ ~-1 ~ " + box
        if box != "boxed"
        else "if items entity @s weapon.mainhand #minecraft:shulker_boxes"
    )
    fn(
        "each/" + box,
        [
            copyid(
                "storage fieldnotes:live inside[-1]."
                + ("item." if box == "boxed" else "")
                + "id"
            ),
            dynamic("in/" + box, path + "/$(item)"),
            "data remove storage fieldnotes:live inside[-1]",
            "execute if data storage fieldnotes:live inside[-1] run function fieldnotes:each/"
            + box,
        ],
    )
    interval_checks.append(
        "execute "
        + check
        + " run "
        + sub(
            "reader/" + box,
            [
                "data remove storage fieldnotes:live inside",
                "data modify storage fieldnotes:live inside set from " + source,
                "execute if data storage fieldnotes:live inside[-1] run function fieldnotes:each/"
                + box,
            ],
        )
    )
resources["tags/entity_type/frames"] = {
    "values": ["minecraft:item_frame", "minecraft:glow_item_frame"]
}
interval_checks += [
    "execute if entity @e[type=#fieldnotes:frames,distance=..4] run "
    + sub(
        "frames",
        [
            "tag @s add fn_reader",
            "execute as @e[type=#fieldnotes:frames,distance=..4] if data entity @s Item.id run "
            + sub(
                "read_frame",
                [
                    copyid("entity @s Item.id"),
                    "execute as @a[tag=fn_reader] run "
                    + dynamic("frame", "frame/$(item)"),
                ],
            ),
            "tag @s remove fn_reader",
        ],
    )
]
for typ, comp in [("named", "custom_name"), ("enchanted", "enchantments")]:
    interval_checks.append(
        "execute if items entity @s weapon.mainhand *[minecraft:"
        + comp
        + "] run "
        + sub(
            "check/" + typ,
            [copyid("entity @s SelectedItem.id"), dynamic(typ, typ + "/$(item)")],
        )
    )
for x in tools:
    if (
        x
        not in [
            "elytra",
            "brush",
            "shears",
            "flint_and_steel",
            "carrot_on_a_stick",
            "warped_fungus_on_a_stick",
            "shield",
            "turtle_helmet",
        ]
        and "chainmail" not in x
    ):
        add_challenge(
            "table/" + x,
            label(x),
            "Enchant " + label(x) + " at an enchanting table.",
            x,
            rank(x),
            trig("enchanted_item", item={"items": x}),
            cat="craft",
        )
    if x != "elytra":
        add_challenge(
            "broken/" + x,
            label(x),
            "Break " + label(x) + " through use.",
            x,
            rank(x),
            stats("broken", x),
            cat="wear",
        )
for k in files("tags/item"):
    if not k.endswith("_food") or k[:-5] not in names:
        continue
    x = k[:-5]
    if x in ["piglin", "parrot"]:
        continue
    add_challenge(
        "feed/" + x,
        neat(x),
        "Successfully interact with " + neat(x) + " using an item in its food tag.",
        mobicon(x),
        rank(x),
        trig(
            "player_interacted_with_entity",
            item={"items": "#minecraft:" + k},
            entity=ent(x),
        ),
        cat="mob",
        par=hus,
    )
# Approximation-free state using the exact game statistics.
for n in range(87000, len(advancements), 1000):
    k = "meta/n" + str(n)
    add_challenge(
        k,
        str(n) + " Toasts",
        f"Earn {n:,} non-counting Advancement Master advancements.",
        "enchanted_book",
        "challenge",
        cat="milestone",
        par=join,
    )
    functions["meta"] += award(cond("total", str(n) + ".."), k) + "\n"
# Each player's last inventory snapshot is independent, even with two identical loadouts.
idx = tick_checks.index(changed("last set from entity @s Inventory"))
fn(
    "cache",
    [
        "$execute store success score @s fn.changed run data modify storage fieldnotes:people i$(who) set from entity @s Inventory",
        "$execute if score @s fn.changed matches 1 run data modify storage fieldnotes:live last set from storage fieldnotes:people i$(who)",
    ],
)
tick_checks[idx] = withdata("cache")
# Process new logic after initialization, ahead of movement counter resets.
functions["player"] = functions["player"].replace(
    "scoreboard players add @s fn.play 1\n",
    "scoreboard players add @s fn.play 1\nfunction fieldnotes:six\n",
)
fn("six", tick_checks)
functions["slow"] += "\n".join(interval_checks) + "\n"
fn("second6", second_checks)

objective("cx cz oldcx oldcz walked chg6")
for axis, j in [("cx", 0), ("cz", 2)]:
    tick_checks.append(get(axis, f"data get entity @s Pos[{j}] 0.0625"))
tick_checks += [
    st("chg6", 0),
    "execute unless score @s fn.cx = @s fn.oldcx run " + st("chg6", 1),
    "execute unless score @s fn.cz = @s fn.oldcz run " + st("chg6", 1),
    "execute if score @s fn.chg6 matches 1 if score @s fn.oldcx matches -2000000..2000000 if score @s fn.dim = @s fn.lastdim run "
    + inc("walked"),
    op("oldcx", "cx"),
    op("oldcz", "cz"),
]
for n in [
    1,
    2,
    3,
    4,
    5,
    10,
    16,
    20,
    32,
    50,
    64,
    100,
    128,
    256,
    500,
    1000,
    2500,
    5000,
    10000,
]:
    add_challenge(
        "chunk/" + str(n),
        str(n) + " Chunks",
        f"Change chunk coordinates {n} times in the same dimension, counting one change per tick.",
        "map",
        tier(n, 64, 1000),
        cat="map",
        par=adv,
    )
    tick_checks.append(
        award(cond("walked", n) + " if score @s fn.chg6 matches 1", "chunk/" + str(n))
    )
for n in [
    10,
    25,
    50,
    100,
    250,
    500,
    1000,
    2000,
    5000,
    10000,
    25000,
    50000,
    100000,
    250000,
    500000,
    1000000,
    5000000,
    10000000,
    20000000,
    29000000,
]:
    k = "far/" + str(n)
    add_challenge(
        k,
        str(n) + " Blocks",
        f"Get at least {n:,} blocks from X 0, Z 0 in the Overworld.",
        "compass",
        tier(n, 1000, 25000),
        cat="map",
        par=adv,
    )
    interval_checks.append(
        award(
            f"if dimension minecraft:overworld positioned 0 ~ 0 if entity @s[distance={n}..]",
            k,
        )
    )
for s in [1, 2, 3, 5, 10, 15, 20, 25, 30, 40, 50, 64]:
    add_challenge(
        "bundle/" + str(s),
        str(s) + " Items",
        f"Have a fresh dropped stack of {s} items with your thrower UUID at age zero.",
        "bundle",
        cat="stack",
        par=story,
    )
fn(
    "bundle",
    [
        "data modify storage fieldnotes:live source set from entity @s Thrower",
        "data modify storage fieldnotes:live qty set from entity @s Item.count",
        "execute as @a run function fieldnotes:owner/bundle",
    ],
)
fn(
    "owner/bundle",
    [
        "data modify storage fieldnotes:live test set from storage fieldnotes:live source",
        "execute store success score @s fn.equal run data modify storage fieldnotes:live test set from entity @s UUID",
        "execute if score @s fn.equal matches 0 run "
        + dynamic("bundle", "bundle/$(qty)"),
    ],
)
for dim6 in ["overworld", "the_nether", "the_end"]:
    functions["tick"] += (
        "execute in minecraft:"
        + dim6
        + " as @e[type=item,nbt={Age:0s}] if data entity @s Thrower run function fieldnotes:bundle\n"
    )
for po in sorted(pots):
    add_challenge(
        "drink/" + po,
        neat(po),
        "Drink a potion with base potion type " + neat(po) + ".",
        "potion",
        "task",
        trig(
            "consume_item",
            item={
                "items": "potion",
                "components": {
                    "minecraft:potion_contents": {"potion": "minecraft:" + po}
                },
            },
        ),
        cat="ailment",
        par=hus,
    )
    advancements["drink/" + po]["display"]["icon"]["components"] = {
        "minecraft:potion_contents": {"potion": "minecraft:" + po}
    }
for x in ["instant_health", "instant_damage", "saturation"]:
    if x != "saturation":
        po = {"instant_health": "healing", "instant_damage": "harming"}[x]
        add_challenge(
            "instant/" + x,
            "",
            "Drink a potion of " + neat(po) + ".",
            "potion",
            c=trig(
                "consume_item",
                item={
                    "items": "potion",
                    "components": {
                        "minecraft:potion_contents": {"potion": "minecraft:" + po}
                    },
                },
            ),
            exact="effect/" + x,
            par=hus,
        )
# Check a lectern's real block state along the sight ray.
funny(
    "research",
    "Independent Research",
    "Point your view at a lectern holding a book within six blocks.",
    "book",
)
for key6, script in list(functions.items()):
    if key6.startswith("sight/") and " minecraft:lectern " in script:
        functions[key6] = (
            "execute if block ~ ~ ~ minecraft:lectern[has_book=true] run "
            + grant("silly/research")
            + "\n"
            + script
        )
fn("six", tick_checks)
functions["slow"] += "\n".join(interval_checks[-20:]) + "\n"
