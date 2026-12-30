from .origins import advancements, asset, names, trig
from .interactions import items, label
from .milestones import resources, functions, adv, field, fn, grant, neat, put, story
from .activities import info, rank
from .naming import descs, lib, pair_for, titles

baseids = set(advancements)
names6 = {}
for row in asset("library6.txt").read_text(encoding="utf8").splitlines():
    a, b, c = row.split("|")
    lib[a].append((b, c))


def add_challenge(k, t, d, ic="book", f="task", c=None, cat=None, exact=None, par=None):
    sec = k.split("/")[0]
    if exact and exact in lib:
        a, b = lib[exact][0]
        t = a + (" · " + t if t else "")
        d += " " + b
    elif cat:
        a, b = pair_for(cat, k)
        t = a.replace("X", t) if "X" in a else a + " · " + t
        d += " " + b
    if t.casefold() in titles:
        t += " · " + neat(sec)
    if t.casefold() in titles:
        t += " " + neat(k.split("/", 1)[1])
    if d.casefold() in descs:
        d += " " + t + "."
    assert t.casefold() not in titles and d.casefold() not in descs, k
    titles.add(t.casefold())
    descs.add(d.casefold())
    if not par:
        par = story
    if (sec, par) not in names6:
        names6[sec, par] = [0, None, None]
    i, anchor, pre = names6[sec, par]
    parent = par if i % 43 == 0 else anchor if (i % 43 - 1) % 6 == 0 else pre
    p = put(k, parent, t, d, ic, f, c)
    names6[sec, par] = [i + 1, p if i % 43 == 0 else anchor, p]
    if sec != "meta":
        advancements[k]["rewards"] = {"function": "fieldnotes:count"}
    return p


def objective(s):
    for o in s.split():
        functions["load"] += "scoreboard objectives add fn." + o + " dummy\n"


def award(cond, k):
    return "execute " + cond + " run " + grant(k)


def get(s, q):
    return "execute store result score @s fn." + s + " run " + q


def st(s, v):
    return "scoreboard players set @s fn." + s + " " + str(v)


def op(s, v):
    return "scoreboard players operation @s fn." + s + " = @s fn." + v


def inc(s, n=1):
    return "scoreboard players add @s fn." + s + " " + str(n)


def mc(s):
    return "function fieldnotes:" + s


def cond(s, v):
    return "if score @s fn." + s + " matches " + str(v)


def sub(k, lines):
    fn(k, lines)
    return mc(k)


def dynamic(s, path):
    fn("send/" + s, ["$" + grant(path)])
    return "function fieldnotes:send/" + s + " with storage fieldnotes:live"


def number(s, path):
    fn(
        "num/" + s,
        [
            "execute store result storage fieldnotes:live num int 1 run scoreboard players get @s fn."
            + s,
            dynamic(s, path + "/$(num)"),
        ],
    )
    return mc("num/" + s)


def obs(s, q, path, lo, hi, into):
    objective(s + " z" + s)
    into.extend(
        [
            get(s, q),
            "execute "
            + cond(s, f"{lo}..{hi}")
            + f" unless score @s fn.{s} = @s fn.z{s} run "
            + number(s, path),
            op("z" + s, s),
        ]
    )


tick_checks = []
interval_checks = []
second_checks = []
objective("sel lastsel n free id changed row active")
for n in range(9):
    add_challenge(
        "hot/" + str(n),
        "",
        f"Select hotbar slot {n + 1}.",
        "compass",
        exact="hot/" + str(n + 1),
    )
for n in range(37):
    add_challenge(
        "empty/" + str(n),
        "",
        f"Have exactly {n} empty slots in the 36-slot inventory.",
        "chest",
        exact="empty/" + str(n),
    )
for x in items:
    name = label(x)
    for i in range(36):
        pos = (
            "hotbar " + str(i + 1)
            if i < 9
            else "row " + str(i // 9) + ", column " + str(i % 9 + 1)
        )
        add_challenge(
            f"pocket/{i}/{x}",
            f"{name} {i + 1}",
            f"Put {name} in inventory slot {i + 1} ({pos}).",
            x,
            rank(x),
            exact="slot/" + str(i + 1),
        )
    for i in range(9):
        add_challenge(
            f"choose/{i}/{x}",
            f"{name} {i + 1}",
            f"Select {name} in hotbar slot {i + 1}.",
            x,
            rank(x),
            cat="select",
        )
    add_challenge(
        "other/" + x,
        name,
        "Hold " + name + " in your offhand.",
        x,
        rank(x),
        cat="offhand",
    )
    mx = int(info[x][0])
    if x == "dragon_egg":
        mx = 1
    for n in range(1, mx + 1):
        path = f"count/{x}/{n}"
        if (
            path in advancements
            or n == 2
            and "pair/" + x in advancements
            or n == mx
            and "full/" + x in advancements
        ):
            continue
        add_challenge(
            path,
            str(n) + " " + name,
            f"Keep a stack of exactly {n} × {name} in your 36 inventory slots.",
            x,
            rank(x),
            exact="stack/" + str(n),
        )
    for cat, verb in [
        ("jump", "Jump"),
        ("sprint", "Sprint"),
        ("sneak", "Move while sneaking"),
    ]:
        add_challenge(
            "holding/" + cat + "/" + x,
            name,
            verb + " with " + name + " selected.",
            x,
            rank(x),
            cat=cat,
            par=adv,
        )
    for cat, verb in [("strike", "Hit a mob"), ("finish", "Kill a mob")]:
        add_challenge(
            cat + "/" + x,
            name,
            verb + " with " + name + " in your main hand at the time.",
            x,
            rank(x) if cat == "strike" else "goal",
            cat="combat",
            par=adv,
        )
for i in range(4):
    add_challenge(
        "row/" + str(i),
        "Nine of a Kind " + str(i + 1),
        "Fill "
        + ("the hotbar" if i == 0 else "inventory row " + str(i))
        + " with nine stacks of the same item type.",
        "barrel",
        "goal",
    )
# Process actual slot data when Inventory changes. Use vanilla numeric Slot and count.
storage = "storage fieldnotes:live "


def copyid(src):
    return "data modify " + storage + "item set string " + src + " 10"


def withdata(s):
    return mc(s) + " with storage fieldnotes:live"


def changed(s):
    return "execute store success score @s fn.changed run data modify " + storage + s


fn(
    "entry",
    [
        copyid(storage + "inv[-1].id"),
        "data modify " + storage + "slot set from " + storage + "inv[-1].Slot",
        "data modify " + storage + "qty set from " + storage + "inv[-1].count",
        withdata("award_entry"),
        withdata("award_count"),
        "data remove " + storage + "inv[-1]",
        "execute if data " + storage + "inv[-1] run function fieldnotes:entry",
    ],
)
fn("award_entry", ["$" + grant("pocket/$(slot)/$(item)")])
fn("award_count", ["$" + grant("count/$(item)/$(qty)")])
rows6 = []
for i in range(4):
    sl = lambda n: "hotbar." + str(n) if n < 9 else "inventory." + str(n - 9)
    fn(
        "line/" + str(i),
        [
            "$execute "
            + " ".join(
                "if items entity @s " + sl(n) + " minecraft:$(item)"
                for n in range(9 * i + 1, 9 * i + 9)
            )
            + " run "
            + grant("row/" + str(i))
        ],
    )
    rows6.append(
        "execute if items entity @s "
        + sl(i * 9)
        + " * run "
        + sub(
            "row/" + str(i),
            [
                copyid(storage + "inv[{Slot:" + str(9 * i) + "b}].id"),
                withdata("line/" + str(i)),
            ],
        )
    )
fn(
    "inventory6",
    [
        "data modify " + storage + "inv set from " + storage + "last",
        st("free", 36),
        get("n", "data get " + storage + "inv"),
        "scoreboard players operation @s fn.free -= @s fn.n",
        number("free", "empty"),
        "execute if score @s fn.n matches 9.. run " + sub("rows", rows6),
        "execute if data " + storage + "inv[-1] run function fieldnotes:entry",
    ],
)
fn(
    "choose",
    [
        "execute store result "
        + storage
        + "bar int 1 run scoreboard players get @s fn.sel",
        copyid("entity @s SelectedItem.id"),
        dynamic("choose", "choose/$(bar)/$(item)"),
    ],
)
tick_checks += [
    get("sel", "data get entity @s SelectedItemSlot"),
    "execute unless score @s fn.sel = @s fn.lastsel run " + number("sel", "hot"),
    "execute if score @s fn.lastsel matches 0.. unless score @s fn.sel = @s fn.lastsel run "
    + grant("silly/channel"),
    op("lastsel", "sel"),
    changed("last set from entity @s Inventory"),
    "execute if score @s fn.changed matches 1 run function fieldnotes:inventory6",
    "execute if items entity @s weapon.mainhand * run function fieldnotes:choose",
    "execute if items entity @s weapon.offhand * run "
    + sub(
        "other",
        [copyid("entity @s equipment.offhand.id"), dynamic("other", "other/$(item)")],
    ),
]
for k, q in [
    ("jump", cond("j", "1..")),
    ("sprint", "if score @s fn.fast > @s fn.wasfast"),
    ("sneak", "if score @s fn.slow > @s fn.wasslow"),
]:
    tick_checks.append(
        "execute "
        + q
        + " if items entity @s weapon.mainhand * run "
        + sub(
            "holding/" + k,
            [
                copyid("entity @s SelectedItem.id"),
                dynamic("holding/" + k, "holding/" + k + "/$(item)"),
            ],
        )
    )


def event(k, trigger, lines):
    path = "listener/" + k
    advancements[path] = {"criteria": trigger, "rewards": {"function": field(path)}}
    fn(path, ["advancement revoke @s only fieldnotes:" + path] + lines)


resources["tags/entity_type/mobs"] = {"values": ["minecraft:" + x for x in names]}
for cat, tr in [("strike", "player_hurt_entity"), ("finish", "player_killed_entity")]:
    event(
        cat,
        trig(
            tr,
            entity={
                "type": "minecraft:entity_properties",
                "entity": "this",
                "predicate": {"minecraft:entity_type": "#fieldnotes:mobs"},
            },
        ),
        [
            "execute if items entity @s weapon.mainhand * run "
            + sub(
                "hit6/" + cat,
                [copyid("entity @s SelectedItem.id"), dynamic(cat, cat + "/$(item)")],
            )
        ],
    )
